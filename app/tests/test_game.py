import json
from datetime import date, datetime

import db
import manage
import market
import pytest
import rules
from conftest import fake_data, pick

GETS = ("/api/me", "/api/day", "/api/history", "/api/leaderboard")


def test_shapes_and_first_day(game):
    db.init("practice", 50)
    a = game.client("ann")
    assert a.get("/api/me").json() == {"name": "ann", "flow": "simple", "balance": 1_000_000, "fees": 0, "referrals": 0, "borrowed": 0, "right": 0, "calls": 0,
                                       "rounds": 0, "won": 0, "life": 1, "can_restart": False}
    d = a.get("/api/day").json()
    assert {"season", "day", "n", "length", "pg", "pv", "last10", "pools", "stats", "lock", "locked", "held", "pick",
            "last"} <= set(d)
    assert (d["season"], d["day"], d["n"], d["length"], d["lock"], d["locked"]) == ("practice", 1, 1, 20, None, False)
    assert d["last10"] == game.data["spy"][40:50] and d["held"] is None and d["pick"] is None and "solo" not in d
    d = pick(a, "green", 50, 1.5).json()
    assert d["pick"] == {"pool": "green", "stake": 50, "leverage": 1.5}
    assert d["pools"]["green"] == {"players": 1, "money": 500_000}     # half of $10,000
    pick(a, "red", 100, 2)                                             # changed, and nothing is charged before the day
    assert a.get("/api/me").json()["balance"] == 1_000_000
    db.settle(1)
    last = a.get("/api/day").json()["last"]
    r = game.data["pools"]["red"][50]
    # Position 2: trading 0.1% of $10,000 = $10. Borrowed $10,000 at 0.04% = $4.
    after = round(1_000_000 * (1 + 2 * r / 1e5 - .0004 - .001))
    assert last["me"] == {"pool": "red", "stake": 100, "leverage": 2.0, "before": 1_000_000, "after": after,
                          "trade_cost": 1000, "borrow_cost": 400}
    assert a.get("/api/day").json()["held"] == {"pool": "red", "position": 2.0}
    assert last["spy"] == game.data["spy"][50] and last["pools"]["vol"] == game.data["pools"]["vol"][50]
    h = a.get("/api/history").json()
    assert h["rounds"] == [] and h["round"]["me"] == [1_000_000, after] and h["round"]["n_start_day"] == 1
    assert h["round"]["days"][0] == {"day": 1, "spy": last["spy"], "pool": "red", "stake": 100, "leverage": 2.0,
                                     "before": 1_000_000, "after": after}
    db.settle(2)                                                       # no pick: balance stays
    d = a.get("/api/day").json()
    assert d["last"]["me"] is None and a.get("/api/me").json()["balance"] == after


def test_no_future_leak(game):
    db.init("practice", 60)
    a = game.client("ann")
    db.run_bots(5)
    for day in range(1, 26):
        texts = [pick(a, rules.POOLS[day % 4], 100, 1).text] + [a.get(u).text for u in GETS]
        i = 60 + day - 1
        hidden = [abs(x) for xs in (game.data["spy"], *game.data["pools"].values()) for x in xs[i:]]
        import re
        for t in texts:
            body = json.loads(t)
            money = json.dumps({k: v for k, v in body.items() if k not in ("round", "rounds", "rows", "pools", "balance")})
            for text in (money,):
                assert not {int(x) for x in re.findall(r"\d+", text)} & set(hidden)
            assert not any(d in t or f"{d[:4]}-{d[4:6]}-{d[6:]}" in t for d in game.data["dates"])
            assert "date" not in t.replace('"date":null', "") and "start_index" not in t
        # The parts skipped above hold balances. Their return fields must be settled days only.
        h = json.loads(texts[3])["round"]
        assert [x["spy"] for x in h["days"]] == game.data["spy"][60 + h["n_start_day"] - 1:i]
        assert len(h["me"]) == len(h["nocall"]) == len(h["spy"]) == len(h["days"]) + 1
        db.settle(day)
        db.run_bots()


def test_new_round_history_and_wins(game):
    game.data["pools"]["vol"] = [-50] * 200
    game.data["spy"] = [100] * 200
    game.save()
    db.init("practice", 60)
    a, b = game.client("ann"), game.client("bob")
    for day in range(1, 21):
        pick(a, "nocall")
        pick(b, "vol")
        db.settle(day)
    h = a.get("/api/history").json()
    start = 1_000_000
    assert a.get("/api/me").json()["balance"] == start                 # a new season starts level for everyone
    assert h["round"] == {"n_start_day": 21, "days": [], "me": [start], "nocall": [start], "spy": [start]}
    [r] = h["rounds"]
    # One fee of $5 on the way in, then 0.1% a day for 20 days, rounded to cents each day.
    end = start - 500 + 1000
    for _ in range(19):
        end = (end * 1001 + 500) // 1000
    assert (r["round"], r["start"], r["end"], r["nocall"], r["costs"]) == (1, start, end, end, 500)     # she held the fourth pool
    assert 1_020_100 <= r["spy"] <= 1_020_300
    assert [c.get("/api/me").json()["won"] for c in (a, b)] == [1, 0]
    me = b.get("/api/me").json()
    assert (me["rounds"], me["calls"], me["right"]) == (1, 20, 0)
    d = a.get("/api/day").json()
    assert (d["day"], d["n"], d["held"]) == (21, 1, None)
    board = a.get("/api/leaderboard").json()
    assert {r["kind"]: r["name"] for r in board["rows"]}["spy"] == "The market"
    assert all(r["round_return"] == 0 and r["balance"] == start and r["rank"] is None for r in board["rows"])
    with db.tx() as c:
        assert db.reconcile(c) == []


