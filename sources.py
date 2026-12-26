"""Where the raw photos/videos come from: your Google Drive folder (or the local data/raw folder for testing)."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import drive
from config import RAW_DIR, env_int
from media import IMAGE_EXT, VIDEO_EXT

MAX_BYTES = env_int("MAX_DOWNLOAD_MB", 500) * 1024 * 1024


def _kind(name, mime=""):
    ext = Path(name).suffix.lower()
    if ext in VIDEO_EXT or mime.startswith("video/"):
        return "video"
    if ext in IMAGE_EXT or mime.startswith("image/"):
        return "image"
    if ext == ".txt" or mime == "text/plain":
        return "text"
    return None


def list_sources():
    """Returns [{id, name, kind, mtime}] oldest first. id = Drive file id (or local relative path)."""
    out = []
    if drive.enabled():
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=60)
        for f in drive.list_files():
            kind = _kind(f["name"], f.get("mimeType", ""))
            modified = datetime.fromisoformat(f["modifiedTime"].replace("Z", "+00:00"))
            if not kind or modified > cutoff or int(f.get("size", 0)) > MAX_BYTES:
                continue  # unknown type, still uploading, or too big
            out.append({"id": f["id"], "name": f["name"], "kind": kind, "mtime": modified.timestamp()})
    else:
        for p in RAW_DIR.rglob("*"):
            kind = _kind(p.name) if p.is_file() and not p.name.startswith(".") else None
            if kind:
                out.append({"id": p.relative_to(RAW_DIR).as_posix(), "name": p.name, "kind": kind,
                            "mtime": p.stat().st_mtime})
    return sorted(out, key=lambda s: (s["mtime"], s["name"]))


def fetch(src):
    """Make sure the file is on disk and return its path."""
    if drive.enabled():
        return drive.download(src["id"], src["name"])
    return RAW_DIR / src["id"]


def sidecar(src, all_sources):
    """A text file with the same name (clip.txt next to clip.mp4): line 1 = hook, line 2 = caption opener."""
    stem = Path(src["name"]).stem.lower()
    for s in all_sources:
        if s["kind"] == "text" and Path(s["name"]).stem.lower() == stem:
            lines = [l.strip() for l in fetch(s).read_text(encoding="utf-8", errors="ignore").splitlines() if l.strip()]
            return (lines[0] if lines else None), (lines[1] if len(lines) > 1 else None)
    return None, None
