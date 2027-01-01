"""MODEL-03B: National Drought Research Engine (81 Provinces & 115 HydroBASINS L6 Research Basins).

Scientific boundaries & methodology enforced:
- Uses ONLY active V2/V3 drought archives (DR-1 Group A raw monthly NetCDF, DR-2R V2 repaired SPI,
  DR-3R V2 SPEI, DR-4R V2 SSMI + Group C raw monthly NetCDF, DR-7R V3 SRI); superseded V1 files
  are NEVER used.
- Exact area-weighted LAEA (EPSG:3035) cell-to-province (81) and cell-to-basin (115) aggregation.
- Training-only (1991-2015) index refitting for SPI-1/3/6/12 and SSMI-3 from raw monthly inputs,
  eliminating 1991-2020 fixed-baseline distribution leakage into 2016-2020 validation.
- Precomputed V2/V3 indices (SPEI-3, SRI-3) explicitly flagged with 1991-2020 baseline overlap
  disclosure and quantitative comparison against train-only SPI-3.
- Strict chronological split with embargo >= max(L, k - 1) months between train/val and val/test.
- Compares 6 model families: Persistence, Seasonal Climatology, Damped Anomaly Persistence,
  Per-Unit AR/ARIMA, Shared-Panel Regularized Ridge, and Shared-Panel Pure-NumPy Histogram GBR.
- Rolling-origin backtesting across 2016..2020 origins.
- Full metrics: RMSE, MAE, Bias, MSESS (vs Climatology & Persistence), Gaussian CRPS, 90% PI
  coverage, and drought-event (<= -1.0) Precision, Recall, CSI, and Brier Score.
- Pickle-free NPZ/JSON serialization with mandatory reload parity (<= 1e-6).
- Isolated local CPU (<= 2 threads, <= 2 GiB Peak OS RSS, 0 B new downloads).
- Preserves DR-P1, LightGBM block, NOT_CALIBRATED, forecast_active=False, official_warning=False.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import time
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode
from .engine import measure_peak_rss_mib, set_deterministic_seed
from .meteorology_study import PureNumpyBinnedGBR
from .security import SafeArtifactStore, compute_sha256

DEFAULT_DR1_ROOT = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR1\.local\research\drought\dr1"
)
DEFAULT_DR2R_ROOT = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR2\.local\research\drought\dr2r"
)
DEFAULT_DR3_ROOT = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR3\.local\research\drought\dr3"
)
DEFAULT_DR4_ROOT = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR4\.local\research\drought\dr4"
)
DEFAULT_DR7_ROOT = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR7\.local\research\drought\dr7"
)
DEFAULT_FL1_RAW = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw"
)

HORIZONS: tuple[int, ...] = (1, 2, 3, 6)
PRODUCT_SPECS: dict[str, dict[str, Any]] = {
    "SPI-1": {
        "k": 1,
        "fit_mode": "TRAIN_ONLY_1991_2015_RAW_TP",
        "physical_domain": "meteorological_precipitation",
    },
    "SPI-3": {
        "k": 3,
        "fit_mode": "TRAIN_ONLY_1991_2015_RAW_TP",
        "physical_domain": "meteorological_precipitation",
    },
    "SPI-6": {
        "k": 6,
        "fit_mode": "TRAIN_ONLY_1991_2015_RAW_TP",
        "physical_domain": "meteorological_precipitation",
    },
    "SPI-12": {
        "k": 12,
        "fit_mode": "TRAIN_ONLY_1991_2015_RAW_TP",
        "physical_domain": "meteorological_precipitation",
    },
    "SSMI-3": {
        "k": 3,
        "fit_mode": "TRAIN_ONLY_1991_2015_RAW_SWVL",
        "physical_domain": "agricultural_soil_moisture",
    },
    "SPEI-3": {
        "k": 3,
        "fit_mode": "PRECOMPUTED_V2_1991_2020_BASELINE_DISCLOSED",
        "physical_domain": "climatic_water_balance",
    },
    "SRI-3": {
        "k": 3,
        "fit_mode": "PRECOMPUTED_V3_1991_2020_BASELINE_DISCLOSED",
        "physical_domain": "hydrological_runoff",
    },
}


def _enforce_thread_limits(max_threads: int = 2) -> None:
    t = str(max(1, min(max_threads, 2)))
    for env_key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ[env_key] = t


def _inv_norm_cdf(p: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
    """Acklam's rational approximation to the standard normal inverse CDF (max error < 1.15e-9)."""
    p_c = np.clip(p, 1e-6, 1.0 - 1e-6)
    a = np.array(
        [
            -3.969683028665376e01,
            2.209460984245205e02,
            -2.759285104469687e02,
            1.383577518672690e02,
            -3.066479806614716e01,
            2.506628277459239e00,
        ],
        dtype=np.float64,
    )
    b = np.array(
        [
            -5.447609879822406e01,
            1.615858368580409e02,
            -1.556989798598866e02,
            6.680131188771972e01,
            -1.328068155288572e01,
        ],
        dtype=np.float64,
    )
    c = np.array(
        [
            -7.784894002430293e-03,
            -3.223964580411365e-01,
            -2.400758277161838e00,
            -2.549732539343734e00,
            4.374664141464968e00,
            2.938163982698783e00,
        ],
        dtype=np.float64,
    )
    d = np.array(
        [
            7.784695709041462e-03,
            3.224671290700398e-01,
            2.445134137142996e00,
            3.754408661907416e00,
        ],
        dtype=np.float64,
    )

    p_low = 0.02425
    p_high = 1.0 - p_low
    x = np.zeros_like(p_c, dtype=np.float64)

    m_low = p_c < p_low
    if np.any(m_low):
        q = np.sqrt(-2.0 * np.log(p_c[m_low]))
        x[m_low] = (
            ((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]
        ) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)

    m_mid = (p_c >= p_low) & (p_c <= p_high)
    if np.any(m_mid):
        q = p_c[m_mid] - 0.5
        r = q * q
        x[m_mid] = (
            (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5])
            * q
            / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
        )

    m_high = p_c > p_high
    if np.any(m_high):
        q = np.sqrt(-2.0 * np.log(1.0 - p_c[m_high]))
        x[m_high] = -(
            ((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]
        ) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    return x


def _norm_cdf_pdf(
    z: np.ndarray[Any, Any],
) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    pdf = np.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)
    # Vectorized erf approximation via Abramowitz & Stegun 7.1.26 (max error 1.5e-7)
    t = 1.0 / (1.0 + 0.3275911 * np.abs(z) / math.sqrt(2.0))
    poly = t * (
        0.254829592
        + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))
    )
    erf_abs = 1.0 - poly * np.exp(-0.5 * z * z)
    cdf = 0.5 * (1.0 + np.sign(z) * erf_abs)
    return cdf, pdf


def compute_gaussian_crps(
    y_true: np.ndarray[Any, Any], mu: np.ndarray[Any, Any], sigma: float
) -> float:
    """Closed-form Continuous Ranked Probability Score for Gaussian predictive distribution N(mu, sigma^2)."""
    s = max(float(sigma), 1e-6)
    z = (y_true - mu) / s
    cdf, pdf = _norm_cdf_pdf(z)
    crps_vals = s * (z * (2.0 * cdf - 1.0) + 2.0 * pdf - 1.0 / math.sqrt(math.pi))
    return float(np.mean(crps_vals))


