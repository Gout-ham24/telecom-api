import os
import tempfile

# Tests use their own empty database, never your local data.
# This must be set before the app is imported.
folder = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{folder}/test.db"

import pytest
from fastapi.testclient import TestClient

from app import protect
from app.controllers import auth
from app.database import Base, SessionLocal, engine
from app.main import app
from app.repositories import users

PASSWORD = "password123"


@pytest.fixture
def client():
    # Every test starts with a clean database and clean limits.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    auth.tries.clear()
    protect.counts.clear()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def login(client):
    def make(email, role="user"):
        body = {"email": email, "password": PASSWORD}
        client.post("/auth/register", json=body)
        with SessionLocal() as db:
            users.find_by_email(db, email).role = role
            db.commit()
        token = client.post("/auth/login", json=body).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return make


@pytest.fixture
def shop(client, login):
    # An admin, a user with one number, and one plan.
    admin = login("admin@example.com", "admin")
    user = login("user@example.com")
    client.post("/circles", json={"name": "Kerala"}, headers=admin)
    plan = {"circle_id": 1, "name": "Kerala 199", "price": 199,
            "data_mb": 1536, "validity_days": 28}
    client.post("/plans", json=plan, headers=admin)
    number = {"phone": "0000000001", "circle_id": 1, "user_id": 2}
    client.post("/subscribers", json=number, headers=admin)
    return {"admin": admin, "user": user, "plan": plan, "number": number}