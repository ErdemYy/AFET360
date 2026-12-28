"""Real Scientific Artifact Registry & Integrity Verification (INTEGRATION-01).

Read-only discovery, streaming SHA-256 verification, active vs superseded revision
enforcement, and synthetic vs real separation across all seven hazard modules.
Missing files are explicitly marked ARTIFACT_NOT_FOUND — never fabricated.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path

STREAM_CHUNK_BYTES = 1024 * 1024  # 1 MiB streaming chunks (keeps peak RSS low)


@dataclass(frozen=True)
class ArtifactSpec:
    hazard_module: str
    dataset_id: str
    active_revision: str
    file_path: str
    license_id: str
    license_status: str  # APPROVED_OPEN | RESEARCH_ONLY | BLOCKED | UNVERIFIED
    temporal_coverage: str
    spatial_coverage: str
    method_version: str
    is_superseded: bool = False
    is_synthetic: bool = False
    expected_sha256: str | None = None
    target_table: str | None = None
    notes: str = ""


@dataclass(frozen=True)
class VerifiedArtifactRecord:
    hazard_module: str
    dataset_id: str
    active_revision: str
    file_path: str
    exists: bool
    status: str  # VERIFIED | ARTIFACT_NOT_FOUND | SHA256_MISMATCH | SUPERSEDED_EXCLUDED | LICENSE_BLOCKED
    size_bytes: int
    sha256: str | None
    license_id: str
    license_status: str
    temporal_coverage: str
    spatial_coverage: str
    method_version: str
    import_readiness: str  # READY | QUARANTINE_SUPERSEDED | QUARANTINE_LICENSE | NOT_FOUND | METADATA_ONLY
    is_superseded: bool
    is_synthetic: bool
    target_table: str | None
    notes: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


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
            exists=False,
            status="ARTIFACT_NOT_FOUND",
            size_bytes=0,
            sha256=None,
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
    actual_sha = compute_file_sha256(path)

    if spec.expected_sha256 and actual_sha.lower() != spec.expected_sha256.lower():
        status = "SHA256_MISMATCH"
        readiness = "QUARANTINE_HASH_MISMATCH"
    elif spec.is_superseded:
        status = "SUPERSEDED_EXCLUDED"
        readiness = "QUARANTINE_SUPERSEDED"
    elif spec.license_status in ("BLOCKED", "UNVERIFIED"):
        status = "LICENSE_BLOCKED"
        readiness = "QUARANTINE_LICENSE"
    elif spec.is_synthetic:
        status = "SYNTHETIC_EXCLUDED"
        readiness = "QUARANTINE_SYNTHETIC"
    else:
        status = "VERIFIED"
        readiness = "READY" if spec.target_table else "METADATA_ONLY"

    return VerifiedArtifactRecord(
        hazard_module=spec.hazard_module,
        dataset_id=spec.dataset_id,
        active_revision=spec.active_revision,
        file_path=spec.file_path,
        exists=True,
        status=status,
        size_bytes=size_bytes,
        sha256=actual_sha,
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
    """Canonical read-only artifact pointers across local AFET360 worktrees."""
    root = base_docs_dir or Path("C:/Users/Erdem/Documents")
    return (
        # --- DROUGHT (Active V2 / V3 revisions + explicit superseded V1 checks) ---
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
            target_table="drought.drought_spi_fit_parameters",
            notes="Active SPI V2 (supersedes dr2 V1 after 00:00 UTC tp repair)",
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
            target_table="drought.drought_soil_moisture_monthly",
            notes="Active SSMI V2 QA summary",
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
            target_table="drought.drought_compound_state_series",
            notes="Active Compound Drought V2 (supersedes drought7_summary.json)",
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
            notes="DR-10 final backend audit summary",
        ),
        # --- AVALANCHE ---
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av1r_terrain_summary",
            active_revision="AV1R-V1",
            file_path=(
                root
                / "AFET360-Avalanche-AV1/.local/research/avalanche/av1/av1r_terrain_summary.json"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 Open License",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static DEM (2011-2015 TanDEM-X)",
            spatial_coverage="Türkiye National DEM + Eastern Anatolia Pilot AOI",
            method_version="horn-30m-av1r",
            target_table="avalanche.avalanche_coverage_assessments",
            notes="Active AV-1R terrain & coverage summary",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av1r_province_tile_crosswalk",
            active_revision="AV1R-V1",
            file_path=(
                root
                / "AFET360-Avalanche-AV1/.local/research/avalanche/av1/av1r_province_tile_crosswalk.json"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 / OSM ODbL",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static",
            spatial_coverage="81 Provinces -> DEM tiles",
            method_version="conservative-crosswalk-v1",
            notes="Active province-to-DEM-tile crosswalk",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av6r_v2_runout_summary",
            active_revision="AV6R-V2",
            file_path=(
                root
                / "AFET360-Avalanche-AV6/.local/research/avalanche/av6/v2/av6r_v2_runout_modeling_summary.json"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 Open Research",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static pilot runout profiles",
            spatial_coverage="6 mountain pilot AOIs (NOT national)",
            method_version="alpha-beta-voellmy-v2",
            notes="Active AV-6R V2 runout modeling summary (supersedes av6 V1)",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av7r_v2_exposure_summary",
            active_revision="AV7R-V2",
            file_path=(
                root
                / "AFET360-Avalanche-AV7/.local/research/avalanche/av7/v2/av7r_v2_exposure_research_summary.json"
            ).as_posix(),
            license_id="OSM ODbL / WorldPop CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static pilot exposure overlay",
            spatial_coverage="6 mountain pilot AOIs (NOT national)",
            method_version="av7r-v2-exposure",
            notes="Active AV-7R V2 exposure summary (supersedes av7 V1)",
        ),
        ArtifactSpec(
            hazard_module="avalanche",
            dataset_id="avalanche_av1_terrain_v1_superseded",
            active_revision="AV1-V1",
            file_path=(
                root
                / "AFET360-Avalanche-AV1/.local/research/avalanche/av1/av1_terrain_summary.json"
            ).as_posix(),
            license_id="Copernicus DEM GLO-30 Open License",
            license_status="APPROVED_OPEN",
            temporal_coverage="Static",
            spatial_coverage="Pilot AOI",
            method_version="horn-30m-av1",
            is_superseded=True,
            notes="Superseded by av1r_terrain_summary.json",
        ),
        # --- TSUNAMI ---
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
            target_table="tsunami.tsunami_sea_level_stations",
            notes="Verified IOC sea-level tide-gauge station catalog",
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
            target_table="tsunami.tsunami_propagation_runs",
            notes="2D LSWE pilot wave propagation & travel-time outputs",
        ),
        # --- METEOROLOGY ---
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
            spatial_coverage="Türkiye GHCN-Daily stations",
            method_version="met3r-etccdi-v1",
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
            license_id="Open-Meteo CC-BY-4.0 (Non-commercial research)",
            license_status="RESEARCH_ONLY",
            temporal_coverage="Pilot NWP/ensemble runs (as_of_eligible=false)",
            spatial_coverage="Türkiye pilot coordinates",
            method_version="met8-nwp-pilot-v1",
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
            temporal_coverage="Verification pilot",
            spatial_coverage="Türkiye National",
            method_version="met9-verif-v1",
            notes="MET-9 verification & calibration readiness manifest",
        ),
        # --- FLOOD ---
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
            spatial_coverage="Türkiye 81 provinces & 25 river basins",
            method_version="fl1-hand-twi-v1",
            notes="Flood FL-1 geography & DEM summary",
        ),
        ArtifactSpec(
            hazard_module="flood",
            dataset_id="flood_fl2_cems_emdat_catalog",
            active_revision="FL2B-V1",
            file_path=(
                root
                / "AFET360-Flood-FL2/.local/research/flood/fl2/processed/fl2b_real_turkey_events.json"
            ).as_posix(),
            license_id="CEMS Rapid Mapping CC-BY-4.0 (DFO excluded: LICENSE_REVIEW_REQUIRED)",
            license_status="APPROVED_OPEN",
            temporal_coverage="Historical flood events",
            spatial_coverage="Türkiye National",
            method_version="fl2b-canonical-v1",
            notes="DFO global flood records explicitly excluded per license gate",
        ),
        # --- LANDSLIDE ---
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
            spatial_coverage="Eastern Black Sea pilot AOI (Rize/Artvin/Trabzon)",
            method_version="ls3r-slope-unit-v1",
            notes="MTA 1:25k national inventory PURCHASE_REQUIRED (excluded)",
        ),
        # --- EARTHQUAKE (FROZEN PR #7) ---
        ArtifactSpec(
            hazard_module="earthquake",
            dataset_id="earthquake_eshm20_hazard_manifest",
            active_revision="EQ-BE3-V1",
            file_path=(
                root
                / "AFET360-Earthquake/.local/research/earthquake/eshm20/manifest.json"
            ).as_posix(),
            license_id="EFEHR ESHM20 CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="ESHM20 static probabilistic hazard model",
            spatial_coverage="Türkiye National + Europe-Mediterranean",
            method_version="eshm20-numerical-v1",
            notes="Frozen PR #7 ESHM20 numerical hazard archive",
        ),
    )