def fit_train_only_standardized_index(
    raw_series_2d: np.ndarray[Any, Any],
    ym: np.ndarray[Any, Any],
    *,
    scale_k: int,
    train_start_year: int = 1991,
    train_end_year: int = 2015,
) -> np.ndarray[Any, Any]:
    """Compute rolling k-month accumulation/mean and fit Gringorten empirical normal quantile
    STRICTLY on [train_start_year..train_end_year] per calendar month and per unit.
    """
    n_t, n_u = raw_series_2d.shape
    years = np.array([int(str(s)[:4]) for s in ym], dtype=np.int32)
    months = np.array([int(str(s)[5:7]) for s in ym], dtype=np.int32)

    # Strictly causal rolling k-month sum (equivalent to mean for rank-invariant standardization)
    agg = np.full((n_t, n_u), np.nan, dtype=np.float64)
    for t in range(scale_k - 1, n_t):
        win = raw_series_2d[t - scale_k + 1 : t + 1, :]
        valid_cols = np.all(np.isfinite(win), axis=0)
        agg[t, valid_cols] = np.sum(win[:, valid_cols], axis=0)

    out = np.full((n_t, n_u), np.nan, dtype=np.float64)
    train_mask = (years >= train_start_year) & (years <= train_end_year)

    for m in range(1, 13):
        m_mask = months == m
        tr_idx = np.where(train_mask & m_mask)[0]
        all_idx = np.where(m_mask)[0]
        if tr_idx.size < 10:
            continue
        for u in range(n_u):
            ref_vals = agg[tr_idx, u]
            ref_vals = ref_vals[np.isfinite(ref_vals)]
            n_ref = ref_vals.size
            if n_ref < 10:
                continue
            ref_sorted = np.sort(ref_vals)
            # Interpolated Gringorten empirical CDF fitted strictly on training sample
            probs_ref = (np.arange(1, n_ref + 1, dtype=np.float64) - 0.44) / (
                n_ref + 0.12
            )
            target_vals = agg[all_idx, u]
            fin = np.isfinite(target_vals)
            if not np.any(fin):
                continue
            p_eval = np.interp(
                target_vals[fin],
                ref_sorted,
                probs_ref,
                left=0.5 / (n_ref + 1.0),
                right=1.0 - 0.5 / (n_ref + 1.0),
            )
            out[all_idx[fin], u] = np.clip(_inv_norm_cdf(p_eval), -3.5, 3.5)

    return out


def audit_drought_v2_v3_archives(
    *,
    dr1_root: Path = DEFAULT_DR1_ROOT,
    dr2r_root: Path = DEFAULT_DR2R_ROOT,
    dr3_root: Path = DEFAULT_DR3_ROOT,
    dr4_root: Path = DEFAULT_DR4_ROOT,
    dr7_root: Path = DEFAULT_DR7_ROOT,
) -> dict[str, Any]:
    """Read-only SHA-256, license, and active V2/V3 provenance audit (excludes superseded V1)."""
    specs: dict[str, tuple[Path, str, str]] = {
        "dr1_group_a_1989_1990": (
            dr1_root
            / "raw"
            / "era5_land"
            / "era5_land_group_a_meteorological_1989_1990_warmup.nc",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_RAW",
        ),
        "dr1_group_a_1991_2000": (
            dr1_root
            / "raw"
            / "era5_land"
            / "era5_land_group_a_meteorological_1991_2000_ref1.nc",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_RAW",
        ),
        "dr1_group_a_2001_2010": (
            dr1_root
            / "raw"
            / "era5_land"
            / "era5_land_group_a_meteorological_2001_2010_ref2.nc",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_RAW",
        ),
        "dr1_group_a_2011_2020": (
            dr1_root
            / "raw"
            / "era5_land"
            / "era5_land_group_a_meteorological_2011_2020_ref3.nc",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_RAW",
        ),
        "dr1_group_a_2021_2025": (
            dr1_root
            / "raw"
            / "era5_land"
            / "era5_land_group_a_meteorological_2021_2025_eval.nc",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_RAW",
        ),
        "dr2r_spi_v2_repaired": (
            dr2r_root / "era5_land_turkiye_spi_v2_repaired_1989_2025.npz",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_V2",
        ),
        "dr3r_spei_v2": (
            dr3_root / "era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_V2",
        ),
        "dr3r_regional_spei_ref": (
            dr3_root / "drought3r_regional_spei_timeseries.npz",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_V2",
        ),
        "dr4r_ssmi_v2": (
            dr4_root / "era5_land_turkiye_ssmi_rootzone_1989_2025.npz",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_V2",
        ),
        "dr7r_sri_v3": (
            dr7_root / "drought7r_sri_full_spatial_v3_1989_2025.npz",
            "ERA5-Land CC-BY-4.0",
            "ACTIVE_V3",
        ),
    }
    verified: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    for k, (fp, lic, version_tag) in specs.items():
        if not fp.is_file():
            missing.append(k)
            continue
        verified[k] = {
            "filename": fp.name,
            "size_bytes": fp.stat().st_size,
            "sha256": compute_sha256(fp),
            "license": lic,
            "version_status": version_tag,
        }
    return {
        "verified_active_archives": verified,
        "missing_archives": missing,
        "superseded_v1_excluded": True,
        "all_required_present": len(missing) == 0,
    }


