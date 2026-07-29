from fastapi.testclient import TestClient

from app.main import app


def test_health_is_secret_safe_and_reports_dependencies() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "generative-s3-origin"
    assert "application_key" not in str(payload).lower().replace("application_key_present", "")
    assert "api_key" not in str(payload).lower().replace("api_key_present", "")
    assert "b2" in payload
    assert "genblaze" in payload
    assert "groq" in payload
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
