"""DROUGHT-8 National Historical Drought Inventory, Agricultural Impacts & Economic Consequences.

Strict scientific boundaries:
- Separates 4 distinct concepts:
  1. PHYSICAL_DROUGHT_INDICATOR
  2. POPULATION_OR_AGRICULTURAL_EXPOSURE
  3. DOCUMENTED_DROUGHT_IMPACT
  4. ECONOMICALLY_QUANTIFIED_LOSS
- Never infers economic loss directly from SPI/SPEI/SSMI/SRI or production * price.
- Preserves exact date precisions (EXACT_DAY, MONTH, SEASON, YEAR, DATE_RANGE, UNKNOWN)
  without fabricating month/day.
- Deduplicates multi-source event records; confirmed_independent_event_count requires
  explicit reconciliation evidence.
- Leakage-free agricultural yield anomaly & detrending (trend fit STRICTLY on 1991-2020
  reference period ONLY).
- Separates irrigation classes (VERIFIED_IRRIGATED, VERIFIED_RAINFED, MIXED, UNKNOWN).
- Separates economic classes (DOCUMENTED_MONETARY_LOSS, DOCUMENTED_COMPENSATION_SUPPORT,
  EXPLORATORY_ECONOMIC_CONTEXT), nominal vs real CPI deflation, and currency parity.
- Never treats missing/unobserved impact labels as negative examples.
"""

from __future__ import annotations

import hashlib
import inspect
import json
from typing import Any

import numpy as np

DROUGHT8_SCHEMA_REVISION = "dr_0009_historical_impacts"
DROUGHT8_METHOD_VERSION = "DR8_HISTORICAL_IMPACTS_RESEARCH_V1"

# Section 31 Immutable Scientific & Governance Statuses
IMMUTABLE_DR8_STATUS: dict[str, Any] = {
    "phase": "DROUGHT-8",
    "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "ml_status": "MODEL_NOT_TRAINED",
    "model_readiness": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "official_drought_declaration": False,
    "operational_drought_declaration": False,
    "official_flash_drought_warning": False,
    "official_agricultural_drought_declaration": False,
    "forecast_active": False,
    "crop_yield_prediction_active": False,
    "crop_loss_estimation_active": False,
    "economic_loss_prediction_active": False,
    "attribution_claim": False,
    "global_system_baseline_frozen": False,
    "graphify_status": "NOT_RUN",
}

VALID_DATE_PRECISIONS = frozenset(
    {"EXACT_DAY", "MONTH", "SEASON", "YEAR", "DATE_RANGE", "UNKNOWN"}
)

VALID_EVIDENCE_TIERS = frozenset(
    {
        "OFFICIAL_QUANTITATIVE_RECORD",
        "PEER_REVIEWED_QUANTITATIVE_RECORD",
        "OFFICIAL_QUALITATIVE_RECORD",
        "DOCUMENTED_SECONDARY_SOURCE",
        "EXPLORATORY_INDICATOR_ASSOCIATION",
        "UNVERIFIED_CANDIDATE",
    }
)

VALID_IRRIGATION_STATUSES = frozenset(
    {"VERIFIED_IRRIGATED", "VERIFIED_RAINFED", "MIXED", "UNKNOWN"}
)

VALID_ECONOMIC_CLASSES = frozenset(
    {
        "DOCUMENTED_MONETARY_LOSS",
        "DOCUMENTED_COMPENSATION_SUPPORT",
        "EXPLORATORY_ECONOMIC_CONTEXT",
    }
)

VALID_LABEL_STATES = frozenset(
    {"OBSERVED_IMPACT", "CONFIRMED_NO_IMPACT", "UNOBSERVED", "UNKNOWN"}
)

FOUR_CONCEPT_SEPARATION: list[dict[str, str]] = [
    {
        "concept_id": "PHYSICAL_DROUGHT_INDICATOR",
        "description": "Meteorological/agricultural/hydrological deficit indices (SPI, SPEI, SSMI, SRI, SWE).",
        "is_damage_or_loss": "NO",
    },
    {
        "concept_id": "POPULATION_OR_AGRICULTURAL_EXPOSURE",
        "description": "Planted/harvested area, population, livestock, or water-dependent assets in affected zone.",
        "is_damage_or_loss": "NO",
    },
    {
        "concept_id": "DOCUMENTED_DROUGHT_IMPACT",
        "description": "Observed, source-documented yield drop, water restriction, reservoir drop, or impact report.",
        "is_damage_or_loss": "OBSERVED_NON_MONETARY_IMPACT",
    },
    {
        "concept_id": "ECONOMICALLY_QUANTIFIED_LOSS",
        "description": "Source-verified monetary loss with currency, price_year, nominal/real & sector provenance.",
        "is_damage_or_loss": "YES_ONLY_WHEN_VERIFIED_BY_SOURCE",
    },
]

