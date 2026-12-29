"""More sign-in, rate limit and privacy checks."""
import base64
import hashlib
import re
import threading

import db
import manage
import pytest
import server
from conftest import PW, pick

J = {"content-type": "application/json"}


@pytest.fixture
def practice(game):
    db.init("practice", 50)
    return game


def codes(n=1):
    out = [f"code{i:04d}" for i in range(n)]
    with db.tx(True) as c:
        c.executemany("INSERT INTO invites(code) VALUES(?)", [(x,) for x in out])
    return out


def join(client, name, code=None, password=PW):
    return client.post("/api/signup", json={"name": name, "password": password, "adult": True, **({"code": code} if code else {})})


def together(n, fn):
    out, gate = [], threading.Barrier(n)

    def go(i):
        gate.wait()
        out.append(fn(i))
    ts = [threading.Thread(target=go, args=(i,)) for i in range(n)]
    [t.start() for t in ts], [t.join() for t in ts]
    return out


# ---- holds today ----

def test_one_invite_makes_one_player_even_in_a_race(practice, monkeypatch):
    monkeypatch.setenv("RG_INVITES", "1")
    code = codes()[0]
    cs = [practice.client(host=f"10.0.0.{i}") for i in range(8)]
    got = together(8, lambda i: join(cs[i], f"race{i}", code).status_code)
    assert sorted(got) == [200] + [403] * 7
    with db.tx() as c:
        assert c.execute("SELECT COUNT(*) FROM players").fetchone()[0] == 1


def test_a_failed_signup_does_not_use_up_the_code(practice, monkeypatch):
    practice.client("ann")
    monkeypatch.setenv("RG_INVITES", "1")
    code, a = codes()[0], practice.client()
    assert join(a, "ann", code).status_code == 409 and join(a, "bob", code).status_code == 200
    assert join(practice.client(), "cat").status_code == 403


def test_invite_codes_are_random_and_guessing_is_limited(practice, monkeypatch, capsys):
    manage.main(["invite", "200"])
    made = capsys.readouterr().out.split()
    assert len(set(made)) == 200 and all(re.fullmatch("[0-9a-f]{8}", x) for x in made)
    monkeypatch.setenv("RG_INVITES", "1")
    a = practice.client()
    got = [join(a, f"guess{i}", f"{i:08x}").status_code for i in range(42)]
    assert got == [403] * 40 + [429] * 2


def test_reset_and_suspend_end_every_session(practice, capsys):
    a, b = practice.client("ann"), practice.client()
    b.post("/api/login", json={"name": "ann", "password": PW})
    manage.main(["player", "ann", "--reset"])
    word = capsys.readouterr().out.split()[-1]
    assert a.get("/api/me").status_code == b.get("/api/me").status_code == 401
    assert a.post("/api/login", json={"name": "ann", "password": PW}).status_code == 401
    assert a.post("/api/login", json={"name": "ann", "password": word}).status_code == 200
    manage.main(["player", "ann", "--suspend"])
    assert a.get("/api/me").status_code == 401
    assert a.post("/api/login", json={"name": "ann", "password": word}).status_code == 403


def test_players_cannot_reach_each_other(practice):
    a, b = practice.client("ann"), practice.client("bob")
    pick(a, "green")
    assert b.get("/api/day").json()["pick"] is None
    with db.tx() as c:
        ids = {str(r["id"]) for r in c.execute("SELECT id FROM players")}
    board = b.get("/api/leaderboard").json()["rows"]
    assert ids and not {"id", "player_id", "created", "cohort"} & {k for r in board for k in r}
    for extra in ({"player_id": 1}, {"name": "ann"}):
        assert b.post("/api/pick", json={"pool": "red", "stake": 50, "leverage": 1, **extra}).status_code == 422


def test_every_change_needs_the_same_site(practice):
    a = practice.client("ann")
    for route in server.app.routes:
        if "POST" in route.methods:
            r = a.post(route.path, json={}, headers={"origin": "https://evil.example"})
            assert r.status_code == 403 and "another site" in r.text, route.path
        else:
            assert route.methods <= {"GET", "HEAD"}, route.path


def test_the_page_puts_no_player_text_into_html():
    page = server.INDEX.read_text(encoding="utf-8")
    assert not re.search(r"<[a-z][^>`$]*\son[a-z]+\s*=", page.split("<script>")[0])       # no inline handlers
    for part in re.findall(r"innerHTML\s*=(.*?)(?:;|\n)", page):
        assert not re.search(r"\b(me|r|p|rival|v\.rival)\.name\b|\.notice\b", part), part[:80]
    assert not re.search(r"\beval\(|new Function|document\.write|insertAdjacentHTML", page)


def test_errors_do_not_leak(practice, monkeypatch):
    monkeypatch.setattr(db, "me_json", lambda *a: 1 / 0)
    r = join(practice.client(), "ann")
    assert r.status_code == 500 and r.text == "Internal Server Error"



def test_text_that_cannot_be_stored_is_refused_cleanly(practice, monkeypatch):
    a = practice.client()
    for path, body in (("signup", '{"name":"zed1","password":"long enough pw","adult":true,"ref":"\\ud800"}'),
                       ("blitz", '{"code":"\\ud800"}'), ("blitz/move", '{"run":"\\ud800","day":1,"pool":null}'), ("blitz/shared", '{"run":"\\ud800"}')):
        assert a.post("/api/" + path, content=body, headers=J).status_code == 422, path


