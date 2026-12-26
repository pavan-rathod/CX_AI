"""
Feedback processing pipeline:  analyse -> store results -> open a ticket -> notify.

PROCESSING_MODE=inline (default): everything happens inside the API request.
PROCESSING_MODE=kafka           : publish to Kafka for the nlp-service; if Kafka is
                                  unreachable the feedback is processed inline instead.
"""
import logging
from datetime import datetime, timedelta

from flask import current_app

from app import db
from app.models.enums import FeedbackStatus, TicketStatus
from app.models.root_cause import RootCauseResult
from app.models.sentiment import SentimentResult
from app.models.ticket import Ticket
from app.models.user import User
from app.services.nlp import analyze_text

logger = logging.getLogger(__name__)

_SLA_HOURS = {"LOW": 72, "MEDIUM": 48, "HIGH": 24, "CRITICAL": 4}
_OPEN_STATUSES = (TicketStatus.OPEN.value, TicketStatus.IN_PROGRESS.value, TicketStatus.ESCALATED.value)


def sla_hours(severity: str) -> int:
    return _SLA_HOURS.get(severity or "MEDIUM", 48)


def pick_agent_id(tenant_id):
    """Agent with the fewest open tickets (simple load balancing); None when there are no agents."""
    agents = User.query.filter_by(role="agent", is_active=True, tenant_id=tenant_id).all()
    if not agents:
        return None

    def load(agent):
        return Ticket.query.filter(Ticket.assigned_to == agent.id, Ticket.status.in_(_OPEN_STATUSES)).count()

    return min(agents, key=load).id


def apply_analysis(feedback, analysis: dict):
    """
    Write analysis results onto `feedback` and open a ticket for negative feedback.
    Does NOT commit. Returns the Ticket (new or existing) or None.
    """
    text = feedback.cleaned_text or feedback.raw_text
    label = analysis.get("sentiment_label") or "NEUTRAL"
    score = analysis.get("sentiment_score") or 0.5

    feedback.sentiment_label = label
    feedback.sentiment_score = score
    feedback.emotion = analysis.get("emotion")
    feedback.status = FeedbackStatus.PROCESSED.value

    sentiment = feedback.sentiment_result
    if sentiment is None:
        sentiment = SentimentResult()
        feedback.sentiment_result = sentiment
    sentiment.sentiment_label = label
    sentiment.sentiment_score = score
    sentiment.emotion = analysis.get("emotion")
    sentiment.emotion_score = analysis.get("emotion_score")
    sentiment.all_emotions = analysis.get("all_emotions")
    sentiment.confidence = analysis.get("confidence") or score
    sentiment.model_version = analysis.get("model_used") or "nlp-service"

    root = feedback.root_cause_result
    if root is None:
        root = RootCauseResult()
        feedback.root_cause_result = root
    root.root_cause = analysis.get("root_cause")
    root.product_mentioned = analysis.get("product_mentioned")
    root.department = analysis.get("department")
    root.severity = analysis.get("severity") or "MEDIUM"
    root.intent = analysis.get("intent")
    root.entities = analysis.get("entities")
    root.topics = analysis.get("topics")

    ticket = feedback.ticket
    if ticket is None and label == "NEGATIVE":
        severity = analysis.get("severity") or "MEDIUM"
        ticket = Ticket(
            tenant_id=feedback.tenant_id,
            created_by=feedback.user_id,
            assigned_to=pick_agent_id(feedback.tenant_id),
            subject=text[:80],
            description=text,
            root_cause=analysis.get("root_cause"),
            department=analysis.get("department"),
            severity=severity,
            status=TicketStatus.ESCALATED.value if severity == "CRITICAL" else TicketStatus.OPEN.value,
            estimated_resolution_at=datetime.utcnow() + timedelta(hours=sla_hours(severity)),
        )
        feedback.ticket = ticket
    return ticket


def process_inline(feedback) -> dict:
    """Analyse, store, commit, then refresh churn risk and notify staff in real time."""
    analysis = analyze_text(feedback.cleaned_text or feedback.raw_text)
    ticket = apply_analysis(feedback, analysis)
    db.session.commit()
    _after_commit(feedback, ticket, analysis)
    return analysis


def process_feedback(feedback) -> bool:
    """Route one feedback item according to PROCESSING_MODE. True = already processed."""
    if current_app.config.get("PROCESSING_MODE") == "kafka":
        from app.services.kafka.producer import publish_feedback
        if publish_feedback(feedback):
            return False  # queued - results arrive asynchronously
        current_app.logger.warning("Kafka unavailable - processing feedback inline instead")
    process_inline(feedback)
    return True


def process_many(feedbacks) -> int:
    """Bulk (CSV) path: analyse everything, commit once. Returns the number processed."""
    done = 0
    for fb in feedbacks:
        try:
            apply_analysis(fb, analyze_text(fb.cleaned_text or fb.raw_text))
            done += 1
        except Exception as exc:
            fb.status = FeedbackStatus.FAILED.value
            logger.warning("Analysis failed for feedback %s: %s", fb.id, exc)
    db.session.commit()
    try:
        from app.services.predictions import compute_churn_scores
        tenant_ids = {fb.tenant_id for fb in feedbacks}
        for tenant_id in tenant_ids:
            compute_churn_scores(tenant_id)
    except Exception as exc:
        db.session.rollback()
        logger.warning("Churn refresh skipped: %s", exc)
    return done


def _after_commit(feedback, ticket, analysis):
    """Best-effort side effects - never let them fail the request."""
    prediction = None
    try:
        from app.services.predictions import refresh_churn_for_user
        if feedback.user_id:
            prediction = refresh_churn_for_user(feedback.user_id)
    except Exception as exc:
        db.session.rollback()
        logger.warning("Churn refresh skipped: %s", exc)

    try:
        from app.sockets import emit_to_staff
        emit_to_staff("feedback.processed", {
            "feedback_id": str(feedback.id),
            "text": feedback.raw_text,
            "sentiment_label": feedback.sentiment_label,
            "sentiment_score": feedback.sentiment_score,
            "emotion": feedback.emotion,
            "department": analysis.get("department"),
        }, feedback.tenant_id)
        if ticket is not None and ticket.status == TicketStatus.ESCALATED.value:
            emit_to_staff("alert.escalation", {
                "ticket_id": str(ticket.id)[:8],
                "reason": f"{ticket.severity} - {ticket.subject}",
            }, feedback.tenant_id)
        if prediction is not None and prediction.score >= 0.7:
            user = db.session.get(User, feedback.user_id)
            emit_to_staff("alert.high_churn", {
                "user_email": user.email if user else "customer",
                "score": prediction.score,
            }, feedback.tenant_id)
    except Exception as exc:
        logger.debug("Realtime notification skipped: %s", exc)
