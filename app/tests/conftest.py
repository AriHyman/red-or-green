import json
import sys
from datetime import date, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import db
import market
import rules
import server
from fastapi.testclient import TestClient

PW = "long enough pw"


def fake_data(n=200, last=date(2026, 12, 24)):
    """Every return is a different five-digit number, so a leak is easy to find by searching text."""
    days = [last]
    while len(days) < n:
        days.append(market.step(days[-1], -1, ("20250109",)))
    sign = lambda i: 1 if i % 3 else -1
    out = {"dates": [d.strftime("%Y%m%d") for d in reversed(days)],
            "spy": [sign(i) * (10_000 + i) for i in range(n)], "pg": [55] * n, "pv": [20] * n,
            "pools": {p: [sign(i + k) * (10_000 * (k + 2) // 2 + 500 + i) for i in range(n)] for k, p in enumerate(rules.POOLS)},
            "stats": {p: {"up": 1.0} for p in rules.POOLS},
            "home": {"pools": {p: [sign(i + k) * (300 * (k + 1) + i) for i in range(n)] for k, p in enumerate(rules.POOLS[:3])},
                     "stats": {p: {"up": 1.0} for p in rules.POOLS[:3]}}}
    out["pools"]["nocall"] = list(out["spy"])
    return out


@pytest.fixture
def game(tmp_path, monkeypatch):
    """A fresh database and a data file the test can rewrite."""
    class Game:
        data = fake_data()
        clock = None

        def save(self):
            path = tmp_path / "data.json"
            for x in self.data["home"]["pools"].values():        # tests that add days only care about the old lists
                x += [0] * (len(self.data["dates"]) - len(x))
            path.write_text(json.dumps(self.data))
            market._cache.clear()

        def at(self, *when):
            self.clock = datetime(*when, tzinfo=market.NY)

        def client(self, name=None, host="127.0.0.1"):
            c = TestClient(server.app, base_url="http://localhost", client=(host, 5000), raise_server_exceptions=False)
            if name:
                r = c.post("/api/signup", json={"name": name, "password": PW, "adult": True})
                assert r.status_code == 200, r.text
            return c

    g = Game()
    for k in ("RG_SOLO", "RG_SECURE", "RG_PROXY", "RG_INVITES", "RG_GAME"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("RG_DB", str(tmp_path / "game.db"))
    monkeypatch.setenv("RG_DATA", str(tmp_path / "data.json"))
    monkeypatch.setattr(market, "now", lambda: g.clock or datetime.now(market.NY))
    monkeypatch.setattr(server, "SCRYPT", {"n": 2, "r": 8, "p": 1})
    for lim in (x for x in vars(server).values() if isinstance(x, server.Limiter)):
        lim.tries.clear()
    g.save()
    return g


def pick(c, pool="green", stake=100, leverage=1, **more):
    return c.post("/api/pick", json={"pool": pool, "stake": stake, "leverage": leverage, **more})
