from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class Liveness(BaseModel):
    status: Literal["AVAILABLE"] = "AVAILABLE"


class Readiness(BaseModel):
    status: Literal["AVAILABLE", "DEGRADED"]
    postgres: Literal["AVAILABLE", "UNAVAILABLE"]
    postgis: Literal["AVAILABLE", "UNAVAILABLE", "NOT_CHECKED"]


class SystemInfo(BaseModel):
    name: Literal["AFET360"] = "AFET360"
    version: str
    api_version: Literal["v1"] = "v1"
    environment: Literal["development", "test"]
    checked_at: datetime


class Capability(BaseModel):
    id: str
    status: Literal["AVAILABLE", "NOT_IMPLEMENTED", "DEGRADED", "DISABLED"]
