"""Attacks on the "market is home" season. Expected balances come from `expect` below, written from the rule in
office/SHARED.md with exact fractions, never from rules.py. A test marked BUG in its first line fails until that bug is fixed."""
import json
import random
import sqlite3
import threading
import time
from datetime import date
from fractions import Fraction as F

import blitz
import db
import manage
import market
import pytest
import report
import rules
from conftest import PW, pick

START = 1_000_000
CALLS = ("green", "red", "vol")
GETS = ("/api/me", "/api/day", "/api/history", "/api/leaderboard", "/api/leaderboard?by=return", "/api/leaderboard?by=steady",
        "/api/config", "/api/blitz/mine", "/health")


# ---- an independent calculation ----

def half_up(x):
    return (2 * x.numerator + x.denominator) // (2 * x.denominator)


def expect(bal, spy, choice, returns):
    """One day. choice is None or (pool, stake percent, leverage as a Fraction). Returns (new balance, loan cost)."""
    add = loan = F(0)
    if choice and choice[0] != "nocall":
        pool, stake, lev = choice
        f = F(stake, 100)
        loan = f * (lev - 1) * F(4, 10_000)
        add = f * lev * F(returns[pool], 100_000) - loan
        if add < -f:
            add = -f
    new = half_up(bal * (1 + F(spy, 100_000) + add))
    return (new if new > 0 else 0), half_up(bal * loan)


@pytest.fixture
def home(game, monkeypatch):
    monkeypatch.setenv("RG_GAME", "home")
    db.init("practice", 50)
    return game


def day_of(game, day, first=50):
    i = first + day - 1
    return game.data["spy"][i], {p: game.data["home"]["pools"][p][i] for p in CALLS}


def quiet(game, seed=1, size=2000):
    """Ordinary sized moves, so nobody goes broke by accident."""
    rng, n = random.Random(seed), len(game.data["dates"])
    game.data["spy"] = [rng.randint(-size, size) for _ in range(n)]
    for p in CALLS:
        game.data["home"]["pools"][p] = [rng.randint(-size, size) for _ in range(n)]
    game.save()


def bal(c):
    return c.get("/api/me").json()["balance"]


def books():
    with db.tx() as c:
        return db.reconcile(c)


def collect(**k):
    with db.tx() as c:
        return report.collect(c, **k)


def badges(c):
    return {b["id"]: b["count"] for b in c.get("/api/history").json()["badges"]}


# ---- the money rule ----

def test_settle_day_against_exact_fractions():
    rng = random.Random(3)
    for _ in range(20_000):
        b = rng.choice((0, 1, 2, 49, 99, 9_999, 10_000, START, rng.randint(0, 10 ** 9)))
        pool, stake, half = rng.choice(rules.POOLS), rng.randrange(10, 101, 5), rng.randint(2, 6)
        spy, r = rng.choice((0, -100_000, -15_000, 15_000, rng.randint(-15_000, 15_000))), rng.choice((-100_000, -35_000, 35_000, rng.randint(-35_000, 35_000)))
        r = 0 if pool == "nocall" else r                       # market.py puts zeros there
        got = rules.settle_day(b, pool, stake, half, r, "green", 1, market=spy)
        want, loan = expect(b, spy, (pool, stake, F(half, 2)), {pool: r})
        assert b + sum(got.values()) == want >= 0 and got["trade_cost"] == 0 and got["borrow_cost"] == -loan
        assert all(type(x) is int for x in got.values())


def test_every_leverage_and_a_nearly_empty_balance(home):
    home.data["spy"][50] = -15_000
    home.data["home"]["pools"]["vol"][50] = -35_000            # 3x all in: capped at the stake, and the market falls too
    home.data["home"]["pools"]["green"][50] = 34_000
    home.save()
    a, b, z = (home.client(n) for n in ("ann", "bob", "zed"))
    with db.tx(True) as c:
        db.add_money(c, 3, 1, 1, "correction", 1 - START)      # zed holds one cent
    pick(a, "vol", 100, 3), pick(b, "vol", 95, 3), pick(z, "green", 100, 3)
    db.settle(1)
    assert bal(a) == bal(b) == 0                               # -95% and -15% together stop at zero, not below
    assert bal(z) == expect(1, -15_000, ("green", 100, F(3)), {"green": 34_000})[0] == 2
    assert pick(a).status_code == 409 and a.post("/api/restart").json()["balance"] == START
    db.settle(2)                                               # bob is broke and does nothing
    assert bal(b) == 0 and bal(a) == expect(START, home.data["spy"][51], None, {})[0]
    assert all(b.get(u).status_code == 200 for u in GETS)


