"""
Insights Studio API: upload any feedback file (csv / tsv / txt / json / jsonl / xlsx) and get an
executive dashboard with sentiment, problems, churn signals and recommended solutions.

    POST   /insights/preview        detect columns + industry (nothing is saved)
    POST   /insights/analyze        analyse the file and store the result
    GET    /insights/               previous analyses
    GET    /insights/<id>           one analysis with its dashboard payload
    GET    /insights/<id>/items     the analysed comments (filter, search, page)
    GET    /insights/<id>/export    all analysed comments as CSV
    DELETE /insights/<id>
"""
import csv
import io
import uuid

from flask import Response, current_app, request, stream_with_context
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app import db
from app.api.v1.insights import insights_bp
from app.middleware.auth import require_role
from app.models.analysis import AnalysisItem, AnalysisRun
from app.services.insights.analyzer import analyze_table
from app.services.insights.classifier import detect_industry
from app.services.insights.dataset import SUPPORTED_EXTENSIONS, load_table, resolve_roles
from app.services.insights.llm import refine_summary
from app.services.insights.taxonomy import industry_choices
from app.utils.import_parser import ImportParseError
from app.utils.response import error_response, paginated_response, success_response

LEADERS = ("team_leader", "manager", "executive", "admin")
_CHUNK = 2000


def _tenant():
    return get_jwt().get("tenant_id")


def _max_rows():
    return int(current_app.config.get("INSIGHTS_MAX_ROWS", 50000))


def _read_upload():
    """Validate the multipart upload and parse it. Returns (table, roles, filename, error_response)."""
    if "file" not in request.files:
        return None, None, None, error_response("No file uploaded (field name: 'file')", 400)
    file = request.files["file"]
    name = file.filename or ""
    if not name.lower().endswith(SUPPORTED_EXTENSIONS):
        return None, None, None, error_response("Supported files: .csv, .tsv, .txt, .json, .jsonl and .xlsx", 400)
    raw = file.read()
    if not raw:
        return None, None, None, error_response("The file is empty", 400)
    try:
        table = load_table(raw, name, header=request.form.get("header", "auto"),
                           one_per_line=request.form.get("one_per_line") == "true")
        roles = resolve_roles(table, request.form.get("text_column"), request.form.get("date_column"),
                              request.form.get("rating_column"), request.form.get("customer_column"))
    except ImportParseError as exc:
        return None, None, None, error_response(str(exc), 400, code="IMPORT_ERROR")
    return table, roles, name, None


def _scoped_run(run_id):
    return AnalysisRun.query.filter(AnalysisRun.id == run_id, AnalysisRun.tenant_id == _tenant()).first()


@insights_bp.route("/industries", methods=["GET"])
@jwt_required()
@require_role(*LEADERS)
def industries():
    """GET /api/v1/insights/industries - industry packs for the drop-down."""
    return success_response(data={"industries": industry_choices()})


@insights_bp.route("/preview", methods=["POST"])
@jwt_required()
@require_role(*LEADERS)
def preview():
    """POST /api/v1/insights/preview - multipart: file (+ optional text_column, date_column, rating_column, customer_column, header)."""
    table, roles, name, err = _read_upload()
    if err:
        return err
    names, body = table["names"], table["body"]
    sample = [r[roles["text"]] for r in body[:800] if roles["text"] < len(r) and r[roles["text"]].strip()]
    return success_response(data={"preview": {
        "filename": name, "format": table["format"], "delimiter": table["delimiter"], "has_header": table["has_header"],
        "total_rows": len(body), "max_rows": _max_rows(),
        "columns": [{"index": i, "name": n} for i, n in enumerate(names)],
        "text_column": roles["text"], "date_column": roles["date"], "rating_column": roles["rating"],
        "customer_column": roles["customer"], "dimension_columns": roles["dimensions"],
        "industry": detect_industry(sample), "industries": industry_choices(),
        "preview_rows": [[(r[i][:100] if i < len(r) else "") for i in range(len(names))] for r in body[:5]],
    }})


@insights_bp.route("/analyze", methods=["POST"])
@jwt_required()
@require_role(*LEADERS)
def analyze():
    """POST /api/v1/insights/analyze - multipart: file, name?, industry? (auto | telecom | ...), column overrides."""
    table, roles, filename, err = _read_upload()
    if err:
        return err
    try:
        result = analyze_table(table, roles, request.form.get("industry", "auto"), filename, _max_rows())
    except ImportParseError as exc:
        return error_response(str(exc), 400, code="IMPORT_ERROR")

    summary, items = result["summary"], result["items"]
    ai_text = refine_summary(summary, current_app.config)
    if ai_text:
        summary["executive_summary"]["ai_text"] = ai_text
        summary["executive_summary"]["generated_by"] = current_app.config.get("OLLAMA_MODEL")

    name = (request.form.get("name") or "").strip()[:200] or filename.rsplit(".", 1)[0][:200] or "Feedback analysis"
    meta = result["meta"]
    run = AnalysisRun(
        tenant_id=_tenant(), created_by=get_jwt_identity(), name=name, filename=filename[:255], file_format=meta["format"],
        industry=meta["industry"]["key"], status="completed", row_count=meta["rows_analysed"], skipped_count=meta["skipped"],
        config=meta["columns"], summary=summary,
    )
    try:
        db.session.add(run)
        db.session.flush()
        for start in range(0, len(items), _CHUNK):
            db.session.bulk_insert_mappings(AnalysisItem, [
                {"id": uuid.uuid4(), "run_id": run.id, "row_index": it["row_index"], "text": it["text"],
                 "sentiment_label": it["sentiment_label"], "polarity": it["polarity"], "emotion": it["emotion"],
                 "issue_key": it["issue_key"], "issue_label": it["issue_label"], "severity": it["severity"] or None,
                 "churn_intent": it["churn_intent"], "churn_signal": it["churn_signal"] or None, "priority": it["priority"],
                 "event_date": it["event_date"], "rating": it["rating"], "customer_ref": it["customer_ref"],
                 "dims": it["dims"], "keywords": it["keywords"]}
                for it in items[start:start + _CHUNK]
            ])
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return success_response(data={"run": run.to_dict()}, message=f"{meta['rows_analysed']} comments analysed", status_code=201)


