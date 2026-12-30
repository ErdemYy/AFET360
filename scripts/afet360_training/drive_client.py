"""Real Google Drive v3 client for MODEL-02R Kaggle training pipelines.

Reuses the verified PR #69 (WF-DATASET-R3) Drive mechanisms:
- Supports three separate Kaggle UserSecretsClient secrets
  (`GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`)
  plus optional `GDRIVE_ROOT_FOLDER_ID` (and legacy `GDRIVE_OAUTH_JSON`).
- Strict HTTPS OAuth2 token endpoint allowlist and TLS verification (`verify=True`).
- Streaming download with HTTP 401 token refresh, bounded retry/backoff for 429/5xx,
  and SHA-256 + byte-length integrity verification.
- Duplicate filename detection (`DriveDuplicateConflictError`).
- Hard write prohibition on `production/` and `ml_dataset/v1/`.
- Authorized writes strictly under `model_training/v1/`.
- Post-upload remote integrity verification (size + MD5/metadata + readback SHA-256).
- Cross-session persistent remote checkpoint & ownership lock under `model_training/v1/checkpoints/`.
- Zero secret leakage in logs or exceptions.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import httpx

from .contracts import GoogleDriveLayout, utc_now_iso
from .security import compute_sha256, mask_secrets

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
RETRYABLE_STATUS_CODES: Final[frozenset[int]] = frozenset({429, 500, 502, 503, 504})
DEFAULT_MAX_RETRIES: Final = 4
DEFAULT_BACKOFF_BASE_SECONDS: Final = 1.0
DEFAULT_MAX_BACKOFF_SECONDS: Final = 30.0


class DriveReadOnlyViolationError(PermissionError):
    """Raised when any write targets production/ or ml_dataset/v1/ or outside model_training/v1/."""


class DriveDuplicateConflictError(RuntimeError):
    """Raised when multiple non-trashed Drive items share the same canonical name."""


class DriveIntegrityError(RuntimeError):
    """Raised when streamed download or remote upload fails byte-length or SHA-256 checks."""


class DriveCheckpointOwnershipError(RuntimeError):
    """Raised when another active Kaggle session owns the remote checkpoint lock."""


@dataclass(frozen=True)
class DriveCredentials:
    """OAuth2 credentials loaded from Kaggle Secrets or environment variables."""

    client_id: str
    client_secret: str
    refresh_token: str
    root_folder_id: str | None = None
    token_uri: str = OAUTH2_TOKEN_URI_DEFAULT

    def secret_tuple(self) -> tuple[str, ...]:
        return (self.client_id, self.client_secret, self.refresh_token)


@dataclass(frozen=True)
class DriveFileMeta:
    """Metadata for a single Google Drive file or folder."""

    file_id: str
    name: str
    mime_type: str
    size_bytes: int | None = None
    md5_checksum: str | None = None


def validate_oauth_token_uri(token_uri: str) -> str:
    """Fail-closed allowlist check for Google OAuth2 token endpoints."""
    normalized = token_uri.strip()
    parsed = urllib.parse.urlparse(normalized)
    if parsed.scheme != "https" or normalized not in ALLOWED_OAUTH_TOKEN_URIS:
        raise DriveReadOnlyViolationError(
            f"OAuth token_uri rejected by allowlist: {mask_secrets(normalized)}"
        )
    return normalized


def load_drive_credentials(
    *,
    kaggle_secrets_client: Any | None = None,
    env: dict[str, str] | None = None,
) -> DriveCredentials:
    """Load Google Drive OAuth credentials from Kaggle UserSecretsClient or env.

    Supports:
    1. Three separate secrets: GDRIVE_CLIENT_ID, GDRIVE_CLIENT_SECRET, GDRIVE_REFRESH_TOKEN
       (+ optional GDRIVE_ROOT_FOLDER_ID)
    2. Fallback legacy JSON secret: GDRIVE_OAUTH_JSON
    """
    source_env = env if env is not None else dict(os.environ)

    def _get(name: str) -> str:
        if kaggle_secrets_client is not None:
            try:
                val = str(kaggle_secrets_client.get_secret(name) or "").strip()
                if val:
                    return val
            except Exception:
                pass
        return source_env.get(name, "").strip()

    client_id = _get("GDRIVE_CLIENT_ID")
    client_secret = _get("GDRIVE_CLIENT_SECRET")
    refresh_token = _get("GDRIVE_REFRESH_TOKEN")
    root_folder_id = _get("GDRIVE_ROOT_FOLDER_ID") or None
    token_uri = OAUTH2_TOKEN_URI_DEFAULT

    if not (client_id and client_secret and refresh_token):
        oauth_json_raw = _get("GDRIVE_OAUTH_JSON")
        if oauth_json_raw:
            parsed = json.loads(oauth_json_raw)
            client_id = str(parsed.get("client_id", "")).strip()
            client_secret = str(parsed.get("client_secret", "")).strip()
            refresh_token = str(parsed.get("refresh_token", "")).strip()
            token_uri = str(parsed.get("token_uri", OAUTH2_TOKEN_URI_DEFAULT)).strip()

    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "Missing Google Drive OAuth credentials. Configure Kaggle Secrets "
            "GDRIVE_CLIENT_ID, GDRIVE_CLIENT_SECRET, and GDRIVE_REFRESH_TOKEN."
        )

    validate_oauth_token_uri(token_uri)
    return DriveCredentials(
        client_id=client_id,
        client_secret=client_secret,
        refresh_token=refresh_token,
        root_folder_id=root_folder_id,
        token_uri=token_uri,
    )


class Model02DriveClient:
    """Verified Google Drive v3 client with strict read-only/write-boundary enforcement."""

    def __init__(
        self,
        credentials: DriveCredentials,
        *,
        layout: GoogleDriveLayout | None = None,
        http_client: httpx.Client | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
        backoff_base: float = DEFAULT_BACKOFF_BASE_SECONDS,
        sleep_fn: Any = time.sleep,
    ) -> None:
        self._creds = credentials
        self.layout = layout or GoogleDriveLayout()
        self._http = http_client or httpx.Client(timeout=60.0, verify=True)
        self._owns_http = http_client is None
        self._max_retries = max_retries
        self._backoff_base = backoff_base
        self._sleep = sleep_fn
        self._access_token: str | None = None
        self._token_expires_at: float = 0.0

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> Model02DriveClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _redact(self, msg: str) -> str:
        secrets = self._creds.secret_tuple()
        if self._access_token:
            secrets = (*secrets, self._access_token)
        return mask_secrets(msg, extra_secrets=secrets)

    def refresh_access_token(self) -> str:
        """Refresh OAuth2 access token over verified HTTPS."""
        token_uri = validate_oauth_token_uri(self._creds.token_uri)
        resp = self._http.post(
            token_uri,
            data={
                "client_id": self._creds.client_id,
                "client_secret": self._creds.client_secret,
                "refresh_token": self._creds.refresh_token,
                "grant_type": "refresh_token",
            },
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"OAuth token refresh failed with HTTP {resp.status_code}: "
                f"{self._redact(resp.text[:300])}"
            )
        payload = resp.json()
        token = str(payload.get("access_token", "")).strip()
        if not token:
            raise RuntimeError("OAuth token refresh returned empty access_token.")
        expires_in = float(payload.get("expires_in", 3600))
        self._access_token = token
        self._token_expires_at = time.monotonic() + max(60.0, expires_in - 60.0)
        return token

    def _ensure_token(self) -> str:
        if not self._access_token or time.monotonic() >= self._token_expires_at:
            return self.refresh_access_token()
        return self._access_token

    def _request_with_retry(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        refreshed_once = False
        for attempt in range(self._max_retries + 1):
            token = self._ensure_token()
            req_headers = {"Authorization": f"Bearer {token}"}
            if headers:
                req_headers.update(headers)
            resp = self._http.request(
                method,
                url,
                params=params,
                json=json_body,
                content=content,
                headers=req_headers,
            )
            if resp.status_code == 401 and not refreshed_once:
                refreshed_once = True
                self.refresh_access_token()
                continue
            if resp.status_code in RETRYABLE_STATUS_CODES and attempt < self._max_retries:
                delay = min(DEFAULT_MAX_BACKOFF_SECONDS, self._backoff_base * (2**attempt))
                self._sleep(delay)
                continue
            if resp.status_code >= 400:
                raise RuntimeError(
                    f"Drive API {method} failed (HTTP {resp.status_code}): "
                    f"{self._redact(resp.text[:300])}"
                )
            return resp
        raise RuntimeError(f"Drive API {method} exhausted retries for {self._redact(url)}")

    def assert_write_authorized(self, logical_drive_path: str) -> None:
        """Allow writes ONLY under AFET360_Cloud_Outputs/model_training/v1/."""
        normalized = logical_drive_path.replace("\\", "/").strip("/")
        try:
            self.layout.assert_writable(normalized)
        except PermissionError as exc:
            raise DriveReadOnlyViolationError(str(exc)) from exc
        prefix = f"{self.layout.training_root}/"
        if normalized != self.layout.training_root and not normalized.startswith(prefix):
            raise DriveReadOnlyViolationError(
                f"Write blocked: '{logical_drive_path}' is outside authorized '{self.layout.training_root}/'."
            )

    def list_children(self, parent_id: str, *, name: str | None = None) -> list[DriveFileMeta]:
        """List non-trashed children under a Drive folder."""
        q_parts = [f"'{parent_id}' in parents", "trashed = false"]
        if name is not None:
            safe_name = name.replace("'", "\\'")
            q_parts.append(f"name = '{safe_name}'")
        query = " and ".join(q_parts)
        items: list[DriveFileMeta] = []
        page_token: str | None = None
        while True:
            params: dict[str, Any] = {
                "q": query,
                "fields": "nextPageToken,files(id,name,mimeType,size,md5Checksum)",
                "pageSize": 1000,
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
            }
            if page_token:
                params["pageToken"] = page_token
            resp = self._request_with_retry("GET", f"{DRIVE_API_V3_BASE}/files", params=params)
            data = resp.json()
            for entry in data.get("files", []):
                size_raw = entry.get("size")
                items.append(
                    DriveFileMeta(
                        file_id=str(entry["id"]),
                        name=str(entry["name"]),
                        mime_type=str(entry.get("mimeType", "")),
                        size_bytes=int(size_raw) if size_raw is not None else None,
                        md5_checksum=entry.get("md5Checksum"),
                    )
                )
            page_token = data.get("nextPageToken")
            if not page_token:
                break
        return items

    def resolve_unique_child(self, parent_id: str, name: str) -> DriveFileMeta | None:
        """Resolve a single unique child by name, failing closed on duplicates."""
        matches = self.list_children(parent_id, name=name)
        if len(matches) > 1:
            raise DriveDuplicateConflictError(
                f"Duplicate Drive items named '{name}' under parent '{parent_id}' ({len(matches)} found)."
            )
        return matches[0] if matches else None

    def resolve_archive_root_folder_id(self, configured_root_id: str | None = None) -> str:
        """Canonical resolver for AFET360_Cloud_Outputs root folder ID.

        Prevents duplicate `AFET360_Cloud_Outputs/AFET360_Cloud_Outputs` nesting:
        - If `configured_root_id` (or `credentials.root_folder_id`) points directly to
          `AFET360_Cloud_Outputs`, returns it directly.
        - If it points to MyDrive or a parent folder, resolves the unique child
          `AFET360_Cloud_Outputs` inside it.
        - If omitted, auto-discovers `AFET360_Cloud_Outputs` under Drive `'root'`.
        """
        candidate_id = (configured_root_id or self._creds.root_folder_id or "").strip()
        if candidate_id:
            resp = self._request_with_retry(
                "GET",
                f"{DRIVE_API_V3_BASE}/files/{candidate_id}",
                params={"fields": "id,name,mimeType", "supportsAllDrives": "true"},
            )
            meta = resp.json()
            if str(meta.get("name", "")).strip() == self.layout.root:
                return str(meta["id"])
            child = self.resolve_unique_child(candidate_id, self.layout.root)
            if child is None:
                raise FileNotFoundError(
                    f"Folder '{self.layout.root}' not found under configured root '{candidate_id}'."
                )
            return child.file_id

        child = self.resolve_unique_child("root", self.layout.root)
        if child is None:
            raise FileNotFoundError(
                f"Auto-discovery failed: '{self.layout.root}' not found in MyDrive root."
            )
        return child.file_id

    def ensure_folder_path(self, root_id: str, logical_path: str) -> str:
        """Ensure an authorized folder path exists under model_training/v1/."""
        self.assert_write_authorized(logical_path)
        parts = [p for p in logical_path.replace("\\", "/").strip("/").split("/") if p]
        if parts and parts[0] == self.layout.root:
            parts = parts[1:]
        current_id = root_id
        for part in parts:
            existing = self.resolve_unique_child(current_id, part)
            if existing is not None:
                if existing.mime_type != DRIVE_FOLDER_MIME:
                    raise DriveDuplicateConflictError(
                        f"Expected folder '{part}', found file ({existing.mime_type})."
                    )
                current_id = existing.file_id
            else:
                resp = self._request_with_retry(
                    "POST",
                    f"{DRIVE_API_V3_BASE}/files",
                    params={"fields": "id,name,mimeType"},
                    json_body={
                        "name": part,
                        "mimeType": DRIVE_FOLDER_MIME,
                        "parents": [current_id],
                    },
                )
                current_id = str(resp.json()["id"])
        return current_id

    def download_file_verified(
        self,
        file_id: str,
        dest_path: Path,
        *,
        expected_sha256: str | None = None,
        expected_size_bytes: int | None = None,
    ) -> dict[str, Any]:
        """Stream-download a Drive file with SHA-256 and byte-length verification."""
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
        refreshed_once = False
        for attempt in range(self._max_retries + 1):
            token = self._ensure_token()
            digest = hashlib.sha256()
            total_bytes = 0
            with self._http.stream(
                "GET",
                f"{DRIVE_API_V3_BASE}/files/{file_id}",
                params={"alt": "media", "supportsAllDrives": "true"},
                headers={"Authorization": f"Bearer {token}"},
            ) as resp:
                if resp.status_code == 401 and not refreshed_once:
                    refreshed_once = True
                    self.refresh_access_token()
                    continue
                if resp.status_code in RETRYABLE_STATUS_CODES and attempt < self._max_retries:
                    delay = min(DEFAULT_MAX_BACKOFF_SECONDS, self._backoff_base * (2**attempt))
                    self._sleep(delay)
                    continue
                if resp.status_code >= 400:
                    raise RuntimeError(
                        f"Drive download failed for {file_id} (HTTP {resp.status_code})."
                    )
                with tmp_path.open("wb") as handle:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                        handle.write(chunk)
                        digest.update(chunk)
                        total_bytes += len(chunk)

            actual_sha = digest.hexdigest()
            if expected_size_bytes is not None and total_bytes != expected_size_bytes:
                tmp_path.unlink(missing_ok=True)
                raise DriveIntegrityError(
                    f"Byte-length mismatch for {file_id}: expected {expected_size_bytes}, got {total_bytes}."
                )
            if expected_sha256 is not None and actual_sha.lower() != expected_sha256.strip().lower():
                tmp_path.unlink(missing_ok=True)
                raise DriveIntegrityError(
                    f"SHA-256 mismatch for {file_id}: expected {expected_sha256}, got {actual_sha}."
                )
            tmp_path.replace(dest_path)
            return {"file_id": file_id, "size_bytes": total_bytes, "sha256": actual_sha}
        raise RuntimeError(f"Drive download exhausted retries for {file_id}")

    def upload_file_verified(
        self,
        local_path: Path,
        parent_id: str,
        logical_drive_path: str,
        *,
        overwrite_existing: bool = False,
        verify_readback: bool = True,
    ) -> dict[str, Any]:
        """Upload a local file under model_training/v1/ with duplicate guard and integrity check."""
        self.assert_write_authorized(logical_drive_path)
        if not local_path.is_file():
            raise FileNotFoundError(f"Local upload source missing: {local_path}")

        local_sha = compute_sha256(local_path)
        local_size = local_path.stat().st_size
        local_bytes = local_path.read_bytes()
        local_md5 = hashlib.md5(local_bytes).hexdigest()

        existing = self.resolve_unique_child(parent_id, local_path.name)
        if existing is not None and not overwrite_existing:
            raise DriveDuplicateConflictError(
                f"Remote file '{local_path.name}' already exists under '{logical_drive_path}' "
                f"(file_id={existing.file_id}). Set overwrite_existing=True only for checkpoints."
            )

        if existing is not None:
            resp = self._request_with_retry(
                "PATCH",
                f"{DRIVE_UPLOAD_V3_BASE}/files/{existing.file_id}",
                params={"uploadType": "media", "fields": "id,name,size,md5Checksum"},
                content=local_bytes,
                headers={"Content-Type": "application/octet-stream"},
            )
            uploaded = resp.json()
        else:
            boundary = "afet360_model02_boundary"
            meta_json = json.dumps({"name": local_path.name, "parents": [parent_id]}).encode("utf-8")
            body = (
                f"--{boundary}\r\n"
                "Content-Type: application/json; charset=UTF-8\r\n\r\n"
            ).encode("utf-8") + meta_json + (
                f"\r\n--{boundary}\r\n"
                "Content-Type: application/octet-stream\r\n\r\n"
            ).encode("utf-8") + local_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
            resp = self._request_with_retry(
                "POST",
                f"{DRIVE_UPLOAD_V3_BASE}/files",
                params={"uploadType": "multipart", "fields": "id,name,size,md5Checksum"},
                content=body,
                headers={"Content-Type": f"multipart/related; boundary={boundary}"},
            )
            uploaded = resp.json()

        remote_id = str(uploaded["id"])
        remote_size = int(uploaded.get("size", -1))
        remote_md5 = uploaded.get("md5Checksum")
        if remote_size != local_size:
            raise DriveIntegrityError(
                f"Post-upload size mismatch for {local_path.name}: local={local_size}, remote={remote_size}."
            )
        if remote_md5 and remote_md5.lower() != local_md5.lower():
            raise DriveIntegrityError(
                f"Post-upload MD5 mismatch for {local_path.name}: local={local_md5}, remote={remote_md5}."
            )

        if verify_readback:
            verify_tmp = local_path.with_suffix(local_path.suffix + ".verify_tmp")
            try:
                self.download_file_verified(
                    remote_id,
                    verify_tmp,
                    expected_sha256=local_sha,
                    expected_size_bytes=local_size,
                )
            finally:
                verify_tmp.unlink(missing_ok=True)

        return {
            "file_id": remote_id,
            "name": local_path.name,
            "logical_drive_path": logical_drive_path,
            "size_bytes": local_size,
            "sha256": local_sha,
            "verified_readback": verify_readback,
        }

    def acquire_remote_checkpoint_ownership(
        self,
        checkpoint_folder_id: str,
        logical_folder_path: str,
        *,
        product_id: str,
        session_id: str,
        work_dir: Path,
        stale_after_seconds: float = 12.0 * 3600.0,
    ) -> dict[str, Any]:
        """Cross-session persistent checkpoint & ownership lock on Google Drive."""
        self.assert_write_authorized(logical_folder_path)
        lock_name = f"{product_id.lower()}_session_ownership.json"
        existing = self.resolve_unique_child(checkpoint_folder_id, lock_name)
        now_epoch = time.time()

        if existing is not None:
            local_check = work_dir / f".{lock_name}.remote"
            try:
                self.download_file_verified(existing.file_id, local_check)
                state = json.loads(local_check.read_text(encoding="utf-8"))
            finally:
                local_check.unlink(missing_ok=True)

            owner = str(state.get("session_id", ""))
            status = str(state.get("status", ""))
            updated_epoch = float(state.get("updated_epoch", 0.0))
            is_stale = (now_epoch - updated_epoch) > stale_after_seconds
            if status == "IN_PROGRESS" and owner != session_id and not is_stale:
                raise DriveCheckpointOwnershipError(
                    f"Remote checkpoint for {product_id} is owned by active session '{owner}'."
                )

        payload = {
            "product_id": product_id,
            "session_id": session_id,
            "status": "IN_PROGRESS",
            "updated_at_utc": utc_now_iso(),
            "updated_epoch": now_epoch,
        }
        local_lock = work_dir / lock_name
        local_lock.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return self.upload_file_verified(
            local_lock,
            checkpoint_folder_id,
            f"{logical_folder_path}/{lock_name}",
            overwrite_existing=True,
            verify_readback=True,
        )
