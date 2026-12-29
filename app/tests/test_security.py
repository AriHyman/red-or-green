import json
import re

import db
import pytest
import server
from conftest import PW, pick

J = {"content-type": "application/json"}


@pytest.fixture
def practice(game):
    db.init("practice", 50)
    return game


def test_accounts(practice):
    a = practice.client()
    for u in ("me", "day", "history", "leaderboard"):
        assert a.get(f"/api/{u}").status_code == 401
    assert pick(a).status_code == 401 and a.post("/api/restart").status_code == 401
    r = a.post("/api/signup", json={"name": "Ann_1", "password": PW, "adult": True})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "max-age=2592000" in cookie and "secure" not in cookie
    assert r.json() == a.get("/api/me").json()
    b = practice.client()
    assert b.post("/api/signup", json={"name": "ann_1", "password": PW, "adult": True}).status_code == 409
    wrong = b.post("/api/login", json={"name": "Ann_1", "password": "not the password"})
    unknown = b.post("/api/login", json={"name": "nobody", "password": "not the password"})
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json()) == (401, {"error": "wrong name or password"})
    assert b.post("/api/login", json={"name": "ANN_1", "password": PW}).json()["name"] == "Ann_1"
    token = b.cookies[server.COOKIE]
    with db.tx() as c:
        assert token not in str([tuple(r) for r in c.execute("SELECT * FROM sessions")])
        assert PW not in str([tuple(r) for r in c.execute("SELECT * FROM players")])
    assert b.post("/api/logout").status_code == 200
    b.cookies.set(server.COOKIE, token)
    assert b.get("/api/me").status_code == 401 and a.get("/api/me").status_code == 200
    with db.tx(True) as c:
        c.execute("UPDATE sessions SET expires = 1")
    assert a.get("/api/me").status_code == 401


def test_secure_cookie(practice, monkeypatch):
    monkeypatch.setenv("RG_SECURE", "1")
    r = practice.client().post("/api/signup", json={"name": "ann", "password": PW, "adult": True})
    assert "secure" in r.headers["set-cookie"].lower() and "strict-transport-security" in r.headers


def test_bots_cannot_log_in(practice):
    db.run_bots(1)
    assert practice.client().post("/api/login", json={"name": "Bot_001", "password": ""}).status_code == 401


def test_origin(practice):
    a = practice.client("ann")
    for h in ({"origin": "https://evil.example"}, {"origin": "null"}, {"origin": "http://localhost:9"}, {"origin": "http://["},
              {"sec-fetch-site": "cross-site"}):
        assert a.post("/api/logout", headers=h).status_code == 403
    assert a.post("/api/logout", headers={"origin": "http://localhost"}).status_code == 200


def test_rate_limits(practice):
    practice.client("ann")
    b = practice.client()
    tries = [b.post("/api/login", json={"name": "ann", "password": "wrong wrong"}).status_code for _ in range(12)]
    assert tries == [401] * 10 + [429] * 2
    tries = [b.post("/api/login", json={"name": f"n{i}xx", "password": "wrong wrong"}).status_code for i in range(40)]
    assert tries[0] == 401 and tries[-1] == 429
    assert practice.client(host="10.0.0.9").post("/api/login", json={"name": "zed", "password": "wrong wrong"}).status_code == 401


def test_pick_validation(practice):
    a = practice.client("ann")
    raw = ['{"pool":"green","stake":%s,"leverage":1}' % x for x in
           ("NaN", "Infinity", "-Infinity", "1e999", "1" + "0" * 400, "5", "105", "12", "50.5", "-10", '"50"', "true", "null", "[50]")]
    raw += ['{"pool":"green","stake":50,"leverage":%s}' % x for x in ("NaN", "1e400", "0.5", "3.5", "1.25", "true", '"2"', "9" * 300)]
    raw += ['{"pool":"blue","stake":50,"leverage":1}', '{"stake":50,"leverage":1}', "[]", "nope", "", "[" * 4000,
            '{"pool":"green","stake":50,"leverage":1,"prize":1}', '{"pool":"green","stake":50,"leverage":1,"day":1%s}' % ("0" * 50)]
    for body in raw:
        r = a.post("/api/pick", content=body, headers=J)
        assert 400 <= r.status_code < 500 and set(r.json()) == {"error"}, (body[:60], r.status_code, r.text)
    assert a.post("/api/pick", content="x" * 5000, headers=J).status_code == 413
    assert a.get("/api/me").json()["fees"] == 0 and a.get("/api/day").json()["pick"] is None


