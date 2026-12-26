"""Uploads a file to public HTTPS storage and returns its URL. Backends: supabase | r2."""
import mimetypes
from pathlib import Path
from urllib.parse import quote

import requests

from config import env


def upload(path: Path, key: str) -> str:
    backend = env("STORAGE_BACKEND", "supabase").lower()
    if backend == "supabase":
        url = _supabase(path, key)
    elif backend == "r2":
        url = _r2(path, key)
    else:
        raise SystemExit('STORAGE_BACKEND must be "supabase" or "r2".')
    _check_public(url)
    return url


def _ctype(path):
    return mimetypes.guess_type(str(path))[0] or "application/octet-stream"


def _supabase(path, key):
    base = env("SUPABASE_URL", required=True).rstrip("/")
    bucket = env("SUPABASE_BUCKET", required=True)
    service_key = env("SUPABASE_SERVICE_KEY", required=True)
    safe_key = quote(key)
    with open(path, "rb") as f:
        r = requests.post(
            f"{base}/storage/v1/object/{bucket}/{safe_key}", data=f, timeout=600,
            headers={"Authorization": f"Bearer {service_key}", "apikey": service_key,
                     "Content-Type": _ctype(path), "x-upsert": "true"})
    if r.status_code >= 300:
        raise RuntimeError(f"Supabase upload failed ({r.status_code}): {r.text[:300]}")
    return f"{base}/storage/v1/object/public/{bucket}/{safe_key}"


def _r2(path, key):
    import boto3  # imported here so Supabase users don't need it
    account = env("R2_ACCOUNT_ID", required=True)
    client = boto3.client(
        "s3", endpoint_url=f"https://{account}.r2.cloudflarestorage.com",
        aws_access_key_id=env("R2_ACCESS_KEY_ID", required=True),
        aws_secret_access_key=env("R2_SECRET_ACCESS_KEY", required=True), region_name="auto")
    client.upload_file(str(path), env("R2_BUCKET", required=True), key,
                       ExtraArgs={"ContentType": _ctype(path)})
    return env("R2_PUBLIC_BASE_URL", required=True).rstrip("/") + "/" + quote(key)


def _check_public(url):
    """Instagram downloads the file itself, so the URL must work without logging in."""
    r = requests.head(url, allow_redirects=True, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"Uploaded file is not publicly reachable (HTTP {r.status_code}). "
                           f"Make the bucket public / enable the public URL. URL: {url}")
    if not url.lower().startswith("https://"):
        raise RuntimeError("Media URL must be HTTPS.")
