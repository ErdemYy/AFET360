import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from .avalanche.routes import router as avalanche_router
from .config import Settings, get_settings
from .database import create_engine
from .drought.routes import router as drought_router
from .earthquake.routes import router as earthquake_foundation_router
from .flood.routes import router as flood_router
from .geospatial_routes import router as geospatial_router
from .integration.routes import router as integration_router
from .landslide.routes import router as landslide_router
from .live.routes import router as live_router
from .meteorology.routes import router as meteorology_router
from .operational.earthquake_routes import router as earthquake_router
from .operational.historical_routes import router as historical_router
from .operational.routes import router as operational_router
from .operational.weather_routes import router as weather_router
from .operational.wildfire_routes import router as wildfire_router
from .routes import router
from .terrain.routes import router as terrain_router
from .tsunami.routes import router as tsunami_router

logger = logging.getLogger("afet360.api")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings)
        app.state.engine = engine
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(
        title="AFET360",
        docs_url="/docs" if settings.env == "development" else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=[],
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "[::1]"],
        www_redirect=False,
    )
    app.include_router(router)
    app.include_router(operational_router)
    app.include_router(weather_router)
    app.include_router(wildfire_router)
    app.include_router(earthquake_router)
    app.include_router(earthquake_foundation_router)
    app.include_router(historical_router)
    app.include_router(geospatial_router)
    app.include_router(terrain_router)
    app.include_router(flood_router)
    app.include_router(landslide_router)
    app.include_router(meteorology_router)
    app.include_router(drought_router)
    app.include_router(avalanche_router)
    app.include_router(tsunami_router)
    app.include_router(integration_router)
    app.include_router(live_router)

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        _request: Request, _error: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse({"detail": "Invalid request"}, status_code=422)

    @app.middleware("http")
    async def sanitize_errors(request: Request, call_next):  # type: ignore[no-untyped-def]
        if request.headers.get("transfer-encoding") or request.headers.get(
            "content-length"
        ) not in (None, "0"):
            return JSONResponse({"detail": "Request body not allowed"}, status_code=413)
        try:
            return await call_next(request)
        except Exception:
            logger.error("request_failed")
            return JSONResponse({"detail": "Internal service error"}, status_code=500)

    return app
