"""
Kafka producer - publishes feedback events for async NLP processing.
Optional: only used when PROCESSING_MODE=kafka. Fails gracefully when Kafka is not
running so the caller can fall back to inline processing.
"""
import json
import logging

from flask import current_app

logger = logging.getLogger(__name__)
_producer = None


def _get_producer():
    """Lazy-initialise the Kafka producer (singleton per worker process)."""
    global _producer
    if _producer is None:
        from kafka import KafkaProducer  # pip install -r requirements-kafka.txt
        _producer = KafkaProducer(
            bootstrap_servers=current_app.config["KAFKA_BOOTSTRAP_SERVERS"],
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            retries=3,
            request_timeout_ms=5000,
            api_version_auto_timeout_ms=5000,
        )
    return _producer


def publish_feedback(feedback) -> bool:
    """Publish a Feedback row to the raw-feedback topic. Returns True on success."""
    try:
        producer = _get_producer()
        topic = current_app.config["KAFKA_TOPIC_FEEDBACK_RAW"]
        payload = {
            "feedback_id": str(feedback.id),
            "tenant_id": str(feedback.tenant_id) if feedback.tenant_id else None,
            "user_id": str(feedback.user_id) if feedback.user_id else None,
            "text": feedback.cleaned_text or feedback.raw_text,
            "source": feedback.source,
            "language": feedback.language,
        }
        producer.send(topic, payload)
        producer.flush(timeout=5)
        logger.debug("Published feedback %s to %s", feedback.id, topic)
        return True
    except Exception as exc:
        logger.warning("Kafka publish failed for feedback %s: %s", getattr(feedback, "id", "?"), exc)
        return False
