"""Leaderboard skill score. Expected values are worked out by hand from the rule, not from rules.py."""
import random
import sqlite3
import time

import db
import market
import pytest
import rules
from conftest import pick


def rows(c):
    return {r["name"]: r for r in c.get("/api/leaderboard").json()["rows"]}


def days(game, spy, pg, pv):
    """Practice starts at 60: put these days there."""
    n = len(spy)
    game.data["spy"][60:60 + n], game.data["pg"][60:60 + n], game.data["pv"][60:60 + n] = spy, pg, pv
    game.save()


def test_hand_worked_score(game):
    days(game, [500, -500, 1000, 0, -999], [56, 60, 55, 57, 55], [10, 20, 46, 30, 33])
    db.init("practice", 60)
    a = game.client("ann")
    plan = [("green", 50, 1), ("red", 100, 3), ("vol", 10, 1), ("red", 20, 2), ("nocall", 100, 1)]
    for day, p in enumerate(plan, 1):
        pick(a, *p)
        db.settle(day)
    # Right 1 - .56, right 1 - (1 - .60), right 1 - .46, flat day wrong 0 - .43, no call 0: .44 + .60 + .54 - .43
    r = rows(a)
    assert (r["ann"]["score"], r["ann"]["right"], r["ann"]["calls"]) == (1.15, 3, 4)
    for name in ("The market",):
        assert r[name]["score"] is None and r[name]["rank"] is None and r[name]["round_return"] != 0


def test_changed_pick_and_missing_chance(game):
    days(game, [500, 500, 500, 500], [70, None, None, None], [10, None, None, None])
    db.init("practice", 60)
    a = game.client("ann")
    pick(a, "red")
    pick(a, "green")                                # the chance follows the change: 1 - .70
    db.settle(1)
    assert rows(a)["ann"]["score"] == 0.30
    for day, (pool, total) in enumerate((("green", 0.75), ("red", 0.30), ("vol", 0.05)), 2):
        pick(a, pool)                               # long-run shares: + .45, - .45, - .25
        db.settle(day)
        assert rows(a)["ann"]["score"] == total
    with db.tx() as c:
        assert [r[0] for r in c.execute("SELECT chance FROM picks ORDER BY day")] == [70, None, None, None]


def test_stake_and_leverage_do_not_matter_and_ties(game):
    db.init("practice", 60)
    zed, amy, bob, cat = (game.client(n) for n in ("zed", "amy", "bob", "cat"))
    for p in ("vol", "red"):
        game.data["pools"][p][60:62] = [300, 300] if p == "vol" else [900, 900]
    days(game, [-1500, -1500], [55, 55], [45, 45])  # red and vol are both right at 45%
    for day in (1, 2):
        pick(zed, "red", 10, 1)
        pick(amy, "red", 100, 3)
        pick(bob, "vol", 100, 3)
        db.settle(day)
    r = rows(zed)
    assert r["zed"]["score"] == r["amy"]["score"] == r["bob"]["score"] == 1.10 and r["cat"]["score"] == 0 and r["cat"]["rank"] is None
    # Red paid more at 1x than vol, although bob's own balance grew more than zed's. Same picks: by name.
    assert [r[n]["rank"] for n in ("amy", "zed", "bob")] == [1, 2, 3]
    assert r["bob"]["round_return"] > r["zed"]["round_return"]


def test_always_green_is_worth_nothing():
    rng = random.Random(3)
    n = 40_000
    total = sum(rules.score_points("green", 300 if rng.random() < .55 else -300, 55) for _ in range(n)) / 100
    assert abs(total / n * 20) < 0.25               # about zero per 20-day round
    spy = market.json.load(open(market.DEFAULT_DATA))
    real = sum(rules.score_points("green", s, g) for s, g in zip(spy["spy"], spy["pg"])) / 100
    assert abs(real / len(spy["spy"]) * 20) < 0.25


def test_finished_round(game):
    db.init("practice", 60)
    days(game, [500] * 21, [55] * 21, [20] * 21)
    a = game.client("ann")
    for day in range(1, 22):
        if day != 5:
            pick(a, "green" if day < 11 else "nocall", 100, 2)
        db.settle(day)
    h = a.get("/api/history").json()
    [r] = h["rounds"]
    assert (r["score"], r["right"], r["calls"]) == (4.05, 9, 9)       # 9 x .45
    with db.tx() as c:
        paid = c.execute("SELECT -SUM(amount) FROM ledger WHERE day <= 20 AND kind IN "
                         "('trade_cost','borrow_cost')").fetchone()[0]
    assert r["costs"] == paid > 1000
    assert rows(a)["ann"]["score"] == 0             # new round, one day with no call


