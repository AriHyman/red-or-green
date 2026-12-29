"""The numbers behind the beta decision: who comes back, what they pick, and what the house would earn. Real players only.
Pretend money throughout. Targets and definitions are fixed before a test starts.

Who counts: everyone who made an account in the test group, also people who never picked or later deleted the account.
Active on day N: had a pick for their own Nth market day, or the one before it. Day 1 is the market day after the first."""
import time
from collections import Counter, defaultdict
from datetime import datetime
from html import escape

import blitz
import db
import market
import rules

RESERVE = .10                      # share of fees set aside against losses beyond a player's stake
GATE_DAY14, GATE_SWITCHES, GATE_SENDERS = .30, 1.2, 5
GATE_PEOPLE = 100                  # fewer people than this is a usability round, not a retention result
WINDOW = {1: (2, 2), 7: (6, 7), 14: (13, 14), 20: (19, 20)}
LATE = 75 * 60                     # seconds after the close


def _pct(a, b):
    return None if not b else round(100 * a / b, 1)


def _range(a, n):
    """95% range for a share (Wilson), in whole percent."""
    if not n:
        return None
    z, p = 1.96, a / n
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * (p * (1 - p) / n + z * z / 4 / n / n) ** .5 / (1 + z * z / n)
    return round(100 * max(0, mid - half)), round(100 * min(1, mid + half))


def _retention(ids, first, days, done):
    """{N: (still active, reached that day)}"""
    out = {}
    for n, (lo, hi) in WINDOW.items():
        old = [i for i in ids if first[i] + hi - 1 <= done]
        out[n] = (sum(any(first[i] + k - 1 in days[i] for k in range(lo, hi + 1)) for i in old), len(old))
    return out


def _second_season(ids, first, days, done):
    """People who picked in the first five days of the season after the one they joined in."""
    start = {i: rules.round_start(first[i]) + rules.ROUND_DAYS for i in ids}
    old = [i for i in ids if start[i] + 4 <= done]
    return sum(any(start[i] <= d <= start[i] + 4 for d in days[i]) for i in old), len(old)


def _failures(c, s, done, runs):
    """What went wrong, as plain lines."""
    out = [f"{datetime.fromtimestamp(r['at'], market.NY):%Y-%m-%d %H:%M} {r['kind']} {r['note']}".strip() for r in c.execute("SELECT * FROM events ORDER BY at")]
    if s["mode"] == "live":
        for r in c.execute("SELECT day, MIN(created) AS at FROM ledger WHERE kind = 'pool_result' GROUP BY day"):
            late = r["at"] - market.close_time(db.live_date(s, r["day"])).timestamp()
            if late > LATE:
                out.append(f"day {r['day']} was settled {late / 3600:.1f} hours after the close")
        waiting = (db.open_day(s) or s["day"]) - s["day"]
        if waiting > db.LATE_DAYS:
            out.append(f"{waiting} days are waiting for prices")
    unfinished = sum(r["finished"] is None for r in runs)
    if unfinished:
        out.append(f"{unfinished} of {len(runs)} Blitz games were not finished")
    return out


