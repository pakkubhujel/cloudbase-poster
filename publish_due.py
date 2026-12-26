"""Publishes APPROVED items whose slot time has arrived: Instagram first, then Facebook and Google Business."""
import logging

import db
import facebook
import gbp
from config import env_int, setup_logging
from instagram import GraphError, Instagram, QuotaReached
from notify import notify

log = logging.getLogger("publish")
EXTRA_ATTEMPTS = 3


def upload_media(item):
    if not item["urls"]:
        raise RuntimeError("This item has no uploaded media URLs.")
    return item["urls"]  # uploaded when the item was prepared


def publish_one(item, ig):
    item_id = item["id"]
    db.update_item(item_id, status="PUBLISHING", attempts=(item["attempts"] or 0) + 1)
    try:
        ig.ensure_quota()
        urls = upload_media(item)
        container = item["container_id"]
        if not container:
            if item["kind"] == "reel":
                container = ig.create_reel(urls[0], item["caption"])
            else:
                children = []
                for u in urls:
                    cid = ig.create_carousel_child(u)
                    ig.wait_until_finished(cid)
                    children.append(cid)
                container = ig.create_carousel(children, item["caption"])
            db.update_item(item_id, container_id=container)
        try:
            ig.wait_until_finished(container)
        except GraphError:
            db.update_item(item_id, container_id=None)  # broken container: build a fresh one next time
            raise
        media_id = ig.publish(container)
        link = ig.permalink(media_id)
        db.update_item(item_id, status="PUBLISHED", ig_media_id=media_id, permalink=link,
                       published_at=db.now_iso(), error=None)
        log.info("Published #%s on Instagram → %s", item_id, media_id)
        notify(f"✅ Published {item['kind']} #{item_id} on Instagram\n{link or media_id}")
    except QuotaReached as e:
        db.update_item(item_id, status="APPROVED", attempts=item["attempts"] or 0, error=str(e))
        notify(f"⏸ #{item_id} waiting: {e} Will retry automatically.")
        raise
    except GraphError as e:
        if e.code == 190:  # token expired / invalid
            db.update_item(item_id, status="APPROVED", attempts=item["attempts"] or 0, error=str(e))
            notify("🔑 Instagram access token is invalid or expired. Create a new token and update IG_ACCESS_TOKEN.")
            raise QuotaReached("token")
        _fail_or_retry(item, e)
        return
    except Exception as e:
        _fail_or_retry(item, e)
        return
    publish_extras(db.get_item(item_id))


def _fail_or_retry(item, err):
    attempts = (item["attempts"] or 0) + 1
    limit = env_int("MAX_PUBLISH_ATTEMPTS", 3)
    log.error("Publish #%s failed (attempt %s/%s): %s", item["id"], attempts, limit, err)
    if attempts >= limit:
        db.update_item(item["id"], status="FAILED", error=str(err)[:500])
        notify(f"❌ #{item['id']} FAILED after {attempts} attempts: {str(err)[:300]}", f"/item/{item['id']}")
    else:
        db.update_item(item["id"], status="APPROVED", error=str(err)[:500])
        notify(f"⚠️ #{item['id']} publish attempt {attempts}/{limit} failed: {str(err)[:300]}\nWill retry automatically.")


def publish_extras(item):
    """Facebook Page and Google Business, after Instagram worked. Each retries up to 3 times."""
    results = dict(item["results"] or {})
    urls = item["urls"]
    jobs = []
    if facebook.enabled():
        def fb():
            f = facebook.Facebook()
            return f.post_reel(urls[0], item["caption"]) if item["kind"] == "reel" \
                else f.post_photos(urls, item["caption"])
        jobs.append(("facebook", fb))
    if gbp.enabled() and gbp.wants(item):
        jobs.append(("google_business", lambda: gbp.post(item, urls[0])))

    for name, fn in jobs:
        r = results.get(name, {})
        if r.get("ok") or r.get("attempts", 0) >= EXTRA_ATTEMPTS:
            continue
        try:
            results[name] = {"ok": True, "id": str(fn())}
            notify(f"✅ #{item['id']} also posted to {name.replace('_', ' ').title()}")
        except Exception as e:
            attempts = r.get("attempts", 0) + 1
            results[name] = {"ok": False, "attempts": attempts, "error": str(e)[:300]}
            log.error("%s failed for #%s (attempt %s): %s", name, item["id"], attempts, e)
            if attempts >= EXTRA_ATTEMPTS:
                notify(f"❌ #{item['id']}: {name.replace('_', ' ').title()} failed {attempts} times: {str(e)[:250]}",
                       f"/item/{item['id']}")
        db.update_item(item["id"], results=results)


def retry_extras():
    for item in db.recent_items(["PUBLISHED"], limit=10):
        if item["urls"]:
            publish_extras(item)


def run_once():
    due = db.due_items()
    if not due:
        log.info("Nothing due.")
        return
    ig = Instagram()
    for item in due:
        try:
            publish_one(item, ig)
        except QuotaReached:
            break  # stop for this run; try again next cycle


def main():
    setup_logging("publish")
    db.init()
    run_once()


if __name__ == "__main__":
    main()
