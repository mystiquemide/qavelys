from __future__ import annotations

import hashlib

from fastapi.testclient import TestClient

from app.main import app
from app.origin import OriginService, get_origin_service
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
    service = OriginService(storage, _rule_engine())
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
    assert storage.objects["final/demo/task5.png"].info.metadata["origin-status"] == "final"


def test_bad_key_returns_400() -> None:
    service = OriginService(MemoryStorage(), _rule_engine())
    app.dependency_overrides[get_origin_service] = lambda: service
    client = TestClient(app)

    try:
        response = client.get("/assets/private/asset.png")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400


def test_missing_rule_returns_404() -> None:
    service = OriginService(MemoryStorage(), _rule_engine())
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
    service = OriginService(storage, _rule_engine())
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


def _rule_engine() -> RuleEngine:
    return RuleEngine.from_dict(
        {
            "rules": [
                {
                    "id": "demo",
                    "match": "demo/*.png",
                    "media_type": "image/png",
                    "prompt_template": "Create {key}",
                    "providers": ["gmi"],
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
