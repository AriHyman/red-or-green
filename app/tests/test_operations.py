"""Corrections, checks, circuit breaker, account help, invites and the report."""
import sqlite3
import time

import blitz
import db
import manage
import market
import pytest
import report
import rules
import server
from conftest import PW, pick


def bal(c):
    return c.get("/api/me").json()["balance"]


def books():
    with db.tx() as c:
        return db.reconcile(c)


def test_ledger_is_append_only_and_two_sided(game):
    db.init("practice", 60)
    a = game.client("ann")
    pick(a, "green", 100, 2)
    db.settle(1)
    for sql in ("UPDATE ledger SET amount = 5", "DELETE FROM ledger"):
        with pytest.raises(sqlite3.IntegrityError, match="append only"):
            with db.tx(True) as c:
                c.execute(sql)
    with db.tx() as c:
        rows = [tuple(r) for r in c.execute("SELECT debit, credit, cents, reference FROM journal ORDER BY id")]
        assert rows[0] == ("bank", "player:1", 1_000_000, "1:1:1") and ("player:1", "fees", 1000, "1:1:1") in rows
        assert ("player:1", "lending", 400, "1:1:1") in rows and any("pool:green" in r[:2] for r in rows)
        assert c.execute("SELECT MIN(created) FROM journal").fetchone()[0] > time.time() - 60


def test_correct_a_wrong_price(game, capsys):
    """Day 2 was settled on a wrong number. After the fix every later balance is what it should have been."""
    good = list(game.data["pools"]["green"])
    game.data["pools"]["green"][61] = -30_000
    game.save()
    db.init("practice", 60)
    a, b = game.client("ann"), game.client("bob")
    for day in range(1, 5):
        pick(a, "green", 100, 2)
        pick(b, "red", 50, 1)
        db.settle(day)
    wrong, other = bal(a), bal(b)
    game.data["pools"]["green"] = good
    game.save()
    assert manage.main(["correct", "--day", "2"]) == 0 and "1 balances changed" in capsys.readouterr().out
    want, held = 1_000_000, None
    for i in range(4):
        want += sum(rules.settle_day(want, "green", 100, 4, good[60 + i], held, 2).values())
        held = "green"
    assert bal(a) == want != wrong and bal(b) == other and books() == []
    assert "corrected" in a.get("/api/day").json()["notice"]
    assert manage.main(["correct", "--day", "2"]) == 0 and bal(a) == want       # again changes nothing
    pick(a, "green", 100, 2)
    db.settle(5)
    assert books() == []


def test_correct_on_the_last_day_and_after(game):
    game.data["pools"]["green"][79] = -30_000
    game.save()
    db.init("practice", 60)
    a = game.client("ann")
    for day in range(1, 21):
        pick(a, "green")
        db.settle(day)
    before = a.get("/api/history").json()["rounds"][0]["end"]
    game.data["pools"]["green"][79] = 9_000
    game.save()
    assert db.correct(20) == 1
    assert bal(a) == 1_000_000 and a.get("/api/history").json()["rounds"][0]["end"] > before and books() == []
    pick(a, "green")
    db.settle(21)
    assert books() == []
    with pytest.raises(db.GameError, match="reset"):
        db.correct(20)


def test_reconcile_finds_a_planted_error(game):
    db.init("practice", 60)
    pick(game.client("ann"), "green")
    db.settle(1)
    assert books() == []
    with db.tx(True) as c:
        db.add_money(c, 1, 1, 1, "correction", 7)
    assert "player 1" in books()[0]


def test_bad_numbers_are_refused(game):
    db.init("practice", 60)
    for value in (99_999, -99_999, float("nan"), None, 12.5):
        old, game.data["pools"]["vol"][60] = game.data["pools"]["vol"][60], value
        game.save()
        with pytest.raises(db.GameError, match="looks wrong"):
            db.settle(1)
        game.data["pools"]["vol"][60] = old
    game.save()
    assert db.settle(1)


