"""Blitz: a hidden stretch of real market days, played in minutes. No account needed.
Runs live in their own tables and never touch the season ledger, the leaderboard or real-time play."""
import random
import secrets
import time
from fractions import Fraction

import db
import market
import rules

LENGTHS = (5, 20)
# (day that has to fall inside the stretch, title, what happened). Market moves were checked against data.json.
EVENTS = [
    ("20100506", "The Flash Crash", "On May 6, 2010 the market dropped about 9% during the day and won most of it back within minutes, in a week of worry about Greek debt."),
    ("20110808", "The US loses its top credit rating", "August 8, 2011 was the first trading day after the US government's credit rating was cut from the top grade for the first time."),
    ("20130620", "The taper scare", "In June 2013 the Federal Reserve said it might slow its bond buying. Stocks and bonds fell together."),
    ("20150824", "The China shock", "China let its currency fall in August 2015. By August 24 markets around the world were dropping."),
    ("20161109", "Election surprise, 2016", "Donald Trump won the 2016 election. Markets fell overnight, then the US market closed higher the next day."),
    ("20170713", "The quietest summer", "In July 2017 the usual daily move was about 0.15%. It is the calmest stretch in our data."),
    ("20180205", "The volatility blow-up", "On February 5, 2018 funds that bet on calm markets collapsed as fear jumped in a single day."),
    ("20181224", "The Christmas Eve low", "The market fell close to 20% from its September 2018 high by December 24, then jumped about 5% on its next day."),
    ("20200316", "The Covid crash", "March 16, 2020 was the market's worst day since 1987, as Covid shut down much of the world."),
    ("20201109", "Vaccine day", "On November 9, 2020 the first strong Covid vaccine results came out. Beaten-down stocks jumped and lockdown favorites fell."),
    ("20210127", "The meme stock week", "In late January 2021 small traders pushed GameStop up many times over, and some brokers limited buying."),
    ("20220613", "The inflation bear market", "In June 2022 inflation was at a 40-year high and the Federal Reserve raised rates by 0.75 points in one step."),
    ("20230313", "The bank failures", "Silicon Valley Bank failed on March 10, 2023 and the government stepped in that weekend to protect deposits."),
    ("20231023", "The rate squeeze", "In October 2023 the 10-year US interest rate touched 5% for the first time since 2007, and stocks slid."),
    ("20240805", "The yen unwind", "Early in August 2024 traders rushed out of bets funded with cheap yen. Japan's market had its worst day since 1987 on August 5."),
    ("20241106", "Election day, 2024", "Donald Trump won the 2024 election and the market jumped about 2.5% the next day."),
    ("20250409", "Tariff week", "Broad US tariffs were announced on April 2, 2025. A 90-day pause on April 9 set off one of the biggest up days ever."),
    ("20260805", "A quiet stretch, late summer 2026", "Small daily moves, about 0.4% on a usual day. We have not tied it to a single news story."),
    ("20261120", "A rough patch, November 2026", "Several days moved more than 3.5%, both ways. We have not tied it to a single news story."),
]
# Opened by bringing two friends. Kept out of the free draw.
PACK = [
    ("20080915", "Lehman Brothers fails", "The investment bank Lehman Brothers filed for bankruptcy on September 15, 2008."),
    ("20081013", "The big bounce", "After one of its worst weeks ever, the market rose more than 10% on October 13, 2008."),
    ("20090309", "The bottom", "March 9, 2009 was the lowest close of the financial crisis. The recovery began the next day."),
]
ALL = EVENTS + PACK
FRIENDS_NEEDED = 2


def _get(c, run):
    row = c.execute("SELECT * FROM blitz_runs WHERE id = ?", (run,)).fetchone()
    if not row:
        raise db.GameError("that game is not here any more, start a new one", 404)
    return row


