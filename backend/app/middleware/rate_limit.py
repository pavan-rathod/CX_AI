"""Re-exports the single Limiter created in app/__init__.py (storage is configured via RATELIMIT_STORAGE_URI)."""
from app import limiter  # noqa: F401

__all__ = ["limiter"]
