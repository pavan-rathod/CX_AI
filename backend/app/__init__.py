"""
CX AI - Customer Experience Intelligence Platform
Flask application factory.
"""
import os

from flask import Flask, jsonify
from flask_caching import Cache
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

# ----------------------------------------------------------------------------
# Extension instances (not bound to any app yet)
# ----------------------------------------------------------------------------
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
socketio = SocketIO()
cache = Cache()
limiter = Limiter(key_func=get_remote_address)


def create_app(config_name: str = None) -> Flask:
    """
    Application factory.

        app = create_app()               # APP_ENV / FLASK_ENV, defaults to development
        app = create_app("testing")
    """
    config_name = config_name or os.environ.get("APP_ENV") or os.environ.get("FLASK_ENV") or "development"

    from config import config_map

    if config_name not in config_map:
        raise ValueError(f"Unknown config '{config_name}'. Choose one of: {', '.join(config_map)}")
    cfg = config_map[config_name]
    if hasattr(cfg, "validate"):
        cfg.validate()  # production/staging: refuse to boot with missing secrets

    app = Flask(__name__)
    app.config.from_object(cfg)
    app.url_map.strict_slashes = False  # /feedback and /feedback/ both work (avoids 308 redirects that break CORS)

    from app.utils.logger import setup_logger
    setup_logger(app)

    # ---- extensions ---------------------------------------------------------
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cache.init_app(app)
    limiter.init_app(app)
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )
    socketio.init_app(
        app,
        cors_allowed_origins=app.config["CORS_ORIGINS"],
        async_mode=app.config["SOCKETIO_ASYNC_MODE"],
        message_queue=app.config["SOCKETIO_MESSAGE_QUEUE"],
    )

    if app.config.get("PROMETHEUS_METRICS_ENABLED"):
        try:
            from prometheus_flask_exporter import PrometheusMetrics
            PrometheusMetrics(app)
        except Exception as exc:  # optional dependency
            app.logger.warning("Prometheus metrics disabled: %s", exc)

    # ---- JWT error responses (same JSON envelope as the rest of the API) -------
    def _jwt_error(message, code):
        return jsonify({"status": "error", "message": message, "code": code}), 401

    @jwt.unauthorized_loader
    def _missing_token(reason):
        return _jwt_error("Missing authorization token", "NO_TOKEN")

    @jwt.invalid_token_loader
    def _invalid_token(reason):
        return _jwt_error("Invalid token", "INVALID_TOKEN")

    @jwt.expired_token_loader
    def _expired_token(jwt_header, jwt_data):
        return _jwt_error("Token has expired", "EXPIRED_TOKEN")

    @jwt.revoked_token_loader
    def _revoked_token(jwt_header, jwt_data):
        return _jwt_error("Token has been revoked", "REVOKED_TOKEN")

    # ---- request id, blueprints, errors, CLI, sockets -------------------------
    from app.middleware.request_id import attach_request_id
    attach_request_id(app)

    from app.api.v1 import api_v1_bp
    app.register_blueprint(api_v1_bp, url_prefix="/api/v1")

    from app.utils.error_handlers import register_error_handlers
    register_error_handlers(app)

    from app.utils.cli import register_commands
    register_commands(app)

    from app import sockets  # noqa: F401  (registers Socket.IO event handlers)

    @app.get("/")
    def index():
        return jsonify({"service": "CX AI API", "version": "1.0.0", "health": "/api/v1/health"})

    # ---- database bootstrap -------------------------------------------------
    with app.app_context():
        from app import models  # noqa: F401  (registers every table with SQLAlchemy / Flask-Migrate)

        if app.config.get("AUTO_CREATE_DB"):
            try:
                db.create_all()
                if app.config.get("AUTO_SEED_DEMO"):
                    from app.utils.seeder import has_users, seed_demo_data
                    if not has_users():
                        seed_demo_data()
            except Exception as exc:
                app.logger.error(
                    "Could not initialise the database (%s). Check DATABASE_URL in backend/.env - "
                    "the default is SQLite and needs no setup.", exc,
                )
                raise

    # ---- flask shell --------------------------------------------------------
    @app.shell_context_processor
    def shell_context():
        from app.models import Feedback, Prediction, Ticket, User
        return {"db": db, "User": User, "Feedback": Feedback, "Ticket": Ticket, "Prediction": Prediction}

    return app
