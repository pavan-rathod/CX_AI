"""
CX AI - environment configuration.
Settings are read from environment variables (backend/.env is loaded for local runs).
"""
from dotenv import load_dotenv

load_dotenv()  # must run BEFORE the config modules are imported (they read os.environ)

from config.base import BaseConfig  # noqa: E402
from config.development import DevelopmentConfig  # noqa: E402
from config.production import ProductionConfig, StagingConfig  # noqa: E402
from config.testing import TestingConfig  # noqa: E402

# Used by create_app()
config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "staging": StagingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}

__all__ = [
    "BaseConfig",
    "DevelopmentConfig",
    "TestingConfig",
    "StagingConfig",
    "ProductionConfig",
    "config_map",
]
