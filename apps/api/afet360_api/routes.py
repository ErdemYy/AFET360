from datetime import UTC, datetime
from importlib.metadata import version

from fastapi import APIRouter, Request, Response

from .database import probe
from .schemas import Capability, Liveness, Readiness, SystemInfo

router = APIRouter()

NOT_IMPLEMENTED = (
    "wildfire_forecasting", "earthquake_scenario_analysis", "flood_forecasting",
    "landslide_analysis", "cascading_hazard_intelligence",
)


@router.get("/health/live")
async def live() -> Liveness:
    return Liveness()


@router.get("/health/ready", responses={503: {"model": Readiness}})
async def ready(request: Request, response: Response) -> Readiness:
    result = await probe(request.app.state.engine, request.app.state.settings.readiness_timeout)
    if result.status != "AVAILABLE":
        response.status_code = 503
    return result


@router.get("/api/v1/system/info")
async def info(request: Request) -> SystemInfo:
    return SystemInfo(
        version=version("afet360-api"),
        environment=request.app.state.settings.env,
        checked_at=datetime.now(UTC),
    )


@router.get("/api/v1/system/capabilities")
async def capabilities() -> list[Capability]:
    return [
        Capability(id="system_diagnostics", status="AVAILABLE"),
        Capability(id="live_data_sources", status="DISABLED"),
        *(Capability(id=name, status="NOT_IMPLEMENTED") for name in NOT_IMPLEMENTED),
    ]
