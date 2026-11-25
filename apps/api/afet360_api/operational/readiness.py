"""Read-only source readiness, composed with the operational provider registry."""

from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

from sqlalchemy import (
    DateTime,
    Engine,
    bindparam,
    case,
    cast,
    false,
    or_,
    select,
    text,
    update,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncConnection

from afet360_api.config import Settings

from .contracts import Contract
from .models import providers
from .probe_contracts import AccessState, ProbeEvidence
from .source_catalog import (
    DOCUMENTATION_CHECKED_ON,
    SOURCES,
    CredentialRequirement,
    credential_configured,
)


STALE_AFTER = timedelta(days=30)


class ProviderReadiness(Contract):
    id: str
    name: str
    documentation_url: str
    documentation_status: Literal["DOCUMENTATION_VERIFIED", "UNVERIFIED"]
    documentation_checked_on: date
    adapter_status: Literal["NOT_IMPLEMENTED", "NOT_CONFIGURED", "IMPLEMENTED"]
    credential_requirement: CredentialRequirement
    credential_configured: bool | None = None
    access_status: AccessState
    license_status: Literal["TERMS_DOCUMENTED", "LICENSE_REVIEW_REQUIRED"]
    scientific_use: Literal["NOT_ASSESSED"] = "NOT_ASSESSED"
    collection_status: Literal["DISABLED"] = "DISABLED"
    categories: tuple[str, ...]
    integration_phase: str
    last_access_at: datetime | None = None
    last_access_success_at: datetime | None = None
    last_probe: ProbeEvidence | None = None


def readiness(
    source: str, settings: Settings, row: Mapping[str, Any] | None
) -> ProviderReadiness:
    profile = SOURCES[source]
    configured = credential_configured(source, settings)
    probe = (
        ProbeEvidence.model_validate(row["readiness_probe"])
        if row and row["readiness_probe"]
        else None
    )
    if probe and probe.source_id != source:
        raise ValueError("Provider evidence belongs to a different source")
    access = probe.state if probe else AccessState.NOT_CHECKED
    if profile.credential == CredentialRequirement.REQUIRED and configured is False:
        access = AccessState.AUTH_REQUIRED
    elif (
        probe
        and access == AccessState.ACCESS_VERIFIED
        and datetime.now(UTC) - probe.checked_at > STALE_AFTER
    ):
        access = AccessState.STALE
    adapter_status: Literal["NOT_IMPLEMENTED", "NOT_CONFIGURED", "IMPLEMENTED"] = (
        "NOT_IMPLEMENTED"
    )
    if row and row["status"] == "NOT_CONFIGURED":
        adapter_status = "NOT_CONFIGURED"
    elif (
        source in {"open_meteo", "nasa_firms", "usgs", "copernicus_dem"}
        and row
        and row.get("adapter_version")
    ):
        adapter_status = "IMPLEMENTED"
    return ProviderReadiness(
        id=source,
        name=profile.name,
        documentation_url=profile.documentation_url,
        documentation_status="DOCUMENTATION_VERIFIED"
        if profile.docs_verified
        else "UNVERIFIED",
        documentation_checked_on=DOCUMENTATION_CHECKED_ON,
        adapter_status=adapter_status,
        credential_requirement=profile.credential,
        credential_configured=configured,
        access_status=access,
        license_status="TERMS_DOCUMENTED"
        if profile.license_documented
        else "LICENSE_REVIEW_REQUIRED",
        categories=profile.categories,
        integration_phase=profile.phase,
        last_access_at=probe.checked_at if probe and probe.attempts else None,
        last_access_success_at=row["last_access_success_at"] if row else None,
        last_probe=probe,
    )


async def provider_readiness(
    connection: AsyncConnection,
    settings: Settings,
    *,
    source_id: str | None = None,
) -> list[ProviderReadiness]:
    result = await connection.execute(
        text("""
        SELECT id, status, adapter_version, readiness_probe, last_access_success_at
        FROM operational.provider_status WHERE kind='EXTERNAL'
    """)
    )
    rows = {row["id"]: row for row in result.mappings()}
    return [
        readiness(key, settings, dict(rows[key]) if key in rows else None)
        for key in ([source_id] if source_id else sorted(SOURCES))
    ]


def record_probe(engine: Engine, evidence: ProbeEvidence) -> bool:
    # A skipped probe cannot erase real history. Late successes can still advance last success.
    if not evidence.attempts:
        return False
    prior = cast(
        providers.c.readiness_probe["checked_at"].astext, DateTime(timezone=True)
    )
    newer_attempt = or_(prior.is_(None), prior < evidence.checked_at)
    newer_success = (
        or_(
            providers.c.last_access_success_at.is_(None),
            providers.c.last_access_success_at < evidence.checked_at,
        )
        if evidence.state == AccessState.ACCESS_VERIFIED
        else false()
    )
    payload = bindparam("probe_evidence", evidence.model_dump(mode="json"), type_=JSONB)
    with engine.begin() as connection:
        outcome = connection.execute(
            update(providers)
            .where(
                providers.c.id == evidence.source_id,
                providers.c.kind == "EXTERNAL",
                or_(newer_attempt, newer_success),
            )
            .values(
                readiness_probe=case(
                    (newer_attempt, payload), else_=providers.c.readiness_probe
                ),
                last_access_success_at=case(
                    (newer_success, evidence.checked_at),
                    else_=providers.c.last_access_success_at,
                ),
            )
            .returning(providers.c.id)
        ).scalar_one_or_none()
        if outcome is not None:
            return True
        exists = connection.scalar(
            select(providers.c.id).where(providers.c.id == evidence.source_id)
        )
        if exists is None:
            raise RuntimeError("Provider registry row is missing")
        return False
