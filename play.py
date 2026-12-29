"""Start the game on this computer and open it: python play.py
Only this computer can reach it. Your game is kept in app/state."""
import os
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP, STATE = HERE / "app", HERE / "app/state"
PORT = int(os.environ.get("RG_PORT", 8765))
URL = f"http://127.0.0.1:{PORT}/"


def open_when_ready():
    for _ in range(40):
        try:
            urllib.request.urlopen(URL, timeout=1)
            return webbrowser.open(URL)
        except OSError:
            time.sleep(.25)


if __name__ == "__main__":
    if not (HERE / "data.json").exists():
        raise SystemExit("There are no prices yet. Run: python get_data.py")
    STATE.mkdir(exist_ok=True)
    env = os.environ | {"RG_DB": str(STATE / "practice.db"), "RG_SOLO": "1", "RG_GAME": "home", "PYTHONIOENCODING": "utf-8"}
    if not (STATE / "practice.db").exists():
        subprocess.run([sys.executable, "manage.py", "init", "--mode", "practice"], cwd=APP, env=env, check=True)
        subprocess.run([sys.executable, "manage.py", "bots", "30"], cwd=APP, env=env, check=True)
    if "--no-browser" not in sys.argv:
        threading.Thread(target=open_when_ready, daemon=True).start()
    try:
        subprocess.run([sys.executable, "server.py", "--port", str(PORT)], cwd=APP, env=env)
    except KeyboardInterrupt:
        pass