def _build_area_weighted_crosswalk_matrices(
    *,
    cell_ids: np.ndarray[Any, Any],
    lats: np.ndarray[Any, Any],
    lons: np.ndarray[Any, Any],
    province_ids_target: list[str],
    basin_ids_target: list[str],
    fl1_raw: Path,
) -> tuple[
    np.ndarray[Any, Any],
    np.ndarray[Any, Any],
    np.ndarray[Any, Any],
    np.ndarray[Any, Any],
]:
    """Compute exact LAEA (EPSG:3035) area-weighted intersection matrices:
    W_prov (n_cells, 81) and W_basin (n_cells, 115) + per-unit total area (km^2).
    """
    from pyproj import Transformer
    from shapely.geometry import box, shape  # type: ignore[import-untyped]
    from shapely.ops import transform as shp_transform  # type: ignore[import-untyped]
    from shapely.strtree import STRtree  # type: ignore[import-untyped]

    to_laea = Transformer.from_crs("EPSG:4326", "EPSG:3035", always_xy=True).transform

    # Build projected cell polygons for the 8,613 canonical cells
    n_cells = len(cell_ids)
    cell_polys: list[Any] = []
    for cid in cell_ids:
        parts = str(cid).split("_")
        r_i = int(parts[1][1:])
        c_i = int(parts[2][1:])
        la = float(lats[r_i])
        lo = float(lons[c_i])
        poly_wgs = box(lo - 0.05, la - 0.05, lo + 0.05, la + 0.05)
        cell_polys.append(shp_transform(to_laea, poly_wgs))
    tree = STRtree(cell_polys)

    # 1) 81 Provinces (geoBoundaries-TUR-ADM1.geojson)
    prov_geo = json.loads(
        (fl1_raw / "geoBoundaries-TUR-ADM1.geojson").read_text(encoding="utf-8")
    )
    prov_by_iso: dict[str, Any] = {}
    for feat in prov_geo.get("features", []):
        props = feat.get("properties", {})
        iso = str(props.get("shapeISO") or props.get("shapeID") or "").strip()
        if iso:
            geom = shp_transform(to_laea, shape(feat["geometry"]))
            if not geom.is_valid:
                geom = geom.buffer(0)
            prov_by_iso[iso] = geom

    w_prov = np.zeros((n_cells, len(province_ids_target)), dtype=np.float64)
    prov_areas_km2 = np.zeros(len(province_ids_target), dtype=np.float64)
    for j, pid in enumerate(province_ids_target):
        geom = prov_by_iso.get(pid)
        if geom is None:
            continue
        prov_areas_km2[j] = geom.area / 1e6
        for ci in tree.query(geom):
            inter = geom.intersection(cell_polys[int(ci)]).area
            if inter > 0.0:
                w_prov[int(ci), j] = inter / 1e6

    # 2) 115 HydroBASINS L6 research basins (hybas_eu_lev06_v1c.zip via pyshp/fiona/ogr)
    w_basin = np.zeros((n_cells, len(basin_ids_target)), dtype=np.float64)
    basin_areas_km2 = np.zeros(len(basin_ids_target), dtype=np.float64)
    target_set = set(basin_ids_target)
    basin_idx_map = {bid: j for j, bid in enumerate(basin_ids_target)}

    hybas_zip = fl1_raw / "hybas_eu_lev06_v1c.zip"
    if hybas_zip.is_file():
        import struct

        # Read shapefile directly from zip using pure Python SHP+DBF parser (zero extra deps!)
        with zipfile.ZipFile(hybas_zip, "r") as zf:
            shp_name = next(n for n in zf.namelist() if n.endswith(".shp"))
            dbf_name = next(n for n in zf.namelist() if n.endswith(".dbf"))
            shp_bytes = zf.read(shp_name)
            dbf_bytes = zf.read(dbf_name)

        # Parse DBF header to locate HYBAS_ID field
        num_records, header_len, rec_len = struct.unpack_from("<IHH", dbf_bytes, 4)
        fields: list[tuple[str, int, int]] = []
        pos = 32
        offset = 1
        while pos < header_len - 1 and dbf_bytes[pos] != 0x0D:
            fname = (
                dbf_bytes[pos : pos + 11]
                .split(b"\x00", 1)[0]
                .decode("ascii", errors="ignore")
            )
            flen = dbf_bytes[pos + 16]
            fields.append((fname, offset, flen))
            offset += flen
            pos += 32
        hybas_field = next(f for f in fields if f[0].upper() == "HYBAS_ID")

        # Iterate SHP records in sync with DBF records
        from shapely.geometry import MultiPolygon, Polygon

        shp_pos = 100
        for rec_i in range(num_records):
            if shp_pos + 8 > len(shp_bytes):
                break
            _, content_words = struct.unpack_from(">II", shp_bytes, shp_pos)
            rec_start = shp_pos + 8
            shp_pos = rec_start + content_words * 2

            dbf_rec_start = header_len + rec_i * rec_len
            raw_id = dbf_bytes[
                dbf_rec_start + hybas_field[1] : dbf_rec_start
                + hybas_field[1]
                + hybas_field[2]
            ]
            bid = raw_id.decode("ascii", errors="ignore").strip()
            if bid not in target_set:
                continue

            shape_type = struct.unpack_from("<I", shp_bytes, rec_start)[0]
            if shape_type != 5:
                continue
            num_parts, num_pts = struct.unpack_from("<II", shp_bytes, rec_start + 36)
            shp_parts: list[int] = [
                int(v)
                for v in struct.unpack_from(f"<{num_parts}I", shp_bytes, rec_start + 44)
            ]
            pts_off = rec_start + 44 + 4 * num_parts
            pts = np.frombuffer(
                shp_bytes, dtype="<f8", count=num_pts * 2, offset=pts_off
            ).reshape(num_pts, 2)
            shp_parts.append(num_pts)
            rings = [
                pts[shp_parts[p] : shp_parts[p + 1]]
                for p in range(num_parts)
                if shp_parts[p + 1] - shp_parts[p] >= 4
            ]
            if not rings:
                continue
            # Build polygon(s) and union
            polys = [Polygon(r) for r in rings]
            geom_wgs = polys[0] if len(polys) == 1 else MultiPolygon(polys).buffer(0)
            geom = shp_transform(to_laea, geom_wgs)
            if not geom.is_valid:
                geom = geom.buffer(0)
            j = basin_idx_map[bid]
            basin_areas_km2[j] = geom.area / 1e6
            for ci in tree.query(geom):
                inter = geom.intersection(cell_polys[int(ci)]).area
                if inter > 0.0:
                    w_basin[int(ci), j] = inter / 1e6

    return w_prov, w_basin, prov_areas_km2, basin_areas_km2


def _area_weighted_aggregate(
    grid_2d: np.ndarray[Any, Any], weights: np.ndarray[Any, Any]
) -> np.ndarray[Any, Any]:
    """Aggregate (n_time, n_cells) into (n_time, n_units) using exact intersection area weights."""
    finite = np.isfinite(grid_2d).astype(np.float64)
    vals_zero = np.where(np.isfinite(grid_2d), grid_2d, 0.0)
    num = vals_zero @ weights
    den = finite @ weights
    out = np.full_like(num, np.nan, dtype=np.float64)
    valid = den > 1e-6
    out[valid] = num[valid] / den[valid]
    return out