def collect(c, now=None, cohort=None):
    now = now or time.time()
    s = db.season(c)
    joined = {r["id"]: r for r in c.execute("SELECT * FROM players WHERE NOT is_bot AND (? IS NULL OR cohort = ?)", (cohort, cohort))}
    people = {i: r for i, r in joined.items() if not r["deleted"]}

    done = s["day"] - 1
    picks = [r for r in c.execute("""SELECT k.*, r.spy, r.green, r.red, r.vol, r.nocall FROM picks k JOIN players p ON p.id = k.player_id
                                     JOIN results r ON r.day = k.day WHERE NOT p.is_bot AND NOT p.deleted AND k.made != -1 ORDER BY k.player_id, k.day""") if r["player_id"] in people]
    first, days = {}, defaultdict(set)
    for r in c.execute("SELECT player_id, MIN(day) AS d FROM ledger GROUP BY player_id"):
        first[r["player_id"]] = r["d"]
    for r in c.execute("SELECT player_id, day FROM picks WHERE made != -1"):
        days[r["player_id"]].add(r["day"])
    keep = _retention(joined, first, days, done)
    flows = {}
    for name in ("simple", "open"):
        ids = [i for i, r in joined.items() if r["flow"] == name]
        if ids:
            could = sum(max(0, done - first[i] + 1) for i in ids)
            flows[name] = {"accounts": len(ids), "picked": sum(bool(days[i]) for i in ids), "days_possible": could,
                           "days_picked": sum(sum(d <= done for d in days[i]) for i in ids), "day14": _retention(ids, first, days, done)[14]}
    by_pool = {}
    for pool in rules.POOLS:
        rows = [r for r in picks if r["pool"] == pool]
        if rows:
            by_pool[pool] = {"picks": len(rows), "players": len({r["player_id"] for r in rows}), "average": round(sum(r[pool] for r in rows) / len(rows) / 1000, 2),
                             "lost": sum(r[pool] < 0 for r in rows), "right": sum(rules.is_right(pool, r["spy"]) for r in rows) if rules.is_call(pool) else None}
    seasons = []
    for i in people:
        acc = db.Account(c, i)
        for e in range(rules.ROUND_DAYS, done + 1, rules.ROUND_DAYS):
            if any(rules.round_start(e) <= d <= e for d in days[i]):
                seasons.append(acc.after(e))
    mix = Counter(r["pool"] for r in picks)
    mix["cash"] = sum(max(0, done - first[i] + 1) for i in people) - len(picks)
    lev = Counter(r["half_lev"] / 2 for r in picks)
    per = defaultdict(list)
    for r in picks:
        per[r["player_id"]].append(r)
    switches = weeks = 0
    for rows in per.values():
        switches += sum(a["pool"] != b["pool"] for a, b in zip(rows, rows[1:]))
        weeks += (rows[-1]["day"] - rows[0]["day"] + 1) / 5
    quit_ = []
    for i in people:
        if days[i] and done - max(days[i]) >= 5:                    # no pick for a week of market days
            rows = per.get(i)
            x = None
            if rows:
                r = rows[-1]
                x = round(r[r["pool"]] / 1000 * r["stake"] / 100 * r["half_lev"] / 2, 2)
            quit_.append({"last_seen_day": max(days[i]) - first[i] + 1, "days_played": len(rows or []), "last_result_pct": x,
                          "last_pool": rows[-1]["pool"] if rows else None})

    # money: base balance per settled day from the ledger, so revenue is per dollar actually held
    run, base, sums = {}, {}, defaultdict(int)
    for r in c.execute("""SELECT l.player_id, l.life, l.day, l.kind, l.amount, p.is_bot FROM ledger l JOIN players p ON p.id = l.player_id
                          WHERE NOT p.is_bot ORDER BY l.player_id, l.life, l.day, l.id"""):
        key = (r["player_id"], r["life"])
        if r["kind"] in ("trade_cost", "borrow_cost", "pool_result"):
            base.setdefault((*key, r["day"]), run.get(key, 0))
            sums[(*key, r["day"], r["kind"])] += r["amount"]
        run[key] = run.get(key, 0) + r["amount"]
    money = {}
    short = 0
    for r in picks:
        b = base.get((r["player_id"], r["life"], r["day"]), 0)
        short += rules.shortfall(b, r["stake"], r["half_lev"], r[r["pool"]], r["spy"] if s["home"] else None)
    seg = {"under $8,000": (0, 800_000), "$8,000 to $12,000": (800_000, 1_200_000), "over $12,000": (1_200_000, 10 ** 15), "all": (0, 10 ** 15)}
    for name, (lo, hi) in seg.items():
        keys = [k for k, b in base.items() if lo <= b < hi]
        held = sum(base[k] for k in keys)
        fee = -sum(sums[(*k, "trade_cost")] for k in keys)
        loan = -sum(sums[(*k, "borrow_cost")] for k in keys)
        money[name] = {"player_days": len(keys), "average_balance": held / len(keys) / 100 if keys else 0, "fees": fee / 100, "borrowing": loan / 100,
                       "per_1000_a_year": round((fee + loan) / held * 252 * 1000, 2) if held else None}
    runs = [r for r in c.execute("SELECT * FROM blitz_runs") if cohort is None or r["player_id"] in joined]
    codes = c.execute("SELECT COUNT(*) AS n, COUNT(used_by) AS used FROM invites WHERE ? IS NULL OR cohort = ?", (cohort, cohort)).fetchone()
    everyone = c.execute("SELECT * FROM blitz_runs").fetchall()
    owner = {r["code"]: r["player_id"] for r in everyone}
    played = [r for r in everyone if owner.get(r["parent"]) in joined and owner[r["parent"]] != r["player_id"]]
    game = {n: (sum(r["finished"] is not None for r in runs if r["days"] == n), sum(r["days"] == n for r in runs)) for n in blitz.LENGTHS}
    return {"when": datetime.fromtimestamp(now, market.NY).strftime("%Y-%m-%d %H:%M"), "mode": s["mode"], "cohort": cohort, "accounts": len(joined), "deleted": len(joined) - len(people),
            "activated": sum(bool(days[i]) for i in joined), "players": len(people), "settled_days": done, "flows": flows, "by_pool": by_pool,
            "second_season": _second_season(joined, first, days, done), "seasons": len(seasons), "seasons_down": sum(x < rules.START_CENTS for x in seasons),
            "invites": {"made": codes["n"], "used": codes["used"], "links_copied": sum(r["shared"] is not None and r["player_id"] in joined for r in everyone),
                        "links_played": len(played), "accounts_from_links": sum(p["referred_by"] in joined for p in c.execute("SELECT referred_by FROM players WHERE referred_by IS NOT NULL AND NOT is_bot"))},
            "failures": _failures(c, s, done, runs),
            "retention": keep, "blitz": game, "challenges_played": sum(r["parent"] is not None for r in runs),
            "challenge_senders": len({owner[r["parent"]] for r in played}),
            "joined_from_links": sum(p["referred_by"] is not None for p in people.values()),
            "pools": dict(mix), "leverage": dict(sorted(lev.items())), "switches_a_week": round(switches / weeks, 2) if weeks else None,
            "quit": quit_, "money": money, "loss_beyond_stake": short / 100,
            "reserve": round(RESERVE * money["all"]["fees"], 2), "problems": db.reconcile(c)}


