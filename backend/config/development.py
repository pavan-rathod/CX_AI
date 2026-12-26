"""Local development - SQLite, relaxed security, demo data on first boot."""
from datetime import timedelta

from config.base import BaseConfig, env_bool


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_ECHO = env_bool("SQLALCHEMY_ECHO", "false")   # set true to log every SQL statement
    AUTO_SEED_DEMO = env_bool("AUTO_SEED_DEMO", "true")      # demo users + data when the DB is empty
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)            # longer tokens for dev comfort
    RATELIMIT_ENABLED = False
