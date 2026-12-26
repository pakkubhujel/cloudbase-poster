"""Google Drive folder access (read-only)."""
import json
import re
from pathlib import Path

from config import RAW_DIR, env


def enabled():
    return bool(env("DRIVE_FOLDER_ID") and env("GOOGLE_SERVICE_ACCOUNT_JSON"))


def _service():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    raw = env("GOOGLE_SERVICE_ACCOUNT_JSON")
    info = json.loads(raw) if raw.lstrip().startswith("{") else json.loads(Path(raw).read_text(encoding="utf-8"))
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/drive.readonly"])
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def list_files():
    svc, files, token = _service(), [], None
    query = (f"'{env('DRIVE_FOLDER_ID')}' in parents and trashed=false and "
             "(mimeType contains 'image/' or mimeType contains 'video/' or mimeType='text/plain')")
    while True:
        resp = svc.files().list(q=query, fields="nextPageToken, files(id,name,mimeType,size,modifiedTime)",
                                pageSize=100, pageToken=token, supportsAllDrives=True,
                                includeItemsFromAllDrives=True).execute()
        files += resp.get("files", [])
        token = resp.get("nextPageToken")
        if not token:
            return files


def download(file_id, name):
    from googleapiclient.http import MediaIoBaseDownload
    safe = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip() or "file"
    local = RAW_DIR / f"{file_id[:8]}_{safe}"
    with open(local, "wb") as fh:
        dl = MediaIoBaseDownload(fh, _service().files().get_media(fileId=file_id, supportsAllDrives=True),
                                 chunksize=8 * 1024 * 1024)
        done = False
        while not done:
            _, done = dl.next_chunk()
    return local
