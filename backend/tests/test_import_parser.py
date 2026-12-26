"""Unit tests for the flexible CSV / TXT importer (pure Python, no Flask or database needed)."""
import pytest

from app.utils.import_parser import ImportParseError, parse_upload

S1 = "Payment failed three times but money was deducted from my account."
S2 = "The delivery was super fast! Love the new packaging."
S3 = "Unable to log in for two days. No response from support."


def texts(parsed):
    return [r["text"] for r in parsed["rows"]]


def test_plain_text_header():
    p = parse_upload(f'id,text,rating\n1,"{S1}",1\n2,"{S2}",5\n'.encode(), "a.csv")
    assert p["has_header"] and p["text_column_name"] == "text" and texts(p) == [S1, S2]


def test_any_header_name_is_found():
    raw = f'Review ID,Customer Feedback,Stars,Date\nC1,"{S1}",1,2026-01-02\nC2,"{S2}",5,2026-01-03\n'
    p = parse_upload(raw.encode(), "x.csv")
    assert p["text_column_name"] == "Customer Feedback" and texts(p) == [S1, S2]


def test_unknown_headers_fall_back_to_content():
    raw = f'Cust,Msg,Pts\nC100,"{S1}",3\nC101,"{S2}",4\nC102,"{S3}",2\n'
    p = parse_upload(raw.encode(), "x.csv")
    assert p["has_header"] and p["text_column_name"] == "Msg" and len(p["rows"]) == 3


def test_no_header_row():
    raw = f'1001,"{S1}",1\n1002,"{S2}",5\n1003,"{S3}",2\n'
    p = parse_upload(raw.encode(), "x.csv")
    assert not p["has_header"] and p["text_column"] == 1 and p["total_rows"] == 3 and texts(p)[0] == S1


def test_semicolon_and_quoted_separators():
    raw = f'id;comment;channel\n1;"{S1}; really, twice";email\n2;{S2};chat\n'
    p = parse_upload(raw.encode(), "x.csv")
    assert p["delimiter"] == "semicolon" and texts(p)[0].endswith("really, twice")
    assert [r["source"] for r in p["rows"]] == ["", ""] and [r["channel"] for r in p["rows"]] == ["email", "chat"]


def test_source_column_is_used():
    p = parse_upload(f"review,source\n{S1},Email\n{S2},Social Media\n".encode(), "x.csv")
    assert [r["source"] for r in p["rows"]] == ["Email", "Social Media"]


def test_tab_separated_txt():
    p = parse_upload(f"id\tfeedback\n1\t{S1}\n2\t{S2}\n".encode(), "x.txt")
    assert p["delimiter"] == "tab" and texts(p) == [S1, S2]


def test_plain_txt_one_per_line_with_commas():
    raw = f"Great service, thanks a lot for the quick help\nSlow delivery, again, and nobody called back\nOk\n{S1}\n"
    p = parse_upload(raw.encode(), "notes.txt")
    assert p["delimiter"].startswith("none") and p["total_rows"] == 4 and p["skipped"] == 1 and len(p["rows"]) == 3


def test_txt_with_heading_line():
    p = parse_upload(f"Feedback text\n{S1}\n{S2}\n".encode(), "x.txt")
    assert p["has_header"] and texts(p) == [S1, S2]


def test_encodings():
    cafe = "Caf\u00e9 service was terrible and very slow today"
    assert parse_upload(("text\n" + cafe + "\n").encode("utf-8-sig"), "a.csv")["rows"][0]["text"] == cafe
    assert parse_upload(("text\n" + cafe + "\n").encode("cp1252"), "a.csv")["rows"][0]["text"] == cafe
    assert parse_upload(("text\n" + cafe + "\n").encode("utf-16"), "a.csv")["rows"][0]["text"] == cafe


def test_multiline_quoted_cell():
    raw = f'id,message\n1,"first line\nsecond line of the same complaint"\n2,{S2}\n'
    p = parse_upload(raw.encode(), "x.csv")
    assert p["total_rows"] == 2 and "second line" in p["rows"][0]["text"]


def test_overrides():
    raw = f'a,b\nMonday,"{S1}"\nTuesday,"{S2}"\n'.encode()
    assert parse_upload(raw, "x.csv", text_column="0")["rows"][0]["text"] == "Monday"
    assert texts(parse_upload(raw, "x.csv", text_column="b")) == [S1, S2]
    assert texts(parse_upload(raw, "x.csv", text_column="1")) == [S1, S2]
    p = parse_upload(raw, "x.csv", one_per_line=True)
    assert p["delimiter"].startswith("none") and p["total_rows"] == 3
    with pytest.raises(ImportParseError):
        parse_upload(raw, "x.csv", text_column="nope")


def test_header_override():
    raw = f"{S1},email\n{S2},chat\n{S3},chat\n".encode()
    assert not parse_upload(raw, "x.csv", header="no")["has_header"]
    assert parse_upload(raw, "x.csv", header="yes")["total_rows"] == 2


def test_empty_and_short_rows():
    with pytest.raises(ImportParseError):
        parse_upload(b"  \n \n", "x.csv")
    p = parse_upload(f"text\nhi\n\n{S1}\n".encode(), "x.csv")
    assert p["skipped"] == 1 and len(p["rows"]) == 1


def test_txt_lines_with_exactly_one_comma_stay_sentences():
    raw = "Great service, thanks a lot\nSlow delivery, nobody called back\nWrong item, please fix this now\n"
    p = parse_upload(raw.encode(), "x.txt")
    assert p["delimiter"].startswith("none") and len(p["rows"]) == 3 and p["rows"][0]["text"].startswith("Great service, thanks")


def test_marketplace_export_picks_review_body_not_review_id():
    raw = ('marketplace,customer_id,review_id,product_id,star_rating,review_headline,review_body,review_date\n'
           'US,1234,R1,B001,5,Great!,"I love this blender, it works well and is easy to clean.",2025-01-03\n'
           'US,1235,R2,B002,1,Broke,"Stopped working after two days, very disappointed.",2025-01-04\n')
    p = parse_upload(raw.encode(), "reviews.csv")
    assert p["has_header"] and p["text_column_name"] == "review_body" and len(p["rows"]) == 2


def test_survey_export_with_question_headers():
    raw = ('Respondent,Q1 rating,Q2 - What could we improve?,Submitted\n'
           '1,3,"Faster support please, I waited a week for a reply",2026-03-01 10:22\n'
           '2,5,Nothing - all good here thanks,2026-03-02 09:10\n')
    p = parse_upload(raw.encode(), "survey.csv")
    assert p["has_header"] and p["text_column_name"] == "Q2 - What could we improve?" and len(p["rows"]) == 2


def test_headerless_two_column_file_keeps_the_first_row():
    raw = ("Delivery was late and the box was crushed,email\nSupport solved my issue within minutes,chat\n"
           "App keeps crashing on checkout page,chat\n")
    p = parse_upload(raw.encode(), "x.csv")
    assert not p["has_header"] and p["total_rows"] == 3 and p["rows"][0]["text"].startswith("Delivery was late")
    assert all(r["source"] == "" for r in p["rows"])  # no header names, so no source column is assumed
