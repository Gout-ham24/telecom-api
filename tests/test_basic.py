from fastapi.testclient import TestClient

from app.database import Base
from app.main import app


def test_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_all_tables_exist():
    assert len(Base.metadata.tables) == 9