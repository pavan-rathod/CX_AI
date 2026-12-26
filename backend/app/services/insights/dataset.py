"""
Turn any uploaded file (csv / tsv / txt / json / jsonl / xlsx) into a table and detect what each column is.

Detected roles: the feedback text, an optional date, an optional rating, an optional customer id and a few
"dimension" columns (region, plan, channel, product ...) used for the breakdown charts.
"""
import datetime as dt
import json
import os
import re

from app.services.insights.xlsx_reader import read_xlsx
from app.utils.import_parser import (ImportParseError, _is_number, _looks_like_header, _norm, decode_bytes,
                                     pick_text_column, read_table)

SUPPORTED_EXTENSIONS = (".csv", ".tsv", ".txt", ".json", ".jsonl", ".ndjson", ".xlsx")
_DATE_WORDS = {"date", "time", "timestamp", "created", "submitted", "period", "day", "month", "posted", "reviewed", "datetime", "when"}
_RATING_WORDS = {"rating", "score", "stars", "star", "csat", "nps", "grade", "satisfaction", "rate"}
_CUSTOMER_WORDS = {"customer", "user", "account", "msisdn", "subscriber", "member", "client", "patient", "guest", "passenger"}
_DIM_HINTS = {"region", "plan", "product", "channel", "segment", "category", "city", "state", "branch", "store", "department",
              "type", "device", "country", "zone", "circle", "location", "service", "tier", "source", "platform", "topic"}
_SENSITIVE = {"gender", "sex", "race", "religion", "ethnicity", "caste", "nationality", "age"}  # never used for automatic breakdowns
_RECORD_KEYS = ("data", "results", "items", "records", "reviews", "feedback", "feedbacks", "comments", "responses", "rows", "entries")


# ------------------------------------------------------------------------------ readers
def _flatten(obj, prefix=""):
    out = {}
    for key, val in obj.items():
        name = f"{prefix}{key}"
        if isinstance(val, dict):
            out.update(_flatten(val, name + "."))
        elif isinstance(val, list):
            out[name] = "; ".join(str(v) for v in val) if all(not isinstance(v, (dict, list)) for v in val) else json.dumps(val)
        elif val is None:
            out[name] = ""
        else:
            out[name] = str(val)
    return out