def begin(c, days, pid=None, code=None, pack=False, rng=random):
    """Start a run. With a friend's code it uses the very same hidden days."""
    parent = None
    if code:
        parent = c.execute("SELECT * FROM blitz_runs WHERE code = ?", (code,)).fetchone()
        if not parent:
            raise db.GameError("that challenge link does not work", 404)
        start, days, event = parent["start"], parent["days"], parent["event"]
    else:
        if pack:
            n = c.execute("SELECT COUNT(*) FROM players WHERE referred_by = ? AND NOT deleted", (pid,)).fetchone()[0]
            if n < FRIENDS_NEEDED:
                raise db.GameError("the 2008 pack opens when two friends join from your links", 403)
        pool = range(len(EVENTS), len(ALL)) if pack else range(len(EVENTS))
        seen = {r[0] for r in c.execute("SELECT event FROM blitz_runs WHERE player_id = ?", (pid,))} if pid else set()
        dates = market.load()["dates"]
        event = rng.choice([e for e in pool if e not in seen] or list(pool))
        lead = rng.randint(1, 3) if days == 5 else rng.randint(4, 14)
        at = dates.index(ALL[event][0]) if ALL[event][0] in dates else len(dates) - 1
        start = max(10, min(at - lead, len(dates) - days))
    home = parent["home"] if parent else int(market.home_game())
    if home and "home" not in market.load():
        raise db.GameError("this game is not ready yet, try again later", 503)
    run, own = secrets.token_urlsafe(18), secrets.token_urlsafe(6)
    c.execute("INSERT INTO blitz_runs(id, code, parent, player_id, start, days, event, created, home) VALUES(?,?,?,?,?,?,?,?,?)",
              (run, own, code if parent else None, pid, start, days, event, int(time.time()), home))
    return run


def move(c, run, day, pool, stake, half_lev):
    """Play one day. pool None is a day in cash, or in the market when the balance lives there."""
    r = _get(c, run)
    moves = c.execute("SELECT * FROM blitz_moves WHERE run = ? ORDER BY day", (run,)).fetchall()
    if r["finished"] or day != len(moves) + 1:
        raise db.GameError("that day is already played")
    last = moves[-1] if moves else None
    bal = last["balance"] if last else rules.START_CENTS
    parts = {"trade_cost": 0, "borrow_cost": 0, "pool_result": 0}
    at = r["start"] + day - 1
    if r["home"]:
        parts = rules.settle_day(bal, pool or "nocall", stake or 100, half_lev or 2, market.pools(True)[pool or "nocall"][at], market=market.load()["spy"][at])
    elif pool:
        size = rules.position(last["stake"], last["half_lev"]) if last and last["pool"] else 0
        parts = rules.settle_day(bal, pool, stake, half_lev, market.pools()[pool][at], last["pool"] if last else None, size)
    c.execute("INSERT INTO blitz_moves VALUES(?,?,?,?,?,?,?,?)",
              (run, day, pool, stake if pool else None, half_lev if pool else None,
               -parts["trade_cost"], -parts["borrow_cost"], bal + sum(parts.values())))
    if day == r["days"]:
        c.execute("UPDATE blitz_runs SET finished = ? WHERE id = ?", (int(time.time()), run))


def _final(c, r):
    x = c.execute("SELECT balance FROM blitz_moves WHERE run = ? AND day = ?", (r["id"], r["days"])).fetchone()
    return x["balance"] if x else None


