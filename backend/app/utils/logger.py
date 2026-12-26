import logging


def setup_logger(app):
    """Configure logging once per process (safe to call from create_app repeatedly)."""
    level = getattr(logging, str(app.config.get("LOG_LEVEL", "INFO")).upper(), logging.INFO)
    logging.basicConfig(level=level, format=app.config.get("LOG_FORMAT"))
    app.logger.setLevel(level)

    # Quieten noisy third-party loggers
    for name in ("kafka", "urllib3", "transformers", "engineio", "socketio", "sqlalchemy.engine"):
        if name != "sqlalchemy.engine" or not app.config.get("SQLALCHEMY_ECHO"):
            logging.getLogger(name).setLevel(logging.WARNING)
    return logging.getLogger()
