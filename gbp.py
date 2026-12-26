"""Google Business Profile post. Optional, and needs Google's API access approval first.
Posts the first photo of a carousel plus the caption text (no hashtags)."""
import re

import requests

from config import env_bool, env


def enabled():
    return all(env(k) for k in ("GBP_CLIENT_ID", "GBP_CLIENT_SECRET", "GBP_REFRESH_TOKEN", "GBP_LOCATION_NAME"))


def wants(item):
    return item["kind"] == "carousel" or env_bool("GBP_INCLUDE_REELS", False)


def _access_token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": env("GBP_CLIENT_ID"), "client_secret": env("GBP_CLIENT_SECRET"),
        "refresh_token": env("GBP_REFRESH_TOKEN"), "grant_type": "refresh_token"})
    if r.status_code != 200:
        raise RuntimeError(f"Google login failed: {r.text[:300]}")
    return r.json()["access_token"]


def _summary(caption):
    text = "\n".join(l for l in caption.splitlines() if not re.fullmatch(r"(\s*#\w+)+\s*", l))
    return text.strip()[:1500]


def post(item, image_url):
    body = {"languageCode": env("GBP_LANGUAGE", "en"), "summary": _summary(item["caption"]),
            "topicType": "STANDARD", "media": [{"mediaFormat": "PHOTO", "sourceUrl": image_url}]}
    if env("GBP_CTA_URL"):
        body["callToAction"] = {"actionType": env("GBP_CTA_TYPE", "LEARN_MORE"), "url": env("GBP_CTA_URL")}
    r = requests.post(f"https://mybusiness.googleapis.com/v4/{env('GBP_LOCATION_NAME')}/localPosts",
                      json=body, headers={"Authorization": f"Bearer {_access_token()}"}, timeout=60)
    if r.status_code >= 300:
        raise RuntimeError(f"Google Business post failed ({r.status_code}): {r.text[:300]}")
    return r.json().get("name", "")