def build_national_drought_regional_dataset(
    *,
    work_dir: Path,
    dr1_root: Path = DEFAULT_DR1_ROOT,
    dr2r_root: Path = DEFAULT_DR2R_ROOT,
    dr3_root: Path = DEFAULT_DR3_ROOT,
    dr4_root: Path = DEFAULT_DR4_ROOT,
    dr7_root: Path = DEFAULT_DR7_ROOT,
    fl1_raw: Path = DEFAULT_FL1_RAW,
) -> tuple[Path, str, dict[str, Any]]:
    """Build & cache the compact 81-province + 115-basin national drought dataset (0 B new downloads)."""
    import h5py  # type: ignore[import-untyped]

    pkg_dir = work_dir / "packages" / "drought_national"
    pkg_dir.mkdir(parents=True, exist_ok=True)
    pkg_path = pkg_dir / "dr_p2_national_81prov_115basin_v1.npz"
    meta_path = pkg_dir / "dr_p2_national_81prov_115basin_v1.meta.json"

    with np.load(
        dr2r_root / "era5_land_turkiye_spi_v2_repaired_1989_2025.npz",
        allow_pickle=False,
    ) as z_spi:
        ym = np.asarray(z_spi["ym"], dtype="U7")
        cell_ids = np.asarray(z_spi["cell_ids"], dtype="U15")
        spi3_v2_grid = np.asarray(z_spi["spi_3"], dtype=np.float64)

    with np.load(
        dr3_root / "drought3r_regional_spei_timeseries.npz", allow_pickle=False
    ) as z_reg:
        prov_ids = [str(x) for x in z_reg["province_ids"]]
        basin_ids = [str(x) for x in z_reg["basin_ids"]]

    # Read native lat/lon & raw monthly ERA5-Land precipitation (Group A, 444 months)
    group_a_files = [
        dr1_root
        / "raw"
        / "era5_land"
        / "era5_land_group_a_meteorological_1989_1990_warmup.nc",
        dr1_root
        / "raw"
        / "era5_land"
        / "era5_land_group_a_meteorological_1991_2000_ref1.nc",
        dr1_root
        / "raw"
        / "era5_land"
        / "era5_land_group_a_meteorological_2001_2010_ref2.nc",
        dr1_root
        / "raw"
        / "era5_land"
        / "era5_land_group_a_meteorological_2011_2020_ref3.nc",
        dr1_root
        / "raw"
        / "era5_land"
        / "era5_land_group_a_meteorological_2021_2025_eval.nc",
    ]
    rows_idx = np.array(
        [int(str(c).split("_")[1][1:]) for c in cell_ids], dtype=np.int32
    )
    cols_idx = np.array(
        [int(str(c).split("_")[2][1:]) for c in cell_ids], dtype=np.int32
    )

    tp_chunks: list[np.ndarray[Any, Any]] = []
    lats_ref: np.ndarray[Any, Any] | None = None
    lons_ref: np.ndarray[Any, Any] | None = None
    for fp in group_a_files:
        with h5py.File(fp, "r") as f:
            if lats_ref is None:
                lats_ref = np.asarray(f["latitude"][:], dtype=np.float64)
                lons_ref = np.asarray(f["longitude"][:], dtype=np.float64)
            tp_3d = np.asarray(f["tp"][:], dtype=np.float64)
            # Replace fill values (> 1e10 or < 0) with NaN; convert m/day -> mm/day proxy (scale invariant)
            tp_2d = tp_3d[:, rows_idx, cols_idx]
            tp_2d = np.where((tp_2d >= 0.0) & (tp_2d < 1e6), tp_2d * 1000.0, np.nan)
            tp_chunks.append(tp_2d)
    assert lats_ref is not None and lons_ref is not None
    tp_grid = np.concatenate(tp_chunks, axis=0)

    # Read raw monthly ERA5-Land root-zone soil moisture (Group C, 444 months)
    group_c_files = [
        dr4_root / "raw_group_c" / "group_c_soil_1989_1990_warmup.nc",
        dr4_root / "raw_group_c" / "group_c_soil_1991_2000_ref1.nc",
        dr4_root / "raw_group_c" / "group_c_soil_2001_2010_ref2.nc",
        dr4_root / "raw_group_c" / "group_c_soil_2011_2020_ref3.nc",
        dr4_root / "raw_group_c" / "group_c_soil_2021_2025_eval.nc",
    ]
    swvl_chunks: list[np.ndarray[Any, Any]] = []
    for fp in group_c_files:
        with h5py.File(fp, "r") as f:
            s1 = np.asarray(f["swvl1"][:], dtype=np.float64)[:, rows_idx, cols_idx]
            s2 = np.asarray(f["swvl2"][:], dtype=np.float64)[:, rows_idx, cols_idx]
            s3 = np.asarray(f["swvl3"][:], dtype=np.float64)[:, rows_idx, cols_idx]
            rz = 0.07 * s1 + 0.21 * s2 + 0.72 * s3
            rz = np.where((rz >= 0.0) & (rz < 1.5), rz, np.nan)
            swvl_chunks.append(rz)
    swvl_grid = np.concatenate(swvl_chunks, axis=0)

    w_prov, w_basin, prov_areas_km2, basin_areas_km2 = (
        _build_area_weighted_crosswalk_matrices(
            cell_ids=cell_ids,
            lats=lats_ref,
            lons=lons_ref,
            province_ids_target=prov_ids,
            basin_ids_target=basin_ids,
            fl1_raw=fl1_raw,
        )
    )
    w_all = np.concatenate([w_prov, w_basin], axis=1)  # (8613, 196)
    unit_ids = np.array(prov_ids + basin_ids, dtype="U16")
    unit_types = np.array(
        ["PROVINCE"] * len(prov_ids) + ["BASIN"] * len(basin_ids), dtype="U12"
    )
    unit_areas_km2 = np.concatenate([prov_areas_km2, basin_areas_km2])

    # Exact area-weighted regional raw monthly precipitation & soil moisture (444, 196)
    tp_reg = _area_weighted_aggregate(tp_grid, w_all)
    swvl_reg = _area_weighted_aggregate(swvl_grid, w_all)

    # Train-only (1991-2015 ONLY) refitted standardized indices
    spi1_tr = fit_train_only_standardized_index(tp_reg, ym, scale_k=1)
    spi3_tr = fit_train_only_standardized_index(tp_reg, ym, scale_k=3)
    spi6_tr = fit_train_only_standardized_index(tp_reg, ym, scale_k=6)
    spi12_tr = fit_train_only_standardized_index(tp_reg, ym, scale_k=12)
    ssmi3_tr = fit_train_only_standardized_index(swvl_reg, ym, scale_k=3)

    # Aggregate active V2 SPI-3 (for leakage audit), V2 SPEI-3, and V3 SRI-3
    spi3_v2_reg = _area_weighted_aggregate(spi3_v2_grid, w_all)
    with np.load(
        dr3_root / "era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz",
        allow_pickle=False,
    ) as z_spei:
        spei3_v2_reg = _area_weighted_aggregate(
            np.asarray(z_spei["spei_3"], dtype=np.float64), w_all
        )
    with np.load(
        dr7_root / "drought7r_sri_full_spatial_v3_1989_2025.npz", allow_pickle=False
    ) as z_sri:
        sri3_v3_reg = _area_weighted_aggregate(
            np.asarray(z_sri["sri_3_emp"], dtype=np.float64), w_all
        )

    # Quantitative leakage audit: train-only 1991-2015 SPI-3 vs V2 1991-2020 fixed-baseline SPI-3
    years = np.array([int(str(s)[:4]) for s in ym], dtype=np.int32)
    m_val = (years >= 2016) & (years <= 2020)
    m_test = (years >= 2021) & (years <= 2025)
    diff_val = np.abs(spi3_tr[m_val] - spi3_v2_reg[m_val])
    diff_test = np.abs(spi3_tr[m_test] - spi3_v2_reg[m_test])

    arrays: dict[str, np.ndarray[Any, Any]] = {
        "ym": ym,
        "unit_ids": unit_ids,
        "unit_types": unit_types,
        "unit_areas_km2": unit_areas_km2,
        "SPI-1": spi1_tr.astype(np.float32),
        "SPI-3": spi3_tr.astype(np.float32),
        "SPI-6": spi6_tr.astype(np.float32),
        "SPI-12": spi12_tr.astype(np.float32),
        "SSMI-3": ssmi3_tr.astype(np.float32),
        "SPEI-3": spei3_v2_reg.astype(np.float32),
        "SRI-3": sri3_v3_reg.astype(np.float32),
        "SPI-3_V2_FIXED_REF": spi3_v2_reg.astype(np.float32),
    }
    pkg_sha = SafeArtifactStore.save_npz(arrays, pkg_path)

    meta = {
        "package_path": str(pkg_path),
        "package_sha256": pkg_sha,
        "n_months": int(len(ym)),
        "n_provinces": len(prov_ids),
        "n_basins": len(basin_ids),
        "n_total_units": int(len(unit_ids)),
        "provinces_with_positive_area": int(np.count_nonzero(prov_areas_km2 > 0.0)),
        "basins_with_positive_area": int(np.count_nonzero(basin_areas_km2 > 0.0)),
        "spi3_train_only_vs_v2_1991_2020_audit": {
            "val_2016_2020_mean_abs_diff": round(float(np.nanmean(diff_val)), 4),
            "val_2016_2020_max_abs_diff": round(float(np.nanmax(diff_val)), 4),
            "test_2021_2025_mean_abs_diff": round(float(np.nanmean(diff_test)), 4),
            "test_2021_2025_max_abs_diff": round(float(np.nanmax(diff_test)), 4),
        },
    }
    SafeArtifactStore.save_json(meta, meta_path)
    return pkg_path, pkg_sha, meta


def _fit_ridge_closed(
    x: np.ndarray[Any, Any], y: np.ndarray[Any, Any], alpha: float
) -> tuple[np.ndarray[Any, Any], float]:
    mx = np.mean(x, axis=0)
    my = float(np.mean(y))
    xc = x - mx
    yc = y - my
    w = np.linalg.solve(
        xc.T @ xc + alpha * np.eye(x.shape[1], dtype=np.float64), xc.T @ yc
    )
    return w, my - float(mx @ w)


