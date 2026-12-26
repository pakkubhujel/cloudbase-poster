"""Meta's official Instagram Content Publishing API."""
import logging
import time

import requests

from config import env, env_int

log = logging.getLogger("instagram")


class GraphError(Exception):
    def __init__(self, message, code=None, subcode=None):
        super().__init__(message)
        self.code, self.subcode = code, subcode


class QuotaReached(Exception):
    pass


class Instagram:
    def __init__(self):
        self.user_id = env("IG_USER_ID", required=True)
        self.token = env("IG_ACCESS_TOKEN", required=True)
        self.base = f"https://{env('GRAPH_HOST', 'graph.facebook.com')}/{env('GRAPH_API_VERSION', 'v23.0')}"

    def _request(self, method, path, **params):
        params["access_token"] = self.token
        url = f"{self.base}/{path}"
        if method == "GET":
            r = requests.get(url, params=params, timeout=60)
        else:
            r = requests.post(url, data=params, timeout=180)
        try:
            data = r.json()
        except ValueError:
            raise GraphError(f"HTTP {r.status_code}: {r.text[:300]}")
        if "error" in data:
            e = data["error"]
            raise GraphError(e.get("message", "Unknown Graph error"), e.get("code"), e.get("error_subcode"))
        if not r.ok:
            raise GraphError(f"HTTP {r.status_code}: {str(data)[:300]}")
        return data

    # --- limits
    def publishing_limit(self):
        data = self._request("GET", f"{self.user_id}/content_publishing_limit", fields="quota_usage,config")
        row = (data.get("data") or [{}])[0]
        usage = int(row.get("quota_usage", 0))
        total = int((row.get("config") or {}).get("quota_total", 100))
        return usage, total

    def ensure_quota(self):
        usage, total = self.publishing_limit()
        log.info("Publishing quota: %s / %s used in the rolling window", usage, total)
        if usage >= total:
            raise QuotaReached(f"Instagram publishing limit reached ({usage}/{total}).")

    # --- containers
    def create_reel(self, video_url, caption):
        return self._request("POST", f"{self.user_id}/media", media_type="REELS",
                             video_url=video_url, caption=caption, share_to_feed="true")["id"]

    def create_carousel_child(self, image_url):
        return self._request("POST", f"{self.user_id}/media", image_url=image_url,
                             is_carousel_item="true")["id"]

    def create_carousel(self, children, caption):
        return self._request("POST", f"{self.user_id}/media", media_type="CAROUSEL",
                             children=",".join(children), caption=caption)["id"]

    def wait_until_finished(self, container_id):
        """Poll status_code with exponential backoff (5s, 10s, 20s, 40s, then every 60s)."""
        timeout = env_int("PUBLISH_TIMEOUT_SECONDS", 900)
        delay, waited = 5, 0
        while True:
            info = self._request("GET", container_id, fields="status_code,status")
            code = info.get("status_code")
            log.info("Container %s: %s", container_id, code)
            if code in ("FINISHED", "PUBLISHED"):
                return
            if code in ("ERROR", "EXPIRED"):
                raise GraphError(f"Container {code}: {info.get('status', '')}")
            if waited >= timeout:
                raise GraphError(f"Timed out after {waited}s waiting for container (last status {code}).")
            time.sleep(delay)
            waited += delay
            delay = min(delay * 2, 60)

    def publish(self, container_id):
        return self._request("POST", f"{self.user_id}/media_publish", creation_id=container_id)["id"]

    def permalink(self, media_id):
        try:
            return self._request("GET", media_id, fields="permalink").get("permalink", "")
        except GraphError:
            return ""
