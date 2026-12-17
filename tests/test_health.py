from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Blushby API"
    assert data["version"] == "0.1.0"


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_db_health_not_configured() -> None:
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"database": "not_configured"}


def test_cors_allows_local_web() -> None:
    for origin in ("http://localhost:5173", "https://blushby.netlify.app"):
        response = client.options(
            "/api/v1/auth/login",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
            },
        )
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == origin
