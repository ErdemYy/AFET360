from functools import lru_cache
from ipaddress import ip_address
from typing import Literal

from pydantic import Field, SecretStr, model_validator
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
