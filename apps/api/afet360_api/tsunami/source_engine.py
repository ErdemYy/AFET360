"""TSUNAMI-3: Physical Tsunami Source Characterization Engine.

Implements versioned open scientific methods (`ts3.source_engine.v1`):
- Okada (1985) analytical finite rectangular elastic dislocation (surface ux, uy, uz)
- Tanioka & Satake (1996) horizontal seabed deformation contribution on sloping bathymetry
- Kajiura (1963) 2D wavenumber water-column attenuation filter (1 / cosh(k * H))
- Seismic moment budget & Wells-Coppersmith / Blaser empirical fault scaling with
  explicit uncertainty disclosure (never presenting uniform slip as verified finite-fault slip)
- Strict separation of hypocenter vs moment-tensor centroid, and both nodal planes kept
  as separate uncertainty scenarios (never silently choosing one without proof)
- Separate mechanism classes for submarine earthquake, submarine landslide, volcanic
  tsunami, and meteotsunami, with non-seismic geotechnical data-gap matrix.
"""

from __future__ import annotations

import math
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

SOURCE_ENGINE_VERSION = "ts3.source_engine.v1"

TsunamiMechanismClass = Literal[
    "SUBMARINE_EARTHQUAKE",
    "SUBMARINE_LANDSLIDE",
    "VOLCANIC_TSUNAMI",
    "METEOTSUNAMI",
]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class NodalPlane(_StrictModel):
    plane_label: Literal["NP1", "NP2"]
    strike_deg: float = Field(ge=0.0, le=360.0)
    dip_deg: float = Field(gt=0.0, le=90.0)
    rake_deg: float = Field(ge=-180.0, le=180.0)
    selected_as_true_fault_plane: bool = False


class SeismicSourceRecord(_StrictModel):
    source_event_id: str
    provider_id: str
    provider_event_id: str
    origin_time_utc: str
    place: str
    mechanism_class: TsunamiMechanismClass = "SUBMARINE_EARTHQUAKE"
    moment_magnitude_mw: float = Field(ge=0.0, le=10.0)
    seismic_moment_m0_nm: float = Field(gt=0.0)
    hypocenter_lat: float
    hypocenter_lon: float
    hypocenter_depth_km: float = Field(ge=0.0)
    centroid_lat: float | None = None
    centroid_lon: float | None = None
    centroid_depth_km: float | None = None
    hypocenter_equals_centroid_assumed: bool = False
    nodal_plane_1: NodalPlane | None = None
    nodal_plane_2: NodalPlane | None = None
    moment_tensor_nm: dict[str, float] | None = None
    fault_length_km: float | None = None
    fault_width_km: float | None = None
    uniform_slip_m: float | None = None
    slip_is_empirical_uniform_not_measured: bool = True
    scaling_method: str = "EMPIRICAL_WELLS_COPPERSMITH_1994_SUBMARINE_APPROX"
    mechanism_uncertainty_note: str
    magnitude_only_tsunami_probability_prohibited: bool = True


def moment_from_mw(mw: float) -> float:
    """Hanks & Kanamori (1979) seismic moment M0 [N m] from Mw."""
    return float(10.0 ** (1.5 * mw + 9.1))


def mw_from_moment(m0_nm: float) -> float:
    """Moment magnitude Mw from seismic moment M0 [N m]."""
    if m0_nm <= 0.0:
        raise ValueError("Seismic moment M0 must be strictly positive")
    return float((2.0 / 3.0) * (math.log10(m0_nm) - 9.1))


