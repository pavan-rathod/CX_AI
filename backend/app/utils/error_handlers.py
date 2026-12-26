import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "UNPROCESSABLE",
    429: "RATE_LIMITED",
}

_MESSAGES = {
    404: "Resource not found",
    405: "Method not allowed",
    413: "Upload too large (max 16 MB)",
    429: "Rate limit exceeded",
}


def register_error_handlers(app):
    """JSON error handlers for the whole app (JWT errors are handled by the jwt loaders in create_app)."""

    @app.errorhandler(HTTPException)
    def handle_http_exception(e):
        code = e.code or 500
        message = _MESSAGES.get(code) or e.description or e.name
        return jsonify({"status": "error", "message": message, "code": _CODES.get(code, "HTTP_ERROR")}), code

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        logger.exception("Unhandled error: %s", e)
        return jsonify({"status": "error", "message": "Internal server error", "code": "INTERNAL_ERROR"}), 500
