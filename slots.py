"""Picks the next free posting slot from POST_TIMES."""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import db
from config import env


def _tz():
    return ZoneInfo(env("TIMEZONE", "Asia/Kathmandu"))


def _times():
    out = []
    for part in env("POST_TIMES", "08:00,19:00").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            h, m = part.split(":")
            out.append(time(int(h), int(m)))
        except ValueError:
            raise SystemExit(f'POST_TIMES must look like "08:00,19:00" (got "{part}").')
    return sorted(out)


def next_open_slot(now=None):
    """Return the next POST_TIMES slot that is in the future and not already taken (UTC ISO string)."""
    tz = _tz()
    times = _times()
    taken = db.taken_slots()
    now_local = (now or datetime.now(timezone.utc)).astimezone(tz)
    for offset in range(0, 90):
        day = (now_local + timedelta(days=offset)).date()
        for t in times:
            candidate = datetime.combine(day, t, tzinfo=tz)
            if candidate <= now_local:
                continue
            iso = candidate.astimezone(timezone.utc).isoformat(timespec="seconds")
            if iso not in taken:
                return iso
    raise SystemExit("No free posting slot in the next 90 days.")


def fmt_local(iso):
    return datetime.fromisoformat(iso).astimezone(_tz()).strftime("%a %d %b, %I:%M %p")