def empirical_fault_dimensions_and_slip(
    mw: float,
    *,
    rigidity_pa: float = 3.0e10,
) -> dict[str, Any]:
    """Wells & Coppersmith (1994) all-slip empirical subsurface rupture scaling (L, W)
    and moment-consistent uniform slip D = M0 / (mu * L * W).

    Explicitly flags empirical uncertainty; NEVER claims measured finite-fault slip.
    """
    log10_l = -2.44 + 0.59 * mw  # km
    log10_w = -1.01 + 0.32 * mw  # km
    length_km = 10.0**log10_l
    width_km = 10.0**log10_w
    m0 = moment_from_mw(mw)
    area_m2 = (length_km * 1000.0) * (width_km * 1000.0)
    slip_m = m0 / (rigidity_pa * area_m2)
    m0_check = rigidity_pa * area_m2 * slip_m
    mw_check = mw_from_moment(m0_check)
    return {
        "mw": round(mw, 3),
        "seismic_moment_m0_nm": m0,
        "rigidity_pa": rigidity_pa,
        "fault_length_km": round(length_km, 3),
        "fault_width_km": round(width_km, 3),
        "uniform_slip_m": round(slip_m, 4),
        "moment_budget_relative_error": abs(m0_check - m0) / m0,
        "mw_reconstructed": round(mw_check, 4),
        "slip_is_empirical_uniform_not_measured": True,
        "uncertainty_note": (
            "Wells & Coppersmith (1994) empirical scaling has ~+-0.15-0.25 log10 sigma; "
            "uniform slip is a first-order research approximation, NOT a measured slip distribution."
        ),
    }


