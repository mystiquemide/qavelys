import app.main as main_module
from fastapi.testclient import TestClient

from app.main import app


def test_health_is_secret_safe_and_reports_dependencies() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "qavelys"
    assert "application_key" not in str(payload).lower().replace("application_key_present", "")
    assert "api_key" not in str(payload).lower().replace("api_key_present", "")
    assert "b2" in payload
    assert "genblaze" in payload
    assert "groq" in payload
    assert "endpoint" not in payload["b2"]
    assert "bucket" not in payload["b2"]
    assert "model" not in payload["groq"]
    assert "public_base_url" not in payload["origin"]
    assert "rules_path" not in payload["origin"]
    assert "allowed_prefixes" not in payload["origin"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert (
        response.headers["strict-transport-security"]
        == "max-age=31536000; includeSubDomains"
    )


def test_production_spa_serves_deep_links_and_injects_public_origin(
    tmp_path,
    monkeypatch,
) -> None:
    dist = tmp_path / "dist"
    static = dist / "static"
    static.mkdir(parents=True)
    (dist / "index.html").write_text(
        '<meta property="og:url" content="__QAVELYS_ORIGIN__/">',
        encoding="utf-8",
    )
    (static / "app.js").write_text("console.log('qavelys')", encoding="utf-8")
    monkeypatch.setattr(main_module, "FRONTEND_DIST", dist)
    client = TestClient(app, base_url="https://qavelys.example")

    studio = client.get("/studio")
    run = client.get("/runs/example-run")
    docs = client.get("/docs/architecture")
    api_docs = client.get("/api/docs")
    asset = client.get("/static/app.js")
    unknown_api = client.get("/api/not-a-route")

    assert studio.status_code == 200
    assert "https://qavelys.example/" in studio.text
    assert "__QAVELYS_ORIGIN__" not in studio.text
    assert run.status_code == 200
    assert docs.status_code == 200
    assert "https://qavelys.example/" in docs.text
    assert api_docs.status_code == 200
    assert "swagger-ui" in api_docs.text
    assert asset.status_code == 200
    assert "qavelys" in asset.text
    assert unknown_api.status_code == 404
