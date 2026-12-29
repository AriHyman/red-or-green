"""Expected cents here were worked out by hand from the written rules, not copied from rules.py output."""
import random
import threading
from decimal import ROUND_HALF_UP, Decimal as D

import db
import pytest
import rules
from conftest import pick


def total(parts):
    return sum(parts.values())


def test_hand_worked_days():
    # $1,000, green, all in at 1x, pool +1%. Trading 0.05% of 1,000 = 0.50, pool +10.00.
    assert rules.settle_day(100_000, "green", 100, 2, 1000) == {"trade_cost": -50, "borrow_cost": 0, "pool_result": 1000}
    # Same position held the day before: nothing added, no trading cost.
    assert rules.settle_day(100_000, "green", 100, 2, 1000, "green", 1) == {"trade_cost": 0, "borrow_cost": 0, "pool_result": 1000}
    # $1,000, red, half in at 3x, pool +2%. Position 1.5: trading 0.75. Borrowed 1,000: 0.40. Pool 1,500 x 2% = 30.
    assert rules.settle_day(100_000, "red", 50, 6, 2000) == {"trade_cost": -75, "borrow_cost": -40, "pool_result": 3000}
    # Yesterday 1.0 in red, today 1.5: only 0.5 added, trading 0.25.
    assert rules.settle_day(100_000, "red", 50, 6, 2000, "red", 1)["trade_cost"] == -25
    # Switching from green to red pays on the whole position. Making it smaller pays nothing.
    assert rules.settle_day(100_000, "red", 100, 2, 0, "green", 1)["trade_cost"] == -50
    assert rules.settle_day(100_000, "red", 50, 2, 0, "red", 1)["trade_cost"] == 0
    # Every pool charges the same way in. $400 in at 2x moves $800: 0.40, and borrows $400: 0.16. Pool 800 x -1.5% = -12.
    assert rules.settle_day(100_000, "vol", 40, 4, -1500) == {"trade_cost": -40, "borrow_cost": -16, "pool_result": -1200}
    assert rules.settle_day(100_000, "nocall", 100, 2, 0, "nocall", 1)["trade_cost"] == 0
    # 25% of $1,000 at 3x with a 50% fall loses 150% of $250 plus $0.20 of borrowing: $125.20 beyond the stake.
    assert rules.shortfall(100_000, 25, 6, -50_000) == 12_520 and rules.shortfall(100_000, 100, 4, -18_000) == 0


def test_loss_cap():
    # Half in at 3x with a 50% fall would lose 150% of the stake. The stake is $500, trading cost 0.75.
    assert total(rules.settle_day(100_000, "green", 50, 6, -50_000)) == -50_000 - 75
    assert total(rules.settle_day(100_000, "vol", 50, 6, -50_000)) == -50_000 - 75
    assert total(rules.settle_day(100_000, "green", 100, 6, -50_000)) == -100_000   # never below zero


def test_more_stake_or_leverage_moves_more():
    moves = [total(rules.settle_day(100_000, "nocall", s, 2, 1000, "nocall", 3)) for s in range(10, 101, 5)]
    assert moves == [s * 10 for s in range(10, 101, 5)]
    ups = [total(rules.settle_day(100_000, "nocall", 100, h, 1000, "nocall", 3)) for h in range(2, 7)]
    assert ups == [1000, 1480, 1960, 2440, 2920]


def ledger_ok():
    with db.tx() as c:
        for p in c.execute("SELECT * FROM players").fetchall():
            by_life = c.execute("SELECT life, SUM(amount) AS s FROM ledger WHERE player_id = ? GROUP BY life", (p["id"],)).fetchall()
            assert all(r["s"] >= 0 for r in by_life)
            assert dict(map(tuple, by_life))[p["life"]] == db.balance(c, p["id"], p["life"])


