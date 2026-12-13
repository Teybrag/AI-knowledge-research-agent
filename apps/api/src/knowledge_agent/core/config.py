"""Environment-backed application settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import AliasChoices, Field, SecretStr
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
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:54322/postgres",
        validation_alias=AliasChoices("DATABASE_URL", "POSTGRES_URL"),
    )
    database_pool_size: int = 5
    database_max_overflow: int = 5
    auth_mode: str = "local"
    local_dev_user_id: UUID = UUID("00000000-0000-4000-8000-000000000001")
    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    supabase_storage_bucket: str = "documents"
    storage_backend: Literal["local", "supabase"] = "local"
    storage_root: Path = Path("data/local")
    max_upload_bytes: int = 20 * 1024 * 1024
    ai_backend: Literal["ollama", "extractive", "vercel_gateway"] = "ollama"
    ingestion_queue: Literal["local", "vercel"] = "local"
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "qwen2.5:3b"
    ollama_embedding_model: str = "nomic-embed-text"
    ai_gateway_model: str = "meta/muse-ember-1.1"
    ai_gateway_api_key: SecretStr | None = None
    vercel_oidc_token: SecretStr | None = None
    embedding_dimensions: int = 768
    retrieval_top_k: int = 6
    worker_poll_seconds: int = 3

    @property
    def research_model_name(self) -> str:
        if self.ai_backend == "extractive":
            return "extractive evidence search"
        if self.ai_backend == "vercel_gateway":
            return self.ai_gateway_model
        return self.ollama_chat_model

    def model_for_research_request(self, use_hosted_ai: bool) -> str:
        if self.ai_backend == "vercel_gateway" and not use_hosted_ai:
            return "source-only evidence search"
        return self.research_model_name

    @property
    def embedding_model_name(self) -> str:
        return (
            "feature-hash-v1"
            if self.ai_backend in {"extractive", "vercel_gateway"}
            else self.ollama_embedding_model
        )


@lru_cache
def get_settings() -> Settings:
    """Create settings once per process; tests can clear this cache when needed."""

    return Settings()
