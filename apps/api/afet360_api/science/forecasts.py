from enum import IntEnum
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StrictInt, model_validator

from .common import Contract, DataOrigin, PositiveMeasure, ScientificNumber, Text, TimeWindow, UtcTime
from .spatial import GeoPoint


class ForecastHorizon(IntEnum):
    HOURS_24 = 24
    HOURS_48 = 48
    HOURS_72 = 72


class ForecastReference(TimeWindow):
    id: UUID
    source_revision_id: UUID
    provider: Text
    model: Text
    origin: Literal[DataOrigin.FORECAST, DataOrigin.REANALYSIS, DataOrigin.SYNTHETIC]


class ForecastRun(ForecastReference):
    forecast_initialized_at: UtcTime
    forecast_issued_at: UtcTime | None = None
    spatial_resolution: PositiveMeasure
    spatial_unit: Text
    temporal_resolution_seconds: Annotated[StrictInt, Field(gt=0)]

    @model_validator(mode="after")
    def issuance(self) -> Self:
        if self.forecast_issued_at is not None and self.forecast_issued_at < self.forecast_initialized_at:
            raise ValueError("Forecast run cannot be issued before initialization")
        return self


class OpenMeteoSnapshot(ForecastReference):
    """Live provider snapshot with no upstream run identity or issue timestamp."""

    provider: Literal["open_meteo"] = "open_meteo"
    origin: Literal[DataOrigin.FORECAST] = DataOrigin.FORECAST
    forecast_initialized_at: None = None
    forecast_issued_at: None = None
    spatial_resolution: PositiveMeasure
    spatial_unit: Text
    temporal_resolution_seconds: Annotated[StrictInt, Field(gt=0)]


class ForecastVariable(Contract):
    name: Text
    unit: Text


class WeatherForecast(TimeWindow):
    id: UUID
    forecast_run_id: UUID
    variable: ForecastVariable
    location: GeoPoint | None = None
    spatial_cell_id: UUID | None = None
    value: ScientificNumber

    @model_validator(mode="after")
    def spatial_support(self) -> Self:
        if (self.location is None) == (self.spatial_cell_id is None):
            raise ValueError("Specify one source location or one grid cell")
        return self