def _compute_forecast_metrics(
    y_true: np.ndarray[Any, Any],
    y_pred: np.ndarray[Any, Any],
    y_clim: np.ndarray[Any, Any],
    y_pers: np.ndarray[Any, Any],
    resid_sigma: float,
) -> dict[str, float]:
    err = y_pred - y_true
    mse = float(np.mean(err * err))
    rmse = math.sqrt(mse)
    mae = float(np.mean(np.abs(err)))
    bias = float(np.mean(err))
    mse_clim = float(np.mean((y_clim - y_true) ** 2))
    mse_pers = float(np.mean((y_pers - y_true) ** 2))
    msess_clim = 1.0 - mse / max(mse_clim, 1e-12)
    msess_pers = 1.0 - mse / max(mse_pers, 1e-12)

    # Gaussian predictive CRPS & 90% PI coverage (z_0.95 = 1.64485)
    s = max(float(resid_sigma), 1e-4)
    crps = compute_gaussian_crps(y_true, y_pred, s)
    pi90_cov = float(np.mean(np.abs(y_true - y_pred) <= 1.64485 * s))

    # Moderate-or-worse drought event (index <= -1.0)
    ev_true = y_true <= -1.0
    ev_pred = y_pred <= -1.0
    tp = int(np.count_nonzero(ev_true & ev_pred))
    fp = int(np.count_nonzero((~ev_true) & ev_pred))
    fn = int(np.count_nonzero(ev_true & (~ev_pred)))
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    csi = tp / max(tp + fp + fn, 1)

    # Probabilistic Brier Score for P(Y <= -1.0) under N(y_pred, s^2)
    z_thr = (-1.0 - y_pred) / s
    p_drought, _ = _norm_cdf_pdf(z_thr)
    brier = float(np.mean((p_drought - ev_true.astype(np.float64)) ** 2))

    return {
        "rmse": round(rmse, 4),
        "mae": round(mae, 4),
        "bias": round(bias, 4),
        "msess_vs_climatology": round(msess_clim, 4),
        "msess_vs_persistence": round(msess_pers, 4),
        "crps": round(crps, 4),
        "pi90_coverage": round(pi90_cov, 4),
        "drought_precision": round(prec, 4),
        "drought_recall": round(rec, 4),
        "drought_csi": round(csi, 4),
        "drought_brier": round(brier, 4),
    }


def _build_panel_samples(
    series_2d: np.ndarray[Any, Any],
    ym: np.ndarray[Any, Any],
    *,
    horizon_l: int,
    scale_k: int,
    unit_indices: np.ndarray[Any, Any],
) -> dict[str, Any]:
    """Build strictly causal panel (origin t -> target t+L) with embargo >= max(L, k - 1)."""
    n_t = series_2d.shape[0]
    years = np.array([int(str(s)[:4]) for s in ym], dtype=np.int32)
    months = np.array([int(str(s)[5:7]) for s in ym], dtype=np.int32)
    embargo = max(horizon_l, scale_k - 1)

    # Split target indices with strict embargo >= max(L, k - 1)
    # Train targets: 1991..2015 (origin t <= 2015-12 - L)
    # Val targets:   first index >= 2016-01 + embargo through 2020-12
    # Test targets:  first index >= 2021-01 + embargo through 2025-12
    idx_2016_01 = int(np.where((years == 2016) & (months == 1))[0][0])
    idx_2021_01 = int(np.where((years == 2021) & (months == 1))[0][0])
    val_start_target = idx_2016_01 + embargo
    test_start_target = idx_2021_01 + embargo

    # Training-only seasonal climatology (1991..2015) per (month, unit)
    clim_table = np.zeros((13, series_2d.shape[1]), dtype=np.float64)
    tr_yr_mask = (years >= 1991) & (years <= 2015)
    for m in range(1, 13):
        mm = tr_yr_mask & (months == m)
        if np.any(mm):
            clim_table[m, :] = np.nanmean(series_2d[mm, :], axis=0)
    clim_table = np.where(np.isfinite(clim_table), clim_table, 0.0)

    def _collect(
        t_target_list: list[int],
    ) -> tuple[
        np.ndarray[Any, Any],
        np.ndarray[Any, Any],
        np.ndarray[Any, Any],
        np.ndarray[Any, Any],
        np.ndarray[Any, Any],
    ]:
        xs: list[list[float]] = []
        ys: list[float] = []
        clims: list[float] = []
        pers: list[float] = []
        uids: list[int] = []
        for t_tgt in t_target_list:
            t_ori = t_tgt - horizon_l
            if t_ori < 12 or t_tgt >= n_t:
                continue
            m_tgt = int(months[t_tgt])
            ang = 2.0 * math.pi * float(m_tgt) / 12.0
            s_a, c_a = math.sin(ang), math.cos(ang)
            for u in unit_indices:
                y_v = float(series_2d[t_tgt, u])
                l0 = float(series_2d[t_ori, u])
                l1 = float(series_2d[t_ori - 1, u])
                l2 = float(series_2d[t_ori - 2, u])
                l3 = float(series_2d[t_ori - 3, u])
                l6 = float(series_2d[t_ori - 6, u])
                l12 = float(series_2d[t_ori - 12, u])
                if not all(math.isfinite(v) for v in (y_v, l0, l1, l2, l3, l6, l12)):
                    continue
                xs.append([l0, l1, l2, l3, l6, l12, l0 - l1, s_a, c_a])
                ys.append(y_v)
                clims.append(float(clim_table[m_tgt, u]))
                pers.append(l0)
                uids.append(int(u))
        if not xs:
            return (
                np.empty((0, 9), dtype=np.float64),
                np.empty((0,), dtype=np.float64),
                np.empty((0,), dtype=np.float64),
                np.empty((0,), dtype=np.float64),
                np.empty((0,), dtype=np.int32),
            )
        return (
            np.asarray(xs, dtype=np.float64),
            np.asarray(ys, dtype=np.float64),
            np.asarray(clims, dtype=np.float64),
            np.asarray(pers, dtype=np.float64),
            np.asarray(uids, dtype=np.int32),
        )

    tr_targets = [t for t in range(n_t) if 1991 <= years[t] <= 2015]
    va_targets = [t for t in range(val_start_target, idx_2021_01)]
    te_targets = [t for t in range(test_start_target, n_t)]

    x_tr, y_tr, c_tr, p_tr, u_tr = _collect(tr_targets)
    x_va, y_va, c_va, p_va, u_va = _collect(va_targets)
    x_te, y_te, c_te, p_te, u_te = _collect(te_targets)

    return {
        "embargo_months": embargo,
        "val_start_ym": str(ym[val_start_target]) if val_start_target < n_t else "NONE",
        "test_start_ym": str(ym[test_start_target])
        if test_start_target < n_t
        else "NONE",
        "train": (x_tr, y_tr, c_tr, p_tr, u_tr),
        "val": (x_va, y_va, c_va, p_va, u_va),
        "test": (x_te, y_te, c_te, p_te, u_te),
    }


