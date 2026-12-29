"""Storage and game steps. SQLite, one short transaction per action, and every cent is a ledger row."""
import json
import os
import random
import secrets
import sqlite3
import time
from bisect import bisect_right
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

import market
import rules

DEFAULT_DB = Path(__file__).resolve().parent / "state" / "game.db"
SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(
  id INTEGER PRIMARY KEY CHECK(id = 1), mode TEXT NOT NULL CHECK(mode IN ('practice','live')),
  start INTEGER NOT NULL,              -- practice: index in data.json. live: date of day 1, YYYYMMDD
  day INTEGER NOT NULL,                -- the next day to settle, counted from 1
  closed TEXT NOT NULL DEFAULT '[]',   -- live: surprise market closures, YYYYMMDD
  notice TEXT NOT NULL DEFAULT '',     -- shown to every player
  house TEXT NOT NULL DEFAULT '',      -- the fourth pool this season started with
  paused INTEGER NOT NULL DEFAULT 0,   -- 1 stops new picks
  home INTEGER NOT NULL DEFAULT 0);    -- 1: balances hold the market and a call goes on top. Fixed for the whole season
CREATE TABLE IF NOT EXISTS players(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE,
  salt BLOB, pw_hash BLOB, is_bot INTEGER NOT NULL DEFAULT 0, life INTEGER NOT NULL DEFAULT 1,
  deleted INTEGER NOT NULL DEFAULT 0, suspended INTEGER NOT NULL DEFAULT 0,
  created INTEGER NOT NULL DEFAULT 0,  -- signup time, which is also when the terms were accepted
  referred_by INTEGER,
  cohort TEXT NOT NULL DEFAULT '',     -- the test group the invite belonged to
  flow TEXT NOT NULL DEFAULT '');      -- 'simple' or 'open' while the two pick screens are compared