def test_settle_twice_and_two_at_once(game):
    db.init("practice", 50)
    a = game.client("ann")
    pick(a, "green", 100, 2)
    assert db.settle(1) is True
    before = a.get("/api/me").json()
    assert db.settle(1) is False
    assert a.get("/api/me").json() == before
    with pytest.raises(db.GameError):
        db.settle(5)
    pick(a, "red", 50, 1)
    done, gate = [], threading.Barrier(6)

    def go():
        gate.wait()
        done.append(db.settle(2))
    ts = [threading.Thread(target=go) for _ in range(6)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(done) == [False] * 5 + [True]
    with db.tx() as c:
        assert db.season(c)["day"] == 3
        assert c.execute("SELECT COUNT(*) FROM ledger WHERE day = 2 AND kind = 'pool_result'").fetchone()[0] == 1
    ledger_ok()


def test_failed_settle_changes_nothing(game, monkeypatch):
    db.init("practice", 50)
    a = game.client("ann")
    pick(a)
    before = a.get("/api/me").json()
    real = db.add_money
    monkeypatch.setattr(db, "add_money", lambda c, *x: (real(c, *x), 1 / 0))
    with pytest.raises(ZeroDivisionError):
        db.settle(1)
    monkeypatch.setattr(db, "add_money", real)
    assert a.get("/api/me").json() == before
    assert db.settle(1) is True


def test_200_players_40_days(game):
    """Everything recomputed with separate Decimal arithmetic straight from the rulebook."""
    db.init("practice", 60)
    rng, q = random.Random(7), lambda x: D(x).quantize(D(1), ROUND_HALF_UP)
    for p in rules.POOLS:                      # ordinary sized days, with one crash
        game.data["pools"][p] = [rng.randint(-4000, 4000) for _ in game.data["dates"]]
    game.data["pools"]["red"][75] = -45_000
    game.data["spy"] = game.data["pools"]["nocall"]
    game.save()
    with db.tx(True) as c:
        ids = [db.create_player(c, f"p{i}") for i in range(200)]
    bal, prev = {i: D(1_000_000) for i in ids}, {}
    house = D(0)
    for day in range(1, 40):
        today = {}
        with db.tx(True) as c:
            for i in ids:
                if rng.random() < .15:
                    continue
                for _ in range(rng.choice((1, 1, 2))):      # some change their mind
                    pool, stake, half = rng.choice(rules.POOLS), rng.randrange(10, 101, 5), rng.randint(2, 6)
                    db.make_pick(c, i, pool, stake, half)
                today[i] = pool, D(stake) / 100, D(half) / 2
        assert db.settle(day, force=True)
        for i, (pool, f, L) in today.items():
            r = D(game.data["pools"][pool][60 + day - 1]) / 100_000
            old = prev.get(i)
            had = old[1] * old[2] if old and old[0] == pool else D(0)
            added = max(D(0), f * L - had)
            house += q(bal[i] * D("0.0005") * added)
            house += q(bal[i] * f * (L - 1) * D("0.0004"))
            bal[i] = max(D(0), q(bal[i] * (1 + f * max(D(-1), L * r - D("0.0004") * (L - 1)) - D("0.0005") * added)))
        prev = today
        if day == 20:                          # a new season: everyone back to $10,000, and out of every pool
            bal, prev = {i: D(1_000_000) for i in ids}, {}
    with db.tx() as c:
        got = {r[0]: r[1] for r in c.execute("SELECT player_id, SUM(amount) FROM ledger GROUP BY player_id")}
        assert got == {i: int(b) for i, b in bal.items()}
        assert sum(db.revenue(c)["players"].values()) == int(house)
        assert c.execute("SELECT COUNT(*) FROM round_wins").fetchone()[0] >= 2
        assert db.reconcile(c) == []
        assert db.leaderboard_json(c, ids[0])["players"] == 200
    ledger_ok()
    db.settle(40)
    with db.tx() as c:
        assert {r[0] for r in c.execute("SELECT SUM(amount) FROM ledger GROUP BY player_id")} == {1_000_000}
        assert db.reconcile(c) == []
