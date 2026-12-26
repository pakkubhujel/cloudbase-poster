"""Shared settings, folders and logging. Every script imports this first."""
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

# Everything the app creates (database, downloads, edited media, logs) lives in DATA_DIR.
# On a cloud host, point DATA_DIR at a persistent volume (e.g. /data).
DATA_DIR = Path(os.getenv("DATA_DIR") or (ROOT / "data")).expanduser()
RAW_DIR = DATA_DIR / "raw"
OUT_DIR = DATA_DIR / "out"
LOGS_DIR = DATA_DIR / "logs"
DB_PATH = DATA_DIR / "queue.db"
ASSETS_DIR = ROOT / "assets"
BRAND_FILE = ROOT / "CLAUDE.md"

for _d in (DATA_DIR, RAW_DIR, OUT_DIR, LOGS_DIR, ASSETS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def env(name, default=None, required=False):
    value = os.getenv(name)
    if value is None or not value.strip():
        value = default
    if isinstance(value, str):
        value = value.strip()
    if required and not value:
        raise SystemExit(f"Missing {name}. Add it to {ROOT / '.env'} (see .env.example).")
    return value


def env_int(name, default):
    try:
        return int(env(name, str(default)))
    except ValueError:
        raise SystemExit(f"{name} in .env must be a whole number.")


def env_bool(name, default=False):
    return str(env(name, str(default))).lower() in ("1", "true", "yes", "on")


def setup_logging(name):
    """Log to the console and to logs/<name>.log."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S")
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers.clear()
    fh = logging.FileHandler(LOGS_DIR / f"{name}.log", encoding="utf-8")
    fh.setFormatter(fmt)
    root.addHandler(fh)
    if sys.stdout:
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        root.addHandler(sh)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    return logging.getLogger(name)
