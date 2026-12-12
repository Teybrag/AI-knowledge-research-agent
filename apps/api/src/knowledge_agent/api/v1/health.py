"""Health and readiness routes."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from knowledge_agent.core.config import get_settings
from knowledge_agent.db.session import get_db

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


@router.get("/ready", include_in_schema=True)
def readiness_check(session: Session = Depends(get_db)) -> dict[str, str]:
    """Confirm that the API can reach PostgreSQL before receiving work."""
    try:
        session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is not ready.") from exc
    return {"status": "ready"}
