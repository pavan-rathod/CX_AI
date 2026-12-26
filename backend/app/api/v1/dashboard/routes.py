"""
Dashboard APIs - each endpoint returns pre-aggregated data shaped for the matching React dashboard.
(Heavy aggregations can be cached with the `cache` extension once data volumes grow.)
"""
from collections import defaultdict
from datetime import datetime, timedelta

from flask import request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required
from sqlalchemy import func

from app import db
from app.api.v1.dashboard import dashboard_bp
from app.middleware.auth import require_role
from app.models.enums import PredictionType, SentimentLabel, TicketStatus
from app.models.feedback import Feedback
from app.models.prediction import Prediction
from app.models.ticket import Ticket
from app.utils.response import success_response

_CLOSED = (TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value)


def _tenant():
    return get_jwt().get("tenant_id")


def _since(days: int):
    return datetime.utcnow() - timedelta(days=max(days, 1))


def _days(default: int) -> int:
    return min(max(request.args.get("days", default, type=int), 1), 365)


def _ticket_row(ticket):
    row = ticket.to_dict()
    row["customer_email"] = ticket.customer.email if ticket.customer else None
    return row


# -- Customer dashboard ------------------------------------------------------
@dashboard_bp.route("/customer", methods=["GET"])
@jwt_required()
def customer_dashboard():
    """GET /api/v1/dashboard/customer"""
    user_id = get_jwt_identity()

    tickets = Ticket.query.filter(Ticket.created_by == user_id).order_by(Ticket.created_at.desc()).limit(10).all()
    feedback = Feedback.query.filter(Feedback.user_id == user_id).order_by(Feedback.created_at.desc()).limit(20).all()
    open_tickets = Ticket.query.filter(Ticket.created_by == user_id, Ticket.status.notin_(_CLOSED)).count()

    return success_response(data={
        "tickets": [t.to_dict() for t in tickets],
        "recent_feedback": [
            {
                "id": str(f.id),
                "text": (f.raw_text or "")[:160],
                "sentiment": f.sentiment_label,
                "emotion": f.emotion,
                "status": f.status,
                "created_at": f.created_at.isoformat(),
            }
            for f in feedback
        ],
        "open_tickets": open_tickets,
    })


