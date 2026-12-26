from flask import Blueprint     #pyright: ignore

feedback_bp = Blueprint("feedback", __name__)

from app.api.v1.feedback import routes #pyright: ignore
