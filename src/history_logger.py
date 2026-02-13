import time
from pathlib import Path

HISTORY_DIR = Path("data/history")
HISTORY_DIR.mkdir(parents=True, exist_ok=True)

def start_history(name):
    ts = time.strftime("%Y%m%d%H%M%S")
    path = HISTORY_DIR / f"{name.lower()}_history_{ts}.txt"
    path.touch()
    return path

def log_action(path, action, desc=""):
    ts = time.strftime("%H:%M:%S")
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {action} {desc}\n")
