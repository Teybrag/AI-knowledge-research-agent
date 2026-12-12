"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from knowledge_agent.api.v1.documents import router as documents_router
from knowledge_agent.api.v1.health import router as health_router
from knowledge_agent.api.v1.libraries import router as libraries_router
from knowledge_agent.api.v1.research import router as research_router
from knowledge_agent.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="A private document research API that returns answers with source evidence.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(libraries_router, prefix=settings.api_v1_prefix)
app.include_router(documents_router, prefix=settings.api_v1_prefix)
app.include_router(research_router, prefix=settings.api_v1_prefix)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    """Point developers to the generated API reference."""

    return {"service": settings.app_name, "docs": "/docs", "health": "/api/v1/health"}
