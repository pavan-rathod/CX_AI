"""Dashboard API"""
from flask import Blueprint     #pyright: ignore

dashboard_bp = Blueprint("dashboard", __name__)

from app.api.v1.dashboard import routes     #pyright: ignore