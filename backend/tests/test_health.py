from sqlalchemy.exc import OperationalError

from app.database import get_db
from app.main import app


class UnreachableDatabase:
    def execute(self, *args, **kwargs):
        raise OperationalError("SELECT 1", {}, ConnectionRefusedError("connection refused"))


def test_health_returns_ok_when_database_answers(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_503_when_database_fails(client):
    app.dependency_overrides[get_db] = lambda: UnreachableDatabase()

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
