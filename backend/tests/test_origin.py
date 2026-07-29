from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from genblaze_core.models.manifest import Manifest
from genblaze_core.models.run import Run

from app.generation import (
    DeterministicImageGenerator,
    GeneratedMedia,
    MediaGenerationError,
)
from app.main import app
from app.origin import (
    GenerationRateLimitExceeded,
    OriginService,
    get_origin_service,
)
from app.prompting import PromptRefinement
from app.rules import RuleEngine
from app.storage import ObjectInfo, StoredObject


class MemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, StoredObject] = {}

    def head_object(self, key: str) -> ObjectInfo | None:
        stored = self.objects.get(key)
        return stored.info if stored else None

    def get_object(self, key: str) -> StoredObject | None:
        return self.objects.get(key)

    def put_object(
        self,
        key: str,
        body: bytes,
        *,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> ObjectInfo:
        info = ObjectInfo(
            key=key,
            size=len(body),
            content_type=content_type,
            etag=hashlib.md5(body, usedforsecurity=False).hexdigest(),
            metadata=metadata or {},
        )
        self.objects[key] = StoredObject(
            info=info,
            body=body,
            sha256=hashlib.sha256(body).hexdigest(),
        )
        return info

    def list_prefix(self, prefix: str) -> list[str]:
        return sorted(key for key in self.objects if key.startswith(prefix))


@pytest.fixture(autouse=True)
def disable_generation_auth_by_default(monkeypatch) -> None:
    monkeypatch.setenv("ORIGIN_REQUIRE_GENERATION_AUTH", "false")
    monkeypatch.setenv("ORIGIN_GENERATION_TOKEN", "")


def test_first_request_generates_and_second_request_hits_storage(caplog) -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), DeterministicImageGenerator())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)
    caplog.set_level(logging.INFO, logger="qavelys")

    try:
        first = client.get("/assets/demo/task5.png")
        second = client.get("/assets/demo/task5.png")
    finally:
        app.dependency_overrides.clear()

    assert first.status_code == 200
    assert first.headers["x-origin-cache"] == "MISS-GENERATED"
    assert first.headers["content-type"] == "image/png"
    assert first.headers["x-origin-run-id"].startswith("run_")
    assert second.status_code == 200
    assert second.headers["x-origin-cache"] == "HIT"
    assert second.headers["x-origin-run-id"] == first.headers["x-origin-run-id"]
    assert second.content == first.content
    assert first.headers["x-origin-receipt"].startswith("/api/runs/")
    assert second.headers["x-origin-receipt"] == first.headers["x-origin-receipt"]
    assert storage.objects["final/demo/task5.png"].info.metadata["origin-status"] == "final"
    assert "origin_generation_start" in caplog.text
    assert "origin_generation_complete" in caplog.text
    assert "origin_cache_hit" in caplog.text


def test_read_only_asset_lookup_never_generates_on_miss() -> None:
    storage = MemoryStorage()
    generator = BlockingGenerator()
    service = OriginService(storage, _rule_engine(), generator)
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        missing = client.get("/api/assets/demo/read-only.png")
        assert missing.status_code == 404
        assert generator.count == 0
        generator.release.set()
        generated = client.get("/assets/demo/read-only.png")
        stored = client.get("/api/assets/demo/read-only.png")
    finally:
        app.dependency_overrides.clear()

    assert generated.status_code == 200
    assert generator.count == 1
    assert stored.status_code == 200
    assert stored.headers["x-origin-cache"] == "HIT"
    assert stored.headers["x-origin-read-only"] == "true"
    assert generator.count == 1
    assert stored.content == generated.content


def test_concurrent_duplicate_requests_generate_only_once() -> None:
    storage = MemoryStorage()
    generator = BlockingGenerator()
    service = OriginService(storage, _rule_engine(), generator)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(service.resolve, "demo/concurrent.png")
        assert generator.started.wait(timeout=1)
        second = pool.submit(service.resolve, "demo/concurrent.png")
        time.sleep(0.05)
        generator.release.set()
        results = (first.result(timeout=2), second.result(timeout=2))

    assert generator.count == 1
    assert {result.cache_status for result in results} == {"MISS-GENERATED", "HIT"}
    assert results[0].run_id == results[1].run_id


