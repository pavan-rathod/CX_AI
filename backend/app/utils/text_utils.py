import re
import unicodedata

from langdetect import DetectorFactory, detect

DetectorFactory.seed = 0  # make language detection deterministic


def clean_text(text: str) -> str:
    """
    Normalise raw feedback text:
        - strip HTML tags and URLs
        - drop control characters
        - normalise unicode and collapse whitespace
    """
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)            # HTML
    text = re.sub(r"http\S+|www\.\S+", "", text)     # URLs
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)     # control chars (incl. newlines/tabs)
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def detect_language(text: str) -> str:
    """Return an ISO 639-1 language code, defaulting to 'en' for short or undetectable text."""
    if not text or len(text.strip()) < 20:
        return "en"
    try:
        return detect(text)
    except Exception:
        return "en"


def truncate_text(text: str, max_chars: int = 512) -> str:
    """Truncate text to max_chars, appending an ellipsis if needed."""
    return text if len(text) <= max_chars else text[: max_chars - 3] + "..."
