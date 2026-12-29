"""Download prices and write data.json for the game. Run it once before the first game, and again for newer days.
The file stays on your computer: Yahoo's prices are for personal use, so they are not in this repository.

Every choice for a day uses only what was known before that day. The three calls are simple game pieces, not trading advice:
  green  adds the three sector funds with the best last six months, paid for with a loan
  red    sells the market holding for the day
  vol    buys a one-day call and put on the market at a modelled price, so it gains only when the day is big"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.linear_model import LogisticRegression

SECTORS = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
FEE = .0005                 # cost of trading the green funds, as a part of what is traded
MARKUP = 1.05               # one-day options cost a little more than they are worth on paper


def build(p):
    p = p[p.SPY.notna()]
    spy = p.SPY.pct_change(fill_method=None)
    cash = p["^IRX"].ffill().shift(1) / 100 / 252
    # green: chosen from closes two days back, so there is a full day to trade on the choice
    funds = p[SECTORS]
    best = funds.pct_change(126, fill_method=None).rank(axis=1, ascending=False) <= 3
    held = (best / 3.).shift(2)
    green = (held * funds.pct_change(fill_method=None)).sum(axis=1) - FEE * held.diff().abs().sum(axis=1) - cash - .015 / 252
    red = -(spy - cash)
    # vol: the price of an at-the-money call and put is about 0.8 times the expected daily move
    fear = p["^VIX1D"].fillna(.82 * p["^VIX"].ffill()) if "^VIX1D" in p else .82 * p["^VIX"].ffill()
    price = .8 * fear.shift(1) / 100 / np.sqrt(252) * MARKUP
    vol = spy.abs() - price

    # chances shown to the player: a model fitted again each year on earlier years only
    clues = pd.DataFrame({"vix": np.log(p["^VIX"].ffill()), "month": np.log(spy.rolling(21).std()), "week": np.log(spy.abs().rolling(5).mean() + 1e-4)}).shift(1)
    ok, big = clues.notna().all(axis=1) & spy.notna(), (spy.abs() >= .01).astype(int)
    p_up, p_big = pd.Series(np.nan, p.index), pd.Series(np.nan, p.index)
    for year in range(2005, p.index[-1].year + 1):
        old, new = ok & (p.index.year < year), ok & (p.index.year == year)
        if new.any():
            p_big[new] = LogisticRegression().fit(clues[old], big[old]).predict_proba(clues[new])[:, 1]
            p_up[new] = (spy[old] > 0).mean()

    table = pd.DataFrame({"spy": spy, "green": green, "red": red, "vol": vol, "up": p_up, "big": p_big})["2005":].replace([np.inf, -np.inf], np.nan)
    gaps = table.isna().any(axis=1)
    if gaps.mean() > .01:
        raise SystemExit(f"Too many days have missing prices ({gaps.sum()}). Try again later.")
    table = table[~gaps]
    whole = lambda x: [int(round(v * 1e5)) for v in x]
    pct = lambda x: round(100 * float(x), 2)
    day = table.spy
    kinds = {"green": day > 0, "red": day < 0, "vol": day.abs() >= .01}

    def stat(k):
        x, y = table[k], kinds[k]
        return dict(right=pct(x[y].mean()), wrong=pct(x[~y].mean()), up=pct(x[x > 0].mean()), down=pct(x[x <= 0].mean()),
                    gain=round(100 * (x > 0).mean()), job=round(100 * (x[y] > 0).mean()), worst=pct(x.min()))

    calls = {k: whole(table[k]) for k in kinds}
    stats = {k: stat(k) for k in kinds}
    return dict(dates=[t.strftime("%Y%m%d") for t in table.index], spy=whole(day),
                pg=[int(round(100 * v)) for v in table.up], pv=[int(round(100 * v)) for v in table.big],
                pools=calls | {"nocall": whole(day)}, stats=stats | {"nocall": {}}, home={"pools": calls, "stats": stats})


if __name__ == "__main__":
    raw = yf.download(["SPY", "^VIX", "^VIX1D", "^IRX", *SECTORS], start="2002-06-01", auto_adjust=True, progress=False).Close
    raw.index = pd.to_datetime(raw.index).tz_localize(None)
    missing = [t for t in ["SPY", "^VIX", "^IRX", *SECTORS] if t not in raw or raw[t].notna().sum() < 1000]
    if missing:
        raise SystemExit(f"Yahoo did not send prices for {', '.join(missing)}. Try again later.")
    today = pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize()
    data = build(raw[raw.index < today])          # today's session may still be open
    out = Path(__file__).resolve().parent / "data.json"
    out.with_suffix(".tmp").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    out.with_suffix(".tmp").replace(out)
    print(f"{len(data['dates'])} market days, {data['dates'][0]} to {data['dates'][-1]}")
    for k, s in data["home"]["stats"].items():
        print(f"{k:6} added on a right day {s['right']:+.2f}%, on a wrong day {s['wrong']:+.2f}%, worst day {s['worst']:+.2f}%")
