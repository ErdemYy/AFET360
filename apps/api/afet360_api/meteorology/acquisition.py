"""MET-1 Deterministic, Bounded Streaming Acquisition Runner (NOAA GHCN-Daily,
NOAA ISD Global Hourly, and Limited Open-Meteo ERA5 Comparison Pilot).

Enforces strict transfer budgets (<=150 MiB total; <=50 MiB metadata; <=35 MiB GHCN;
<=45 MiB ISD; <=20 MiB ERA5), TLS verification ALWAYS ON, SHA-256 manifests, and
explicit upstream checksum parity reporting (missing upstream checksum != PASS).
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import time
import urllib.error
import urllib.request

from pydantic import FiniteFloat, StrictInt

from afet360_api.science.common import Contract, Reference, Text

MIB = 1024 * 1024


class AcquisitionReceipt(Contract):
    provider: Text
    dataset: Text
    version: Text
    asset_url: Reference
    expected_size_bytes: StrictInt | None
    actual_size_bytes: StrictInt
    provider_checksum: Text | None
    upstream_parity_verified: bool
    local_sha256: Text
    http_status: StrictInt | None
    retrieved_at_utc: Text
    license_evidence: Text
    parsing_outcome: Text
    normalization_version: Text = "met1.norm.v1"
    elapsed_ms: FiniteFloat


@dataclass
class TransferBudgetTracker:
    max_total_bytes: int = 150 * MIB
    sub_budgets: dict[str, int] = field(
        default_factory=lambda: {
            "metadata": 50 * MIB,
            "ghcn": 35 * MIB,
            "isd": 45 * MIB,
            "era5": 20 * MIB,
        }
    )
    used_by_category: dict[str, int] = field(
        default_factory=lambda: {"metadata": 0, "ghcn": 0, "isd": 0, "era5": 0}
    )
    receipts: list[AcquisitionReceipt] = field(default_factory=list)

    @property
    def total_used_bytes(self) -> int:
        return sum(self.used_by_category.values())

    def check_budget(self, category: str, additional_bytes: int) -> None:
        if self.total_used_bytes + additional_bytes > self.max_total_bytes:
            raise RuntimeError(
                f"Total MET-1 transfer budget exceeded: "
                f"{self.total_used_bytes + additional_bytes} > {self.max_total_bytes}"
            )
        cat_cap = self.sub_budgets[category]
        if self.used_by_category[category] + additional_bytes > cat_cap:
            raise RuntimeError(
                f"Sub-budget '{category}' exceeded: "
                f"{self.used_by_category[category] + additional_bytes} > {cat_cap}"
            )

    def stream_download(
        self,
        *,
        category: str,
        provider: str,
        dataset: str,
        version: str,
        url: str,
        dest_path: Path,
        license_evidence: str,
        timeout_seconds: int = 30,
        chunk_size: int = 65536,
    ) -> AcquisitionReceipt:
        """Bounded streaming HTTPS download (TLS verification strictly enabled)."""
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.monotonic()
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "AFET360-MET1-ScientificAcquisition/1.0"},
        )
        hasher = sha256()
        written = 0
        tmp_path = dest_path.with_suffix(dest_path.suffix + ".tmp")
        expected_size: int | None = None
        provider_etag: str | None = None
        http_status: int | None = None

        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                http_status = resp.status
                cl = resp.headers.get("Content-Length")
                if cl and cl.isdigit():
                    expected_size = int(cl)
                    self.check_budget(category, expected_size)
                provider_etag = resp.headers.get("ETag")
                with tmp_path.open("wb") as out:
                    while True:
                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break
                        written += len(chunk)
                        self.check_budget(category, len(chunk))
                        self.used_by_category[category] += len(chunk)
                        hasher.update(chunk)
                        out.write(chunk)
            tmp_path.replace(dest_path)
            outcome = "DOWNLOADED_VERIFIED"
        except Exception as exc:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            if isinstance(exc, urllib.error.HTTPError):
                http_status = exc.code
            outcome = f"ERROR_{type(exc).__name__}"
            receipt = AcquisitionReceipt(
                provider=provider,
                dataset=dataset,
                version=version,
                asset_url=url,
                expected_size_bytes=expected_size,
                actual_size_bytes=written,
                provider_checksum=provider_etag,
                upstream_parity_verified=False,
                local_sha256=hasher.hexdigest(),
                http_status=http_status,
                retrieved_at_utc=datetime.now(UTC).isoformat(),
                license_evidence=license_evidence,
                parsing_outcome=outcome,
                elapsed_ms=round((time.monotonic() - t0) * 1000.0, 1),
            )
            self.receipts.append(receipt)
            return receipt

        # Note: S3 ETag is MD5 (not SHA-256) and may be multipart; absent SHA-256 != parity PASS
        receipt = AcquisitionReceipt(
            provider=provider,
            dataset=dataset,
            version=version,
            asset_url=url,
            expected_size_bytes=expected_size,
            actual_size_bytes=written,
            provider_checksum=provider_etag,
            upstream_parity_verified=False,
            local_sha256=hasher.hexdigest(),
            http_status=http_status,
            retrieved_at_utc=datetime.now(UTC).isoformat(),
            license_evidence=license_evidence,
            parsing_outcome=outcome,
            elapsed_ms=round((time.monotonic() - t0) * 1000.0, 1),
        )
        self.receipts.append(receipt)
        return receipt

    def write_manifest(self, manifest_path: Path) -> None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "max_total_bytes": self.max_total_bytes,
            "total_used_bytes": self.total_used_bytes,
            "used_by_category": self.used_by_category,
            "receipt_count": len(self.receipts),
            "receipts": [r.model_dump(mode="json") for r in self.receipts],
        }
        tmp = manifest_path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        tmp.replace(manifest_path)
