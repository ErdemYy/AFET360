"""Real scientific feature loader, registry, spatial crosswalk, and temporal aligner (WF-DATASET-R2).

Runtime design guarantees:
- Pure Python stdlib + Pydantic (ZERO heavy GIS C-extension imports in Kaggle CPU runtimes).
- Loads compact, versioned, SHA-256-verified Muğla Feature Bundle (`AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip`).
- Enforces strict temporal information cutoff alignment:
  - Meteorology (Open-Meteo ERA5): strictly backward windows < information_cutoff_time;
    explicitly labeled RETROSPECTIVE_REANALYSIS (never operational NWP forecast).
  - Drought (ERA5-Land SPI V2 / SPEI V2 / SSMI V2 / SRI V3): strictly completed prior
    calendar month (month_end_utc < information_cutoff_time); NEVER duplicated as daily.
  - Vegetation (NASA VNP13A1 v002 16-day NDVI/EVI): latest composite with
    composite_end_utc < information_cutoff_time (within max staleness window).
  - Land Cover (ESA WorldCover 2021 v200) & Terrain (Copernicus DEM GLO-30): static by cell_key.
- Missing or unavailable features (e.g., VCI/VHI) remain `None` (NEVER zero-filled or fabricated).
"""

from __future__ import annotations

from bisect import bisect_right
import calendar
from datetime import UTC, datetime, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Final

from .bundle_security import safe_extract_source_bundle_zip

FEATURE_BUNDLE_SCHEMA_VERSION: Final = "afet360.wildfire.feature_bundle_manifest.v1"
DEFAULT_MAX_VEG_STALENESS_DAYS: Final = 48


def _parse_utc(raw: str) -> datetime:
    return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(UTC)


def prior_completed_calendar_month(cutoff_utc: datetime) -> tuple[str, datetime]:
    """Return (YYYY-MM, month_end_utc) for the latest calendar month strictly completed before cutoff."""
    dt = cutoff_utc.astimezone(UTC)
    if dt.month == 1:
        year, month = dt.year - 1, 12
    else:
        year, month = dt.year, dt.month - 1
    last_day = calendar.monthrange(year, month)[1]
    month_end = datetime(year, month, last_day, 23, 59, 59, tzinfo=UTC)
    return f"{year:04d}-{month:02d}", month_end