def _train_and_compare_six_models(
    series_2d: np.ndarray[Any, Any],
    ym: np.ndarray[Any, Any],
    *,
    product_id: str,
    horizon_l: int,
    scale_k: int,
    unit_ids: np.ndarray[Any, Any],
    unit_types: np.ndarray[Any, Any],
) -> dict[str, Any]:
    """Compare all 6 model families (Per-Unit & Shared Panel) with strict val-only selection."""
    n_units = series_2d.shape[1]
    years = np.array([int(str(s)[:4]) for s in ym], dtype=np.int32)
    valid_units: list[int] = []
    insufficient_units: dict[str, str] = {}
    for u in range(n_units):
        n_tr = int(
            np.count_nonzero(
                np.isfinite(series_2d[(years >= 1991) & (years <= 2015), u])
            )
        )
        n_va = int(
            np.count_nonzero(
                np.isfinite(series_2d[(years >= 2016) & (years <= 2020), u])
            )
        )
        n_te = int(
            np.count_nonzero(
                np.isfinite(series_2d[(years >= 2021) & (years <= 2025), u])
            )
        )
        if n_tr < 120:
            insufficient_units[str(unit_ids[u])] = "INSUFFICIENT_TEMPORAL_SUPPORT"
        elif n_va < 24 or n_te < 24:
            insufficient_units[str(unit_ids[u])] = "VALIDATION_DATA_INSUFFICIENT"
        else:
            valid_units.append(u)

    valid_arr = np.asarray(valid_units, dtype=np.int32)
    split = _build_panel_samples(
        series_2d, ym, horizon_l=horizon_l, scale_k=scale_k, unit_indices=valid_arr
    )
    x_tr, y_tr, c_tr, p_tr, u_tr = split["train"]
    x_va, y_va, c_va, p_va, u_va = split["val"]
    x_te, y_te, c_te, p_te, u_te = split["test"]

    # 1) Persistence & 2) Seasonal Climatology
    sig_pers = float(np.std(y_tr - p_tr))
    sig_clim = float(np.std(y_tr - c_tr))

    # 3) Damped Anomaly Persistence (per-unit phi fitted on train only)
    phi_by_unit = np.zeros(n_units, dtype=np.float64)
    for u in valid_units:
        mu = u_tr == u
        a0 = p_tr[mu] - c_tr[mu]
        a1 = y_tr[mu] - c_tr[mu]
        denom = float(np.sum(a0 * a0))
        phi_by_unit[u] = float(np.clip(np.sum(a0 * a1) / max(denom, 1e-9), 0.0, 0.99))
    damp_tr = c_tr + phi_by_unit[u_tr] * (p_tr - c_tr)
    damp_va = c_va + phi_by_unit[u_va] * (p_va - c_va)
    damp_te = c_te + phi_by_unit[u_te] * (p_te - c_te)
    sig_damp = float(np.std(y_tr - damp_tr))

    # 4) Per-Unit AR/ARIMA (AR(3) + seasonal harmonics per unit, alpha=1.0 fitted on train only)
    ar_w_unit = np.zeros((n_units, 5), dtype=np.float64)
    ar_b_unit = np.zeros(n_units, dtype=np.float64)
    ar_cols = [0, 1, 2, 7, 8]
    for u in valid_units:
        mu = u_tr == u
        wu, bu = _fit_ridge_closed(x_tr[mu][:, ar_cols], y_tr[mu], alpha=2.0)
        ar_w_unit[u] = wu
        ar_b_unit[u] = bu
    ar_tr = np.sum(x_tr[:, ar_cols] * ar_w_unit[u_tr], axis=1) + ar_b_unit[u_tr]
    ar_va = np.sum(x_va[:, ar_cols] * ar_w_unit[u_va], axis=1) + ar_b_unit[u_va]
    ar_te = np.sum(x_te[:, ar_cols] * ar_w_unit[u_te], axis=1) + ar_b_unit[u_te]
    sig_ar = float(np.std(y_tr - ar_tr))

    # 5) Shared-Panel Regularized Regression (alpha tuned on VAL ONLY)
    best_alpha = 10.0
    best_ridge_rmse = float("inf")
    best_w = np.zeros(x_tr.shape[1], dtype=np.float64)
    best_b = 0.0
    for alpha in (1.0, 10.0, 100.0, 500.0):
        w, b = _fit_ridge_closed(x_tr, y_tr, alpha=alpha)
        rmse = float(np.sqrt(np.mean((x_va @ w + b - y_va) ** 2)))
        if rmse < best_ridge_rmse:
            best_ridge_rmse = rmse
            best_alpha = alpha
            best_w = w
            best_b = b
    ridge_tr = x_tr @ best_w + best_b
    ridge_va = x_va @ best_w + best_b
    ridge_te = x_te @ best_w + best_b
    sig_ridge = float(np.std(y_tr - ridge_tr))

    # 6) Shared-Panel Pure-NumPy Histogram-Binned GBR (lightgbm blocked; tuned on VAL ONLY)
    best_gbr: PureNumpyBinnedGBR | None = None
    best_gbr_rmse = float("inf")
    best_gbr_cfg: dict[str, Any] = {}
    for n_est, lr in ((40, 0.08), (70, 0.06)):
        gbr = PureNumpyBinnedGBR(n_estimators=n_est, learning_rate=lr, n_bins=20)
        gbr.fit(x_tr, y_tr)
        rmse = float(np.sqrt(np.mean((gbr.predict(x_va) - y_va) ** 2)))
        if rmse < best_gbr_rmse:
            best_gbr_rmse = rmse
            best_gbr = gbr
            best_gbr_cfg = {"n_estimators": n_est, "learning_rate": lr}
    assert best_gbr is not None
    gbr_tr = best_gbr.predict(x_tr)
    gbr_va = best_gbr.predict(x_va)
    gbr_te = best_gbr.predict(x_te)
    sig_gbr = float(np.std(y_tr - gbr_tr))

    preds_va = {
        "persistence": (p_va, sig_pers),
        "seasonal_climatology": (c_va, sig_clim),
        "damped_anomaly_persistence": (damp_va, sig_damp),
        "ar_arima_per_unit": (ar_va, sig_ar),
        "regularized_regression_panel": (ridge_va, sig_ridge),
        "hist_gradient_boosting_panel": (gbr_va, sig_gbr),
    }
    preds_te = {
        "persistence": (p_te, sig_pers),
        "seasonal_climatology": (c_te, sig_clim),
        "damped_anomaly_persistence": (damp_te, sig_damp),
        "ar_arima_per_unit": (ar_te, sig_ar),
        "regularized_regression_panel": (ridge_te, sig_ridge),
        "hist_gradient_boosting_panel": (gbr_te, sig_gbr),
    }

    val_metrics = {
        m: _compute_forecast_metrics(y_va, p, c_va, p_va, s)
        for m, (p, s) in preds_va.items()
    }
    test_metrics = {
        m: _compute_forecast_metrics(y_te, p, c_te, p_te, s)
        for m, (p, s) in preds_te.items()
    }

    # Model selection STRICTLY on validation RMSE
    candidates = (
        "damped_anomaly_persistence",
        "ar_arima_per_unit",
        "regularized_regression_panel",
        "hist_gradient_boosting_panel",
    )
    selected_model = min(candidates, key=lambda m: val_metrics[m]["rmse"])
    best_baseline_test_rmse = min(
        test_metrics["persistence"]["rmse"],
        test_metrics["seasonal_climatology"]["rmse"],
    )
    beats_both_baselines_test = (
        test_metrics[selected_model]["rmse"] < best_baseline_test_rmse
    )

    # Per-unit test status & regional breakdown for the selected model
    sel_te_pred, sel_sigma = preds_te[selected_model]
    per_unit_status: dict[str, dict[str, Any]] = {}
    prov_beaten = 0
    basin_beaten = 0
    for u in valid_units:
        mu = u_te == u
        uid = str(unit_ids[u])
        utype = str(unit_types[u])
        if int(np.count_nonzero(mu)) < 12:
            per_unit_status[uid] = {
                "unit_type": utype,
                "status": "VALIDATION_DATA_INSUFFICIENT",
            }
            continue
        m_sel = _compute_forecast_metrics(
            y_te[mu], sel_te_pred[mu], c_te[mu], p_te[mu], sel_sigma
        )
        rmse_base = min(
            float(np.sqrt(np.mean((p_te[mu] - y_te[mu]) ** 2))),
            float(np.sqrt(np.mean((c_te[mu] - y_te[mu]) ** 2))),
        )
        beat_u = m_sel["rmse"] < rmse_base
        st_u = "TRAINED_RESEARCH" if beat_u else "BASELINE_NOT_BEATEN"
        if beat_u and utype == "PROVINCE":
            prov_beaten += 1
        if beat_u and utype == "BASIN":
            basin_beaten += 1
        per_unit_status[uid] = {
            "unit_type": utype,
            "status": st_u,
            "calibration": "NOT_CALIBRATED",
            "rmse": m_sel["rmse"],
            "msess_vs_clim": m_sel["msess_vs_climatology"],
            "drought_csi": m_sel["drought_csi"],
        }
    for uid, reason in insufficient_units.items():
        per_unit_status[uid] = {"status": reason, "calibration": "NOT_CALIBRATED"}

    return {
        "product_id": product_id,
        "horizon_months": horizon_l,
        "scale_k": scale_k,
        "embargo_months": split["embargo_months"],
        "val_start_ym": split["val_start_ym"],
        "test_start_ym": split["test_start_ym"],
        "n_train_samples": int(len(y_tr)),
        "n_val_samples": int(len(y_va)),
        "n_test_samples": int(len(y_te)),
        "valid_units_count": len(valid_units),
        "selected_model_val_only": selected_model,
        "ridge_alpha_val_selected": best_alpha,
        "gbr_cfg_val_selected": best_gbr_cfg,
        "beats_both_baselines_on_test": beats_both_baselines_test,
        "provinces_beating_baselines": prov_beaten,
        "basins_beating_baselines": basin_beaten,
        "validation_metrics": val_metrics,
        "independent_test_metrics": test_metrics,
        "per_unit_status": per_unit_status,
        "_artifacts": {
            "ridge_w": best_w,
            "ridge_b": best_b,
            "gbr": best_gbr,
            "x_te_sample": x_te[:256],
            "ridge_te_sample": ridge_te[:256],
            "gbr_te_sample": gbr_te[:256],
        },
    }


