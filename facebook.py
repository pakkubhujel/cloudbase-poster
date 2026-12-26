"""Publishes to your Facebook Page (Graph API). Optional: needs FB_PAGE_ID and FB_PAGE_TOKEN."""
import json
import logging
import time

import requests

from config import env
from instagram import GraphError

log = logging.getLogger("facebook")


def enabled():
    return bool(env("FB_PAGE_ID") and env("FB_PAGE_TOKEN"))


class Facebook:
    def __init__(self):
        self.page = env("FB_PAGE_ID", required=True)
        self.token = env("FB_PAGE_TOKEN", required=True)
        self.base = f"https://graph.facebook.com/{env('GRAPH_API_VERSION', 'v23.0')}"

    def _req(self, method, path, **params):
        params["access_token"] = self.token
        url = path if path.startswith("http") else f"{self.base}/{path}"
        r = requests.get(url, params=params, timeout=60) if method == "GET" \
            else requests.post(url, data=params, timeout=180)
        try:
            data = r.json()
        except ValueError:
            raise GraphError(f"HTTP {r.status_code}: {r.text[:300]}")
        if "error" in data:
            e = data["error"]
            raise GraphError(e.get("message", "Unknown Facebook error"), e.get("code"), e.get("error_subcode"))
        return data

    def post_photos(self, urls, caption):
        if len(urls) == 1:
            d = self._req("POST", f"{self.page}/photos", url=urls[0], caption=caption, published="true")
            return d.get("post_id") or d.get("id")
        ids = [self._req("POST", f"{self.page}/photos", url=u, published="false")["id"] for u in urls]
        params = {f"attached_media[{i}]": json.dumps({"media_fbid": m}) for i, m in enumerate(ids)}
        return self._req("POST", f"{self.page}/feed", message=caption, **params)["id"]

    def post_reel(self, video_url, caption):
        start = self._req("POST", f"{self.page}/video_reels", upload_phase="start")
        video_id = start["video_id"]
        r = requests.post(start["upload_url"], timeout=300,
                          headers={"Authorization": f"OAuth {self.token}", "file_url": video_url})
        if r.status_code >= 300:
            raise GraphError(f"Facebook reel upload failed: {r.text[:300]}")
        self._req("POST", f"{self.page}/video_reels", video_id=video_id, upload_phase="finish",
                  video_state="PUBLISHED", description=caption)
        for delay in (10, 20, 40, 60, 60):  # best-effort status check
            time.sleep(delay)
            status = self._req("GET", video_id, fields="status").get("status", {})
            state = status.get("video_status")
            log.info("Facebook reel %s: %s", video_id, state)
            if state == "ready":
                break
            if state == "error":
                raise GraphError(f"Facebook rejected the reel: {json.dumps(status)[:300]}")
        return video_id