def verdict(d):
    a, n = d["retention"][14]
    if n < GATE_PEOPLE:
        return f"Usability round, no retention claim: {n} people have reached day 14, and a claim needs {GATE_PEOPLE}."
    ok = a / n >= GATE_DAY14 and (d["switches_a_week"] or 0) >= GATE_SWITCHES and d["challenge_senders"] >= GATE_SENDERS
    return ("Pass" if ok else "Not yet") + f": {a} of {n} active on day 14, {_pct(a, n)}% (needs 30%), {d['switches_a_week']} switches a week (needs 1.2), {d['challenge_senders']} players whose challenge someone played (needs 5)."


def _of(a, n):
    r = _range(a, n)
    return f"{a} of {n}" + (f" ({_pct(a, n)}%, true rate likely {r[0]}% to {r[1]}%)" if r else "")


def text(d):
    group = f"group '{d['cohort']}'" if d["cohort"] is not None else "everyone"
    out = [f"Red or Green, {d['mode']}, {d['when']}, {group}. {d['accounts']} accounts, {d['settled_days']} days settled. Pretend money.", "GATE  " + verdict(d)]
    v = d["invites"]
    out += [f"Accounts made: {d['accounts']}, later deleted: {d['deleted']}", f"Made at least one pick: {_of(d['activated'], d['accounts'])}"]
    out += [f"Active on day {n}: {_of(a, b)}" for n, (a, b) in d["retention"].items()]
    out.append(f"Picked again in the next season: {_of(*d['second_season'])}")
    out.append(f"Invite codes made: {v['made']}, used: {v['used']}. Challenge links copied: {v['links_copied']}, played by someone else: {v['links_played']}, accounts from links: {v['accounts_from_links']}")
    out.append(f"Seasons finished below the starting $10,000: {_of(d['seasons_down'], d['seasons'])}")
    for k, m in d["by_pool"].items():
        out.append(f"Pool {k}: {m['picks']} picks by {m['players']} people, " + (f"{m['right']} right, " if m["right"] is not None else "") + f"{m['lost']} lost money, average day {m['average']:+.2f}% before costs")
    for k, m in d["flows"].items():
        out.append(f"{'One-choice' if k == 'simple' else 'Open-ended'} screen: {m['accounts']} accounts, {m['picked']} ever picked, picked on {m['days_picked']} of {m['days_possible']} possible days, active on day 14: {_of(*m['day14'])}")
    if len(d["flows"]) == 2:
        out.append("The two screens differ only if their day-14 ranges do not overlap. With under 100 people in each they almost always will.")
    out += [f"Blitz of {n} days: {a} of {b} finished" + (f" ({_pct(a, b)}%)" if b else "") for n, (a, b) in d["blitz"].items()]
    out.append(f"Pool changes a week for each player: {d['switches_a_week']}")
    t = sum(d["pools"].values()); out.append("Where the days went: " + (", ".join(f"{k} {_pct(v, t)}%" for k, v in d["pools"].items()) if t else "no days yet"))
    t = sum(d["leverage"].values()); out.append("Leverage: " + (", ".join(f"{k:g}x {_pct(v, t)}%" for k, v in d["leverage"].items()) if t else "no picks yet"))
    for k, m in d["money"].items():
        if m["player_days"]:
            out.append(f"Income, {k}: fees ${m['fees']:,.2f}, borrowing ${m['borrowing']:,.2f}, ${m['per_1000_a_year']:,.0f} a year per $1,000 of balance")
    out.append(f"Losses beyond a stake: ${d['loss_beyond_stake']:,.2f}. Reserve at 10% of fees: ${d['reserve']:,.2f}")
    out += [f"Stopped playing: last seen on day {q['last_seen_day']}, {q['days_played']} days played, last result {q['last_result_pct']}% in {q['last_pool']}" for q in d["quit"][:30]]
    out += [f"Failure: {x}" for x in d["failures"][:40]] or ["Failures: none recorded"]
    out.append("Books: " + ("every balance matches a full recalculation" if not d["problems"] else f"{len(d['problems'])} PROBLEMS: " + "; ".join(d["problems"][:5])))
    return "\n".join(out)


def html(d):
    lines = text(d).split("\n")
    rows = "".join(f"<li>{escape(x)}</li>" for x in lines[2:])
    return ("<!DOCTYPE html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Red or Green report</title>"
            "<style>body{font:16px/1.6 system-ui;max-width:760px;margin:32px auto;padding:0 16px;color-scheme:light dark}li{margin:6px 0}.g{font-size:20px;font-weight:650}</style>"
            f"<h1>Red or Green report</h1><p>{escape(lines[0])}</p><p class=g>{escape(lines[1][6:])}</p><ul>{rows}</ul>")