def test_signup_validation(practice):
    a = practice.client()
    ok = {"name": "ann", "password": PW, "adult": True}
    for bad in ({"name": "ab"}, {"name": "a" * 21}, {"name": "a b c"}, {"name": "ann\n"}, {"name": "\u00e4nn\u00e4"}, {"name": "<b>x</b>"},
                {"name": 5}, {"password": "short"}, {"password": "x" * 201}, {"adult": False}, {"adult": "true"}, {"adult": 1},
                {"email": "a@b.c"}):
        r = a.post("/api/signup", json={**ok, **bad})
        assert r.status_code == 422 and PW not in r.text and "short" not in r.text, bad
    for text in ('{"name":"\\ud800","password":"\\ud800"}', '{"name":"x\' OR 1=1 --","password":"password1"}'):
        assert a.post("/api/login", content=text, headers=J).status_code == 401
    assert a.post("/api/signup", content='{"name":"sur","password":"\\ud800\\ud800aaaaaaa","adult":true}', headers=J).status_code == 200


def test_delete(practice):
    a, b = practice.client("ann"), practice.client("bob")
    pick(a, "nocall", 100, 2)
    db.settle(1)
    pick(a)
    with db.tx() as c:
        house = db.revenue(c)
    assert practice.client().post("/api/delete", json={"password": PW}).status_code == 401
    assert a.post("/api/delete", json={"password": "wrong wrong"}).status_code == 403
    assert a.post("/api/delete", json={"password": PW}).status_code == 200
    assert a.get("/api/me").status_code == 401
    assert "ann" not in b.get("/api/leaderboard").text and b.get("/api/leaderboard").json()["players"] == 1
    with db.tx() as c:
        assert db.revenue(c) == house
        assert "ann" not in "\n".join(c.connection.iterdump() if hasattr(c, "connection") else c.iterdump()).lower().replace("scannable", "")
        p = c.execute("SELECT * FROM players WHERE deleted").fetchone()
        assert p["name"] == "" and p["pw_hash"] is None and p["salt"] is None
        for t in ("sessions", "picks", "round_wins"):
            assert not c.execute(f"SELECT 1 FROM {t} WHERE player_id = ?", (p["id"],)).fetchone()
    for name in ("ann", p["name_key"], ""):
        assert practice.client().post("/api/login", json={"name": name, "password": PW}).status_code == 401
    db.settle(2)
    practice.client("ann")                                   # the name is free again
    codes = [b.post("/api/delete", json={"password": "wrong wrong"}).status_code for _ in range(11)]
    assert codes == [403] * 10 + [429]


def test_solo(practice, monkeypatch):
    a = practice.client("ann")
    assert a.post("/api/settle").status_code == 404
    monkeypatch.setenv("RG_SOLO", "1")
    assert a.get("/api/day").json()["solo"] is True
    assert practice.client().post("/api/settle").status_code == 401
    assert practice.client("far", host="10.0.0.9").post("/api/settle").status_code == 403
    assert a.post("/api/settle", headers={"host": "game.example"}).status_code == 403
    assert a.post("/api/settle", headers={"x-forwarded-for": "1.2.3.4"}).status_code == 403
    pick(a, "nocall")
    d = a.post("/api/settle").json()
    assert d["day"] == 2 and d["last"]["me"]["pool"] == "nocall"
    with db.tx(True) as c:
        c.execute("UPDATE settings SET mode = 'live', start = 20261229")
    assert a.post("/api/settle").status_code == 403 and "solo" not in a.get("/api/day").json()


def test_headers_docs_and_no_payment_paths(practice):
    a = practice.client()
    r = a.get("/api/me")
    assert "script-src 'self' 'unsafe-inline'" in r.headers["content-security-policy"] and r.headers["cache-control"] == "no-store"
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    for path in ("/docs", "/redoc", "/openapi.json", "/data.json", "/../data.json", "/state/game.db"):
        assert a.get(path).status_code == 404 and set(a.get(path).json()) == {"error"}
    paths = {r.path for r in server.app.routes}
    assert not re.search("deposit|withdraw|prize|pay|buy|shop", " ".join(paths))


def test_not_started(game):
    a = game.client()
    assert a.get("/api/me").status_code == 503 and a.get("/api/day").json() == {"error": "the season has not started"}
    assert a.post("/api/login", json={"name": "ann", "password": PW}).status_code == 503


def test_page(practice, tmp_path, monkeypatch):
    monkeypatch.setattr(server, "INDEX", tmp_path / "index.html")
    a = practice.client()
    assert a.get("/").status_code == 404
    (tmp_path / "index.html").write_text("<h1>hi</h1>")
    assert a.get("/").text == "<h1>hi</h1>"