def test_generation_rate_limit_returns_429_without_blocking_hits() -> None:
    storage = MemoryStorage()
    service = OriginService(
        storage,
        _rule_engine(),
        DeterministicImageGenerator(),
        max_generations_per_minute=1,
    )
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        first = client.get("/assets/demo/limited-a.png")
        hit = client.get("/assets/demo/limited-a.png")
        limited = client.get("/assets/demo/limited-b.png")
    finally:
        app.dependency_overrides.clear()

    assert first.status_code == 200
    assert hit.status_code == 200
    assert hit.headers["x-origin-cache"] == "HIT"
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "60"
    assert service._locks == {}


def test_client_hour_limit_isolated_by_client() -> None:
    service = OriginService(
        MemoryStorage(),
        _rule_engine(),
        DeterministicImageGenerator(),
        max_generations_per_minute=10,
        max_generations_per_client_per_hour=1,
        max_generations_per_day=10,
    )

    service.resolve("demo/client-a-first.png", client_id="client-a")
    with pytest.raises(GenerationRateLimitExceeded) as exc_info:
        service.resolve("demo/client-a-second.png", client_id="client-a")
    other_client = service.resolve(
        "demo/client-b-first.png",
        client_id="client-b",
    )

    assert exc_info.value.scope == "client_hour"
    assert 1 <= exc_info.value.retry_after <= 3_600
    assert other_client.cache_status == "MISS-GENERATED"


def test_global_daily_limit_applies_across_clients() -> None:
    service = OriginService(
        MemoryStorage(),
        _rule_engine(),
        DeterministicImageGenerator(),
        max_generations_per_minute=10,
        max_generations_per_client_per_hour=10,
        max_generations_per_day=2,
    )

    service.resolve("demo/daily-first.png", client_id="client-a")
    service.resolve("demo/daily-second.png", client_id="client-b")
    with pytest.raises(GenerationRateLimitExceeded) as exc_info:
        service.resolve("demo/daily-third.png", client_id="client-c")

    assert exc_info.value.scope == "global_day"
    assert 1 <= exc_info.value.retry_after <= 86_400


def test_generation_auth_blocks_unauthorized_writes_but_keeps_reads_public(
    monkeypatch,
) -> None:
    monkeypatch.setenv("ORIGIN_REQUIRE_GENERATION_AUTH", "true")
    monkeypatch.setenv("ORIGIN_GENERATION_TOKEN", "test-generation-access")
    storage = MemoryStorage()
    service = OriginService(
        storage,
        _rule_engine(),
        DeterministicImageGenerator(),
    )
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        missing = client.get("/assets/demo/protected.png")
        invalid = client.get(
            "/assets/demo/protected.png",
            headers={"Authorization": "Bearer wrong-code"},
        )
        unauthorized_wrote_object = "final/demo/protected.png" in storage.objects
        allowed = client.get(
            "/assets/demo/protected.png",
            headers={"Authorization": "Bearer test-generation-access"},
        )
        public_read = client.get("/api/assets/demo/protected.png")
        health = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"
    assert invalid.status_code == 403
    assert unauthorized_wrote_object is False
    assert "final/demo/protected.png" in storage.objects
    assert allowed.status_code == 200
    assert allowed.headers["x-origin-cache"] == "MISS-GENERATED"
    assert public_read.status_code == 200
    assert public_read.headers["x-origin-read-only"] == "true"
    assert health.json()["origin"]["generation_auth_required"] is True
    assert health.json()["origin"]["generation_auth_configured"] is True
    assert "test-generation-access" not in health.text


def test_required_generation_auth_fails_closed_without_token(monkeypatch) -> None:
    monkeypatch.setenv("ORIGIN_REQUIRE_GENERATION_AUTH", "true")
    monkeypatch.setenv("ORIGIN_GENERATION_TOKEN", "")
    service = OriginService(
        MemoryStorage(),
        _rule_engine(),
        DeterministicImageGenerator(),
    )
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        response = client.get("/assets/demo/unconfigured-auth.png")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]