def test_leaderboard(game):
    db.init("practice", 60)
    db.run_bots(60)
    a = game.client("ann")
    pick(a, "red", 100, 3)
    for day in range(1, 4):
        db.settle(day)
        db.run_bots()
    b = a.get("/api/leaderboard").json()
    assert b["players"] == 61 and [r["name"] for r in b["rows"] if r["me"]] == ["ann"]
    assert {r["kind"] for r in b["rows"]} == {"player", "bot", "spy"}
    scores = [r["score"] for r in b["rows"] if r["rank"]]
    assert scores == sorted(scores, reverse=True) and [r["score"] for r in b["rows"][-1:]] == [None]
    assert len([r for r in b["rows"] if r["rank"]]) in (50, 51)
    assert "S&P" not in json.dumps(b)


def test_restart(game):
    db.init("practice", 60)
    a = game.client("ann")
    assert a.post("/api/restart").status_code == 409
    pick(a, "green", 100, 3)
    game.data["pools"]["green"][60] = -60_000
    game.save()
    with pytest.raises(db.GameError, match="looks wrong"):
        db.settle(1)
    db.settle(1, force=True)
    me = a.get("/api/me").json()
    assert me["balance"] == 0 and me["can_restart"]
    assert pick(a).status_code == 409
    me = a.post("/api/restart").json()
    assert (me["balance"], me["life"], me["fees"]) == (1_000_000, 2, 0)
    assert a.post("/api/restart").status_code == 409
    pick(a, "nocall")
    db.settle(2)
    h = a.get("/api/history").json()["round"]
    assert h["me"][:2] == [1_000_000, 0] and h["days"][1]["before"] == 1_000_000
    with db.tx() as c:
        assert c.execute("SELECT COUNT(DISTINCT life) FROM ledger").fetchone()[0] == 2
        assert c.execute("SELECT COUNT(*) FROM ledger WHERE kind = 'entry_fee'").fetchone()[0] == 0


def test_season_end(game):
    db.init("practice", 199)
    a = game.client("ann")
    assert pick(a).status_code == 200
    db.settle(1)
    d = a.get("/api/day").json()
    assert d["over"] and d["locked"] and d["pg"] is None and pick(a).status_code == 409
    with pytest.raises(db.GameError):
        db.settle(2)
    assert all(a.get(u).status_code == 200 for u in GETS)


# ---- live ----

def test_calendar_matches_real_days():
    dates = json.load(open(market.DEFAULT_DATA))["dates"]
    real = {d for d in dates if d >= "20190101"}
    d, mine = date(2018, 12, 31), set()
    while (d := market.step(d, 1, ("20250109",))) <= market.parse(dates[-1]):
        mine.add(d.strftime("%Y%m%d"))
    assert mine == real


def test_lock_times():
    lock = lambda *d: market.lock_time(date(*d)).replace(tzinfo=None)
    assert lock(2026, 12, 29) == datetime(2026, 12, 28, 15, 45)
    assert lock(2026, 12, 28) == datetime(2026, 12, 24, 12, 45)       # early close, long weekend
    assert lock(2026, 11, 30) == datetime(2026, 11, 27, 12, 45)       # day after Thanksgiving
    assert lock(2026, 1, 20) == datetime(2026, 1, 16, 15, 45)         # Martin Luther King Jr. Day
    assert lock(2026, 7, 6) == datetime(2026, 7, 2, 15, 45)           # July 3 is the holiday
    assert lock(2027, 3, 29) == datetime(2027, 3, 25, 15, 45)         # Good Friday
    assert market.lock_time(date(2026, 7, 14)).utcoffset().total_seconds() == -4 * 3600


