"""
Heuristic churn-risk scoring so the Executive dashboard works without the ML service.

Score = baseline + share of negative feedback + volume of negative feedback
        + unresolved tickets + escalation + critical severity   (clamped to 0.99)
Each prediction stores human-readable `top_reasons` and the `features_used`.
Swap this for services/ml-service predictions later: the Prediction table is the same.
"""
from datetime import datetime, timedelta

from app import db
from app.models.enums import PredictionType
from app.models.feedback import Feedback
from app.models.prediction import Prediction
from app.models.ticket import Ticket
from app.models.user import User

MODEL_VERSION = "heuristic-v1"
_RESOLVED = ("resolved", "closed")


def risk_level(score: float) -> str:
    return "HIGH" if score >= 0.7 else "MEDIUM" if score >= 0.4 else "LOW"


def score_user(user, days: int = 30):
    """Return an (unsaved) Prediction for one customer, or None if they have no recent feedback."""
    since = datetime.utcnow() - timedelta(days=days)
    feedback = Feedback.query.filter(Feedback.user_id == user.id, Feedback.created_at >= since).all()
    if not feedback:
        return None
    tickets = Ticket.query.filter(Ticket.created_by == user.id, Ticket.created_at >= since).all()

    negative = [f for f in feedback if f.sentiment_label == "NEGATIVE"]
    unresolved = [t for t in tickets if t.status not in _RESOLVED]
    escalated = [t for t in tickets if t.status == "escalated"]
    critical = [t for t in tickets if t.severity == "CRITICAL"]
    neg_share = len(negative) / len(feedback)

    score = (
        0.08
        + 0.42 * neg_share
        + 0.06 * min(len(negative), 5)
        + 0.07 * min(len(unresolved), 3)
        + (0.10 if escalated else 0.0)
        + (0.08 if critical else 0.0)
    )
    score = round(min(score, 0.99), 4)

    reasons = []
    if negative:
        reasons.append(f"{len(negative)} negative feedback in {days} days")
    if unresolved:
        reasons.append(f"{len(unresolved)} unresolved ticket{'s' if len(unresolved) != 1 else ''}")
    if escalated:
        reasons.append("Escalated ticket")
    if critical:
        reasons.append("Critical severity issue")
    if not reasons:
        reasons.append("Mostly positive recent feedback")

    return Prediction(
        tenant_id=user.tenant_id,
        user_id=user.id,
        prediction_type=PredictionType.CHURN.value,
        score=score,
        risk_level=risk_level(score),
        features_used={
            "window_days": days,
            "feedback_count": len(feedback),
            "negative_count": len(negative),
            "negative_share": round(neg_share, 3),
            "unresolved_tickets": len(unresolved),
            "escalated_tickets": len(escalated),
            "critical_tickets": len(critical),
        },
        top_reasons=reasons[:4],
        model_version=MODEL_VERSION,
    )


def _replace(user, prediction):
    Prediction.query.filter_by(
        user_id=user.id, prediction_type=PredictionType.CHURN.value, model_version=MODEL_VERSION
    ).delete()
    db.session.add(prediction)


def compute_churn_scores(tenant_id=None, days: int = 30) -> list:
    """Recompute churn risk for every active customer of a tenant. Returns the saved predictions."""
    customers = User.query.filter_by(role="customer", is_active=True, tenant_id=tenant_id).all()
    saved = []
    for user in customers:
        prediction = score_user(user, days)
        if prediction is not None:
            _replace(user, prediction)
            saved.append(prediction)
    db.session.commit()
    return saved


def refresh_churn_for_user(user_id, days: int = 30):
    """Recompute one customer's score (called after each new feedback). Returns the Prediction or None."""
    user = db.session.get(User, user_id)
    if user is None or user.role != "customer":
        return None
    prediction = score_user(user, days)
    if prediction is None:
        return None
    _replace(user, prediction)
    db.session.commit()
    return prediction