def test_circuit_breaker(game, capsys):
    game.at(2026, 12, 28, 9)
    db.init("live")
    a = game.client("ann")
    assert pick(a, "green").status_code == 200 and a.get("/health").json()["ok"]
    assert manage.main(["pause"]) == 0
    r = pick(a, "red")
    assert r.status_code == 409 and "paused" in r.json()["error"] and "paused" in a.get("/api/day").json()["paused"]
    assert a.post("/api/leave", json={}).json()["pick"] is None             # leaving always works
    manage.main(["resume"])
    assert pick(a, "red").status_code == 200
    assert manage.main(["void", "--day", "1"]) == 0
    d = a.get("/api/day").json()
    assert d["pick"] is None and "cancelled" in d["notice"] and bal(a) == 1_000_000
    manage.main(["notice"])
    assert a.get("/api/day").json()["notice"] is None
    game.at(2026, 12, 30, 17)                                               # two closed days without prices: still normal
    assert a.get("/health").status_code == 200 or a.get("/health").json()["waiting"] > db.LATE_DAYS
    game.at(2027, 1, 4, 17)
    assert a.get("/health").status_code == 503 and a.head("/health").status_code == 503
    assert "late" in pick(a, "red").json()["error"]


def test_closing_the_first_day_and_undo(game):
    game.at(2026, 12, 28, 9)
    db.init("live")
    a = game.client("ann")
    assert a.get("/api/day").json()["date"] == "2026-12-29"
    assert manage.main(["closed", "20261229"]) == 0
    d = a.get("/api/day").json()
    assert (d["day"], d["date"]) == (1, "2026-12-30")
    assert manage.main(["closed", "20261231"]) == 0 and manage.main(["closed", "20261231", "--undo"]) == 0
    assert manage.main(["closed", "20261231", "--undo"]) == 1


def test_leave_is_free_and_staying_is_free(game):
    db.init("practice", 60)
    a = game.client("ann")
    pick(a, "vol", 100, 1)
    db.settle(1)
    after = bal(a)
    assert a.get("/api/day").json()["held"] == {"pool": "vol", "position": 1.0}
    pick(a, "vol", 100, 1)
    db.settle(2)
    assert a.get("/api/day").json()["last"]["me"]["trade_cost"] == 0         # stayed
    before = bal(a)
    pick(a, "red")
    a.post("/api/leave", json={"day": 3})
    db.settle(3)
    assert bal(a) == before and after != before                              # a day in cash costs nothing
    pick(a, "vol", 100, 1)
    db.settle(4)
    assert a.get("/api/day").json()["last"]["me"]["trade_cost"] == rules.cents(rules.TRADE_RATE * before)


def test_accounts_invites_names(game, monkeypatch, capsys):
    db.init("practice", 60)
    a = game.client("ann")
    for name in ("nocall_2", "admin", "Bot_001", "The_Market", "support"):
        assert a.post("/api/signup", json={"name": name, "password": PW, "adult": True}).status_code == 422
    assert manage.main(["player", "ann", "--reset"]) == 0
    word = capsys.readouterr().out.split(": ")[1].strip()
    login = lambda n, w: game.client().post("/api/login", json={"name": n, "password": w}).status_code
    assert a.get("/api/me").status_code == 401 and login("ann", PW) == 401 and login("ann", word) == 200
    assert manage.main(["player", "ann", "--rename", "anna"]) == 0 and login("anna", word) == 200
    assert manage.main(["player", "anna", "--suspend"]) == 0 and login("anna", word) == 403
    assert manage.main(["player", "anna", "--allow"]) == 0 and login("anna", word) == 200
    assert manage.main(["player", "nobody", "--reset"]) == 1
    capsys.readouterr()
    monkeypatch.setenv("RG_INVITES", "1")
    assert manage.main(["invite", "1"]) == 0
    code = capsys.readouterr().out.strip()
    join = lambda n, **k: game.client().post("/api/signup", json={"name": n, "password": PW, "adult": True, **k}).status_code
    assert a.get("/api/config").json()["invites"] is True
    assert [join("carl"), join("carl", code="nope"), join("carl", code=code), join("dora", code=code)] == [403, 403, 200, 403]


def test_a_stranger_cannot_lock_a_player_out(game):
    db.init("practice", 60)
    game.client("ann")
    bad = game.client(host="10.0.0.9")
    codes = [bad.post("/api/login", json={"name": "ann", "password": "wrong one"}).status_code for _ in range(12)]
    assert codes[-1] == 429
    assert game.client(host="10.0.0.8").post("/api/login", json={"name": "ann", "password": PW}).status_code == 200


def test_busy_database_says_try_again(game, monkeypatch):
    db.init("practice", 60)
    a = game.client("ann")

    def locked(*x):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(db, "make_pick", locked)
    assert pick(a).status_code == 503


