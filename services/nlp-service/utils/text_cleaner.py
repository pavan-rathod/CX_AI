"""Text cleaning and preprocessing utilities."""

import re 
import unicodedata
import logging

logger = logging.getLogger(__name__)

def clean_text(text: str) -> str:
    """
    Full cleaning pipeline:
    1. Strip HTML tags
    2. Remove URLs
    3. Normalize unicode (NFKC)
    4. Remove control characters
    5. Collapse whitespace
    """
    if not text or not isinstance(text, str):
        return ""
    text = re.sub(r"<[^>]+>", " ", text)    # HTML tags
    text = re.sub(r"https?://\\S+|www\\.\\S+", "", text)    # URLs
    text = re.sub(r"[\\x00-\\x1f\\x7f-\\x9f]", " ", text)   # control chars
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\\s+", " ", text).strip()
    return text 

def truncate(text: str, max_chars: int = 512) -> str:
    return text if len(text) <= max_chars else text[:max_chars - 3] + "..."

def detect_language(text: str) -> str:
    """Detect ISO 639-1 language code; default to 'en' on failure."""
    try:
        from langdetect import detect
        return detect(text[:300])
    except Exception:
        return "en"
    
def preprocess(text: str) -> dict:
    """
    Full preprocessing pipeline - return dict with all metadata.
    Called once per feedback item before any NLP model runs.
    """
    cleaned = clean_text(text)
    language = detect_language(cleaned)
    return {
        "original": text,
        "cleaned": cleaned,
        "language": language,
        "char_count": len(cleaned),
        "word_count": len(cleaned.split()),
    }