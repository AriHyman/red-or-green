"""The "market is home" season: the balance holds the market, a call goes on top, moving is free. Amounts worked out by hand."""
import db
import market
import pytest
import rules
from conftest import pick


@pytest.fixture
def home(game, monkeypatch):
    monkeypatch.setenv("RG_GAME", "home")
    db.init("practice", 50)
    return game


def test_hand_worked_days():
    day = lambda *a, **k: rules.settle_day(1_000_000, *a, **k)
    # $10,000, market +1% = 100.00. Half in green at 1x, call +0.6% of 5,000 = 30.00. No fee.
    assert day("green", 50, 2, 600, market=1000) == {"trade_cost": 0, "borrow_cost": 0, "pool_result": 13_000}
    # Market -2% = -200.00, red +2% on half = +100.00.
    assert day("red", 50, 2, 2000, market=-2000)["pool_result"] == -10_000
    # No call: exactly the market.
    assert day("nocall", 100, 2, 0, market=-1234) == {"trade_cost": 0, "borrow_cost": 0, "pool_result": -12_340}
    # 2x on half: call 5,000 x 2 x 1% = 100.00, borrowing 0.04% of 5,000 = 2.00, market 0.
    assert day("vol", 50, 4, 1000, market=0) == {"trade_cost": 0, "borrow_cost": -200, "pool_result": 10_000}
    # A call never costs more than the money behind it: half in, so -5,000, and the market takes its own 1%.
    assert sum(day("green", 50, 6, -50_000, market=-1000).values()) == -500_000 - 10_000
    assert sum(day("green", 100, 6, -50_000, market=-1000).values()) == -1_000_000


def test_no_call_follows_the_market_and_is_not_a_visit(home):
    a, b = home.client("ann"), home.client("bob")
    pick(a, "green", 50, 1)
    db.settle(1)
    spy = home.data["spy"][50]
    want = rules.spy_path(rules.START_CENTS, [spy])[1]
    assert b.get("/api/me").json()["balance"] == want
    call = home.data["home"]["pools"]["green"][50]
    assert a.get("/api/me").json()["balance"] == want + rules.cents(rules.F(rules.START_CENTS * call, 2 * rules.UNIT))
    import report
    with db.tx() as c:
        assert db.reconcile(c) == []
        d = report.collect(c)
    assert d["activated"] == 1                       # bob never made a pick
    rows = a.get("/api/leaderboard?by=return").json()["rows"]
    assert {r["name"]: r["rank"] for r in rows}["bob"] is None
    day = b.get("/api/day").json()
    assert day["home"] and day["last"]["me"]["pool"] == "nocall"


def test_a_whole_season_of_no_calls_equals_the_market(home):
    a = home.client("ann")
    for d in range(1, 20):
        db.settle(d)
    with db.tx() as c:
        assert db.reconcile(c) == []
    path = rules.spy_path(rules.START_CENTS, home.data["spy"][50:69])
    assert a.get("/api/me").json()["balance"] == path[-1]
    db.settle(20)                                    # season over: back to the start, and no win for someone who never played
    assert a.get("/api/me").json()["balance"] == rules.START_CENTS and a.get("/api/me").json()["won"] == 0


def test_correction_works_in_a_home_season(home):
    a = home.client("ann")
    pick(a, "red", 50, 2)
    db.settle(1)
    db.settle(2)
    home.data["spy"][50] += 500
    home.data["home"]["pools"]["red"][50] -= 400
    home.save()
    assert db.correct(1) == 1
    with db.tx() as c:
        assert db.reconcile(c) == []


def test_blitz_home_and_old_season_side_by_side(game, monkeypatch):
    db.init("practice", 50)                          # an old season keeps its own rule
    monkeypatch.setenv("RG_GAME", "home")
    import blitz
    monkeypatch.setattr(blitz, "ALL", [(game.data["dates"][100 + 3 * i], "t", "s") for i in range(len(blitz.ALL))])
    c = game.client()
    z = c.post("/api/blitz", json={"days": 5}).json()
    assert z["day"]["home"]
    z = c.post("/api/blitz/move", json={"run": z["run"], "day": 1, "pool": None}).json()
    assert z["me"]["balance"] == z["history"]["round"]["spy"][-1] != rules.START_CENTS
    a = game.client("ann")
    db.settle(1)
    assert a.get("/api/me").json()["balance"] == rules.START_CENTS and not a.get("/api/day").json()["home"]
