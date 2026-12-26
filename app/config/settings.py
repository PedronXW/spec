"""Configuração do app via Pydantic Settings."""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração central carregada de variáveis de ambiente."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "demand-pipeline"
    env: str = "dev"
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    database_url: str = "postgresql://postgres:postgres@localhost:5432/demand_pipeline"
    redis_url: str = "redis://localhost:6379/0"

    llm_provider: str = "ollama"
    llm_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5-coder"
    llm_max_output_tokens: int = 1500
    llm_fallback_providers: str = ""
    llm_model_analyze: str = ""
    llm_model_implement: str = ""
    llm_model_test: str = ""
    llm_model_review: str = ""
    llm_timeout_seconds: int = 120
    openrouter_api_key: str = ""
    openai_api_key: str = ""
    bedrock_region: str = ""
    bedrock_model: str = "amazon.nova-lite-v1:0"
    stripe_secret_key: str = ""
    workos_client_id: str = ""
    workos_client_secret: str = ""
    workos_redirect_uri: str = ""
    verify_install_target: bool = False
    verify_services: bool = False
    verify_build: bool = False
    verify_smoke: bool = False
    verify_min_coverage: float = 0.8
    artifact_language: str = "en"
    auth_provider: str = "local"
    supabase_jwt_secret: str = ""
    supabase_jwks_url: str = ""
    supabase_audience: str = ""
    supabase_issuer: str = ""

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60
    jwt_refresh_days: int = 7

    telemetry_enabled: bool = False
    otel_service_name: str = "demand-pipeline"
    otel_exporter_otlp_endpoint: str = "http://localhost:4318"
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"

    github_token: str = ""
    github_app_id: int = 0
    github_app_private_key: str = ""
    github_webhook_secret: str = ""
    github_api_url: str = "https://api.github.com"
    github_provider: str = "local"
    github_repos_private: bool = True

    sandbox_image: str = "python:3.12-slim"
    sandbox_provider: str = "local"
    sandbox_timeout: int = 300
    sandbox_fallback_local: bool = False
    sandbox_volumes_from: str = ""
    scan_allowed_local_dirs: str = "/tmp"

    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"

    @model_validator(mode="after")
    def _reject_insecure_secrets_outside_dev(self) -> "Settings":
        if self.env != "dev" and self.jwt_secret == "change-me":
            raise ValueError("JWT_SECRET must be set outside dev environment")
        if self.env != "dev":
            origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
            if not origins or any("localhost" in o or "127.0.0.1" in o for o in origins):
                raise ValueError("CORS_ORIGINS must be explicit (no localhost) outside dev")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()