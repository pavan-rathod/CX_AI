"""Centralised logging setup for the RAG service."""
import logging
import sys 

def setup_logger(name: str = "rag_service", level: str = "INFO") -> logging.Logger:
    log_level = getattr(logging, level.upper(), logging.INFO) 
    fmt = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt))

    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    if not logger.handlers:
        logger.addHandler(handler)

    # Quiet noisy libraries
    for noisy in ["httpx", "urllib3", "chromadb", "sentence_transformers", "transformers", "kafka"]:
        logging.getLogger(noisy).setLevel(logging.WARNING)

    return logger