def test_live_season(game):
    game.at(2026, 12, 28, 15, 44, 59)                                 # Monday
    db.init("live")
    a = game.client("ann")
    d = a.get("/api/day").json()
    assert d["lock"] == "2026-12-28T15:45:00-05:00" and d["season"] == "live" and d["pg"] is None
    assert pick(a, "nocall", 100, 1, day=1).status_code == 200
    game.at(2026, 12, 28, 15, 45)                                     # locked: a pick now is for the next day
    assert pick(a, "red", 100, 1, day=1).status_code == 409
    d = a.get("/api/day").json()
    assert (d["day"], d["pick"], d["lock"]) == (2, None, "2026-12-29T15:45:00-05:00")
    assert d["waiting"] == [{"day": 1, "pick": {"pool": "nocall", "stake": 100, "leverage": 1.0}}]
    pick(a, "green", 100, 1)
    with db.tx() as c:
        assert c.execute("SELECT pool FROM picks WHERE day = 1").fetchone()[0] == "nocall"
    with pytest.raises(db.GameError):
        db.settle(1)
    for k, x in (("dates", "20261228"), ("spy", 77), ("pg", 55), ("pv", 20)):
        game.data[k].append(x)
    for p in rules.POOLS:
        game.data["pools"][p].append(1000)
    row = {k: game.data[k] for k in ("dates", "spy", "pg", "pv")}
    row["dates"].append("20261229"), row["spy"].append(4321), row["pg"].append(55), row["pv"].append(20)
    for p in rules.POOLS:
        game.data["pools"][p].append(1000)
    game.save()
    with pytest.raises(db.GameError, match="closed"):                 # half a day of data is not a result
        db.settle(1)
    assert "4321" not in a.get("/api/day").text                       # present in the file, not settled
    game.at(2026, 12, 29, 16, 0)
    assert db.settle(1) and not db.settle(1)
    assert a.get("/api/me").json()["balance"] == 1_000_000 - 500 + 43_210       # the fourth pool is the market, up 4.321%
    d = a.get("/api/day").json()                                      # Thursday Dec 31 is open now
    assert (d["day"], d["lock"][:16]) == (3, "2026-12-30T15:45")
    game.at(2026, 12, 31, 15, 45)                                     # next session is Monday Jan 4, now locked
    assert a.get("/api/day").json()["lock"][:16] == "2027-01-04T15:45"
    game.at(2027, 1, 2, 12, 0)                                        # Saturday
    assert a.get("/api/day").json()["lock"][:16] == "2027-01-04T15:45"


def test_live_forecast_and_date(game):
    game.at(2026, 12, 28, 9)
    db.init("live")
    a = game.client("ann")
    d = a.get("/api/day").json()
    assert (d["pg"], d["pv"], d["date"]) == (None, None, "2026-12-29")
    game.data["next"] = {"date": "20261229", "pg": 56, "pv": 31}
    game.save()
    d = a.get("/api/day").json()
    assert (d["pg"], d["pv"]) == (56, 31)
    game.data["next"]["date"] = "20261230"                            # another day's chances are never shown
    game.save()
    d = a.get("/api/day").json()
    assert (d["pg"], d["pv"]) == (None, None)
    game.at(2026, 12, 31, 16)                                         # over the long weekend
    assert a.get("/api/day").json()["date"] == "2027-01-05"


def test_practice_date_is_null(game):
    db.init("practice", 60)
    assert game.client("ann").get("/api/day").json()["date"] is None


def test_live_never_below_zero(game):
    """Losing everything on the last day of a season, with a pick for the next season already in."""
    game.at(2026, 12, 28, 9)
    db.init("live")
    a = game.client("ann")
    with db.tx(True) as c:
        c.execute("UPDATE settings SET day = 20, start = ?", (int(market.step(date(2026, 12, 29), -19).strftime("%Y%m%d")),))
    pick(a, "green", 100, 3)
    game.at(2026, 12, 28, 16)
    pick(a, "green", 100, 3)
    for k, x in (("dates", ["20261228", "20261229"]), ("spy", [1, 1]), ("pg", [5, 5]), ("pv", [5, 5])):
        game.data[k] += x
    for p in rules.POOLS:
        game.data["pools"][p] += [-50_000, -50_000]
    game.save()
    game.at(2026, 12, 29, 17)
    db.settle(20, force=True)
    assert a.get("/api/me").json()["balance"] == 1_000_000
    assert a.get("/api/history").json()["rounds"][0]["end"] == 0
    assert all(a.get(u).status_code == 200 for u in GETS)


def test_manage(game, capsys):
    run = lambda *a: (manage.main(list(a)), capsys.readouterr())
    assert run("status")[0] == 1
    code, out = run("init", "--mode", "practice")
    assert code == 0 and not any(ch.isdigit() and ch != "1" for ch in out.out)      # the start stays hidden
    assert run("init", "--mode", "practice")[0] == 1
    assert run("bots", "8")[0] == 0
    assert "settled day 1" in run("settle", "--day", "1")[1].out
    assert "nothing changed" in run("settle", "--day", "1")[1].out
    assert "bots 8, picks for the open day 8" in run("status")[1].out
    assert "bots: trading fees $" in run("revenue")[1].out
    assert run("closed", "20270105")[0] == 1
