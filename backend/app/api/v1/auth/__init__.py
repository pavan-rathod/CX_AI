from flask import Blueprint #pyright: ignore

auth_bp = Blueprint("auth", __name__)

from app.api.v1.auth import routes # registers routes
