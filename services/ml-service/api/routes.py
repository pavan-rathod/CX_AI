# ---------------------------------
# FLASK REST API
# ---------------------------------

"""
ML Service REST API.

Endpoints:
    POST /predict/churn <- churn prediction for a user
    POST /predict/escalation <- escalation prediction for a ticket
    POST /predict/csat <- CSAT prediction for a ticket
    POST /predict/resolution-time <- resolution time prediction
    POST /predict/all <- all 4 predictions in one call 
    POST /explain <- SHAP/LIME explanation for any prediction
    POST /retrain <- trigger model retraining
    GET /models/status <- model health + training metrics
    GET /health <- service health check
"""

import logging
from flask import Blueprint, request, jsonify    # pyright: ignore[reportMissingImports]
from predictors.predictor_registry import PredictorRegistry 

logger = logging.getLogger(__name__)
api_bp = Blueprint("api", __name__)

_registry: PredictorRegistry = None 

def set_registry(r: PredictorRegistry):
    global _registry
    _registry = r 

def get_registry() -> PredictorRegistry:
    global _registry
    if _registry is None:
        _registry = PredictorRegistry()
        _registry.initialize()
    return _registry

# --- Churn ------------------------
@api_bp.route("/predict/churn", methods=["POST"])
def predict_churn():
    data = request.get_json(silent=True) or {}
    user_stats = data.get("user_stats", data)
    explain = data.get("explain", True)
    try:
        result = get_registry().predict_churn(user_stats, explain=explain)
        return jsonify({"status": "success", "data": result}), 200 
    except Exception as exc:
        logger.exception("Churn prediction failed")
        return jsonify({"error": str(exc)}), 500
    
# --- Escalation --------------------
@api_bp.route("/predict/escalation", methods=["POST"])
def predict_escalation():
    data = request.get_json(silent=True) or {}
    ticket_data = data.get("ticket_data", data)
    explain = data.get("explain", True)
    try:
        result = get_registry().predict_escalation(ticket_data, explain=explain)
        return jsonify({"status": "success", "data": result}), 200
    except Exception as exc:
        logger.exception("Escalation prediction failed")
        return jsonify({"error": str(exc)}), 500
    
# --- CSAT --------------------------
@api_bp.route("/predict/csat", methods=["POST"])
def predict_csat():
    data = request.get_json(silent=True) or {}
    ticket_data = data.get("ticket_data", data)
    explain = data.get("explain", True)
    try:
        result = get_registry().predict_csat(ticket_data, explain=explain)
        return jsonify({"status": "success", "data": result}), 200
    except Exception as exc:
        logger.exception("CSAT prediction failed")
        return jsonify({"error": str(exc)}), 500 
    
# --- Resolution time --------------
@api_bp.route("/predict/resolution-time", methods=["POST"])
def predict_resolution_time():
    data = request.get_json(silent=True) or {}
    ticket_data = data.get("ticket_data", data)
    explain = data.get("explain", True)
    try:
        result = get_registry().predict_resolution_time(ticket_data, explain=explain)
        return jsonify({"status": "success", "data": result}), 200
    except Exception as exc:
        logger.exception("Resolution time prediction failed")
        return jsonify({"error": str(exc)}), 500 
    
# --- All predictions --------------
@api_bp.route("/predict/all", methods=["POST"])
def predict_all():
    """
    POST /predict/all
    Body: { user_stats: {...}, ticket_data: {...} }
    Runs all 4 models and returns combined result.
    """
    data = request.get_json(silent=True) or {}
    user_stats = data.get("user_stats", {})
    ticket_data = data.get("ticket_data", {})
    if not user_stats or not ticket_data:
        return jsonify({"error": "Both user_stats and ticket_data are required"}), 400
    try:
        result = get_registry().predict_all(user_stats, ticket_data)
        return jsonify({"status": "success", "data": result}), 200
    except Exception as exc:
        logger.exception("predict_all failed")
        return jsonify({"error": str(exc)}), 500 
    
# --- Explain ---------------------
@api_bp.route("/explain", methods=["POST"])
def explain():
    """
    POST /explain
    Body: { model_type: "churn"|"escalation"|"csat"|"resolution_time",
            features: {...}, method?: "shap"|"lime"|"auto" }
    """
    data = request.get_json(silent=True) or {}
    model_type = data.get("model_type", "churn")
    features = data.get("features", {})
    method = data.get("method", "auto")

    if not features:
        return jsonify({"error": "features dict is required"}), 400 
    
    reg = get_registry()
    model_map = {
        "churn": reg.churn,
        "escalation": reg.escalation,
        "csat": reg.csat,
        "resolution_time": reg.resolution,
    }
    model = model_map.get(model_type)
    if model is None:
        return jsonify({"error": f"Unknown model_type: {model_type}"}), 400
    
    try:
        result = reg.explainer.explain(model, features, method=method)
        return jsonify({"status": "success", "data": result}), 200 
    except Exception as exc:
        logger.exception("Explain failed")
        return jsonify({"error": str(exc)}), 500 
    
# --- Retrain ----------------------
@api_bp.route("/retrain", methods=["POST"])
def retrain():
    """
    POST /retrain
    Body: { model_type?: "all"|"churn"|"escalation"|"csat"|"resolution_time" }
    """
    data = request.get_json(silent=True) or {}
    model_type = data.get("model_type", "all")
    try:
        results = get_registry().retrain(model_type)
        return jsonify({"status": "success", "data": results}), 200
    except Exception as exc:
        logger.exception("Retrain failed")
        return jsonify({"error": str(exc)}), 500
    
# --- Model status -----------------
@api_bp.route("/models/status", methods=["GET"])
def models_status():
    return jsonify({"status": "success", "data": get_registry().status()}), 200

# --- Health ----------------------
@api_bp.route("/health", methods=["GET"])
def health():
    reg = get_registry()
    status = reg.status()
    all_ok = all(v["trained"] for v in status.values())
    return jsonify({
        "status": "ok" if all_ok else "degraded",
        "models": status,
    }), 200 if all_ok else 207