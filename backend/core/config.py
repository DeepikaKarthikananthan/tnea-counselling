"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for FastAPI. Validates required keys at import time."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Supabase (required for API + repositories) ---
    supabase_url: str = Field(..., description="Project URL from Supabase dashboard")
    supabase_service_role_key: str = Field(
        ...,
        description="Service role key; server-only, bypasses RLS — never expose to browser",
    )
    supabase_anon_key: str | None = Field(
        default=None,
        description="Optional anon key for server-side actions that should respect RLS",
    )

    # --- Security ---
    jwt_secret: str = Field(..., min_length=16, description="Secret for signing/verifying JWTs")
    cors_allowed_origins: str = Field(
        ...,
        description="Comma-separated browser origins allowed by CORS, e.g. http://localhost:3000",
    )

    # --- Supabase Storage (optional; derived from SUPABASE_URL when unset) ---
    supabase_storage_url: str | None = Field(
        default=None,
        description="Public storage base URL; defaults to {SUPABASE_URL}/storage/v1",
    )

    # --- AI (wired for future phases) ---
    gemini_api_key: str | None = Field(
        default=None,
        description="Google AI Studio / Gemini API key for Flash model",
    )

    # --- App metadata ---
    app_name: str = Field(default="TNEA AI Counselling Assistant API")
    debug: bool = Field(default=False)

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated env string."""
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    @property
    def storage_public_base(self) -> str:
        """Base URL for Supabase Storage public objects."""
        if self.supabase_storage_url:
            return self.supabase_storage_url.rstrip("/")
        return f"{self.supabase_url.rstrip('/')}/storage/v1"


@lru_cache
def get_settings() -> Settings:
    """Singleton settings instance (cached for process lifetime)."""
    return Settings()


def validate_settings_on_startup() -> None:
    """
    Explicit startup validation.
    Ensures misconfiguration fails fast with a clear error message.
    """
    _ = get_settings()