def _find_records(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in _RECORD_KEYS:
            if isinstance(obj.get(key), list):
                return obj[key]
        lists = [v for v in obj.values() if isinstance(v, list)]
        if lists:
            return max(lists, key=len)
        return [obj]
    return []


def read_json(raw: bytes):
    text = decode_bytes(raw).strip()
    if not text:
        raise ImportParseError("The file is empty")
    try:
        records = _find_records(json.loads(text))
    except json.JSONDecodeError:
        try:  # JSON Lines: one object per line
            records = [json.loads(line) for line in text.splitlines() if line.strip()]
        except json.JSONDecodeError as exc:
            raise ImportParseError(f"This is not valid JSON or JSON Lines: {exc.msg} (line {exc.lineno})")
    if not records:
        raise ImportParseError("No records were found in the JSON file")
    if all(isinstance(r, str) for r in records):
        return ["text"], [[r] for r in records]
    flat = [_flatten(r) if isinstance(r, dict) else {"text": str(r)} for r in records]
    names = []
    for rec in flat:
        for key in rec:
            if key not in names:
                names.append(key)
        if len(names) >= 80:
            break
    names = names[:80]
    return names, [[rec.get(n, "") for n in names] for rec in flat]


def load_table(raw: bytes, filename: str, header: str = "auto", one_per_line: bool = False) -> dict:
    ext = os.path.splitext((filename or "").lower())[1]
    if ext not in SUPPORTED_EXTENSIONS:
        raise ImportParseError("Supported files: .csv, .tsv, .txt, .json, .jsonl and .xlsx")
    if ext in (".json", ".jsonl", ".ndjson"):
        names, body = read_json(raw)
        return {"format": "json", "names": names, "body": body, "has_header": True, "delimiter": "json"}
    if ext == ".xlsx":
        grid = read_xlsx(raw)
        header = header if header in ("yes", "no") else "auto"
        has_header = header == "yes" or (header == "auto" and _looks_like_header(grid[0], grid[1:]))
        head = [c.strip() for c in grid[0]] if has_header else []
        body = grid[1:] if has_header else grid
        width = max(len(r) for r in grid)
        names = [head[i] if i < len(head) and head[i] else f"Column {i + 1}" for i in range(width)]
        return {"format": "xlsx", "names": names, "body": body, "has_header": has_header, "delimiter": "excel"}
    names, body, has_header, delim = read_table(raw, filename, one_per_line, header)
    labels = {",": "comma", "\t": "tab", ";": "semicolon", "|": "pipe", None: "one feedback per line"}
    return {"format": ext.lstrip("."), "names": names, "body": body, "has_header": has_header, "delimiter": labels.get(delim, "custom")}


# ------------------------------------------------------------------------------ dates
_DATE_FORMATS_DAY = ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%m/%d/%Y", "%m-%d-%Y"]
_DATE_FORMATS_MONTH = ["%m/%d/%Y", "%m-%d-%Y", "%m/%d/%y", "%d/%m/%Y", "%d-%m-%Y"]
_DATE_FORMATS_OTHER = ["%Y/%m/%d", "%Y.%m.%d", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y", "%d-%b-%y", "%b %d %Y", "%Y%m%d"]


def detect_dayfirst(values) -> bool:
    for v in values:
        m = re.match(r"^\s*(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})", v)
        if m:
            if int(m.group(1)) > 12:
                return True
            if int(m.group(2)) > 12:
                return False
    return True


def parse_date(value: str, dayfirst: bool = True, allow_serial: bool = False):
    v = (value or "").strip()
    if not v:
        return None
    m = re.fullmatch(r"(\d{4})[.\-/](\d{1,2})", v)  # 2007.03 or 2007-03 means a month
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        return dt.date(y, mo, 1) if 1900 <= y <= 2100 and 1 <= mo <= 12 else None
    if re.match(r"\d{4}-\d{2}-\d{2}", v):
        try:
            return dt.date.fromisoformat(v[:10])
        except ValueError:
            return None
    if re.fullmatch(r"\d+(\.\d+)?", v):
        n = float(v)
        if len(v.split(".")[0]) == 10 and 9e8 < n < 4.2e9:
            return dt.datetime.fromtimestamp(n, dt.timezone.utc).date()
        if len(v) == 13 and 9e11 < n < 4.2e12:
            return dt.datetime.fromtimestamp(n / 1000, dt.timezone.utc).date()
        if len(v) == 8 and v[:2] in ("19", "20"):
            try:
                return dt.datetime.strptime(v, "%Y%m%d").date()
            except ValueError:
                pass
        if allow_serial and 20000 <= n <= 80000:
            return dt.date(1899, 12, 30) + dt.timedelta(days=int(n))
        return None
    core = v.split("T")[0] if "T" in v else v.split(" ")[0] if re.match(r"\d", v) and len(v.split(" ")) > 1 and ":" in v else v
    formats = (_DATE_FORMATS_DAY if dayfirst else _DATE_FORMATS_MONTH) + _DATE_FORMATS_OTHER
    for candidate in (v, core):
        for fmt in formats:
            try:
                return dt.datetime.strptime(candidate, fmt).date()
            except ValueError:
                continue
    return None


# ------------------------------------------------------------------------------ column roles
def _header_tokens(name: str):
    return set(_norm(name).split())


def detect_roles(table: dict, text_column=None) -> dict:
    names, body = table["names"], table["body"]
    width = len(names)
    sample = body[:500]

    def values(j):
        return [r[j].strip() for r in sample if j < len(r) and r[j].strip()]

    ti = pick_text_column(names, body, table["has_header"], text_column)
    taken = {ti}
    serial_ok = table["format"] == "xlsx"

    # date column
    date_idx, dayfirst = None, True
    best = 0.0
    for j in range(width):
        if j in taken:
            continue
        vals = values(j)
        if len(vals) < max(3, int(0.3 * len(sample))):
            continue
        header_hit = bool(_header_tokens(names[j]) & _DATE_WORDS)
        df = detect_dayfirst(vals[:200])
        ok = sum(1 for v in vals[:200] if parse_date(v, df, serial_ok or header_hit))
        rate = ok / len(vals[:200])
        if (header_hit and rate >= 0.6) or rate >= 0.9:
            score = rate + (0.5 if header_hit else 0)
            if score > best:
                best, date_idx, dayfirst = score, j, df
    if date_idx is not None:
        taken.add(date_idx)

    # rating column
    rating_idx, rating_max = None, None
    for j in range(width):
        if j in taken or not (_header_tokens(names[j]) & _RATING_WORDS):
            continue
        vals = values(j)
        nums = []
        for v in vals:
            try:
                nums.append(float(v))
            except ValueError:
                pass
        if vals and len(nums) / len(vals) >= 0.9 and 0 <= min(nums) and max(nums) <= 100:
            rating_idx = j
            mx = max(nums)
            rating_max = 5 if mx <= 5 else 10 if mx <= 10 else 100
            break
    if rating_idx is not None:
        taken.add(rating_idx)

    # customer id column
    customer_idx = None
    for j in range(width):
        toks = _header_tokens(names[j])
        if j not in taken and toks & _CUSTOMER_WORDS and (toks & {"id", "no", "number", "ref", "msisdn"} or len(toks) == 1 or "msisdn" in toks):
            customer_idx = j
            break
    if customer_idx is not None:
        taken.add(customer_idx)

    # dimension columns: few distinct values, short, not numeric
    dims = []
    for j in range(width):
        if j in taken or (_header_tokens(names[j]) & _SENSITIVE):
            continue
        vals = values(j)
        if len(vals) < 3:
            continue
        distinct = set(vals)
        ratio = len(distinct) / len(vals)
        avg_len = sum(len(v) for v in distinct) / len(distinct)
        numeric = sum(1 for v in vals if _is_number(v)) / len(vals)
        limit = 0.3 if len(vals) >= 50 else 0.6
        if 2 <= len(distinct) <= 30 and ratio <= limit and avg_len <= 40 and numeric < 0.5:
            hint = 1 if _header_tokens(names[j]) & _DIM_HINTS else 0
            dims.append((hint, -len(distinct), j))
    dims.sort(reverse=True)
    dim_idx = [j for _, _, j in dims[:4]]

    return {"text": ti, "date": date_idx, "rating": rating_idx, "rating_max": rating_max, "customer": customer_idx,
            "dimensions": dim_idx, "dayfirst": dayfirst, "serial_dates": serial_ok}


def _resolve_override(value, names, current, allow_none=True):
    """Apply a user choice: '' keeps the detected column, 'none' clears it, otherwise column number or name."""
    if value in (None, ""):
        return current
    v = str(value).strip()
    if v.lower() == "none" and allow_none:
        return None
    if v.isdigit() and int(v) < len(names):
        return int(v)
    for i, n in enumerate(names):
        if _norm(n) == _norm(v):
            return i
    raise ImportParseError(f"Column '{value}' was not found in the file")


def resolve_roles(table: dict, text_column=None, date_column=None, rating_column=None, customer_column=None) -> dict:
    roles = detect_roles(table, text_column)
    names = table["names"]
    roles["date"] = _resolve_override(date_column, names, roles["date"])
    roles["rating"] = _resolve_override(rating_column, names, roles["rating"])
    roles["customer"] = _resolve_override(customer_column, names, roles["customer"])
    if roles["rating"] is not None and roles["rating_max"] is None:
        nums = []
        for r in table["body"][:500]:
            if roles["rating"] < len(r):
                try:
                    nums.append(float(r[roles["rating"]]))
                except ValueError:
                    pass
        mx = max(nums) if nums else 5
        roles["rating_max"] = 5 if mx <= 5 else 10 if mx <= 10 else 100
    used = {roles["text"], roles["date"], roles["rating"], roles["customer"]}
    roles["dimensions"] = [j for j in roles["dimensions"] if j not in used]
    return roles
