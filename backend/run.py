"""CX AI backend entry point.

    python run.py            ->  http://localhost:5000   (API at /api/v1)
    gunicorn -k eventlet -w 1 run:app    (production)
"""
import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app, socketio  # noqa: E402

app = create_app()

if __name__ == "__main__":
    kwargs = {}
    if app.config["SOCKETIO_ASYNC_MODE"] == "threading":
        kwargs["allow_unsafe_werkzeug"] = True  # dev server only
    socketio.run(
        app,
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", 5000)),
        debug=app.debug,
        **kwargs,
    )