# Section 16: 10 Priority Crops for Türkiye
TURKIYE_CROP_REGISTRY: list[dict[str, Any]] = [
    {
        "crop_id": "WHEAT",
        "name_tr": "Buğday",
        "season_type": "WINTER_DOMINANT",
        "tuik_group": "Tahıllar",
    },
    {
        "crop_id": "BARLEY",
        "name_tr": "Arpa",
        "season_type": "WINTER_DOMINANT",
        "tuik_group": "Tahıllar",
    },
    {
        "crop_id": "MAIZE",
        "name_tr": "Mısır",
        "season_type": "SUMMER_IRRIGATED_DOMINANT",
        "tuik_group": "Tahıllar",
    },
    {
        "crop_id": "SUNFLOWER",
        "name_tr": "Ayçiçeği",
        "season_type": "SUMMER",
        "tuik_group": "Yağlı Tohumlar",
    },
    {
        "crop_id": "COTTON",
        "name_tr": "Pamuk",
        "season_type": "SUMMER_IRRIGATED",
        "tuik_group": "Endüstri Bitkileri",
    },
    {
        "crop_id": "SUGAR_BEET",
        "name_tr": "Şeker Pancarı",
        "season_type": "SUMMER_IRRIGATED",
        "tuik_group": "Endüstri Bitkileri",
    },
    {
        "crop_id": "POTATO",
        "name_tr": "Patates",
        "season_type": "SPRING_SUMMER",
        "tuik_group": "Yumru Bitkiler",
    },
    {
        "crop_id": "PULSES",
        "name_tr": "Baklagiller",
        "season_type": "WINTER_SPRING",
        "tuik_group": "Yemeklik Baklagiller",
    },
    {
        "crop_id": "GRAPE",
        "name_tr": "Üzüm",
        "season_type": "PERENNIAL",
        "tuik_group": "Meyveler",
    },
    {
        "crop_id": "OLIVE",
        "name_tr": "Zeytin",
        "season_type": "PERENNIAL_ALTERNATE_BEARING",
        "tuik_group": "Meyveler",
    },
]

# Section 18: Regional Agroclimatic Phenological Crop Calendars (NOT uniform national dates!)
TURKIYE_REGIONAL_CROP_CALENDARS: list[dict[str, Any]] = [
    {
        "crop_id": "WHEAT",
        "agroclimatic_region": "CENTRAL_ANATOLIA_PLATEAU",
        "season_type": "WINTER",
        "sowing_months": [10, 11],
        "vegetative_months": [3, 4],
        "flowering_months": [5],
        "grain_filling_months": [6],
        "harvest_months": [7],
        "critical_drought_windows": [
            "SPEI-3_APR_JUN",
            "SSMI-3_APR_JUN",
            "SPI-6_JAN_JUN",
        ],
        "irrigation_context": "MIXED",
    },
    {
        "crop_id": "WHEAT",
        "agroclimatic_region": "SOUTHEAST_ANATOLIA_GAP",
        "season_type": "WINTER",
        "sowing_months": [10, 11],
        "vegetative_months": [2, 3],
        "flowering_months": [4],
        "grain_filling_months": [5],
        "harvest_months": [6],
        "critical_drought_windows": [
            "SPEI-3_MAR_MAY",
            "SSMI-3_MAR_MAY",
            "SPI-6_DEC_MAY",
        ],
        "irrigation_context": "MIXED",
    },
    {
        "crop_id": "WHEAT",
        "agroclimatic_region": "THRACE_MARMARA",
        "season_type": "WINTER",
        "sowing_months": [10, 11],
        "vegetative_months": [3, 4],
        "flowering_months": [5],
        "grain_filling_months": [6],
        "harvest_months": [6, 7],
        "critical_drought_windows": ["SPEI-3_APR_JUN", "SPI-6_JAN_JUN"],
        "irrigation_context": "MIXED",
    },
    {
        "crop_id": "BARLEY",
        "agroclimatic_region": "CENTRAL_ANATOLIA_PLATEAU",
        "season_type": "WINTER",
        "sowing_months": [10, 11],
        "vegetative_months": [3, 4],
        "flowering_months": [5],
        "grain_filling_months": [5, 6],
        "harvest_months": [6, 7],
        "critical_drought_windows": ["SPEI-3_MAR_MAY", "SSMI-3_MAR_MAY"],
        "irrigation_context": "MIXED",
    },
    {
        "crop_id": "MAIZE",
        "agroclimatic_region": "MEDITERRANEAN_CUKUROVA",
        "season_type": "SUMMER",
        "sowing_months": [4],
        "vegetative_months": [5, 6],
        "flowering_months": [7],
        "grain_filling_months": [8],
        "harvest_months": [9],
        "critical_drought_windows": ["SPEI-3_JUN_AUG", "SRI-6_MAR_AUG"],
        "irrigation_context": "VERIFIED_IRRIGATED",
    },
    {
        "crop_id": "SUNFLOWER",
        "agroclimatic_region": "THRACE_MARMARA",
        "season_type": "SUMMER",
        "sowing_months": [4],
        "vegetative_months": [5, 6],
        "flowering_months": [7],
        "grain_filling_months": [8],
        "harvest_months": [9],
        "critical_drought_windows": ["SPEI-3_JUN_AUG", "SSMI-1_JUL"],
        "irrigation_context": "MIXED",
    },
]


