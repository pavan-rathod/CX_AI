import os 
from dotenv import load_dotenv  #pyright: ignore
load_dotenv()

class Config: 
    PORT = int(os.environ.get("ML_SERVICE_PORT", 5002))
    KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    TOPIC_PROCESSED = os.environ.get("KAFKA_TOPIC_PROCESSED", "cx.feedback.processed")
    TOPIC_PREDICTIONS = os.environ.get("KAFKA_TOPIC_PREDICTIONS", "cx.predictions")
    CONSUMER_GROUP = os.environ.get("KAFKA_CONSUMER_GROUP", "ml-workers")
    BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:5000")
    SAVED_MODELS_DIR = os.environ.get("SAVED_MODELS_DIR", "./saved_models")
    MIN_TRAINING_SAMPLES = int(os.environ.get("MIN_TRAINING_SAMPLES", 100))

config = Config()