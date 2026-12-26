"""Queue stored in Supabase Postgres, reached through its REST API (no SQLite, no local state)."""
from collections import Counter
from datetime import datetime, timezone

import requests

from config import env

PAGE = 1000


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _headers(prefer=None):
    key = env("SUPABASE_SERVICE_KEY", required=True)
    h = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    if prefer:
        h["Prefer"] = prefer
    return h


def _req(method, table, params=None, json=None, prefer=None):
    url = f"{env('SUPABASE_URL', required=True).rstrip('/')}/rest/v1/{table}"
    r = requests.request(method, url, params=params, json=json, headers=_headers(prefer), timeout=60)
    if r.status_code >= 300:
        raise RuntimeError(f"Supabase {method} {table} failed ({r.status_code}): {r.text[:300]}")
    return r.json() if r.text else None


def _norm(row):
    if row is None:
        return None
    for k in ("urls", "sources", "alt_captions"):
        row[k] = row.get(k) or []
    row["results"] = row.get("results") or {}
    row["attempts"] = row.get("attempts") or 0
    for k in ("container_id", "error", "permalink", "ig_media_id", "thumb_url"):
        row.setdefault(k, None)
    return row


def init():
    """Fail early with a clear message if the Supabase tables were not created yet."""
    try:
        _req("GET", "items", {"select": "id", "limit": 1})
    except RuntimeError as e:
        raise SystemExit(f"Cannot reach the Supabase tables. Did you run supabase_setup.sql? ({e})")


# ---- items
def add_item(kind, status="PREPARING", hook=None):
    return _req("POST", "items", json={"kind": kind, "status": status, "hook": hook},
                prefer="return=representation")[0]["id"]


def update_item(item_id, **fields):
    fields["updated_at"] = now_iso()
    _req("PATCH", "items", {"id": f"eq.{item_id}"}, json=fields)


def get_item(item_id):
    rows = _req("GET", "items", {"id": f"eq.{item_id}", "limit": 1})
    return _norm(rows[0]) if rows else None


def items_by_status(status, order="id"):
    rows = _req("GET", "items", {"status": f"eq.{status}", "order": f"{order}.asc"})
    return [_norm(r) for r in rows]


def due_items(now=None):
    rows = _req("GET", "items", {"status": "eq.APPROVED", "scheduled_at": f"lte.{now or now_iso()}",
                                 "order": "scheduled_at.asc"})
    return [_norm(r) for r in rows]


def recent_items(statuses, limit=10):
    rows = _req("GET", "items", {"status": f"in.({','.join(statuses)})", "order": "id.desc", "limit": limit})
    return [_norm(r) for r in rows]


def unreleased_skipped():
    rows = _req("GET", "items", {"status": "eq.SKIPPED", "released": "eq.false"})
    return [_norm(r) for r in rows]


def counts():
    rows = _req("GET", "items", {"select": "status"})
    return dict(Counter(r["status"] for r in rows))


# ---- source files already used (Drive file ids, or local paths in test mode)
def used_paths():
    out, start = set(), 0
    while True:
        r = requests.get(f"{env('SUPABASE_URL').rstrip('/')}/rest/v1/used_files", params={"select": "path"},
                         headers={**_headers(), "Range": f"{start}-{start + PAGE - 1}"}, timeout=60)
        if r.status_code >= 300:
            raise RuntimeError(f"Supabase used_files failed ({r.status_code}): {r.text[:200]}")
        rows = r.json()
        out |= {x["path"] for x in rows}
        if len(rows) < PAGE:
            return out
        start += PAGE


def mark_used(paths, item_id, reason="used"):
    if paths:
        _req("POST", "used_files", {"on_conflict": "path"},
             json=[{"path": p, "item_id": item_id, "used_at": now_iso(), "reason": reason} for p in paths],
             prefer="resolution=merge-duplicates")


def release_files(item_id):
    _req("DELETE", "used_files", {"item_id": f"eq.{item_id}", "reason": "eq.used"})


# ---- settings / small key-value store (also read by the web page)
def meta_get(key, default=None):
    rows = _req("GET", "settings", {"key": f"eq.{key}", "limit": 1})
    return rows[0]["value"] if rows else default


def meta_set(key, value):
    _req("POST", "settings", {"on_conflict": "key"}, json={"key": key, "value": str(value)},
         prefer="resolution=merge-duplicates")


# ---- commands sent from the web page ("prepare now")
def pending_commands():
    return _req("GET", "commands", {"done": "eq.false", "order": "id.asc"})


def finish_command(cmd_id):
    _req("PATCH", "commands", {"id": f"eq.{cmd_id}"}, json={"done": True})


def taken_slots():
    rows = _req("GET", "items", {"select": "scheduled_at", "status": "in.(APPROVED,PUBLISHING,PUBLISHED)",
                                 "scheduled_at": "not.is.null"})
    return {datetime.fromisoformat(r["scheduled_at"]).astimezone(timezone.utc).isoformat(timespec="seconds")
            for r in rows}
