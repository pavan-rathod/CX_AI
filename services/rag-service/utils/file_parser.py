"""
File parser - extracts plain text from various document formats.

Supported formats:
    .txt - plain text (UTF-8)
    .md - markdown (strips syntax)
    .pdf - PyPDF2 text extraction
    .docx - python-docx paragraph extraction
    .html - BeautifulSoup text extraction
    .csv - row concatenation
    .json - recursive value extraction
"""
import os 
import json
import logging
import csv 
import io 


logger = logging.getLogger(__name__)

def parse_file(file_path: str) -> str:
    """
    Extract plain text from a file at file_path.
    Returns empty string on failure (never raises).
    """

    ext = os.path.splitext(file_path)[1].lower()

    parsers = {
        ".txt": _parse_txt,
        ".md": _parse_md,
        ".pdf": _parse_pdf,
        ".docx": _parse_docx,
        ".html": _parse_html,
        ".htm": _parse_html,
        ".csv": _parse_csv,
        ".json": _parse_json,
    }

    parser = parsers.get(ext)
    if not parser:
        logger.warning("Unsupported file type: %s", ext)
        return ""
    try:
        return parser(file_path)
    except Exception as exc:
        logger.error("Failed to parse %s: %s", file_path, exc)
        return ""
    
def parse_bytes(content: bytes, filename: str) -> str:
    """Parse content from bytes (used for API file uploads)."""
    ext = os.path.splitext(filename)[1].lower()
    try:
        if ext in (".txt", ".md"):
            return content.decode("utf-8", errors="replace")
        if ext == ".pdf":
            return _parse_pdf_bytes(content)
        if ext in (".html", ".htm"):
            return _parse_html_str(content.decode("utf-8", errors="replace"))
        if ext == ".csv":
            return _parse_csv_str(content.decode("utf-8", errors="replace"))
        if ext == ".json":
            return _parse_json_str(content.decode("utf-8", errors="replace"))
        # Default: try UTF-8
        return content.decode("utf-8", errors="replace")
    except Exception as exc:
        logger.error("Failed to parse bytes for %s: %s", filename, exc)
        return ""
    
# --- Format-specific parsers -----
def _parse_txt(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()

def _parse_md(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        raw = f.read()
    # Strip markdown syntax (headers, bold, italic, code blocks, links)
    import re 
    raw = re.sub(r"```[\\s\\S]*?```", "", raw)  # code blocks
    raw = re.sub(r"`[^]+`", "", raw)    # inline code
    raw = re.sub(r"!?\\[([^\\]]+)\\]\\([^]+\\)", r"\\1", raw)   # links/images
    raw = re.sub(r"#{1,6}\\s+", "", raw)    # headers
    raw = re.sub(r"[*_]{1,2}([^*_]+)[*_]{1,2}", r"\\1", raw)    # bold/italic
    raw = re.sub(r"^[-*+]\\s+", "", raw, flags=re.MULTILINE)    # bullets/blockquotes
    return raw.strip()

def _parse_pdf(path: str) -> str:
    try:
        import PyPDF2  # pyright: ignore[reportMissingImports]
        with open(path, "rb") as f:
            return _extract_pdf_text(PyPDF2.PdReader(f))    
    except ImportError:
        logger.error("PyPDF2 not installed - run: pip install PyPDF2")
        return ""
    
def _parse_pdf_bytes(content: bytes) -> str:
    try:
        import PyPDF2 # pyright: ignore[reportMissingImports]
        import io 
        reader = PyPDF2.PdfReader(io.BytesIO(content))
        return _extract_pdf_text(reader)
    
    except ImportError:
        return ""
    
def _extract_pdf_text(reader) -> str:
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pass
    return "\\n".join(pages)

def _parse_docx(path: str) -> str:
    try:
        from docx import Document # pyright: ignore[reportMissingImports]
        doc = Document(path)
        return "\\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except ImportError:
        logger.error("python-docx not installed - run: pip install python-docx")
        return ""
    
def _parse_html(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return _parse_html_str(f.read())
    
def _parse_html_str(html: str) -> str:
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)
    except ImportError:
        import re 
        return re.sub(r"<[^>]+>", " ", html)
    
def _parse_csv(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return _parse_csv_str(f.read())
    
def _parse_csv_str(content: str) -> str:
    rows = []
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        rows.append(" | ".join(f"{k}: {v}" for k, v in row.items() if v))
    return "\\n".join(rows)

def _parse_json(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return _parse_json_str(f.read())
    
def _parse_json_str(content: str) -> str:
    try:
        data = json.loads(content)
        return _flatten_json(data)
    except json.JSONDecodeError:
        return content 
    
def _flatten_json(obj, depth: int = 0) -> str:
    """Recursively flatten JSON to readable key: value lines."""
    if depth > 5:
        return str(obj)
    if isinstance(obj, dict):
        parts = []
        for k, v in obj.items():
            parts.append(f"{k}: {_flatten_json(v, depth+1)}")
        return "\\n".join(parts)
    if isinstance(obj, list):
        return "\\n".join(_flatten_json(item, depth+1) for item in obj[:50])
    return str(obj)

