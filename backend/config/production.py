"""
Production / staging - strict security.
Secrets MUST come from the environment; validate() fails fast if they do not.
"""
import os

from config.base import BaseConfig, env_bool

_DEV_DEFAULTS = {"dev-secret-change-me", "dev-jwt-secret-change-me"}


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False
    AUTO_SEED_DEMO = False
    AUTO_CREATE_DB = env_bool("AUTO_CREATE_DB", "false")   # use `flask db upgrade` in production
    ALLOW_SELF_ROLE_SELECTION = False
    PROMETHEUS_METRICS_ENABLED = env_bool("PROMETHEUS_ENABLED", "true")
    LOG_LEVEL = "WARNING"
    CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "https://app.cxai.io").split(",") if o.strip()]

    @classmethod
    def validate(cls):
        """Fail fast if required secrets were never set via the environment."""
        required = ["SECRET_KEY", "JWT_SECRET_KEY", "DATABASE_URL"]
        missing = [k for k in required if not os.environ.get(k)]
        if missing:
            raise RuntimeError(f"Production config is missing required env vars: {missing}")
        if cls.SECRET_KEY in _DEV_DEFAULTS or cls.JWT_SECRET_KEY in _DEV_DEFAULTS:
            raise RuntimeError("Production SECRET_KEY / JWT_SECRET_KEY must not use the development defaults")


class StagingConfig(ProductionConfig):
    """Staging mirrors production but logs more."""
    LOG_LEVEL = "INFO"
