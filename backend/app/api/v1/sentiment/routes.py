"""Sentiment Routes"""
from datetime import datetime, timedelta

from flask import current_app, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required
from sqlalchemy import func

from app import db
from app.api.v1.sentiment import sentiment_bp
from app.models.feedback import Feedback
from app.services.nlp import analyze_text
from app.utils.response import error_response, success_response
from app.utils.validators import validate_required_fields


def _scoped(query):
    claims = get_jwt()
    query = query.filter(Feedback.tenant_id == claims.get("tenant_id"))
    if claims.get("role") == "customer":
        query = query.filter(Feedback.user_id == get_jwt_identity())
    return query


@sentiment_bp.route("/<uuid:feedback_id>", methods=["GET"])
@jwt_required()
def get_sentiment(feedback_id):
    """GET /api/v1/sentiment/<feedback_id> - stored sentiment result."""
    fb = _scoped(Feedback.query).filter(Feedback.id == feedback_id).first()
    if not fb:
        return error_response("Feedback not found", 404)
    if not fb.sentiment_result:
        return error_response("Sentiment not yet analysed - still processing", 202, code="PENDING")
    return success_response(data={"sentiment": fb.sentiment_result.to_dict()})


@sentiment_bp.route("/analyze", methods=["POST"])
@jwt_required()
def analyze_on_demand():
    """
    POST /api/v1/sentiment/analyze   Body: { text }
    Synchronous analysis for live previews (Agent Copilot). Nothing is stored.
    """
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["text"])
    if err:
        return err
    text = str(data["text"]).strip()
    if not text:
        return error_response("Text is empty", 400)

    try:
        return success_response(data={"result": analyze_text(text[:5000])})
    except Exception as exc:
        current_app.logger.error("On-demand sentiment failed: %s", exc)
        return error_response("NLP service unavailable", 503, code="NLP_UNAVAILABLE")


@sentiment_bp.route("/summary", methods=["GET"])
@jwt_required()
def sentiment_summary():
    """GET /api/v1/sentiment/summary?days=7 - sentiment counts for the tenant."""
    days = request.args.get("days", 7, type=int)
    since = datetime.utcnow() - timedelta(days=days)

    rows = (
        _scoped(db.session.query(Feedback.sentiment_label, func.count(Feedback.id)))
        .filter(Feedback.created_at >= since, Feedback.sentiment_label.isnot(None))
        .group_by(Feedback.sentiment_label)
        .all()
    )
    return success_response(data={"summary": {label: count for label, count in rows}, "period_days": days})
