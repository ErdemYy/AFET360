"""Real Scientific Artifact Registry & Integrity Verification (INTEGRATION-01R).

Read-only discovery, streaming SHA-256 verification, strict separation between
trusted manifest hashes and newly computed hashes, fail-closed license allowlist,
explicit artifact classification (METADATA, SCIENTIFIC_RESULT, FITTED_PARAMETER,
OBSERVATION, RASTER, GEOMETRY), active vs superseded revision enforcement, and
synthetic vs real separation across all seven hazard modules.

Missing files are explicitly marked ARTIFACT_NOT_FOUND — never fabricated.
Files without an independent manifest SHA-256 are marked DISCOVERED_UNVERIFIED
and NEVER promoted to VERIFIED.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path
import re

STREAM_CHUNK_BYTES = 1024 * 1024  # 1 MiB streaming chunks (keeps peak RSS low)

SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")

# Fail-closed license allowlist: any license_status outside this set is rejected.
ALLOWED_LICENSE_STATUSES: frozenset[str] = frozenset(
    {
        "APPROVED_OPEN",
        "RESEARCH_ONLY",
    }
)

# Fail-closed blocked license_id tokens (case-insensitive substring guard).
BLOCKED_LICENSE_ID_TOKENS: tuple[str, ...] = (
    "PURCHASE_REQUIRED",
    "LICENSE_REVIEW_REQUIRED",
    "PROPRIETARY",
    "RESTRICTED",
    "NO_REDISTRIBUTION",
    "UNVERIFIED",
    "UNKNOWN",
    "BLOCKED",
)

# Explicit scientific artifact classification.
ALLOWED_ARTIFACT_CLASSES: frozenset[str] = frozenset(
    {
        "METADATA",
        "SCIENTIFIC_RESULT",
        "FITTED_PARAMETER",
        "OBSERVATION",
        "RASTER",
        "GEOMETRY",
    }
)


@dataclass(frozen=True)
class ArtifactSpec:
    hazard_module: str
    dataset_id: str
    active_revision: str
    file_path: str
    license_id: str
    license_status: str  # Allowlisted: APPROVED_OPEN | RESEARCH_ONLY (all others fail-closed)
    temporal_coverage: str
    spatial_coverage: str
    method_version: str
    artifact_class: str = "METADATA"
    is_superseded: bool = False
    is_synthetic: bool = False
    expected_sha256: str | None = None
    manifest_source: str | None = None
    target_table: str | None = None
    notes: str = ""


@dataclass(frozen=True)
class VerifiedArtifactRecord:
    hazard_module: str
    dataset_id: str
    active_revision: str
    file_path: str
    artifact_class: str
    exists: bool
    status: str  # VERIFIED | DISCOVERED_UNVERIFIED | ARTIFACT_NOT_FOUND | SHA256_MISMATCH | SUPERSEDED_EXCLUDED | LICENSE_BLOCKED | SYNTHETIC_EXCLUDED | INVALID_ARTIFACT_CLASS
    hash_verification_status: str  # MANIFEST_VERIFIED | DISCOVERED_UNVERIFIED_HASH | HASH_MISMATCH | INVALID_EXPECTED_HASH | NOT_FOUND
    size_bytes: int
    expected_sha256: str | None
    computed_sha256: str | None
    sha256: str | None  # Backward-compatible alias for computed_sha256
    manifest_source: str | None
    license_id: str
    license_status: str
    temporal_coverage: str
    spatial_coverage: str
    method_version: str
    import_readiness: str  # READY | DISCOVERED_NEEDS_HASH_PROOF | METADATA_ONLY | RASTER_REFERENCE_ONLY | QUARANTINE_HASH_MISMATCH | QUARANTINE_SUPERSEDED | QUARANTINE_LICENSE | QUARANTINE_SYNTHETIC | QUARANTINE_INVALID_CLASS | NOT_FOUND
    is_superseded: bool
    is_synthetic: bool
    target_table: str | None
    notes: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def is_valid_sha256_hex(value: str | None) -> bool:
    if value is None:
        return False
    return bool(SHA256_HEX_RE.match(value.strip()))


def is_license_allowed(license_status: str, license_id: str) -> bool:
    """Fail-closed license allowlist check."""
    if license_status not in ALLOWED_LICENSE_STATUSES:
        return False
    cleaned_id = license_id.strip()
    if not cleaned_id:
        return False
    upper_id = cleaned_id.upper()
    return not any(token in upper_id for token in BLOCKED_LICENSE_ID_TOKENS)


def compute_file_sha256(path: Path) -> str:
    """Compute SHA-256 via 1 MiB streaming chunks to stay well below 2 GiB RSS."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(STREAM_CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def verify_artifact(spec: ArtifactSpec) -> VerifiedArtifactRecord:
    path = Path(spec.file_path)
    if not path.is_file():
        return VerifiedArtifactRecord(
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            active_revision=spec.active_revision,
            file_path=spec.file_path,
            artifact_class=spec.artifact_class,
            exists=False,
            status="ARTIFACT_NOT_FOUND",
            hash_verification_status="NOT_FOUND",
            size_bytes=0,
            expected_sha256=spec.expected_sha256,
            computed_sha256=None,
            sha256=None,
            manifest_source=spec.manifest_source,
            license_id=spec.license_id,
            license_status=spec.license_status,
            temporal_coverage=spec.temporal_coverage,
            spatial_coverage=spec.spatial_coverage,
            method_version=spec.method_version,
            import_readiness="NOT_FOUND",
            is_superseded=spec.is_superseded,
            is_synthetic=spec.is_synthetic,
            target_table=spec.target_table,
            notes=spec.notes,
        )

    size_bytes = path.stat().st_size
    computed_sha = compute_file_sha256(path)

    # 1. Separate trusted manifest hash from newly computed file hash.
    expected_clean = spec.expected_sha256.strip().lower() if spec.expected_sha256 else None
    if expected_clean is not None:
        if not is_valid_sha256_hex(expected_clean):
            hash_status = "INVALID_EXPECTED_HASH"
        elif computed_sha.lower() != expected_clean:
            hash_status = "HASH_MISMATCH"
        else:
            hash_status = "MANIFEST_VERIFIED"
    else:
        hash_status = "DISCOVERED_UNVERIFIED_HASH"

    # 2. Fail-closed gate cascade (hash mismatch -> superseded -> license -> synthetic -> class -> hash proof).
    if hash_status in ("HASH_MISMATCH", "INVALID_EXPECTED_HASH"):
        status = "SHA256_MISMATCH"
        readiness = "QUARANTINE_HASH_MISMATCH"
    elif spec.is_superseded:
        status = "SUPERSEDED_EXCLUDED"
        readiness = "QUARANTINE_SUPERSEDED"
    elif not is_license_allowed(spec.license_status, spec.license_id):
        status = "LICENSE_BLOCKED"
        readiness = "QUARANTINE_LICENSE"
    elif spec.is_synthetic:
        status = "SYNTHETIC_EXCLUDED"
        readiness = "QUARANTINE_SYNTHETIC"
    elif spec.artifact_class not in ALLOWED_ARTIFACT_CLASSES:
        status = "INVALID_ARTIFACT_CLASS"
        readiness = "QUARANTINE_INVALID_CLASS"
    elif hash_status != "MANIFEST_VERIFIED":
        # Never mark an artifact without independent expected_sha256 as VERIFIED.
        status = "DISCOVERED_UNVERIFIED"
        readiness = (
            "RASTER_REFERENCE_ONLY"
            if spec.artifact_class == "RASTER"
            else "DISCOVERED_NEEDS_HASH_PROOF"
        )
    else:
        status = "VERIFIED"
        if spec.artifact_class == "RASTER":
            readiness = "RASTER_REFERENCE_ONLY"
        elif spec.target_table:
            readiness = "READY"
        else:
            readiness = "METADATA_ONLY"

    return VerifiedArtifactRecord(
        hazard_module=spec.hazard_module,
        dataset_id=spec.dataset_id,
        active_revision=spec.active_revision,
        file_path=spec.file_path,
        artifact_class=spec.artifact_class,
        exists=True,
        status=status,
        hash_verification_status=hash_status,
        size_bytes=size_bytes,
        expected_sha256=expected_clean,
        computed_sha256=computed_sha,
        sha256=computed_sha,
        manifest_source=spec.manifest_source,
        license_id=spec.license_id,
        license_status=spec.license_status,
        temporal_coverage=spec.temporal_coverage,
        spatial_coverage=spec.spatial_coverage,
        method_version=spec.method_version,
        import_readiness=readiness,
        is_superseded=spec.is_superseded,
        is_synthetic=spec.is_synthetic,
        target_table=spec.target_table,
        notes=spec.notes,
    )


