"""RAG API - AI resolutions, agent copilot replies and knowledge-base management."""
import hashlib
import uuid

from flask import current_app, request
from flask_jwt_extended import get_jwt, jwt_required

from app import db
from app.api.v1.rag import rag_bp
from app.middleware.auth import require_role
from app.models.feedback import Feedback
from app.models.knowledge_base import KnowledgeBaseDoc
from app.models.ticket import Ticket
from app.services.rag.rag_service import get_rag_service
from app.utils.response import error_response, success_response
from app.utils.validators import validate_required_fields

_DOC_TYPES = {"faq", "sop", "manual", "policy", "ticket"}
_STAFF = ("agent", "team_leader", "manager", "executive", "admin")


def _tenant():
    return get_jwt().get("tenant_id")


@rag_bp.route("/resolve", methods=["POST"])
@jwt_required()
@require_role(*_STAFF)
def resolve():
    """POST /api/v1/rag/resolve   Body: { feedback_id } OR { text } - resolution suggestion."""
    data = request.get_json(silent=True) or {}

    if data.get("feedback_id"):
        fb = Feedback.query.filter(Feedback.id == data["feedback_id"], Feedback.tenant_id == _tenant()).first()
        if not fb:
            return error_response("Feedback not found", 404)
        text = fb.cleaned_text or fb.raw_text
    elif data.get("text"):
        text = str(data["text"]).strip()
    else:
        return error_response("Provide either 'feedback_id' or 'text'", 400)

    try:
        result = get_rag_service().retrieve_and_generate(text[:5000], tenant_id=_tenant())
        return success_response(data={"resolution": result})
    except Exception as exc:
        current_app.logger.error("RAG resolve error: %s", exc)
        return error_response("RAG service unavailable", 503, code="RAG_UNAVAILABLE")


@rag_bp.route("/suggest-reply", methods=["POST"])
@jwt_required()
@require_role("agent", "team_leader", "manager", "executive", "admin")
def suggest_reply():
    """POST /api/v1/rag/suggest-reply   Body: { ticket_id } - suggested agent reply."""
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["ticket_id"])
    if err:
        return err

    ticket = Ticket.query.filter(Ticket.id == data["ticket_id"], Ticket.tenant_id == _tenant()).first()
    if not ticket:
        return error_response("Ticket not found", 404)

    try:
        result = get_rag_service().retrieve_and_generate(ticket.description or ticket.subject or "", mode="agent_reply", tenant_id=_tenant())
        return success_response(data={"suggested_reply": result})
    except Exception as exc:
        current_app.logger.error("RAG suggest-reply error: %s", exc)
        return error_response("RAG service unavailable", 503, code="RAG_UNAVAILABLE")


@rag_bp.route("/similar/<uuid:feedback_id>", methods=["GET"])
@jwt_required()
@require_role(*_STAFF)
def get_similar(feedback_id):
    """GET /api/v1/rag/similar/<feedback_id> - top-5 related knowledge-base passages."""
    fb = Feedback.query.filter(Feedback.id == feedback_id, Feedback.tenant_id == _tenant()).first()
    if not fb:
        return error_response("Feedback not found", 404)
    try:
        results = get_rag_service().find_similar(fb.cleaned_text or fb.raw_text, n=5, tenant_id=_tenant())
        return success_response(data={"similar_cases": results})
    except Exception as exc:
        current_app.logger.error("Similar search error: %s", exc)
        return error_response("Search unavailable", 503)


@rag_bp.route("/search", methods=["POST"])
@jwt_required()
@require_role(*_STAFF)
def search_kb():
    """POST /api/v1/rag/search   Body: { query, n? } - free-text search over the knowledge base."""
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["query"])
    if err:
        return err
    try:
        n = min(max(int(data.get("n", 5)), 1), 10)
        results = get_rag_service().find_similar(str(data["query"])[:1000], n=n, tenant_id=_tenant())
        return success_response(data={"results": results})
    except Exception as exc:
        current_app.logger.error("KB search error: %s", exc)
        return error_response("Search unavailable", 503)


@rag_bp.route("/ingest-doc", methods=["POST"])
@jwt_required()
@require_role("admin", "manager")
def ingest_doc():
    """POST /api/v1/rag/ingest-doc   Body: { title, doc_type, content }"""
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["title", "doc_type", "content"])
    if err:
        return err
    if data["doc_type"] not in _DOC_TYPES:
        return error_response(f"doc_type must be one of: {', '.join(sorted(_DOC_TYPES))}", 400)

    content = str(data["content"])
    content_hash = hashlib.sha256(content.encode()).hexdigest()
    existing = KnowledgeBaseDoc.query.filter_by(content_hash=content_hash, tenant_id=_tenant()).first()
    if existing:
        return success_response(data={"doc_id": existing.doc_id, "reused": True}, message="Document already exists in knowledge base")

    doc_id = str(uuid.uuid4())
    try:
        chunk_count = get_rag_service().ingest_document(content, doc_id, data["doc_type"])
    except Exception as exc:
        current_app.logger.error("Doc ingest error: %s", exc)
        return error_response("RAG ingestion failed", 503)

    db.session.add(KnowledgeBaseDoc(
        tenant_id=_tenant(), doc_id=doc_id, title=str(data["title"])[:255], doc_type=data["doc_type"],
        chunk_count=chunk_count, content_hash=content_hash, content=content,
    ))
    db.session.commit()
    return success_response(data={"doc_id": doc_id, "chunks": chunk_count}, message="Document ingested successfully", status_code=201)


@rag_bp.route("/documents", methods=["GET"])
@jwt_required()
@require_role(*_STAFF)
def list_docs():
    """GET /api/v1/rag/documents - knowledge-base documents for this tenant."""
    docs = (
        KnowledgeBaseDoc.query.filter(KnowledgeBaseDoc.tenant_id == _tenant(), KnowledgeBaseDoc.is_active.is_(True))
        .order_by(KnowledgeBaseDoc.created_at.desc())
        .all()
    )
    return success_response(data={"documents": [d.to_dict() for d in docs]})
