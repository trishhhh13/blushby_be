from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_auth_ui_renders() -> None:
    response = client.get("/ui")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Blushby" in response.text
    assert "/api/v1/auth/login" in response.text
    assert "/api/v1/auth/signup" in response.text

