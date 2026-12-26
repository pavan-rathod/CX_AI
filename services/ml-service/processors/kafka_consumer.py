# ----------------------------------
# KAFKA CONSUMER FOR ML
# ----------------------------------
"""
ML Kafka Consumer - reads cx.feedback.processed (output of NLP service),
runs all 4 ML predictions, posts results to backend API.
"""
import json, logging, time, signal, sys, requests
from kafka import KafkaConsumer, KafkaProduce  # pyright: ignore[reportMissingImports]
from kafka.errors import NoBrokersAvailable  # pyright: ignore[reportMissingImports]
from config import config

logger = logging.getLogger("ml_consumer")
_running = True
_registry = None 

def get_registry():
    global _registry
    if _registry is None:
        from predictors.predictor_registry import PredictorRegistry
        _registry = PredictorRegistry()
        _registry.initialize()
    return _registry

def create_consumer():
    retries = 0 
    while retries < 10:
        try:
            c = KafkaConsumer(
                config.TOPIC_PREDICTIONS,
                bootstrap_servers = config.KAFKA_BOOTSTRAP,
                group_id = config.CONSUMER_GROUP,
                value_deserializer = lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset = "earliest",
                max_poll_records = 5,
            )
            logger.info("ML consumer connected | toppic: %s", config.TOPIC_PROCESSED)
            return c 
        except NoBrokersAvailable:
            retries += 1 
            time.sleep(min(2 ** retries, 30))
    logger.error("Kafka unavailable after 10 retries"); sys.exit(1)

def build_user_stats(msg: dict) -> dict:
    """Extract user-level stats from a processed feedback message."""
    sentiment_map = {"POSITIVE": 1.0, "NEUTRAL": 0.5, "NEGATIVE": 0.0}
    return {
        "avg_sentiment_score": sentiment_map.get(msg.get("sentiment_label","NEUTRAL"), 0.5),
        "negative_feedback_count": 1 if msg.get("sentiment_label") == "NEGATIVE" else 0,
        "total_feedback_count": 1, 
        "escalation_count": 0,
        "unresolved_ticket_count": 1,
        "resolved_ticket_count": 0,
        "avg_resolution_time_hours": 24,
        "days_since_last_contact": 0,
        "days_since_first_contact": 1,
        "complaint_rate_7d": 1 if msg.get("sentiment_label") == "NEGATIVE" else 0,
        "complaint_rate_30d": 1 if msg.get("sentiment_label") == "NEGATIVE" else 0,
        "avg_emotion_score": 0.5,
        "critical_ticket_count": 1 if msg.get("severity") == "CRITICAL" else 0,
        "csat_score": 0.5,
    }

def build_ticket_data(msg: dict) -> dict:
    from datetime import datetime
    now = datetime.utcnow()
    return {
        "sentiment_score": msg.get("sentiment_score", 0.5),
        "sentiment_label": msg.get("sentiment_label", "NEUTRAL"),
        "emotion": msg.get("emotion", "neutral"),
        "severity": msg.get("severity", "MEDIUM"),
        "department": msg.get("department", "Customer Support"),
        "word_count": msg.get("word_count", 20),
        "hour_of_day": now.hour,
        "day_of_week": now.weekday(),
        "agent_response_time_hours": 1.0,
        "previous_escalation": 0,
        "ticket_age_hours": 0,
        "has_unresolved_similar": 0,
        "resolution_time_hours": 24,
        "num_comments": 0,
        "was_escalated": 0,
        "resolution_length": 0,
        "previous_csat": 0.5,
        "agent_workload": 5,
    }

def post_predictions(feedback_id: str, predictions: dict):
    try:
        url = f"{config.BACKEND_URL}/api/v1/predictions/bulk"
        requests.post(url, json={"feedback_id": feedback_id, "predictions": predictions}, timeout=10)
    except Exception as exc:
        logger.warning("Could not post predictions: %s", exc)

def run_consumer():
    global _running
    registry = get_registry()
    consumer = create_consumer()
    logger.info("ML consumer running...")
    try:
        while _running:
            records = consumer.poll(timeout_ms=1000, max_records=5)
            for _, messages in records.items():
                for msg in messages:
                    try:
                        data = msg.value 
                        user_stats = build_user_stats(data)
                        ticket_data = build_ticket_data(data)
                        predictions = registry.predict_all(user_stats, ticket_data)
                        post_predictions(data.get("feedback_id", ""), predictions)
                        logger.info("Predictions posted for feedback_id=%s", data.get("feedback_id"))
                    except Exception as exc:
                        logger.error("ML consumer error: %s", exc)
    finally: 
        consumer.close()

def handle_shutdown(sig, frame):
    global _running 
    _running = False

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)
    run_consumer()

    