def test_trusted_proxy_client_ip_drives_per_client_quota(monkeypatch) -> None:
    monkeypatch.setenv("ORIGIN_REQUIRE_GENERATION_AUTH", "true")
    monkeypatch.setenv("ORIGIN_GENERATION_TOKEN", "test-generation-access")
    monkeypatch.setenv(
        "ORIGIN_TRUSTED_CLIENT_IP_HEADER",
        "X-Qavelys-Client-IP",
    )
    service = OriginService(
        MemoryStorage(),
        _rule_engine(),
        DeterministicImageGenerator(),
        max_generations_per_minute=10,
        max_generations_per_client_per_hour=1,
        max_generations_per_day=10,
    )
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)
    auth = {"Authorization": "Bearer test-generation-access"}

    try:
        first = client.get(
            "/assets/demo/proxy-first.png",
            headers={**auth, "X-Qavelys-Client-IP": "203.0.113.10"},
        )
        limited = client.get(
            "/assets/demo/proxy-second.png",
            headers={**auth, "X-Qavelys-Client-IP": "203.0.113.10"},
        )
        other_client = client.get(
            "/assets/demo/proxy-third.png",
            headers={**auth, "X-Qavelys-Client-IP": "203.0.113.11"},
        )
    finally:
        app.dependency_overrides.clear()

    assert first.status_code == 200
    assert limited.status_code == 429
    assert limited.headers["x-origin-rate-limit-scope"] == "client_hour"
    assert other_client.status_code == 200


def test_bad_key_returns_400() -> None:
    service = OriginService(
        MemoryStorage(),
        _rule_engine(),
        DeterministicImageGenerator(),
    )
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        response = client.get("/assets/private/asset.png")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400


def test_missing_rule_returns_404() -> None:
    service = OriginService(
        MemoryStorage(),
        _rule_engine(),
        DeterministicImageGenerator(),
    )
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        response = client.get("/assets/demo/asset.jpg")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404


def test_existing_object_is_served_after_generation_rule_changes() -> None:
    storage = MemoryStorage()
    body = b"previously generated jpeg"
    storage.put_object(
        "final/demo/legacy.jpg",
        body,
        content_type="image/jpeg",
        metadata={"run-id": "run_existing"},
    )
    service = OriginService(storage, _rule_engine(), DeterministicImageGenerator())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        response = client.get("/assets/demo/legacy.jpg")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["x-origin-cache"] == "HIT"
    assert response.headers["content-type"] == "image/jpeg"
    assert response.content == body


def test_provider_failure_writes_secret_safe_error_receipt() -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), FailingGenerator())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        response = client.get("/assets/demo/failure.png")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.headers["x-origin-run-id"] == "run_failed_test"
    assert response.headers["x-origin-receipt"] == "/api/runs/run_failed_test"
    receipt = storage.objects["receipts/errors/run_failed_test.json"]
    assert receipt.info.content_type == "application/json"
    assert receipt.info.metadata["receipt-sha256"] == receipt.sha256
    assert b"provider_failure" in receipt.body
    assert b"secret-provider-message" not in receipt.body
    assert service.get_run("run_failed_test")["status"] == "failed"
    verification = service.verify_run("run_failed_test")
    assert verification["verified"] is True
    assert verification["checks"]["failure_status"] is True


def test_genblaze_evidence_is_stored_on_promoted_asset() -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), StaticGenblazeGenerator())

    result = service.resolve("demo/evidence.png")

    metadata = storage.objects["final/demo/evidence.png"].info.metadata
    assert result.provider == "nvidia-image"
    assert result.model == "black-forest-labs/flux.2-klein-4b"
    assert result.manifest_key == "genblaze/runs/origin/manifest.json"
    assert metadata["genblaze-provider"] == "nvidia-image"
    assert metadata["genblaze-model"] == "black-forest-labs/flux.2-klein-4b"
    assert metadata["genblaze-manifest-key"] == "genblaze/runs/origin/manifest.json"
    assert metadata["genblaze-manifest-sha256"] == "a" * 64
    assert metadata["quality-winner-candidate-id"] == "candidate_2"
    assert metadata["quality-reject-count"] == "1"
    assert metadata["receipt-key"] == "receipts/run_genblaze_test.json"
    assert len(metadata["receipt-sha256"]) == 64
    assert metadata["prompt-provider"] == "groq"
    assert metadata["prompt-refinement-status"] == "refined"
    receipt = storage.objects["receipts/run_genblaze_test.json"]
    receipt_payload = json.loads(receipt.body)
    assert receipt_payload["prompt_refinement"]["generation_prompt"] == (
        "Refined production image prompt"
    )
    assert len(receipt_payload["b2"]["sources"]) == 2
    assert "sources/run_genblaze_test/input.json" in storage.objects
    assert "sources/run_genblaze_test/rule.json" in storage.objects


