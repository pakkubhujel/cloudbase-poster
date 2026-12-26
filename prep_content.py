"""Builds a Reel and/or carousel from unused Drive files, uploads them, and queues them as PENDING.

CLI:  python prep_content.py [--kind reel|carousel|both] [--dry-run]
"""
import argparse
import logging
import random
import secrets
import traceback

import db
import sources
import storage
from brand import load_brand
from captions import build_caption
from config import OUT_DIR, env_bool, env_int, setup_logging
from media import make_carousel, make_reel, make_thumb
from notify import notify

log = logging.getLogger("prep")


def warn(text, dry):
    log.warning(text)
    if not dry:
        notify(text)


def prep_one(kind, brand, all_sources, dry=False):
    used = set() if dry else db.used_paths()
    free_videos = [s for s in all_sources if s["kind"] == "video" and s["id"] not in used]
    free_photos = [s for s in all_sources if s["kind"] == "image" and s["id"] not in used]

    if kind == "reel":
        clips = max(1, min(env_int("REEL_CLIPS", 3), 4))
        if free_videos:
            chosen = free_videos[:clips]
        elif free_photos and env_bool("PHOTO_REEL_FALLBACK", True):
            chosen = free_photos[:max(1, min(clips + 1, 4))]
        else:
            warn("⚠️ No unused video in your Drive folder for a Reel. Please upload more clips.", dry)
            return None
    else:
        if len(free_photos) < 2:
            warn("⚠️ Need at least 2 unused photos in your Drive folder for a carousel. Please upload more.", dry)
            return None
        chosen = free_photos[:max(2, min(env_int("CAROUSEL_SLIDES", 5), 10))]

    item_id = None if dry else db.add_item(kind, "PREPARING")
    try:
        local = [sources.fetch(s) for s in chosen]
        hook_txt, caption_line = sources.sidecar(chosen[0], all_sources)
        hook = hook_txt or random.choice(brand.onscreen_hooks)
        caption = build_caption(brand, kind, caption_line)
        out_dir = OUT_DIR / ("dryrun/" + kind if dry else f"item_{item_id:05d}")

        if kind == "reel":
            media = [make_reel(local, hook, out_dir / "reel.mp4", brand)]
            thumb = None
            try:
                thumb = make_thumb(media[0], out_dir / "thumb.jpg")
            except Exception:
                log.warning("Could not make thumbnail")
        else:
            media, thumb = make_carousel(local, hook, out_dir, brand), None

        if dry:
            print(f"\n===== {kind.upper()} CAPTION ({len(caption)} chars) =====\n{caption}\n")
            print("Files:", *[str(m) for m in media], sep="\n  ")
            return None

        folder = f"cloudbase/{item_id:05d}-{secrets.token_hex(4)}"
        urls = [storage.upload(m, f"{folder}/{m.name}") for m in media]
        thumb_url = storage.upload(thumb, f"{folder}/{thumb.name}") if thumb else (urls[0] if kind == "carousel" else None)
        alts = [build_caption(brand, kind) for _ in range(4)]
        db.update_item(item_id, status="PENDING", hook=hook, caption=caption, alt_captions=alts,
                       urls=urls, thumb_url=thumb_url, sources=[s["id"] for s in chosen])
        db.mark_used([s["id"] for s in chosen], item_id)
        log.info("Prepared %s #%s (%d file(s)). Hook: %s", kind, item_id, len(media), hook)
        notify(f"📝 New {kind} #{item_id} is ready for your approval.", f"/#/item/{item_id}")
        return item_id
    except Exception as e:
        log.error("Build failed: %s\n%s", e, traceback.format_exc())
        if item_id:
            db.update_item(item_id, status="FAILED", error=str(e)[:500])
            db.mark_used([s["id"] for s in chosen], item_id, reason="error")
        warn(f"❌ Could not build {kind} from {chosen[0]['name']}: {str(e)[:300]}", dry)
        return None


def run_prep(kind="both", dry=False):
    brand = load_brand()
    all_sources = sources.list_sources()
    ids = []
    if kind in ("reel", "both"):
        ids.append(prep_one("reel", brand, all_sources, dry))
    if kind in ("carousel", "both"):
        ids.append(prep_one("carousel", brand, all_sources, dry))
    return [i for i in ids if i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["reel", "carousel", "both"], default="both")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    setup_logging("prep")
    if not args.dry_run:
        db.init()
    run_prep(args.kind, args.dry_run)


if __name__ == "__main__":
    main()
