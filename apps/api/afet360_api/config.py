from functools import lru_cache
from ipaddress import ip_address
import re
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from urllib.parse import urlsplit


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AFET360_", env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    env: Literal["development", "test", "production"] = "development"
    api_host: Literal["127.0.0.1", "::1"] = "127.0.0.1"
    api_port: int = Field(8000, ge=1024, le=65535)
    database_url: SecretStr
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    cors_origins: list[str] = []
    readiness_timeout: float = Field(3.0, gt=0, le=10)
    nasa_firms_map_key: SecretStr | None = Field(
        None, validation_alias=AliasChoices("AFET360_NASA_FIRMS_MAP_KEY", "NASA_FIRMS_MAP_KEY"),
    )
    nasa_earthdata_token: SecretStr | None = Field(
        None, validation_alias=AliasChoices("AFET360_NASA_EARTHDATA_TOKEN", "NASA_EARTHDATA_TOKEN"),
    )
    copernicus_cds_token: SecretStr | None = Field(
        None, validation_alias=AliasChoices("AFET360_COPERNICUS_CDS_TOKEN", "COPERNICUS_CDS_TOKEN"),
    )
    copernicus_cdse_client_id: SecretStr | None = Field(
        None, validation_alias=AliasChoices("AFET360_COPERNICUS_CDSE_CLIENT_ID", "COPERNICUS_CDSE_CLIENT_ID"),
    )
    copernicus_cdse_client_secret: SecretStr | None = Field(
        None, validation_alias=AliasChoices("AFET360_COPERNICUS_CDSE_CLIENT_SECRET", "COPERNICUS_CDSE_CLIENT_SECRET"),
    )
    open_meteo_pilot_enabled: bool = False
    open_meteo_schedule_enabled: bool = False
    nasa_firms_pilot_enabled: bool = False
    nasa_firms_schedule_enabled: bool = False
    open_meteo_api_key: SecretStr | None = Field(
        None, validation_alias=AliasChoices("AFET360_OPEN_METEO_API_KEY", "OPEN_METEO_API_KEY"),
    )

    @field_validator(
        "nasa_firms_map_key", "nasa_earthdata_token", "copernicus_cds_token",
        "copernicus_cdse_client_id", "copernicus_cdse_client_secret", "open_meteo_api_key", mode="before",
    )
    @classmethod
    def empty_credential(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None
        return value

    def firms_map_key_configured(self) -> bool:
        value = self.nasa_firms_map_key
        return value is not None and re.fullmatch(r"[A-Za-z0-9_-]{16,128}", value.get_secret_value()) is not None


    @model_validator(mode="after")
    def validate_boundaries(self) -> "Settings":
        try:
            url = make_url(self.database_url.get_secret_value())
        except ArgumentError:
            raise ValueError("Invalid database URL") from None
        if url.drivername != "postgresql+psycopg" or not all(
            (url.host, url.database, url.username, url.password)
        ) or url.query:
            raise ValueError("Use a PostgreSQL psycopg URL with explicit credentials")
        if self.env == "production":
            # This local foundation has no production security configuration.
            raise ValueError("Production mode is disabled in Phase 1A")
        try:
            loopback = ip_address(url.host or "").is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise ValueError("Development database must use a loopback address")
        for origin in self.cors_origins:
            try:
                parts = urlsplit(origin)
                valid = (
                    parts.scheme in {"http", "https"}
                    and ip_address(parts.hostname or "").is_loopback
                    and not parts.username and not parts.password
                    and not parts.path and not parts.query and not parts.fragment
                    and parts.port is not None
                    and "*" not in origin
                    and parts.netloc not in {"", "*"}
                )
            except ValueError:
                valid = False
            if not valid:
                raise ValueError("CORS origins must be explicit loopback origins with port")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