def test_live_chance_comes_from_next(game):
    game.at(2026, 12, 28, 9)
    db.init("live")
    a = game.client("ann")
    pick(a, "red")
    game.data["next"] = {"date": "20261229", "pg": 56, "pv": 31}
    game.save()
    seen = []
    with db.tx() as c:
        seen.append(c.execute("SELECT chance FROM picks").fetchone()[0])
    db.run_bots(30)
    pick(a, "red")
    with db.tx() as c:
        seen.append(c.execute("SELECT chance FROM picks WHERE player_id = 1").fetchone()[0])
        bots = {(r["pool"], r["chance"]) for r in c.execute("SELECT * FROM picks WHERE player_id > 1")}
    assert seen == [None, 44] and bots <= {("green", 56), ("red", 44), ("vol", 31), ("nocall", None)} and len(bots) > 1


def test_old_database_is_upgraded(game):
    """A database from before the new fee rules: one player who already paid the old 0.25% and picked."""
    path = db.os.environ["RG_DB"]
    c = sqlite3.connect(path)
    c.executescript("""
        CREATE TABLE settings(id INTEGER PRIMARY KEY, mode TEXT, start INTEGER, day INTEGER, closed TEXT DEFAULT '[]');
        CREATE TABLE players(id INTEGER PRIMARY KEY, name TEXT, name_key TEXT UNIQUE, salt BLOB, pw_hash BLOB, is_bot INTEGER DEFAULT 0,
          life INTEGER DEFAULT 1, deleted INTEGER DEFAULT 0);
        CREATE TABLE sessions(token_hash TEXT PRIMARY KEY, player_id INTEGER, expires INTEGER);
        CREATE TABLE picks(player_id INTEGER, life INTEGER, day INTEGER, pool TEXT, stake INTEGER, half_lev INTEGER, PRIMARY KEY(player_id, day));
        CREATE TABLE ledger(id INTEGER PRIMARY KEY, player_id INTEGER, life INTEGER, day INTEGER,
          kind TEXT CHECK(kind IN ('start','entry_fee','trade_cost','borrow_cost','pool_result')), amount INTEGER, UNIQUE(player_id, life, day, kind));
        CREATE TABLE results(day INTEGER PRIMARY KEY, spy INTEGER, green INTEGER, red INTEGER, vol INTEGER, nocall INTEGER);
        CREATE TABLE round_wins(round INTEGER, player_id INTEGER, PRIMARY KEY(round, player_id));
        INSERT INTO settings VALUES(1, 'practice', 60, 1, '[]');
        INSERT INTO players(id, name, name_key) VALUES(1, 'Ann', 'ann'), (2, 'Bob', 'bob');
        INSERT INTO picks VALUES(1, 1, 1, 'green', 50, 2);
        INSERT INTO ledger(player_id, life, day, kind, amount) VALUES(1,1,1,'start',100000), (1,1,1,'entry_fee',-250), (2,1,1,'start',100000);""")
    c.commit()
    c.close()
    db._migrated.clear()                            # as after a restart
    with db.tx() as c:
        assert [db.balance(c, i, 1) for i in (1, 2)] == [1_000_000] * 2
        assert db.day_json(c, 1)["pick"] == {"pool": "green", "stake": 50, "leverage": 1.0}
        assert c.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] == 5
    assert db.settle(1)
    with db.tx() as c:
        assert db.reconcile(c) == []
        assert db.balance(c, 1, 1) == 1_000_000 - 250 + 5 * game.data["pools"]["green"][60]


def test_fast_with_1000_players(game):
    db.init("practice", 60)
    db.run_bots(1000, random.Random(1))
    for day in range(1, 20):
        db.settle(day)
        db.run_bots(0, random.Random(day))
    with db.tx() as c:
        t = time.perf_counter()
        assert db.leaderboard_json(c, 1)["players"] == 1000
        assert time.perf_counter() - t < 0.5
