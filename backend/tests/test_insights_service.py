"""Unit tests for Insights Studio (pure Python: file readers, classifier, analyzer). No database needed."""
import csv
import datetime as dt
import io
import json
import zipfile
from xml.sax.saxutils import escape

import pytest

from app.services.insights import analyzer as az
from app.services.insights import classifier as cl
from app.services.insights import dataset as ds
from app.utils.import_parser import ImportParseError


def make_xlsx(rows):
    """Build a small real .xlsx (shared strings + numeric cells) without any library."""
    shared, index = [], {}

    def sid(text):
        if text not in index:
            index[text] = len(shared)
            shared.append(text)
        return index[text]

    sheet_rows = []
    for r, row in enumerate(rows, 1):
        cells = []
        for c, value in enumerate(row):
            ref = f"{chr(65 + c)}{r}"
            if isinstance(value, (int, float)):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="s"><v>{sid(str(value))}</v></c>')
        sheet_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    parts = {
        "xl/workbook.xml": f'<?xml version="1.0"?><workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Data" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml": f'<?xml version="1.0"?><worksheet xmlns="{ns}"><sheetData>{"".join(sheet_rows)}</sheetData></worksheet>',
        "xl/sharedStrings.xml": f'<?xml version="1.0"?><sst xmlns="{ns}">' + "".join(f"<si><t>{escape(s)}</t></si>" for s in shared) + "</sst>",
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in parts.items():
            zf.writestr(name, content)
    return buf.getvalue()


def analyse(raw, filename="x.csv", industry="auto", **kw):
    table = ds.load_table(raw, filename)
    roles = ds.resolve_roles(table, **kw)
    return az.analyze_table(table, roles, industry, filename)


# ----------------------------------------------------------------------------- readers
def test_xlsx_with_excel_date_serials():
    serial = (dt.date(2026, 3, 1) - dt.date(1899, 12, 30)).days
    raw = make_xlsx([["Date", "Customer ID", "Feedback"],
                     [serial, "C1", "Network keeps dropping and there is no signal at home"],
                     [serial + 1, "C2", "Great coverage and fast internet, very happy"],
                     [serial + 2, "C3", "Hidden charges on my bill again"]])
    table = ds.load_table(raw, "data.xlsx")
    roles = ds.resolve_roles(table)
    assert table["format"] == "xlsx" and table["has_header"]
    assert table["names"][roles["text"]] == "Feedback" and table["names"][roles["date"]] == "Date"
    assert ds.parse_date(table["body"][0][roles["date"]], True, True) == dt.date(2026, 3, 1)


def test_json_variants():
    records = [{"review": "Delivery was late and the box was damaged", "stars": 1, "meta": {"city": "Pune"}},
               {"review": "Excellent quality, fast delivery", "stars": 5, "meta": {"city": "Delhi"}}]
    for payload in (json.dumps(records), json.dumps({"reviews": records}), "\n".join(json.dumps(r) for r in records)):
        t = ds.load_table(payload.encode(), "d.json")
        assert t["names"][ds.resolve_roles(t)["text"]] == "review" and len(t["body"]) == 2
        assert "meta.city" in t["names"]
    t = ds.load_table(json.dumps(["Slow internet again", "Love this plan"]).encode(), "list.json")
    assert t["names"] == ["text"] and len(t["body"]) == 2
    with pytest.raises(ImportParseError):
        ds.load_table(b"{not json", "bad.json")


def test_txt_lines_and_unsupported_type():
    t = ds.load_table(b"Network is down again\nGreat support team\nBill is wrong\n", "n.txt")
    assert len(t["body"]) == 3
    with pytest.raises(ImportParseError):
        ds.load_table(b"x", "doc.pdf")


def test_date_parsing_rules():
    assert ds.parse_date("2026-03-04") == dt.date(2026, 3, 4)
    assert ds.parse_date("13/04/2026", ds.detect_dayfirst(["13/04/2026"])) == dt.date(2026, 4, 13)
    assert ds.parse_date("04/13/2026", ds.detect_dayfirst(["04/13/2026"])) == dt.date(2026, 4, 13)
    assert ds.parse_date("2007.03") == dt.date(2007, 3, 1)
    assert ds.parse_date("5 Jan 2026") == dt.date(2026, 1, 5)
    assert ds.parse_date("hello") is None and ds.parse_date("") is None


# ----------------------------------------------------------------------------- classifier
def test_category_per_industry():
    cases = [("telecom", "Network keeps dropping calls and there is no signal", {"network_coverage", "call_quality"}),
             ("ecommerce", "Wrong item delivered and the refund is still pending", {"wrong_damaged", "returns_refunds"}),
             ("banking", "Transaction failed but the amount debited", {"cards_payments"}),
             ("healthcare", "Waiting time at the OPD was three hours", {"wait_appointment"}),
             ("saas", "The dashboard keeps crashing and I lost my data", {"bugs_stability"}),
             ("generic", "Customer care never called back, no response", {"customer_support"})]
    for industry, text, expected in cases:
        tl = cl.normalize_text(text)
        cat, score, _ = cl.classify_issue(tl, cl.tokenize(tl), industry)
        assert cat["key"] in expected, (industry, cat["key"])


def test_churn_intent_rules():
    f = lambda t, lab="NEGATIVE": cl.detect_churn_intent(cl.normalize_text(t), lab)[0]
    assert f("I will switch to another provider if this is not fixed")
    assert f("I am not happy and will switch to a competitor")
    assert f("I want to cancel my broadband connection")
    assert f("I submitted a port out request, fed up with this network")
    assert not f("Please cancel my order #123")
    assert not f("I would not switch to another provider", "NEUTRAL")
    assert not f("I will never switch, great service", "POSITIVE")


def test_industry_detection():
    assert cl.detect_industry(["no signal at home", "recharge failed", "sim not activated", "broadband router down"])["key"] == "telecom"
    assert cl.detect_industry(["order arrived late", "refund for my return pending", "wrong item in the package", "courier damaged parcel"])["key"] == "ecommerce"
    assert cl.detect_industry(["hello there", "thanks"])["key"] == "generic"


# ----------------------------------------------------------------------------- analyzer
def _build_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Date", "Customer ID", "Region", "Feedback", "Rating"])
    for i in range(60):
        neg = i % 3 != 0
        w.writerow([f"2026-0{1 + i // 20}-{1 + i % 20:02d}", f"C{i % 15}", "East" if neg else "West",
                    "No signal and the network keeps dropping calls, I will switch to another provider" if neg
                    else "Great coverage and very fast internet, highly recommend", 1 if neg else 5])
    w.writerow(["2026-03-20", "C99", "West", "I want to know my plan validity", 3])
    return out.getvalue()


CSV = _build_csv()


def test_analyzer_end_to_end():
    r = analyse(CSV.encode())
    s, k = r["summary"], r["summary"]["kpis"]
    assert k["total"] == 61 and k["positive"] + k["neutral"] + k["negative"] == 61
    assert k["negative"] == 40 and k["churn_intent_count"] == 40 and k["customers_at_risk"] >= 1
    assert s["meta"]["industry"]["key"] == "telecom" and s["meta"]["columns"]["date"] == "Date"
    top = s["issues"][0]
    assert top["key"] in ("network_coverage", "call_quality") and top["priority"] == "Immediate" and top["solution"]["actions"]
    assert top["hotspot"] and top["hotspot"]["value"] == "East"
    assert s["trend"]["granularity"] in ("day", "week") and s["trend"]["points"]
    assert "negative" in s["executive_summary"]["headline"] and s["action_plan"][0]["rank"] == 1
    json.dumps(s)  # the dashboard payload must be JSON-serialisable
    assert all(it["event_date"] for it in r["items"])


def test_rating_breaks_neutral_ties():
    raw = b"Feedback,Rating\nThe plan details were sent yesterday,1\nThe plan details were sent yesterday too,5\n"
    items = {it["rating"]: it["sentiment_label"] for it in analyse(raw)["items"]}
    assert items[1.0] == "NEGATIVE" and items[5.0] == "POSITIVE"


def test_row_cap_and_short_rows():
    raw = ("Feedback\nok\n" + "Slow internet speed and constant buffering\n" * 30).encode()
    table = ds.load_table(raw, "x.csv")
    result = az.analyze_table(table, ds.resolve_roles(table), "auto", "x.csv", max_rows=10)
    assert result["summary"]["meta"]["rows_analysed"] == 10 and result["summary"]["meta"]["truncated"]
    assert result["summary"]["meta"]["skipped"] == 1
    with pytest.raises(ImportParseError):
        t2 = ds.load_table(b"Feedback\nhi\nok\n", "x.csv")
        az.analyze_table(t2, ds.resolve_roles(t2), "auto", "x.csv")


def test_industry_choice_changes_categories():
    raw = b"Feedback\nThe waiting time was very long and the staff were rude\n"
    healthcare = analyse(raw, industry="healthcare")["items"][0]["issue_key"]
    generic = analyse(raw, industry="generic")["items"][0]["issue_key"]
    assert healthcare == "wait_appointment" and generic in ("delays_wait", "staff_behaviour")


def test_warns_when_file_has_no_opinions():
    raw = ("Feedback\n" + "Please update my registered address for next month\n" * 30).encode()
    meta = analyse(raw)["summary"]["meta"]
    assert meta["warnings"] and "neutral" in meta["warnings"][0]
    assert analyse(CSV.encode())["summary"]["meta"]["warnings"] == []
