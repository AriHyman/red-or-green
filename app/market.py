"""Read-only market data plus the New York Stock Exchange calendar used for the live lock."""
import json
import os
from bisect import bisect_left
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data.json"
_cache = {}


def now():
    return datetime.now(NY)


def home_game():
    """RG_GAME=home: new seasons and Blitz games keep the whole balance in the market, and a call goes on top."""
    return os.environ.get("RG_GAME") == "home"


def pools(home=False):
    """Daily pool returns. In a home game: what a call adds to the market, and nothing for staying in it."""
    data = load()
    return data["home"]["pools"] if home else data["pools"]


def stats(home=False):
    data = load()
    return data["home"]["stats"] if home else data["stats"]


VOL_FROM = "20230425"                  # before this the one-day options are priced with a stand-in


def _a_year(x):
    x = [v for v in x if type(v) is int]          # a broken value is refused when its day is settled
    total = 1.0
    for v in x:
        total *= 1 + v / 1e5
    return round(100 * (max(total, 1e-9) ** (252 / len(x)) - 1), 1) if x else None


def _finish(data):
    """Put the plain market in the fourth pool, and work out what each pool made for someone who stayed in it every day."""
    x = [v for v in data["spy"] if type(v) is int]
    up, down = [v for v in x if v > 0], [v for v in x if v <= 0]
    mean = lambda y: round(sum(y) / len(y) / 1000, 2) if y else 0.0
    data["pools"]["nocall"] = list(data["spy"])
    data["stats"]["nocall"] = {"up": mean(up), "down": mean(down), "right": mean(up), "wrong": mean(down), "any": mean(x),
                               "gain": round(100 * len(up) / len(x)), "job": 100, "worst": round(min(x) / 1000, 2)}
    since = bisect_left(data["dates"], VOL_FROM)
    for k, x in data["pools"].items():
        data["stats"][k]["held"] = _a_year(x[since:] if k == "vol" and len(x) - since > 60 else x)
    if "home" in data:
        h = data["home"]
        for k, x in h["pools"].items():
            h["stats"][k]["held"] = _a_year(x[since:] if k == "vol" and len(x) - since > 60 else x)
        h["pools"]["nocall"] = [0] * len(data["dates"])
        h["stats"]["nocall"] = {"right": 0, "wrong": 0, "up": 0, "down": 0, "gain": 0, "job": 0, "worst": 0, "held": 0}
    return data


def load():
    """data.json, reloaded when the file changes. A half-written file keeps the last good copy."""
    path = os.environ.get("RG_DATA") or str(DEFAULT_DATA)
    stamp = (os.stat(path).st_mtime_ns,)
    old = _cache.get(path)
    if old and old[0] == stamp:
        return old[1]
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        n = len(data["dates"])
        if any(len(x) != n for x in (data["spy"], data["pg"], data["pv"], *data["pools"].values(), *data.get("home", {}).get("pools", {}).values())):
            raise ValueError("data.json lists have different lengths")
    except ValueError:
        if old:
            return old[1]
        raise
    _cache[path] = (stamp, _finish(data))
    return data


def _nth(year, month, weekday, n):
    d = date(year, month, 1)
    return d + timedelta((weekday - d.weekday()) % 7 + 7 * (n - 1))


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    x = h + k - 7 * m + 114
    return date(y, x // 31, x % 31 + 1)


@lru_cache(None)
def holidays(year):
    last_monday = date(year, 5, 31) - timedelta(date(year, 5, 31).weekday())
    days = {_nth(year, 1, 0, 3), _nth(year, 2, 0, 3), _easter(year) - timedelta(2), last_monday,
            _nth(year, 9, 0, 1), _nth(year, 11, 3, 4)}
    fixed = [date(year, 1, 1), date(year, 7, 4), date(year, 12, 25)]
    if year >= 2022:
        fixed.append(date(year, 6, 19))
    for d in fixed:
        if d.weekday() == 6:
            d += timedelta(1)
        elif d.weekday() == 5:
            if d.month == 1:      # New Year's Day on a Saturday is not moved to Friday
                continue
            d -= timedelta(1)
        days.add(d)
    return frozenset(days)


def is_session(d, closed=()):
    return d.weekday() < 5 and d not in holidays(d.year) and d.strftime("%Y%m%d") not in closed


def step(d, n, closed=()):
    """The session n places after d (or before, when n is negative)."""
    one = timedelta(1 if n > 0 else -1)
    for _ in range(abs(n)):
        d += one
        while not is_session(d, closed):
            d += one
    return d


def close_time(d):
    early = (d.month, d.day) in ((7, 3), (12, 24)) or d == _nth(d.year, 11, 3, 4) + timedelta(1)
    return datetime.combine(d, time(13 if early else 16), NY)


def lock_time(d, closed=()):
    """15 minutes before the close of the session before d: 15:45, or 12:45 when that session closes early."""
    return close_time(step(d, -1, closed)) - timedelta(minutes=15)


def parse(s):
    return datetime.strptime(str(s), "%Y%m%d").date()
