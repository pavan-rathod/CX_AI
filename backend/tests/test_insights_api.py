"""API tests for Insights Studio (in-memory SQLite): upload -> preview -> analyse -> dashboard -> items -> export -> delete."""
import io

from tests.conftest import register

CSV = (
    "Date,Customer ID,Region,Feedback,Rating\n"
    "2026-03-01,C1,East,No signal at home and the network keeps dropping. I will switch to another provider.,1\n"
    "2026-03-02,C2,West,Great coverage and very fast internet. Highly recommend.,5\n"
    "2026-03-03,C3,East,Hidden charges on my postpaid bill again. Nobody explained.,2\n"
    "2026-03-04,C4,West,I want to know my plan validity,3\n"
)


def upload(client, headers, path, **fields):
    data = {"file": (io.BytesIO(CSV.encode()), "feedback.csv"), **fields}
    return client.post(f"/api/v1/insights/{path}", data=data, headers=headers, content_type="multipart/form-data")


def test_insights_requires_leadership_role(client):
    customer, _ = register(client)
    assert upload(client, customer, "preview").status_code == 403
    assert client.get("/api/v1/insights/", headers=customer).status_code == 403


def test_full_insights_flow(client):
    manager, _ = register(client, role="manager", prefix="mgr")

    preview = upload(client, manager, "preview").get_json()["data"]["preview"]
    assert preview["total_rows"] == 4 and preview["columns"][preview["text_column"]]["name"] == "Feedback"
    assert preview["industry"]["key"] == "telecom" and preview["date_column"] is not None

    created = upload(client, manager, "analyze", name="March feedback", industry="auto")
    assert created.status_code == 201, created.get_json()
    run = created.get_json()["data"]["run"]
    assert run["name"] == "March feedback" and run["row_count"] == 4

    listing = client.get("/api/v1/insights/", headers=manager).get_json()["data"]["runs"]
    assert any(r["id"] == run["id"] for r in listing)

    detail = client.get(f"/api/v1/insights/{run['id']}", headers=manager).get_json()["data"]["run"]
    summary = detail["summary"]
    assert summary["kpis"]["total"] == 4 and summary["issues"] and summary["executive_summary"]["headline"]

    negatives = client.get(f"/api/v1/insights/{run['id']}/items?sentiment=NEGATIVE", headers=manager).get_json()
    assert negatives["meta"]["total"] == 2 and all(i["sentiment_label"] == "NEGATIVE" for i in negatives["data"])
    churn = client.get(f"/api/v1/insights/{run['id']}/items?churn=true", headers=manager).get_json()
    assert churn["meta"]["total"] == 1

    export = client.get(f"/api/v1/insights/{run['id']}/export", headers=manager)
    assert export.status_code == 200 and export.mimetype == "text/csv" and b"sentiment" in export.data

    assert client.delete(f"/api/v1/insights/{run['id']}", headers=manager).status_code == 200
    assert client.get(f"/api/v1/insights/{run['id']}", headers=manager).status_code == 404


def test_bad_uploads_are_rejected_politely(client):
    manager, _ = register(client, role="manager", prefix="mgr")
    res = client.post("/api/v1/insights/preview", data={"file": (io.BytesIO(b"%PDF"), "doc.pdf")}, headers=manager, content_type="multipart/form-data")
    assert res.status_code == 400 and "Supported files" in res.get_json()["message"]
    assert client.post("/api/v1/insights/preview", headers=manager).status_code == 400