def test_backup_and_restore(game, tmp_path, monkeypatch):
    db.init("practice", 60)
    a = game.client("ann")
    pick(a, "green")
    db.settle(1)
    want, out = bal(a), str(tmp_path / "copy.db")
    assert manage.main(["backup", out]) == 0 and manage.main(["backup", out]) == 1
    db.settle(2)
    monkeypatch.setenv("RG_DB", out)
    assert bal(a) == want and books() == []


def test_boards_and_badges(game):
    game.data["spy"][60:66] = [-3000, -1500, 500, 500, 500, 500]
    game.data["pools"]["red"][60:66] = [200] * 6
    game.data["pools"]["green"][60:66] = [-9000, 900, 900, 900, 900, 900]
    game.save()
    db.init("practice", 60)
    calm, wild, idle, sniper = (game.client(n) for n in ("calm", "wild", "idle", "sniper"))
    for day in range(1, 7):
        pick(calm, "red", 100, 1)
        pick(wild, "green", 100, 3)
        if day != 2:
            pick(sniper, "red", 10, 1)
        db.settle(day)
    rows = lambda by: {r["name"]: r for r in calm.get(f"/api/leaderboard?by={by}").json()["rows"]}
    assert rows("steady")["calm"]["rank"] == 1 and rows("return")["wild"]["rank"] == 3
    assert rows("steady")["wild"]["drop"] > .2 > rows("steady")["calm"]["drop"]
    assert all(rows(b)["idle"]["rank"] is None for b in ("skill", "return", "steady"))
    assert calm.get("/api/leaderboard?by=x").status_code == 422
    assert {"id": "crash", "count": 1} in calm.get("/api/history").json()["badges"]
    assert {"id": "cash", "count": 1} in sniper.get("/api/history").json()["badges"]
    assert idle.get("/api/history").json()["badges"] == []


# ---- Blitz ----

@pytest.fixture
def history_file(game, monkeypatch):
    monkeypatch.setenv("RG_DATA", str(market.DEFAULT_DATA))
    market._cache.clear()
    db.init("practice", 60)
    return market.load()


def go(c, s, pool="green", stake=100, leverage=1):
    r = c.post("/api/blitz/move", json={"run": s["run"], "day": s["day"]["day"], "pool": pool, "stake": stake, "leverage": leverage})
    assert r.status_code == 200, r.text
    return r.json()


def test_blitz_without_an_account(game, history_file):
    data, a = history_file, game.client()
    s = a.post("/api/blitz", json={"days": 5}).json()
    with db.tx() as c:
        start = c.execute("SELECT start FROM blitz_runs").fetchone()[0]
    assert s["day"]["length"] == 5 and s["day"]["last10"] == data["spy"][start - 10:start] and s["reveal"] is None
    want, held = 1_000_000, None
    for i in range(5):
        text = str({k: v for k, v in s.items() if k != "run"})
        assert not any(d in text for d in data["dates"][start - 12:start + 8]) and "start" not in s
        assert s["day"]["pg"] == data["pg"][start + i]
        s = go(a, s, "green", 100, 2)
        want += sum(rules.settle_day(want, "green", 100, 4, data["pools"]["green"][start + i], held, 2).values())
        held = "green"
        assert s["me"]["balance"] == want
    assert s["done"] and s["reveal"]["from"] == data["dates"][start] and s["reveal"]["to"] == data["dates"][start + 4]
    assert a.post("/api/blitz/move", json={"run": s["run"], "day": 5, "pool": "red"}).status_code == 409
    # Kept after signing up, never part of the season.
    a.post("/api/signup", json={"name": "ann", "password": PW, "adult": True, "run": s["run"]})
    assert a.get("/api/blitz/mine").json()[0]["end"] == want and bal(a) == 1_000_000 and books() == []


def test_blitz_challenge_uses_the_same_days(game, history_file):
    ann, bob = game.client("ann"), game.client()
    s = ann.post("/api/blitz", json={}).json()
    while not s["done"]:
        s = go(ann, s, "red" if s["day"]["n"] % 2 else None)
    code = s["reveal"]["code"]
    t = bob.post("/api/blitz", json={"code": code}).json()
    assert t["day"]["last10"][-1] is not None
    while not t["done"]:
        t = go(bob, t, "red" if t["day"]["n"] % 2 else None)
    assert t["me"]["balance"] == s["me"]["balance"] and t["reveal"]["from"] == s["reveal"]["from"]
    assert t["reveal"]["rival"] == {"name": "ann", "result": round(s["me"]["balance"] / 1e6 - 1, 4)}
    assert t["history"]["round"]["spy"] == s["history"]["round"]["spy"]
    assert bob.post("/api/blitz", json={"code": "nope"}).status_code == 404
    assert ann.post("/api/blitz", json={"pack": True}).status_code == 403
    for n in ("bob", "cat"):
        game.client().post("/api/signup", json={"name": n, "password": PW, "adult": True, "ref": code})
    assert ann.get("/api/me").json()["referrals"] == 2
    assert ann.post("/api/blitz", json={"pack": True}).status_code == 200


