from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.middleware import RateLimitMiddleware
from app.db.session import get_db
from app.main import app


class FakeSession:
    def execute(self, statement: object) -> None:
        return None


def override_get_db() -> FakeSession:
    return FakeSession()


def test_security_headers_are_added_to_api_responses() -> None:
    app.dependency_overrides[get_db] = override_get_db
    try:
        response = TestClient(app).get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "geolocation=()" in response.headers["permissions-policy"]


def test_rate_limiter_returns_429_after_limit() -> None:
    limited_app = FastAPI()
    limited_app.add_middleware(RateLimitMiddleware, requests=1, window_seconds=60)

    @limited_app.get("/limited")
    def limited_route() -> dict[str, str]:
        return {"status": "ok"}

    client = TestClient(limited_app)

    first_response = client.get("/limited")
    second_response = client.get("/limited")

    assert first_response.status_code == 200
    assert second_response.status_code == 429
    assert second_response.json() == {"detail": "Too many requests"}
    assert second_response.headers["retry-after"] == "60"


def test_unhandled_errors_return_safe_response() -> None:
    @app.get("/__test_unhandled_error")
    def unsafe_route() -> None:
        raise RuntimeError("sensitive stack details")

    response = TestClient(app, raise_server_exceptions=False).get("/__test_unhandled_error")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