def default_local_artifact_specs(
    base_docs_dir: Path | None = None,
) -> tuple[ArtifactSpec, ...]:
    """Canonical read-only artifact registry across local AFET360 worktrees (7 hazards).

    Only artifacts with an independent manifest SHA-256 carry `expected_sha256`
    and `manifest_source`. Discovered files without an independent manifest hash
    leave `expected_sha256=None` and are reported as DISCOVERED_UNVERIFIED.
    Large rasters (GeoTIFF/COG) and binary grids are classified as RASTER /
    FITTED_PARAMETER / OBSERVATION and are NEVER stored as PostgreSQL BYTEA.
    """
    root = base_docs_dir or Path("C:/Users/Erdem/Documents")
    return (
        # ==================== DROUGHT ====================
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_spi_national_v2",
            active_revision="V2",
            file_path=(
                root
                / "AFET360-Drought-DR2/.local/research/drought/dr2r/drought2r_recomputed_spi_v2_summary.json"
            ).as_posix(),
            license_id="CC-BY-4.0 (ERA5-Land Copernicus CDS)",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-01..2025-12 (ref 1991-2020, eval 2021-2025)",
            spatial_coverage="Türkiye National 0.10 deg grid & 81 provinces",
            method_version="gamma-mle-spi-v2",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="drought.drought_spi_grid_assets",
            notes="Active SPI V2 summary (supersedes dr2 V1 after 00:00 UTC tp repair); never routed to satellite_products",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_spi_national_v2_params_npz",
            active_revision="V2",
            file_path=(
                root
                / "AFET360-Drought-DR2/.local/research/drought/dr2r/drought2r_spi_v2_fitted_params_1991_2020.npz"
            ).as_posix(),
            license_id="CC-BY-4.0 (ERA5-Land Copernicus CDS)",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-01..2020-12 (reference-only freeze)",
            spatial_coverage="Türkiye National 8,258 valid land cells",
            method_version="gamma-mle-spi-v2",
            artifact_class="FITTED_PARAMETER",
            target_table="drought.drought_spi_fit_parameters",
            notes="Binary NPZ fitted Gamma parameters for SPI-1..24",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_spi_national_v1_superseded",
            active_revision="V1",
            file_path=(
                root
                / "AFET360-Drought-DR2/.local/research/drought/dr2/drought2_national_spi_summary.json"
            ).as_posix(),
            license_id="CC-BY-4.0 (ERA5-Land Copernicus CDS)",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-01..2025-12",
            spatial_coverage="Türkiye National 0.10 deg",
            method_version="gamma-mle-spi-v1",
            artifact_class="SCIENTIFIC_RESULT",
            is_superseded=True,
            notes="Superseded by SPI V2; must be quarantined and never imported as active",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_spei_national_v2",
            active_revision="V2",
            file_path=(
                root
                / "AFET360-Drought-DR3/.local/research/drought/dr3/drought3r_national_spei_summary.json"
            ).as_posix(),
            license_id="CC-BY-4.0 (ERA5-Land Copernicus CDS)",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-01..2025-12",
            spatial_coverage="Türkiye National 0.10 deg grid",
            method_version="fao56-pm-loglogistic-spei-v2",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="drought.drought_spei_results",
            notes="Active SPEI V2 (supersedes drought3_national_spei_summary.json)",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_ssmi_national_v2",
            active_revision="V2",
            file_path=(
                root
                / "AFET360-Drought-DR4/.local/research/drought/dr4/drought4r_qa_summary.json"
            ).as_posix(),
            license_id="CC-BY-4.0 (ERA5-Land Copernicus CDS)",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-01..2025-12",
            spatial_coverage="Türkiye National 0.10 deg grid",
            method_version="empirical-normal-ssmi-v2",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="drought.drought_soil_moisture_monthly",
            notes="Active SSMI V2 QA summary",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_dr5_modis_vegetation_summary",
            active_revision="DR5R-V1",
            file_path=(
                root
                / "AFET360-Drought-DR5/.local/research/drought/dr5/drought5_summary.json"
            ).as_posix(),
            license_id="NASA MODIS C6.1 / ESA WorldCover CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="2001-2025 (MOD13A1 + MOD11A2)",
            spatial_coverage="Konya, Çukurova, Harran agricultural basins",
            method_version="dr5-modis-vci-tci-v1",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="drought.drought_satellite_products",
            notes="Authentic MODIS C6.1 Terra satellite vegetation stress product summary",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_sri_national_v3",
            active_revision="V3",
            file_path=(
                root
                / "AFET360-Drought-DR6/.local/research/drought/dr6/drought6r_summary.json"
            ).as_posix(),
            license_id="CC-BY-4.0 (ERA5-Land / GloFAS)",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-01..2025-12",
            spatial_coverage="Türkiye National research basins",
            method_version="sri-v3-hydrological",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="drought.drought_sri_results",
            notes="Active SRI V3 (supersedes drought6_summary.json)",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_compound_v2",
            active_revision="V2",
            file_path=(
                root
                / "AFET360-Drought-DR7/.local/research/drought/dr7/drought7r_summary.json"
            ).as_posix(),
            license_id="CC-BY-4.0 (ERA5-Land Copernicus CDS)",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-01..2025-12",
            spatial_coverage="Türkiye National 0.10 deg",
            method_version="compound-flash-drought-v2",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="drought.drought_compound_state_series",
            notes="Active Compound Drought V2 (supersedes drought7_summary.json)",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_dr8_historical_agri_ledger",
            active_revision="DR8R-V1",
            file_path=(
                root
                / "AFET360-Drought-DR8/.local/research/drought/dr8/dr8_acquisition_ledger.json"
            ).as_posix(),
            license_id="World Bank WDI CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-2025",
            spatial_coverage="Türkiye National (TUR)",
            method_version="dr8r-agri-impact-v1",
            artifact_class="OBSERVATION",
            target_table="drought.drought_agricultural_statistics",
            notes="World Bank WDI Türkiye cereal yield, production, and harvested area series",
        ),
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="drought_dr10_audit_summary",
            active_revision="DR10-V1",
            file_path=(
                root
                / "AFET360-Drought-DR10/.local/research/drought/dr10/drought10_audit_summary.json"
            ).as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-2025",
            spatial_coverage="Türkiye National",
            method_version="dr10-audit-v1",
            artifact_class="METADATA",
            notes="DR-10 final backend audit summary",
        ),
        # ==================== AVALANCHE ====================
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av1r_terrain_summary",
            active_revision="av1r.v2",
            file_path=(
                root
                / "AFET360-Avalanche-AV1/.local/research/avalanche/av1/av1r_terrain_summary.json"
            ).as_posix(),
            license_id="COPERNICUS_OPEN_DATA",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static DEM (2011-2015 TanDEM-X)",
            spatial_coverage="Türkiye National DEM + Eastern Anatolia Pilot AOI",
            method_version="horn-30m-av1r",
            artifact_class="SCIENTIFIC_RESULT",
            expected_sha256="d57cce1de4cbaeb2fc53e7fcd9e59bb58aadb33d01e4ec982bc0429d401eeb9e",
            manifest_source="scripts/avalanche_av9_artifact_importer.py::ACTIVE_ARTIFACT_MANIFEST",
            target_table="avalanche.avalanche_coverage_assessments",
            notes="Active AV-1R terrain & coverage summary",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av2r_historical_inventory",
            active_revision="av2r.v2",
            file_path=(
                root
                / "AFET360-Avalanche-AV2/.local/research/avalanche/av2/av2_inventory_summary.json"
            ).as_posix(),
            license_id="CC-BY-3.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1850s-2009 (11 canonical events, 13 source records)",
            spatial_coverage="Türkiye Alpine Research Provinces",
            method_version="av2r.v2",
            artifact_class="OBSERVATION",
            expected_sha256="4ffa7a3e4b7e51296e5b6a693ce47374d715ea2495a42b89c4b38db6cd5b7ef2",
            manifest_source="scripts/avalanche_av9_artifact_importer.py::ACTIVE_ARTIFACT_MANIFEST",
            target_table="avalanche.avalanche_historical_events",
            notes="Active AV-2R canonical historical avalanche inventory",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av3r_snow_observations",
            active_revision="av3r.v2",
            file_path=(
                root
                / "AFET360-Avalanche-AV3/.local/research/avalanche/av3/av3r_snow_summary.json"
            ).as_posix(),
            license_id="ECMWF_CC_BY_4_0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1989-2025 ERA5-Land + 36 MODIS/S2 scenes",
            spatial_coverage="6 mountain pilot AOIs + 81 province adequacy",
            method_version="av3r.v2",
            artifact_class="OBSERVATION",
            expected_sha256="f8e2eb3e9886158665b4dff4f322abf6448fe51adf196815690c0e9c23e577cf",
            manifest_source="scripts/avalanche_av9_artifact_importer.py::ACTIVE_ARTIFACT_MANIFEST",
            notes="Active AV-3R snow observations & adequacy summary",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av4r_pra_susceptibility",
            active_revision="av4r.v2",
            file_path=(
                root
                / "AFET360-Avalanche-AV4/.local/research/avalanche/av4/av4r_pra_susceptibility_summary.json"
            ).as_posix(),
            license_id="COPERNICUS_OPEN_DATA",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static DEM + Snow Envelope",
            spatial_coverage="6 mountain pilot AOIs (643 PRA polygons)",
            method_version="av4r.v2",
            artifact_class="SCIENTIFIC_RESULT",
            expected_sha256="5dbc896b8795f212e9a393f8a85a799a218a1e7290490cf4ff048f7a8cd0201d",
            manifest_source="scripts/avalanche_av9_artifact_importer.py::ACTIVE_ARTIFACT_MANIFEST",
            notes="Active AV-4R PRA susceptibility summary",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av6r_v2_runout_summary",
            active_revision="av6r.v2",
            file_path=(
                root
                / "AFET360-Avalanche-AV6/.local/research/avalanche/av6/v2/av6r_v2_runout_modeling_summary.json"
            ).as_posix(),
            license_id="COPERNICUS_OPEN_DATA",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static pilot runout profiles",
            spatial_coverage="6 mountain pilot AOIs (NOT national)",
            method_version="alpha-beta-voellmy-v2",
            artifact_class="SCIENTIFIC_RESULT",
            expected_sha256="5a5139572ce80c7fb6090c0cdfce77a086c5c31e692790adb89bb4909baca89c",
            manifest_source="scripts/avalanche_av9_artifact_importer.py::ACTIVE_ARTIFACT_MANIFEST",
            notes="Active AV-6R V2 runout modeling summary (supersedes av6 V1)",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av7r_v2_exposure_summary",
            active_revision="av7r.v2",
            file_path=(
                root
                / "AFET360-Avalanche-AV7/.local/research/avalanche/av7/v2/av7r_v2_exposure_research_summary.json"
            ).as_posix(),
            license_id="ODbL-1.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static pilot exposure overlay",
            spatial_coverage="6 mountain pilot AOIs (NOT national)",
            method_version="av7r-v2-exposure",
            artifact_class="SCIENTIFIC_RESULT",
            expected_sha256="3c68c4e642fdd5378aaf0e9420a7966410bb2e93b288e9fb507a125c76693bdf",
            manifest_source="scripts/avalanche_av9_artifact_importer.py::ACTIVE_ARTIFACT_MANIFEST",
            target_table="avalanche.avalanche_exposure_provincial_summaries",
            notes="Active AV-7R V2 exposure summary (supersedes av7 V1)",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av8r_v2_model_verification",
            active_revision="av8r.v2",
            file_path=(
                root
                / "AFET360-Avalanche-AV8/.local/research/avalanche/av8/v2/av8r_v2_model_verification_summary.json"
            ).as_posix(),
            license_id="OPEN_PUBLIC_DOMAIN",
            license_status="APPROVED_OPEN",
            temporal_coverage="Retrospective verification audit",
            spatial_coverage="6 mountain pilot AOIs",
            method_version="av8r.v2",
            artifact_class="SCIENTIFIC_RESULT",
            expected_sha256="ac9289d9f6dc6f9a3d35bfcde22b20f2e69f51f0cba41a35ba74d06d9874eabf",
            manifest_source="scripts/avalanche_av9_artifact_importer.py::ACTIVE_ARTIFACT_MANIFEST",
            target_table="avalanche.avalanche_model_readiness_matrix",
            notes="Active AV-8R V2 model verification & readiness matrix",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av1_terrain_v1_superseded",
            active_revision="AV1-V1",
            file_path=(
                root
                / "AFET360-Avalanche-AV1/.local/research/avalanche/av1/av1_terrain_summary.json"
            ).as_posix(),
            license_id="COPERNICUS_OPEN_DATA",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static",
            spatial_coverage="Pilot AOI",
            method_version="horn-30m-av1",
            artifact_class="SCIENTIFIC_RESULT",
            is_superseded=True,
            notes="Superseded by av1r_terrain_summary.json",
        ),
        # ==================== TSUNAMI ====================
        ArtifactSpec(
            hazard_module="tsunami",
            dataset_id="tsunami_ts1r_hardening_summary",
            active_revision="TS1R-V1",
            file_path=(
                root
                / "AFET360-Tsunami-TS1/.local/research/tsunami/ts1/artifacts/ts1r_hardening_summary.json"
            ).as_posix(),
            license_id="GEBCO Open / EMODnet CC-BY-4.0 / Copernicus DEM",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static bathymetry & topography",
            spatial_coverage="Türkiye 28 coastal provinces (4 seas)",
            method_version="ts1r-bathymetry-v1",
            artifact_class="METADATA",
            target_table="tsunami.tsunami_coastal_units",
            notes="Active TS-1R coastal bathymetry & vertical datum manifest",
        ),
        ArtifactSpec(
            hazard_module="tsunami",
            dataset_id="tsunami_ts2_sea_level_stations",
            active_revision="TS2-V1",
            file_path=(
                root
                / "AFET360-Tsunami-TS2/.local/research/tsunami/ts2/artifacts/ts2_sea_level_stations.json"
            ).as_posix(),
            license_id="IOC UNESCO SLSMF Open Research",
            license_status="APPROVED_OPEN",
            temporal_coverage="Historical & active tide gauge metadata",
            spatial_coverage="Eastern Mediterranean, Aegean, Marmara, Black Sea",
            method_version="ioc-slsmf-v1",
            artifact_class="OBSERVATION",
            target_table="tsunami.tsunami_sea_level_stations",
            notes="Verified IOC/PSMSL sea-level tide-gauge station catalog",
        ),
        ArtifactSpec(
            hazard_module="tsunami",
            dataset_id="tsunami_ts3_fault_scenarios",
            active_revision="TS3-V1",
            file_path=(
                root
                / "AFET360-Tsunami-TS3/.local/research/tsunami/ts3/artifacts/ts3_fault_scenarios.json"
            ).as_posix(),
            license_id="Open Research (Okada/Tanioka-Satake/Kajiura)",
            license_status="APPROVED_OPEN",
            temporal_coverage="Deterministic scenario catalog",
            spatial_coverage="Aegean / Eastern Med / Marmara / Black Sea faults",
            method_version="okada-1985-kajiura-1963",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="tsunami.tsunami_fault_scenarios",
            notes="Deterministic coseismic tsunami source scenarios",
        ),
        ArtifactSpec(
            hazard_module="tsunami",
            dataset_id="tsunami_ts4_pilot_propagation_runs",
            active_revision="TS4-V1",
            file_path=(
                root
                / "AFET360-Tsunami-TS4/.local/research/tsunami/ts4/artifacts/ts4_pilot_propagation_runs.json"
            ).as_posix(),
            license_id="Open Research (2D LSWE)",
            license_status="APPROVED_OPEN",
            temporal_coverage="Pilot numerical runs",
            spatial_coverage="Pilot coastal propagation domains",
            method_version="2d-lswe-pilot-v1",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="tsunami.tsunami_propagation_runs",
            notes="2D LSWE pilot wave propagation & travel-time outputs",
        ),
        # ==================== METEOROLOGY ====================
        ArtifactSpec(
            hazard_module="meteorology",
            dataset_id="meteorology_met1_pilot_summary",
            active_revision="MET1-V1",
            file_path=(
                root
                / "AFET360-Meteorology-MET1/.local/research/meteorology/processed/met1_pilot_summary.json"
            ).as_posix(),
            license_id="NOAA GHCN-Daily Public Domain / Open-Meteo CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="2024 pilot + GHCN station metadata",
            spatial_coverage="Türkiye National stations & ERA5 native points",
            method_version="met1-v1",
            artifact_class="METADATA",
            target_table="meteorology.meteorology_stations",
            notes="Station metadata & ERA5 pilot summary",
        ),
        ArtifactSpec(
            hazard_module="meteorology",
            dataset_id="meteorology_met3r_ghcn_qa_audit",
            active_revision="MET3R-V1",
            file_path=(
                root
                / "AFET360-Meteorology-MET3/.local/research/meteorology/met3/ghcn/met3r_scientific_qa_audit.json"
            ).as_posix(),
            license_id="NOAA GHCN-Daily Public Domain",
            license_status="APPROVED_OPEN",
            temporal_coverage="1961-2025 climatology",
            spatial_coverage="Türkiye 59 GHCN-Daily stations",
            method_version="met3r-etccdi-v1",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="meteorology.meteorology_station_climatology",
            notes="Verified ETCCDI climatology & QA audit",
        ),
        ArtifactSpec(
            hazard_module="meteorology",
            dataset_id="meteorology_met8_nwp_ensemble_pilot",
            active_revision="MET8-V1",
            file_path=(
                root
                / "AFET360-Meteorology-MET8/.local/research/meteorology/met8/met8_smoke_manifest.json"
            ).as_posix(),
            license_id="NOAA GFS/GEFS Public Domain",
            license_status="RESEARCH_ONLY",
            temporal_coverage="Pilot NWP/ensemble runs (as_of_eligible=false)",
            spatial_coverage="Türkiye pilot coordinates",
            method_version="met8-nwp-pilot-v1",
            artifact_class="METADATA",
            notes="NWP/ensemble smoke manifest (strictly as_of_eligible=false)",
        ),
        ArtifactSpec(
            hazard_module="meteorology",
            dataset_id="meteorology_met9_verification_manifest",
            active_revision="MET9-V1",
            file_path=(
                root
                / "AFET360-Meteorology-MET9/.local/research/meteorology/met9/met9_verification_manifest.json"
            ).as_posix(),
            license_id="Open Research",
            license_status="APPROVED_OPEN",
            temporal_coverage="2023-2024 GFS/GEFS verification pilot",
            spatial_coverage="Türkiye National",
            method_version="met9-verif-v1",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="meteorology.meteorology_verification_studies",
            notes="MET-9 verification & calibration readiness manifest",
        ),
        # ==================== FLOOD ====================
        ArtifactSpec(
            hazard_module="flood",
            dataset_id="flood_fl1_national_geography_summary",
            active_revision="FL1-V1",
            file_path=(
                root / "AFET360-Flood/.local/research/flood/fl1/fl1_summary.json"
            ).as_posix(),
            license_id="HydroSHEDS / Copernicus DEM / OSM ODbL",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static national basins & pilot DEM",
            spatial_coverage="Türkiye 81 provinces & HydroBASINS L6/L8",
            method_version="fl1-hand-twi-v1",
            artifact_class="METADATA",
            target_table="flood.flood_basins",
            notes="Flood FL-1 geography & DEM summary",
        ),
        ArtifactSpec(
            hazard_module="flood",
            dataset_id="flood_fl1_hydrobasins_l6_index",
            active_revision="FL1-V1",
            file_path=(
                root
                / "AFET360-Flood/.local/research/flood/fl1/hydrobasins_l6_index.json"
            ).as_posix(),
            license_id="HydroSHEDS Open Academic/Research",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static HydroBASINS EU Level 6",
            spatial_coverage="Türkiye intersecting HydroBASINS L6",
            method_version="fl1-hydrobasins-l6-v1",
            artifact_class="GEOMETRY",
            target_table="flood.flood_basins",
            notes="HydroBASINS EU L6 basin index & metadata",
        ),
        ArtifactSpec(
            hazard_module="flood",
            dataset_id="flood_fl2_cems_emdat_catalog",
            active_revision="FL2B-V1",
            file_path=(
                root
                / "AFET360-Flood-FL2/.local/research/flood/fl2/processed/fl2b_real_turkey_events.json"
            ).as_posix(),
            license_id="CEMS Rapid Mapping CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="Historical flood events (Türkiye)",
            spatial_coverage="Türkiye National",
            method_version="fl2b-canonical-v1",
            artifact_class="OBSERVATION",
            target_table="flood.flood_historical_events",
            notes="Real Türkiye flood catalog (DFO excluded per license gate)",
        ),
        ArtifactSpec(
            hazard_module="flood",
            dataset_id="flood_fl2_dfo_global_quarantined",
            active_revision="DFO-2026",
            file_path=(
                root
                / "AFET360-Flood-FL2/.local/research/flood/fl2/acquisitions/dfo_global_flood_records_2026/Global_Flood_Records.csv"
            ).as_posix(),
            license_id="DFO LICENSE_REVIEW_REQUIRED",
            license_status="BLOCKED",
            temporal_coverage="1985-2026",
            spatial_coverage="Global",
            method_version="dfo-raw",
            artifact_class="OBSERVATION",
            notes="Explicitly quarantined until DFO redistribution license is approved",
        ),
        # ==================== LANDSLIDE ====================
        ArtifactSpec(
            hazard_module="landslide",
            dataset_id="landslide_ls3_rize_pipeline_manifest",
            active_revision="LS3-RIZE-V1",
            file_path=(
                root
                / "AFET360/.local/landslide/terrain/manifests/rize_pilot_pipeline_manifest.json"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 Open License",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static 30 m terrain (Rize / Eastern Black Sea pilot)",
            spatial_coverage="Rize / Eastern Black Sea pilot AOI",
            method_version="ls3-rize-slope-unit-v1",
            artifact_class="METADATA",
            target_table="landslide.landslide_terrain_assets",
            notes="Real discovered LS-3 terrain pipeline manifest in AFET360/.local/landslide/terrain/",
        ),
        ArtifactSpec(
            hazard_module="landslide",
            dataset_id="landslide_ls3_rize_footprint_enrichment",
            active_revision="LS3-RIZE-V1",
            file_path=(
                root
                / "AFET360/.local/landslide/terrain/processed/rize_ebs_pilot_v1/rize_pilot_footprint_enrichment_v1.json"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 / Zenodo CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static terrain enrichment of EBS landslide footprints",
            spatial_coverage="Eastern Black Sea pilot AOI",
            method_version="ls3-enrichment-v1",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="landslide.landslide_events",
            notes="Real Rize/EBS landslide footprint terrain enrichment dataset",
        ),
        ArtifactSpec(
            hazard_module="landslide",
            dataset_id="landslide_ls3_rize_slope_units_geojson",
            active_revision="LS3-RIZE-V1",
            file_path=(
                root
                / "AFET360/.local/landslide/terrain/processed/rize_ebs_pilot_v1/rize_pilot_slope_units_v1.geojson"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 Open License",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static slope units",
            spatial_coverage="Rize Eastern Black Sea pilot AOI",
            method_version="ls3-slope-unit-v1",
            artifact_class="GEOMETRY",
            target_table="landslide.landslide_slope_units",
            notes="Real slope unit GeoJSON polygons (28.36 MB)",
        ),
        ArtifactSpec(
            hazard_module="landslide",
            dataset_id="landslide_ls4_meteorological_triggers_manifest",
            active_revision="LS4-V1",
            file_path=(
                root
                / "AFET360/.local/landslide/triggers/manifests/ls4_meteorological_manifest.json"
            ).as_posix(),
            license_id="Open-Meteo CC-BY-4.0 / ERA5-Land",
            license_status="APPROVED_OPEN",
            temporal_coverage="2015-2020 (5 historical EBS rainfall landslide events)",
            spatial_coverage="Eastern Black Sea (Hopa, Beşikdüzü, Perşembe, Kaptanpaşa, Doğankent)",
            method_version="ls4-trigger-v1",
            artifact_class="OBSERVATION",
            target_table="landslide.landslide_rainfall_episodes",
            notes="Real LS-4 rainfall trigger archive manifest",
        ),
        ArtifactSpec(
            hazard_module="landslide",
            dataset_id="landslide_ls3_terrain_summary",
            active_revision="LS3R-V1",
            file_path=(
                root
                / "AFET360-Landslide-LS3/.local/research/landslide/ls3/ls3r_terrain_summary.json"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 Open License",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static 30 m terrain (Eastern Black Sea pilot)",
            spatial_coverage="Eastern Black Sea pilot AOI",
            method_version="ls3r-slope-unit-v1",
            artifact_class="METADATA",
            notes="Legacy pointer from INTEGRATION-01; not present on disk (replaced by discovered AFET360/.local/landslide/ artifacts; never fabricated)",
        ),
        # ==================== EARTHQUAKE (FROZEN PR #7) ====================
        ArtifactSpec(
            hazard_module="earthquake",
            dataset_id="earthquake_eshm20_numerical_bundle",
            active_revision="ESHM20-v2021",
            file_path=(
                root
                / "AFET360-Earthquake/.local/research/earthquake/hazard/eshm20-v2021/eshm20_numerical_bundle.json"
            ).as_posix(),
            license_id="EFEHR ESHM20 CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="ESHM20 static probabilistic hazard model (v2021)",
            spatial_coverage="Aegean & Muğla Offshore + Türkiye Reference Sites",
            method_version="eshm20-numerical-v1",
            artifact_class="SCIENTIFIC_RESULT",
            target_table="science.earthquake_hazard_research_records",
            notes="Real discovered ESHM20 numerical bundle (2.79 MB) in AFET360-Earthquake",
        ),
        ArtifactSpec(
            hazard_module="earthquake",
            dataset_id="earthquake_gem_gaf_active_faults",
            active_revision="GEM-GAF-V1",
            file_path=(
                root
                / "AFET360-Earthquake/.local/research/earthquake/faults/gem-gaf-v1/gem_active_faults_harmonized.geojson"
            ).as_posix(),
            license_id="GEM Global Active Faults CC-BY-SA-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static active fault geometry",
            spatial_coverage="Aegean / Türkiye region (215 fault segments)",
            method_version="gem-gaf-v1",
            artifact_class="GEOMETRY",
            target_table="science.earthquake_fault_segments",
            notes="Real GEM GAF-DB harmonized active faults GeoJSON (10.62 MB)",
        ),
        ArtifactSpec(
            hazard_module="earthquake",
            dataset_id="earthquake_eq2_aegean_provider_records",
            active_revision="eq2-aegean-v1",
            file_path=(
                root
                / "AFET360-Earthquake/.local/research/earthquake/eq2-aegean-v1/provider_records.ndjson"
            ).as_posix(),
            license_id="USGS Public Domain / EMSC / KOERI Research",
            license_status="APPROVED_OPEN",
            temporal_coverage="Aegean historical catalog snapshot",
            spatial_coverage="Aegean & Western Türkiye",
            method_version="eq2-catalog-v1",
            artifact_class="OBSERVATION",
            target_table="science.earthquake_provider_records",
            notes="Real provider earthquake catalog NDJSON (24.74 MB)",
        ),
        ArtifactSpec(
            hazard_module="earthquake",
            dataset_id="earthquake_eshm20_pga_475yr_aegean_cog",
            active_revision="ESHM20-v2021",
            file_path=(
                root
                / "AFET360-Earthquake/.local/research/earthquake/hazard/eshm20-v2021/cogs/eshm20_pga_475yr_rock800_mean__aegean.cog.tif"
            ).as_posix(),
            license_id="EFEHR ESHM20 CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="ESHM20 475-yr return period PGA",
            spatial_coverage="Aegean COG raster (reference only; never BYTEA)",
            method_version="eshm20-cog-v1",
            artifact_class="RASTER",
            notes="COG raster reference only — never imported into PostgreSQL BYTEA",
        ),
    )