def test_every_blitz_story_fits_its_dates(history_file):
    dates = history_file["dates"]
    assert len(blitz.EVENTS) >= 12
    for event in blitz.ALL:
        assert event[0] in dates and "\u2014" not in event[2] and "S&P" not in event[2]
    move = lambda d: history_file["spy"][dates.index(d)]
    assert move("20081013") > 10_000 and move("20200316") == min(history_file["spy"]) and move("20241106") > 2_000
    assert move("20181226") > 4_500 and move("20250409") > 9_000 and move("20180205") < -4_000 and move("20161109") > 0
    seen = set()
    with db.tx(True) as c:
        for _ in range(400):
            r = c.execute("SELECT * FROM blitz_runs WHERE id = ?", (blitz.begin(c, 5 if len(seen) % 2 else 20),)).fetchone()
            day = blitz.ALL[r["event"]][0]
            assert r["event"] < len(blitz.EVENTS) and dates[r["start"]] <= day <= dates[r["start"] + r["days"] - 1]
            seen.add(r["event"])
    assert len(seen) == len(blitz.EVENTS)


def test_report(game, monkeypatch, tmp_path):
    db.init("practice", 60)
    a, b = game.client("ann"), game.client("bob")
    db.run_bots(5)
    for day, pool in enumerate(("green", "green", "red", "vol"), 1):
        pick(a, pool, 100, 2)
        if day == 1:
            pick(b, "red", 50, 1)
        db.settle(day)
    with db.tx(True) as c:
        d = report.collect(c)
        revenue = sum(db.revenue(c)["players"].values())
    assert d["accounts"] == d["activated"] == 2 and d["retention"] == {1: (1, 2), 7: (0, 0), 14: (0, 0), 20: (0, 0)}
    assert d["pools"] == {"green": 2, "red": 2, "vol": 1, "cash": 3} and d["leverage"] == {1.0: 1, 2.0: 4}
    assert d["switches_a_week"] == 2.0                                   # 2 switches in 4 days plus 1 day: 5 days is 1 week
    m = d["money"]["all"]
    assert round((m["fees"] + m["borrowing"]) * 100) == revenue and m["player_days"] == 5
    assert d["problems"] == [] and d["quit"] == []
    assert "no retention claim" in report.verdict(d)
    out = tmp_path / "r.html"
    assert manage.main(["report", "--html", str(out)]) == 0 and "Red or Green report" in out.read_text(encoding="utf-8")


def test_beta_report_counts_a_test_group(game, monkeypatch, capsys):
    """Exact counts for one group: people who delete their account stay in the count, other groups do not mix in."""
    monkeypatch.setenv("RG_INVITES", "1")
    db.init("practice", 60)
    manage.main(["invite", "4", "--cohort", "main", "--compare"]); manage.main(["invite", "1", "--cohort", "usability"])
    codes = capsys.readouterr().out.split()
    who, flows = {}, []
    for name, code in zip(("ann", "bob", "cat", "dan"), (*codes[:3], codes[4])):
        c = who[name] = game.client()
        r = c.post("/api/signup", json={"name": name, "password": PW, "adult": True, "code": code})
        assert r.status_code == 200, r.text
        flows.append(r.json()["flow"])
    for day in range(1, 26):
        pick(who["ann"], "green"); pick(who["dan"], "red")
        if day == 1:
            pick(who["bob"], "red"); pick(who["cat"], "vol")
        db.settle(day)
    assert who["cat"].post("/api/delete", json={"password": PW}).status_code == 200
    with db.tx() as c:
        d, everyone = report.collect(c, cohort="main"), report.collect(c)
        want = dict(c.execute("SELECT flow, COUNT(*) FROM invites WHERE cohort = 'main' GROUP BY flow").fetchall())
    assert want == {"simple": 2, "open": 2} and flows[3] == "simple" and set(flows[:3]) == {"simple", "open"}
    assert (d["accounts"], d["deleted"], d["activated"]) == (3, 1, 2) and everyone["accounts"] == 4
    assert d["retention"] == {1: (1, 3), 7: (1, 3), 14: (1, 3), 20: (1, 3)} and d["second_season"] == (1, 3)
    assert d["invites"]["made"] == 4 and d["invites"]["used"] == 3 and d["seasons"] == 2
    assert d["by_pool"]["green"]["picks"] == 25 and d["by_pool"]["red"] == {**d["by_pool"]["red"], "picks": 1, "players": 1}
    assert sum(f["accounts"] for f in d["flows"].values()) == 3 and "no retention claim" in report.verdict(d)
    assert [(q["last_seen_day"], q["last_pool"]) for q in d["quit"]] == [(1, "red")]
    assert "1 of 3" in report.text(d) and "true rate likely" in report.text(d)


