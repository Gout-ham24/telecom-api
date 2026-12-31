from fastapi.testclient import TestClient

from app import protect
from app.main import app


@app.get("/boom-for-test", include_in_schema=False)
def boom():
    raise RuntimeError("secret detail")


def test_errors_are_hidden():
    with TestClient(app) as client:
        response = client.get("/boom-for-test")
    assert response.status_code == 500
    assert "secret" not in response.text


def test_security_headers():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Request-ID"]


def test_bad_input_is_not_sent_back():
    with TestClient(app) as client:
        response = client.post("/auth/login", json={"email": "bad", "password": "hunter2"})
    assert response.status_code == 422
    assert "hunter2" not in response.text


def test_huge_number_is_handled():
    with TestClient(app) as client:
        assert client.get("/plans/99999999999999999999").status_code == 422


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(protect, "RATE_LIMIT", 0)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 429