# -- Agent dashboard ---------------------------------------------------------
@dashboard_bp.route("/agent", methods=["GET"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def agent_dashboard():
    """GET /api/v1/dashboard/agent"""
    user_id = get_jwt_identity()
    tenant_id = _tenant()

    mine = Ticket.query.filter(Ticket.assigned_to == user_id, Ticket.tenant_id == tenant_id)
    active = mine.filter(Ticket.status.notin_(_CLOSED)).order_by(Ticket.created_at.desc()).limit(20).all()

    urgent = (
        Feedback.query.filter(Feedback.tenant_id == tenant_id, Feedback.sentiment_label == SentimentLabel.NEGATIVE.value)
        .order_by(Feedback.created_at.desc())
        .limit(5)
        .all()
    )

    return success_response(data={
        "assigned_tickets": [_ticket_row(t) for t in active],
        "stats": {
            "open": mine.filter(Ticket.status.in_((TicketStatus.OPEN.value, TicketStatus.IN_PROGRESS.value))).count(),
            "escalated": mine.filter(Ticket.status == TicketStatus.ESCALATED.value).count(),
            "resolved_today": mine.filter(Ticket.resolved_at >= _since(1)).count(),
        },
        "urgent_feedback": [f.to_dict() for f in urgent],
    })


# -- Leader / manager dashboard ---------------------------------------------
@dashboard_bp.route("/leader", methods=["GET"])
@jwt_required()
@require_role("team_leader", "manager", "executive", "admin")
def leader_dashboard():
    """GET /api/v1/dashboard/leader?days=7"""
    tenant_id = _tenant()
    days = _days(7)
    since = _since(days)

    sentiment_rows = (
        db.session.query(Feedback.sentiment_label, func.count(Feedback.id))
        .filter(Feedback.tenant_id == tenant_id, Feedback.created_at >= since, Feedback.sentiment_label.isnot(None))
        .group_by(Feedback.sentiment_label)
        .all()
    )
    sentiment_dist = {label: count for label, count in sentiment_rows}

    emotion_rows = (
        db.session.query(Feedback.emotion, func.count(Feedback.id))
        .filter(Feedback.tenant_id == tenant_id, Feedback.created_at >= since, Feedback.emotion.isnot(None))
        .group_by(Feedback.emotion)
        .all()
    )
    emotion_total = sum(count for _, count in emotion_rows) or 1
    emotion_dist = {emotion: round(count / emotion_total, 4) for emotion, count in emotion_rows}

    dept_rows = (
        db.session.query(Ticket.department, func.count(Ticket.id))
        .filter(Ticket.tenant_id == tenant_id, Ticket.created_at >= since, Ticket.department.isnot(None))
        .group_by(Ticket.department)
        .all()
    )
    dept_dist = {dept: count for dept, count in dept_rows}

    escalation_count = Ticket.query.filter(
        Ticket.tenant_id == tenant_id,
        Ticket.status == TicketStatus.ESCALATED.value,
        Ticket.created_at >= since,
    ).count()

    agent_rows = (
        db.session.query(Ticket.assigned_to, func.count(Ticket.id))
        .filter(
            Ticket.tenant_id == tenant_id,
            Ticket.status == TicketStatus.RESOLVED.value,
            Ticket.resolved_at >= since,
            Ticket.assigned_to.isnot(None),
        )
        .group_by(Ticket.assigned_to)
        .all()
    )

    return success_response(data={
        "period_days": days,
        "sentiment_distribution": sentiment_dist,
        "emotion_distribution": emotion_dist,
        "complaints_by_department": dept_dist,
        "escalation_count": escalation_count,
        "agent_performance": {str(agent_id): count for agent_id, count in agent_rows},
        "total_feedback": sum(sentiment_dist.values()),
    })


# -- Executive dashboard -----------------------------------------------------
@dashboard_bp.route("/executive", methods=["GET"])
@jwt_required()
@require_role("executive", "admin")
def executive_dashboard():
    """GET /api/v1/dashboard/executive?days=30"""
    tenant_id = _tenant()
    days = _days(30)
    since = _since(days)

    churn_preds = (
        Prediction.query.filter(
            Prediction.tenant_id == tenant_id,
            Prediction.prediction_type == PredictionType.CHURN.value,
            Prediction.score >= 0.7,
            Prediction.predicted_at >= since,
        )
        .order_by(Prediction.score.desc())
        .limit(20)
        .all()
    )

    trend_rows = (
        db.session.query(func.date(Feedback.created_at).label("day"), func.count(Feedback.id).label("negative_count"))
        .filter(
            Feedback.tenant_id == tenant_id,
            Feedback.sentiment_label == SentimentLabel.NEGATIVE.value,
            Feedback.created_at >= since,
        )
        .group_by(func.date(Feedback.created_at))
        .order_by(func.date(Feedback.created_at))
        .all()
    )

    top_dept_rows = (
        db.session.query(Ticket.department, func.count(Ticket.id).label("n"))
        .filter(Ticket.tenant_id == tenant_id, Ticket.created_at >= since, Ticket.department.isnot(None))
        .group_by(Ticket.department)
        .order_by(func.count(Ticket.id).desc())
        .limit(3)
        .all()
    )

    critical = Ticket.query.filter(
        Ticket.tenant_id == tenant_id, Ticket.severity == "CRITICAL", Ticket.created_at >= since
    ).count()
    total_feedback = Feedback.query.filter(Feedback.tenant_id == tenant_id, Feedback.created_at >= since).count()

    return success_response(data={
        "period_days": days,
        "high_churn_risk_users": [p.to_dict() for p in churn_preds],
        "churn_risk_count": len(churn_preds),
        "sentiment_trend": [{"day": str(r.day), "negative_count": r.negative_count} for r in trend_rows],
        "top_departments": [{"department": dept, "count": n} for dept, n in top_dept_rows],
        "critical_ticket_count": critical,
        "total_feedback_in_period": total_feedback,
    })


# -- Shared analytics --------------------------------------------------------
@dashboard_bp.route("/analytics/trends", methods=["GET"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def trends():
    """GET /api/v1/dashboard/analytics/trends?period=7d|30d|90d"""
    period_key = request.args.get("period", "30d")
    days = {"7d": 7, "30d": 30, "90d": 90}.get(period_key, 30)

    rows = (
        db.session.query(
            func.date(Feedback.created_at).label("day"),
            Feedback.sentiment_label,
            func.count(Feedback.id).label("count"),
        )
        .filter(Feedback.tenant_id == _tenant(), Feedback.created_at >= _since(days))
        .group_by(func.date(Feedback.created_at), Feedback.sentiment_label)
        .order_by(func.date(Feedback.created_at))
        .all()
    )

    # Shape for Recharts: [{ day, POSITIVE, NEGATIVE, NEUTRAL }, ...]
    day_map = defaultdict(lambda: {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0})
    for row in rows:
        if row.sentiment_label in ("POSITIVE", "NEGATIVE", "NEUTRAL"):
            day_map[str(row.day)][row.sentiment_label] = row.count

    return success_response(data={
        "trend": [{"day": day, **counts} for day, counts in sorted(day_map.items())],
        "period": period_key,
    })