def test_gate_needs_a_hundred_people():
    d = {"switches_a_week": 1.5, "challenge_senders": 6}
    assert "no retention claim" in report.verdict({**d, "retention": {14: (60, 99)}})
    assert report.verdict({**d, "retention": {14: (30, 100)}}).startswith("Pass")
    assert report.verdict({**d, "retention": {14: (29, 100)}}).startswith("Not yet")


def test_links_and_failures_are_counted(game):
    db.init("practice", 60)
    a, b = game.client("ann"), game.client("bob")
    z = a.post("/api/blitz", json={"days": 5}).json()
    assert a.post("/api/blitz/shared", json={"run": z["run"]}).status_code == 200      # not finished yet, so not counted
    for day in range(1, 6):
        z = a.post("/api/blitz/move", json={"run": z["run"], "day": day, "pool": None}).json()
    a.post("/api/blitz/shared", json={"run": z["run"]}); a.post("/api/blitz/shared", json={"run": z["run"]})
    for c in (a, b):                                                                   # playing your own link does not count
        c.post("/api/blitz", json={"code": z["reveal"]["code"]})
    manage.main(["void", "--day", "1"]); manage.main(["pause"])
    with db.tx() as c:
        d = report.collect(c)
    assert (d["invites"]["links_copied"], d["invites"]["links_played"], d["challenge_senders"]) == (1, 1, 1)
    lines = " ".join(d["failures"])
    assert "cancelled day 1" in lines and "paused" in lines and "2 of 3 Blitz games were not finished" in lines


def test_fourth_pool_is_the_market(game):
    db.init("practice", 60)
    a = game.client("ann")
    pick(a, "nocall", 100, 1)
    db.settle(1)
    last = a.get("/api/day").json()["last"]
    assert last["pools"]["nocall"] == last["spy"] == game.data["spy"][60]


def test_pools_say_what_holding_them_did(game):
    db.init("practice", 60)
    s = game.client("ann").get("/api/day").json()["stats"]
    want = 1.0
    for x in game.data["pools"]["red"]:
        want *= 1 + x / 1e5
    assert s["red"]["held"] == round(100 * (want ** (252 / 200) - 1), 1)


def test_version_2_database_keeps_everything(game, tmp_path):
    db.init("practice", 60)
    a = game.client("ann")
    pick(a, "green"); db.settle(1)
    import sqlite3
    c = sqlite3.connect(tmp_path / "game.db", isolation_level=None)
    for table, column in (("players", "cohort"), ("players", "flow"), ("invites", "cohort"), ("invites", "flow"), ("blitz_runs", "shared")):
        c.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
    c.execute("DROP TABLE events"); c.execute("PRAGMA user_version = 2"); c.close()
    before = a.get("/api/me")                                                          # still the old shape until the next check
    db._migrated.clear()
    me = a.get("/api/me").json()
    assert me["name"] == "ann" and me["flow"] == "simple" and me["balance"] != rules.START_CENTS and before is not None
    with db.tx() as c:
        assert db.reconcile(c) == [] and c.execute("PRAGMA user_version").fetchone()[0] == db.VERSION


def test_suspended_player_is_off_the_board(game):
    db.init("practice", 60)
    a, _ = game.client("ann"), game.client("bob")
    manage.main(["player", "bob", "--suspend"])
    assert "bob" not in {r["name"] for r in a.get("/api/leaderboard").json()["rows"]}
    assert server.TAKEN.match("nocall") and not server.TAKEN.match("moderna")