def _run_rolling_origin_backtest(
    series_2d: np.ndarray[Any, Any],
    ym: np.ndarray[Any, Any],
    *,
    horizon_l: int,
    scale_k: int,
) -> list[dict[str, Any]]:
    """Expanding-window rolling-origin backtest across 5 origins (2016..2020) with strict embargo."""
    years = np.array([int(str(s)[:4]) for s in ym], dtype=np.int32)
    months = np.array([int(str(s)[5:7]) for s in ym], dtype=np.int32)
    embargo = max(horizon_l, scale_k - 1)
    n_u = series_2d.shape[1]
    out: list[dict[str, Any]] = []

    for origin_year in (2016, 2017, 2018, 2019, 2020):
        idx_ori = int(np.where((years == origin_year) & (months == 1))[0][0])
        eval_start = idx_ori + embargo
        eval_end = min(len(ym), eval_start + 12)
        xs_tr: list[list[float]] = []
        ys_tr: list[float] = []
        xs_ev: list[list[float]] = []
        ys_ev: list[float] = []
        pers_ev: list[float] = []

        for t_tgt in range(12 + horizon_l, idx_ori):
            t_o = t_tgt - horizon_l
            ang = 2.0 * math.pi * float(months[t_tgt]) / 12.0
            sa, ca = math.sin(ang), math.cos(ang)
            for u in range(n_u):
                yv, l0, l1, l2 = (
                    series_2d[t_tgt, u],
                    series_2d[t_o, u],
                    series_2d[t_o - 1, u],
                    series_2d[t_o - 2, u],
                )
                if (
                    math.isfinite(yv)
                    and math.isfinite(l0)
                    and math.isfinite(l1)
                    and math.isfinite(l2)
                ):
                    xs_tr.append([float(l0), float(l1), float(l2), sa, ca])
                    ys_tr.append(float(yv))
        for t_tgt in range(eval_start, eval_end):
            t_o = t_tgt - horizon_l
            ang = 2.0 * math.pi * float(months[t_tgt]) / 12.0
            sa, ca = math.sin(ang), math.cos(ang)
            for u in range(n_u):
                yv, l0, l1, l2 = (
                    series_2d[t_tgt, u],
                    series_2d[t_o, u],
                    series_2d[t_o - 1, u],
                    series_2d[t_o - 2, u],
                )
                if (
                    math.isfinite(yv)
                    and math.isfinite(l0)
                    and math.isfinite(l1)
                    and math.isfinite(l2)
                ):
                    xs_ev.append([float(l0), float(l1), float(l2), sa, ca])
                    ys_ev.append(float(yv))
                    pers_ev.append(float(l0))

        w, b = _fit_ridge_closed(
            np.asarray(xs_tr, dtype=np.float64),
            np.asarray(ys_tr, dtype=np.float64),
            alpha=10.0,
        )
        y_e = np.asarray(ys_ev, dtype=np.float64)
        p_m = np.asarray(xs_ev, dtype=np.float64) @ w + b
        p_p = np.asarray(pers_ev, dtype=np.float64)
        out.append(
            {
                "origin_year": origin_year,
                "train_through_ym": str(ym[idx_ori - 1]),
                "eval_window": f"{ym[eval_start]}..{ym[eval_end - 1]}",
                "embargo_months": embargo,
                "n_eval_samples": int(len(y_e)),
                "panel_ridge_rmse": round(float(np.sqrt(np.mean((p_m - y_e) ** 2))), 4),
                "persistence_rmse": round(float(np.sqrt(np.mean((p_p - y_e) ** 2))), 4),
                "beats_persistence": bool(
                    np.sqrt(np.mean((p_m - y_e) ** 2))
                    < np.sqrt(np.mean((p_p - y_e) ** 2))
                ),
            }
        )
    return out


