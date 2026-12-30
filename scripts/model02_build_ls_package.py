"""Build the verified local Rize LS-P1 slope-unit PU dataset package (allow_pickle=False).

Reads verified local LS-3/LS-4 archives strictly read-only:
- rize_pilot_slope_units_v1.geojson (4,430 unique slope units, EPSG:4326 -> EPSG:32637)
- 12 verified 30 m terrain COGs (exact pixel-level zonal means, nodata=-9999.0 excluded)
- 8 verified ISRIC SoilGrids 2.0 250 m mean rasters (<=0 zero-coded water/missing -> NaN)
- Zenodo 15017591 Rize pilot landslide polygons (CC BY 4.0; 1,204 intersecting polygons ->
  43 unique positive slope units, 4,387 unlabeled slope units, negative_label_count=0)

Computes connected-component landslide_group_id so multi-slope-unit landslides (112)
never split across spatial CV folds. Writes compact allow_pickle=False NPZ + JSON manifest
+ SHA-256 sidecars under .local/model02_packages/.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.features import rasterize
from shapely import make_valid  # type: ignore[import-untyped]
from shapely.geometry import shape  # type: ignore[import-untyped]
from shapely.ops import transform  # type: ignore[import-untyped]
from shapely.strtree import STRtree  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parent.parent
API_ROOT = REPO_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from afet360_api.landslide.terrain_pipeline import (  # type: ignore[import-untyped]  # noqa: E402
    read_esri_shapefile_polygons,
)

DEFAULT_LANDSLIDE_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360\.local\landslide")
DEFAULT_OUT_DIR = REPO_ROOT / ".local" / "model02_packages"

GEOJSON_TERRAIN_FEATURES: tuple[str, ...] = (
    "slope_mean_deg",
    "slope_std_deg",
    "slope_max_deg",
    "elevation_mean_m",
    "elevation_min_m",
    "elevation_max_m",
    "relief_m",
    "aspect_circular_variance",
    "area_km2",
)

TERRAIN_COG_FEATURES: tuple[tuple[str, str], ...] = (
    ("tri_mean_m", "tri_30m.cog.tif"),
    ("tpi_mean_m", "tpi_30m.cog.tif"),
    ("twi_mean", "twi_30m.cog.tif"),
    ("spi_mean", "spi_30m.cog.tif"),
    ("sca_mean", "sca_30m.cog.tif"),
    ("plan_curvature_mean", "plan_curvature_30m.cog.tif"),
    ("profile_curvature_mean", "profile_curvature_30m.cog.tif"),
    ("relative_relief_5x5_mean_m", "relative_relief_5x5_30m.cog.tif"),
    ("drainage_distance_mean_m", "drainage_distance_30m.cog.tif"),
    ("drainage_density_mean", "drainage_density_30m.cog.tif"),
    ("northness_mean", "northness_30m.cog.tif"),
    ("eastness_mean", "eastness_30m.cog.tif"),
)

SOILGRIDS_FEATURES: tuple[tuple[str, str], ...] = (
    ("soil_clay_0_5cm", "clay_0-5cm_mean.tif"),
    ("soil_clay_30_60cm", "clay_30-60cm_mean.tif"),
    ("soil_sand_0_5cm", "sand_0-5cm_mean.tif"),
    ("soil_sand_30_60cm", "sand_30-60cm_mean.tif"),
    ("soil_silt_0_5cm", "silt_0-5cm_mean.tif"),
    ("soil_silt_30_60cm", "silt_30-60cm_mean.tif"),
    ("soil_bdod_0_5cm", "bdod_0-5cm_mean.tif"),
    ("soil_bdod_30_60cm", "bdod_30-60cm_mean.tif"),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if ra < rb:
                self.parent[rb] = ra
            else:
                self.parent[ra] = rb


def build_ls_rize_package(
    landslide_root: Path = DEFAULT_LANDSLIDE_ROOT,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> dict[str, Any]:
    """Audit Rize LS-3/LS-4 archives and build allow_pickle=False NPZ + JSON manifest."""
    su_path = landslide_root / "terrain" / "processed" / "rize_ebs_pilot_v1" / "rize_pilot_slope_units_v1.geojson"
    fp_path = landslide_root / "terrain" / "processed" / "rize_ebs_pilot_v1" / "rize_pilot_footprint_enrichment_v1.json"
    pipe_manifest = landslide_root / "terrain" / "manifests" / "rize_pilot_pipeline_manifest.json"
    zenodo_zip = landslide_root / "quarantine" / "zenodo_15017591" / "Turkiye_Eastern_Black_Sea_LSE_Database.zip"
    zenodo_dir = landslide_root / "quarantine" / "zenodo_15017591" / "extracted" / "Black_Sea_LS_Database"
    terrain_dir = landslide_root / "terrain" / "processed" / "rize_ebs_pilot_v1"
    soil_dir = landslide_root / "quarantine" / "soilgrids_2_0_ebs_pilot"

    for req in (su_path, fp_path, pipe_manifest, zenodo_zip, zenodo_dir):
        if not req.exists():
            raise FileNotFoundError(f"Required verified Rize LS-3/LS-4 artifact missing: {req}")

    source_hashes = {
        "rize_pilot_slope_units_v1_geojson": {
            "size_bytes": su_path.stat().st_size,
            "sha256": sha256_file(su_path),
            "license": "Copernicus DEM Licence (derived candidate slope units)",
        },
        "rize_pilot_footprint_enrichment_v1_json": {
            "size_bytes": fp_path.stat().st_size,
            "sha256": sha256_file(fp_path),
            "license": "CC BY 4.0 + Copernicus DEM Licence",
        },
        "rize_pilot_pipeline_manifest_json": {
            "size_bytes": pipe_manifest.stat().st_size,
            "sha256": sha256_file(pipe_manifest),
        },
        "zenodo_15017591_zip": {
            "size_bytes": zenodo_zip.stat().st_size,
            "sha256": sha256_file(zenodo_zip),
            "license": "CC BY 4.0 (Comert et al., 2025)",
        },
    }

    gj = json.loads(su_path.read_text(encoding="utf-8"))
    feats = gj["features"]
    n_su = len(feats)
    tr4326_to_32637 = Transformer.from_crs("EPSG:4326", "EPSG:32637", always_xy=True)

    unit_ids: list[str] = []
    geoms_4326: list[Any] = []
    geoms_32637: list[Any] = []
    x_m = np.empty(n_su, dtype=np.float64)
    y_m = np.empty(n_su, dtype=np.float64)
    rep_lon = np.empty(n_su, dtype=np.float64)
    rep_lat = np.empty(n_su, dtype=np.float64)
    geom_type_counts: Counter[str] = Counter()
    invalid_su_count = 0

    for idx, feat in enumerate(feats):
        props = feat["properties"]
        unit_ids.append(str(props["unit_id"]))
        g4326 = shape(feat["geometry"])
        geom_type_counts[g4326.geom_type] += 1
        if not g4326.is_valid:
            invalid_su_count += 1
            g4326 = make_valid(g4326)
        geoms_4326.append(g4326)
        rp = g4326.representative_point()
        rep_lon[idx] = float(rp.x)
        rep_lat[idx] = float(rp.y)
        g37 = transform(tr4326_to_32637.transform, g4326)
        geoms_32637.append(g37)
        c37 = g37.centroid
        x_m[idx] = float(c37.x)
        y_m[idx] = float(c37.y)

    # 1. Intersect Zenodo 15017591 polygons with slope units (strictly PU: P vs U, negative_label_count=0)
    su_tree = STRtree(geoms_32637)
    uf = _UnionFind(n_su)
    pos_counts = np.zeros(n_su, dtype=np.int32)
    ep_counts: Counter[str] = Counter()
    unique_wkb: set[bytes] = set()
    dup_wkb_count = 0
    multi_su_landslides = 0
    invalid_ls_repaired = 0
    total_intersecting_ls = 0

    for shp in sorted(zenodo_dir.rglob("*_poly.shp")):
        ep = shp.parent.name
        prj_txt = shp.with_suffix(".prj").read_text(encoding="utf-8") if shp.with_suffix(".prj").is_file() else ""
        src_crs = CRS.from_wkt(prj_txt) if prj_txt else CRS.from_epsg(4326)
        tr_src = None if src_crs.to_epsg() == 32637 else Transformer.from_crs(src_crs, "EPSG:32637", always_xy=True)
        for _rec_num, poly in read_esri_shapefile_polygons(shp):
            if poly.is_empty:
                continue
            g37 = transform(tr_src.transform, poly) if tr_src is not None else poly
            if not g37.is_valid:
                invalid_ls_repaired += 1
                g37 = make_valid(g37)
            hits = [int(i) for i in su_tree.query(g37, predicate="intersects")]
            if not hits:
                continue
            total_intersecting_ls += 1
            ep_counts[ep] += 1
            wkb = g37.wkb
            if wkb in unique_wkb:
                dup_wkb_count += 1
            else:
                unique_wkb.add(wkb)
            if len(hits) > 1:
                multi_su_landslides += 1
                for other in hits[1:]:
                    uf.union(hits[0], other)
            for h in hits:
                pos_counts[h] += 1

    positive_mask = (pos_counts > 0).astype(np.int8)
    landslide_group_id = np.array([uf.find(i) for i in range(n_su)], dtype=np.int32)

    # 2. Extract 29 real features (9 GeoJSON + 12 30m COG zonal means + 8 SoilGrids 250m)
    feature_names: list[str] = []
    feature_cols: list[np.ndarray[Any, Any]] = []

    for fname in GEOJSON_TERRAIN_FEATURES:
        col = np.array(
            [float(f["properties"][fname]) if f["properties"].get(fname) is not None else np.nan for f in feats],
            dtype=np.float64,
        )
        feature_names.append(fname)
        feature_cols.append(col)

    # Rasterize slope units (1..n_su) once on the exact 30m EPSG:32637 grid
    ref_cog = terrain_dir / "slope_deg_30m.cog.tif"
    with rasterio.open(ref_cog) as ref_ds:
        out_shape = (int(ref_ds.height), int(ref_ds.width))
        ref_transform = ref_ds.transform

    label_grid = rasterize(
        ((geoms_32637[i], i + 1) for i in range(n_su)),
        out_shape=out_shape,
        transform=ref_transform,
        fill=0,
        dtype="int32",
    )
    flat_labels = label_grid.ravel()
    in_su_mask = flat_labels > 0
    valid_su_labels = flat_labels[in_su_mask]

    for fname, cog_name in TERRAIN_COG_FEATURES:
        cog_path = terrain_dir / cog_name
        with rasterio.open(cog_path) as ds:
            arr = ds.read(1).astype(np.float64).ravel()[in_su_mask]
            nodata = ds.nodata
        ok = np.isfinite(arr)
        if nodata is not None:
            ok &= arr != float(nodata)
        sums = np.bincount(valid_su_labels[ok], weights=arr[ok], minlength=n_su + 1)[1:]
        cnts = np.bincount(valid_su_labels[ok], minlength=n_su + 1)[1:]
        means = np.where(cnts > 0, sums / np.maximum(cnts, 1), np.nan)
        feature_names.append(fname)
        feature_cols.append(means.astype(np.float64))

    # SoilGrids 2.0 250m (EPSG:4326) interior representative point sampling; <=0 coded as NaN!
    coords_4326 = list(zip(rep_lon.tolist(), rep_lat.tolist(), strict=True))
    for fname, tif_name in SOILGRIDS_FEATURES:
        tif_path = soil_dir / tif_name
        with rasterio.open(tif_path) as ds:
            sampled = np.array([float(v[0]) for v in ds.sample(coords_4326)], dtype=np.float64)
        # LS-3R verified: SoilGrids zero-coded pixels are water or missing, NEVER real 0
        sampled = np.where((sampled > 0.0) & np.isfinite(sampled), sampled, np.nan)
        feature_names.append(fname)
        feature_cols.append(sampled)

    features = np.column_stack(feature_cols).astype(np.float64)
    fill_rates = {
        fname: round(float(np.mean(np.isfinite(features[:, j]))) * 100.0, 2)
        for j, fname in enumerate(feature_names)
    }

    provenance = {
        "package_version": "ls_p1_rize_slope_units_v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "geographic_scope": "Rize pilot only (EPSG:32637, 50.81 km x 44.26 km); NOT national Turkey",
        "crs_source_slope_units": "EPSG:4326",
        "crs_projected_analysis": "EPSG:32637",
        "slope_unit_audit": {
            "total_slope_units": n_su,
            "unique_unit_ids": len(set(unit_ids)),
            "invalid_geometries_repaired": invalid_su_count,
            "geometry_types": dict(geom_type_counts),
        },
        "landslide_inventory_audit": {
            "source": "Zenodo 15017591 (Comert et al., 2025, CC BY 4.0)",
            "reported_in_pilot_dem_bounds": 1211,
            "intersecting_slope_units_polygons": total_intersecting_ls,
            "unassigned_sliver_boundary_polygons": 1211 - total_intersecting_ls,
            "unique_wkb_geometries": len(unique_wkb),
            "duplicate_wkb_geometries": dup_wkb_count,
            "invalid_geometries_repaired_across_10206": invalid_ls_repaired,
            "multi_slope_unit_landslides": multi_su_landslides,
            "episode_breakdown": dict(ep_counts),
            "unique_positive_slope_units": int(np.sum(positive_mask == 1)),
            "unlabeled_slope_units": int(np.sum(positive_mask == 0)),
            "negative_label_count": 0,
        },
        "feature_fill_rates_pct": fill_rates,
        "source_archives": source_hashes,
        "scientific_boundaries": {
            "positive_unlabeled_only": True,
            "negative_label_count": 0,
            "forecast_active": False,
            "official_warning": False,
            "calibration_status": "NOT_CALIBRATED",
            "national_generalization_allowed": False,
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    npz_path = out_dir / "ls_p1_rize_slope_units_v1.npz"
    manifest_path = out_dir / "ls_p1_rize_slope_units_v1_manifest.json"
    prov_str = json.dumps(provenance, sort_keys=True, ensure_ascii=False)

    arrays: dict[str, np.ndarray[Any, Any]] = {
        "unit_ids": np.array(unit_ids, dtype="U32"),
        "features": features,
        "feature_names": np.array(feature_names, dtype="U48"),
        "positive_mask": positive_mask,
        "landslide_polygon_counts": pos_counts,
        "landslide_group_id": landslide_group_id,
        "x_coords_m": x_m,
        "y_coords_m": y_m,
        "provenance_json": np.array([prov_str], dtype=f"U{len(prov_str) + 16}"),
    }
    save_fn: Any = np.savez_compressed
    save_fn(str(npz_path), **arrays)

    # Verify allow_pickle=False round-trip
    with np.load(str(npz_path), allow_pickle=False) as check:
        assert check["features"].shape == (n_su, len(feature_names))
        assert int(np.sum(check["positive_mask"] == 1)) == int(np.sum(positive_mask == 1))

    npz_sha = sha256_file(npz_path)
    (out_dir / f"{npz_path.name}.sha256").write_text(f"{npz_sha}  {npz_path.name}\n", encoding="utf-8")

    manifest = {
        "package_filename": npz_path.name,
        "package_size_bytes": npz_path.stat().st_size,
        "package_sha256": npz_sha,
        "allow_pickle": False,
        "n_slope_units": n_su,
        "n_features": len(feature_names),
        "n_positive_slope_units": int(np.sum(positive_mask == 1)),
        "n_unlabeled_slope_units": int(np.sum(positive_mask == 0)),
        "negative_label_count": 0,
        "provenance": provenance,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    m_sha = sha256_file(manifest_path)
    (out_dir / f"{manifest_path.name}.sha256").write_text(f"{m_sha}  {manifest_path.name}\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    res = build_ls_rize_package()
    print(
        json.dumps(
            {
                "package_filename": res["package_filename"],
                "package_size_bytes": res["package_size_bytes"],
                "package_sha256": res["package_sha256"],
                "n_slope_units": res["n_slope_units"],
                "n_features": res["n_features"],
                "n_positive_slope_units": res["n_positive_slope_units"],
                "n_unlabeled_slope_units": res["n_unlabeled_slope_units"],
                "feature_fill_rates_pct": res["provenance"]["feature_fill_rates_pct"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
