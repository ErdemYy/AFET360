"""Read-only Google Drive archive client for WF-ARCHIVE + WF-DATASET.

Strict safety guarantees:
- Reuses existing `GDRIVE_OAUTH_JSON` and optional `GDRIVE_ROOT_FOLDER_ID` Kaggle Secrets.
- Existing `MyDrive/AFET360_Cloud_Outputs/production/` tree is STRICTLY READ-ONLY:
  no delete, no move, no rename, no overwrite.
- New scientific products are written ONLY under `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/`.
- Raw VIIRS download is permanently blocked (`raw_viirs_bytes_downloaded == 0`), even if
  `EARTHDATA_TOKEN` is present in environment or Kaggle Secrets.
- Secret values are never logged or emitted to notebook outputs.
"""

from __future__ import annotations

import base64
from collections.abc import Iterator
from dataclasses import dataclass
import json
import os
import re
from typing import Any, Final

import httpx

DRIVE_API_V3_BASE: Final = "https://www.googleapis.com/drive/v3"
DRIVE_UPLOAD_V3_BASE: Final = "https://www.googleapis.com/upload/drive/v3"
OAUTH2_TOKEN_URI_DEFAULT: Final = "https://oauth2.googleapis.com/token"
DRIVE_FOLDER_MIME: Final = "application/vnd.google-apps.folder"
ARCHIVE_ROOT_NAME: Final = "AFET360_Cloud_Outputs"
READONLY_PRODUCTION_SUBDIR: Final = "production"
ML_DATASET_OUTPUT_SUBPATH: Final[tuple[str, ...]] = ("ml_dataset", "v1")
RAW_VIIRS_DOWNLOAD_FORBIDDEN_ERROR: Final = (
    "RAW_VIIRS_DOWNLOAD_FORBIDDEN: WF-ARCHIVE + WF-DATASET enforces 0 B raw VIIRS "
    "re-download even when EARTHDATA_TOKEN is present."
)

_SECRET_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"ya29\.[A-Za-z0-9._\-]+"),
    re.compile(r"1//[A-Za-z0-9._\-]+"),
    re.compile(r"GOCSPX-[A-Za-z0-9._\-]+"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
)


class ArchiveReadOnlyError(RuntimeError):
    """Raised on any attempt to mutate the read-only production archive or download raw VIIRS."""


def redact_secret_text(text: str, extra_secrets: tuple[str, ...] = ()) -> str:
    """Redact known token patterns and explicit secret strings from log text."""
    out = text
    for sec in extra_secrets:
        if sec and len(sec) >= 6:
            out = out.replace(sec, "[REDACTED]")
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out


def assert_zero_raw_viirs_download(*, url: str | None = None) -> None:
    """Fail-closed guard preventing any NASA Earthdata / raw VIIRS network request."""
    if url is None:
        return
    low = url.lower()
    if any(
        host in low
        for host in (
            "earthdata.nasa.gov",
            "lpdaac.earthdatacloud",
            "laadsdaac.earthdatacloud",
            "cmr.earthdata.nasa.gov",
        )
    ):
        raise ArchiveReadOnlyError(RAW_VIIRS_DOWNLOAD_FORBIDDEN_ERROR)


@dataclass(frozen=True)
class DriveArchiveConfig:
    """Resolved OAuth2 credentials and Drive root folder reference."""

    client_id: str
    client_secret: str
    refresh_token: str
    token_uri: str = OAUTH2_TOKEN_URI_DEFAULT
    root_folder_id: str | None = None
    source_label: str = "ENV"

    def secret_values(self) -> tuple[str, ...]:
        return (self.client_secret, self.refresh_token)


def _decode_json_or_b64(raw: str, label: str) -> dict[str, Any]:
    txt = raw.strip()
    if txt.startswith("{"):
        obj = json.loads(txt)
    else:
        obj = json.loads(base64.b64decode(txt).decode("utf-8"))
    if not isinstance(obj, dict):
        raise ValueError(f"{label} must decode to a JSON object.")
    return obj


def _read_secret_value(name: str, *, allow_kaggle: bool = True) -> tuple[str | None, str]:
    val = os.environ.get(name, "").strip()
    if val:
        return val, f"ENV:{name}"
    if allow_kaggle:
        try:
            from kaggle_secrets import UserSecretsClient  # type: ignore[import-not-found]

            client = UserSecretsClient()
            sec = str(client.get_secret(name) or "").strip()
            if sec:
                return sec, f"KAGGLE_SECRET:{name}"
        except Exception:
            pass
    return None, "MISSING"


