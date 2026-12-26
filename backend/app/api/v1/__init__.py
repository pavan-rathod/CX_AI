"""API v1 - registers every blueprint under /api/v1."""
from datetime import datetime

from flask import Blueprint, jsonify

api_v1_bp = Blueprint("api_v1", __name__)


@api_v1_bp.route("/health", methods=["GET"])
def health_check():
    """Liveness probe (no auth)."""
    return jsonify({
        "status": "ok",
        "service": "cx-ai-backend",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
    })


from app.api.v1.admin import admin_bp  # noqa: E402
from app.api.v1.auth import auth_bp  # noqa: E402
from app.api.v1.dashboard import dashboard_bp  # noqa: E402
from app.api.v1.feedback import feedback_bp  # noqa: E402
from app.api.v1.prediction import prediction_bp  # noqa: E402
from app.api.v1.rag import rag_bp  # noqa: E402
from app.api.v1.sentiment import sentiment_bp  # noqa: E402
from app.api.v1.tickets import tickets_bp  # noqa: E402
from app.api.v1.insights import insights_bp  # noqa: E402

api_v1_bp.register_blueprint(auth_bp, url_prefix="/auth")
api_v1_bp.register_blueprint(feedback_bp, url_prefix="/feedback")
api_v1_bp.register_blueprint(sentiment_bp, url_prefix="/sentiment")
api_v1_bp.register_blueprint(prediction_bp, url_prefix="/predictions")
api_v1_bp.register_blueprint(dashboard_bp, url_prefix="/dashboard")
api_v1_bp.register_blueprint(rag_bp, url_prefix="/rag")
api_v1_bp.register_blueprint(admin_bp, url_prefix="/admin")
api_v1_bp.register_blueprint(tickets_bp, url_prefix="/tickets")
api_v1_bp.register_blueprint(insights_bp, url_prefix="/insights")
