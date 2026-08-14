"""Application settings, loaded from environment / .env.

Every external integration and AI provider is optional: absence of a value
here must never raise at import time — modules that need a given key check
for it at call time and degrade to a local/deterministic fallback.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET_KEY = "dev-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    secret_key: str = DEV_SECRET_KEY
    # Dedicated key for encrypting secrets-at-rest (AI provider API keys, etc.),
    # separate from secret_key (used for JWT signing). Rotating secret_key must
    # never silently corrupt already-encrypted secrets; when unset, encryption
    # falls back to deriving a key from secret_key (see app.core.security).
    encryption_key: str | None = None

    # Explicit CORS allow-list (comma-separated in .env, e.g.
    # "https://app.example.com,https://admin.example.com"). Required because
    # allow_credentials=True cannot be safely combined with a wildcard origin.
    cors_allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
    ]

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    database_url: str = "postgresql+asyncpg://wip:wip@localhost:5432/wip"
    redis_url: str = "redis://localhost:6379/0"
    use_celery: bool = False

    # Evidence storage
    evidence_storage_backend: str = "local"  # "local" | "s3"
    evidence_local_path: str = "./evidence_data"
    evidence_s3_bucket: str | None = None
    evidence_s3_endpoint_url: str | None = None
    evidence_s3_access_key: str | None = None
    evidence_s3_secret_key: str | None = None

    # Email / alerting
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_address: str = "alerts@example.com"

    # GitHub / GitLab integration (opt-in dev task push / draft PR only)
    github_token: str | None = None
    github_default_repo: str | None = None
    gitlab_token: str | None = None
    gitlab_default_project: str | None = None

    # Chat notification webhooks (optional)
    slack_webhook_url: str | None = None
    discord_webhook_url: str | None = None

    # Cloudflare (optional; cache purge / analytics)
    cloudflare_api_token: str | None = None
    cloudflare_zone_id: str | None = None

    # Optional external SEO/analytics enhancements
    google_pagespeed_api_key: str | None = None
    google_crux_api_key: str | None = None
    google_search_console_client_id: str | None = None
    google_search_console_client_secret: str | None = None
    google_analytics_4_client_id: str | None = None
    google_analytics_4_client_secret: str | None = None
    bing_webmaster_api_key: str | None = None
    dataforseo_login: str | None = None
    dataforseo_password: str | None = None
    ahrefs_api_key: str | None = None
    semrush_api_key: str | None = None

    # POEM Researcher — Earned Media APIs (all optional)
    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    youtube_data_api_key: str | None = None
    searxng_base_url: str | None = None   # e.g. http://localhost:8080
    exa_api_key: str | None = None
    tavily_api_key: str | None = None

    # Crawler defaults
    crawler_max_pages: int = 1200
    crawler_max_depth: int = 8
    crawler_concurrency: int = 5
    crawler_user_agent: str = "WebsiteIntelligencePlatformBot/1.0 (+https://example.com/bot)"
    crawler_respect_robots_txt: bool = True

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @model_validator(mode="after")
    def _validate_production_secrets(self) -> "Settings":
        if self.is_production and (not self.secret_key or self.secret_key == DEV_SECRET_KEY):
            raise ValueError(
                "SECRET_KEY must be set to a strong, unique value when ENVIRONMENT=production "
                "(generate one with: openssl rand -hex 32)"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
