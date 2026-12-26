import os 
from dotenv import load_dotenv # pyright: ignore[reportMissingImports]
load_dotenv()

class Config:
    PORT = int(os.environ.get("NLP_SERVICE_PORT", 5001))
    KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    TOPIC_RAW = os.environ.get("KAFKA_TOPIC_FEEDBACK_RAW", "cx.feedback.raw")
    TOPIC_PROCESSED = os.environ.get("KAFKA_TOPIC_FEEDBACK_PROCESSED", "cx.feedback.processed")
    CONSUMER_GROUP = os.environ.get("KAFKA_CONSUMER_GROUP", "nlp-workers")
    SENTIMENT_MODEL = os.environ.get("SENTIMENT_MODEL", "cardiffnlp/twitter-roberta-base-sentiment-latest")
    EMOTION_MODEL = os.environ.get("EMOTION_MODEL", "j-hartmann/emotion-english-distilroberta-base")
    SPACY_MODEL = os.environ.get("SPACY_MODEL", "en_core_web_lg")
    USE_GPU = os.environ.get("USE_GPU", "false").lower() == "true"
    BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:5000")

config = Config()