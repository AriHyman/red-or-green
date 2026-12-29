"""Red or Green web server. Pretend money only: there is no way to pay in or cash out."""
import argparse
import base64
import hashlib
import hmac
import ipaddress
import os
import re
import secrets
import sqlite3
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, field_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

import blitz
import db
import market

INDEX = Path(__file__).resolve().parent / "static" / "index.html"
COOKIE = "rg_session"
SESSION_SECONDS = 30 * 24 * 3600
MAX_BODY = 4096
SCRYPT = {"n": 2 ** 14, "r": 8, "p": 5}
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                               "img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; "
                               "form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin",
    "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()", "Cache-Control": "no-store"}


def secure():
    return os.environ.get("RG_SECURE") == "1"


# ---- passwords, sessions, limits ----

_hash_slots = threading.Semaphore(2)       # each hash needs 16 MB and about 0.2 seconds of a processor
_hash_queue = threading.Semaphore(12)      # running and waiting. More would take every worker and freeze the game
_NO_SALT = secrets.token_bytes(16)


def hash_password(password, salt):
    if not _hash_queue.acquire(blocking=False):
        raise db.GameError("many people are signing in right now, try again in a few seconds", 503)
    try:
        with _hash_slots:
            return hashlib.scrypt(password.encode("utf-8", "surrogatepass"), salt=salt, **SCRYPT)
    finally:
        _hash_queue.release()


COMMON = set('''password passwort passw pass letmein welcome admin administrator login qwerty qwertyuiop qwertz azerty asdf
asdfgh asdfghjkl zxcvbn zxcvbnm iloveyou monkey dragon football baseball basketball soccer hockey superman batman pokemon
princess sunshine shadow master michael jordan jennifer charlie ashley nicole jessica daniel abc abcd abcdef abcdefgh
trustno starwars whatever freedom hello hellohello secret changeme test testtest guest user computer internet samsung google
facebook summer winter spring autumn money bitcoin redorgreen redgreen green stocks market trading pretend nocall'''.split())


def weak(password, name=""):
    """A password that guessing lists try first. A short list, not a full one. Digits and signs around a common word do not help."""
    v = password.lower()
    core = re.sub("[^a-z]", "", v.translate(str.maketrans("013457@$!", "oleastasi")))
    plain = re.sub("[^a-z]", "", v)
    runs = "01234567890123456789 98765432109876543210"
    return (len(set(v)) < 3 and v.isascii() or v in runs or bool({core, plain} & COMMON)
            or bool(name) and name.lower() in v and len(v) < len(name) + 6)


class Limiter:
    """At most `count` tries per key in `seconds`. Kept in memory, so run one server process."""

    def __init__(self, count, seconds):
        self.count, self.seconds = count, seconds
        self.tries, self.lock = defaultdict(deque), threading.Lock()

    def allow(self, key):
        now = time.monotonic()
        with self.lock:
            if len(self.tries) > 10_000:
                live = {k: q for k, q in self.tries.items() if q and q[-1] > now - self.seconds}
                self.tries = defaultdict(deque, live)
            q = self.tries[key]
            while q and q[0] <= now - self.seconds:
                q.popleft()
            if len(q) >= self.count:
                return False
            q.append(now)
            return True

    def clear(self, key):
        with self.lock:
            self.tries.pop(key, None)


# A name is limited per address, so a stranger cannot lock a player out. by_name_all still slows a spread-out attack.
by_name, by_name_all, by_client = Limiter(10, 300), Limiter(200, 300), Limiter(40, 300)
signups, blitzes = Limiter(40, 3600), Limiter(200, 3600)
by_address = Limiter(900, 60)              # everything together. A page left open asks about once every 45 seconds
TAKEN = re.compile(r"(?i)^(bot_.*|nocall.*|.*admin.*|.*moderator.*|mod|house|support|the_?market|market|staff|official.*|system|red_?or_?green|you)$")


def check_limit(ok):
    if not ok:
        raise HTTPException(429, "too many tries, wait a few minutes")


def address_group(host):
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host
    if ip.version == 4:
        return host
    return str(ip.ipv4_mapped or ipaddress.ip_network((ip, 64), strict=False))


