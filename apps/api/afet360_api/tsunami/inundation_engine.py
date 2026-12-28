"""TSUNAMI-5: Coastal Inundation Readiness Gate & Connected Low-Elevation Screening Engine.

Scientific boundaries enforced:
- Physical hydrodynamic coastal inundation requires: (1) verified vertical datum
  transformation (LAT/MSL/EGM2008/TUDKA-99), (2) bare-earth high-res coastal DTM
  (NOT 30 m Copernicus DSM), (3) high-res nearshore harbor bathymetry, and (4) a
  verified nonlinear wetting/drying solver.
- When any of these inputs is absent, physical inundation status MUST be
  `INUNDATION_MODEL_BLOCKED_INPUTS` — NEVER merge unverified datums or claim DSM
  bathtub contours as physical tsunami inundation!
- Any coastal elevation screening product MUST enforce hydraulic connectivity to
  the sea (excluding isolated inland low-lying depressions), MUST be labeled as
  `CONNECTED_LOW_ELEVATION_COASTAL_SCREENING_NOT_HYDRODYNAMIC_INUNDATION`, and
  NEVER presented as an official tsunami hazard zone or evacuation zone.
"""

from __future__ import annotations

from collections import deque
from typing import Any

import numpy as np

INUNDATION_MODEL_BLOCKED_INPUTS = "INUNDATION_MODEL_BLOCKED_INPUTS"
SCREENING_PRODUCT_CLASS = (
    "CONNECTED_LOW_ELEVATION_COASTAL_SCREENING_NOT_HYDRODYNAMIC_INUNDATION"
)

INUNDATION_PREREQUISITE_GATES: tuple[dict[str, Any], ...] = (
    {
        "gate_id": "verified_vertical_datum_transformation",
        "required_for_physical_inundation": True,
        "satisfied": False,
        "status": "BLOCKED_NO_VERIFIED_DATUM_ARTIFACT",
        "detail": "GEBCO (MSL), EMODnet (LAT), and Copernicus GLO-30 (EGM2008) lack verified transformation grids; seamless topo-bathymetry NOT built.",
    },
    {
        "gate_id": "bare_earth_coastal_lidar_dtm",
        "required_for_physical_inundation": True,
        "satisfied": False,
        "status": "BLOCKED_DSM_ONLY_NO_OPEN_LIDAR_DTM",
        "detail": "Copernicus DEM GLO-30 is a 30 m DSM containing buildings and vegetation bias, not bare-earth DTM.",
    },
    {
        "gate_id": "high_resolution_nearshore_harbor_bathymetry",
        "required_for_physical_inundation": True,
        "satisfied": False,
        "status": "BLOCKED_INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION",
        "detail": "EMODnet (~87-93 m) and GEBCO (~350-364 m) cannot resolve Sigacik/Bodrum marinas or Bosphorus/Dardanelles channels.",
    },
    {
        "gate_id": "nonlinear_wetting_drying_solver",
        "required_for_physical_inundation": True,
        "satisfied": False,
        "status": "DYNAMIC_SOLVER_NOT_RUN",
        "detail": "TSUNAMI-4 reference solver is linear SWE without nonlinear wetting/drying or Manning bottom friction.",
    },
)


def evaluate_inundation_model_readiness() -> dict[str, Any]:
    """Fail-closed readiness evaluation for physical tsunami coastal inundation modeling."""
    all_met = all(g["satisfied"] for g in INUNDATION_PREREQUISITE_GATES)
    return {
        "inundation_model_status": (
            "READY_FOR_PILOT_INUNDATION_RESEARCH"
            if all_met
            else INUNDATION_MODEL_BLOCKED_INPUTS
        ),
        "seamless_topo_bathymetry_merged": False,
        "copernicus_dsm_treated_as_bare_earth_dtm": False,
        "validated_inundation_prediction": False,
        "official_tsunami_hazard_zone": False,
        "official_evacuation_zone": False,
        "gates": list(INUNDATION_PREREQUISITE_GATES),
    }


def compute_hydraulically_connected_coastal_screening(
    dsm_elevation_m: np.ndarray,
    *,
    threshold_m: float,
    cell_area_km2: float,
    sea_level_seed_max_m: float = 0.05,
) -> dict[str, Any]:
    """8-connected hydraulic connectivity screening from sea cells (z <= sea_level_seed_max_m)
    into coastal land cells (sea_level_seed_max_m < z <= threshold_m).

    Strictly EXCLUDES disconnected inland low-lying depressions (never counts them as
    tsunami inundation!). Strictly labeled non-hydrodynamic screening ONLY.
    """
    z = np.asarray(dsm_elevation_m, dtype=np.float64)
    ny, nx = z.shape
    finite = np.isfinite(z)
    sea_mask = finite & (z <= sea_level_seed_max_m)
    candidate_land = finite & (z > sea_level_seed_max_m) & (z <= threshold_m)

    visited = np.zeros((ny, nx), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    # Seed BFS from all sea cells adjacent to candidate_land
    sea_rows, sea_cols = np.where(sea_mask)
    for r, c in zip(sea_rows.tolist(), sea_cols.tolist()):
        visited[r, c] = True
        # Only enqueue coastal sea cells that touch at least one candidate_land neighbor
        r0, r1 = max(0, r - 1), min(ny, r + 2)
        c0, c1 = max(0, c - 1), min(nx, c + 2)
        if np.any(candidate_land[r0:r1, c0:c1]):
            q.append((r, c))

    connected_land = np.zeros((ny, nx), dtype=bool)
    while q:
        r, c = q.popleft()
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < ny and 0 <= nc < nx and not visited[nr, nc] and candidate_land[nr, nc]:
                    visited[nr, nc] = True
                    connected_land[nr, nc] = True
                    q.append((nr, nc))

    disconnected_low_land = candidate_land & (~connected_land)
    conn_count = int(np.count_nonzero(connected_land))
    disc_count = int(np.count_nonzero(disconnected_low_land))

    return {
        "product_class": SCREENING_PRODUCT_CLASS,
        "physical_inundation_model_status": INUNDATION_MODEL_BLOCKED_INPUTS,
        "is_hydrodynamic_inundation_model": False,
        "is_official_hazard_zone": False,
        "is_official_evacuation_zone": False,
        "dsm_bias_disclosed": True,
        "vertical_datum": "EGM2008_ORTHOMETRIC_DSM_UNTRANSFORMED",
        "threshold_m": threshold_m,
        "connected_low_land_cells": conn_count,
        "connected_low_land_area_km2": round(conn_count * cell_area_km2, 4),
        "excluded_disconnected_inland_low_cells": disc_count,
        "excluded_disconnected_inland_low_area_km2": round(disc_count * cell_area_km2, 4),
        "flow_velocity_m_s": None,  # Cannot be derived from static elevation screening!
        "runup_hydrodynamic_m": None,
    }
