"""One run of everything (GitHub Actions runs this every 15 minutes, or when you tap Post now):
settings → commands → release skipped files → daily prep → publish due posts → retry Facebook/Google."""
import logging
from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

import db
import prep_content
import publish_due
from config import env, env_int, setup_logging

log = logging.getLogger("job")


def sync_settings():
    """The web page reads these to work out your posting slots."""
    tz = ZoneInfo(env("TIMEZONE", "Asia/Kathmandu"))
    db.meta_set("post_times", env("POST_TIMES", "08:00,19:00"))
    db.meta_set("tz_name", env("TIMEZONE", "Asia/Kathmandu"))
    db.meta_set("tz_offset_min", int(datetime.now(tz).utcoffset().total_seconds() // 60))


def daily_prep_due():
    tz = ZoneInfo(env("TIMEZONE", "Asia/Kathmandu"))
    now = datetime.now(tz)
    h, m = (int(x) for x in env("PREP_TIME", "05:30").split(":"))
    return now.time() >= dtime(h, m) and db.meta_get("last_prep_date") != now.date().isoformat()


def step(name, fn):
    try:
        return fn()
    except Exception:
        log.exception("Step failed: %s", name)


def main():
    setup_logging("job")
    db.init()
    step("settings", sync_settings)

    commands = step("commands", db.pending_commands) or []
    forced = any(c["command"] == "prep" for c in commands)

    def release():
        for item in db.unreleased_skipped():
            db.release_files(item["id"])
            db.update_item(item["id"], released=True)
    step("release skipped", release)

    def prep():
        if forced or daily_prep_due():
            if not forced:
                db.meta_set("last_prep_date", datetime.now(ZoneInfo(env("TIMEZONE", "Asia/Kathmandu"))).date().isoformat())
                if len(db.items_by_status("PENDING")) >= env_int("MAX_PENDING", 6):
                    log.info("Enough items are already waiting for approval; skipping daily prep.")
                    return
            prep_content.run_prep("both")
    step("prep", prep)
    for c in commands:
        step("finish command", lambda c=c: db.finish_command(c["id"]))

    step("publish", publish_due.run_once)
    step("retry extras", publish_due.retry_extras)


if __name__ == "__main__":
    main()
