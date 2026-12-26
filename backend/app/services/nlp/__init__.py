"""
NLP facade used by the API and the feedback pipeline.

analyze_text(text) returns ONE flat dict with sentiment, emotion and root-cause
fields - the same shape the nlp-service /analyze endpoint returns:

    sentiment_label, sentiment_score, confidence, emotion, emotion_score, all_emotions,
    root_cause, product_mentioned, department, severity, intent, entities, topics, stub
"""
import logging

from flask import current_app

logger = logging.getLogger(__name__)

_REQUIRED_KEYS = ("sentiment_label", "sentiment_score", "emotion", "root_cause", "department", "severity")


def analyze_text(text: str) -> dict:
    """Use the nlp-service when USE_NLP_SERVICE=true and reachable, else the built-in engine."""
    if current_app.config.get("USE_NLP_SERVICE"):
        remote = _call_nlp_service(text)
        if remote:
            return remote
    return analyze_locally(text)


def analyze_locally(text: str) -> dict:
    from app.services.nlp.root_cause import classify
    from app.services.nlp.sentiment_engine import get_engine

    engine = get_engine(
        use_transformers=current_app.config.get("NLP_USE_TRANSFORMERS", False),
        sentiment_model=current_app.config.get("NLP_SENTIMENT_MODEL"),
        emotion_model=current_app.config.get("NLP_EMOTION_MODEL"),
    )
    sentiment = engine.analyze(text)
    root = classify(text, sentiment["sentiment_label"], sentiment["sentiment_score"])
    return {**sentiment, **root}


def _call_nlp_service(text: str):
    try:
        import requests
        resp = requests.post(
            f"{current_app.config['NLP_SERVICE_URL'].rstrip('/')}/analyze",
            json={"feedback_id": "adhoc", "text": text},
            timeout=15,
        )
        resp.raise_for_status()
        data = (resp.json() or {}).get("data") or {}
        if all(k in data for k in _REQUIRED_KEYS):
            return data
        logger.warning("nlp-service response missing fields - falling back to built-in engine")
    except Exception as exc:
        logger.warning("nlp-service unavailable (%s) - falling back to built-in engine", exc)
    return None