def resolve_gdrive_credentials(*, allow_kaggle: bool = True) -> DriveArchiveConfig:
    """Resolve `GDRIVE_OAUTH_JSON` (or split vars) and optional `GDRIVE_ROOT_FOLDER_ID`."""
    oauth_raw, src = _read_secret_value("GDRIVE_OAUTH_JSON", allow_kaggle=allow_kaggle)
    root_id, _ = _read_secret_value("GDRIVE_ROOT_FOLDER_ID", allow_kaggle=allow_kaggle)

    if oauth_raw:
        parsed = _decode_json_or_b64(oauth_raw, "GDRIVE_OAUTH_JSON")
        cid = str(parsed.get("client_id", "")).strip()
        csec = str(parsed.get("client_secret", "")).strip()
        rtok = str(parsed.get("refresh_token", "")).strip()
        turi = str(parsed.get("token_uri", OAUTH2_TOKEN_URI_DEFAULT)).strip()
        if not (cid and csec and rtok):
            raise ValueError(
                "GDRIVE_OAUTH_JSON must contain client_id, client_secret, and refresh_token."
            )
        return DriveArchiveConfig(
            client_id=cid,
            client_secret=csec,
            refresh_token=rtok,
            token_uri=turi or OAUTH2_TOKEN_URI_DEFAULT,
            root_folder_id=root_id,
            source_label=src,
        )

    cid_s, _ = _read_secret_value("GDRIVE_CLIENT_ID", allow_kaggle=allow_kaggle)
    csec_s, _ = _read_secret_value("GDRIVE_CLIENT_SECRET", allow_kaggle=allow_kaggle)
    rtok_s, rsrc = _read_secret_value("GDRIVE_REFRESH_TOKEN", allow_kaggle=allow_kaggle)
    if cid_s and csec_s and rtok_s:
        return DriveArchiveConfig(
            client_id=cid_s,
            client_secret=csec_s,
            refresh_token=rtok_s,
            root_folder_id=root_id,
            source_label=rsrc,
        )

    raise ValueError(
        "Google Drive credentials not found. Attach Kaggle Secret GDRIVE_OAUTH_JSON "
        "(and optional GDRIVE_ROOT_FOLDER_ID)."
    )


