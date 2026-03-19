"""
TexFinOps Configuration Module
Handles environment variables and application settings using Pydantic Settings.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # Application
    app_name: str = "TexFinOps"
    app_version: str = "0.1.0"
    debug: bool = True
    environment: Literal["development", "staging", "production"] = "development"
    
    # Database
    database_url: str = "postgresql+asyncpg://texfinops:texfinops_secret_2026@db:5432/texfinops"
    
    # Redis
    redis_url: str = "redis://redis:6379/0"
    
    # Celery
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"
    
    # File Upload
    upload_dir: str = "/app/uploads"
    max_upload_size_mb: int = 50
    allowed_extensions: list[str] = ["pdf", "png", "jpg", "jpeg"]
    
    # LLM Configuration
    google_api_key: str | None = None
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    
    # Business Constants
    allowable_moisture_loss_percent: float = 0.005  # 0.5%
    kg_per_candy: float = 356.0
    
    @property
    def sync_database_url(self) -> str:
        """Get synchronous database URL for Alembic migrations."""
        return self.database_url.replace("postgresql+asyncpg", "postgresql+psycopg2")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
