"""Health and readiness routes."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from knowledge_agent.core.config import get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Small response used by local tooling and hosting health checks."""

    status: Literal["ok"]
    service: str
    environment: str


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Report that the API process is alive; dependencies are checked separately later."""

    settings = get_settings()
    return HealthResponse(status="ok", service=settings.app_name, environment=settings.app_env)
