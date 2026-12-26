"""Insights Studio API"""
from flask import Blueprint

insights_bp = Blueprint("insights", __name__)

from app.api.v1.insights import routes  # noqa: E402,F401