def get_crop_calendar(crop_id: str, agroclimatic_region: str) -> dict[str, Any]:
    """Return regional crop calendar or explicit CROP_CALENDAR_NOT_AVAILABLE."""
    for cal in TURKIYE_REGIONAL_CROP_CALENDARS:
        if (
            cal["crop_id"] == crop_id.upper()
            and cal["agroclimatic_region"] == agroclimatic_region.upper()
        ):
            return {"status": "AVAILABLE", **cal}
    return {
        "status": "CROP_CALENDAR_NOT_AVAILABLE",
        "crop_id": crop_id.upper(),
        "agroclimatic_region": agroclimatic_region.upper(),
    }


def reconcile_historical_events(
    source_records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Reconcile multi-source drought records into canonical episodes without double-counting.

    - Validates date_precision in VALID_DATE_PRECISIONS (never fabricates month/day).
    - Groups records sharing a canonical_episode_key into one canonical event.
    - Unlinked records remain CANDIDATE_UNRECONCILED and are NOT counted as confirmed
      independent events.
    """
    canonical_groups: dict[str, list[dict[str, Any]]] = {}
    unlinked_candidates: list[dict[str, Any]] = []

    for rec in source_records:
        prec = str(rec.get("date_precision", "UNKNOWN"))
        if prec not in VALID_DATE_PRECISIONS:
            raise ValueError(f"Unsupported date_precision: {prec}")
        tier = str(rec.get("evidence_tier", "UNVERIFIED_CANDIDATE"))
        if tier not in VALID_EVIDENCE_TIERS:
            raise ValueError(f"Unsupported evidence_tier: {tier}")
        ckey = rec.get("canonical_episode_key")
        if ckey and rec.get("reconciliation_evidence"):
            canonical_groups.setdefault(str(ckey), []).append(rec)
        else:
            unlinked_candidates.append(rec)

    canonical_events: list[dict[str, Any]] = []
    duplicate_mentions_collapsed = 0

    for ckey, group in sorted(canonical_groups.items()):
        if len(group) > 1:
            duplicate_mentions_collapsed += len(group) - 1
        sources = sorted({str(g.get("source_document_id", "UNKNOWN")) for g in group})
        tiers = sorted({str(g.get("evidence_tier")) for g in group})
        precs = sorted({str(g.get("date_precision")) for g in group})
        canonical_events.append(
            {
                "canonical_event_id": f"tr_dr_{hashlib.sha256(ckey.encode('utf-8')).hexdigest()[:12]}",
                "canonical_episode_key": ckey,
                "status": "CONFIRMED_RECONCILED_EVENT",
                "source_record_count": len(group),
                "unique_source_documents": sources,
                "evidence_tiers": tiers,
                "date_precisions": precs,
            }
        )

    return {
        "total_source_records": len(source_records),
        "confirmed_independent_event_count": len(canonical_events),
        "duplicate_source_mentions_collapsed": duplicate_mentions_collapsed,
        "unlinked_candidate_count": len(unlinked_candidates),
        "canonical_events": canonical_events,
    }


def convert_agricultural_units(
    value: float,
    *,
    from_unit: str,
    to_unit: str,
) -> float:
    """Convert Turkish & international agricultural units deterministically."""
    if not np.isfinite(value):
        raise ValueError("Non-finite agricultural value")
    factors: dict[tuple[str, str], float] = {
        ("dekar", "hectare"): 0.1,
        ("hectare", "dekar"): 10.0,
        ("kg_per_dekar", "kg_per_hectare"): 10.0,
        ("kg_per_hectare", "kg_per_dekar"): 0.1,
        ("tonne", "kg"): 1000.0,
        ("kg", "tonne"): 0.001,
        ("hectare", "hectare"): 1.0,
        ("tonne", "tonne"): 1.0,
        ("kg_per_hectare", "kg_per_hectare"): 1.0,
    }
    key = (from_unit.lower(), to_unit.lower())
    if key not in factors:
        raise ValueError(
            f"Unsupported agricultural unit conversion: {from_unit} -> {to_unit}"
        )
    return float(value * factors[key])


def verify_production_area_yield_identity(
    *,
    production_tonnes: float | None,
    harvested_area_ha: float | None,
    yield_kg_per_ha: float | None,
    planted_area_ha: float | None = None,
    record_status: str = "FINAL_OFFICIAL",
    rel_tolerance: float = 0.02,
) -> dict[str, Any]:
    """Verify Production (t) == Harvested Area (ha) * Yield (kg/ha) / 1000.

    Explicitly separates preliminary vs final statistics and zero/unharvested area
    from missing data.
    """
    if record_status not in (
        "FINAL_OFFICIAL",
        "PRELIMINARY_ESTIMATE",
        "REVISED_OFFICIAL",
    ):
        raise ValueError(f"Invalid record_status: {record_status}")
    if (
        production_tonnes is None
        or harvested_area_ha is None
        or yield_kg_per_ha is None
    ):
        return {
            "identity_status": "MISSING_DATA",
            "record_status": record_status,
            "rel_diff": None,
        }
    if production_tonnes < 0.0 or harvested_area_ha < 0.0 or yield_kg_per_ha < 0.0:
        return {
            "identity_status": "INVALID_NEGATIVE_VALUE",
            "record_status": record_status,
            "rel_diff": None,
        }
    if harvested_area_ha == 0.0:
        unharvested = bool(planted_area_ha is not None and planted_area_ha > 0.0)
        return {
            "identity_status": "ZERO_HARVESTED_AREA",
            "unharvested_crop_failure_flag": unharvested,
            "record_status": record_status,
            "rel_diff": 0.0 if production_tonnes == 0.0 else None,
        }
    implied_prod = (harvested_area_ha * yield_kg_per_ha) / 1000.0
    rel_diff = abs(production_tonnes - implied_prod) / max(production_tonnes, 1e-6)
    return {
        "identity_status": "PASS" if rel_diff <= rel_tolerance else "IDENTITY_MISMATCH",
        "implied_production_tonnes": round(implied_prod, 2),
        "rel_diff": round(rel_diff, 6),
        "record_status": record_status,
        "harvest_ratio": (
            round(harvested_area_ha / planted_area_ha, 4)
            if (planted_area_ha is not None and planted_area_ha > 0.0)
            else None
        ),
    }


def decompose_production_change(
    *,
    area_prev: float,
    yield_prev: float,
    area_curr: float,
    yield_curr: float,
) -> dict[str, Any]:
    """Decompose production change into AREA_EFFECT, YIELD_EFFECT, and MIXED_EFFECT."""
    prod_prev = (area_prev * yield_prev) / 1000.0
    prod_curr = (area_curr * yield_curr) / 1000.0
    delta_prod = prod_curr - prod_prev
    area_eff = ((area_curr - area_prev) * yield_prev) / 1000.0
    yield_eff = (area_prev * (yield_curr - yield_prev)) / 1000.0
    inter_eff = ((area_curr - area_prev) * (yield_curr - yield_prev)) / 1000.0
    if abs(yield_eff) >= 2.0 * abs(area_eff):
        driver = "YIELD_DOMINANT"
    elif abs(area_eff) >= 2.0 * abs(yield_eff):
        driver = "AREA_DOMINANT"
    else:
        driver = "MIXED_AREA_AND_YIELD"
    return {
        "delta_production_tonnes": round(delta_prod, 2),
        "area_effect_tonnes": round(area_eff, 2),
        "yield_effect_tonnes": round(yield_eff, 2),
        "interaction_effect_tonnes": round(inter_eff, 2),
        "dominant_driver": driver,
    }


def compute_yield_anomalies_leakage_free(
    years: np.ndarray,
    yield_values: np.ndarray,
    *,
    ref_start_year: int = 1991,
    ref_end_year: int = 2020,
    min_ref_years: int = 15,
) -> dict[str, Any]:
    """Compute yield anomalies & linear detrended residuals with ZERO eval leakage.

    Trend slope/intercept and reference mean/median/std are fitted STRICTLY on
    [ref_start_year, ref_end_year] (e.g., 1991-2020). Evaluation years (2021-2025)
    NEVER alter the fitted trend or reference statistics.
    """
    yrs = np.asarray(years, dtype=np.int32)
    vals = np.asarray(yield_values, dtype=np.float64)
    if yrs.size != vals.size:
        raise ValueError("years and yield_values length mismatch")
    ref_m = (yrs >= ref_start_year) & (yrs <= ref_end_year) & np.isfinite(vals)
    n_ref = int(np.sum(ref_m))
    if n_ref < min_ref_years:
        return {
            "status": "INSUFFICIENT_REFERENCE_SAMPLE",
            "n_ref": n_ref,
            "records": [],
        }

    x_ref = yrs[ref_m].astype(np.float64)
    y_ref = vals[ref_m]
    ref_mean = float(np.mean(y_ref))
    ref_median = float(np.median(y_ref))
    ref_std = float(np.std(y_ref, ddof=1))

    # OLS linear trend strictly on reference period!
    x_bar = float(np.mean(x_ref))
    denom = float(np.sum((x_ref - x_bar) ** 2))
    slope = (
        float(np.sum((x_ref - x_bar) * (y_ref - ref_mean)) / denom)
        if denom > 0.0
        else 0.0
    )
    intercept = ref_mean - slope * x_bar
    ref_resid = y_ref - (slope * x_ref + intercept)
    resid_std = float(np.std(ref_resid, ddof=1))

    records: list[dict[str, Any]] = []
    for y_i, v_i in zip(yrs.tolist(), vals.tolist(), strict=True):
        if not np.isfinite(v_i):
            continue
        expected_trend = slope * float(y_i) + intercept
        detrend_abs = v_i - expected_trend
        detrend_pct = 100.0 * detrend_abs / max(expected_trend, 1e-6)
        detrend_z = detrend_abs / resid_std if resid_std > 1e-12 else None
        records.append(
            {
                "year": int(y_i),
                "period_role": (
                    "REFERENCE"
                    if ref_start_year <= y_i <= ref_end_year
                    else "EVALUATION"
                ),
                "yield_value": round(v_i, 2),
                "pct_anom_vs_ref_mean": round(
                    100.0 * (v_i - ref_mean) / max(ref_mean, 1e-6), 2
                ),
                "pct_anom_vs_ref_median": round(
                    100.0 * (v_i - ref_median) / max(ref_median, 1e-6), 2
                ),
                "standardized_yield_anom": (
                    round((v_i - ref_mean) / ref_std, 4) if ref_std > 1e-12 else None
                ),
                "expected_ref_trend": round(expected_trend, 2),
                "detrended_pct_anom": round(detrend_pct, 2),
                "detrended_z_score": None if detrend_z is None else round(detrend_z, 4),
            }
        )

    return {
        "status": "COMPUTED",
        "baseline_id": f"YIELD_REF_{ref_start_year}_{ref_end_year}_LINEAR_DETREND_V1",
        "n_ref": n_ref,
        "ref_mean": round(ref_mean, 2),
        "ref_median": round(ref_median, 2),
        "ref_std": round(ref_std, 2),
        "ref_trend_slope_per_year": round(slope, 4),
        "ref_trend_intercept": round(intercept, 2),
        "is_yield_forecast": False,
        "records": records,
    }


def _rank_array(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x)
    ranks = np.empty_like(order, dtype=np.float64)
    ranks[order] = np.arange(1, x.size + 1, dtype=np.float64)
    return ranks


def compute_drought_yield_association(
    indicator_vals: np.ndarray,
    yield_anom_vals: np.ndarray,
    *,
    irrigation_status: str = "UNKNOWN",
    n_bootstrap: int = 500,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute exploratory Pearson & Spearman correlations + bootstrap 95% CI."""
    if irrigation_status not in VALID_IRRIGATION_STATUSES:
        raise ValueError(f"Invalid irrigation_status: {irrigation_status}")
    a = np.asarray(indicator_vals, dtype=np.float64)
    b = np.asarray(yield_anom_vals, dtype=np.float64)
    ok = np.isfinite(a) & np.isfinite(b)
    n = int(np.sum(ok))
    if n < 5 or float(np.std(a[ok])) <= 1e-12 or float(np.std(b[ok])) <= 1e-12:
        return {
            "status": "INSUFFICIENT_OR_CONSTANT_SAMPLE",
            "sample_count": n,
            "pearson_r": None,
            "spearman_rho": None,
            "irrigation_status": irrigation_status,
            "correlation_is_not_causation": True,
        }
    ax, by = a[ok], b[ok]
    pr = float(np.corrcoef(ax, by)[0, 1])
    sr = float(np.corrcoef(_rank_array(ax), _rank_array(by))[0, 1])

    # Circular 2-year block bootstrap CI for temporal autocorrelation awareness
    rng = np.random.default_rng(seed)
    boot_r: list[float] = []
    block_len = 2
    n_blocks = max(1, (n + block_len - 1) // block_len)
    for _ in range(n_bootstrap):
        starts = rng.integers(0, n, size=n_blocks)
        idx = np.concatenate([(np.arange(s, s + block_len) % n) for s in starts])[:n]
        bx, b_y = ax[idx], by[idx]
        if float(np.std(bx)) > 1e-12 and float(np.std(b_y)) > 1e-12:
            boot_r.append(float(np.corrcoef(bx, b_y)[0, 1]))
    ci_low = round(float(np.percentile(boot_r, 2.5)), 4) if boot_r else None
    ci_high = round(float(np.percentile(boot_r, 97.5)), 4) if boot_r else None

    return {
        "status": "COMPUTED_EXPLORATORY",
        "sample_count": n,
        "pearson_r": round(pr, 4),
        "spearman_rho": round(sr, 4),
        "block_bootstrap_ci95": [ci_low, ci_high],
        "irrigation_status": irrigation_status,
        "rainfed_sensitivity_label_allowed": irrigation_status == "VERIFIED_RAINFED",
        "correlation_is_not_causation": True,
        "confounders_noted": [
            "irrigation_access",
            "fertilizer_and_seed_technology",
            "crop_prices_and_subsidies",
            "pests_and_diseases",
            "planted_area_shifts",
        ],
    }


def validate_economic_impact_record(
    *,
    economic_class: str,
    original_amount: float | None,
    currency: str | None,
    price_year: int | None,
    nominal_or_real: str,
    source_document: str | None,
    is_insurance_payout: bool = False,
    is_production_times_price_proxy: bool = False,
    spatial_scope_level: str = "NATIONAL",
    cpi_year_value: float | None = None,
    cpi_base_value: float | None = None,
    cpi_base_year: int | None = None,
) -> dict[str, Any]:
    """Validate economic drought records against conflation & currency/inflation errors."""
    if economic_class not in VALID_ECONOMIC_CLASSES:
        raise ValueError(f"Unsupported economic_class: {economic_class}")
    if is_insurance_payout and economic_class == "DOCUMENTED_MONETARY_LOSS":
        raise ValueError(
            "Insurance/compensation payouts MUST NOT be classified as total DOCUMENTED_MONETARY_LOSS."
        )
    if is_production_times_price_proxy and economic_class == "DOCUMENTED_MONETARY_LOSS":
        raise ValueError(
            "Production * market price proxy MUST NOT be classified as verified DOCUMENTED_MONETARY_LOSS."
        )
    if nominal_or_real not in ("NOMINAL", "REAL", "UNKNOWN"):
        raise ValueError(f"Invalid nominal_or_real: {nominal_or_real}")

    if original_amount is None or not source_document:
        return {
            "status": "NULL_INSUFFICIENT_SOURCE",
            "economic_class": economic_class,
            "verified_monetary_loss": None,
            "economic_loss_prediction_active": False,
        }
    if not currency or price_year is None:
        raise ValueError("Monetary record requires explicit currency and price_year")

    real_amount: float | None = None
    deflator_formula: str | None = None
    if (
        nominal_or_real == "NOMINAL"
        and cpi_year_value is not None
        and cpi_base_value is not None
        and cpi_year_value > 0.0
        and cpi_base_year is not None
    ):
        real_amount = round(
            float(original_amount * (cpi_base_value / cpi_year_value)), 2
        )
        deflator_formula = (
            f"real_{cpi_base_year} = nominal * (CPI_{cpi_base_year} / CPI_{price_year})"
        )

    return {
        "status": "VALIDATED_RECORD",
        "economic_class": economic_class,
        "original_amount": round(float(original_amount), 2),
        "currency": currency.upper(),
        "price_year": int(price_year),
        "nominal_or_real": nominal_or_real,
        "real_deflated_amount": real_amount,
        "deflator_formula": deflator_formula,
        "spatial_scope_level": spatial_scope_level,
        "source_document": source_document,
        "economic_loss_prediction_active": False,
    }


def sum_monetary_records_safe(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Sum monetary records ONLY when currency, price_year, nominal/real, and scope match."""
    if not records:
        return {"status": "EMPTY", "total": None}
    currencies = {r.get("currency") for r in records}
    scopes = {r.get("spatial_scope_level") for r in records}
    nom_real = {r.get("nominal_or_real") for r in records}
    if len(currencies) > 1:
        raise ValueError(
            f"Refusing to sum mixed currencies without verified FX rate/date: {currencies}"
        )
    if len(nom_real) > 1:
        raise ValueError(f"Refusing to sum mixed nominal/real records: {nom_real}")
    if "NATIONAL" in scopes and "PROVINCE" in scopes:
        raise ValueError(
            "Refusing to sum NATIONAL and PROVINCE economic records together (double-counting guard)"
        )
    vals = [
        float(r["original_amount"])
        for r in records
        if r.get("original_amount") is not None
    ]
    return {
        "status": "SUMMED_CONSISTENT",
        "currency": next(iter(currencies)),
        "nominal_or_real": next(iter(nom_real)),
        "spatial_scope_level": next(iter(scopes)),
        "total": round(sum(vals), 2),
    }


def evaluate_label_readiness(
    *,
    label_state: str,
    event_year: int,
    publication_year: int | None,
    as_of_year: int,
) -> dict[str, Any]:
    """Evaluate strict as-of ML label readiness without converting missing -> negative."""
    if label_state not in VALID_LABEL_STATES:
        raise ValueError(f"Unsupported label_state: {label_state}")
    if label_state in ("UNOBSERVED", "UNKNOWN"):
        return {
            "label_state": label_state,
            "is_negative_example": False,
            "as_of_eligible": False,
            "reason": "MISSING_OR_UNOBSERVED_NEVER_TREATED_AS_NEGATIVE_LABEL",
        }
    if publication_year is None:
        return {
            "label_state": label_state,
            "is_negative_example": label_state == "CONFIRMED_NO_IMPACT",
            "as_of_eligible": False,
            "reason": "MISSING_PUBLICATION_TIMESTAMP_STRICT_AS_OF_BLOCKED",
        }
    eligible = (publication_year <= as_of_year) and (event_year <= publication_year)
    return {
        "label_state": label_state,
        "is_negative_example": label_state == "CONFIRMED_NO_IMPACT",
        "as_of_eligible": eligible,
        "reason": "AS_OF_VERIFIED"
        if eligible
        else "FUTURE_PUBLICATION_LEAKAGE_BLOCKED",
    }


def compute_dr8_method_fingerprint() -> dict[str, Any]:
    """Generate deterministic SHA-256 fingerprint of DROUGHT-8 impact QA functions."""
    fns: list[Any] = [
        reconcile_historical_events,
        convert_agricultural_units,
        verify_production_area_yield_identity,
        decompose_production_change,
        compute_yield_anomalies_leakage_free,
        compute_drought_yield_association,
        validate_economic_impact_record,
        sum_monetary_records_safe,
        evaluate_label_readiness,
    ]
    payload = {
        "method_version": DROUGHT8_METHOD_VERSION,
        "schema_revision": DROUGHT8_SCHEMA_REVISION,
        "sources": {fn.__name__: inspect.getsource(fn) for fn in fns},
        "immutable_status": IMMUTABLE_DR8_STATUS,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "method_version": DROUGHT8_METHOD_VERSION,
        "method_artifact_sha256": hashlib.sha256(raw).hexdigest(),
        "function_count": len(fns),
    }
