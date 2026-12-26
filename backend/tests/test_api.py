"""End-to-end smoke tests: auth -> feedback -> NLP -> ticket -> dashboards (in-memory SQLite)."""
from tests.conftest import register

NEGATIVE = "Payment failed three times but money was deducted from my account."
POSITIVE = "Excellent service, the support agent was very helpful and patient."


def test_health(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200 and res.get_json()["status"] == "ok"


def test_auth_flow(client):
    headers, user = register(client)
    me = client.get("/api/v1/auth/me", headers=headers).get_json()["data"]["user"]
    assert me["email"] == user["email"] and me["role"] == "customer"
    bad = client.post("/api/v1/auth/login", json={"email": user["email"], "password": "wrong-password"})
    assert bad.status_code == 401


def test_admin_cannot_self_register(client):
    res = client.post("/api/v1/auth/register", json={"email": "root@test.cx", "password": "Passw0rd!", "role": "admin"})
    assert res.status_code == 403


def test_protected_routes_need_token(client):
    assert client.get("/api/v1/dashboard/customer").status_code == 401


def test_negative_feedback_creates_ticket(client):
    agent_headers, _ = register(client, role="agent", prefix="agent")
    customer_headers, _ = register(client)

    res = client.post("/api/v1/feedback/ingest", json={"text": NEGATIVE}, headers=customer_headers)
    assert res.status_code == 201, res.get_json()
    feedback = res.get_json()["data"]["feedback"]
    assert feedback["sentiment_label"] == "NEGATIVE"
    assert feedback["ticket"] is not None
    assert feedback["root_cause_result"]["department"] == "Payments"

    # The agent registered first, so the ticket is routed to them
    tickets = client.get("/api/v1/tickets/", headers=agent_headers).get_json()["data"]
    assert any(t["id"] == feedback["ticket"]["id"] for t in tickets)

    # The agent can resolve it
    ticket_id = feedback["ticket"]["id"]
    patched = client.patch(f"/api/v1/tickets/{ticket_id}", json={"status": "resolved", "resolution": "Refunded"}, headers=agent_headers)
    assert patched.status_code == 200
    assert patched.get_json()["data"]["ticket"]["status"] == "resolved"


def test_positive_feedback_opens_no_ticket(client):
    headers, _ = register(client)
    res = client.post("/api/v1/feedback/ingest", json={"text": POSITIVE}, headers=headers)
    data = res.get_json()["data"]["feedback"]
    assert data["sentiment_label"] == "POSITIVE" and data["ticket"] is None


def test_customer_sees_only_own_feedback_and_tickets(client):
    a_headers, _ = register(client)
    b_headers, _ = register(client)
    client.post("/api/v1/feedback/ingest", json={"text": NEGATIVE}, headers=a_headers)
    assert client.get("/api/v1/feedback/", headers=b_headers).get_json()["data"] == []
    assert client.get("/api/v1/tickets/", headers=b_headers).get_json()["data"] == []
    dash = client.get("/api/v1/dashboard/customer", headers=a_headers).get_json()["data"]
    assert dash["open_tickets"] == 1


def test_role_gates(client):
    customer_headers, _ = register(client)
    assert client.get("/api/v1/dashboard/executive", headers=customer_headers).status_code == 403
    assert client.get("/api/v1/dashboard/agent", headers=customer_headers).status_code == 403


def test_executive_dashboard_and_churn(client):
    customer_headers, _ = register(client)
    for _ in range(3):
        client.post("/api/v1/feedback/ingest", json={"text": NEGATIVE}, headers=customer_headers)
    exec_headers, _ = register(client, role="executive", prefix="exec")
    data = client.get("/api/v1/dashboard/executive", headers=exec_headers).get_json()["data"]
    assert data["churn_risk_count"] >= 1
    assert data["high_churn_risk_users"][0]["top_reasons"]


def test_on_demand_sentiment_and_rag(client):
    headers, _ = register(client)
    res = client.post("/api/v1/sentiment/analyze", json={"text": NEGATIVE}, headers=headers)
    assert res.get_json()["data"]["result"]["sentiment_label"] == "NEGATIVE"
    agent_headers, _ = register(client, role="agent", prefix="copilot")
    rag = client.post("/api/v1/rag/resolve", json={"text": NEGATIVE}, headers=agent_headers).get_json()["data"]["resolution"]
    assert "reversal" in rag["resolution"].lower()
    # internal knowledge is not available to customers
    assert client.post("/api/v1/rag/resolve", json={"text": NEGATIVE}, headers=headers).status_code == 403
