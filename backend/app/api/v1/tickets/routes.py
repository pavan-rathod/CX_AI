"""Tickets API - list / detail / update / comment, scoped by role."""
import uuid
from datetime import datetime

from flask import current_app, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app import db
from app.api.v1.tickets import tickets_bp
from app.middleware.auth import require_role
from app.models.enums import TicketStatus
from app.models.ticket import Ticket, TicketComment
from app.models.user import User
from app.utils.response import error_response, paginated_response, success_response
from app.utils.validators import validate_required_fields

STAFF = ("agent", "team_leader", "manager", "executive", "admin")
LEADERS = ("team_leader", "manager", "executive", "admin")
_STATUSES = {s.value for s in TicketStatus}
_CLOSED = (TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value)


def _scoped_query():
    """customer -> own tickets | agent -> assigned to me | leaders and above -> whole tenant."""
    claims = get_jwt()
    role, uid = claims.get("role"), get_jwt_identity()
    query = Ticket.query.filter(Ticket.tenant_id == claims.get("tenant_id"))
    if role == "customer":
        query = query.filter(Ticket.created_by == uid)
    elif role == "agent":
        query = query.filter(Ticket.assigned_to == uid)
    return query


def _name(user):
    return (user.full_name or user.email) if user else None


def _serialize(ticket, include_comments=False):
    data = ticket.to_dict()
    data["customer_email"] = ticket.customer.email if ticket.customer else None
    data["agent_name"] = _name(ticket.agent)
    if include_comments:
        hide_internal = get_jwt().get("role") == "customer"
        data["comments"] = [
            {**c.to_dict(), "author": _name(c.author)}
            for c in ticket.comments
            if not (hide_internal and c.is_internal)
        ]
    return data


@tickets_bp.route("/", methods=["GET"])
@jwt_required()
def list_tickets():
    """GET /api/v1/tickets/?status=open,escalated&severity=HIGH&q=refund&page=1&limit=20"""
    page = max(request.args.get("page", 1, type=int), 1)
    limit = min(max(request.args.get("limit", 20, type=int), 1), current_app.config.get("MAX_PAGE_SIZE", 100))

    query = _scoped_query()
    statuses = [s for s in (request.args.get("status") or "").split(",") if s in _STATUSES]
    if statuses:
        query = query.filter(Ticket.status.in_(statuses))
    if request.args.get("severity"):
        query = query.filter(Ticket.severity == request.args["severity"].upper())
    if request.args.get("q"):
        query = query.filter(Ticket.subject.ilike(f"%{request.args['q'].strip()}%"))

    query = query.order_by(Ticket.created_at.desc())
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    return paginated_response([_serialize(t) for t in items], page, limit, total)


@tickets_bp.route("/<uuid:ticket_id>", methods=["GET"])
@jwt_required()
def get_ticket(ticket_id):
    """GET /api/v1/tickets/<id> - ticket with its comment thread."""
    ticket = _scoped_query().filter(Ticket.id == ticket_id).first()
    if not ticket:
        return error_response("Ticket not found", 404)
    return success_response(data={"ticket": _serialize(ticket, include_comments=True)})


@tickets_bp.route("/<uuid:ticket_id>", methods=["PATCH"])
@jwt_required()
@require_role(*STAFF)
def update_ticket(ticket_id):
    """PATCH /api/v1/tickets/<id>   Body: { status?, resolution?, assigned_to? (leaders only) }"""
    ticket = _scoped_query().filter(Ticket.id == ticket_id).first()
    if not ticket:
        return error_response("Ticket not found", 404)

    data = request.get_json(silent=True) or {}

    if "status" in data:
        if data["status"] not in _STATUSES:
            return error_response(f"status must be one of: {', '.join(sorted(_STATUSES))}", 400)
        if data["status"] == TicketStatus.RESOLVED.value:
            ticket.mark_resolved()
        else:
            ticket.status = data["status"]
            ticket.resolved_at = datetime.utcnow() if data["status"] == TicketStatus.CLOSED.value else None

    if "resolution" in data:
        ticket.resolution = (data["resolution"] or "").strip() or None

    if "assigned_to" in data:
        if get_jwt().get("role") not in LEADERS:
            return error_response("Only team leaders and above can reassign tickets", 403, code="FORBIDDEN")
        try:
            agent_id = uuid.UUID(str(data["assigned_to"]))
        except ValueError:
            return error_response("assigned_to must be a user id", 400)
        agent = User.query.filter(User.id == agent_id, User.tenant_id == get_jwt().get("tenant_id"), User.is_active.is_(True)).first()
        if not agent or agent.role not in STAFF:
            return error_response("Assignee must be an active staff member of this tenant", 400)
        ticket.assigned_to = agent.id

    db.session.commit()
    return success_response(data={"ticket": _serialize(ticket, include_comments=True)}, message="Ticket updated")


@tickets_bp.route("/<uuid:ticket_id>/comments", methods=["POST"])
@jwt_required()
def add_comment(ticket_id):
    """POST /api/v1/tickets/<id>/comments   Body: { comment, is_internal? (staff only) }"""
    ticket = _scoped_query().filter(Ticket.id == ticket_id).first()
    if not ticket:
        return error_response("Ticket not found", 404)

    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["comment"])
    if err:
        return err
    text = str(data["comment"]).strip()
    if not text:
        return error_response("Comment is empty", 400)

    is_staff = get_jwt().get("role") in STAFF
    db.session.add(TicketComment(
        ticket_id=ticket.id,
        author_id=get_jwt_identity(),
        comment=text[:5000],
        is_internal=bool(data.get("is_internal")) and is_staff,
    ))
    db.session.commit()
    return success_response(data={"ticket": _serialize(ticket, include_comments=True)}, message="Comment added", status_code=201)