def client_of(request):
    return address_group(request.client.host) if request.client else "unknown"


def token_hash(token):
    return hashlib.sha256(token.encode("utf-8", "surrogatepass")).hexdigest()


def start_session(c, pid):
    token, now = secrets.token_urlsafe(32), int(time.time())
    c.execute("DELETE FROM sessions WHERE expires <= ?", (now,))
    c.execute("INSERT INTO sessions(token_hash, player_id, expires) VALUES(?,?,?)",
              (token_hash(token), pid, now + SESSION_SECONDS))
    return token


def signed_in(body, token):
    response = JSONResponse(body)
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict", secure=secure(), path="/")
    return response


def signed_out():
    response = JSONResponse({"ok": True})
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict", secure=secure())
    return response


def player_id(c, request):
    db.season(c)                           # a clear 503 when there is no season yet
    row = c.execute("SELECT s.player_id FROM sessions s JOIN players p ON p.id = s.player_id "
                    "WHERE s.token_hash = ? AND s.expires > ? AND NOT p.suspended AND NOT p.deleted",
                    (token_hash(request.cookies.get(COOKIE, "")), int(time.time()))).fetchone()
    if not row:
        raise HTTPException(401, "please sign in")
    return row["player_id"]


def maybe_player(c, request):
    try:
        return player_id(c, request)
    except (HTTPException, db.GameError):
        return None


_visited = set()


def seen_today(pid):
    """One row per player per day, for the retention report."""
    key = (os.environ.get("RG_DB"), pid, market.now().date().isoformat())
    if key not in _visited:
        with db.tx(True) as c:
            c.execute("INSERT OR IGNORE INTO visits(player_id, date) VALUES(?,?)", key[1:])
        if len(_visited) > 50_000:
            _visited.clear()
        _visited.add(key)


# ---- the shell around every request ----

def origin_ok(headers):
    origin = headers.get(b"origin")
    if origin is None:                     # browsers always send Origin on a cross-site POST
        return headers.get(b"sec-fetch-site", b"same-origin") in (b"same-origin", b"none")
    try:
        parts = urlsplit(origin.decode("ascii"))
    except ValueError:
        return False
    schemes = ("https",) if secure() else ("http", "https")
    return parts.scheme in schemes and parts.netloc.lower().encode() == headers.get(b"host", b"").lower()


