"""Feedback Routes - ingest, bulk CSV, list, fetch, delete"""
from flask import current_app, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app import db
from app.api.v1.feedback import feedback_bp
from app.models.enums import FeedbackSource, FeedbackStatus
from app.models.feedback import Feedback
from app.services.pipeline import process_feedback, process_many
from app.utils.response import error_response, paginated_response, success_response
from app.utils.import_parser import ImportParseError, parse_upload
from app.utils.text_utils import clean_text, detect_language
from app.utils.validators import validate_required_fields

_SOURCES = {s.value for s in FeedbackSource}
_DELETE_ROLES = ("manager", "executive", "admin")
_STAFF_ROLES = ("agent", "team_leader", "manager", "executive", "admin")
_MAX_BULK_ROWS = 2000


def _scoped(query):
    """Customers see only their own feedback; staff see the whole tenant."""
    claims = get_jwt()
    query = query.filter(Feedback.tenant_id == claims.get("tenant_id"))
    if claims.get("role") == "customer":
        query = query.filter(Feedback.user_id == get_jwt_identity())
    return query


def _new_feedback(raw_text, source, channel=None):
    cleaned = clean_text(raw_text)
    return Feedback(
        user_id=get_jwt_identity(),
        tenant_id=get_jwt().get("tenant_id"),
        source=source if source in _SOURCES else FeedbackSource.API.value,
        channel=channel,
        raw_text=raw_text,
        cleaned_text=cleaned,
        language=detect_language(cleaned),
        status=FeedbackStatus.PENDING.value,
    )


@feedback_bp.route("/ingest", methods=["POST"])
@jwt_required()
def ingest_feedback():
    """
    POST /api/v1/feedback/ingest   Body: { text, source?, channel? }
    inline mode: analysed immediately (201). kafka mode: queued for the nlp-service (202).
    """
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["text"])
    if err:
        return err

    raw_text = str(data["text"]).strip()
    if len(raw_text) < 5:
        return error_response("Feedback text too short (min 5 characters)", 400)
    if len(raw_text) > 5000:
        return error_response("Feedback text too long (max 5000 characters)", 400)

    feedback = _new_feedback(raw_text, data.get("source", FeedbackSource.API.value), data.get("channel"))
    db.session.add(feedback)
    db.session.commit()

    try:
        processed = process_feedback(feedback)
    except Exception as exc:
        db.session.rollback()
        current_app.logger.exception("Feedback processing failed: %s", exc)
        feedback = db.session.get(Feedback, feedback.id)
        feedback.status = FeedbackStatus.FAILED.value
        db.session.commit()
        processed = False

    return success_response(
        data={"feedback": feedback.to_dict(include_results=True), "processed": processed},
        message="Feedback analysed" if processed else "Feedback queued for processing",
        status_code=201 if processed else 202,
    )


_UPLOAD_EXTENSIONS = (".csv", ".tsv", ".txt")


def _staff_only():
    """Return a 403 response unless the caller is staff (the import tools are not for customers)."""
    if get_jwt().get("role") not in _STAFF_ROLES:
        return error_response("Insufficient permissions", 403, code="FORBIDDEN")
    return None


def _parse_uploaded_file():
    """Validate the multipart upload and parse it. Returns (parsed, None) or (None, error_response)."""
    if "file" not in request.files:
        return None, error_response("No file uploaded (field name: 'file')", 400)
    file = request.files["file"]
    if not (file.filename or "").lower().endswith(_UPLOAD_EXTENSIONS):
        return None, error_response("Only .csv, .tsv and .txt files are supported", 400)
    try:
        parsed = parse_upload(
            file.read(),
            filename=file.filename,
            text_column=request.form.get("text_column"),
            header=request.form.get("header", "auto"),
            one_per_line=request.form.get("one_per_line") == "true",
        )
    except ImportParseError as exc:
        return None, error_response(str(exc), 400, code="IMPORT_ERROR")
    return parsed, None


