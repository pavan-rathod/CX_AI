"""
Flexible importer for feedback files (.csv, .tsv, .txt).

Works with any delimiter (comma, semicolon, tab, pipe), with or without a header row and with any
column names: the text column is detected from the header names or, failing that, from the content.
The caller can always override the choice with `text_column` (column number or header name).
Plain .txt files with one feedback per line are supported too.

No third-party imports, so it is easy to unit-test.
"""
import csv
import io
import re

MIN_TEXT_LEN = 5
MAX_TEXT_LEN = 5000
PREVIEW_ROWS = 5

csv.field_size_limit(10_000_000)  # long free-text cells are normal in feedback exports


class ImportParseError(ValueError):
    """Raised with a message that is safe to show to the user."""


# Header names that usually hold the feedback text, most likely first
_TEXT_NAMES = [
    "feedback", "customer feedback", "review", "review text", "comment", "comments", "message", "text",
    "description", "complaint", "content", "body", "remarks", "response", "verbatim", "opinion",
    "suggestion", "note", "notes", "query", "ticket",
]
_SOURCE_NAMES = {"source", "platform", "medium", "origin"}
_CHANNEL_NAMES = {"channel"}
_OTHER_HEADER_WORDS = {
    "id", "date", "time", "timestamp", "rating", "score", "name", "email", "customer", "customer id", "user",
    "user id", "product", "category", "country", "city", "status", "title", "subject", "sentiment", "label",
    "stars", "phone", "created", "updated", "no", "sr", "sl", "index",
}
_VOCAB = set(_TEXT_NAMES) | _SOURCE_NAMES | _CHANNEL_NAMES | _OTHER_HEADER_WORDS
_TOKEN_VOCAB = {t for phrase in _VOCAB for t in phrase.split()}

_DELIMITER_LABELS = {",": "comma", "\t": "tab", ";": "semicolon", "|": "pipe", None: "none (one feedback per line)"}


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def _is_number(value: str) -> bool:
    return bool(re.fullmatch(r"[\d\s.,:/\-+$%]+", value.strip())) if value.strip() else False


