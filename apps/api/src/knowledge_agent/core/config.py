"""Environment-backed application settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings are read from process environment and an optional local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "AI Knowledge & Research Agent"
    app_env: str = "local"
    api_v1_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:54322/postgres"
    auth_mode: str = "local"
    local_dev_user_id: UUID = UUID("00000000-0000-4000-8000-000000000001")
    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    supabase_storage_bucket: str = "documents"
    storage_backend: Literal["local", "supabase"] = "local"
    storage_root: Path = Path("data/local")
    max_upload_bytes: int = 20 * 1024 * 1024
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "qwen2.5:3b"
    ollama_embedding_model: str = "nomic-embed-text"
    embedding_dimensions: int = 768
    retrieval_top_k: int = 6
    worker_poll_seconds: int = 3


@lru_cache
def get_settings() -> Settings:
    """Create settings once per process; tests can clear this cache when needed."""

    return Settings()