class WildfireFeatureStore:
    """In-memory indexed scientific feature store loaded from a verified Feature Bundle directory."""

    def __init__(
        self,
        *,
        manifest: dict[str, Any],
        crosswalk: dict[str, dict[str, Any]],
        terrain_by_cell: dict[str, dict[str, float | None]],
        land_cover_by_cell: dict[str, dict[str, float | None]],
        drought_by_cell_ym: dict[str, dict[str, dict[str, float | None]]],
        veg_composites: list[dict[str, Any]],
        met_by_point_date: dict[str, dict[str, dict[str, float | None]]],
        max_veg_staleness_days: int = DEFAULT_MAX_VEG_STALENESS_DAYS,
    ) -> None:
        self.manifest = manifest
        self.crosswalk = crosswalk
        self.terrain_by_cell = terrain_by_cell
        self.land_cover_by_cell = land_cover_by_cell
        self.drought_by_cell_ym = drought_by_cell_ym
        self.met_by_point_date = met_by_point_date
        self.max_veg_staleness_days = max_veg_staleness_days

        # Pre-sort VNP13A1 composites by composite_end_utc for O(log N) strictly-past lookup
        sorted_veg: list[tuple[datetime, dict[str, Any]]] = []
        for comp in veg_composites:
            end_raw = comp.get("composite_end_utc")
            if isinstance(end_raw, str) and end_raw.strip():
                sorted_veg.append((_parse_utc(end_raw), comp))
        sorted_veg.sort(key=lambda item: item[0])
        self._veg_end_times: list[datetime] = [t for t, _ in sorted_veg]
        self._veg_records: list[dict[str, Any]] = [c for _, c in sorted_veg]

    @classmethod
    def from_bundle_dir(cls, bundle_dir: Path) -> WildfireFeatureStore:
        """Load and SHA-256-verify all feature layers from an extracted Feature Bundle directory."""
        manifest_path = bundle_dir / "feature_bundle_manifest.json"
        if not manifest_path.is_file():
            raise FileNotFoundError(f"feature_bundle_manifest.json not found in {bundle_dir}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != FEATURE_BUNDLE_SCHEMA_VERSION:
            raise ValueError(
                f"Unexpected feature bundle schema: {manifest.get('schema_version')}"
            )

        # Verify internal file SHA-256 checksums
        file_hashes = manifest.get("files", {})
        if not isinstance(file_hashes, dict) or not file_hashes:
            raise ValueError("feature_bundle_manifest.json missing file hashes.")
        for rel_name, expected_sha in file_hashes.items():
            fpath = bundle_dir / rel_name
            if not fpath.is_file():
                raise FileNotFoundError(f"Feature bundle file missing: {rel_name}")
            actual_sha = sha256(fpath.read_bytes()).hexdigest()
            if actual_sha != str(expected_sha).lower():
                raise ValueError(
                    f"Feature bundle file SHA-256 mismatch for {rel_name}: "
                    f"actual={actual_sha} != expected={expected_sha}"
                )

        def _load_json(name: str) -> Any:
            p = bundle_dir / name
            if name.endswith(".gz"):
                with gzip.open(p, "rt", encoding="utf-8") as gz:
                    return json.load(gz)
            return json.loads(p.read_text(encoding="utf-8"))

        crosswalk_raw = _load_json("spatial_crosswalk.json")
        terrain_raw = _load_json("terrain_mugla_229.json")
        lc_raw = _load_json("land_cover_worldcover_2021_229.json")
        drought_raw = _load_json("drought_mugla_monthly_2020_2025.json.gz")
        veg_raw = _load_json("vegetation_vnp13a1_mugla_2020_2025.json.gz")
        met_raw = _load_json("meteorology_era5_mugla_daily_cutoff_2020_2025.json.gz")

        return cls(
            manifest=manifest,
            crosswalk=dict(crosswalk_raw.get("cells", {})),
            terrain_by_cell=dict(terrain_raw.get("cells", {})),
            land_cover_by_cell=dict(lc_raw.get("cells", {})),
            drought_by_cell_ym=dict(drought_raw.get("cells", {})),
            veg_composites=list(veg_raw.get("composites", [])),
            met_by_point_date=dict(met_raw.get("points", {})),
        )

    @classmethod
    def from_verified_zip(
        cls,
        *,
        zip_path: Path,
        expected_sha256: str,
        extract_dir: Path,
    ) -> WildfireFeatureStore:
        """Verify fixed SHA-256, safely extract Feature Bundle ZIP, and load store."""
        safe_extract_source_bundle_zip(
            zip_path=zip_path,
            expected_sha256=expected_sha256,
            dest_dir=extract_dir,
            max_archive_bytes=50 * 1024 * 1024,
            max_uncompressed_bytes=200 * 1024 * 1024,
        )
        return cls.from_bundle_dir(extract_dir)

    def _lookup_veg_composite(
        self, grid_id: str, cutoff_utc: datetime
    ) -> tuple[dict[str, float | None], dict[str, Any] | None]:
        """Select latest VNP13A1 16-day composite strictly completed before cutoff_utc."""
        if not self._veg_end_times:
            return {"veg_ndvi_16d": None, "veg_evi_16d": None}, None
        # bisect_right gives index of first element > cutoff_utc; step back until < cutoff_utc
        idx = bisect_right(self._veg_end_times, cutoff_utc) - 1
        while idx >= 0 and self._veg_end_times[idx] >= cutoff_utc:
            idx -= 1
        if idx < 0:
            return {"veg_ndvi_16d": None, "veg_evi_16d": None}, None

        end_dt = self._veg_end_times[idx]
        if (cutoff_utc - end_dt) > timedelta(days=self.max_veg_staleness_days):
            return {"veg_ndvi_16d": None, "veg_evi_16d": None}, None

        comp = self._veg_records[idx]
        cell_vals = (comp.get("cells") or {}).get(grid_id)
        if not isinstance(cell_vals, dict):
            return {"veg_ndvi_16d": None, "veg_evi_16d": None}, None

        ndvi = cell_vals.get("ndvi_mean")
        evi = cell_vals.get("evi_mean")
        meta = {
            "feature_id": "veg_ndvi_evi_vnp13a1",
            "cadence": "16_DAY_COMPOSITE",
            "data_class": "SATELLITE_COMPOSITE",
            "observation_time": end_dt.isoformat(),
            "valid_time": end_dt.isoformat(),
            "publication_time": end_dt.isoformat(),
            "revision_availability": end_dt.isoformat(),
            "granule_title": comp.get("granule_title"),
        }
        return (
            {
                "veg_ndvi_16d": float(ndvi) if ndvi is not None else None,
                "veg_evi_16d": float(evi) if evi is not None else None,
            },
            meta,
        )

    def lookup_features_with_metadata(
        self,
        grid_id: str,
        information_cutoff_time: datetime,
    ) -> tuple[dict[str, dict[str, float | None]], list[dict[str, Any]]]:
        """Return strictly cutoff-aligned real features and 6-timestamp provenance metadata."""
        cutoff = information_cutoff_time.astimezone(UTC)
        cw = self.crosswalk.get(grid_id, {})
        feature_metadata: list[dict[str, Any]] = []

        # 1. Meteorology (Open-Meteo ERA5 retrospective reanalysis, strictly < cutoff)
        era5_point_id = cw.get("era5_point_id")
        day_key = cutoff.strftime("%Y-%m-%d")
        met_row = (
            self.met_by_point_date.get(str(era5_point_id), {}).get(day_key)
            if era5_point_id
            else None
        )
        met_features: dict[str, float | None] = {
            "met_temp_2m_c": None,
            "met_temp_2m_max_c": None,
            "met_rh_2m_pct": None,
            "met_rh_2m_min_pct": None,
            "met_wind_10m_ms": None,
            "met_wind_dir_sin": None,
            "met_wind_dir_cos": None,
            "met_precip_24h_mm": None,
            "met_precip_72h_mm": None,
            "met_precip_7d_mm": None,
            "met_precip_30d_mm": None,
            "met_fwi_noon_temp_c": None,
            "met_fwi_noon_rh_pct": None,
            "met_fwi_noon_wind_kmh": None,
            "met_fwi_precip_24h_mm": None,
        }
        if isinstance(met_row, dict):
            for k in met_features:
                v = met_row.get(k)
                met_features[k] = float(v) if v is not None else None
            obs_t = cutoff - timedelta(hours=1)
            feature_metadata.append(
                {
                    "feature_id": "met_era5_open_meteo_reanalysis",
                    "cadence": "HOURLY_AGG_PRIOR_24H",
                    "data_class": "RETROSPECTIVE_REANALYSIS",
                    "as_of_eligible": False,
                    "observation_time": obs_t.isoformat(),
                    "valid_time": obs_t.isoformat(),
                    "publication_time": cutoff.isoformat(),
                    "revision_availability": cutoff.isoformat(),
                    "source_point_id": era5_point_id,
                }
            )

        # 2. Drought (ERA5-Land V2 monthly, strictly completed prior calendar month)
        drought_cell_id = cw.get("drought_cell_id")
        prior_ym, prior_month_end = prior_completed_calendar_month(cutoff)
        drought_row = (
            self.drought_by_cell_ym.get(str(drought_cell_id), {}).get(prior_ym)
            if drought_cell_id
            else None
        )
        drought_features: dict[str, float | None] = {
            "drought_spi_1": None,
            "drought_spi_3": None,
            "drought_spi_6": None,
            "drought_spi_12": None,
            "drought_spei_1": None,
            "drought_spei_3": None,
            "drought_spei_6": None,
            "drought_spei_12": None,
            "drought_ssmi_root": None,
            "drought_ssmi_3": None,
            "drought_ssmi_6": None,
            "drought_sri_3_emp": None,
        }
        if isinstance(drought_row, dict):
            for k in drought_features:
                v = drought_row.get(k)
                drought_features[k] = float(v) if v is not None else None
            feature_metadata.append(
                {
                    "feature_id": "drought_era5_land_v2_monthly",
                    "cadence": "MONTHLY",
                    "data_class": "RETROSPECTIVE_REANALYSIS",
                    "as_of_eligible": False,
                    "prior_completed_month": prior_ym,
                    "period_end_time": prior_month_end.isoformat(),
                    "observation_time": prior_month_end.isoformat(),
                    "valid_time": prior_month_end.isoformat(),
                    "publication_time": prior_month_end.isoformat(),
                    "revision_availability": prior_month_end.isoformat(),
                    "source_cell_id": drought_cell_id,
                }
            )

        # 3. Vegetation (VNP13A1 16-day NDVI/EVI + ESA WorldCover 2021 static; VCI/VHI = None)
        veg_dyn, veg_meta = self._lookup_veg_composite(grid_id, cutoff)
        if veg_meta is not None:
            feature_metadata.append(veg_meta)
        lc_row = self.land_cover_by_cell.get(grid_id)
        veg_features: dict[str, float | None] = {
            "veg_ndvi_16d": veg_dyn["veg_ndvi_16d"],
            "veg_evi_16d": veg_dyn["veg_evi_16d"],
            "veg_vci": None,  # INSUFFICIENT_INPUTS: no >=10y Mugla pixel climatology
            "veg_vhi": None,  # INSUFFICIENT_INPUTS: no >=10y Mugla pixel climatology
            "veg_worldcover_forest_frac": None,
            "veg_worldcover_shrub_frac": None,
            "veg_worldcover_grass_frac": None,
            "veg_worldcover_crop_frac": None,
            "veg_worldcover_built_frac": None,
            "veg_worldcover_bare_frac": None,
            "veg_worldcover_water_frac": None,
        }
        if isinstance(lc_row, dict):
            for k in (
                "veg_worldcover_forest_frac",
                "veg_worldcover_shrub_frac",
                "veg_worldcover_grass_frac",
                "veg_worldcover_crop_frac",
                "veg_worldcover_built_frac",
                "veg_worldcover_bare_frac",
                "veg_worldcover_water_frac",
            ):
                v = lc_row.get(k)
                veg_features[k] = float(v) if v is not None else None
            feature_metadata.append(
                {
                    "feature_id": "veg_worldcover_2021_static",
                    "cadence": "STATIC_2021",
                    "data_class": "STATIC_PROXY",
                    "observation_time": "2021-01-01T00:00:00+00:00",
                    "valid_time": "2021-01-01T00:00:00+00:00",
                }
            )

        # 4. Terrain (Copernicus DEM GLO-30 30m EPSG:32635 static zonal summaries)
        t_row = self.terrain_by_cell.get(grid_id)
        terrain_features: dict[str, float | None] = {
            "terrain_elevation_m": None,
            "terrain_elevation_std_m": None,
            "terrain_slope_deg": None,
            "terrain_slope_std_deg": None,
            "terrain_aspect_sin": None,
            "terrain_aspect_cos": None,
        }
        if isinstance(t_row, dict):
            for k in terrain_features:
                v = t_row.get(k)
                terrain_features[k] = float(v) if v is not None else None
            feature_metadata.append(
                {
                    "feature_id": "terrain_copernicus_dem_glo30_static",
                    "cadence": "STATIC",
                    "data_class": "STATIC_TOPOGRAPHY",
                    "as_of_eligible": True,
                }
            )

        return (
            {
                "meteorological_features": met_features,
                "drought_features": drought_features,
                "vegetation_features": veg_features,
                "terrain_features": terrain_features,
            },
            feature_metadata,
        )

    def lookup_features(
        self,
        grid_id: str,
        information_cutoff_time: datetime,
    ) -> dict[str, dict[str, float | None]]:
        """Lookup interface compatible with `run_batch_dataset_production(feature_lookup=...)`."""
        feats, _ = self.lookup_features_with_metadata(grid_id, information_cutoff_time)
        return feats

    def preflight_summary(self) -> dict[str, Any]:
        """Return honest preflight summary of loaded feature coverage and missing inputs."""
        return {
            "schema_version": self.manifest.get("schema_version"),
            "built_at_utc": self.manifest.get("built_at_utc"),
            "crosswalk_cells": len(self.crosswalk),
            "terrain_cells": len(self.terrain_by_cell),
            "land_cover_cells": len(self.land_cover_by_cell),
            "drought_cells_mugla": len(self.drought_by_cell_ym),
            "vegetation_vnp13a1_composites": len(self._veg_records),
            "meteorology_era5_points": len(self.met_by_point_date),
            "unavailable_variables": self.manifest.get("unavailable_variables", []),
            "reanalysis_as_operational_prohibited": True,
            "monthly_as_daily_duplication_prohibited": True,
        }
