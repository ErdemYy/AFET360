import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal, Protocol

from pydantic import AwareDatetime, Field, model_validator

from .contracts import Contract, ErrorClass, JobError, JobExecutionContext, JobType, SyntheticPayload


PROVIDER_IDS = ("nasa_firms", "open_meteo", "afad", "usgs", "copernicus_effis", "copernicus_glofas")
SYNTHETIC_PROVIDER = "synthetic_probe"


class ProviderConfiguration(Contract):
    request_timeout_seconds: Annotated[int, Field(ge=1, le=120)] = 10
    rate_limit_per_minute: Annotated[int, Field(ge=1, le=10_000)] = 60
    honors_retry_after: bool = True
    credentials_configured: bool = False


class ProviderRegistration(Contract):
    provider_id: str
    provider_type: Literal["SYNTHETIC", "EXTERNAL"]
    adapter_version: str | None = None
    categories: tuple[str, ...] = ()
    schemas: tuple[str, ...] = ()
    status: Literal["DISABLED", "NOT_IMPLEMENTED", "NOT_CONFIGURED", "DEVELOPMENT_ONLY"]


class ProviderHealth(Contract):
    status: Literal["NOT_CHECKED", "AVAILABLE", "UNAVAILABLE"]
    checked_at: AwareDatetime | None = None
    error_class: ErrorClass | None = None


class ProviderMetadata(Contract):
    provider_id: str
    adapter_version: str
    schema_version: str
    origin: Literal["SYNTHETIC", "OBSERVED", "FORECAST", "REANALYSIS"]
    observed_at: AwareDatetime | None = None
    published_at: AwareDatetime | None = None
    valid_from: AwareDatetime
    valid_to: AwareDatetime
    quality: Literal["SYNTHETIC", "UNVERIFIED", "VERIFIED"]
    provenance_ref: str
    license_ref: str
    uncertainty: Literal["NOT_APPLICABLE", "UNKNOWN", "DOCUMENTED"]

    @model_validator(mode="after")
    def validate_window(self) -> "ProviderMetadata":
        if self.valid_from >= self.valid_to or (
            (self.origin == "SYNTHETIC") != (self.quality == "SYNTHETIC")
        ):
            raise ValueError("Provider validity or origin is inconsistent")
        return self


class ProviderAdapter[Payload](Protocol):
    registration: ProviderRegistration

    def validate_configuration(self, configuration: ProviderConfiguration) -> ProviderConfiguration: ...
    async def health(self, configuration: ProviderConfiguration) -> ProviderHealth: ...
    async def fetch(
        self, payload: Payload, context: JobExecutionContext
    ) -> ProviderMetadata: ...


class SyntheticAdapter:
    registration = ProviderRegistration(
        provider_id=SYNTHETIC_PROVIDER, provider_type="SYNTHETIC", adapter_version="1",
        categories=("operational_probe",), schemas=("synthetic_probe.v1",),
        status="DEVELOPMENT_ONLY",
    )

    def validate_configuration(self, configuration: ProviderConfiguration) -> ProviderConfiguration:
        if configuration.credentials_configured:
            raise ValueError("Synthetic probes do not accept credentials")
        return configuration

    async def health(self, configuration: ProviderConfiguration) -> ProviderHealth:
        self.validate_configuration(configuration)
        return ProviderHealth(status="AVAILABLE", checked_at=datetime.now(UTC))

    async def fetch(
        self, payload: SyntheticPayload, context: JobExecutionContext
    ) -> ProviderMetadata:
        if payload.scenario in ("timeout", "wait"):
            await asyncio.sleep(max(payload.delay_ms / 1000, 30))
        elif payload.delay_ms:
            await asyncio.sleep(payload.delay_ms / 1000)
        if payload.scenario == "permanent":
            raise JobError(ErrorClass.PERMANENT)
        if context.attempt == 1 and payload.scenario == "transient":
            raise JobError(ErrorClass.TRANSIENT)
        if context.attempt == 1 and payload.scenario == "rate_limited":
            raise JobError(ErrorClass.RATE_LIMITED, retry_after=2)
        return ProviderMetadata(
            provider_id=SYNTHETIC_PROVIDER, adapter_version="1", schema_version="1",
            origin="SYNTHETIC", quality="SYNTHETIC", provenance_ref="fixture:operational-probe",
            license_ref="fixture:synthetic-no-external-source", uncertainty="NOT_APPLICABLE",
            valid_from=context.started_at, valid_to=context.started_at + timedelta(seconds=1),
        )


Handler = Callable[[SyntheticPayload, JobExecutionContext], Awaitable[ProviderMetadata]]


def handlers(environment: str, enabled: bool) -> dict[JobType, Handler]:
    if enabled and environment in {"development", "test"}:
        return {JobType.SYNTHETIC_PROBE: SyntheticAdapter().fetch}
    return {}
