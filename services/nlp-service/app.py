# -------------------------------
# MAIN APP ENTRY POINT
# -------------------------------
'''app.py - NLP Service entry point'''
"""
Startup sequence:
    1. Load all NLP models into registry (blocking - takes 30-120s first run)
    2. Start the NLP pipeline singleton
    3. Start Kafka consumer in a background thread 
    4. Start Flask REST API server

Run:
    python app.py   # development
    gunicorn -w 1 -b 0.0.0.0:5001 app:flask_app    # production
"""
import os
import logging
import threading
from flask import Flask # pyright: ignore[reportMissingImports]
from flask_cors import CORS  # pyright: ignore[reportMissingModuleSource]

from config import config
from utils.model_loader import load_all_models
from processors.nlp_pipeline import NLPPipeline
from api.routes import api_bp, set_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)

logger = logging.getLogger("nlp_service")

def create_flask_app() -> Flask:
    app = Flask(__name__)
    CORS(app)
    app.register_blueprint(api_bp, url_prefix="")

    @app.route("/")
    def root():
        return {"service": "CX AI NLP Service", "version": "1.0.0", "status": "running"}
    return app 

def start_kafka_consumer(pipeline: NLPPipeline):
    """Run the kafka consumer in a daemon thread."""
    try:
        from processors.kafka_consumer import run_consumer, get_pipeline
        # Share the already-loaded pipeline
        import processors.kafka_consumer as kc
        kc._pipeline = pipeline
        t = threading.Thread(target=run_consumer, daemon=True, name="kafka-nlp-consumer")
        t.start()
        logger.info("Kafka consumer thread started")
    except Exception as exc:
        logger.warning("Kafka consumer could not start: %s", exc)

# --- Bootstrap --------------------
logger.info("Loading NLP models (this may take a while on first run)...")
load_all_models(config)

pipeline = NLPPipeline()
set_pipeline(pipeline)
logger.info("NLP Pipeline ready")

# Start Kafka consumer (non-blocking)
if os.environ.get("DISABLE_KAFKA", "false").lower() != "true":
    start_kafka_consumer(pipeline)

flask_app = create_flask_app()

if __name__ == "__main__":
    flask_app.run(
        host = "0.0.0.0",
        port = config.PORT,
        debug = False,
    )