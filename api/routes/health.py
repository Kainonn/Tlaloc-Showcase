"""Health check route."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from config.settings import get_settings


class HealthResponse(BaseModel):
    """Operational liveness payload."""

    status: Literal["ok"]
    service: str
    version: str
    environment: str


health_router = APIRouter(tags=["health"])


@health_router.get("/health", response_model=HealthResponse, summary="Liveness check")
def get_health() -> HealthResponse:
    """Fast, dependency-free liveness endpoint for monitoring and startup checks."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.version,
        environment=settings.environment,
    )


# Backward-compatible export used by the application assembly.
router = health_router
