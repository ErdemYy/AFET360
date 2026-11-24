"""Versioned Open-Meteo Forecast API pilot catalogue."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from afet360_api.science.spatial import GeoPoint
from .contracts import LocationId

PROVIDER: Literal["open_meteo"] = "open_meteo"
MODEL = "icon_global"
MODEL_RESOLUTION_KM = 13.0
PARSER_VERSION = "open-meteo.forecast.v1"
DOCUMENTATION = "https://open-meteo.com/en/docs"
DOCUMENTATION_REVIEWED = "2026-11-24"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
ATTRIBUTION = (
    "Weather data by Open-Meteo.com, based on DWD ICON Global. Normalized by AFET360."
)
HOUR = timedelta(hours=1)
FORECAST_HOURS = 73
STALE_AFTER = timedelta(hours=9)
SCHEDULE_SECONDS = 6 * 3600


@dataclass(frozen=True)
class PilotLocation:
    label: str
    point: GeoPoint


LOCATIONS: dict[LocationId, PilotLocation] = {
    "mugla-central": PilotLocation(
        "Muğla merkez pilot noktası",
        GeoPoint(type="Point", coordinates=(28.365, 37.216)),
    ),
    "mugla-coast": PilotLocation(
        "Muğla kıyı pilot noktası", GeoPoint(type="Point", coordinates=(28.271, 36.856))
    ),
    "mugla-inland": PilotLocation(
        "Muğla iç kesim pilot noktası",
        GeoPoint(type="Point", coordinates=(28.142, 37.34)),
    ),
}


@dataclass(frozen=True)
class Variable:
    source_unit: str
    unit: str
    semantics: Literal[
        "instant", "preceding_hour_sum", "preceding_hour_mean", "preceding_hour_max"
    ]
    description: str
    use: str
    minimum: float | None = None
    maximum: float | None = None
    availability: Literal[
        "PILOT_REQUESTED", "DOCUMENTED_NOT_COLLECTED", "MODEL_SUPPORT_UNVERIFIED"
    ] = "PILOT_REQUESTED"

    def normalize(self, value: float) -> float:
        if (self.minimum is not None and value < self.minimum) or (
            self.maximum is not None and value > self.maximum
        ):
            raise ValueError("Out of range weather value")
        return (
            value / 3.6 if self.source_unit == "km/h" and self.unit == "m/s" else value
        )


VARIABLES = {
    "temperature_2m": Variable(
        "°C", "°C", "instant", "2 m hava sıcaklığı", "Isıl koşullar", -273.15
    ),
    "relative_humidity_2m": Variable(
        "%", "%", "instant", "2 m bağıl nem", "Atmosferik nem", 0, 100
    ),
    "precipitation": Variable(
        "mm", "mm", "preceding_hour_sum", "Yağış su eşdeğeri", "Yağış birikimi", 0
    ),
    "wind_speed_10m": Variable(
        "km/h", "m/s", "instant", "10 m rüzgâr hızı", "Yüzey rüzgârı", 0
    ),
    "wind_direction_10m": Variable(
        "°", "°", "instant", "10 m rüzgârın geldiği yön", "Rüzgâr doğrultusu", 0, 360
    ),
    "wind_gusts_10m": Variable(
        "km/h", "m/s", "preceding_hour_max", "10 m azami hamle", "Rüzgâr uçları", 0
    ),
    "dew_point_2m": Variable(
        "°C",
        "°C",
        "instant",
        "2 m çiy noktası",
        "Nem tanılaması",
        -273.15,
        availability="DOCUMENTED_NOT_COLLECTED",
    ),
    "vapour_pressure_deficit": Variable(
        "kPa",
        "kPa",
        "instant",
        "Buhar basıncı açığı",
        "Kuruma koşulları",
        0,
        availability="DOCUMENTED_NOT_COLLECTED",
    ),
    "cloud_cover": Variable(
        "%",
        "%",
        "instant",
        "Toplam bulutluluk",
        "Işınım bağlamı",
        0,
        100,
        "DOCUMENTED_NOT_COLLECTED",
    ),
    "shortwave_radiation": Variable(
        "W/m²",
        "W/m²",
        "preceding_hour_mean",
        "Kısa dalga ışınımı",
        "Yüzey enerjisi",
        0,
        availability="DOCUMENTED_NOT_COLLECTED",
    ),
    "evapotranspiration": Variable(
        "mm",
        "mm",
        "preceding_hour_sum",
        "Model evapotranspirasyonu",
        "Su dengesi",
        0,
        availability="MODEL_SUPPORT_UNVERIFIED",
    ),
    "et0_fao_evapotranspiration": Variable(
        "mm",
        "mm",
        "preceding_hour_sum",
        "FAO referans ET₀",
        "Referans su talebi",
        0,
        availability="DOCUMENTED_NOT_COLLECTED",
    ),
}

for depth in (0, 6, 18, 54):
    VARIABLES[f"soil_temperature_{depth}cm"] = Variable(
        "°C",
        "°C",
        "instant",
        f"{depth} cm toprak sıcaklığı",
        "Katmana özgü ısıl koşullar",
        -273.15,
        availability="DOCUMENTED_NOT_COLLECTED",
    )
for top, bottom in ((0, 1), (1, 3), (3, 9), (9, 27), (27, 81)):
    VARIABLES[f"soil_moisture_{top}_to_{bottom}cm"] = Variable(
        "m³/m³",
        "m³/m³",
        "instant",
        f"{top}–{bottom} cm hacimsel toprak nemi",
        "Katmana özgü su içeriği",
        0,
        1,
        "DOCUMENTED_NOT_COLLECTED",
    )

PILOT_VARIABLES = tuple(
    name for name, item in VARIABLES.items() if item.availability == "PILOT_REQUESTED"
)