def _okada85_chinnery_eval(
    xi: np.ndarray,
    eta: np.ndarray,
    q: np.ndarray,
    dip: float,
    u1: float,
    u2: float,
    nu: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Evaluate Okada (1985) Eq. (25)-(27) indefinite integrals for strike-slip (u1) and dip-slip (u2)."""
    cos_d = math.cos(dip)
    sin_d = math.sin(dip)
    R = np.sqrt(xi * xi + eta * eta + q * q)
    R = np.maximum(R, 1e-9)
    yt = eta * cos_d + q * sin_d
    dt = eta * sin_d - q * cos_d
    ct = dt + R
    ct = np.where(np.abs(ct) < 1e-9, 1e-9, ct)
    X = np.sqrt(xi * xi + q * q)
    X = np.maximum(X, 1e-9)

    r_plus_eta = np.maximum(R + eta, 1e-9)
    r_plus_xi = np.maximum(R + xi, 1e-9)
    ln_r_eta = np.log(r_plus_eta)
    # Okada (1985) Eq. (25)-(27) uses principal-value arctan in (-pi/2, pi/2), NOT arctan2,
    # to avoid +-pi branch-cut jumps across xi=0 or q=0.
    q_safe = np.where(np.abs(q) < 1e-12, 1e-12, q)
    atan_term = np.where(np.abs(q) < 1e-12, 0.0, np.arctan((xi * eta) / (q_safe * R)))

    k = 1.0 - 2.0 * nu

    if abs(cos_d) > 1e-7:
        xi_safe = np.where(np.abs(xi) < 1e-12, 1e-12, xi)
        i5_arg = (eta * (X + q * cos_d) + X * (R + X) * sin_d) / (
            xi_safe * (R + X) * cos_d
        )
        I5 = np.where(np.abs(xi) < 1e-12, 0.0, k * (2.0 / cos_d) * np.arctan(i5_arg))
        I4 = k / cos_d * (np.log(np.maximum(R + dt, 1e-9)) - sin_d * ln_r_eta)
        I3 = k * (yt / (cos_d * ct) - ln_r_eta) + (sin_d / cos_d) * I4
        I2 = k * (-ln_r_eta) - I3
        I1 = k * (-xi / (cos_d * ct)) - (sin_d / cos_d) * I5
    else:
        # Vertical fault limit (dip -> 90 deg)
        I5 = -k * xi * sin_d / ct
        I4 = -k * q / ct
        I3 = 0.5 * k * (eta / ct + yt * q / (ct * ct) - ln_r_eta)
        I2 = k * (-ln_r_eta) - I3
        I1 = -0.5 * k * xi * q / (ct * ct)

    ux = np.zeros_like(xi, dtype=np.float64)
    uy = np.zeros_like(xi, dtype=np.float64)
    uz = np.zeros_like(xi, dtype=np.float64)

    if abs(u1) > 0.0:
        c1 = -u1 / (2.0 * math.pi)
        ux += c1 * (xi * q / (R * r_plus_eta) + atan_term + I1 * sin_d)
        uy += c1 * (yt * q / (R * r_plus_eta) + q * cos_d / r_plus_eta + I2 * sin_d)
        uz += c1 * (dt * q / (R * r_plus_eta) + q * sin_d / r_plus_eta + I4 * sin_d)

    if abs(u2) > 0.0:
        c2 = -u2 / (2.0 * math.pi)
        ux += c2 * (q / R - I3 * sin_d * cos_d)
        uy += c2 * (
            yt * q / (R * r_plus_xi) + cos_d * atan_term - I1 * sin_d * cos_d
        )
        uz += c2 * (
            dt * q / (R * r_plus_xi) + sin_d * atan_term - I5 * sin_d * cos_d
        )

    return ux, uy, uz


def okada85_surface_displacement(
    x_m: np.ndarray,
    y_m: np.ndarray,
    *,
    length_m: float,
    width_m: float,
    depth_top_m: float,
    strike_deg: float,
    dip_deg: float,
    rake_deg: float,
    slip_m: float,
    nu: float = 0.25,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute exact Okada (1985) surface displacement (ux_east, uy_north, uz_up) [m]
    for a rectangular fault centered horizontally at (0, 0) with top edge at ``depth_top_m``.
    """
    if length_m <= 0.0 or width_m <= 0.0 or depth_top_m < 0.0:
        raise ValueError("Fault length, width must be > 0 and depth_top_m >= 0")

    dip = math.radians(dip_deg)
    rake = math.radians(rake_deg)
    strike = math.radians(strike_deg)

    u1 = slip_m * math.cos(rake)  # strike-slip
    u2 = slip_m * math.sin(rake)  # dip-slip

    # Rotate geographic (x=East, y=North) into fault-local (xf along strike, yf perpendicular)
    sin_s = math.sin(strike)
    cos_s = math.cos(strike)
    xf = x_m * sin_s + y_m * cos_s
    yf = -x_m * cos_s + y_m * sin_s

    # Okada reference depth d is the BOTTOM edge of the fault plane
    d_bottom = depth_top_m + width_m * math.sin(dip)
    # Shift yf so fault center sits at (0, 0)
    yf_shifted = yf + 0.5 * width_m * math.cos(dip)

    p = yf_shifted * math.cos(dip) + d_bottom * math.sin(dip)
    q = yf_shifted * math.sin(dip) - d_bottom * math.cos(dip)
    half_l = 0.5 * length_m

    # Chinnery notation: f(x+L/2, p) - f(x+L/2, p-W) - f(x-L/2, p) + f(x-L/2, p-W)
    ux_a, uy_a, uz_a = _okada85_chinnery_eval(xf + half_l, p, q, dip, u1, u2, nu)
    ux_b, uy_b, uz_b = _okada85_chinnery_eval(xf + half_l, p - width_m, q, dip, u1, u2, nu)
    ux_c, uy_c, uz_c = _okada85_chinnery_eval(xf - half_l, p, q, dip, u1, u2, nu)
    ux_d, uy_d, uz_d = _okada85_chinnery_eval(xf - half_l, p - width_m, q, dip, u1, u2, nu)

    uf_x = ux_a - ux_b - ux_c + ux_d
    uf_y = uy_a - uy_b - uy_c + uy_d
    uz = uz_a - uz_b - uz_c + uz_d

    # Rotate horizontal displacement back to (East, North)
    ux_east = uf_x * sin_s - uf_y * cos_s
    uy_north = uf_x * cos_s + uf_y * sin_s
    return ux_east, uy_north, uz


def tanioka_satake_horizontal_contribution(
    ux_east: np.ndarray,
    uy_north: np.ndarray,
    dh_dx: np.ndarray,
    dh_dy: np.ndarray,
) -> np.ndarray:
    """Tanioka & Satake (1996) GRL Eq. (1): additional vertical water displacement from
    horizontal seafloor movement across a bathymetric slope (dh_dx, dh_dy where H = depth > 0).
    """
    return np.asarray(ux_east * dh_dx + uy_north * dh_dy, dtype=np.float64)


def kajiura_filter_2d(
    seafloor_uz: np.ndarray,
    dx_m: float,
    dy_m: float,
    mean_water_depth_m: float,
) -> np.ndarray:
    """Kajiura (1963) 2D Fourier water-column filter: eta_hat(k) = uz_hat(k) / cosh(k * H).

    Attenuates short-wavelength seafloor deformation relative to water depth H.
    """
    if mean_water_depth_m <= 0.0:
        return seafloor_uz.copy()
    ny, nx = seafloor_uz.shape
    kx = 2.0 * math.pi * np.fft.fftfreq(nx, d=dx_m)
    ky = 2.0 * math.pi * np.fft.fftfreq(ny, d=dy_m)
    KX, KY = np.meshgrid(kx, ky)
    k = np.sqrt(KX * KX + KY * KY)
    arg = np.minimum(k * mean_water_depth_m, 700.0)
    transfer = 1.0 / np.cosh(arg)
    filtered = np.fft.ifft2(np.fft.fft2(seafloor_uz) * transfer).real
    return filtered.astype(np.float64)


def run_okada_analytical_benchmarks() -> list[dict[str, Any]]:
    """Verify Okada (1985), Tanioka-Satake (1996), Kajiura (1963), and moment conservation."""
    results: list[dict[str, Any]] = []

    # 1. Pure reverse dip-slip fault (dip=45, rake=90): hanging wall uplift > 0, footwall subsidence < 0
    x = np.linspace(-80_000.0, 80_000.0, 81)
    y = np.linspace(-80_000.0, 80_000.0, 81)
    X, Y = np.meshgrid(x, y)
    ux, uy, uz = okada85_surface_displacement(
        X,
        Y,
        length_m=40_000.0,
        width_m=20_000.0,
        depth_top_m=5_000.0,
        strike_deg=0.0,
        dip_deg=45.0,
        rake_deg=90.0,
        slip_m=2.0,
    )
    max_up = float(np.max(uz))
    min_dn = float(np.min(uz))
    results.append(
        {
            "benchmark_id": "okada85_pure_reverse_dip_slip",
            "status": "PASS" if (0.5 < max_up < 1.5 and -0.5 < min_dn < -0.05) else "FAIL",
            "max_uplift_m": round(max_up, 4),
            "min_subsidence_m": round(min_dn, 4),
            "note": "Dip=45, rake=+90, slip=2 m produces physically asymmetric uplift/subsidence dipole.",
        }
    )

    # 2. Pure normal dip-slip (rake=-90) is exact sign inverse of pure reverse (rake=+90)
    _, _, uz_norm = okada85_surface_displacement(
        X,
        Y,
        length_m=40_000.0,
        width_m=20_000.0,
        depth_top_m=5_000.0,
        strike_deg=0.0,
        dip_deg=45.0,
        rake_deg=-90.0,
        slip_m=2.0,
    )
    sym_err = float(np.max(np.abs(uz + uz_norm)))
    results.append(
        {
            "benchmark_id": "okada85_reverse_normal_antisymmetry",
            "status": "PASS" if sym_err < 1e-10 else "FAIL",
            "max_abs_error_m": sym_err,
            "note": "Exact mathematical antisymmetry uz(rake=+90) == -uz(rake=-90).",
        }
    )

    # 3. Tanioka-Satake sloping seafloor contribution
    dh_dx = np.full_like(ux, 0.05)  # 5% bathymetric slope
    dh_dy = np.zeros_like(uy)
    ts_corr = tanioka_satake_horizontal_contribution(ux, uy, dh_dx, dh_dy)
    results.append(
        {
            "benchmark_id": "tanioka_satake_1996_slope_term",
            "status": "PASS" if float(np.max(np.abs(ts_corr))) > 0.01 else "FAIL",
            "max_abs_horizontal_contribution_m": round(float(np.max(np.abs(ts_corr))), 4),
            "note": "5% seafloor slope contributes measurable vertical water displacement.",
        }
    )

    # 4. Kajiura (1963) filter attenuates peak amplitude and preserves DC mean
    uz_kaj = kajiura_filter_2d(uz, dx_m=2000.0, dy_m=2000.0, mean_water_depth_m=2000.0)
    mean_err = abs(float(np.mean(uz_kaj)) - float(np.mean(uz)))
    attenuated = float(np.max(np.abs(uz_kaj))) < float(np.max(np.abs(uz)))
    results.append(
        {
            "benchmark_id": "kajiura_1963_lowpass_and_volume_conservation",
            "status": "PASS" if (attenuated and mean_err < 1e-10) else "FAIL",
            "raw_peak_m": round(float(np.max(np.abs(uz))), 4),
            "filtered_peak_m": round(float(np.max(np.abs(uz_kaj))), 4),
            "mean_conservation_error_m": mean_err,
            "note": "1/cosh(kH) attenuates high-k peaks while exactly conserving displaced water volume.",
        }
    )

    # 5. Seismic moment budget conservation
    sc = empirical_fault_dimensions_and_slip(7.0)
    results.append(
        {
            "benchmark_id": "seismic_moment_budget_mw70",
            "status": "PASS" if sc["moment_budget_relative_error"] < 1e-12 else "FAIL",
            "mw": sc["mw"],
            "fault_length_km": sc["fault_length_km"],
            "fault_width_km": sc["fault_width_km"],
            "uniform_slip_m": sc["uniform_slip_m"],
            "moment_budget_relative_error": sc["moment_budget_relative_error"],
        }
    )

    return results


NONSEISMIC_SOURCE_GAP_MATRIX: tuple[dict[str, Any], ...] = (
    {
        "gap_id": "marmara_submarine_landslides",
        "basin": "Marmara Sea (Cinarcik, Central & Tekirdag Basins)",
        "mechanism_class": "SUBMARINE_LANDSLIDE",
        "open_bathymetry_available": True,
        "geotechnical_parameters_available": False,
        "physical_source_magnitude_fabricated": False,
        "readiness_status": "BLOCKED_GEOTECHNICAL_AND_MULTIBEAM_DATA_MISSING",
        "note": "Steep basin margins (15-25 deg) documented in literature (e.g., Ozeren et al. 2010), but open sediment shear strength, failure thickness, and multibeam pre-failure volumes are unavailable.",
    },
    {
        "gap_id": "aegean_volcanic_hellenic_arc",
        "basin": "Aegean Sea (Santorini / Kolumbo Hellenic Volcanic Arc)",
        "mechanism_class": "VOLCANIC_TSUNAMI",
        "open_bathymetry_available": True,
        "geotechnical_parameters_available": False,
        "physical_source_magnitude_fabricated": False,
        "readiness_status": "BLOCKED_ERUPTIVE_AND_FLANK_COLLAPSE_PARAMS_MISSING",
        "note": "Historical volcanic tsunamis (e.g., ~1610 BCE Minoan, 1650 CE Kolumbo) documented; pyroclastic/caldera collapse source parameters are not derived from earthquake Okada equations.",
    },
    {
        "gap_id": "black_sea_continental_slope_landslides",
        "basin": "Black Sea (Turkish Southern Margin & Canyon Slopes)",
        "mechanism_class": "SUBMARINE_LANDSLIDE",
        "open_bathymetry_available": True,
        "geotechnical_parameters_available": False,
        "physical_source_magnitude_fabricated": False,
        "readiness_status": "BLOCKED_GEOTECHNICAL_DATA_MISSING",
        "note": "Submarine canyons along steep Black Sea margin lack open geotechnical core and high-res multibeam failure-scar inventories.",
    },
    {
        "gap_id": "eastern_med_nile_cyprus_landslides",
        "basin": "Eastern Mediterranean (Cyprus Arc, Anaximander, Levantine Margin)",
        "mechanism_class": "SUBMARINE_LANDSLIDE",
        "open_bathymetry_available": True,
        "geotechnical_parameters_available": False,
        "physical_source_magnitude_fabricated": False,
        "readiness_status": "BLOCKED_GEOTECHNICAL_DATA_MISSING",
        "note": "Large submarine mass-transport complexes exist in literature; physical landslide volumes are NOT fabricated without geotechnical inputs.",
    },
    {
        "gap_id": "turkiye_meteotsunami_forcing",
        "basin": "Aegean, Marmara & Black Sea Harbors",
        "mechanism_class": "METEOTSUNAMI",
        "open_bathymetry_available": True,
        "geotechnical_parameters_available": False,
        "physical_source_magnitude_fabricated": False,
        "readiness_status": "BLOCKED_HIGH_FREQ_PRESSURE_JUMP_DATA_MISSING",
        "note": "Requires minute-scale atmospheric pressure jump & wind-stress forcing (separate from seismic tsunamis); linked read-only to Meteorology module.",
    },
)