@insights_bp.route("/", methods=["GET"])
@jwt_required()
@require_role(*LEADERS)
def list_runs():
    """GET /api/v1/insights/ - previous analyses of this tenant, newest first."""
    runs = (AnalysisRun.query.filter(AnalysisRun.tenant_id == _tenant())
            .order_by(AnalysisRun.created_at.desc()).limit(100).all())
    return success_response(data={"runs": [r.to_dict() for r in runs]})


@insights_bp.route("/<uuid:run_id>", methods=["GET"])
@jwt_required()
@require_role(*LEADERS)
def get_run(run_id):
    """GET /api/v1/insights/<id> - the analysis with its full dashboard payload."""
    run = _scoped_run(run_id)
    if not run:
        return error_response("Analysis not found", 404)
    return success_response(data={"run": run.to_dict(include_summary=True)})


@insights_bp.route("/<uuid:run_id>/items", methods=["GET"])
@jwt_required()
@require_role(*LEADERS)
def list_items(run_id):
    """GET /api/v1/insights/<id>/items?page=1&limit=20&sentiment=NEGATIVE&issue=billing&churn=true&severity=HIGH&q=text"""
    run = _scoped_run(run_id)
    if not run:
        return error_response("Analysis not found", 404)
    page = max(request.args.get("page", 1, type=int), 1)
    limit = min(max(request.args.get("limit", 20, type=int), 1), 100)

    query = AnalysisItem.query.filter(AnalysisItem.run_id == run.id)
    if request.args.get("sentiment"):
        query = query.filter(AnalysisItem.sentiment_label == request.args["sentiment"].upper())
    if request.args.get("issue"):
        query = query.filter(AnalysisItem.issue_key == request.args["issue"])
    if request.args.get("severity"):
        query = query.filter(AnalysisItem.severity == request.args["severity"].upper())
    if request.args.get("churn") == "true":
        query = query.filter(AnalysisItem.churn_intent.is_(True))
    if request.args.get("q"):
        query = query.filter(AnalysisItem.text.ilike(f"%{request.args['q'].strip()}%"))

    query = query.order_by(AnalysisItem.priority.desc(), AnalysisItem.row_index)
    total = query.count()
    rows = query.offset((page - 1) * limit).limit(limit).all()
    return paginated_response([r.to_dict() for r in rows], page, limit, total)


def _safe(value):
    """Stop spreadsheet formula injection when the CSV is opened in Excel."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@insights_bp.route("/<uuid:run_id>/export", methods=["GET"])
@jwt_required()
@require_role(*LEADERS)
def export_run(run_id):
    """GET /api/v1/insights/<id>/export - every analysed comment as CSV."""
    run = _scoped_run(run_id)
    if not run:
        return error_response("Analysis not found", 404)
    dim_names = list((run.config or {}).get("dimensions") or [])
    header = ["row", "date", "customer", "comment", "sentiment", "polarity", "emotion", "issue", "severity",
              "churn_intent", "churn_signal", "priority", "rating"] + dim_names
    run_pk = run.id

    def generate():
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(header)
        yield buf.getvalue()
        for it in AnalysisItem.query.filter(AnalysisItem.run_id == run_pk).order_by(AnalysisItem.row_index).yield_per(_CHUNK):
            buf.seek(0)
            buf.truncate(0)
            dims = it.dims or {}
            writer.writerow([_safe(x) for x in (
                it.row_index, it.event_date.isoformat() if it.event_date else "", it.customer_ref, it.text, it.sentiment_label,
                it.polarity, it.emotion, it.issue_label, it.severity, "yes" if it.churn_intent else "", it.churn_signal,
                it.priority, it.rating)] + [_safe(dims.get(d, "")) for d in dim_names])
            yield buf.getvalue()

    filename = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in run.name)[:60] or "analysis"
    return Response(stream_with_context(generate()), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}_analysis.csv"'})


@insights_bp.route("/<uuid:run_id>", methods=["DELETE"])
@jwt_required()
@require_role(*LEADERS)
def delete_run(run_id):
    """DELETE /api/v1/insights/<id>"""
    run = _scoped_run(run_id)
    if not run:
        return error_response("Analysis not found", 404)
    AnalysisItem.query.filter(AnalysisItem.run_id == run.id).delete(synchronize_session=False)
    db.session.delete(run)
    db.session.commit()
    return success_response(message="Analysis deleted")