def test_a_bad_invite_costs_no_hash(practice, monkeypatch):
    monkeypatch.setenv("RG_INVITES", "1")
    monkeypatch.setattr(server, "hash_password", lambda *a: pytest.fail("hashed before looking at the invite"))
    assert join(practice.client(), "ann", "nope").status_code == 403


def test_a_flood_of_sign_ins_is_turned_away(practice, monkeypatch):
    free = threading.Event()
    monkeypatch.setattr(server.hashlib, "scrypt", lambda *a, **k: free.wait(5) and bytes(64))
    cs = [practice.client(host=f"10.0.1.{i}") for i in range(20)]
    threading.Timer(1.5, free.set).start()
    got = together(20, lambda i: cs[i].post("/api/login", json={"name": f"n{i}xx", "password": "wrong wrong"}).status_code)
    assert got.count(503) == 8 and got.count(401) == 12


def test_one_ipv6_line_counts_once(practice):
    got = [practice.client(host=f"2001:db8:1:2::{i:x}").post("/api/login", json={"name": f"n{i}xx", "password": "wrong wrong"}).status_code for i in range(1, 43)]
    assert got == [401] * 40 + [429] * 2
    assert practice.client(host="2001:db8:1:3::1").post("/api/login", json={"name": "zed", "password": "wrong wrong"}).status_code == 401


def test_one_address_cannot_use_the_whole_server(practice, monkeypatch):
    monkeypatch.setattr(server.by_address, "count", 30)
    a = practice.client()
    assert [a.get("/api/config").status_code for _ in range(32)] == [200] * 30 + [429] * 2
    assert practice.client(host="10.0.0.9").get("/api/config").status_code == 200 and a.get("/health").status_code == 200


def test_a_late_session_does_not_help_a_suspended_player(practice):
    a = practice.client("ann")
    with db.tx(True) as c:
        c.execute("UPDATE players SET suspended = 1")           # as if the sign-in finished just after the suspension
    assert a.get("/api/me").status_code == 401 and pick(a).status_code == 401


def test_easy_passwords_are_refused(practice):
    a = practice.client()
    for word in ("password", "Password123!", "P@ssw0rd", "12345678", "87654321", "aaaaaaaa", "qwerty123", "iloveyou1", "RedOrGreen1", "ann_smith1"):
        r = join(a, "ann_smith", password=word)
        assert r.status_code == 422 and "easy to guess" in r.text and (word == "password" or word not in r.text), word
    for word in ("long enough pw", "purple tram canyon", "x7Kq-91mPz", "sunshine over a cold lake"):
        assert not server.weak(word, "ann_smith"), word
    assert join(a, "ann_smith").status_code == 200


def test_change_password_and_sign_out_everywhere(practice):
    a, b, new = practice.client("ann"), practice.client(), "purple tram canyon"
    b.post("/api/login", json={"name": "ann", "password": PW})
    old = b.cookies[server.COOKIE]
    assert practice.client().post("/api/password", json={"old": PW, "new": new}).status_code == 401
    assert a.post("/api/password", json={"old": "wrong wrong", "new": new}).status_code == 403
    assert a.post("/api/password", json={"old": PW, "new": "password1"}).status_code == 422
    r = a.post("/api/password", json={"old": PW, "new": new})
    assert r.status_code == 200 and r.json()["name"] == "ann" and new not in r.text
    assert a.get("/api/me").status_code == 200 and b.get("/api/me").status_code == 401
    b.cookies.set(server.COOKIE, old)
    assert b.get("/api/me").status_code == 401
    b = practice.client()
    assert b.post("/api/login", json={"name": "ann", "password": PW}).status_code == 401
    assert b.post("/api/login", json={"name": "ann", "password": new}).status_code == 200
    assert a.post("/api/logout-all").status_code == 200
    assert a.get("/api/me").status_code == b.get("/api/me").status_code == 401


def test_only_the_pages_own_script_may_run(practice):
    r = practice.client().get("/")
    policies = [v for k, v in r.headers.multi_items() if k == "content-security-policy"]
    own = [p for p in policies if "sha256-" in p]
    assert len(own) == 1 and "unsafe-inline" not in own[0]
    script = re.search(r"<script>(.*?)</script>", r.content.decode().replace("\r\n", "\n"), re.S).group(1)
    assert base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() in own[0]


def test_deletion_cuts_the_link_to_the_invite(practice, monkeypatch):
    monkeypatch.setenv("RG_INVITES", "1")
    code, a = codes()[0], practice.client()
    join(a, "ann", code)
    with db.tx(True) as c:
        c.execute("UPDATE players SET referred_by = id")
    assert a.post("/api/delete", json={"password": PW}).status_code == 200
    with db.tx() as c:
        assert c.execute("SELECT used_by FROM invites").fetchone()[0] == 0
        assert c.execute("SELECT referred_by FROM players").fetchone()[0] is None
    assert join(practice.client(), "bob", code).status_code == 403                        # and the code stays used


def test_settling_while_paused_is_not_an_error(practice, capsys):
    manage.main(["bots", "3"])
    manage.main(["pause"])
    assert manage.main(["settle"]) == 0 and "settled day 1" in capsys.readouterr().out


def test_rename_keeps_reserved_names_reserved(practice):
    practice.client("ann")
    assert manage.main(["player", "ann", "--rename", "Admin"]) == 1
