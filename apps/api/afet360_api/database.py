import asyncio
import logging
from math import ceil

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from .config import Settings
from .schemas import Readiness

logger = logging.getLogger("afet360.database")


def create_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_size=2,
        max_overflow=1,
        pool_timeout=settings.readiness_timeout,
        hide_parameters=True,
        connect_args={
            "connect_timeout": max(2, ceil(settings.readiness_timeout)),
            "options": f"-c statement_timeout={ceil(settings.readiness_timeout * 1000)} -c timezone=UTC",
        },
    )


async def probe(engine: AsyncEngine, timeout: float) -> Readiness:
    postgres_ready = False
    try:
        async with asyncio.timeout(timeout), engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
            postgres_ready = True
            # Calling the function also checks schema visibility and privilege.
            await connection.execute(text("SELECT PostGIS_Full_Version()"))
    except (TimeoutError, SQLAlchemyError):
        logger.warning("readiness_dependency_unavailable")
        return Readiness(
            status="DEGRADED",
            postgres="AVAILABLE" if postgres_ready else "UNAVAILABLE",
            postgis="UNAVAILABLE" if postgres_ready else "NOT_CHECKED",
        )
    return Readiness(status="AVAILABLE", postgres="AVAILABLE", postgis="AVAILABLE")
