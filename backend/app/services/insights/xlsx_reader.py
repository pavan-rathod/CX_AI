"""
Minimal .xlsx reader using only the standard library (an .xlsx file is a zip of XML files).

Reads the first non-empty sheet and returns a list of rows (each a list of strings). Dates stay as the
raw Excel serial numbers; the dataset module converts them when a column is detected as a date.
"""
import io
import re
import xml.etree.ElementTree as ET
import zipfile

from app.utils.import_parser import ImportParseError

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MAX_PART_BYTES = 200 * 1024 * 1024  # refuse zip bombs


def _col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _shared_strings(zf):
    out = []
    with zf.open("xl/sharedStrings.xml") as fh:
        for _, elem in ET.iterparse(fh, events=("end",)):
            if elem.tag == _NS + "si":
                parts = []
                for child in elem:
                    if child.tag == _NS + "t":
                        parts.append(child.text or "")
                    elif child.tag == _NS + "r":
                        parts.extend((t.text or "") for t in child.findall(_NS + "t"))
                out.append("".join(parts))
                elem.clear()
    return out


def _sheet_paths(zf):
    names = set(zf.namelist())
    paths = []
    try:
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            for rel in root.iter(_PKG_REL + "Relationship"):
                target = rel.get("Target", "")
                rels[rel.get("Id")] = target[1:] if target.startswith("/") else "xl/" + target
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        for sheet in wb.iter(_NS + "sheet"):
            target = rels.get(sheet.get(_REL + "id"))
            if target and target in names:
                paths.append(target)
    except ET.ParseError:
        pass
    if not paths:
        paths = sorted(n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
    return paths


def _cell_value(cell, shared) -> str:
    t = cell.get("t")
    v = cell.find(_NS + "v")
    if t == "s":
        try:
            return shared[int(v.text)]
        except (TypeError, ValueError, IndexError):
            return ""
    if t == "inlineStr":
        node = cell.find(_NS + "is")
        return "".join((x.text or "") for x in node.iter(_NS + "t")) if node is not None else ""
    if v is None or v.text is None:
        return ""
    if t == "b":
        return "TRUE" if v.text.strip() == "1" else "FALSE"
    if t in ("str", "e"):
        return "" if t == "e" else v.text
    text = v.text.strip()
    try:
        f = float(text)
        return str(int(f)) if f.is_integer() and abs(f) < 1e15 else text
    except ValueError:
        return text


def _read_sheet(zf, path, shared):
    rows = []
    with zf.open(path) as fh:
        for _, elem in ET.iterparse(fh, events=("end",)):
            if elem.tag != _NS + "row":
                continue
            cells = {}
            for c in elem.findall(_NS + "c"):
                ref = c.get("r")
                idx = _col_index(ref) if ref else len(cells)
                value = _cell_value(c, shared)
                if value != "":
                    cells[idx] = value
            if cells:
                row = [""] * (max(cells) + 1)
                for i, val in cells.items():
                    row[i] = val
                rows.append(row)
            elem.clear()
    return rows


def read_xlsx(raw: bytes):
    """Return the rows of the first non-empty sheet as a list of lists of strings."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile:
        raise ImportParseError("This .xlsx file could not be opened. Save it again from Excel as .xlsx or export it as CSV.")
    with zf:
        if "xl/workbook.xml" not in zf.namelist():
            raise ImportParseError("This file is not a valid .xlsx workbook")
        if any(info.file_size > MAX_PART_BYTES for info in zf.infolist()):
            raise ImportParseError("The workbook is too large to read")
        try:
            shared = _shared_strings(zf) if "xl/sharedStrings.xml" in zf.namelist() else []
            for path in _sheet_paths(zf):
                grid = _read_sheet(zf, path, shared)
                if grid:
                    return grid
        except ET.ParseError as exc:
            raise ImportParseError(f"The workbook could not be read: {exc}")
    raise ImportParseError("The workbook has no data")