class ReadOnlyGoogleDriveClient:
    """Google Drive v3 client with strict read-only archive guard and versioned output scoping.

    - Supports streaming download (`stream_file_chunks`) for independent SHA-256 verification.
    - Tracks `scientific_bytes_read` separately from `raw_viirs_bytes_downloaded` (always 0).
    - NEVER exposes delete, rename, or move methods.
    - Uploads are permitted ONLY under the dedicated `ml_dataset/v1` folder tree.
    """

    def __init__(
        self,
        config: DriveArchiveConfig,
        *,
        http_client: httpx.Client | None = None,
        timeout_seconds: float = 120.0,
    ) -> None:
        self.config = config
        self._client = http_client or httpx.Client(timeout=timeout_seconds)
        self._owns_client = http_client is None
        self._access_token: str | None = None
        self.scientific_bytes_read: int = 0
        self.raw_viirs_bytes_downloaded: int = 0
        self._allowed_write_folder_ids: set[str] = set()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _refresh_access_token(self) -> str:
        resp = self._client.post(
            self.config.token_uri,
            data={
                "client_id": self.config.client_id,
                "client_secret": self.config.client_secret,
                "refresh_token": self.config.refresh_token,
                "grant_type": "refresh_token",
            },
        )
        resp.raise_for_status()
        payload = resp.json()
        token = str(payload.get("access_token", "")).strip()
        if not token:
            raise RuntimeError("OAuth2 token response missing access_token.")
        self._access_token = token
        return token

    def _headers(self) -> dict[str, str]:
        token = self._access_token or self._refresh_access_token()
        return {"Authorization": f"Bearer {token}"}

    def _request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        assert_zero_raw_viirs_download(url=url)
        req_headers = self._headers()
        if headers:
            req_headers.update(headers)
        resp = self._client.request(
            method,
            url,
            params=params,
            json=json_body,
            content=content,
            headers=req_headers,
        )
        if resp.status_code == 401:
            self._refresh_access_token()
            req_headers = self._headers()
            if headers:
                req_headers.update(headers)
            resp = self._client.request(
                method,
                url,
                params=params,
                json=json_body,
                content=content,
                headers=req_headers,
            )
        resp.raise_for_status()
        return resp

    def find_child(
        self,
        parent_id: str,
        name: str,
        *,
        mime_type: str | None = None,
    ) -> dict[str, Any] | None:
        escaped = name.replace("'", "\\'")
        q = f"'{parent_id}' in parents and name = '{escaped}' and trashed = false"
        if mime_type:
            q += f" and mimeType = '{mime_type}'"
        resp = self._request(
            "GET",
            f"{DRIVE_API_V3_BASE}/files",
            params={
                "q": q,
                "fields": "files(id,name,mimeType,size,sha256Checksum,modifiedTime)",
                "pageSize": 10,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            },
        )
        files = resp.json().get("files", [])
        return files[0] if files else None

    def list_children(self, parent_id: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        page_token: str | None = None
        while True:
            params: dict[str, Any] = {
                "q": f"'{parent_id}' in parents and trashed = false",
                "fields": (
                    "nextPageToken,files(id,name,mimeType,size,sha256Checksum,modifiedTime)"
                ),
                "pageSize": 1000,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page_token:
                params["pageToken"] = page_token
            resp = self._request("GET", f"{DRIVE_API_V3_BASE}/files", params=params)
            body = resp.json()
            items.extend(body.get("files", []))
            page_token = body.get("nextPageToken")
            if not page_token:
                break
        return items

    def resolve_archive_root_id(self) -> str:
        if self.config.root_folder_id:
            return self.config.root_folder_id
        found = self.find_child("root", ARCHIVE_ROOT_NAME, mime_type=DRIVE_FOLDER_MIME)
        if found is None:
            raise FileNotFoundError(
                f"Google Drive archive root '{ARCHIVE_ROOT_NAME}' not found."
            )
        return str(found["id"])

    def stream_file_chunks(
        self,
        file_id: str,
        *,
        chunk_size: int = 1024 * 1024,
    ) -> Iterator[bytes]:
        """Stream raw file content from Drive in fixed-size chunks (RAM-safe)."""
        url = f"{DRIVE_API_V3_BASE}/files/{file_id}"
        assert_zero_raw_viirs_download(url=url)
        with self._client.stream(
            "GET",
            url,
            params={"alt": "media", "supportsAllDrives": "true"},
            headers=self._headers(),
        ) as resp:
            resp.raise_for_status()
            for chunk in resp.iter_bytes(chunk_size=chunk_size):
                if chunk:
                    self.scientific_bytes_read += len(chunk)
                    yield chunk

    def read_json_file(self, file_id: str) -> dict[str, Any]:
        buf = bytearray()
        for chunk in self.stream_file_chunks(file_id):
            buf.extend(chunk)
        parsed = json.loads(buf.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError(f"Expected JSON object in Drive file {file_id}")
        return parsed

    def read_text_file(self, file_id: str) -> str:
        buf = bytearray()
        for chunk in self.stream_file_chunks(file_id):
            buf.extend(chunk)
        return buf.decode("utf-8")

    def ensure_ml_dataset_output_folder(self, root_folder_id: str) -> str:
        """Create/resolve `AFET360_Cloud_Outputs/ml_dataset/v1` and allowlist it for writes."""
        parent = root_folder_id
        for seg in ML_DATASET_OUTPUT_SUBPATH:
            existing = self.find_child(parent, seg, mime_type=DRIVE_FOLDER_MIME)
            if existing is not None:
                parent = str(existing["id"])
            else:
                created = self._request(
                    "POST",
                    f"{DRIVE_API_V3_BASE}/files",
                    params={"fields": "id,name", "supportsAllDrives": "true"},
                    json_body={
                        "name": seg,
                        "mimeType": DRIVE_FOLDER_MIME,
                        "parents": [parent],
                    },
                ).json()
                parent = str(created["id"])
        self._allowed_write_folder_ids.add(parent)
        return parent

    def ensure_output_subfolder(self, parent_output_id: str, name: str) -> str:
        if parent_output_id not in self._allowed_write_folder_ids:
            raise ArchiveReadOnlyError(
                "Refused folder creation outside allowlisted ml_dataset/v1 output tree."
            )
        existing = self.find_child(parent_output_id, name, mime_type=DRIVE_FOLDER_MIME)
        if existing is not None:
            fid = str(existing["id"])
        else:
            created = self._request(
                "POST",
                f"{DRIVE_API_V3_BASE}/files",
                params={"fields": "id,name", "supportsAllDrives": "true"},
                json_body={
                    "name": name,
                    "mimeType": DRIVE_FOLDER_MIME,
                    "parents": [parent_output_id],
                },
            ).json()
            fid = str(created["id"])
        self._allowed_write_folder_ids.add(fid)
        return fid

    def upload_output_bytes(
        self,
        parent_output_id: str,
        filename: str,
        payload: bytes,
        *,
        mime_type: str = "application/octet-stream",
    ) -> dict[str, Any]:
        """Upload a new artifact strictly inside `ml_dataset/v1/` (never touches `production/`)."""
        if parent_output_id not in self._allowed_write_folder_ids:
            raise ArchiveReadOnlyError(
                f"Write blocked: folder {parent_output_id} is outside ml_dataset/v1/."
            )
        existing = self.find_child(parent_output_id, filename)
        if existing is not None:
            fid = str(existing["id"])
            resp = self._request(
                "PATCH",
                f"{DRIVE_UPLOAD_V3_BASE}/files/{fid}",
                params={
                    "uploadType": "media",
                    "fields": "id,name,size,sha256Checksum",
                    "supportsAllDrives": "true",
                },
                content=payload,
                headers={"Content-Type": mime_type},
            )
            return dict(resp.json())

        boundary = "afet360_ml_dataset_boundary_v1"
        meta = json.dumps({"name": filename, "parents": [parent_output_id]}).encode(
            "utf-8"
        )
        body = (
            f"--{boundary}\r\n"
            "Content-Type: application/json; charset=UTF-8\r\n\r\n"
        ).encode() + meta + (
            f"\r\n--{boundary}\r\n"
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode() + payload + f"\r\n--{boundary}--\r\n".encode()

        resp = self._request(
            "POST",
            f"{DRIVE_UPLOAD_V3_BASE}/files",
            params={
                "uploadType": "multipart",
                "fields": "id,name,size,sha256Checksum",
                "supportsAllDrives": "true",
            },
            content=body,
            headers={"Content-Type": f"multipart/related; boundary={boundary}"},
        )
        return dict(resp.json())
