from __future__ import annotations

import hashlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.generation import (
    DeterministicImageGenerator,
    GeneratedMedia,
    MediaGenerationError,
)
from app.main import app
from app.origin import OriginService, get_origin_service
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


def test_first_request_generates_and_second_request_hits_storage() -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), DeterministicImageGenerator())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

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
    receipt = storage.objects["receipts/errors/run_failed_test.json"]
    assert receipt.info.content_type == "application/json"
    assert b"provider_failure" in receipt.body
    assert b"secret-provider-message" not in receipt.body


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


def test_judge_page_renders_verified_run_evidence() -> None:
    storage = MemoryStorage()
    service = OriginService(storage, _rule_engine(), DeterministicImageGenerator())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        generated = client.get("/assets/demo/judge.png")
        run_id = generated.headers["x-origin-run-id"]
        page = client.get(f"/judge/{run_id}")
    finally:
        app.dependency_overrides.clear()

    assert page.status_code == 200
    assert "VERIFIED" in page.text
    assert "final/demo/judge.png" in page.text
    assert run_id in page.text
    assert "Copy curl" in page.text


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
    def generate(self, rule_match: object) -> GeneratedMedia:
        return GeneratedMedia(
            body=b"generated-image-bytes",
            content_type="image/png",
            run_id="run_genblaze_test",
            provider="nvidia-image",
            model="black-forest-labs/flux.2-klein-4b",
            manifest_key="genblaze/runs/origin/manifest.json",
            manifest_sha256="a" * 64,
            winner_candidate_id="candidate_2",
            reject_keys=("rejects/run_genblaze_test/candidate_1.png",),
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
