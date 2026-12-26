"""Auth Routes - register / login / refresh / logout / me"""
from flask import current_app, request
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, jwt_required

from app import db, limiter
from app.api.v1.auth import auth_bp
from app.models.enums import UserRole
from app.models.tenant import Tenant
from app.models.user import User
from app.utils.response import error_response, success_response
from app.utils.validators import is_valid_email, validate_required_fields


def _tokens(user):
    claims = {"role": user.role, "tenant_id": str(user.tenant_id) if user.tenant_id else None}
    return (
        create_access_token(identity=str(user.id), additional_claims=claims),
        create_refresh_token(identity=str(user.id)),
    )


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("30 per hour")
def register():
    """POST /api/v1/auth/register   Body: { email, password, full_name?, role? }"""
    data = request.get_json(silent=True) or {}

    err = validate_required_fields(data, ["email", "password"])
    if err:
        return err

    email = data["email"].lower().strip()
    if not is_valid_email(email):
        return error_response("Invalid email address", 400, code="INVALID_EMAIL")
    if len(data["password"]) < 8:
        return error_response("Password must be at least 8 characters", 400, code="WEAK_PASSWORD")
    if User.query.filter_by(email=email).first():
        return error_response("Email already registered", 409, code="EMAIL_EXISTS")

    role = data.get("role") or UserRole.CUSTOMER.value
    if role not in [r.value for r in UserRole]:
        return error_response(f"Invalid role: {role}", 400, code="INVALID_ROLE")
    if role != UserRole.CUSTOMER.value and (
        role == UserRole.ADMIN.value or not current_app.config.get("ALLOW_SELF_ROLE_SELECTION")
    ):
        return error_response("This role cannot be selected at registration", 403, code="ROLE_NOT_ALLOWED")

    tenant_id = data.get("tenant_id") if current_app.config.get("MULTI_TENANT_ENABLED") else None
    if not tenant_id:
        tenant_id = Tenant.get_default().id  # single-tenant mode: everyone shares the default tenant

    user = User.create(
        email=email,
        password=data["password"],
        full_name=data.get("full_name"),
        role=role,
        tenant_id=tenant_id,
    )
    access_token, refresh_token = _tokens(user)
    return success_response(
        data={"user": user.to_dict(), "access_token": access_token, "refresh_token": refresh_token},
        message="User registered successfully",
        status_code=201,
    )


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("60 per hour")
def login():
    """POST /api/v1/auth/login   Body: { email, password }"""
    data = request.get_json(silent=True) or {}

    err = validate_required_fields(data, ["email", "password"])
    if err:
        return err

    user = User.authenticate(data["email"], data["password"])
    if not user:
        return error_response("Invalid email or password", 401, code="INVALID_CREDENTIALS")

    access_token, refresh_token = _tokens(user)
    return success_response(
        data={"user": user.to_dict(), "access_token": access_token, "refresh_token": refresh_token},
        message="Login successful",
    )


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """POST /api/v1/auth/refresh   Header: Authorization: Bearer <refresh_token>"""
    user = db.session.get(User, get_jwt_identity())
    if not user or not user.is_active:
        return error_response("User not found or inactive", 401)
    access_token, _ = _tokens(user)
    return success_response(data={"access_token": access_token})


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_me():
    """GET /api/v1/auth/me - the authenticated user's profile."""
    user = db.session.get(User, get_jwt_identity())
    if not user:
        return error_response("User not found", 404)
    return success_response(data={"user": user.to_dict()})


@auth_bp.route("/me", methods=["PATCH"])
@jwt_required()
def update_me():
    """PATCH /api/v1/auth/me - update full_name or password."""
    user = db.session.get(User, get_jwt_identity())
    if not user:
        return error_response("User not found", 404)

    data = request.get_json(silent=True) or {}
    if "full_name" in data:
        user.full_name = data["full_name"]
    if data.get("password"):
        if len(data["password"]) < 8:
            return error_response("Password must be at least 8 characters", 400, code="WEAK_PASSWORD")
        user.set_password(data["password"])

    db.session.commit()
    return success_response(data={"user": user.to_dict()}, message="Profile updated")


@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    """POST /api/v1/auth/logout - the client discards both tokens (server-side revocation needs a Redis blocklist)."""
    return success_response(message="Logged out successfully")
