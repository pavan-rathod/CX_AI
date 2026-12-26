"""
RAG Service configuration - all settings loaded from environment variables.
Copy .evn.example to .env and fill in the values before running.
"""
import os 
from dotenv import load_dotenv  # pyright: ignore[reportMissingImports]
load_dotenv()

class Config:
    # --- Service ------------------
    PORT = int(os.environ.get("RAG_SERVICE_PORT", 5003))
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")

    # --- Ollama / LLM ------------
    OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
    OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", 120))
    LLM_MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", 1024))
    LLM_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", 0.2))

    # --- ChromaDB ----------------
    CHROMA_HOST = os.environ.get("CHROMA_HOST", "localhost")
    CHROMA_PORT = int(os.environ.get("CHROMA_PORT", 8000))
    CHROMA_COLLECTION = os.environ.get("CHROMA_COLLECTION", "cx_knowledge_base")

    # --- Embeddings --------------
    EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "all_MiniLM-L6-v2")
    EMBEDDING_DIM = int(os.environ.get("EMBEDDING_DIMENSION", 384))

    # --- Chunking ----------------
    CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", 512))
    CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", 50))

    # --- Retrieval ---------------
    TOP_K = int(os.environ.get("TOP_K_RESULTS", 5))
    SIM_THRESHOLD = float(os.environ.get("SIMILARITY_THRESHOLD", 0.3))

    # --- Kafka -------------------
    KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    TOPIC_PROCESSED = os.environ.get("KAFKA_TOPIC_FEEDBACK_PROCESSED", "cx.feedback.processed")
    CONSUMER_GROUP = os.environ.get("KAFKA_CONSUMER_GROUP", "rag-workers")
    DISABLE_KAFKA = os.environ.get("DISABLE_KAFKA", "false").lower() == "true"

    # --- Backend -----------------
    BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:5000")

    # --- Knowledge base ----------
    KB_DOCS_PATH = os.environ.get("KB_DOCS_PATH", "./knowledge_base/sample_docs")

config = Config()