def decode_bytes(raw: bytes) -> str:
    """UTF-8 (with or without BOM), UTF-16 with BOM, then Excel's cp1252, then latin-1 as a last resort."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    try:
        return raw.decode("cp1252")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def detect_delimiter(text: str, is_txt: bool = False):
    """Return the delimiter whose field count is consistent across the first lines, or None."""
    lines = [ln for ln in text.splitlines() if ln.strip()][:50]
    if not lines:
        return None
    needed = 0.95 if is_txt else 0.8
    best = None
    for delim in (",", "\t", ";", "|"):
        try:
            counts = [len(row) for row in csv.reader(lines, delimiter=delim)]
        except csv.Error:
            continue
        if not counts:
            continue
        modal = max(set(counts), key=counts.count)
        consistency = counts.count(modal) / len(counts)
        if modal < 2 or consistency < needed:
            continue
        if is_txt and delim == "," and modal < 3:
            continue  # prose lines with exactly one comma are sentences, not columns
        candidate = (consistency, modal, delim)
        if best is None or candidate > best:
            best = candidate
    return best[2] if best else None


def _is_header_line(line: str) -> bool:
    """For plain-text files: is the first line just a heading such as 'Feedback' or 'id text rating'?"""
    n = _norm(line)
    if not n or len(line) > 60:
        return False
    return all(tok in _TOKEN_VOCAB for tok in n.split())


def _looks_like_header(first, rest) -> bool:
    cells = [c.strip() for c in first]
    if not rest or not any(cells):
        return False
    filled = [c for c in cells if c]
    if any(len(c) > 60 for c in filled):
        return False  # header names are short; a long cell means the first row is data
    norm = [_norm(c) for c in filled]

    # 1) most cells are typical header words (id, date, rating, text, ...)
    hits = sum(1 for n in norm if n and (n in _VOCAB or all(t in _TOKEN_VOCAB for t in n.split())))
    if hits / len(filled) > 0.5:
        return True

    sample = rest[:20]
    # 2) a text label above a column of numbers / dates ("Rating" over 3, 5, 4 ...)
    if not any(_is_number(c) for c in filled):
        for j, cell in enumerate(cells):
            vals = [r[j].strip() for r in sample if j < len(r) and r[j].strip()]
            if cell and vals and sum(1 for v in vals if _is_number(v)) / len(vals) >= 0.8:
                return True

    # 3) short unique labels sitting above clearly longer data
    if len(set(norm)) != len(norm) or any(not n for n in norm):
        return False
    if any(len(c) > 40 or re.search(r"[.!?]", c) or _is_number(c) for c in filled):
        return False
    longer = 0
    for j, cell in enumerate(cells):
        vals = [r[j] for r in sample if j < len(r)]
        if vals and sum(len(v) for v in vals) / len(vals) > len(cell) * 1.5:
            longer += 1
    return longer >= max(1, len(cells) // 2)


def read_table(raw: bytes, filename: str = "", one_per_line: bool = False, header: str = "auto"):
    """Decode and split the file. Returns (names, body_rows, has_header, delimiter)."""
    text = decode_bytes(raw)
    if not text.strip():
        raise ImportParseError("The file is empty")
    header = header if header in ("yes", "no") else "auto"
    delimiter = None if one_per_line else detect_delimiter(text, filename.lower().endswith(".txt"))

    if delimiter is None:  # one feedback per line
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        has_header = (header == "yes") or (header == "auto" and len(lines) > 1 and _is_header_line(lines[0]))
        body = [[ln] for ln in (lines[1:] if has_header else lines)]
        return ["Text (one feedback per line)"], body, has_header, None

    try:
        table = [row for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter) if any(c.strip() for c in row)]
    except csv.Error as exc:
        raise ImportParseError(f"Could not read the file as a table: {exc}")
    if not table:
        raise ImportParseError("The file is empty")
    has_header = (header == "yes") or (header == "auto" and _looks_like_header(table[0], table[1:]))
    head = [c.strip() for c in table[0]] if has_header else []
    body = table[1:] if has_header else table
    width = max(len(r) for r in table)
    names = [head[i] if i < len(head) and head[i] else f"Column {i + 1}" for i in range(width)]
    return names, body, has_header, delimiter


def _looks_like_text(value: str) -> bool:
    if not re.search(r"[A-Za-z\u00C0-\uFFFF]", value) or _is_number(value):
        return False
    if re.fullmatch(r"\S+@\S+\.\S+", value) or re.fullmatch(r"https?://\S+", value):
        return False
    return " " in value or len(value) >= 25  # ids and codes are short single tokens


def pick_text_column(names, body, has_header, requested=None) -> int:
    width = len(names)
    if requested not in (None, ""):
        wanted = str(requested).strip()
        if wanted.isdigit() and int(wanted) < width:
            return int(wanted)
        for i, name in enumerate(names):
            if _norm(name) == _norm(wanted):
                return i
        raise ImportParseError(f"Column '{requested}' was not found in the file")

    if has_header:  # known header names first
        scored = []
        for i, name in enumerate(names):
            n = _norm(name)
            if n in _TEXT_NAMES:
                scored.append((_TEXT_NAMES.index(n), i))
            elif n.split() and n.split()[-1] in _TEXT_NAMES:  # "review body", "feedback text"; not "review id"
                scored.append((len(_TEXT_NAMES) + _TEXT_NAMES.index(n.split()[-1]), i))
        if scored:
            return min(scored)[1]

    best_i, best_score = 0, -1.0  # otherwise: the column that looks most like sentences
    for i in range(width):
        vals = [r[i].strip() for r in body[:200] if i < len(r) and r[i].strip()]
        if not vals:
            continue
        texty = sum(1 for v in vals if _looks_like_text(v)) / len(vals)
        score = (sum(len(v) for v in vals) / len(vals)) * texty
        if score > best_score:
            best_i, best_score = i, score
    return best_i


def _find_named(names, wanted, exclude):
    for i, name in enumerate(names):
        if i != exclude and _norm(name) in wanted:
            return i
    return None


def parse_upload(raw: bytes, filename: str = "", text_column=None, header: str = "auto", one_per_line: bool = False) -> dict:
    """Parse an uploaded file into feedback rows plus the layout that was detected."""
    names, body, has_header, delimiter = read_table(raw, filename, one_per_line, header)
    ti = pick_text_column(names, body, has_header, text_column)
    si = _find_named(names, _SOURCE_NAMES, ti)
    ci = _find_named(names, _CHANNEL_NAMES, ti)

    def cell(row, idx):
        return row[idx].strip() if idx is not None and idx < len(row) else ""

    rows, skipped = [], 0
    for r in body:
        text = cell(r, ti)
        if len(text) < MIN_TEXT_LEN:
            skipped += 1
            continue
        rows.append({"text": text[:MAX_TEXT_LEN], "source": cell(r, si), "channel": cell(r, ci)})

    return {
        "rows": rows,
        "skipped": skipped,
        "total_rows": len(body),
        "has_header": has_header,
        "delimiter": _DELIMITER_LABELS.get(delimiter, repr(delimiter)),
        "columns": [{"index": i, "name": n} for i, n in enumerate(names)],
        "text_column": ti,
        "text_column_name": names[ti],
        "preview_rows": [[(r[i][:120] if i < len(r) else "") for i in range(len(names))] for r in body[:PREVIEW_ROWS]],
    }
