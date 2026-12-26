import uuid

import pytest

from app import create_app


@pytest.fixture(scope="session")
def app():
    return create_app("testing")


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, role="customer", prefix="user"):
    """Register a fresh user and return (auth headers, user dict)."""
    email = f"{prefix}-{uuid.uuid4().hex[:8]}@test.cx"
    res = client.post("/api/v1/auth/register", json={
        "email": email, "password": "Passw0rd!", "full_name": "Test User", "role": role,
    })
    assert res.status_code == 201, res.get_json()
    data = res.get_json()["data"]
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]
