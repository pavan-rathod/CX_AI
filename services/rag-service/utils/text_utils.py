"""
Text utility functions shared across RAG pipeline stages.
"""
import re 
import unicodedata
import hashlib
import logging

logger = logging.getLogger(__name__)

def clean_text(text: str) -> str:
    """
    Normalise raw text before chunking or embedding:
        1. Strip HTML/XML tags 
        2. Remove URLs
        3. Collapse whitespace
        4. Normalize unicode (NFKC)
    """
    if not text or not isinstance(text, str):
        return ""
    text = re.sub(r"<[^>]+>", " ", text)    # HTML tags
    text = re.sub(r"https?://\\S+|www\\.\\S+", " ", text)   # URLs 
    text = re.sub(r"[\\x00-\\x1f\\x7f-\\x9f]", " ", text)   # control chars
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r" {2,}", " ", text).strip()
    return text

def truncate_text(text: str, max_chars: int = 8000) -> str:
    """Truncate text to max_chars with ellipsis"""
    return text if len(text) <= max_chars else text[:max_chars - 3] + "..."

def content_hash(text: str) -> str:
    """Generate SHA-256 hash of text content for deduplication."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def count_tokens_approx(text: str) -> int:
    """Approximate token count: ~4 chars per token (GPT-style estimate)."""
    return max(1, len(text) // 4)

def extract_sentences(text: str) -> list:
    """Split text into sentence using regex (no NLTK dependency)."""
    sentences = re.split(r"(?<=[.!?])\\s+(?=[A-Z])", text)
    return [s.strip() for s in sentences if s.strip()]

def normalize_doc_id(title: str) -> str:
    """Convert a document title to a safe ID string."""
    return re.sub(r"[^a-z0-9_-]", "_", title.lower().strip())[:80]

