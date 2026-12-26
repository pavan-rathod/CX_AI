"""CI / unit tests - in-memory SQLite, no external services."""
from datetime import timedelta

from config.base import BaseConfig


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    AUTO_CREATE_DB = True
    AUTO_SEED_DEMO = False
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    RATELIMIT_ENABLED = False
    CACHE_TYPE = "SimpleCache"
    CACHE_REDIS_URL = None
    PROMETHEUS_METRICS_ENABLED = False
    PROCESSING_MODE = "inline"
    USE_NLP_SERVICE = False
    NLP_USE_TRANSFORMERS = False
    LOG_LEVEL = "ERROR"
