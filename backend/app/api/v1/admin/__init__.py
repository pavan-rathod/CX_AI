"""Admin API"""
from flask import Blueprint     #pyright: ignore

admin_bp = Blueprint("admin", __name__)

from app.api.v1.admin import routes     #pyright: ignore