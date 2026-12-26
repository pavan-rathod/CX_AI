"""
BaseConfig - defaults shared by every environment.

Everything can be overridden through environment variables or backend/.env.
The defaults are "local first": SQLite database, in-memory cache / rate-limit
storage, threading Socket.IO and in-process NLP, so `python run.py` works with
no Docker, Postgres, Redis or Kafka installed.
"""
import os
from datetime import timedelta


def env_bool(name: str, default: str = "false") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def _normalise_db_uri(uri: str) -> str:
    # Some hosts still hand out postgres:// which SQLAlchemy 2.x rejects.
    if uri.startswith("postgres://"):
        return uri.replace("postgres://", "postgresql://", 1)
    return uri


def engine_options(uri: str) -> dict:
    """Connection-pool tuning only applies to server databases, not SQLite."""
    if uri.startswith("sqlite"):
        return {}
    return {
        "pool_size": int(os.environ.get("DB_POOL_SIZE", 10)),
        "max_overflow": int(os.environ.get("DB_MAX_OVERFLOW", 20)),
        "pool_pre_ping": True,   # reconnect on stale connections
        "pool_recycle": 1800,    # recycle connections every 30 min
    }


_DB_URI = _normalise_db_uri(os.environ.get("DATABASE_URL", "sqlite:///cx_ai.db"))
_REDIS_URL = os.environ.get("REDIS_URL", "").strip()


class BaseConfig:
    # ---- Flask core --------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    DEBUG = False
    TESTING = False

    # ---- Database (SQLite by default; set DATABASE_URL for PostgreSQL) -------
    SQLALCHEMY_DATABASE_URI = _DB_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    SQLALCHEMY_ENGINE_OPTIONS = engine_options(_DB_URI)
    AUTO_CREATE_DB = env_bool("AUTO_CREATE_DB", "true")      # create tables on startup
    AUTO_SEED_DEMO = env_bool("AUTO_SEED_DEMO", "false")     # demo data when DB is empty

    # ---- Redis (optional) --------------------------------------------------
    REDIS_URL = _REDIS_URL
    CACHE_TYPE = "RedisCache" if _REDIS_URL else "SimpleCache"
    CACHE_REDIS_URL = _REDIS_URL or None
    CACHE_DEFAULT_TIMEOUT = int(os.environ.get("CACHE_TTL_SECONDS", 300))

    # ---- Rate limiting -----------------------------------------------------
    RATELIMIT_STORAGE_URI = _REDIS_URL or "memory://"
    RATELIMIT_DEFAULT = "200 per minute"
    RATELIMIT_HEADERS_ENABLED = True
    RATELIMIT_ENABLED = env_bool("RATELIMIT_ENABLED", "true")

    # ---- Socket.IO ---------------------------------------------------------
    SOCKETIO_ASYNC_MODE = os.environ.get("SOCKETIO_ASYNC_MODE", "threading")
    SOCKETIO_MESSAGE_QUEUE = os.environ.get("SOCKETIO_MESSAGE_QUEUE") or None

    # ---- JWT ---------------------------------------------------------------
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.environ.get("JWT_ACCESS_EXPIRES_MINUTES", 15)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.environ.get("JWT_REFRESH_EXPIRES_DAYS", 30)))
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"

    # ---- Auth behaviour ----------------------------------------------------
    # Lets the Register page pick a staff role (handy for demos). "admin" can never be self-selected.
    ALLOW_SELF_ROLE_SELECTION = env_bool("ALLOW_SELF_ROLE_SELECTION", "true")
    MULTI_TENANT_ENABLED = env_bool("MULTI_TENANT_ENABLED", "false")

    # ---- CORS --------------------------------------------------------------
    CORS_ORIGINS = [
        o.strip()
        for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
        if o.strip()
    ]

    # ---- Feedback processing ----------------------------------------------
    # inline = analyse inside the API request (no infrastructure needed)
    # kafka  = publish to Kafka for the nlp-service, falls back to inline if Kafka is down
    PROCESSING_MODE = os.environ.get("PROCESSING_MODE", "inline")
    USE_NLP_SERVICE = env_bool("USE_NLP_SERVICE", "false")        # call services/nlp-service over HTTP
    NLP_SERVICE_URL = os.environ.get("NLP_SERVICE_URL", "http://localhost:5001")
    ML_SERVICE_URL = os.environ.get("ML_SERVICE_URL", "http://localhost:5002")
    NLP_USE_TRANSFORMERS = env_bool("NLP_USE_TRANSFORMERS", "false")  # HF models inside the backend (needs requirements-ml.txt)
    NLP_SENTIMENT_MODEL = os.environ.get("NLP_SENTIMENT_MODEL", "cardiffnlp/twitter-roberta-base-sentiment-latest")
    NLP_EMOTION_MODEL = os.environ.get("NLP_EMOTION_MODEL", "j-hartmann/emotion-english-distilroberta-base")
    NLP_EMBEDDING_MODEL = os.environ.get("NLP_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    # ---- Kafka (optional) --------------------------------------------------
    KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_TOPIC_FEEDBACK_RAW = "cx.feedback.raw"
    KAFKA_TOPIC_FEEDBACK_PROCESSED = "cx.feedback.processed"
    KAFKA_TOPIC_ALERTS = "cx.alerts.escalation"
    KAFKA_TOPIC_PREDICTION = "cx.predictions.results"
    KAFKA_CONSUMER_GROUP = "cx-backend-group"

    # ---- LLM / RAG (optional) ---------------------------------------------
    USE_OLLAMA = env_bool("USE_OLLAMA", "false")
    OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
    OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT_SECONDS", 120))
    LLM_MAX_TOKENS = 1024
    LLM_TEMPERATURE = 0.2
    RAG_USE_VECTOR_DB = env_bool("RAG_USE_VECTOR_DB", "false")    # ChromaDB + sentence-transformers
    CHROMA_HOST = os.environ.get("CHROMA_HOST", "localhost")
    CHROMA_PORT = int(os.environ.get("CHROMA_PORT", 8000))
    CHROMA_COLLECTION_NAME = os.environ.get("CHROMA_COLLECTION", "cx_knowledge_base")

    # ---- File uploads ------------------------------------------------------
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", 16)) * 1024 * 1024  # upload size limit
    INSIGHTS_MAX_ROWS = int(os.environ.get("INSIGHTS_MAX_ROWS", 50000))          # rows analysed per Insights Studio upload
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", "/tmp/cx-ai/uploads")
    ALLOWED_EXTENSIONS = {"csv", "txt", "pdf", "json", "xlsx"}

    # ---- Pagination --------------------------------------------------------
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100

    # ---- Monitoring / logging ---------------------------------------------
    PROMETHEUS_METRICS_ENABLED = env_bool("PROMETHEUS_ENABLED", "false")
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"

    # ---- Email (alerts and reports) ---------------------------------------
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_SENDER", "noreply@cxai.app")