def test_run_receipt_verifies_then_detects_tampered_final_object() -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), DeterministicImageGenerator())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        generated = client.get("/assets/demo/verify.png")
        run_id = generated.headers["x-origin-run-id"]
        receipt = client.get(f"/api/runs/{run_id}")
        verified = client.get(f"/api/verify/{run_id}")

        source_key = receipt.json()["b2"]["sources"][0]["key"]
        original_source = storage.objects[source_key]
        storage.put_object(
            source_key,
            b"tampered-source",
            content_type=original_source.info.content_type,
            metadata=original_source.info.metadata,
        )
        source_tampered = client.get(f"/api/verify/{run_id}")
        storage.put_object(
            source_key,
            original_source.body,
            content_type=original_source.info.content_type,
            metadata=original_source.info.metadata,
        )

        final_key = "final/demo/verify.png"
        original = storage.objects[final_key]
        storage.put_object(
            final_key,
            b"tampered-image",
            content_type=original.info.content_type,
            metadata=original.info.metadata,
        )
        tampered = client.get(f"/api/verify/{run_id}")
    finally:
        app.dependency_overrides.clear()

    assert receipt.status_code == 200
    assert receipt.json()["schema_version"] == "1.0"
    assert receipt.json()["rule"]["prompt"] == "Create demo/verify.png"
    assert receipt.json()["b2"]["final_key"] == "final/demo/verify.png"
    assert receipt.json()["hashes"]["asset_sha256"] == generated.headers[
        "x-origin-asset-sha256"
    ]
    assert verified.status_code == 200
    assert verified.json()["verified"] is True
    assert source_tampered.json()["verified"] is False
    assert source_tampered.json()["checks"]["sources"] is False
    assert tampered.status_code == 200
    assert tampered.json()["verified"] is False
    assert tampered.json()["checks"]["final_hash"] is False


def test_verification_detects_tampered_receipt() -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), DeterministicImageGenerator())
    result = service.resolve("demo/receipt-tamper.png")
    receipt_key = f"receipts/{result.run_id}.json"
    original = storage.objects[receipt_key]
    payload = json.loads(original.body)
    payload["status"] = "tampered"

    storage.put_object(
        receipt_key,
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(),
        content_type=original.info.content_type,
        metadata=original.info.metadata,
    )

    verification = service.verify_run(result.run_id)

    assert verification["verified"] is False
    assert verification["checks"]["receipt_hash"] is False


def test_run_history_lists_success_and_failure_receipts() -> None:
    storage = MemoryStorage()
    success_service = OriginService(
        storage,
        _rule_engine(),
        DeterministicImageGenerator(),
    )
    success = success_service.resolve("demo/history-success.png")
    failure_service = OriginService(storage, _rule_engine(), FailingGenerator())
    try:
        failure_service.resolve("demo/history-failure.png")
    except MediaGenerationError:
        pass

    history = success_service.list_runs(limit=10)
    app.dependency_overrides[get_origin_service] = lambda: success_service
    client = TestClient(app)
    try:
        endpoint = client.get("/api/runs?limit=1")
        invalid_limit = client.get("/api/runs?limit=0")
    finally:
        app.dependency_overrides.clear()

    assert history["count"] == 2
    by_id = {item["run_id"]: item for item in history["runs"]}
    assert by_id[success.run_id]["status"] == "completed"
    assert by_id["run_failed_test"]["status"] == "failed"
    assert all(len(item["receipt_sha256"]) == 64 for item in history["runs"])
    assert endpoint.status_code == 200
    assert endpoint.json()["count"] == 1
    assert invalid_limit.status_code == 422


