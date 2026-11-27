from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Validated, environment-driven application configuration.

    No credential, model name or URL is hardcoded as a production value; the
    defaults only support a local developer checkout.
    """

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://postgres@localhost:5432/regulens_ai"
    redis_url: str | None = None
    jwt_secret: str = Field(default="change-me-in-local-development", min_length=16)
    access_token_expire_minutes: int = 480
    llm_provider: str = "mock"
    openai_api_key: str | None = None
    openai_model: str | None = None
    openai_base_url: str | None = None
    embedding_provider: str = "local"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    vector_backend: str = "python"
    upload_directory: str = "./uploads"
    max_upload_size_mb: int = 20
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    enable_regulatory_monitoring: bool = False
    enable_policy_qa: bool = True
    demo_mode: bool = True
    high_confidence_threshold: float = 0.85
    medium_confidence_threshold: float = 0.65
    keep_alive_enabled: bool = True
    keep_alive_interval_seconds: int = 600
    keep_alive_url: str | None = None
    render_external_url: str | None = Field(default=None, alias="RENDER_EXTERNAL_URL")
    frontend_url: str | None = None

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if isinstance(value, str):
            # Render and other cloud providers inject postgres:// or postgresql://
            # SQLAlchemy 2 with psycopg v3 requires postgresql+psycopg://
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value[len("postgres://"):]
            if value.startswith("postgresql://") and not value.startswith("postgresql+"):
                return "postgresql+psycopg://" + value[len("postgresql://"):]
        return value

    @field_validator("llm_provider")
    @classmethod
    def validate_llm_provider(cls, value: str) -> str:
        if value not in {"openai", "mock"}:
            raise ValueError("LLM_PROVIDER must be 'openai' or 'mock'")
        return value

    @field_validator("vector_backend")
    @classmethod
    def validate_vector_backend(cls, value: str) -> str:
        if value not in {"python", "pgvector"}:
            raise ValueError("VECTOR_BACKEND must be 'python' or 'pgvector'")
        return value

    @field_validator("openai_model")
    @classmethod
    def validate_model(cls, value: str | None) -> str | None:
        if value and len(value.strip()) == 0:
            return None
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_directory)
        return path if path.is_absolute() else PROJECT_ROOT / path

    @property
    def workflow_config_path(self) -> Path:
        return PROJECT_ROOT / "packages" / "shared-config" / "workflow.yaml"

    @property
    def rules_path(self) -> Path:
        return PROJECT_ROOT / "packages" / "compliance-rules" / "rules.json"

    @property
    def confidence_config_path(self) -> Path:
        return PROJECT_ROOT / "packages" / "shared-config" / "confidence.json"

    @property
    def effective_llm_model(self) -> str:
        return self.openai_model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
