"""Prediction Routes"""
from flask import request
from flask_jwt_extended import get_jwt, jwt_required

from app.api.v1.prediction import prediction_bp
from app.middleware.auth import require_role
from app.models.enums import PredictionType
from app.models.prediction import Prediction
from app.services.predictions import compute_churn_scores
from app.utils.response import error_response, success_response
from app.utils.validators import validate_required_fields


def _tenant():
    return get_jwt().get("tenant_id")


def _latest(**filters):
    return (
        Prediction.query.filter_by(**filters)
        .filter(Prediction.tenant_id == _tenant())
        .order_by(Prediction.predicted_at.desc())
        .first()
    )


@prediction_bp.route("/churn/<uuid:user_id>", methods=["GET"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def get_churn(user_id):
    """GET /api/v1/predictions/churn/<user_id> - latest churn prediction."""
    pred = _latest(user_id=user_id, prediction_type=PredictionType.CHURN.value)
    if not pred:
        return error_response("No churn prediction found for this user", 404)
    return success_response(data={"prediction": pred.to_dict()})


@prediction_bp.route("/escalation/<uuid:ticket_id>", methods=["GET"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def get_escalation(ticket_id):
    """GET /api/v1/predictions/escalation/<ticket_id> (needs the ml-service)"""
    pred = _latest(ticket_id=ticket_id, prediction_type=PredictionType.ESCALATION.value)
    if not pred:
        return error_response("No escalation prediction found for this ticket", 404)
    return success_response(data={"prediction": pred.to_dict()})


@prediction_bp.route("/csat/<uuid:ticket_id>", methods=["GET"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def get_csat(ticket_id):
    """GET /api/v1/predictions/csat/<ticket_id> (needs the ml-service)"""
    pred = _latest(ticket_id=ticket_id, prediction_type=PredictionType.CSAT.value)
    if not pred:
        return error_response("No CSAT prediction found", 404)
    return success_response(data={"prediction": pred.to_dict()})


@prediction_bp.route("/resolution-time/<uuid:ticket_id>", methods=["GET"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def get_resolution_time(ticket_id):
    """GET /api/v1/predictions/resolution-time/<ticket_id> (needs the ml-service)"""
    pred = _latest(ticket_id=ticket_id, prediction_type=PredictionType.RESOLUTION_TIME.value)
    if not pred:
        return error_response("No resolution-time prediction found", 404)
    return success_response(data={"prediction": pred.to_dict()})


@prediction_bp.route("/explain", methods=["POST"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def explain_prediction():
    """POST /api/v1/predictions/explain   Body: { prediction_id } - reasons and features behind a prediction."""
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["prediction_id"])
    if err:
        return err

    pred = Prediction.query.filter(Prediction.id == data["prediction_id"], Prediction.tenant_id == _tenant()).first()
    if not pred:
        return error_response("Prediction not found", 404)
    return success_response(data={
        "prediction": pred.to_dict(),
        "explanation": pred.top_reasons or [],
        "features": pred.features_used or {},
    })


@prediction_bp.route("/batch/churn", methods=["POST"])
@jwt_required()
@require_role("manager", "executive", "admin")
def batch_churn():
    """POST /api/v1/predictions/batch/churn - recompute churn risk for every customer in the tenant."""
    days = min(max(request.args.get("days", 30, type=int), 1), 365)
    predictions = compute_churn_scores(_tenant(), days)
    return success_response(
        data={
            "customers_scored": len(predictions),
            "high_risk": sum(1 for p in predictions if p.risk_level == "HIGH"),
            "model_version": predictions[0].model_version if predictions else None,
        },
        message="Churn scores recomputed",
    )