def test_verification_detects_tampered_manifest_and_reject() -> None:
    storage = MemoryStorage()
    run_id = "run_manifest_tamper_test"
    manifest_key = "genblaze/runs/origin/manifest.json"
    reject_key = f"rejects/{run_id}/candidate_1.png"
    manifest = Manifest.from_run(Run(run_id=run_id))
    manifest_body = manifest.to_canonical_json().encode()
    storage.put_object(
        manifest_key,
        manifest_body,
        content_type="application/json",
    )
    storage.put_object(
        reject_key,
        b"rejected-image-bytes",
        content_type="image/png",
    )
    generator = StaticGenblazeGenerator(
        run_id=run_id,
        manifest_sha256=manifest.canonical_hash,
        reject_key=reject_key,
    )
    service = OriginService(storage, _rule_engine(), generator)
    service.resolve("demo/manifest-tamper.png")
    assert service.verify_run(run_id)["verified"] is True

    original_manifest = storage.objects[manifest_key]
    storage.put_object(
        manifest_key,
        b"{}",
        content_type=original_manifest.info.content_type,
        metadata=original_manifest.info.metadata,
    )
    manifest_tampered = service.verify_run(run_id)
    storage.put_object(
        manifest_key,
        original_manifest.body,
        content_type=original_manifest.info.content_type,
        metadata=original_manifest.info.metadata,
    )

    original_reject = storage.objects[reject_key]
    storage.put_object(
        reject_key,
        b"tampered-reject",
        content_type=original_reject.info.content_type,
        metadata=original_reject.info.metadata,
    )
    reject_tampered = service.verify_run(run_id)

    assert manifest_tampered["verified"] is False
    assert manifest_tampered["checks"]["manifest"] is False
    assert reject_tampered["verified"] is False
    assert reject_tampered["checks"]["rejects"] is False


def test_report_page_renders_verified_run_evidence() -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), DeterministicImageGenerator())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        generated = client.get("/assets/demo/report.png")
        run_id = generated.headers["x-origin-run-id"]
        page = client.get(f"/reports/{run_id}")
        legacy = client.get(f"/judge/{run_id}", follow_redirects=False)
    finally:
        app.dependency_overrides.clear()

    assert page.status_code == 200
    assert "VERIFIED" in page.text
    assert "final/demo/report.png" in page.text
    assert f"/api/assets/demo/report.png" in page.text
    assert run_id in page.text
    assert "Copy curl" in page.text
    assert legacy.status_code == 308
    assert legacy.headers["location"] == f"/reports/{run_id}"


class FailingGenerator:
    def generate(self, rule_match: object) -> object:
        raise MediaGenerationError(
            "secret-provider-message",
            run_id="run_failed_test",
            provider="nvidia-image",
            model="black-forest-labs/flux.2-klein-4b",
            error_type="provider_failure",
        )


class BlockingGenerator:
    def __init__(self) -> None:
        self.count = 0
        self.started = threading.Event()
        self.release = threading.Event()
        self._fixture = DeterministicImageGenerator()

    def generate(self, rule_match: object) -> GeneratedMedia:
        self.count += 1
        self.started.set()
        assert self.release.wait(timeout=1)
        return self._fixture.generate(rule_match)


class StaticGenblazeGenerator:
    def __init__(
        self,
        *,
        run_id: str = "run_genblaze_test",
        manifest_sha256: str = "a" * 64,
        reject_key: str = "rejects/run_genblaze_test/candidate_1.png",
    ) -> None:
        self.run_id = run_id
        self.manifest_sha256 = manifest_sha256
        self.reject_key = reject_key

    def generate(self, rule_match: object) -> GeneratedMedia:
        return GeneratedMedia(
            body=b"generated-image-bytes",
            content_type="image/png",
            run_id=self.run_id,
            provider="nvidia-image",
            model="black-forest-labs/flux.2-klein-4b",
            manifest_key="genblaze/runs/origin/manifest.json",
            manifest_sha256=self.manifest_sha256,
            winner_candidate_id="candidate_2",
            reject_keys=(self.reject_key,),
            prompt_refinement=PromptRefinement(
                original_prompt="Create demo/evidence.png",
                generation_prompt="Refined production image prompt",
                status="refined",
                provider="groq",
                model="test-groq-model",
                request_id="groq-request-test",
                prompt_tokens=20,
                completion_tokens=8,
            ),
        )


def _rule_engine() -> RuleEngine:
    return RuleEngine.from_dict(
        {
            "rules": [
                {
                    "id": "demo",
                    "match": "demo/*.png",
                    "media_type": "image/png",
                    "prompt_template": "Create {key}",
                    "providers": ["nvidia"],
                    "candidate_count": 2,
                    "quality": {
                        "min_width": 320,
                        "min_height": 180,
                        "max_bytes": 1_000_000,
                        "required_format": "png",
                    },
                }
            ]
        },
        allowed_prefixes=("demo/",),
    )