def run_dr_p2_national_training(
    *,
    work_dir: Path,
    dataset_npz_path: Path | None = None,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Execute full MODEL-03B DR-P2 national 81-province & 115-basin drought research training."""
    _enforce_thread_limits(max_cpu_threads)
    t0 = time.monotonic()

    if execution_mode != ExecutionMode.TRAINING_APPROVED:
        return {
            "status": "PRECHECK_ONLY_NO_EXECUTION",
            "product_id": "DR-P2",
            "lightgbm_blocked": True,
            "forecast_active": False,
            "official_warning": False,
        }

    set_deterministic_seed(random_seed)
    run_id = f"dr-p2-national-{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%SZ')}-{abs(hash((random_seed, 'drp2'))) % 0xFFFFFFFF:08x}"

    archive_audit: dict[str, Any] = {}
    dataset_meta: dict[str, Any] = {}
    if dataset_npz_path is None:
        archive_audit = audit_drought_v2_v3_archives()
        if not archive_audit["all_required_present"]:
            raise FileNotFoundError(
                f"Missing active DR V2/V3 archives: {archive_audit['missing_archives']}"
            )
        dataset_npz_path, pkg_sha, dataset_meta = (
            build_national_drought_regional_dataset(work_dir=work_dir)
        )
    else:
        pkg_sha = compute_sha256(dataset_npz_path)

    with np.load(dataset_npz_path, allow_pickle=False) as ds:
        ym = np.asarray(ds["ym"], dtype="U7")
        unit_ids = np.asarray(ds["unit_ids"], dtype="U16")
        unit_types = np.asarray(ds["unit_types"], dtype="U12")
        available_products = [p for p in PRODUCT_SPECS if p in ds.files]
        product_arrays = {
            p: np.asarray(ds[p], dtype=np.float64) for p in available_products
        }

    model_results: list[dict[str, Any]] = []
    npz_model_arrays: dict[str, np.ndarray[Any, Any]] = {}
    roundtrip_checks: list[
        tuple[str, np.ndarray[Any, Any], np.ndarray[Any, Any], np.ndarray[Any, Any]]
    ] = []

    for prod in available_products:
        k = int(PRODUCT_SPECS[prod]["k"])
        arr = product_arrays[prod]
        for h in HORIZONS:
            res_ph = _train_and_compare_six_models(
                arr,
                ym,
                product_id=prod,
                horizon_l=h,
                scale_k=k,
                unit_ids=unit_ids,
                unit_types=unit_types,
            )
            arts = res_ph.pop("_artifacts")
            tag = f"{prod.replace('-', '_')}_L{h}"
            npz_model_arrays[f"{tag}_ridge_w"] = arts["ridge_w"]
            npz_model_arrays[f"{tag}_ridge_b"] = np.array(
                [arts["ridge_b"]], dtype=np.float64
            )
            gbr: PureNumpyBinnedGBR = arts["gbr"]
            npz_model_arrays[f"{tag}_gbr_init"] = np.array(
                [gbr.init_pred, gbr.learning_rate], dtype=np.float64
            )
            npz_model_arrays[f"{tag}_gbr_feat"] = gbr.feat_indices
            npz_model_arrays[f"{tag}_gbr_thr"] = gbr.thresholds
            npz_model_arrays[f"{tag}_gbr_lv"] = gbr.left_values
            npz_model_arrays[f"{tag}_gbr_rv"] = gbr.right_values
            roundtrip_checks.append(
                (
                    tag,
                    arts["x_te_sample"],
                    arts["ridge_te_sample"],
                    arts["gbr_te_sample"],
                )
            )
            model_results.append(res_ph)

    # Rolling-origin backtest on primary SPI-3 (L=1 and L=3)
    rolling_bt: dict[str, Any] = {}
    if "SPI-3" in product_arrays:
        rolling_bt["SPI-3_L1"] = _run_rolling_origin_backtest(
            product_arrays["SPI-3"], ym, horizon_l=1, scale_k=3
        )
        rolling_bt["SPI-3_L3"] = _run_rolling_origin_backtest(
            product_arrays["SPI-3"], ym, horizon_l=3, scale_k=3
        )

    # Save pickle-free NPZ & verify reload parity <= 1e-6 across EVERY product/horizon
    models_root = (
        work_dir
        / ("test_fixtures" if is_test_fixture else "models")
        / "drought_national"
        / run_id
    )
    models_root.mkdir(parents=True, exist_ok=True)
    npz_path = models_root / "dr_p2_national_models.npz"
    npz_sha = SafeArtifactStore.save_npz(npz_model_arrays, npz_path)

    max_roundtrip_diff = 0.0
    with np.load(str(npz_path), allow_pickle=False) as loaded:
        for tag, x_s, orig_r, orig_g in roundtrip_checks:
            if x_s.shape[0] == 0:
                continue
            re_r = x_s @ loaded[f"{tag}_ridge_w"] + float(loaded[f"{tag}_ridge_b"][0])
            init_a = loaded[f"{tag}_gbr_init"]
            re_gbr = PureNumpyBinnedGBR(learning_rate=float(init_a[1]))
            re_gbr.init_pred = float(init_a[0])
            re_gbr.feat_indices = loaded[f"{tag}_gbr_feat"]
            re_gbr.thresholds = loaded[f"{tag}_gbr_thr"]
            re_gbr.left_values = loaded[f"{tag}_gbr_lv"]
            re_gbr.right_values = loaded[f"{tag}_gbr_rv"]
            re_g = re_gbr.predict(x_s)
            max_roundtrip_diff = max(
                max_roundtrip_diff,
                float(np.max(np.abs(re_r - orig_r))),
                float(np.max(np.abs(re_g - orig_g))),
            )
    if max_roundtrip_diff > 1e-6:
        raise RuntimeError(f"DR-P2 NPZ round-trip mismatch: {max_roundtrip_diff}")

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    # Compact summary table without per-unit dicts for quick reading + full JSON saved
    compact_table = [
        {
            "product_id": r["product_id"],
            "horizon_months": r["horizon_months"],
            "embargo_months": r["embargo_months"],
            "selected_model_val_only": r["selected_model_val_only"],
            "beats_both_baselines_on_test": r["beats_both_baselines_on_test"],
            "provinces_beating_baselines": r["provinces_beating_baselines"],
            "basins_beating_baselines": r["basins_beating_baselines"],
            "selected_test_metrics": r["independent_test_metrics"][
                r["selected_model_val_only"]
            ],
            "persistence_test_rmse": r["independent_test_metrics"]["persistence"][
                "rmse"
            ],
            "climatology_test_rmse": r["independent_test_metrics"][
                "seasonal_climatology"
            ]["rmse"],
        }
        for r in model_results
    ]

    study_report: dict[str, Any] = {
        "run_id": run_id,
        "product_id": "DR-P2",
        "scope": "National 81 Provinces + 115 HydroBASINS L6 Research Basins (SEPARATED from preserved DR-P1)",
        "execution_venue": "LOCAL_ISOLATED_CPU",
        "max_cpu_threads": max_cpu_threads,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "dataset_sha256": pkg_sha,
        "model_artifact_sha256": npz_sha,
        "roundtrip_max_abs_diff": max_roundtrip_diff,
        "archive_audit": archive_audit,
        "dataset_meta": dataset_meta,
        "dr_p1_overlap_disclosure": (
            "The 2021-2025 independent test window was previously evaluated on national-mean SPI-3 in DR-P1; "
            "it is NOT a brand-new post-2025 prospective holdout. True prospective verification requires post-2025 data."
        ),
        "compact_results_table": compact_table,
        "rolling_origin_backtest": rolling_bt,
        "detailed_model_results": model_results,
        "scientific_boundaries": {
            "dr_p1_preserved": True,
            "era5_run_loop_untouched": True,
            "new_external_download_bytes": 0,
            "lightgbm_blocked": True,
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
        },
    }

    report_path = models_root / "dr_p2_national_study_results.json"
    SafeArtifactStore.save_json(study_report, report_path)

    exp_dir = work_dir / "experiments" / run_id
    exp_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = exp_dir / "artifact_manifest.json"
    SafeArtifactStore.save_json(
        {
            "model_id": "DR-P2-NATIONAL-81PROV-115BASIN",
            "hazard": "drought",
            "version": "model03b-drp2.v1",
            "run_id": run_id,
            "dataset_sha256": pkg_sha,
            "artifact_sha256": npz_sha,
            "roundtrip_max_abs_diff": max_roundtrip_diff,
            "products": available_products,
            "horizons_months": list(HORIZONS),
            "n_units": int(len(unit_ids)),
            "lifecycle_status": "TRAINED_RESEARCH",
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
            "lightgbm_blocked": True,
            "frontend_or_api_activation": False,
        },
        manifest_path,
    )
    SafeArtifactStore.save_json(
        {
            "venue": "LOCAL_ISOLATED_CPU",
            "max_cpu_threads": max_cpu_threads,
            "peak_rss_mib": peak_rss,
            "wall_time_seconds": wall_s,
            "gpu_used": False,
        },
        exp_dir / "resource_usage.json",
    )
    (exp_dir / "MODEL_CARD.md").write_text(
        f"# Model Card — DR-P2 National 81 Provinces & 115 Basins ({run_id})\n\n"
        f"- **Products:** {', '.join(available_products)} × Horizons `{list(HORIZONS)}` months\n"
        f"- **Units:** `{int(np.sum(unit_types == 'PROVINCE'))}` provinces + `{int(np.sum(unit_types == 'BASIN'))}` basins\n"
        f"- **Dataset SHA-256:** `{pkg_sha}` · **Model NPZ SHA-256:** `{npz_sha}` (`allow_pickle=False`, parity `{max_roundtrip_diff}`)\n"
        f"- **Peak OS RSS / Wall Time:** `{peak_rss} MiB` / `{wall_s} s` (`<= 2` CPU threads)\n"
        f"- **Boundaries:** `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `lightgbm_blocked=true`.\n",
        encoding="utf-8",
    )

    return {
        "status": "COMPLETED_TEST_FIXTURE"
        if is_test_fixture
        else "COMPLETED_NATIONAL_DROUGHT_RESEARCH_RUN",
        "run_id": run_id,
        "dataset_sha256": pkg_sha,
        "artifact_sha256": npz_sha,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "roundtrip_max_abs_diff": max_roundtrip_diff,
        "compact_results_table": compact_table,
        "rolling_origin_backtest": rolling_bt,
        "manifest_path": str(manifest_path),
        "study_report_path": str(report_path),
        "study_report": study_report,
    }
