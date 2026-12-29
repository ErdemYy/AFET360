"""Read-only Google Drive archive client for WF-ARCHIVE + WF-DATASET.

Strict safety guarantees:
- Reuses existing `GDRIVE_OAUTH_JSON` and optional `GDRIVE_ROOT_FOLDER_ID` Kaggle Secrets.
- OAuth2 token endpoint is strictly allowlisted to Google HTTPS token endpoints.
- Existing `MyDrive/AFET360_Cloud_Outputs/production/` tree is STRICTLY READ-ONLY:
  no delete, no move, no rename, no overwrite.
- New scientific products are written ONLY under `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/`.
- Raw VIIRS download is permanently blocked (`raw_viirs_bytes_downloaded == 0`), even if
  `EARTHDATA_TOKEN` is present in environment or Kaggle Secrets.
- Streaming GET supports HTTP 401 token refresh, bounded retry for 429/5xx with
  exponential backoff + Retry-After, and safe mid-stream Range resume.
- Uploads verify local vs remote SHA-256 and byte length and detect duplicate filenames.
- Secret values are never logged or emitted to notebook outputs or exceptions.
"""

from __future__ import annotations

import base64
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
import os
import re
import time
from typing import Any, Final
from urllib.parse import urlparse

import httpx

DRIVE_API_V3_BASE: Final = "https://www.googleapis.com/drive/v3"
DRIVE_UPLOAD_V3_BASE: Final = "https://www.googleapis.com/upload/drive/v3"
OAUTH2_TOKEN_URI_DEFAULT: Final = "https://oauth2.googleapis.com/token"
ALLOWED_OAUTH_TOKEN_URIS: Final[frozenset[str]] = frozenset(
    {
        "https://oauth2.googleapis.com/token",
        "https://accounts.google.com/o/oauth2/token",
    }
)
DRIVE_FOLDER_MIME: Final = "application/vnd.google-apps.folder"
ARCHIVE_ROOT_NAME: Final = "AFET360_Cloud_Outputs"
READONLY_PRODUCTION_SUBDIR: Final = "production"
ML_DATASET_OUTPUT_SUBPATH: Final[tuple[str, ...]] = ("ml_dataset", "v1")
RETRYABLE_STATUS_CODES: Final[frozenset[int]] = frozenset({429, 500, 502, 503, 504})
DEFAULT_MAX_RETRIES: Final = 4
DEFAULT_BACKOFF_BASE_SECONDS: Final = 1.0
DEFAULT_MAX_BACKOFF_SECONDS: Final = 30.0
DEFAULT_MAX_JSON_PAYLOAD_BYTES: Final = 32 * 1024 * 1024  # 32 MiB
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
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-/+=]{12,}", re.IGNORECASE),
)

_CONTENT_RANGE_RE: Final = re.compile(r"^bytes\s+(\d+)-(\d+)/(\d+|\*)$")


class ArchiveReadOnlyError(RuntimeError):
    """Raised on any attempt to mutate the read-only production archive or download raw VIIRS."""


class DriveDuplicateConflictError(RuntimeError):
    """Raised when multiple non-trashed Drive items share the same canonical name."""


class DriveIntegrityError(RuntimeError):
    """Raised when streamed download or uploaded artifact fails byte-length or SHA-256 checks."""


def redact_secret_text(text: str, extra_secrets: tuple[str, ...] = ()) -> str:
    """Redact known token patterns and explicit secret strings from log text."""
    out = text
    for sec in extra_secrets:
        if sec and len(sec) >= 6:
            out = out.replace(sec, "[REDACTED]")
    for idx, pat in enumerate(_SECRET_PATTERNS):
        if idx == len(_SECRET_PATTERNS) - 1:
            out = pat.sub(r"\1[REDACTED]", out)
        else:
            out = pat.sub("[REDACTED]", out)
    return out


