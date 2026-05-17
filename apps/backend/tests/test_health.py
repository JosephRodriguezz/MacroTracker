from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app


class FakeSession:
    def execute(self, statement: object) -> None:
        return None


def override_get_db() -> FakeSession:
    return FakeSession()


def test_health_route_returns_ok() -> None:
    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