@pytest.mark.parametrize("seed", range(4))
def test_long_random_play_matches_an_independent_calculation(home, seed):
    """Three seasons. Joins, leaves, changes of mind, deletions, suspensions, restarts after ruin and price corrections."""
    rng, rough = random.Random(seed), seed % 2                 # odd seeds: extreme days and ruin. Even seeds: corrections
    n = len(home.data["dates"])
    size, wide = (15_000, 35_000) if rough else (3_000, 6_000)
    home.data["spy"] = [rng.randint(-size, size) for _ in range(n)]
    for p in CALLS:
        home.data["home"]["pools"][p] = [rng.randint(-wide, wide) for _ in range(n)]
    if rough:                                                  # many days that ruin a big bet
        home.data["home"]["pools"]["vol"] = [rng.choice((-35_000, 30_000)) for _ in range(n)]
    home.save()
    choice, born, life, first, gone, restarts = {}, {}, {}, {}, set(), 0

    def join(k, day):
        with db.tx(True) as c:
            i = db.create_player(c, f"p{k}")
        born[i], life[i], first[i] = day, 1, day

    def path(i, last):
        """This season's end-of-day balances and total loan costs, worked out from nothing."""
        lo = max((last - 1) // 20 * 20 + 1, born[i])
        b, out, loans = START, {}, 0
        for d in range(lo, last + 1):
            b, cost = expect(b, *_swap(day_of(home, d), choice.get((i, d))))
            loans += cost
            out[d] = b
        return b, out, loans

    def _swap(x, ch):
        return x[0], ch, x[1]

    for k in range(25):
        join(k, 1)
    for day in range(1, 61):
        if day % 4 == 0:
            join(100 + day, day)
        with db.tx(True) as c:
            for i in list(born):
                if i in gone:
                    continue
                if db.balance(c, i, life[i]) < 10_000:
                    if rng.random() < .5:
                        db.restart(c, i)
                        life[i] += 1; born[i] = day; restarts += 1
                    elif db.balance(c, i, life[i]) == 0:
                        continue
                for _ in range(rng.choice((0, 1, 1, 2))):
                    ch = (rng.choice(rules.POOLS), rng.randrange(10, 101, 5), F(rng.randint(2, 6), 2))
                    if rough and rng.random() < .2:
                        ch = ("vol", 100, F(3))
                    db.make_pick(c, i, ch[0], ch[1], int(ch[2] * 2))
                    choice[i, day] = ch
                if rng.random() < .1:
                    db.leave(c, i)
                    choice.pop((i, day), None)
                if rng.random() < .003:
                    db.delete_player(c, i)
                    gone.add(i)
            c.execute("UPDATE players SET suspended = 1 WHERE id % 9 = 0")
        assert db.settle(day)
        if not rough and rng.random() < .3:
            d = rng.randint((day - 1) // 20 * 20 + 1, day)
            home.data["spy"][49 + d] += rng.randint(-900, 900)
            home.data["home"]["pools"][rng.choice(CALLS)][49 + d] += rng.randint(-900, 900)
            home.save()
            db.correct(d)
        with db.tx() as c:
            for i in born:
                if i in gone:
                    continue
                want, days, loans = path(i, day)
                acc = db.Account(c, i)
                assert acc.after(day) == want, (seed, day, i)
                assert db.balance(c, i, life[i]) == (START if day % 20 == 0 else want)
            assert db.reconcile(c) == []
    assert (restarts > 5) == bool(rough)


# ---- coming and going ----

def test_joining_in_the_middle_starts_that_day(home):
    quiet(home)
    for d in range(1, 8):
        db.settle(d)
    a = home.client("ann")
    db.settle(8)
    assert bal(a) == expect(START, home.data["spy"][57], None, {})[0]
    with db.tx() as c:
        assert [r[0] for r in c.execute("SELECT day FROM picks")] == [8]
    r = a.get("/api/history").json()["round"]
    assert r["me"][:8] == [START] * 8 and r["me"][8] == bal(a)


def test_two_joins_and_the_last_day_of_a_season(home):
    quiet(home)
    for d in range(1, 20):
        db.settle(d)
    a = home.client("ann")                                     # joins for day 20 only
    pick(a, "green", 50, 1)
    db.settle(20)
    b = home.client("bob")                                     # joins after the season end
    want = expect(START, *[(x[0], ("green", 50, F(1)), x[1]) for x in [day_of(home, 20)]][0])[0]
    assert bal(a) == bal(b) == START and a.get("/api/history").json()["rounds"][0]["end"] == want
    db.settle(21)
    assert bal(a) == bal(b) == expect(START, home.data["spy"][70], None, {})[0] and books() == []


def test_deleting_in_the_middle(home):
    quiet(home)
    a, b = home.client("ann"), home.client("bob")
    pick(a, "red", 50, 2)
    db.settle(1), db.settle(2)
    pick(a, "red", 50, 2)
    assert a.post("/api/delete", json={"password": PW}).status_code == 200
    db.settle(3)
    with db.tx() as c:
        assert c.execute("SELECT COUNT(*) FROM picks WHERE player_id = 1").fetchone()[0] == 0
        assert c.execute("SELECT MAX(day) FROM ledger WHERE player_id = 1").fetchone()[0] == 2
    home.data["spy"][51] += 300
    home.save()
    assert db.correct(2) == 1 and books() == []                # only bob
    for d in range(4, 21):
        db.settle(d)
    assert books() == [] and bal(b) == START and collect()["problems"] == []


def test_suspended_player_stays_in_the_market(home):
    quiet(home)
    a, b = home.client("ann"), home.client("bob")
    pick(a, "green", 50, 1)
    db.settle(1)
    before = bal(a)
    assert manage.main(["player", "ann", "--suspend"]) == 0
    assert a.get("/api/me").status_code == 401 and pick(a).status_code == 401
    db.settle(2)
    with db.tx() as c:
        assert db.balance(c, 1, 1) == expect(before, home.data["spy"][51], None, {})[0]
    assert "ann" not in b.get("/api/leaderboard").text and books() == []


# ---- a skipped day is not activity ----

def test_skipped_days_never_count_in_the_report(home):
    quiet(home)
    never, once = home.client("never"), home.client("once")
    pick(once, "green", 50, 2)
    for d in range(1, 26):
        db.settle(d)
    d = collect()
    assert d["accounts"] == d["players"] == 2 and d["activated"] == 1
    assert [d["retention"][n] for n in (1, 7, 14, 20)] == [(0, 2)] * 4
    assert d["second_season"] == (0, 2) and d["seasons"] == 1
    assert {k: v for k, v in d["pools"].items() if k in rules.POOLS} == {"green": 1} and d["leverage"] == {2.0: 1}
    assert d["by_pool"].keys() == {"green"} and d["by_pool"]["green"]["picks"] == 1
    assert d["switches_a_week"] == 0
    assert [(q["last_seen_day"], q["days_played"], q["last_pool"]) for q in d["quit"]] == [(1, 1, "green")]
    me = never.get("/api/me").json()
    assert (me["rounds"], me["won"], me["calls"], me["right"]) == (0, 0, 0, 0)
    assert once.get("/api/me").json()["rounds"] == 1
    report.text(d), report.html(d)


def test_loss_beyond_the_balance_is_reported(home):
    """BUG: a market fall on top of a call can pass zero. The report counts only the part beyond the stake."""
    home.data["spy"][50], home.data["home"]["pools"]["vol"][50] = -11_000, -31_000
    home.save()
    a = home.client("ann")
    pick(a, "vol", 100, 3)
    db.settle(1)
    assert bal(a) == 0                                         # -11% - 93% - 0.08% of borrowing = -104.08% of $10,000
    assert collect()["loss_beyond_stake"] == 408.0


def test_no_season_win_without_a_call_even_in_a_rising_market(home):
    home.data["spy"] = [500] * len(home.data["dates"])
    home.save()
    a, b = home.client("ann"), home.client("bob")
    pick(b, "green", 10, 1)
    for d in range(1, 21):
        db.settle(d)
    assert a.get("/api/history").json()["rounds"][0]["end"] > START
    assert a.get("/api/me").json()["won"] == 0 and b.get("/api/me").json()["won"] == 1


def test_no_steady_badge_for_someone_who_never_played(home):
    """BUG: history_json counts skipped days as picks."""
    quiet(home, size=200)
    a = home.client("ann")
    for d in range(1, 22):
        db.settle(d)
    h = a.get("/api/history").json()
    assert h["rounds"][0]["picks"] == 0 and "steady" not in badges(a)


def test_no_streak_for_someone_who_never_played(home):
    """BUG: a balance rounded up to a whole cent counts as beating the market."""
    quiet(home)
    a = home.client("ann")
    for d in range(1, 42):
        db.settle(d)
    h = a.get("/api/history").json()
    assert (h["best_streak"], h["streak"]) == (0, 0) and badges(a).get("streak") is None


def test_blitz_day_without_a_call_is_not_a_cash_badge(game, monkeypatch):
    """BUG: in a home game the money was in the market that day, so nothing was avoided."""
    monkeypatch.setenv("RG_GAME", "home")
    game.data["spy"] = [-2_500] * len(game.data["dates"])
    game.save()
    db.init("practice", 50)
    c = game.client()
    z = c.post("/api/blitz", json={"days": 5}).json()
    for d in range(1, 6):
        z = c.post("/api/blitz/move", json={"run": z["run"], "day": d, "pool": "green" if d == 1 else None}).json()
    assert "cash" not in {b["id"] for b in z["history"]["badges"]}


# ---- the leaderboard ----

def rows(c, by):
    return {r["name"]: r for r in c.get(f"/api/leaderboard?by={by}").json()["rows"]}


def test_idle_players_have_no_rank_on_any_board(home):
    quiet(home)
    a, b = home.client("ann"), home.client("bob")
    for d in range(1, 8):
        pick(a, "green", 50, 1)
        db.settle(d)
    for by in ("skill", "return", "steady"):
        r = rows(a, by)
        assert r["ann"]["rank"] == 1 and r["bob"]["rank"] is None, by
        assert r["The market"]["rank"] is None


def test_an_unsettled_pick_does_not_rank_an_idle_player(home):
    """BUG: the active list also reads picks for the open day, so saving and leaving a pick moves you on and off the board."""
    quiet(home)
    a, b = home.client("ann"), home.client("bob")
    pick(a, "green", 50, 1)
    for d in range(1, 7):
        db.settle(d)
    pick(b, "green", 10, 1)
    assert rows(a, "return")["bob"]["rank"] is None


def test_steady_board_needs_five_played_days(home):
    """BUG: skipped days count toward the five days."""
    quiet(home)
    a = home.client("ann")
    pick(a, "green", 50, 1)
    for d in range(1, 7):
        db.settle(d)
    assert rows(a, "steady")["ann"]["rank"] is None


def test_a_restart_without_a_new_call_has_no_rank(home):
    """BUG: calls from the life that went broke put the fresh $10,000 on the board."""
    quiet(home)
    home.data["home"]["pools"]["vol"][50] = -35_000
    home.save()
    a, b = home.client("ann"), home.client("bob")
    pick(a, "vol", 100, 3), pick(b, "green", 50, 1)
    db.settle(1)
    assert a.post("/api/restart").status_code == 200
    db.settle(2)
    r = rows(b, "return")
    assert r["bob"]["rank"] == 1 and r["ann"]["rank"] is None


# ---- corrections, void, leave, settling twice ----

@pytest.mark.parametrize("day,done", [(1, 3), (1, 19), (1, 20), (20, 20), (21, 21), (40, 40)])
def test_correct_first_and_last_day(home, day, done):
    quiet(home)
    a, b = home.client("ann"), home.client("bob")
    used = {}
    for d in range(1, done + 1):
        if d % 3 == 1:
            pick(a, "red", 50, 2)
            used[d] = ("red", 50, F(2))
        db.settle(d)
    home.data["spy"][49 + day] += 1500
    home.data["home"]["pools"]["red"][49 + day] -= 1400
    home.save()
    assert db.correct(day) == 2
    want = {}
    for who, ch in (("ann", used), ("bob", {})):
        x = START
        for d in range((done - 1) // 20 * 20 + 1, done + 1):
            spy, r = day_of(home, d)
            x = expect(x, spy, ch.get(d), r)[0]
        want[who] = x
    for c, who in ((a, "ann"), (b, "bob")):
        h = c.get("/api/history").json()
        end = h["rounds"][-1]["end"] if done % 20 == 0 else h["round"]["me"][-1]
        assert end == want[who] and bal(c) == (START if done % 20 == 0 else want[who])
        assert c.get("/api/me").json()["won"] <= 1
    if done == 20:
        assert a.get("/api/me").json()["won"] == int(want["ann"] > START) and b.get("/api/me").json()["won"] == 0
    assert books() == [] and db.correct(day) == 0
    db.settle(done + 1)
    assert books() == []
    if done % 20 == 0:
        with pytest.raises(db.GameError, match="finished"):
            db.correct(day)


def test_correcting_a_wrong_wipeout_puts_the_market_days_back(home):
    """BUG: no market day is saved while a balance is zero, so a corrected player misses those days."""
    quiet(home)
    good = home.data["home"]["pools"]["vol"][50]
    home.data["home"]["pools"]["vol"][50] = -35_000            # a bad price wipes ann out on day 1
    home.data["spy"][50] = 0
    home.data["spy"][51:54] = [2_000] * 3
    home.save()
    a = home.client("ann")
    pick(a, "vol", 100, 3)
    for d in range(1, 5):
        db.settle(d)
    assert bal(a) == 0
    home.data["home"]["pools"]["vol"][50] = good
    home.save()
    db.correct(1)
    want = START
    for d in range(1, 5):
        spy, r = day_of(home, d)
        want = expect(want, spy, ("vol", 100, F(3)) if d == 1 else None, r)[0]
    assert bal(a) == want


def test_void_and_leave_mean_the_market(home, capsys):
    quiet(home)
    a, b = home.client("ann"), home.client("bob")
    pick(a, "green", 100, 3), pick(b, "red", 50, 1)
    assert b.post("/api/leave", json={}).json()["pick"] is None
    assert manage.main(["void", "--day", "1"]) == 0
    assert "in the market" in a.get("/api/day").json()["notice"]
    db.settle(1)
    assert bal(a) == bal(b) == expect(START, home.data["spy"][50], None, {})[0]
    assert manage.main(["void", "--day", "1"]) == 1 and books() == []       # settled days cannot be cancelled
    assert collect()["activated"] == 0


def test_settle_twice_and_in_parallel(home):
    quiet(home)
    with db.tx(True) as c:
        for i in range(60):
            db.create_player(c, f"p{i}")
    for d in range(1, 21):
        done, wrong, gate = [], [], threading.Barrier(5)

        def go():
            gate.wait()
            try:
                done.append(db.settle(d))
            except Exception as e:
                wrong.append(e)
        ts = [threading.Thread(target=go) for _ in range(5)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        assert not wrong and sorted(done) == [False] * 4 + [True]
    with db.tx() as c:
        assert c.execute("SELECT COUNT(*) FROM picks").fetchone()[0] == 60 * 20
        assert c.execute("SELECT COUNT(*) FROM ledger WHERE kind = 'pool_result'").fetchone()[0] == 60 * 20
        assert c.execute("SELECT COUNT(*) FROM ledger WHERE kind = 'reset'").fetchone()[0] == 60 and db.reconcile(c) == []


def test_picks_racing_with_settlement(home):
    """A pick lands on the old day or the new one, never on a settled day, and the books stay right."""
    quiet(home)
    cs = [home.client(f"play{i}") for i in range(6)]
    stop, codes = threading.Event(), []

    def play(c):
        while not stop.is_set():
            codes.append(pick(c, "green", 50, 2).status_code)
            codes.append(c.post("/api/leave", json={}).status_code)
    ts = [threading.Thread(target=play, args=(c,)) for c in cs]
    [t.start() for t in ts]
    for d in range(1, 16):
        db.settle(d)
    stop.set()
    [t.join() for t in ts]
    assert set(codes) == {200} and books() == []
    with db.tx() as c:
        assert c.execute("SELECT COUNT(*) FROM picks WHERE day <= 15").fetchone()[0] == 6 * 15


# ---- an older database ----

def version_3(path):
    """The tables as they were in version 3: neither settings nor blitz_runs had `home`."""
    old = "\n".join(x for x in db.SCHEMA.split("\n") if "home INTEGER" not in x)
    old = old.replace("paused INTEGER NOT NULL DEFAULT 0,", "paused INTEGER NOT NULL DEFAULT 0);").replace("shared INTEGER,  ", "shared INTEGER);  ")
    c = sqlite3.connect(path)
    c.executescript(old + db.LEDGER + "PRAGMA user_version = 3;")
    for t in ("settings", "blitz_runs"):
        assert "home" not in [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
    return c


def test_version_3_database_with_real_rows(game, monkeypatch, tmp_path):
    """Play in the old rule, copy the rows into real version 3 tables, upgrade under RG_GAME=home and play on."""
    db.init("practice", 50)
    a, b = game.client("ann"), game.client("bob")
    for d in range(1, 24):
        pick(a, "green", 50, 2)
        db.settle(d)
    pick(a, "red", 25, 1)
    run = a.post("/api/blitz", json={"days": 5}).json()["run"]
    a.post("/api/blitz/move", json={"run": run, "day": 1, "pool": "green", "stake": 50, "leverage": 1})
    path = tmp_path / "old.db"
    c = version_3(path)
    c.execute("ATTACH ? AS src", (str(tmp_path / "game.db"),))
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    for t in tables:
        cols = ",".join(r[1] for r in c.execute(f"PRAGMA main.table_info({t})"))
        c.execute(f"INSERT INTO main.{t}({cols}) SELECT {cols} FROM src.{t}")
    c.commit()
    ledger = c.execute("SELECT * FROM main.ledger ORDER BY id").fetchall()
    c.close()
    before = {u: a.get(u).json() for u in GETS if u not in ("/api/config", "/health")}
    monkeypatch.setenv("RG_DB", str(path))
    errors, gate = [], threading.Barrier(6)

    def look():                                                # six at once find an old database
        gate.wait()
        try:
            books()
        except Exception as e:
            errors.append(e)
    ts = [threading.Thread(target=look) for _ in range(6)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not errors
    assert {u: a.get(u).json() for u in before} == before      # nothing a player sees has changed
    monkeypatch.setenv("RG_GAME", "home")
    with db.tx() as c:
        assert c.execute("PRAGMA user_version").fetchone()[0] == db.VERSION and db.season(c)["home"] == 0
        assert [tuple(r) for r in c.execute("SELECT * FROM ledger ORDER BY id")] == ledger
        assert c.execute("SELECT home FROM blitz_runs").fetchone()[0] == 0
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    money = bal(b)
    db.settle(24)
    assert bal(b) == money and not a.get("/api/day").json()["home"] and books() == []       # an old season still rests in cash
    assert game.client("cat").post("/api/blitz/move", json={"run": run, "day": 2, "pool": None}).json()["day"]["home"] is False


def test_the_environment_does_not_change_a_running_season(game, monkeypatch):
    """BUG: RG_GAME=home swaps the fourth pool of a season that already runs, so a correction moves balances with no price change."""
    db.init("practice", 50)
    a = game.client("ann")
    pick(a, "nocall", 100, 1)
    db.settle(1), db.settle(2)
    was = bal(a)
    monkeypatch.setenv("RG_GAME", "home")
    try:
        db.correct(1)                                          # refusing with a clear message is fine too
    except db.GameError:
        pass
    assert bal(a) == was


def test_home_season_keeps_its_rule_when_the_setting_is_missing(home, monkeypatch):
    a = home.client("ann")
    db.settle(1)
    monkeypatch.delenv("RG_GAME")
    db.settle(2)
    assert bal(a) == rules.spy_path(START, home.data["spy"][50:52])[-1]        # the money keeps the season's own rule


# ---- Blitz ----

def test_blitz_without_home_results_is_a_clear_answer(game, monkeypatch, tmp_path):
    """BUG: init refuses an old data file, Blitz crashes on it."""
    db.init("practice", 50)
    monkeypatch.setenv("RG_GAME", "home")
    path = tmp_path / "data.json"
    path.write_text(json.dumps({k: v for k, v in game.data.items() if k != "home"}))
    market._cache.clear()
    r = game.client().post("/api/blitz", json={"days": 5})
    assert r.status_code in (409, 503) and "error" in r.json()


def play(c, z, moves):
    out = [START]
    for d, m in enumerate(moves, 1):
        body = {"run": z["run"], "day": d, "pool": None} if m is None else {"run": z["run"], "day": d, "pool": m[0], "stake": m[1], "leverage": float(m[2])}
        z = c.post("/api/blitz/move", json=body).json()
        out.append(z["me"]["balance"])
    return z, out


def test_challenge_links_keep_the_rule_of_the_first_run(game, monkeypatch):
    quiet(game, 5)
    db.init("practice", 50)
    monkeypatch.setattr(blitz, "ALL", [(game.data["dates"][60 + 4 * i], "t", "s") for i in range(len(blitz.ALL))])
    c = game.client()
    moves = [("green", 50, F(2)), None, ("red", 100, F(3)), None, ("vol", 25, F(1))]
    old, old_path = play(c, c.post("/api/blitz", json={"days": 5}).json(), moves)
    monkeypatch.setenv("RG_GAME", "home")
    z = c.post("/api/blitz", json={"code": old["reveal"]["code"]}).json()
    assert z["day"]["home"] is False
    again, again_path = play(c, z, moves)
    assert again_path == old_path and again["reveal"]["rival"]["result"] == round(old_path[-1] / START - 1, 4)

    new, new_path = play(c, c.post("/api/blitz", json={"days": 5}).json(), moves)
    at = game.data["dates"].index(new["reveal"]["from"])
    want = [START]
    for k, m in enumerate(moves):
        want.append(expect(want[-1], game.data["spy"][at + k], m, {p: game.data["home"]["pools"][p][at + k] for p in CALLS})[0])
    assert new["day"]["home"] is True and new_path == want
    monkeypatch.delenv("RG_GAME")
    z = c.post("/api/blitz", json={"code": new["reveal"]["code"]}).json()
    assert z["day"]["home"] is True
    third, third_path = play(c, z, moves)
    assert third_path == want and third["reveal"]["from"] == new["reveal"]["from"]


def test_blitz_leaves_the_season_alone(home, monkeypatch):
    monkeypatch.setattr(blitz, "ALL", [(home.data["dates"][60 + 4 * i], "t", "s") for i in range(len(blitz.ALL))])
    a = home.client("ann")
    play(a, a.post("/api/blitz", json={"days": 5}).json(), [("vol", 100, 3)] * 5)
    assert bal(a) == START and collect()["activated"] == 0
    with db.tx() as c:
        assert c.execute("SELECT COUNT(*) FROM picks").fetchone()[0] == 0


# ---- live ----

def add_price(game, d, spy, call):
    for k, x in (("dates", d), ("spy", spy), ("pg", 55), ("pv", 20)):
        game.data[k].append(x)
    for p in rules.POOLS:
        game.data["pools"][p].append(1)
    for p in CALLS:
        game.data["home"]["pools"][p].append(call)
    game.save()


def test_live_holidays_late_prices_and_a_late_join(game, monkeypatch):
    monkeypatch.setenv("RG_GAME", "home")
    game.at(2026, 12, 28, 9)
    db.init("live")
    a = game.client("ann")
    assert a.get("/api/day").json()["date"] == "2026-12-29"
    pick(a, "green", 50, 2)
    game.at(2026, 12, 28, 15, 45)                              # day 1 is locked
    b = game.client("bob")                                     # so bob starts on day 2
    pick(b, "red", 50, 1)
    add_price(game, "20261228", 111, 0)
    add_price(game, "20261229", 1_000, 800)
    game.at(2026, 12, 29, 12)
    with pytest.raises(db.GameError, match="closed yet"):
        db.settle(1)
    game.at(2026, 12, 29, 17)
    assert db.settle(1)
    after = expect(START, 1_000, ("green", 50, F(2)), {"green": 800})[0]
    assert bal(a) == after and bal(b) == START
    with db.tx() as c:
        assert c.execute("SELECT COUNT(*) FROM picks WHERE player_id = 2 AND day = 1").fetchone()[0] == 0
    game.at(2027, 1, 1, 12)                                    # New Year's Day: day 4 is Monday January 4, locked since Dec 31
    assert a.get("/api/day").json()["date"] == "2027-01-05"
    game.at(2027, 1, 5, 17)                                    # no prices for days 2, 3, 4 and 5
    assert a.get("/health").status_code == 503 and "late" in pick(a).json()["error"]
    with pytest.raises(db.GameError, match="has no 20261230"):
        db.settle(2)
    c3 = game.client("cat")                                    # joins while prices are late
    moves = [("20261230", -700), ("20261231", 300), ("20270104", -50), ("20270105", 900)]
    for d, x in moves:
        add_price(game, d, x, -400)
    for d in range(2, 6):
        assert db.settle(d)
    x, y = after, START
    for k, (_, spy) in enumerate(moves):
        x = expect(x, spy, None, {})[0]
        y = expect(y, spy, ("red", 50, F(1)) if k == 0 else None, {"red": -400})[0]
    assert (bal(a), bal(b), bal(c3)) == (x, y, START) and books() == []
    assert a.get("/health").status_code == 200 and pick(a).status_code == 200
    assert collect()["pools"]["green"] == 1


def test_live_surprise_closure(game, monkeypatch):
    monkeypatch.setenv("RG_GAME", "home")
    game.at(2026, 12, 28, 9)
    db.init("live")
    a = game.client("ann")
    pick(a, "green", 50, 1)
    assert manage.main(["closed", "20261229"]) == 0            # day 1 moves to December 30 and keeps its pick
    add_price(game, "20261228", 111, 0)
    add_price(game, "20261230", 500, 600)
    game.at(2026, 12, 30, 17)
    assert db.settle(1) and bal(a) == expect(START, 500, ("green", 50, F(1)), {"green": 600})[0] and books() == []


# ---- nothing from the future ----

def numbers(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from numbers(v)
    elif isinstance(x, list):
        for v in x:
            yield from numbers(v)
    elif type(x) is int:
        yield abs(x)


def unique(game):
    """Every return in the file is a different number, so one from the future is easy to spot."""
    n = len(game.data["dates"])
    sign = lambda i: 1 if i % 2 else -1
    game.data["spy"] = [sign(i) * (3_000 + i) for i in range(n)]
    for k, p in enumerate(rules.POOLS):
        game.data["pools"][p] = [sign(i + 1) * (11_000 + 1_000 * k + i) for i in range(n)]
        if p != "nocall":
            game.data["home"]["pools"][p] = [sign(i) * (21_000 + 1_000 * k + i) for i in range(n)]
    game.save()

    def later(i):
        return {abs(s[j]) for s in (game.data["spy"], *game.data["pools"].values(), *(game.data["home"]["pools"][p] for p in CALLS)) for j in range(i, n)}
    return later


def test_the_season_never_shows_the_future(home):
    later = unique(home)
    a, b = home.client("ann"), home.client("bob")
    for d in range(1, 24):
        seen = set()
        if d % 2:
            seen |= set(numbers(pick(a, "green", 10, 1).json()))
        for c in (a, b):
            for u in GETS:
                r = c.get(u)
                assert r.status_code == 200, (u, r.text)
                seen |= set(numbers(r.json()))
                assert not any(x in r.text for x in home.data["dates"][49 + d:])
        assert not seen & later(49 + d), d
        assert d == 1 or abs(home.data["spy"][48 + d]) in seen           # the check can see a settled day
        db.settle(d)


def test_blitz_never_shows_the_future(home, monkeypatch):
    later = unique(home)
    monkeypatch.setattr(blitz, "ALL", [(home.data["dates"][60 + 4 * i], "title", "story") for i in range(len(blitz.ALL))])
    c = home.client()
    for days in (5, 20):
        z = c.post("/api/blitz", json={"days": days}).json()
        with db.tx() as t:
            start = t.execute("SELECT start FROM blitz_runs WHERE id = ?", (z["run"],)).fetchone()[0]
        for d in range(1, days + 1):
            assert z["reveal"] is None and not set(numbers(z)) & later(start + d - 1)
            assert not any(x in json.dumps(z) for x in home.data["dates"])
            z = c.post("/api/blitz/move", json={"run": z["run"], "day": d, "pool": "red" if d % 2 else None}).json()
        assert z["reveal"]["from"] == home.data["dates"][start]


# ---- a crowd ----

def crowd(n):
    with db.tx(True) as c:
        ids = [db.create_player(c, f"p{i}") for i in range(n)]
    return ids


def test_a_season_with_1000_players(home):
    quiet(home)
    ids, rng, spent = crowd(1000), random.Random(1), 0
    for d in range(1, 21):
        with db.tx(True) as c:                                 # half of them play
            c.executemany("INSERT INTO picks(player_id, life, day, pool, stake, half_lev, made) VALUES(?,1,?,?,?,?,1)",
                          [(i, d, rng.choice(rules.POOLS), rng.randrange(10, 101, 5), rng.randint(2, 6)) for i in ids if rng.random() < .5])
        t = time.perf_counter()
        assert db.settle(d)
        spent += time.perf_counter() - t
    assert spent < 8, f"{spent:.1f} seconds"
    assert books() == []


def test_one_balance_does_not_read_the_whole_ledger(home):
    """BUG: the only index skips corrections, so SQLite cannot use it for a sum and scans every row, on every request."""
    with db.tx() as c:
        plan = " ".join(r["detail"] for r in c.execute("EXPLAIN QUERY PLAN SELECT COALESCE(SUM(amount), 0) FROM ledger WHERE player_id = ? AND life = ?", (1, 1)))
    assert "SCAN" not in plan, plan