class Shell:
    """Security headers, Origin check and body limit."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                extra = dict(HEADERS)
                if secure():
                    extra["Strict-Transport-Security"] = "max-age=31536000"
                message = {**message, "headers": [*message.get("headers", []),
                                                  *((k.lower().encode(), v.encode()) for k, v in extra.items())]}
            await send(message)

        async def refuse(status, text):
            await JSONResponse({"error": text}, status)(scope, receive, send_with_headers)

        if scope["path"].startswith("/api/") and scope.get("client") and not by_address.allow(address_group(scope["client"][0])):
            return await refuse(429, "too many requests, wait a minute")
        if scope["method"] in ("GET", "HEAD"):
            return await self.app(scope, receive, send_with_headers)
        if not origin_ok(dict(scope["headers"])):
            return await refuse(403, "that request came from another site")
        body, more = b"", True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)
            if len(body) > MAX_BODY:
                return await refuse(413, "that request is too large")
        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, send_with_headers)


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(Shell)


@app.exception_handler(db.GameError)
async def game_error(request, e):
    return JSONResponse({"error": str(e)}, e.status)


@app.exception_handler(sqlite3.OperationalError)
async def busy(request, e):
    if "locked" not in str(e) and "busy" not in str(e):
        raise e
    return JSONResponse({"error": "the game is busy, try again in a moment"}, 503, {"Retry-After": "5"})


@app.exception_handler(UnicodeEncodeError)
async def bad_text(request, e):
    return JSONResponse({"error": "that text has a character we cannot use"}, 422)


@app.exception_handler(StarletteHTTPException)
async def http_error(request, e):
    return JSONResponse({"error": str(e.detail)}, e.status_code)


@app.exception_handler(RequestValidationError)
async def bad_input(request, e):           # never echo the input, it may hold a password
    err = e.errors()[0]
    field = next((x for x in reversed(err["loc"]) if isinstance(x, str) and x != "body"), None)
    if err["type"] == "value_error":
        text = str(err["ctx"]["error"])
    elif err["type"] == "json_invalid" or field is None:
        text = "that request is not valid JSON"
    else:
        text = f"{field} is missing or not valid" if field in ALL_FIELDS else "unknown field in the request"
    return JSONResponse({"error": text}, 422)


# ---- requests ----

class Body(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Login(Body):
    name: str
    password: str


class Delete(Body):
    password: str


class NewPassword(Body):
    old: str
    new: str


class Signup(Login):
    adult: bool
    code: str | None = None                # invite code, when invites are on
    ref: str | None = None                 # the challenge link that brought the player here
    run: str | None = None                 # a Blitz played before signing up

    @field_validator("name")
    @classmethod
    def good_name(cls, v):
        if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", v):
            raise ValueError("use 3 to 20 letters, digits or underscores for the name")
        if TAKEN.match(v):
            raise ValueError("that name is reserved, choose another")
        return v

    @field_validator("password")
    @classmethod
    def good_password(cls, v, info):
        if not 8 <= len(v) <= 200:
            raise ValueError("use 8 to 200 characters for the password")
        if weak(v, info.data.get("name", "")):
            raise ValueError("that password is too easy to guess, try three or four unrelated words")
        return v

    @field_validator("adult")
    @classmethod
    def is_adult(cls, v):
        if not v:
            raise ValueError("this game is for adults only")
        return v


class Empty(Body):
    day: int | None = None


class BlitzStart(Body):
    days: Literal[5, 20] = 20
    code: str | None = None
    pack: bool = False


class Shared(Body):
    run: str


class Size(Body):
    pool: Literal["green", "red", "vol", "nocall"] | None
    stake: float = 25
    leverage: float = 1
    day: int | None = None                 # optional: refuse the pick if this day has locked meanwhile

    @field_validator("stake")
    @classmethod
    def good_stake(cls, v):
        if v not in range(10, 101, 5):     # also catches NaN and infinity
            raise ValueError("stake goes from 10 to 100 in steps of 5")
        return v

    @field_validator("leverage")
    @classmethod
    def good_leverage(cls, v):
        if v not in (1, 1.5, 2, 2.5, 3):
            raise ValueError("leverage goes from 1 to 3 in steps of 0.5")
        return v


class Pick(Size):
    pool: Literal["green", "red", "vol", "nocall"]
    stake: float
    leverage: float


class BlitzMove(Size):
    run: str
    day: int


ALL_FIELDS = {*Signup.model_fields, *NewPassword.model_fields, *Pick.model_fields, *BlitzStart.model_fields, *BlitzMove.model_fields}


def invites_on():
    return os.environ.get("RG_INVITES") == "1"


@app.get("/api/config")
def config():
    return {"invites": invites_on(), "start": db.rules.START_CENTS, "home": market.home_game()}


@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    """For an outside monitor: 200 when players can play, 503 when prices or settlement are late."""
    with db.tx() as c:
        s = db.season(c)
    day = db.open_day(s)
    waiting = 0 if day is None else day - s["day"]
    ok = waiting <= db.LATE_DAYS
    return JSONResponse({"ok": ok, "mode": s["mode"], "next_to_settle": s["day"], "waiting": waiting, "paused": bool(s["paused"])}, 200 if ok else 503)


@app.post("/api/signup")
def signup(body: Signup, request: Request):
    check_limit(signups.allow(client_of(request)))
    if invites_on():
        with db.tx() as c:
            db.season(c)
            if not c.execute("SELECT 1 FROM invites WHERE code = ? AND used_by IS NULL", ((body.code or "").strip(),)).fetchone():
                raise HTTPException(403, "that invite code does not work")
    salt = secrets.token_bytes(16)
    pw_hash = hash_password(body.password, salt)
    with db.tx(True) as c:                 # and again here, so two people cannot use one code at the same time
        invite = c.execute("SELECT * FROM invites WHERE code = ? AND used_by IS NULL", ((body.code or "").strip(),)).fetchone() if invites_on() else None
        if invites_on() and not invite:
            raise HTTPException(403, "that invite code does not work")
        pid = db.create_player(c, body.name, salt, pw_hash, referred_by=blitz.owner(c, body.ref) if body.ref else None,
                               cohort=invite["cohort"] if invite else "", flow=invite["flow"] if invite else "")
        if invites_on():
            c.execute("UPDATE invites SET used_by = ?, used = ? WHERE code = ?", (pid, int(time.time()), body.code.strip()))
        if body.run:
            blitz.claim(c, body.run, pid)
        token, me = start_session(c, pid), db.me_json(c, pid)
    return signed_in(me, token)


@app.post("/api/login")
def login(body: Login, request: Request):
    key = body.name.lower()[:100]
    check_limit(by_client.allow(client_of(request)) and by_name.allow((key, client_of(request))) and by_name_all.allow(key))
    with db.tx() as c:
        db.season(c)
        player = c.execute("SELECT * FROM players WHERE name_key = ? AND NOT is_bot AND NOT deleted",
                           (key.encode("utf-8", "replace").decode(),)).fetchone()
    # Unknown names cost the same time and get the same answer as a wrong password.
    given = hash_password(body.password[:201], player["salt"] if player else _NO_SALT)
    if not hmac.compare_digest(given, player["pw_hash"] if player else bytes(64)) or not player:
        raise HTTPException(401, "wrong name or password")
    if player["suspended"]:
        raise HTTPException(403, "this account is paused, ask the person who invited you")
    by_name.clear((key, client_of(request)))
    with db.tx(True) as c:
        if db.get_player(c, player["id"])["pw_hash"] != player["pw_hash"]:      # changed or deleted while we were checking
            raise HTTPException(401, "wrong name or password")
        token, me = start_session(c, player["id"]), db.me_json(c, player["id"])
    return signed_in(me, token)


@app.post("/api/logout")
def logout(request: Request):
    with db.tx(True) as c:
        db.season(c)
        c.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(request.cookies.get(COOKIE, "")),))
    return signed_out()


@app.post("/api/logout-all")
def logout_all(request: Request):
    with db.tx(True) as c:
        c.execute("DELETE FROM sessions WHERE player_id = ?", (player_id(c, request),))
    return signed_out()


@app.post("/api/password")
def change_password(body: NewPassword, request: Request):
    """Needs the old password. Signs out every device and starts a new session on this one."""
    with db.tx() as c:
        player = db.get_player(c, player_id(c, request))
    check_limit(by_client.allow(client_of(request)) and by_name.allow((player["name_key"], client_of(request))))
    if not 8 <= len(body.new) <= 200:
        raise HTTPException(422, "use 8 to 200 characters for the password")
    if weak(body.new, player["name"]):
        raise HTTPException(422, "that password is too easy to guess, try three or four unrelated words")
    if not hmac.compare_digest(hash_password(body.old[:201], player["salt"]), player["pw_hash"]):
        raise HTTPException(403, "wrong password")
    salt = secrets.token_bytes(16)
    pw_hash = hash_password(body.new, salt)
    with db.tx(True) as c:
        pid = player_id(c, request)
        c.execute("UPDATE players SET salt = ?, pw_hash = ? WHERE id = ?", (salt, pw_hash, pid))
        c.execute("DELETE FROM sessions WHERE player_id = ?", (pid,))
        token, me = start_session(c, pid), db.me_json(c, pid)
    return signed_in(me, token)


@app.get("/api/me")
def me(request: Request):
    with db.tx() as c:
        return db.me_json(c, player_id(c, request))


@app.post("/api/delete")
def delete(body: Delete, request: Request):
    with db.tx() as c:
        player = db.get_player(c, player_id(c, request))
    check_limit(by_client.allow(client_of(request)) and by_name.allow((player["name_key"], client_of(request))))
    if not hmac.compare_digest(hash_password(body.password[:201], player["salt"]), player["pw_hash"]):
        raise HTTPException(403, "wrong password")
    with db.tx(True) as c:
        db.delete_player(c, player_id(c, request))
    return signed_out()


def solo():
    return os.environ.get("RG_SOLO") == "1"


def day_body(c, pid):
    body = db.day_json(c, pid)
    if solo() and body["season"] == "practice":
        body["solo"] = True
    return body


@app.get("/api/day")
def day(request: Request):
    with db.tx() as c:
        pid = player_id(c, request)
        body = day_body(c, pid)
    seen_today(pid)
    return body


@app.post("/api/pick")
def pick(body: Pick, request: Request):
    with db.tx(True) as c:
        pid = player_id(c, request)
        db.make_pick(c, pid, body.pool, int(body.stake), int(body.leverage * 2), body.day)
        return day_body(c, pid)


@app.post("/api/leave")
def leave(body: Empty, request: Request):
    with db.tx(True) as c:
        pid = player_id(c, request)
        db.leave(c, pid, body.day)
        return day_body(c, pid)


@app.post("/api/blitz")
def blitz_start(body: BlitzStart, request: Request):
    check_limit(blitzes.allow(client_of(request)))
    with db.tx(True) as c:
        run = blitz.begin(c, body.days, maybe_player(c, request), body.code, body.pack)
        return blitz.state(c, run)


@app.post("/api/blitz/move")
def blitz_move(body: BlitzMove, request: Request):
    with db.tx(True) as c:
        blitz.move(c, body.run, body.day, body.pool, int(body.stake), int(body.leverage * 2))
        return blitz.state(c, body.run)


@app.post("/api/blitz/shared")
def blitz_shared(body: Shared, request: Request):
    """The player copied a challenge link. Counted once per game, for the beta report."""
    with db.tx(True) as c:
        c.execute("UPDATE blitz_runs SET shared = ? WHERE id = ? AND shared IS NULL AND finished IS NOT NULL", (int(time.time()), body.run))
    return {"ok": True}


@app.get("/api/blitz/mine")
def blitz_mine(request: Request):
    with db.tx() as c:
        return blitz.mine(c, player_id(c, request))


@app.get("/api/history")
def history(request: Request):
    with db.tx() as c:
        return db.history_json(c, player_id(c, request))


@app.get("/api/leaderboard")
def leaderboard(request: Request, by: Literal["skill", "return", "steady"] = "skill"):
    with db.tx() as c:
        return db.leaderboard_json(c, player_id(c, request), by)


@app.post("/api/restart")
def restart(request: Request):
    with db.tx(True) as c:
        pid = player_id(c, request)
        db.restart(c, pid)
        return db.me_json(c, pid)


def is_local(request):
    """Really this machine: a local address, a local host name and no proxy in between."""
    return (request.client and request.client.host in ("127.0.0.1", "::1") and "x-forwarded-for" not in request.headers
            and request.url.hostname in ("127.0.0.1", "localhost", "::1"))


@app.post("/api/settle")
def solo_settle(request: Request):
    """Practice alone: move one day on. Only with RG_SOLO=1, only from this machine, never in live mode."""
    if not solo():
        raise HTTPException(404, "not found")
    if not is_local(request):
        raise HTTPException(403, "solo play works only on this computer")
    with db.tx() as c:
        player_id(c, request)
        s = db.season(c)
    if s["mode"] != "practice":
        raise HTTPException(403, "solo play is for practice only")
    if db.settle(s["day"]):
        db.run_bots()
    with db.tx() as c:
        return day_body(c, player_id(c, request))


@app.get("/")
def index():
    if not INDEX.is_file():
        raise HTTPException(404, "the page is not built yet")
    return FileResponse(INDEX, media_type="text/html", headers={"Content-Security-Policy": script_policy()})


def script_policy():
    text = INDEX.read_text(encoding="utf-8")                       # reads \r\n as \n, as the browser does before hashing
    marks = [base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() for x in re.findall(r"<script>(.*?)</script>", text, re.S)]
    return "script-src 'self'" + "".join(f" 'sha256-{x}'" for x in marks) + "; object-src 'none'"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    a = ap.parse_args()
    # Set RG_PROXY=1 only behind a reverse proxy on this machine, so its client address header is trusted.
    uvicorn.run(app, host=a.host, port=a.port, server_header=False, proxy_headers=os.environ.get("RG_PROXY") == "1")