def validate_oauth_token_uri(token_uri: str) -> str:
    """Fail-closed allowlist check for Google OAuth2 token endpoints."""
    normalized = token_uri.strip()
    parsed = urlparse(normalized)
    if parsed.scheme != "https" or normalized not in ALLOWED_OAUTH_TOKEN_URIS:
        raise ArchiveReadOnlyError(
            f"OAuth token_uri rejected by allowlist: {redact_secret_text(normalized)}"
        )
    return normalized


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


def parse_retry_after_seconds(
    header_value: str | None,
    *,
    max_seconds: float = DEFAULT_MAX_BACKOFF_SECONDS,
) -> float | None:
    """Parse HTTP Retry-After header (seconds or HTTP-date) into bounded wait seconds."""
    if not header_value:
        return None
    val = header_value.strip()
    if not val:
        return None
    try:
        secs = float(val)
        if secs >= 0.0:
            return min(secs, max_seconds)
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(val)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        delta = (dt.astimezone(UTC) - datetime.now(UTC)).total_seconds()
        return min(max(0.0, delta), max_seconds)
    except Exception:
        return None


def detect_duplicate_drive_names(items: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Return mapping of duplicate Drive filenames to all matching item metadata dicts."""
    counts = Counter(str(item.get("name", "")) for item in items if item.get("name"))
    dupes: dict[str, list[dict[str, Any]]] = {}
    for name, cnt in sorted(counts.items()):
        if cnt > 1:
            dupes[name] = [item for item in items if str(item.get("name", "")) == name]
    return dupes


@dataclass(frozen=True)
class DriveArchiveConfig:
    """Resolved OAuth2 credentials and Drive root folder reference."""

    client_id: str
    client_secret: str
    refresh_token: str
    token_uri: str = OAUTH2_TOKEN_URI_DEFAULT
    root_folder_id: str | None = None
    source_label: str = "ENV"

    def __post_init__(self) -> None:
        validate_oauth_token_uri(self.token_uri)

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
        "Google Drive credentials not found. Attach Kaggle Secrets "
        "(GDRIVE_CLIENT_ID, GDRIVE_CLIENT_SECRET, GDRIVE_REFRESH_TOKEN) "
        "or legacy GDRIVE_OAUTH_JSON (plus optional GDRIVE_ROOT_FOLDER_ID)."
    )


class ReadOnlyGoogleDriveClient:
    """Google Drive v3 client with strict read-only archive guard and versioned output scoping.

    - Supports streaming download (`stream_file_chunks`) with 401 refresh, 429/5xx bounded
      exponential backoff + Retry-After, and safe mid-stream Range resume.
    - Tracks `scientific_bytes_read` separately from `raw_viirs_bytes_downloaded` (always 0).
    - NEVER exposes delete, rename, or move methods.
    - Uploads are permitted ONLY under the dedicated `ml_dataset/v1` folder tree and verify
      local vs remote SHA-256 and byte length.
    """

    def __init__(
        self,
        config: DriveArchiveConfig,
        *,
        http_client: httpx.Client | None = None,
        timeout_seconds: float = 120.0,
        max_retries: int = DEFAULT_MAX_RETRIES,
        backoff_base_seconds: float = DEFAULT_BACKOFF_BASE_SECONDS,
        max_backoff_seconds: float = DEFAULT_MAX_BACKOFF_SECONDS,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config
        self._client = http_client or httpx.Client(timeout=timeout_seconds)
        self._owns_client = http_client is None
        self._access_token: str | None = None
        self._max_retries = max(0, int(max_retries))
        self._backoff_base = max(0.0, float(backoff_base_seconds))
        self._max_backoff = max(0.0, float(max_backoff_seconds))
        self._sleep = sleep_fn
        self.scientific_bytes_read: int = 0
        self.raw_viirs_bytes_downloaded: int = 0
        self.token_refresh_count: int = 0
        self.retry_count: int = 0
        self.stream_resume_count: int = 0
        self._allowed_write_folder_ids: set[str] = set()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _extra_secrets(self) -> tuple[str, ...]:
        secrets = list(self.config.secret_values())
        if self._access_token:
            secrets.append(self._access_token)
        return tuple(secrets)

    def _safe_error_message(self, msg: str) -> str:
        return redact_secret_text(msg, extra_secrets=self._extra_secrets())

    def _compute_backoff(self, attempt: int, retry_after_header: str | None = None) -> float:
        parsed_ra = parse_retry_after_seconds(
            retry_after_header, max_seconds=self._max_backoff
        )
        if parsed_ra is not None:
            return parsed_ra
        return float(min(self._backoff_base * (2.0**attempt), self._max_backoff))

    def _refresh_access_token(self) -> str:
        token_uri = validate_oauth_token_uri(self.config.token_uri)
        try:
            resp = self._client.post(
                token_uri,
                data={
                    "client_id": self.config.client_id,
                    "client_secret": self.config.client_secret,
                    "refresh_token": self.config.refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(
                f"OAuth2 token refresh failed: {self._safe_error_message(str(exc))}"
            ) from None
        payload = resp.json()
        token = str(payload.get("access_token", "")).strip()
        if not token:
            raise RuntimeError("OAuth2 token response missing access_token.")
        self._access_token = token
        self.token_refresh_count += 1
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
        refreshed_for_401 = False
        attempt = 0

        while True:
            req_headers = self._headers()
            if headers:
                req_headers.update(headers)
            try:
                resp = self._client.request(
                    method,
                    url,
                    params=params,
                    json=json_body,
                    content=content,
                    headers=req_headers,
                )
            except httpx.TransportError as exc:
                if attempt >= self._max_retries:
                    raise RuntimeError(
                        f"Drive {method} transport error after {attempt} retries: "
                        f"{self._safe_error_message(str(exc))}"
                    ) from None
                self.retry_count += 1
                self._sleep(self._compute_backoff(attempt))
                attempt += 1
                continue

            if resp.status_code == 401 and not refreshed_for_401:
                refreshed_for_401 = True
                self._refresh_access_token()
                continue

            if resp.status_code in RETRYABLE_STATUS_CODES and attempt < self._max_retries:
                wait_s = self._compute_backoff(attempt, resp.headers.get("Retry-After"))
                self.retry_count += 1
                self._sleep(wait_s)
                attempt += 1
                continue

            if resp.status_code >= 400:
                raise RuntimeError(
                    f"Drive {method} HTTP {resp.status_code}: "
                    f"{self._safe_error_message(resp.text[:300])}"
                )
            return resp

    def find_children(
        self,
        parent_id: str,
        name: str,
        *,
        mime_type: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return ALL non-trashed children matching exact name (detects Drive duplicates)."""
        escaped = name.replace("'", "\\'")
        q = f"'{parent_id}' in parents and name = '{escaped}' and trashed = false"
        if mime_type:
            q += f" and mimeType = '{mime_type}'"
        items: list[dict[str, Any]] = []
        page_token: str | None = None
        while True:
            params: dict[str, Any] = {
                "q": q,
                "fields": (
                    "nextPageToken,files(id,name,mimeType,size,sha256Checksum,modifiedTime)"
                ),
                "pageSize": 100,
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

    def find_child(
        self,
        parent_id: str,
        name: str,
        *,
        mime_type: str | None = None,
        fail_on_duplicate: bool = True,
    ) -> dict[str, Any] | None:
        files = self.find_children(parent_id, name, mime_type=mime_type)
        if len(files) > 1 and fail_on_duplicate:
            ids = [str(f.get("id", "")) for f in files]
            raise DriveDuplicateConflictError(
                f"Duplicate Drive items found for '{name}' under parent '{parent_id}': ids={ids}"
            )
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
        expected_size: int | None = None,
    ) -> Iterator[bytes]:
        """Stream raw file content from Drive with 401 refresh, 429/5xx retry, and Range resume."""
        url = f"{DRIVE_API_V3_BASE}/files/{file_id}"
        assert_zero_raw_viirs_download(url=url)

        bytes_yielded = 0
        total_expected: int | None = expected_size
        attempt = 0
        refreshed_for_401 = False

        while True:
            req_headers = self._headers()
            resuming = bytes_yielded > 0
            if resuming:
                req_headers["Range"] = f"bytes={bytes_yielded}-"

            try:
                with self._client.stream(
                    "GET",
                    url,
                    params={"alt": "media", "supportsAllDrives": "true"},
                    headers=req_headers,
                ) as resp:
                    if resp.status_code == 401 and not refreshed_for_401:
                        refreshed_for_401 = True
                        self._refresh_access_token()
                        continue

                    if (
                        resp.status_code in RETRYABLE_STATUS_CODES
                        and attempt < self._max_retries
                    ):
                        wait_s = self._compute_backoff(
                            attempt, resp.headers.get("Retry-After")
                        )
                        self.retry_count += 1
                        self._sleep(wait_s)
                        attempt += 1
                        continue

                    if resp.status_code >= 400:
                        body_preview = resp.read().decode("utf-8", errors="replace")[:300]
                        raise RuntimeError(
                            f"Drive stream GET HTTP {resp.status_code} for {file_id}: "
                            f"{self._safe_error_message(body_preview)}"
                        )

                    skip_bytes = 0
                    if resuming:
                        if resp.status_code == 206:
                            cr = resp.headers.get("Content-Range", "")
                            m = _CONTENT_RANGE_RE.match(cr.strip())
                            if not m or int(m.group(1)) != bytes_yielded:
                                raise DriveIntegrityError(
                                    f"Invalid Content-Range '{cr}' for resume offset {bytes_yielded}"
                                )
                            if m.group(3) != "*":
                                total_expected = int(m.group(3))
                        elif resp.status_code == 200:
                            # Server ignored Range header; safely skip already-yielded prefix
                            skip_bytes = bytes_yielded
                            cl_hdr = resp.headers.get("Content-Length")
                            if cl_hdr and cl_hdr.isdigit():
                                total_expected = int(cl_hdr)
                        else:
                            raise DriveIntegrityError(
                                f"Unexpected status {resp.status_code} during Range resume for {file_id}"
                            )
                    else:
                        cl_hdr = resp.headers.get("Content-Length")
                        if cl_hdr and cl_hdr.isdigit():
                            if total_expected is None:
                                total_expected = int(cl_hdr)
                            elif int(cl_hdr) != total_expected:
                                raise DriveIntegrityError(
                                    f"Content-Length {cl_hdr} != expected_size {total_expected} for {file_id}"
                                )

                    for chunk in resp.iter_bytes(chunk_size=chunk_size):
                        if not chunk:
                            continue
                        if skip_bytes > 0:
                            if len(chunk) <= skip_bytes:
                                skip_bytes -= len(chunk)
                                continue
                            chunk = chunk[skip_bytes:]
                            skip_bytes = 0
                        bytes_yielded += len(chunk)
                        self.scientific_bytes_read += len(chunk)
                        yield chunk

                # Stream ended cleanly; verify total byte length if known
                if total_expected is not None and bytes_yielded != total_expected:
                    if attempt < self._max_retries:
                        self.retry_count += 1
                        self.stream_resume_count += 1
                        self._sleep(self._compute_backoff(attempt))
                        attempt += 1
                        continue
                    raise DriveIntegrityError(
                        f"Truncated Drive stream for {file_id}: got {bytes_yielded} B, "
                        f"expected {total_expected} B"
                    )
                return

            except httpx.TransportError as exc:
                if attempt >= self._max_retries:
                    raise DriveIntegrityError(
                        f"Drive stream interrupted for {file_id} at offset {bytes_yielded} B "
                        f"after {attempt} retries: {self._safe_error_message(str(exc))}"
                    ) from None
                self.retry_count += 1
                if bytes_yielded > 0:
                    self.stream_resume_count += 1
                self._sleep(self._compute_backoff(attempt))
                attempt += 1

    def read_json_file(
        self,
        file_id: str,
        *,
        max_bytes: int = DEFAULT_MAX_JSON_PAYLOAD_BYTES,
        expected_size: int | None = None,
    ) -> dict[str, Any]:
        buf = bytearray()
        for chunk in self.stream_file_chunks(file_id, expected_size=expected_size):
            buf.extend(chunk)
            if len(buf) > max_bytes:
                raise DriveIntegrityError(
                    f"Drive JSON file {file_id} exceeded max_bytes={max_bytes}"
                )
        parsed = json.loads(buf.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError(f"Expected JSON object in Drive file {file_id}")
        return parsed

    def read_text_file(
        self,
        file_id: str,
        *,
        max_bytes: int = DEFAULT_MAX_JSON_PAYLOAD_BYTES,
        expected_size: int | None = None,
    ) -> str:
        buf = bytearray()
        for chunk in self.stream_file_chunks(file_id, expected_size=expected_size):
            buf.extend(chunk)
            if len(buf) > max_bytes:
                raise DriveIntegrityError(
                    f"Drive text file {file_id} exceeded max_bytes={max_bytes}"
                )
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
        verify_remote_stream: bool = False,
    ) -> dict[str, Any]:
        """Upload a new artifact strictly inside `ml_dataset/v1/` with hash & byte verification."""
        if parent_output_id not in self._allowed_write_folder_ids:
            raise ArchiveReadOnlyError(
                f"Write blocked: folder {parent_output_id} is outside ml_dataset/v1/."
            )

        local_sha = sha256(payload).hexdigest()
        local_size = len(payload)

        existing = self.find_child(
            parent_output_id, filename, fail_on_duplicate=True
        )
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
            meta = dict(resp.json())
        else:
            boundary = "afet360_ml_dataset_boundary_v1"
            meta_bytes = json.dumps(
                {"name": filename, "parents": [parent_output_id]}
            ).encode("utf-8")
            body = (
                (
                    f"--{boundary}\r\n"
                    "Content-Type: application/json; charset=UTF-8\r\n\r\n"
                ).encode()
                + meta_bytes
                + (
                    f"\r\n--{boundary}\r\n"
                    f"Content-Type: {mime_type}\r\n\r\n"
                ).encode()
                + payload
                + f"\r\n--{boundary}--\r\n".encode()
            )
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
            meta = dict(resp.json())

        remote_size_raw = meta.get("size")
        if remote_size_raw is not None:
            remote_size = int(remote_size_raw)
            if remote_size != local_size:
                raise DriveIntegrityError(
                    f"Upload size mismatch for {filename}: remote={remote_size} != local={local_size}"
                )

        remote_sha = meta.get("sha256Checksum")
        remote_verified = False
        if remote_sha is not None:
            if str(remote_sha).lower() != local_sha:
                raise DriveIntegrityError(
                    f"Upload SHA-256 mismatch for {filename}: remote={remote_sha} != local={local_sha}"
                )
            remote_verified = True

        if verify_remote_stream and meta.get("id"):
            hasher = sha256()
            read_back_len = 0
            for chunk in self.stream_file_chunks(
                str(meta["id"]), expected_size=local_size
            ):
                hasher.update(chunk)
                read_back_len += len(chunk)
            if read_back_len != local_size or hasher.hexdigest() != local_sha:
                raise DriveIntegrityError(
                    f"Post-upload read-back verification failed for {filename}"
                )
            remote_verified = True

        meta["local_sha256"] = local_sha
        meta["local_size"] = local_size
        meta["remote_sha256_verified"] = remote_verified
        return meta
