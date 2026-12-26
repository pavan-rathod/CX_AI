import re

from app.utils.response import error_response

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email: str) -> bool:
    return bool(email) and bool(_EMAIL_RE.match(email.strip()))


def validate_required_fields(data: dict, fields: list):
    """
    Return an error response tuple if any required field is missing, otherwise None.

    Usage:
        err = validate_required_fields(data, ["email", "password"])
        if err:
            return err
    """
    missing = [f for f in fields if f not in data or data[f] in (None, "")]
    if missing:
        return error_response(
            f"Missing required fields: {', '.join(missing)}",
            status_code=400,
            code="MISSING_FIELDS",
        )
    return None
