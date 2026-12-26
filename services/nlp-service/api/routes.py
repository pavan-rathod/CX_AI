# -----------------------------
# FLASK API SERVER 
# -----------------------------

"""
NLP Service REST API - exposes the pipeline over HTTP so the Flask backend (and any other service) can call it synchronously.

Endpoints:
    POST /analyze - single text analysis
    POST /analyze/batch - batch analysis
    GET /health - health + model status
    GET /models - list loaded models
"""

import logging
from flask import Blueprint, request, jsonify # pyright: ignore[reportMissingImports]
from processors.nlp_pipeline import NLPPipeline

logger = logging.getLogger(__name__)
api_bp = Blueprint("api", __name__)

# Singleton pipeline (loaded once at startup by app.py)
_pipeline: NLPPipeline = None 

def set_pipeline(p: NLPPipeline):
    global _pipeline
    _pipeline = p 

def get_pipeline() -> NLPPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = NLPPipeline()
    return _pipeline

# --- Analyze single -------------
@api_bp.route("/analyze", methods=["POST"])
def analyze():
    """
    POST /analyze
    Body: { feedback_id, text, tenant_id?, user_id?, source? }
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()

    if not text:
        return jsonify({"error": "Missing required field: text"}), 400
    
    try:
        result = get_pipeline().process(
            feedback_id = data.get("feedback_id", "adhoc"),
            raw_text = text,
            tenant_id = data.get("tenant_id"),
            user_id = data.get("user_id"),
            source = data.get("source", "api"),
        )
        return jsonify({"status": "success", "data": result}), 200
    except Exception as exc:
        logger.exception("Analyze failed")
        return jsonify({"error": str(exc)}), 500
    
# --- Batch analyze --------------
@api_bp.route("/analyze/batch", methods=["POST"])
def analyze_batch():
    """
    POST /analyze/batch
    Body: { items: [{ feedback_id, text, tenant_id?, user_id? }, ...] }
    """
    data = request.get_json(silent=True) or {}
    items = data.get("items", [])

    if not items:
        return jsonify({"error": "items list is empty"}), 400
    if len(items) > 100:
        return jsonify({"error": "Maximum batch size is 100"}), 400
    
    try:
        results = get_pipeline().process_batch(items)
        return jsonify({
            "status": "success",
            "data": results,
            "count": len(results),
        }), 200
    except Exception as exc:
        logger.exception("Batch analyze failed")
        return jsonify({"error": str(exc)}), 500
    
# --- Sentiment only -------------
@api_bp.route("/sentiment", methods=["POST"])
def sentiment_only():
    """
    POST /sentiment 
    Body: { text }
    Lightweight endpoint - runs only sentiment + emotion, skips root cause.
    Used by Agent Copilot for instant previews.
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"error": "Missing text"}), 400
    
    pipeline = get_pipeline()
    sentiment = pipeline.sentiment_engine.analyze(text)
    emotion = pipeline.emotion_engine.analyze(text)

    return jsonify({
        "status": "success",
        "data": {**sentiment, **emotion},
    }), 200 

# --- Health ----------------------
@api_bp.route("/health", methods=["GET"])
def health():
    from utils.model_loader import registry
    loaded = registry.list_loaded()
    return jsonify({
        "status": "ok",
        "models_loaded": loaded,
        "models_count": len(loaded),
    }), 200 

# --- Model list ------------------
@api_bp.route("/models", methods=["GET"])
def models():
    from utils.model_loader import registry
    return jsonify({
        "loaded": registry.list_loaded(),
    }), 200

