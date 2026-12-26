"""
Kafka Consumer Worker - Module 10 (Real-Time Analytics).

Continuously reads from cx.feedback.raw, runs the NLP pipeline,
then:
    1. POSTs structured results back to the Flask backend REST API
       (which writes to PostgreSQL + MongoDB + pushes WebSocket event)
    2. Publishes to cx.feedback.processed for the ML worker

Run standalone: python processors/kafka_consumer.py
"""
import json
import logging
import time 
import signal
import sys 
import threading
import requests

from kafka import KafkaConsumer, KafkaProducer # pyright: ignore[reportMissingImports]
from kafka.errors import NoBrokersAvailable, KafkaError # pyright: ignore[reportMissingImports]

from processors.nlp_pipeline import NLPPipeline
from config import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("nlp_consumer")

# --- Globals --------------------
_pipeline: NLPPipeline = None
_running = True 

def get_pipeline() -> NLPPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = NLPPipeline()
    return _pipeline

def create_consumer() -> KafkaConsumer:
    """Create Kafka consumer with retry logic."""
    retries = 0 
    while retries < 10:
        try:
            consumer = KafkaConsumer(
                config.TOPIC_RAW,
                bootstrap_servers = config.KAFKA_BOOTSTRAP,
                group_id = config.CONSUMER_GROUP,
                value_deserializer = lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset = "earliest",
                enable_auto_commit = True,
                max_poll_records = 10,
                session_timeout_ms = 30000,
            )
            logger.info("Kafka consumer connected to %s | topic: %s", config.KAFKA_BOOTSTRAP, config.TOPIC_RAW)
            return consumer
        except NoBrokersAvailable:
            retries += 1 
            wait = min(2 ** retries, 30)
            logger.warning("Kafka not available - retry %d/10 in %ds...", retries, wait)
            time.sleep(wait)
    logger.error("Could not connect to kafka after 10 retries. Exiting.")
    sys.exit(1)

def create_producer() -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers = config.KAFKA_BOOTSTRAP,
        value_serializer = lambda v: json.dumps(v).encode("utf-8"),
        retries = 3,
    )

def post_to_backend(result: dict):
    """
    POST processed NLP results to the Flask backend.
    The backend writes to PostgreSQL + triggers WebSocket push.
    """
    try:
        url = f"{config.BACKEND_URL}/api/v1/feedback/{result['feedback_id']}/nlp-result"
        resp = requests.post(url, json=result, timeout=10)
        if resp.status_code not in (200, 201, 202):
            logger.warning("Backend rejected NLP result for %s: %s %s", result["feedback_id"], resp.status_code, resp.text[:200])
    except requests.exceptions.ConnectionError:
        logger.warning("Backend unavailable - result for %s not posted", result.get("feedback_id"))
    except Exception as exc:
        logger.error("Failed to post result to backend: %s", exc)

def process_message(pipeline: NLPPipeline,
                    producer: KafkaProducer,
                    message: dict):
    """Process a single Kafka message throgh the NLP pipeline."""
    feedback_id = message.get("feedback_id", "")
    text = message.get("text", "")

    if not text:
        logger.warning("Empty text in message for feedback_id=%s - skipping", feedback_id)
        return
    
    # Run full NLP pipeline
    result = pipeline.process(
        feedback_id = feedback_id,
        raw_text = text,
        tenant_id = message.get("tenant_id"),
        user_id = message.get("user_id"),
        source = message.get("source", "api"),
    )

    # 1. Post to backend (PostgreSQL + WebSocket)
    post_to_backend(result)

    # 2. Publish to processed topic (ML consumer picks this up)
    try:
        producer.send(config.TOPIC_PROCESSED, result)
    except KafkaError as exc:
        logger.error("Failed to pubish processed result: %s", exc)

def run_consumer():
    """Main consumer loop."""
    global _running

    pipeline = get_pipeline()
    consumer = create_consumer()
    producer = create_producer()

    logger.info("NLP consumer started - waiting for message...")

    try:
        while _running:
            records = consumer.poll(timeout_ms=1000, max_records=10)
            for _partition, messages in records.items():
                for msg in messages:
                    try:
                        process_message(pipeline, producer, msg.value)
                    except Exception as exc:
                        logger.error("Unhandled error processing message: %s", exc)
    except KeyboardInterrupt:
        logger.info("Shutting down consumer...")
    finally:
        consumer.close()
        producer.flush()
        producer.close()
        logger.info("Consumer stopped.")

def handle_shutdown(sig, frame):
    global _running
    logger.info("Received signal %s - stopping...", sig)
    _running = False

if __name__ == "__main__":
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)
    run_consumer()