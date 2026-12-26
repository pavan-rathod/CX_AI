from functools import wraps 
from flask import jsonify, g    #pyright: ignore
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity, get_jwt     #pyright: ignore

def require_role(*roles):
    """
    Decorator: ensure the authenticated user has one of the given roles.

    Usage:
        @require_role("admin")
        @require_role("agent", "leader", "manager")
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            user_role = claims.get("role", "")
            if user_role not in roles:
                return jsonify({"error": "Insufficient permissions"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator

def require_tenant(fn):
    """
    Decorator: inject tenant_id from JWT claims into flask.g for downstream use.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        g.tenant_id = claims.get("tenant_id")
        g.user_id = get_jwt_identity()
        g.user_role = claims.get("role")
        return fn(*args, **kwargs)
    return wrapper