CREATE TABLE IF NOT EXISTS sessions(
  token_hash TEXT PRIMARY KEY, player_id INTEGER NOT NULL REFERENCES players(id), expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS picks(
  player_id INTEGER NOT NULL REFERENCES players(id), life INTEGER NOT NULL, day INTEGER NOT NULL,
  pool TEXT NOT NULL CHECK(pool IN ('green','red','vol','nocall')),
  stake INTEGER NOT NULL CHECK(stake BETWEEN 10 AND 100 AND stake % 5 = 0),
  half_lev INTEGER NOT NULL CHECK(half_lev BETWEEN 2 AND 6),
  chance INTEGER,                      -- whole percent shown for this call, null when none was shown
  made INTEGER NOT NULL DEFAULT 0,     -- when the pick was last changed
  PRIMARY KEY(player_id, day));
CREATE INDEX IF NOT EXISTS picks_day ON picks(day);
CREATE TABLE IF NOT EXISTS results(
  day INTEGER PRIMARY KEY, spy INTEGER NOT NULL, green INTEGER NOT NULL, red INTEGER NOT NULL,
  vol INTEGER NOT NULL, nocall INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS round_wins(
  round INTEGER NOT NULL, player_id INTEGER NOT NULL REFERENCES players(id), PRIMARY KEY(round, player_id));
CREATE TABLE IF NOT EXISTS invites(code TEXT PRIMARY KEY, used_by INTEGER, used INTEGER,
  cohort TEXT NOT NULL DEFAULT '', flow TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS events(at INTEGER NOT NULL, kind TEXT NOT NULL, note TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS visits(player_id INTEGER NOT NULL, date TEXT NOT NULL, PRIMARY KEY(player_id, date));
CREATE TABLE IF NOT EXISTS blitz_runs(
  id TEXT PRIMARY KEY, code TEXT NOT NULL UNIQUE, parent TEXT, player_id INTEGER, start INTEGER NOT NULL,
  days INTEGER NOT NULL, event INTEGER NOT NULL, created INTEGER NOT NULL, finished INTEGER,
  shared INTEGER,                      -- when the player copied the challenge link
  home INTEGER NOT NULL DEFAULT 0);    -- 1: played with the balance in the market
CREATE TABLE IF NOT EXISTS blitz_moves(
  run TEXT NOT NULL REFERENCES blitz_runs(id), day INTEGER NOT NULL, pool TEXT, stake INTEGER, half_lev INTEGER,
  trade_cost INTEGER NOT NULL, borrow_cost INTEGER NOT NULL, balance INTEGER NOT NULL, PRIMARY KEY(run, day));
"""
# Every row moves money between one player and one house account, so both sides are always written together.
# Rows can only be added. "entry_fee" is no longer charged and stays only for old rows.
LEDGER = """
CREATE TABLE IF NOT EXISTS ledger(
  id INTEGER PRIMARY KEY, player_id INTEGER NOT NULL REFERENCES players(id), life INTEGER NOT NULL,
  day INTEGER NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('start','reset','entry_fee','trade_cost','borrow_cost','pool_result','correction')),
  amount INTEGER NOT NULL,             -- what the player gets, in cents. The house account gets the opposite
  account TEXT NOT NULL,               -- the house side: bank, fees, lending, corrections or pool:NAME
  created INTEGER NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS ledger_once ON ledger(player_id, life, day, kind) WHERE kind != 'correction';
CREATE INDEX IF NOT EXISTS ledger_player ON ledger(player_id, life, day);
CREATE TRIGGER IF NOT EXISTS ledger_no_change BEFORE UPDATE ON ledger BEGIN SELECT RAISE(ABORT, 'the ledger is append only'); END;
CREATE TRIGGER IF NOT EXISTS ledger_no_delete BEFORE DELETE ON ledger BEGIN SELECT RAISE(ABORT, 'the ledger is append only'); END;
CREATE VIEW IF NOT EXISTS journal AS SELECT id, created, day, (day - 1) / 20 + 1 AS round,
  CASE WHEN amount < 0 THEN 'player:' || player_id ELSE account END AS debit,
  CASE WHEN amount < 0 THEN account ELSE 'player:' || player_id END AS credit, ABS(amount) AS cents, kind,
  player_id || ':' || life || ':' || day AS reference FROM ledger;
"""
ACCOUNT = {"start": "bank", "reset": "bank", "entry_fee": "fees", "trade_cost": "fees", "borrow_cost": "lending",
           "correction": "corrections"}
VERSION = 5
AUTO = -1                              # picks.made for a day the player skipped in a home season: the market, not a visit
MAX_SPY, MAX_POOL = 15_000, 35_000     # 15% and 35%. The worst days since 2005 were 11% and 18%
LATE_DAYS = 2                          # live: with more unsettled days than this, prices are late and picks stop


class GameError(Exception):
    def __init__(self, message, status=409):
        super().__init__(message)
        self.status = status


_migrated = set()


def _script(c, text):
    """Like executescript, but inside the open transaction."""
    part = ""
    for piece in text.split(";"):
        part += piece + ";"
        if sqlite3.complete_statement(part):
            c.execute(part)
            part = ""


def _migrate(c, path):
    """Bring a database from an older version up to date. Checked once per file in each process."""
    def old():
        has = c.execute("SELECT 1 FROM sqlite_master WHERE name = 'players'").fetchone()
        return bool(has) and c.execute("PRAGMA user_version").fetchone()[0] < VERSION, bool(has)

    if old()[0]:
        c.execute("PRAGMA foreign_keys = OFF")
        c.execute("BEGIN IMMEDIATE")             # look again under the lock, another process may have done it
        try:
            if old()[0]:
                _upgrade(c)
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise
        c.execute("PRAGMA foreign_keys = ON")
    if old()[1]:
        _migrated.add(path)


def _add_columns(c, columns):
    for table, column in columns:
        if column.split()[0] not in [r["name"] for r in c.execute(f"PRAGMA table_info({table})")]:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {column}")


def _upgrade(c):
    if c.execute("PRAGMA user_version").fetchone()[0] < 2:
        _upgrade_to_2(c)
    _script(c, SCHEMA + LEDGER)                  # adds tables that did not exist yet
    _add_columns(c, (("players", "cohort TEXT NOT NULL DEFAULT ''"), ("players", "flow TEXT NOT NULL DEFAULT ''"),
                     ("invites", "cohort TEXT NOT NULL DEFAULT ''"), ("invites", "flow TEXT NOT NULL DEFAULT ''"),
                     ("blitz_runs", "shared INTEGER"), ("settings", "home INTEGER NOT NULL DEFAULT 0"), ("settings", "house TEXT NOT NULL DEFAULT ''"),
                     ("blitz_runs", "home INTEGER NOT NULL DEFAULT 0")))
    c.execute(f"PRAGMA user_version = {VERSION}")


def _upgrade_to_2(c):
    _add_columns(c, (("picks", "chance INTEGER"), ("picks", "made INTEGER NOT NULL DEFAULT 0"),
                          ("players", "suspended INTEGER NOT NULL DEFAULT 0"), ("players", "created INTEGER NOT NULL DEFAULT 0"),
                          ("players", "referred_by INTEGER"), ("settings", "notice TEXT NOT NULL DEFAULT ''"),
                          ("settings", "paused INTEGER NOT NULL DEFAULT 0")))
    c.execute("ALTER TABLE ledger RENAME TO ledger_old")
    _script(c, SCHEMA + LEDGER)
    for r in c.execute("""SELECT l.*, p.pool FROM ledger_old l LEFT JOIN picks p ON p.player_id = l.player_id
                          AND p.life = l.life AND p.day = l.day ORDER BY l.id""").fetchall():
        c.execute("INSERT INTO ledger VALUES(?,?,?,?,?,?,?,0)", (r["id"], r["player_id"], r["life"], r["day"], r["kind"], r["amount"],
                  ACCOUNT.get(r["kind"]) or f"pool:{r['pool'] or 'unknown'}"))
    c.execute("DROP TABLE ledger_old")
    if not c.execute("SELECT 1 FROM results").fetchone():      # nothing played yet: everyone moves to the new start
        for r in c.execute("SELECT id, life FROM players WHERE NOT deleted").fetchall():
            due = rules.START_CENTS - balance(c, r["id"], r["life"])
            day = c.execute("SELECT MIN(day) FROM ledger WHERE player_id = ? AND life = ?", tuple(r)).fetchone()[0]
            if due and day:
                add_money(c, r["id"], r["life"], day, "correction", due)
    elif rules.day_in_round(c.execute("SELECT day FROM settings").fetchone()[0]) != 1:
        raise GameError("this older season is half way through a round, finish or replace it first", 503)


def _connect():
    path = Path(os.environ.get("RG_DB") or DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=20, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    if path not in _migrated:
        _migrate(c, path)
    return c


@contextmanager
def tx(write=False):
    """One connection, one transaction. Writers queue up, so checks and changes happen together."""
    c = _connect()
    try:
        c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield c
        except BaseException:
            c.execute("ROLLBACK")
            raise
        c.execute("COMMIT")
    finally:
        c.close()


def create_tables():
    c = _connect()
    c.execute("PRAGMA journal_mode = WAL")
    c.executescript(SCHEMA + LEDGER + f"PRAGMA user_version = {VERSION};")
    c.close()


# ---- the season ----

def init(mode, start=None):
    if mode == "practice":
        n = len(market.load()["dates"])
        if start is None:
            start = 10 + secrets.randbelow(max(1, n - 260 - 10))    # leaves about a year to play
        if not 10 <= start < n:
            raise GameError(f"start must be from 10 to {n - 1}")
    elif start is None:                          # the first session that can still be picked
        d = market.step(market.now().date(), 1)
        while market.lock_time(d) <= market.now():
            d = market.step(d, 1)
        start = int(d.strftime("%Y%m%d"))
    elif not market.is_session(market.parse(start)):
        raise GameError("a live start must be a trading day, YYYYMMDD")
    create_tables()
    with tx(True) as c:
        if c.execute("SELECT 1 FROM settings").fetchone():
            raise GameError("this database already has a season")
        if market.home_game() and "home" not in market.load():
            raise GameError("data.json has no home results yet, run build_data.py")
        c.execute("INSERT INTO settings(id, mode, start, day, home, house) VALUES(1, ?, ?, 1, ?, ?)", (mode, start, int(market.home_game()), "market"))


def season(c):
    try:
        row = c.execute("SELECT * FROM settings").fetchone()
    except sqlite3.OperationalError as e:
        if "no such table" not in str(e):
            raise
        row = None
    if not row:
        raise GameError("the season has not started", 503)
    return {**dict(row), "closed": tuple(json.loads(row["closed"]))}


def live_date(s, day):
    return market.step(market.parse(s["start"]), day - 1, s["closed"])


def open_day(s):
    """The day players can pick now, or None when practice has run out of past days.

    Live results arrive after the close, when the next session is already locked. So the open day is the first
    one whose lock is still ahead. Earlier locked days wait for their results.
    """
    if s["mode"] == "practice":
        return s["day"] if s["start"] + s["day"] - 1 < len(market.load()["dates"]) else None
    day, d = s["day"], live_date(s, s["day"])
    while market.lock_time(d, s["closed"]) <= market.now():
        day, d = day + 1, market.step(d, 1, s["closed"])
    return day


def _day_returns(s, day, force=False):
    """Returns for the day being settled. Raises when they are not final yet."""
    data = market.load()
    if s["mode"] == "practice":
        i = s["start"] + day - 1
        if i >= len(data["dates"]):
            raise GameError("no past days left in this season")
    else:
        d = live_date(s, day)
        if market.now() < market.close_time(d):
            raise GameError("that session has not closed yet")
        key = d.strftime("%Y%m%d")
        if key not in data["dates"]:
            raise GameError(f"data.json has no {key} yet")
        i = data["dates"].index(key)
        before = market.step(d, -1, s["closed"]).strftime("%Y%m%d")
        if i and data["dates"][i - 1] != before:
            raise GameError(f"data.json should have {before} right before {key}")
    out = {"spy": data["spy"][i], **{p: market.pools(s["home"])[p][i] for p in rules.POOLS}}
    for k, x in out.items():
        if type(x) is not int or abs(x) > (MAX_SPY if k == "spy" else MAX_POOL):
            if not force:
                raise GameError(f"{k} moved {x} on day {day}, which looks wrong. Check it, then settle with --force")
    return out


def forecast(s, day):
    """(pg, pv) for the open day. Live reads "next" in data.json, or (None, None) when it is missing."""
    data = market.load()
    if day is None:
        return None, None
    if s["mode"] == "practice":
        i = s["start"] + day - 1
        return data["pg"][i], data["pv"][i]
    ahead = data.get("next") or {}
    if ahead.get("date") != live_date(s, day).strftime("%Y%m%d"):
        return None, None         # never show one day's chances on another day
    return ahead.get("pg"), ahead.get("pv")


def last10(s):
    """The S&P 500 on the 10 days before the next day to settle."""
    data = market.load()
    if s["mode"] == "practice":
        i = s["start"] + s["day"] - 1
    else:
        key = live_date(s, s["day"]).strftime("%Y%m%d")
        i = sum(d < key for d in data["dates"])
    return data["spy"][max(0, i - 10):i]


# ---- players and money ----

def add_money(c, pid, life, day, kind, amount, pool=None):
    c.execute("INSERT INTO ledger(player_id, life, day, kind, amount, account, created) VALUES(?,?,?,?,?,?,?)",
              (pid, life, day, kind, amount, ACCOUNT.get(kind) or f"pool:{pool}", int(time.time())))


def balance(c, pid, life):
    return c.execute("SELECT COALESCE(SUM(amount), 0) FROM ledger WHERE player_id = ? AND life = ?",
                     (pid, life)).fetchone()[0]


def get_player(c, pid):
    return c.execute("SELECT * FROM players WHERE id = ?", (pid,)).fetchone()


def note_event(c, kind, note=""):
    """Something went wrong or was done by hand. The beta report lists these."""
    c.execute("INSERT INTO events(at, kind, note) VALUES(?,?,?)", (int(time.time()), kind, note[:300]))


def create_player(c, name, salt=None, pw_hash=None, is_bot=False, referred_by=None, cohort="", flow=""):
    s = season(c)
    try:
        pid = c.execute("INSERT INTO players(name, name_key, salt, pw_hash, is_bot, created, referred_by, cohort, flow) VALUES(?,?,?,?,?,?,?,?,?)",
                        (name, name.lower(), salt, pw_hash, int(is_bot), int(time.time()), referred_by, cohort, flow)).lastrowid
    except sqlite3.IntegrityError:
        raise GameError("that name is taken") from None
    add_money(c, pid, 1, open_day(s) or s["day"], "start", rules.START_CENTS)
    return pid


def held(c, player, day):
    """(pool, position) the player is already in, so staying is free. Every season starts from cash."""
    r = c.execute("SELECT pool, stake, half_lev FROM picks WHERE player_id = ? AND life = ? AND day = ? AND day >= ?",
                  (player["id"], player["life"], day - 1, rules.round_start(day))).fetchone()
    return (r["pool"], rules.position(r["stake"], r["half_lev"])) if r else (None, 0)


def picks_stopped(s, day):
    """Why new picks are refused, or None."""
    if s["paused"]:
        return "new picks are paused for now"
    if s["mode"] == "live" and day is not None and day - s["day"] > LATE_DAYS:
        return "new picks are paused because prices are late"
    return None


def _can_change(c, pid, expected_day):
    s, player = season(c), get_player(c, pid)
    day = open_day(s)
    if day is None:
        raise GameError("this season is over")
    if expected_day is not None and expected_day != day:
        raise GameError("that day is locked, load the new day and pick again")
    return s, player, day


def leave(c, pid, expected_day=None):
    """Take the money for the open day back to cash. Free, and allowed while new picks are paused."""
    _, _, day = _can_change(c, pid, expected_day)
    c.execute("DELETE FROM picks WHERE player_id = ? AND day = ?", (pid, day))


def make_pick(c, pid, pool, stake, half_lev, expected_day=None):
    """Save or change the pick for the open day. Needs a write transaction."""
    s, player, day = _can_change(c, pid, expected_day)
    if picks_stopped(s, day):
        raise GameError(picks_stopped(s, day))
    if balance(c, pid, player["life"]) <= 0:
        raise GameError("your balance is empty, restart first")
    c.execute("""INSERT INTO picks(player_id, life, day, pool, stake, half_lev, chance, made) VALUES(?,?,?,?,?,?,?,?)
                 ON CONFLICT(player_id, day) DO UPDATE SET pool = excluded.pool, stake = excluded.stake,
                 half_lev = excluded.half_lev, chance = excluded.chance, made = excluded.made""",
              (pid, player["life"], day, pool, stake, half_lev, rules.chance_of(pool, *forecast(s, day)), int(time.time())))


def restart(c, pid):
    s, player = season(c), get_player(c, pid)
    if balance(c, pid, player["life"]) >= rules.RESTART_BELOW:
        raise GameError("you can restart when your balance is under $100")
    c.execute("DELETE FROM picks WHERE player_id = ? AND day >= ?", (pid, s["day"]))
    c.execute("UPDATE players SET life = life + 1 WHERE id = ?", (pid,))
    add_money(c, pid, player["life"] + 1, open_day(s) or s["day"], "start", rules.START_CENTS)


def delete_player(c, pid):
    """Forget the person. The ledger rows stay, tied to a number only, so house totals still add up."""
    c.execute("PRAGMA secure_delete = ON")
    for table in ("sessions", "picks", "round_wins", "visits"):
        c.execute(f"DELETE FROM {table} WHERE player_id = ?", (pid,))
    c.execute("UPDATE blitz_runs SET player_id = NULL WHERE player_id = ?", (pid,))
    c.execute("UPDATE players SET referred_by = NULL WHERE referred_by = ? OR id = ?", (pid, pid))
    c.execute("UPDATE invites SET used_by = 0 WHERE used_by = ?", (pid,))
    c.execute("UPDATE players SET name = '', name_key = ?, salt = NULL, pw_hash = NULL, deleted = 1 WHERE id = ?",
              (f"deleted:{pid}", pid))


def settle(day=None, force=False):
    """Settle one day in one transaction. Returns False when that day is already settled."""
    with tx(True) as c:
        s = season(c)
        day = s["day"] if day is None else day
        if day < s["day"]:
            return False
        if day > s["day"]:
            raise GameError(f"day {s['day']} has to be settled first")
        ret = _day_returns(s, day, force)
        if s["home"]:                            # no call means the money simply stays in the market for the day
            c.execute("""INSERT INTO picks(player_id, life, day, pool, stake, half_lev, chance, made)
                         SELECT p.id, p.life, ?, 'nocall', 100, 2, NULL, ? FROM players p JOIN ledger l ON l.player_id = p.id AND l.life = p.life
                         WHERE NOT p.deleted AND NOT EXISTS(SELECT 1 FROM picks k WHERE k.player_id = p.id AND k.day = ?)
                         GROUP BY p.id HAVING MIN(l.day) <= ?""", (day, AUTO, day, day))
        for r in c.execute("""
                SELECT p.player_id, p.life, p.pool, p.stake, p.half_lev, y.pool AS y_pool, y.stake AS y_stake,
                       y.half_lev AS y_lev, SUM(l.amount) AS base
                FROM picks p JOIN ledger l ON l.player_id = p.player_id AND l.life = p.life AND l.day <= p.day
                LEFT JOIN picks y ON y.player_id = p.player_id AND y.life = p.life AND y.day = p.day - 1 AND y.day >= ?
                WHERE p.day = ? GROUP BY p.player_id""", (rules.round_start(day), day)).fetchall():
            for kind, amount in _day_parts(r, r["base"], ret, s["home"]).items():
                if amount or kind == "pool_result":
                    add_money(c, r["player_id"], r["life"], day, kind, amount, r["pool"])
        c.execute("INSERT INTO results(day, spy, green, red, vol, nocall) VALUES(?,?,?,?,?,?)",
                  (day, ret["spy"], *(ret[p] for p in rules.POOLS)))
        c.execute("UPDATE settings SET day = ?", (day + 1,))
        if rules.day_in_round(day) == rules.ROUND_DAYS:
            _crown(c, day)
            for p in c.execute("SELECT id, life FROM players WHERE NOT deleted").fetchall():
                due = rules.START_CENTS - balance(c, p["id"], p["life"])
                if due:
                    add_money(c, p["id"], p["life"], day + 1, "reset", due)
        return True


def _day_parts(r, base, ret, home=False):
    before = rules.position(r["y_stake"], r["y_lev"]) if r["y_pool"] else 0
    return rules.settle_day(base, r["pool"], r["stake"], r["half_lev"], ret[r["pool"]], r["y_pool"], before, ret["spy"] if home else None)


def _crown(c, last):
    """A win is ending the season above the starting balance, all costs included. A restart inside the season does not count."""
    first = last - rules.ROUND_DAYS + 1
    c.execute("DELETE FROM round_wins WHERE round = ?", (rules.round_of(last),))
    c.execute("""INSERT INTO round_wins(round, player_id)
        SELECT ?, p.id FROM ledger l JOIN players p ON p.id = l.player_id AND p.life = l.life
        WHERE l.day <= ? AND NOT p.is_bot
          AND EXISTS(SELECT 1 FROM picks k WHERE k.player_id = p.id AND k.life = p.life AND k.day BETWEEN ? AND ? AND k.made != -1)
        GROUP BY p.id HAVING (p.life = 1 OR MIN(l.day) <= ?) AND SUM(amount) > ?""",
              (rules.round_of(last), last, first, last, first, rules.START_CENTS))


# ---- checking and correcting ----

def replay(c, first=1):
    """Work out every balance again from the picks and the results alone: {(player, life, season number): cents}."""
    ret, home = {r["day"]: r for r in c.execute("SELECT * FROM results WHERE day >= ?", (first,))}, season(c)["home"]
    out, before = {}, {}
    for r in c.execute("""SELECT k.* FROM picks k JOIN players p ON p.id = k.player_id
                          WHERE NOT p.deleted AND k.day >= ? ORDER BY k.player_id, k.day""", (first,)):
        if r["day"] not in ret:
            continue
        key = (r["player_id"], r["life"], rules.round_of(r["day"]))
        y = before.get((*key, r["day"] - 1))
        row = {**dict(r), "y_pool": y and y["pool"], "y_stake": y and y["stake"], "y_lev": y and y["half_lev"]}
        base = out.get(key, rules.START_CENTS)
        out[key] = base + sum(_day_parts(row, base, ret[r["day"]], home).values())
        before = {(*key, r["day"]): r}
    return out


def _booked(c, pid, life, number, done):
    return c.execute("SELECT COALESCE(SUM(amount), 0) FROM ledger WHERE player_id = ? AND life = ? AND day <= ?",
                     (pid, life, min(done, number * rules.ROUND_DAYS))).fetchone()[0]


def reconcile(c):
    """Every difference between the ledger and a full recalculation, plus anything that should not exist."""
    done, bad = season(c)["day"] - 1, []
    for (pid, life, number), want in replay(c).items():
        have = _booked(c, pid, life, number, done)
        if have != want:
            bad.append(f"player {pid}, season {number}: ledger {have}, recalculated {want}")
    for r in c.execute("SELECT player_id, life, SUM(amount) AS x FROM ledger GROUP BY player_id, life HAVING x < 0"):
        bad.append(f"player {r['player_id']} is below zero")
    for r in c.execute("SELECT id, kind FROM ledger WHERE account != CASE kind WHEN 'pool_result' THEN account ELSE "
                       "CASE kind WHEN 'start' THEN 'bank' WHEN 'reset' THEN 'bank' WHEN 'borrow_cost' THEN 'lending' "
                       "WHEN 'correction' THEN 'corrections' ELSE 'fees' END END"):
        bad.append(f"ledger row {r['id']} is on the wrong account")
    return bad


def correct(day, force=False):
    """The price file was fixed after this day was settled: post the difference to every player. Nothing old is changed.
    Returns how many players changed."""
    with tx(True) as c:
        s = season(c)
        first, done = rules.round_start(day), s["day"] - 1
        if not 1 <= day <= done:
            raise GameError("only a settled day can be corrected")
        if first != rules.round_start(done):
            raise GameError("that season is finished and balances were reset, so there is nothing to correct")
        ret = _day_returns(s, day, force)
        c.execute("UPDATE results SET spy = ?, green = ?, red = ?, vol = ?, nocall = ? WHERE day = ?",
                  (ret["spy"], *(ret[p] for p in rules.POOLS), day))
        n = 0
        for (pid, life, number), want in replay(c, first).items():
            diff = want - _booked(c, pid, life, number, done)
            if diff:
                add_money(c, pid, life, done, "correction", diff)
                n += 1
        if rules.day_in_round(done) == rules.ROUND_DAYS:        # the reset was already posted, so take it back out
            _crown(c, done)
            for p in c.execute("SELECT id, life FROM players WHERE NOT deleted").fetchall():
                due = rules.START_CENTS - balance(c, p["id"], p["life"])
                if due:
                    add_money(c, p["id"], p["life"], done + 1, "correction", due)
        return n


# ---- what the page reads: money in cents, returns in 1/100,000ths ----

class Account:
    """One player's balances day by day, across restarts."""

    def __init__(self, c, pid):
        self.days, self.sums, self.settled = {}, {}, {}
        for life, day, kind, amount in c.execute(
                "SELECT life, day, kind, amount FROM ledger WHERE player_id = ? ORDER BY life, day, id", (pid,)):
            days, sums = self.days.setdefault(life, []), self.sums.setdefault(life, [])
            days.append(day)
            sums.append(amount + (sums[-1] if sums else 0))
            if kind in ("trade_cost", "borrow_cost", "pool_result"):
                parts = self.settled.setdefault((life, day), {})
                parts[kind] = amount
        self.first_day = self.days[1][0]

    def life_on(self, day):
        return max((n for n, days in self.days.items() if days[0] <= day), default=None)

    def _sum(self, life, day):
        i = bisect_right(self.days[life], day)
        return self.sums[life][i - 1] if i else rules.START_CENTS    # not started yet: starts with $1,000

    def after(self, day):
        life = self.life_on(day)
        return self._sum(life, day) if life else rules.START_CENTS

    def before(self, day):
        """Balance the day's stake was taken from."""
        return self.after(day) - sum(self.settled.get((self.life_on(day), day), {}).values())

    def cost(self, day, kind):
        return -self.settled.get((self.life_on(day), day), {}).get(kind, 0)


def _scores(rows):
    """Skill per key from (key, pool, chance, spy, return of the picked pool): points in hundredths, right, calls,
    and what the same picks made at 1x all in, before costs (the tie break)."""
    out = defaultdict(lambda: [0, 0, 0, 1.0])
    for key, pool, chance, spy, ret in rows:
        x = out[key]
        x[0] += rules.score_points(pool, spy, chance)
        x[1] += rules.is_right(pool, spy)
        x[2] += rules.is_call(pool)
        x[3] *= 1 + ret / rules.UNIT
    return out


PICKED_RETURN = "CASE k.pool WHEN 'green' THEN r.green WHEN 'red' THEN r.red WHEN 'vol' THEN r.vol ELSE r.nocall END"


def pick_json(p):
    return {"pool": p["pool"], "stake": p["stake"], "leverage": p["half_lev"] / 2} if p else None


def me_json(c, pid):
    player = get_player(c, pid)
    life = player["life"]
    paid = dict(tuple(r) for r in c.execute(
        "SELECT kind, -SUM(amount) FROM ledger WHERE player_id = ? AND life = ? AND day >= ? GROUP BY kind",
        (pid, life, rules.round_start(season(c)["day"]))))
    seen = c.execute("SELECT p.pool, r.spy FROM picks p JOIN results r ON r.day = p.day "
                     "WHERE p.player_id = ? AND p.life = ?", (pid, life)).fetchall()
    rounds = c.execute("SELECT COUNT(DISTINCT (day - 1) / ?) FROM picks WHERE player_id = ? AND day < ? AND made != -1",
                       (rules.ROUND_DAYS, pid, rules.round_start(season(c)["day"]))).fetchone()[0]
    won = c.execute("SELECT COUNT(*) FROM round_wins WHERE player_id = ?", (pid,)).fetchone()[0]
    money = balance(c, pid, life)
    return {"name": player["name"], "flow": player["flow"] or "simple", "balance": money, "fees": paid.get("trade_cost", 0),
            "referrals": c.execute("SELECT COUNT(*) FROM players WHERE referred_by = ? AND NOT deleted", (pid,)).fetchone()[0],
            "borrowed": paid.get("borrow_cost", 0), "right": sum(rules.is_right(*r) for r in seen),
            "calls": sum(rules.is_call(r["pool"]) for r in seen), "rounds": rounds, "won": won, "life": life,
            "can_restart": money < rules.RESTART_BELOW}


def day_json(c, pid):
    s, player = season(c), get_player(c, pid)
    day = open_day(s)
    pg, pv = forecast(s, day)
    pools = {p: {"players": 0, "money": 0} for p in rules.POOLS}
    for r in c.execute("""SELECT k.pool, COUNT(*) AS n, SUM(k.stake * b.money / 100) AS money FROM picks k
                          JOIN (SELECT player_id, life, SUM(amount) AS money FROM ledger GROUP BY player_id, life) b
                            ON b.player_id = k.player_id AND b.life = k.life
                          WHERE k.day = ? GROUP BY k.pool""", (day,)):
        pools[r["pool"]] = {"players": r["n"], "money": r["money"]}
    mine = {r["day"]: pick_json(r) for r in c.execute(
        "SELECT * FROM picks WHERE player_id = ? AND day >= ?", (pid, s["day"] - 1))}
    lock = market.lock_time(live_date(s, day), s["closed"]).isoformat() if s["mode"] == "live" else None
    out = {"season": s["mode"], "day": day or s["day"], "n": rules.day_in_round(day or s["day"]),
           "length": rules.ROUND_DAYS, "pg": pg, "pv": pv, "last10": last10(s), "pools": pools,
           "stats": market.stats(s["home"]), "home": bool(s["home"]), "lock": lock, "date": live_date(s, day).isoformat() if lock else None, "locked": day is None, "over": day is None,
           "notice": s["notice"] or None, "paused": picks_stopped(s, day), "held": None, "pick": mine.get(day) if day else None,
           "waiting": [{"day": d, "pick": mine.get(d)} for d in range(s["day"], day or s["day"])], "last": None}
    pool, size = held(c, player, day) if day else (None, 0)
    if pool:
        out["held"] = {"pool": pool, "position": float(size)}
    r = c.execute("SELECT * FROM results WHERE day = ?", (s["day"] - 1,)).fetchone()
    if r:
        d, me = r["day"], None
        if d in mine:
            a = Account(c, pid)
            me = {**mine[d], "before": a.before(d), "after": a.after(d),
                  "trade_cost": a.cost(d, "trade_cost"), "borrow_cost": a.cost(d, "borrow_cost")}
        out["last"] = {"day": d, "spy": r["spy"], "pools": {p: r[p] for p in rules.POOLS}, "me": me}
    return out


def _badges(days, seasons, home=False):
    """What the player did well, from settled days: [{id, count}]. Only for avoiding losses and beating the market, never for betting more."""
    got, streak, best, joined = defaultdict(int), 0, 0, False
    for d in days:
        market_move = d["spy"] / rules.UNIT
        mine = d["after"] / d["before"] - 1 if d["before"] else 0
        if d["pool"] is None or home and d["pool"] == "nocall":
            got["cash"] += not home and joined and market_move <= -.01
            streak = 0
            continue
        joined = True
        got["crash"] += market_move <= -.02 and mine > market_move / 2
        streak = streak + 1 if mine > market_move else 0
        got["streak"] += streak > 0 and streak % 5 == 0
        best = max(best, streak)
    got["steady"] = sum(s["picks"] >= 10 and s["drop"] < .1 for s in seasons)
    return [{"id": k, "count": int(n)} for k, n in got.items() if n], streak, best


def _drop(path):
    """Biggest fall from an earlier high, as a fraction."""
    top, worst = path[0], 0.0
    for x in path:
        top = max(top, x)
        worst = max(worst, 1 - x / top if top else 0)
    return worst


def history_json(c, pid):
    a, first = Account(c, pid), rules.round_start(season(c)["day"])
    results = c.execute("SELECT day, spy, nocall FROM results ORDER BY day").fetchall()
    home, called = season(c)["home"], {r[0] for r in c.execute("SELECT day FROM picks WHERE player_id = ? AND made != ?", (pid, AUTO))}
    picks = {r["day"]: pick_json(r) for r in c.execute("SELECT * FROM picks WHERE player_id = ?", (pid,))}
    none = {"pool": None, "stake": None, "leverage": None}
    skill = _scores(c.execute(f"""SELECT (k.day - 1) / ?, k.pool, k.chance, r.spy, {PICKED_RETURN} FROM picks k
                                  JOIN results r ON r.day = k.day WHERE k.player_id = ?""", (rules.ROUND_DAYS, pid)))
    costs = dict(tuple(r) for r in c.execute(
        """SELECT (day - 1) / ?, -SUM(amount) FROM ledger WHERE player_id = ?
           AND kind IN ('trade_cost','borrow_cost') GROUP BY 1""", (rules.ROUND_DAYS, pid)))
    start = rules.START_CENTS

    def one(f):
        rows = results[f - 1:f - 1 + rules.ROUND_DAYS]
        me = [start] + [a.after(r["day"]) for r in rows]
        return {"n_start_day": f, "me": me, "nocall": rules.nocall_path(start, [r["nocall"] for r in rows]),
                "spy": rules.spy_path(start, [r["spy"] for r in rows]),
                "days": [{"day": r["day"], "spy": r["spy"], **picks.get(r["day"], none),
                          "before": a.before(r["day"]), "after": a.after(r["day"])} for r in rows]}

    current, rounds, days = one(first), [], []
    for f in range(rules.round_start(a.first_day), first, rules.ROUND_DAYS):
        r, n = one(f), rules.round_of(f)
        points, right, calls, _ = skill[n - 1]
        days += r["days"]
        rounds.append({"round": n, "score": points / 100, "right": right, "calls": calls, "costs": costs.get(n - 1, 0),
                       "start": start, "end": r["me"][-1], "nocall": r["nocall"][-1], "spy": r["spy"][-1],
                       "drop": round(_drop(r["me"]), 4), "picks": sum(d["day"] in called for d in r["days"])})
    badges, streak, best = _badges(days + current["days"], rounds, home)
    return {"round": current, "rounds": rounds, "badges": badges, "streak": streak, "best_streak": best}


BOARDS = ("skill", "return", "steady")
STEADY_DAYS = 5                            # days in a pool before the steady board ranks a player


def leaderboard_json(c, pid, by="skill", limit=50):
    """This season's players. skill: right calls against their chance. return: money made. steady: average day over
    its usual swing. Players without a single call are listed last. The market has no rank."""
    first = rules.round_start(season(c)["day"])
    results = c.execute("SELECT * FROM results WHERE day >= ? ORDER BY day", (first,)).fetchall()
    rows = c.execute("""SELECT p.id, p.name, p.is_bot, SUM(amount) AS now, MIN(l.day) AS born FROM players p
                        JOIN ledger l ON l.player_id = p.id AND l.life = p.life
                        WHERE NOT p.deleted AND NOT p.suspended GROUP BY p.id""").fetchall()
    skill = _scores(c.execute(f"""SELECT k.player_id, k.pool, k.chance, r.spy, {PICKED_RETURN} FROM results r
                                  JOIN picks k ON k.day = r.day WHERE r.day >= ? ORDER BY r.day""", (first,)))
    made, played = defaultdict(dict), defaultdict(int)
    for r in c.execute("""SELECT l.player_id, l.day, SUM(l.amount) AS x FROM ledger l JOIN players p ON p.id = l.player_id
                          AND p.life = l.life WHERE l.day >= ? AND l.kind IN ('trade_cost','borrow_cost','pool_result')
                          GROUP BY 1, 2""", (first,)):
        made[r["player_id"]][r["day"]] = r["x"]
        played[r["player_id"]] += 1
    if season(c)["home"]:                        # money that only sat in the market has no place on the board
        played = defaultdict(int, {r[0]: r[1] for r in c.execute("""SELECT k.player_id, COUNT(*) FROM picks k JOIN results r ON r.day = k.day
            JOIN players p ON p.id = k.player_id AND p.life = k.life WHERE k.day >= ? AND k.made != ? GROUP BY 1""", (first, AUTO))})

    def shape(path):
        x = [b / a - 1 if a else 0.0 for a, b in zip(path, path[1:])]
        mean = sum(x) / len(x) if x else 0.0
        swing = (sum((v - mean) ** 2 for v in x) / len(x)) ** .5 if x else 0.0
        return round(_drop(path), 4), mean / swing if swing else 0.0

    def row(name, kind, path, now, **more):
        return {"rank": None, "name": name, "kind": kind, "score": None, "right": None, "calls": None, "balance": now,
                "round_return": round(now / rules.START_CENTS - 1, 6), "drop": shape(path)[0],
                "steady": round(shape(path)[1], 2), "me": False, **more}

    market_path = rules.spy_path(rules.START_CENTS, [r["spy"] for r in results])
    ranked = []
    for r in rows:
        path = [rules.START_CENTS]
        for q in results:
            path.append(path[-1] + made[r["id"]].get(q["day"], 0))
        points, right, calls, flat = skill[r["id"]]
        x = row(r["name"], "bot" if r["is_bot"] else "player", path, r["now"], score=points / 100, right=right, calls=calls,
                me=r["id"] == pid)
        if played[r["id"]] < STEADY_DAYS:
            x["steady"] = None
        key = {"skill": (not calls, -points, -round(flat, 12)), "return": (not played[r["id"]], -r["now"]),
               "steady": (x["steady"] is None, -(x["steady"] or 0))}[by]
        ranked.append(((*key, r["name"].lower()), x, not key[0]))
    ranked.sort(key=lambda t: t[0])
    out, n = [], 0
    for _, x, counts in ranked:
        if counts:
            n += 1
            x["rank"] = n
        out.append(x)
    shown = [x for i, x in enumerate(out) if i < limit or x["me"]]
    shown.append(row("The market", "spy", market_path, market_path[-1]))
    return {"by": by, "players": len(out), "rows": shown}


def revenue(c):
    """Simulated house income in cents, real players and bots apart."""
    out = {who: {"trade_cost": 0, "borrow_cost": 0} for who in ("players", "bots")}
    for r in c.execute("""SELECT p.is_bot, l.kind, -SUM(l.amount) AS paid FROM ledger l JOIN players p ON p.id = l.player_id
                          WHERE l.kind IN ('trade_cost','borrow_cost') GROUP BY p.is_bot, l.kind"""):
        out["bots" if r["is_bot"] else "players"][r["kind"]] = r["paid"]
    return out


# ---- bots ----

def run_bots(want=0, rng=random):
    """Make sure `want` bots exist, then give every bot without a pick one for the open day."""
    with tx(True) as c:
        s = season(c)
        have = c.execute("SELECT COUNT(*) FROM players WHERE is_bot").fetchone()[0]
        n = 0
        while have < want:
            n += 1
            if not c.execute("SELECT 1 FROM players WHERE name_key = ?", (f"bot_{n:03d}",)).fetchone():
                create_player(c, f"Bot_{n:03d}", is_bot=True)
                have += 1
        day = open_day(s)
        if day is None or picks_stopped(s, day):
            return have
        for b in c.execute("""SELECT * FROM players p WHERE is_bot AND NOT EXISTS
                              (SELECT 1 FROM picks k WHERE k.player_id = p.id AND k.day = ?)""", (day,)).fetchall():
            if balance(c, b["id"], b["life"]) < rules.RESTART_BELOW:
                restart(c, b["id"])
            make_pick(c, b["id"], rng.choice(rules.POOLS), rng.randrange(10, 101, 5), rng.choice((2, 2, 2, 3, 4, 5, 6)))
        return have
