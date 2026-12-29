"""LIVE-0 Temporal Scientific Contract & Anti-Leakage Enforcement.

Strictly separates all 8 scientific timestamps:
  1. observation_time       - When a physical phenomenon was observed/occurred.
  2. forecast_reference_time - When an NWP/statistical forecast run was initialized.
  3. valid_time             - Target validity time of a forecast or observation window.
  4. publication_time       - When the upstream provider officially published the record.
  5. retrieval_time         - When AFET360 fetched the payload (NEVER substituted for issue/pub time).
  6. available_at_time      - Earliest verified time the record became available to downstream users.
  7. information_cutoff     - Strict as-of cutoff for retrospective/forecast evaluation.
  8. revision_available_at  - When a later revision/correction of this record became available.

Scientific invariants:
- Never treat post-cutoff or unverified-availability data as available at past forecast time.
- Never present reanalysis or historical observations as operational future forecasts.
- Live event detection is strictly separated from future hazard forecasting.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime

ALLOWED_DATA_ROLES: frozenset[str] = frozenset(
    {
        "LIVE_EVENT_DETECTION",
        "LIVE_OBSERVATION",
        "OPERATIONAL_FORECAST",
        "REANALYSIS_HISTORICAL",
        "HISTORICAL_OBSERVATION",
        "STATIC_REFERENCE",
    }
)


def _ensure_utc(dt: datetime | None, field_name: str) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        raise ValueError(f"Temporal field '{field_name}' must be timezone-aware UTC, got naive datetime.")
    return dt.astimezone(UTC)


@dataclass(frozen=True)
class TemporalScientificEnvelope:
    data_role: str
    retrieval_time: datetime
    observation_time: datetime | None = None
    forecast_reference_time: datetime | None = None
    valid_time: datetime | None = None
    publication_time: datetime | None = None
    available_at_time: datetime | None = None
    information_cutoff: datetime | None = None
    revision_available_at: datetime | None = None
    claimed_as_operational_forecast: bool = False

    def __post_init__(self) -> None:
        if self.data_role not in ALLOWED_DATA_ROLES:
            raise ValueError(f"Invalid data_role={self.data_role!r}; allowed={sorted(ALLOWED_DATA_ROLES)}")
        _ensure_utc(self.retrieval_time, "retrieval_time")
        _ensure_utc(self.observation_time, "observation_time")
        _ensure_utc(self.forecast_reference_time, "forecast_reference_time")
        _ensure_utc(self.valid_time, "valid_time")
        _ensure_utc(self.publication_time, "publication_time")
        _ensure_utc(self.available_at_time, "available_at_time")
        _ensure_utc(self.information_cutoff, "information_cutoff")
        _ensure_utc(self.revision_available_at, "revision_available_at")

        # Hard scientific guard: reanalysis / historical observations can NEVER be presented
        # as operational future forecasts.
        if self.claimed_as_operational_forecast and self.data_role in (
            "REANALYSIS_HISTORICAL",
            "HISTORICAL_OBSERVATION",
            "LIVE_EVENT_DETECTION",
            "STATIC_REFERENCE",
        ):
            raise ValueError(
                f"Scientific boundary violation: data_role={self.data_role!r} cannot be "
                "presented as an operational future forecast."
            )

    def evaluate_as_of_eligibility(
        self, query_as_of_utc: datetime | None = None
    ) -> tuple[bool, tuple[str, ...]]:
        """Evaluate strict as-of eligibility without ever substituting retrieval_time."""
        reasons: list[str] = []
        cutoff = _ensure_utc(query_as_of_utc or self.information_cutoff, "information_cutoff")

        if self.available_at_time is None and self.publication_time is None:
            reasons.append("MISSING_PROVENANCE_AVAILABILITY_PROOF")

        effective_avail = self.available_at_time or self.publication_time
        if cutoff is not None and effective_avail is not None and effective_avail > cutoff:
            reasons.append("AVAILABLE_AFTER_INFORMATION_CUTOFF")

        if (
            cutoff is not None
            and self.revision_available_at is not None
            and self.revision_available_at > cutoff
        ):
            reasons.append("REVISION_LEAKAGE_AFTER_CUTOFF")

        if self.data_role == "REANALYSIS_HISTORICAL":
            reasons.append("REANALYSIS_NOT_REALTIME_OPERATIONAL_INPUT")

        return (len(reasons) == 0, tuple(reasons))

    def freshness_seconds(self, now_utc: datetime | None = None) -> float | None:
        ref_now = _ensure_utc(now_utc or datetime.now(UTC), "now_utc")
        assert ref_now is not None
        anchor = self.observation_time or self.forecast_reference_time or self.publication_time
        if anchor is None:
            return None
        return round((ref_now - anchor.astimezone(UTC)).total_seconds(), 2)

    def to_dict(self) -> dict[str, object]:
        raw = asdict(self)
        for k, v in list(raw.items()):
            if isinstance(v, datetime):
                raw[k] = v.astimezone(UTC).isoformat()
        as_of_ok, as_of_reasons = self.evaluate_as_of_eligibility()
        raw["as_of_eligible"] = as_of_ok
        raw["as_of_reasons"] = list(as_of_reasons)
        return raw
