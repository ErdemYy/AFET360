"""Safe operational evidence. A probe does not create scientific metadata."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from .contracts import Contract


class ProbeName(StrEnum):
    OPEN_METEO = "open_meteo"
    USGS = "usgs"
    AFAD = "afad"
    NASA_FIRMS = "nasa_firms"


class AccessState(StrEnum):
    NOT_CHECKED = "NOT_CHECKED"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    ACCESS_VERIFIED = "ACCESS_VERIFIED"
    ACCESS_BLOCKED = "ACCESS_BLOCKED"
    RATE_LIMITED = "RATE_LIMITED"
    TEMPORARILY_UNAVAILABLE = "TEMPORARILY_UNAVAILABLE"
    STALE = "STALE"


class ProbeError(StrEnum):
    MISSING_CREDENTIAL = "MISSING_CREDENTIAL"
    HTTP_AUTH = "HTTP_AUTH"
    HTTP_FORBIDDEN = "HTTP_FORBIDDEN"
    TLS = "TLS"
    CONNECT_TIMEOUT = "CONNECT_TIMEOUT"
    READ_TIMEOUT = "READ_TIMEOUT"
    TOTAL_TIMEOUT = "TOTAL_TIMEOUT"
    TRANSPORT = "TRANSPORT"
    HTTP_STATUS = "HTTP_STATUS"
    HTTP_SERVER = "HTTP_SERVER"
    RATE_LIMIT = "RATE_LIMIT"
    ADDRESS_BLOCKED = "ADDRESS_BLOCKED"
    REDIRECT = "REDIRECT"
    CONTENT_TYPE = "CONTENT_TYPE"
    RESPONSE_SIZE = "RESPONSE_SIZE"
    INVALID_DOCUMENT = "INVALID_DOCUMENT"


RETRYABLE = {
    ProbeError.CONNECT_TIMEOUT,
    ProbeError.READ_TIMEOUT,
    ProbeError.TRANSPORT,
    ProbeError.HTTP_SERVER,
    ProbeError.RATE_LIMIT,
}
MEDIA = Literal["application/json", "application/geo+json", "text/csv", "text/plain"]


class ProbeEvidence(Contract):
    schema_version: Literal[1] = 1
    source_id: ProbeName
    correlation_id: UUID
    checked_at: datetime
    state: AccessState
    error: ProbeError | None = None
    http_status: Annotated[int, Field(ge=100, le=599)] | None = None
    attempts: Annotated[int, Field(ge=0, le=3)]
    retry_after_seconds: Annotated[int, Field(ge=0, le=86_400)] | None = None
    response_bytes: Annotated[int, Field(gt=0, le=16_384)] | None = None
    response_format: MEDIA | None = None
    response_sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")] | None = None
    record_count: Annotated[int, Field(ge=0, le=100)] | None = None

    @field_validator("checked_at")
    @classmethod
    def utc_required(cls, value: datetime) -> datetime:
        if value.utcoffset() is None:
            raise ValueError("Probe timestamp requires an explicit timezone")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def validate_result(self) -> Self:
        success = self.state == AccessState.ACCESS_VERIFIED
        payload = (
            self.response_bytes,
            self.response_format,
            self.response_sha256,
            self.record_count,
        )
        if success:
            if (
                self.error is not None
                or self.http_status != 200
                or not self.attempts
                or None in payload
            ):
                raise ValueError(
                    "Verified access requires a successful, validated response"
                )
        elif self.error is None or any(value is not None for value in payload):
            raise ValueError("Failed attempts carry only a safe error classification")
        if not self.attempts and self.error not in {
            ProbeError.MISSING_CREDENTIAL,
            ProbeError.TOTAL_TIMEOUT,
        }:
            raise ValueError(
                "Invalid evidence for a probe that made no outbound attempt"
            )
        expected = status_for_error(self.error)
        if self.state != expected:
            raise ValueError("Probe classification and access state diverge")
        return self


def status_for_error(error: ProbeError | None) -> AccessState:
    if error is None:
        return AccessState.ACCESS_VERIFIED
    if error in {ProbeError.MISSING_CREDENTIAL, ProbeError.HTTP_AUTH}:
        return AccessState.AUTH_REQUIRED
    if error == ProbeError.RATE_LIMIT:
        return AccessState.RATE_LIMITED
    if error in RETRYABLE or error == ProbeError.TOTAL_TIMEOUT:
        return AccessState.TEMPORARILY_UNAVAILABLE
    return AccessState.ACCESS_BLOCKED
