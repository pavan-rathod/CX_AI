from flask import jsonify, g    #pyright: ignore
from typing import Any 

def success_response(data: Any = None, message: str = "success",status_code: int = 200, meta: dict = None):
    """Standard JSON success envelop."""
    payload = {
        "status": "success",
        "message": message,
        "data": data,
        "request_id": getattr(g, "request_id", None),
    }
    if meta:
        payload["meta"] = meta 
    return jsonify(payload), status_code

def error_response(message: str, status_code: int = 400, errors: Any = None, code: str = None):
    """Standard JSON error envelope."""
    payload = {
        "status": "error",
        "message": message,
        "request_id": getattr(g, "request_id", None),
    }
    if errors:
        payload["errors"] = errors 
    if code:
        payload["code"] = code 
    return jsonify(payload), status_code

def paginated_response(items, page: int, per_page: int, total: int):
    """Paginated list envelope."""
    return success_response(
        data=items,
        meta={
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": (total + per_page - 1) // per_page,
        },
    )
    