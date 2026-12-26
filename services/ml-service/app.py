import os, logging, threading
from flask import Flask  # pyright: ignore[reportMissingImports]
from flask_cors import CORS  # pyright: ignore[reportMissingModuleSource]
from config import config
from predictors.predictor_registry import PredictorRegistry
from api.routes import api_bp, set_registry

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
logger = logging.getLogger("ml_service")

def create_flask_app() -> Flask:
    app = Flask(__name__)
    CORS(app)
    app.register_blueprint(api_bp, url_prefix="")

    @app.route("/")
    def root():
        return {"service": "CX AI ML Service", "version": "1.0.0", "status": "running"}
    return app 

def start_kafka_consumer(registry):
    try:
        import processors.kafka_consumer as kc 
        kc._registry = registry
        t = threading.Thread(target=kc.run_consumer, daemon=True, name="kafka-ml-consumer")
        t.start()
        logger.info("ML Kafka consumer thread started")
    except Exception as exc:
        logger.warning("ML Kafka consumer could not start: %s", exc)

logger.info("Initializing ML models (first run trains on synthetic data)...")
registry = PredictorRegistry()
registry.initialize()
set_registry(registry)

if os.environ.get("DISABLE_KAFKA", "false").lower() != "true":
    start_kafka_consumer(registry)

flask_app = create_flask_app()

if __name__ == "__main__":
    flask_app.run(host="0.0.0.0", port=config.PORT, debug=False)

    