def state(c, run):
    """The same shape the page uses for a season, so one screen plays both. Dates appear only at the end."""
    r, data = _get(c, run), market.load()
    moves = c.execute("SELECT * FROM blitz_moves WHERE run = ? ORDER BY day", (run,)).fetchall()
    n, start, over = len(moves), r["start"], len(moves) == r["days"]
    at = start + n                                   # the day to play now
    spy = [data["spy"][start + i] for i in range(n)]
    days, bal = [], rules.START_CENTS
    for m, x in zip(moves, spy):
        days.append({"day": m["day"], "spy": x, "pool": m["pool"], "stake": m["stake"],
                     "leverage": m["half_lev"] / 2 if m["pool"] else None, "before": bal, "after": m["balance"]})
        bal = m["balance"]
    calls = [d for d in days if d["pool"] and rules.is_call(d["pool"])]
    last = None
    if moves:
        m, d = moves[-1], days[-1]
        last = {"day": n, "spy": spy[-1], "pools": {p: market.pools(r["home"])[p][at - 1] for p in rules.POOLS},
                "me": {**d, "pool": d["pool"] or "nocall", "trade_cost": m["trade_cost"], "borrow_cost": m["borrow_cost"]} if m["pool"] or r["home"] else None}
    held = None
    if moves and moves[-1]["pool"]:
        held = {"pool": moves[-1]["pool"], "position": float(rules.position(moves[-1]["stake"], moves[-1]["half_lev"]))}
    path = [rules.START_CENTS] + [d["after"] for d in days]
    nocall = rules.nocall_path(rules.START_CENTS, [data["pools"]["nocall"][start + i] for i in range(n)])
    market_path = rules.spy_path(rules.START_CENTS, spy)
    badges, streak, best = db._badges(days, [], r["home"])
    out = {"run": run, "me": {"name": "", "balance": bal, "right": sum(rules.is_right(d["pool"], d["spy"]) for d in calls),
                              "calls": len(calls), "rounds": 0, "won": 0, "can_restart": False, "referrals": 0,
                              "fees": sum(m["trade_cost"] for m in moves), "borrowed": sum(m["borrow_cost"] for m in moves)},
           "day": {"season": "blitz", "day": min(n + 1, r["days"]), "n": min(n + 1, r["days"]), "length": r["days"],
                   "pg": None if over else data["pg"][at], "pv": None if over else data["pv"][at],
                   "last10": data["spy"][max(0, at - 10):at], "pools": {p: {"players": 0, "money": 0} for p in rules.POOLS},
                   "stats": market.stats(r["home"]), "home": bool(r["home"]), "lock": None, "date": None, "locked": over, "over": over, "notice": None,
                   "paused": None, "held": held, "pick": None, "waiting": [], "last": last},
           "history": {"round": {"n_start_day": 1, "me": path, "nocall": nocall, "spy": market_path, "days": days},
                       "rounds": [], "badges": badges, "streak": streak, "best_streak": best},
           "done": over, "reveal": None}
    if over:
        day, title, story = ALL[r["event"]]
        rival = None
        if r["parent"]:
            p = c.execute("SELECT b.*, q.name FROM blitz_runs b LEFT JOIN players q ON q.id = b.player_id AND NOT q.deleted "
                          "WHERE b.code = ?", (r["parent"],)).fetchone()
            end = _final(c, p) if p else None
            if end is not None:
                rival = {"name": p["name"] or "Your friend", "result": round(float(Fraction(end, rules.START_CENTS) - 1), 4)}
        out["reveal"] = {"from": data["dates"][start], "to": data["dates"][start + r["days"] - 1], "title": title,
                         "story": story, "code": r["code"], "rival": rival, "saved": r["player_id"] is not None}
    return out


def claim(c, run, pid):
    """Attach a run played without an account to the player who just signed up or signed in."""
    c.execute("UPDATE blitz_runs SET player_id = ? WHERE id = ? AND player_id IS NULL", (pid, run))


def owner(c, code):
    r = c.execute("SELECT b.player_id FROM blitz_runs b JOIN players p ON p.id = b.player_id WHERE b.code = ? AND NOT p.deleted",
                  (code,)).fetchone()
    return r["player_id"] if r else None


def mine(c, pid):
    """Finished runs, newest first, for the account panel."""
    out = []
    for r in c.execute("SELECT * FROM blitz_runs WHERE player_id = ? AND finished IS NOT NULL ORDER BY finished DESC LIMIT 20", (pid,)):
        spy = market.load()["spy"][r["start"]:r["start"] + r["days"]]
        out.append({"title": ALL[r["event"]][1], "days": r["days"], "end": _final(c, r), "spy": rules.spy_path(rules.START_CENTS, spy)[-1]})
    return out
