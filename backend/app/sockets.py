"""
Socket.IO event handlers.

Clients connect with `auth: { token: <JWT access token> }`. Staff roles join a
tenant room that receives live `feedback.processed` / `alert.*` events; every
user also joins a private room.
"""
from flask_jwt_extended import decode_token
from flask_socketio import join_room

from app import socketio

STAFF_ROLES = {"agent", "team_leader", "manager", "executive", "admin"}


def staff_room(tenant_id) -> str:
    return f"staff:{tenant_id or 'default'}"


@socketio.on("connect")
def on_connect(auth=None):
    token = (auth or {}).get("token") if isinstance(auth, dict) else None
    if not token:
        return False  # reject anonymous sockets
    try:
        claims = decode_token(token)
    except Exception:
        return False
    if claims.get("role") in STAFF_ROLES:
        join_room(staff_room(claims.get("tenant_id")))
    join_room(f"user:{claims.get('sub')}")
    return True


def emit_to_staff(event: str, payload: dict, tenant_id=None) -> None:
    """Broadcast to staff of one tenant. Never raises - realtime is best effort."""
    try:
        socketio.emit(event, payload, to=staff_room(tenant_id))
    except Exception:
        pass
