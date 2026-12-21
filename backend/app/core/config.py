"""Central configuration system.

All runtime configuration is read from environment variables (optionally via a
`.env` file) using pydantic-settings. Secrets are NEVER hardcoded — defaults
below are development-only placeholders that MUST be overridden in production.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings resolved from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ------------------------------------------------------------------ app
    project_name: str = "AI-Driven Cyber Threat Intelligence Platform"
    api_v1_prefix: str = "/api/v1"
    version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    # ------------------------------------------------------------- database
    database_url: str = (
        "postgresql+psycopg2://cti:cti_dev_password@localhost:5432/cti_platform"
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_echo: bool = False
    # Development conveniences. Production deployments should set both to
    # false and manage schema through Alembic migrations.
    auto_create_tables: bool = True
    auto_seed: bool = True

    # ----------------------------------------------------------------- auth
    # Development placeholder — override via JWT_SECRET in production.
    jwt_secret: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    # Bootstrap admin (created idempotently on first start when a password is
    # provided). Leave BOOTSTRAP_ADMIN_PASSWORD empty to skip admin creation.
    bootstrap_admin_username: str = "admin"
    bootstrap_admin_email: str = "admin@example.com"
    bootstrap_admin_password: str = ""

    # ----------------------------------------------------------------- cors
    cors_origins: str = (
        "http://localhost:5173,http://localhost:3000,http://localhost:8080"
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # -------------------------------------------------------------- logging
    log_level: str = "INFO"
    log_format: str = "text"  # text | json

    # ------------------------------------------------------------------- ml
    model_store_path: str = "models"
    ml_confidence_threshold: float = 0.75

    # ----------------------------------------------------------- risk engine
    risk_weight_ml: float = 0.40
    risk_weight_cti: float = 0.25
    risk_weight_behavioral: float = 0.15
    risk_weight_frequency: float = 0.10
    risk_weight_asset_criticality: float = 0.10
    # Severity bands (inclusive upper bounds, score is 0-100)
    severity_low_max: int = 29
    severity_medium_max: int = 59
    severity_high_max: int = 79

    # --------------------------------------------------- detection pipeline
    correlation_window_seconds: int = 30
    correlation_max_events: int = 100

    # ----------------------------------------------------------------- soar
    # SAFETY DEFAULTS: dry-run on, auto-response off.
    dry_run_mode: bool = True
    auto_response_enabled: bool = False
    block_duration_minutes: int = 30

    # ------------------------------------------------------------------ cti
    cti_api_key: str = ""
    cti_timeout_seconds: float = 5.0
    cti_cache_ttl_seconds: int = 3600

    # ------------------------------------------------------------------ aws
    aws_enabled: bool = False
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    aws_max_scaling_capacity: int = 4
    aws_scale_out_cpu_threshold: float = 70.0
    aws_scale_in_cpu_threshold: float = 30.0
    aws_scaling_cooldown_seconds: int = 300

    # ------------------------------------------------------------- websocket
    ws_heartbeat_seconds: int = 30

    # ------------------------------------------------------------ validation
    def validate_risk_weights(self) -> None:
        """Raise if the configured risk weights do not sum to 1.0."""
        total = (
            self.risk_weight_ml
            + self.risk_weight_cti
            + self.risk_weight_behavioral
            + self.risk_weight_frequency
            + self.risk_weight_asset_criticality
        )
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Risk weights must sum to 1.0 (got {total:.4f})")

    def severity_for_score(self, score: int) -> str:
        """Map a 0-100 risk score to a severity band."""
        if score <= self.severity_low_max:
            return "LOW"
        if score <= self.severity_medium_max:
            return "MEDIUM"
        if score <= self.severity_high_max:
            return "HIGH"
        return "CRITICAL"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()
