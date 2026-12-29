"""Run the game: seasons, settlement, corrections, backups, players, invites and the beta report."""
import argparse
import json
import os
import secrets
import sqlite3
import sys
from pathlib import Path

import db
import market
import rules


def usd(cents):
    return f"${cents / 100:,.2f}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="start a season in a new database")
    p.add_argument("--mode", choices=("practice", "live"), required=True)
    p.add_argument("--start", type=int, help="practice: index in data.json. live: YYYYMMDD. Omit to choose for you")
    p = sub.add_parser("settle", help="settle the current day, then bots pick for the next one")
    p.add_argument("--day", type=int, help="season day to settle; does nothing if it is already settled")
    p.add_argument("--force", action="store_true", help="accept a move outside the sane range, after checking it by hand")
    p = sub.add_parser("correct", help="the price file was fixed: post the difference for a day that is already settled")
    p.add_argument("--day", type=int, required=True)
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("void", help="send every pick for an unsettled day back to cash, for a halt or a broken feed")
    p.add_argument("--day", type=int, required=True)
    sub.add_parser("reconcile", help="recalculate every balance from scratch and compare it with the ledger")
    p = sub.add_parser("backup", help="safe copy while the game is running")
    p.add_argument("path")
    sub.add_parser("pause", help="stop new picks"); sub.add_parser("resume")
    p = sub.add_parser("notice", help="message shown to every player; no text removes it")
    p.add_argument("text", nargs="?", default="")
    p = sub.add_parser("invite", help="make one-use invite codes (server needs RG_INVITES=1)")
    p.add_argument("n", type=int)
    p.add_argument("--cohort", default="", help="name of the test group, such as usability or main")
    p.add_argument("--compare", action="store_true", help="half get the one-choice screen and half the open-ended one, in random order")
    p = sub.add_parser("report", help="counts, retention, picks, simulated income and the go or no-go line")
    p.add_argument("--cohort", help="only this test group")
    p.add_argument("--html", help="also write it as a page")
    p = sub.add_parser("player", help="help one player")
    p.add_argument("name"); g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--reset", action="store_true", help="new random password, printed once")
    g.add_argument("--rename"); g.add_argument("--suspend", action="store_true"); g.add_argument("--allow", action="store_true")
    sub.add_parser("status")
    sub.add_parser("revenue")
    p = sub.add_parser("bots", help="keep N simulated players, shown as bots")
    p.add_argument("n", type=int)
    p = sub.add_parser("closed", help="live: mark a surprise market closure, that day moves to the next session")
    p.add_argument("date", help="YYYYMMDD")
    p.add_argument("--undo", action="store_true")
    a = ap.parse_args(argv)
    try:
        run(a)
    except (db.GameError, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def run(a):
    if a.cmd == "init":
        db.init(a.mode, a.start)
        print(f"{a.mode} season ready, day 1 is open")
        return
    with db.tx() as c:
        s = db.season(c)
    if a.cmd == "settle":
        day = s["day"] if a.day is None else a.day
        if db.settle(day, a.force):
            db.run_bots()
            print(f"settled day {day}")
        else:
            print(f"day {day} was already settled, nothing changed")
    elif a.cmd == "bots":
        print(f"{db.run_bots(a.n)} bots, all with a pick for the open day")
    elif a.cmd == "closed":
        if s["mode"] != "live":
            raise db.GameError("only a live season has a calendar")
        close_day(market.parse(a.date), a.undo)
        print(f"{a.date} marked as {'open again' if a.undo else 'closed'}")
    elif a.cmd == "correct":
        n = db.correct(a.day, a.force)
        with db.tx(True) as c:
            db.note_event(c, "corrected", f"day {a.day}, {n} balances changed")
            if n:
                c.execute("UPDATE settings SET notice = ?", (f"The price for day {a.day} was wrong and has been corrected. Balances now include the difference.",))
        print(f"day {a.day} corrected, {n} balances changed")
    elif a.cmd == "void":
        if a.day < s["day"]:
            raise db.GameError("that day is already settled, use correct")
        with db.tx(True) as c:
            n = c.execute("DELETE FROM picks WHERE day = ?", (a.day,)).rowcount
            db.note_event(c, "cancelled", f"day {a.day}, {n} picks")
            stay = "in the market" if s["home"] else "in cash"
            c.execute("UPDATE settings SET notice = ?", (f"Day {a.day} was cancelled. Everyone's money stays {stay} for that day.",))
        print(f"{n} picks sent back to cash")
    elif a.cmd == "reconcile":
        with db.tx() as c:
            bad = db.reconcile(c)
        print("\n".join(bad) or "every balance matches a full recalculation")
        if bad:
            raise db.GameError(f"{len(bad)} differences")
    elif a.cmd == "backup":
        if Path(a.path).exists():
            raise db.GameError("that file already exists")
        src, out = sqlite3.connect(os.environ.get("RG_DB") or db.DEFAULT_DB), sqlite3.connect(a.path)
        src.backup(out)
        ok = out.execute("PRAGMA integrity_check").fetchone()[0]
        out.close(); src.close()
        if ok != "ok":
            raise db.GameError(f"backup is damaged: {ok}")
        print(f"backup written and checked: {a.path}")
    elif a.cmd in ("pause", "resume"):
        with db.tx(True) as c:
            c.execute("UPDATE settings SET paused = ?", (int(a.cmd == "pause"),))
            if a.cmd == "pause":
                db.note_event(c, "paused")
        print("new picks are " + ("paused" if a.cmd == "pause" else "open"))
    elif a.cmd == "notice":
        with db.tx(True) as c:
            c.execute("UPDATE settings SET notice = ?", (a.text[:300],))
        print("notice " + ("set" if a.text else "removed"))
    elif a.cmd == "invite":
        codes = [secrets.token_hex(4) for _ in range(a.n)]
        with db.tx(True) as c:
            flows = [("simple", "open")[i % 2] if a.compare else "" for i in range(a.n)]
            secrets.SystemRandom().shuffle(flows)
            c.executemany("INSERT INTO invites(code, cohort, flow) VALUES(?,?,?)", [(x, a.cohort, f) for x, f in zip(codes, flows)])
        print("\n".join(codes))
    elif a.cmd == "report":
        import report
        with db.tx() as c:
            d = report.collect(c, cohort=a.cohort)
        print(report.text(d))
        if a.html:
            Path(a.html).write_text(report.html(d), encoding="utf-8")
    elif a.cmd == "player":
        help_player(a)
    elif a.cmd == "status":
        day = db.open_day(s)
        with db.tx() as c:
            n, bots = c.execute("SELECT COUNT(*), COALESCE(SUM(is_bot), 0) FROM players WHERE NOT deleted").fetchone()
            picks = c.execute("SELECT COUNT(*) FROM picks WHERE day = ?", (day,)).fetchone()[0]
        print(f"mode {s['mode']}, next day to settle {s['day']} (round {rules.round_of(s['day'])}, "
              f"day {rules.day_in_round(s['day'])}), open for picks: {day or 'none, season over'}")
        print(f"players {n - bots}, bots {bots}, picks for the open day {picks}")
        if s["mode"] == "live":
            d = db.live_date(s, day)
            print(f"open day {d}, locks {market.lock_time(d, s['closed'])}")
    else:
        with db.tx() as c:
            for who, r in db.revenue(c).items():
                print(f"{who}: trading fees {usd(r['trade_cost'])}, borrowing {usd(r['borrow_cost'])}, "
                      f"total {usd(sum(r.values()))} (pretend money)")


def close_day(d, undo):
    key = d.strftime("%Y%m%d")
    with db.tx(True) as c:
        s = db.season(c)
        if d < db.live_date(s, s["day"]) and not (undo and key in s["closed"]):
            raise db.GameError("that day is already settled")
        closed = {*s["closed"]}
        if undo:
            if key not in closed:
                raise db.GameError("that day is not marked as closed")
            closed.discard(key)
        else:
            closed.add(key)
        closed, start = tuple(sorted(closed)), s["start"]
        # Day 1 itself was closed: the season starts at the next real session.
        if not market.is_session(market.parse(start), closed):
            if s["day"] != 1:
                raise db.GameError("the first day is already settled")
            start = int(market.step(market.parse(start), 1, closed).strftime("%Y%m%d"))
        c.execute("UPDATE settings SET closed = ?, start = ?", (json.dumps(closed), start))


def help_player(a):
    import server
    with db.tx(True) as c:
        p = c.execute("SELECT * FROM players WHERE name_key = ? AND NOT is_bot AND NOT deleted", (a.name.lower(),)).fetchone()
        if not p:
            raise db.GameError("no player with that name")
        if a.rename:
            if not server.re.fullmatch(r"[A-Za-z0-9_]{3,20}", a.rename):
                raise db.GameError("use 3 to 20 letters, digits or underscores")
            if server.TAKEN.match(a.rename):
                raise db.GameError("that name is reserved")
            try:
                c.execute("UPDATE players SET name = ?, name_key = ? WHERE id = ?", (a.rename, a.rename.lower(), p["id"]))
            except sqlite3.IntegrityError:
                raise db.GameError("that name is taken") from None
            print("renamed")
            return
        c.execute("DELETE FROM sessions WHERE player_id = ?", (p["id"],))
        if a.reset:
            word, salt = secrets.token_urlsafe(9), secrets.token_bytes(16)
            c.execute("UPDATE players SET salt = ?, pw_hash = ? WHERE id = ?", (salt, server.hash_password(word, salt), p["id"]))
            print(f"new password for {p['name']}: {word}")
        else:
            c.execute("UPDATE players SET suspended = ? WHERE id = ?", (int(a.suspend), p["id"]))
            print("suspended" if a.suspend else "allowed again")


if __name__ == "__main__":
    sys.exit(main())