@feedback_bp.route("/bulk/preview", methods=["POST"])
@jwt_required()
def bulk_preview():
    """
    POST /api/v1/feedback/bulk/preview   multipart: file (+ optional text_column, header, one_per_line)
    Detects the layout of any CSV / TSV / TXT file and returns the columns and first rows so the user can
    confirm which column holds the feedback. Nothing is saved. Staff only.
    """
    denied = _staff_only()
    if denied:
        return denied
    parsed, err = _parse_uploaded_file()
    if err:
        return err
    preview = {k: v for k, v in parsed.items() if k != "rows"}
    preview["usable_rows"] = len(parsed["rows"])
    preview["max_rows"] = _MAX_BULK_ROWS
    return success_response(data={"preview": preview})


@feedback_bp.route("/bulk", methods=["POST"])
@jwt_required()
def bulk_ingest():
    """
    POST /api/v1/feedback/bulk   multipart: file (+ optional text_column, header, one_per_line)
    Imports any CSV / TSV / TXT file. The text column is auto-detected unless text_column is given
    (column number or header name). Optional columns named source / channel are used when present.
    """
    denied = _staff_only()
    if denied:
        return denied
    parsed, err = _parse_uploaded_file()
    if err:
        return err

    rows = parsed["rows"]
    if not rows:
        return error_response(
            f"No usable feedback text found in column '{parsed['text_column_name']}' "
            "(cells shorter than 5 characters are skipped)", 400, code="IMPORT_ERROR")
    total_in_file = len(rows)
    rows = rows[:_MAX_BULK_ROWS]  # very large files: import the first N rows only

    items = []
    for row in rows:
        source = row["source"].strip().lower().replace(" ", "_")
        if source not in _SOURCES:
            source = FeedbackSource.CSV.value
        items.append(_new_feedback(row["text"], source, row["channel"][:50] or None))

    db.session.add_all(items)
    db.session.commit()
    analysed = process_many(items)

    return success_response(
        data={
            "created": len(items),
            "analysed": analysed,
            "skipped": parsed["skipped"],
            "text_column": parsed["text_column_name"],
            "delimiter": parsed["delimiter"],
            "total_in_file": total_in_file,
            "truncated": total_in_file > len(items),
        },
        message=f"{len(items)} feedback entries ingested",
        status_code=201,
    )


@feedback_bp.route("/", methods=["GET"])
@jwt_required()
def list_feedback():
    """GET /api/v1/feedback/?page=1&limit=20&sentiment=NEGATIVE&status=processed&source=api&q=text"""
    page = max(request.args.get("page", 1, type=int), 1)
    limit = min(max(request.args.get("limit", 20, type=int), 1), current_app.config.get("MAX_PAGE_SIZE", 100))

    query = _scoped(Feedback.query)
    if request.args.get("sentiment"):
        query = query.filter(Feedback.sentiment_label == request.args["sentiment"].upper())
    if request.args.get("status"):
        query = query.filter(Feedback.status == request.args["status"])
    if request.args.get("source"):
        query = query.filter(Feedback.source == request.args["source"])
    if request.args.get("q"):
        query = query.filter(Feedback.raw_text.ilike(f"%{request.args['q'].strip()}%"))

    query = query.order_by(Feedback.created_at.desc())
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    return paginated_response([f.to_dict() for f in items], page, limit, total)


@feedback_bp.route("/<uuid:feedback_id>", methods=["GET"])
@jwt_required()
def get_feedback(feedback_id):
    """GET /api/v1/feedback/<id> - feedback with all NLP results."""
    fb = _scoped(Feedback.query).filter(Feedback.id == feedback_id).first()
    if not fb:
        return error_response("Feedback not found", 404)
    return success_response(data={"feedback": fb.to_dict(include_results=True)})


@feedback_bp.route("/<uuid:feedback_id>", methods=["DELETE"])
@jwt_required()
def delete_feedback(feedback_id):
    """DELETE /api/v1/feedback/<id> (manager / executive / admin)"""
    if get_jwt().get("role") not in _DELETE_ROLES:
        return error_response("Insufficient permissions", 403, code="FORBIDDEN")
    fb = _scoped(Feedback.query).filter(Feedback.id == feedback_id).first()
    if not fb:
        return error_response("Feedback not found", 404)
    fb.delete()
    return success_response(message="Feedback deleted")
