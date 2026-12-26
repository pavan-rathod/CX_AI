"""
Admin-only endpoints for user management, tenant management,
system health, and model retraining triggers (Module 13).
"""
from flask import request, current_app  #pyright: ignore
from flask_jwt_extended import jwt_required     #pyright: ignore
from app.api.v1.admin import admin_bp
from app.models.user import User
from app.models.tenant import Tenant
from app.models.enums import UserRole
from app.utils.response import success_response, error_response
from app.utils.validators import validate_required_fields
from app.middleware.auth import require_role
from app import db 

# -- Users ---------------------->
@admin_bp.route("/users", methods=["GET"])
@jwt_required()
@require_role("admin")
def list_users():
    """GET /api/v1/admin/users"""
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 50, type=int)

    total = User.query.count()
    users = User.query.order_by(User.created_at.desc()) \
                      .offset((page - 1) * limit).limit(limit).all()
    
    return success_response(data={
        "users": [u.to_dict() for u in users],
        "total": total,
        "page": page,
    })

@admin_bp.route("/users/<uuid:user_id>/role", methods=["PATCH"])
@jwt_required()
@require_role("admin")
def update_user_role(user_id):
    """PATCH /api/v1/admin/users/<id>/role Body: { role }"""
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["role"])
    if err:
        return err 
    
    if data["role"] not in [r.value for r in UserRole]:
        return error_response(f"Invalid role: {data['role']}", 400)
    
    user = User.query.get(user_id)
    if not user:
        return error_response("User not found", 404)
    
    user.role = data["role"]
    db.session.commit()
    return success_response(data={"user": user.to_dict()}, message="Role updated")

@admin_bp.route("/users/<uuid:user_id>/deactivate", methods=["PATCH"])
@jwt_required()
@require_role("admin")
def deactivate_user(user_id):
    """PATCH /api/v1/admin/users/<id>/deactivate"""
    user = User.query.get(user_id)
    if not user:
        return error_response("User not found", 404)
    user.is_active = False
    db.session.commit()
    return success_response(message="User deactivated")

# -- Tenants -------------------->
@admin_bp.route("/tenants", methods=["GET"])
@jwt_required()
@require_role("admin")
def list_tenants():
    """GET /api/v1/admin/tenants"""
    tenants = Tenant.query.order_by(Tenant.created_at.desc()).all()
    return success_response(data={"tenants": [t.to_dict() for t in tenants]})

@admin_bp.route("/tenants", methods=["POST"])
@jwt_required()
@require_role("admin")
def create_tenant():
    """POST /api/v1/admin/tenants Body: { name, slug, industry, plan? }"""
    data = request.get_json(silent=True) or {}
    err = validate_required_fields(data, ["name", "slug", "industry"])
    if err:
        return err 
    
    if Tenant.query.filter_by(slug=data["slug"]).first():
        return error_response(f"Tenant slug '{data['slug']}' already exists", 409)
    
    tenant = Tenant(
        name=data["name"],
        slug=data["slug"],
        industry=data["industry"],
        plan=data.get("plan", "free"),
    )
    db.session.add(tenant)
    db.session.commit()
    return success_response(data={"tenant": tenant.to_dict()}, status_code=201)

# -- System health --------------->
@admin_bp.route("/system-health", methods=["GET"])
@jwt_required()
@require_role("admin")
def system_health():
    """GET /api/v1/admin/system-health - check all backing services."""
    health = {"status": "ok", "services": {}}

    # PostgreSQL
    try:
        db.session.execute(db.text("SELECT 1"))
        health["services"]["database"] = "ok"
    except Exception as exc:
        health["services"]["database"] = f"error: {exc}"
        health["status"] = "degraded"

    # Cache (Redis when REDIS_URL is set, otherwise in-memory)
    try:
        from app import cache
        cache.set("health_check", "1", timeout=5)
        health["services"]["cache"] = "ok" if cache.get("health_check") == "1" else "error"
    except Exception as exc:
        health["services"]["cache"] = f"error: {exc}"
        health["status"] = "degraded"

    # Ollama / LLM
    try:
        import requests
        r = requests.get(
            f"{current_app.config['OLLAMA_BASE_URL']}/api/tags", timeout=3
        )
        health["services"]["ollama"] = "ok" if r.status_code == 200 else "unavailable"
    except Exception:
        health["services"]["ollama"] = "unavailable"

    # ChromaDB
    try:
        import requests
        r = requests.get(
            f"http://{current_app.config['CHROMA_HOST']}:{current_app.config['CHROMA_PORT']}/api/v1/heartbeat", timeout=3,
        )
        health["services"]["chromadb"] = "ok" if r.status_code == 200 else "unavailable"
    except Exception:
        health["services"]["chromadb"] = "unavailable"

    return success_response(data=health)

# -- Model retrainig ------------>
@admin_bp.route("/retrain-models", methods=["POST"])
@jwt_required()
@require_role("admin")
def retrain_models():
    """
    POST /api/v1/admin/retrain-models  Body: { model_type? }
    Triggers async ML model retraining (Celery task - Phase 3).
    """
    data = request.get_json(silent=True) or {}
    model_type = data.get("model_type", "all")
    import uuid as _uuid
    job_id = str(_uuid.uuid4())
    current_app.logger.info("Retraining job queued: %s (%s)", job_id, model_type)
    # TODO: enqueue Celery task in Phase 3
    return success_response(
        data={"job_id": job_id, "model_type": model_type, "status": "queued"},
        message="Model retraining job queued",
        status_code=202,
    )