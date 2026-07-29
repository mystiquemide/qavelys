from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from app.config import PROJECT_ROOT, get_settings
from app.generation import (
    GeneratedMedia,
    GenblazeImageGenerator,
    MediaGenerationError,
    MediaGenerator,
)
from app.rules import RuleEngine, RuleMatch, normalize_asset_key
from app.storage import B2StorageClient, ObjectInfo, StoredObject


class NoMatchingRule(LookupError):
    pass


class StorageAdapter(Protocol):
    def head_object(self, key: str) -> ObjectInfo | None: ...

    def get_object(self, key: str) -> StoredObject | None: ...

    def put_object(
        self,
        key: str,
        body: bytes,
        *,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> ObjectInfo: ...


@dataclass(frozen=True)
class OriginResult:
    key: str
    body: bytes
    content_type: str
    cache_status: str
    run_id: str
    asset_sha256: str
    provider: str
    model: str
    manifest_key: str
    winner_candidate_id: str
    reject_count: int


class OriginService:
    def __init__(
        self,
        storage: StorageAdapter,
        rules: RuleEngine,
        generator: MediaGenerator,
    ) -> None:
        self.storage = storage
        self.rules = rules
        self.generator = generator
        self._locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()

    def resolve(self, raw_key: str) -> OriginResult:
        key = normalize_asset_key(
            raw_key,
            allowed_prefixes=self.rules.allowed_prefixes,
        )
        final_key = f"final/{key}"
        existing = self._load_existing(final_key, key)
        if existing is not None:
            return existing

        rule_match = self.rules.match(key)
        if rule_match is None:
            raise NoMatchingRule(f"No generation rule matches asset key {key!r}")

        with self._key_lock(key):
            existing = self._load_existing(final_key, key)
            if existing is not None:
                return existing
            return self._generate_fixture(final_key, rule_match)

    def _load_existing(
        self,
        final_key: str,
        key: str,
    ) -> OriginResult | None:
        if self.storage.head_object(final_key) is None:
            return None
        stored = self.storage.get_object(final_key)
        if stored is None:
            return None
        return OriginResult(
            key=key,
            body=stored.body,
            content_type=stored.info.content_type,
            cache_status="HIT",
            run_id=stored.info.metadata.get("run-id", ""),
            asset_sha256=stored.sha256,
            provider=stored.info.metadata.get("genblaze-provider", ""),
            model=stored.info.metadata.get("genblaze-model", ""),
            manifest_key=stored.info.metadata.get("genblaze-manifest-key", ""),
            winner_candidate_id=stored.info.metadata.get(
                "quality-winner-candidate-id",
                "",
            ),
            reject_count=int(stored.info.metadata.get("quality-reject-count", "0")),
        )

    def _generate_fixture(
        self,
        final_key: str,
        rule_match: RuleMatch,
    ) -> OriginResult:
        try:
            generated = self.generator.generate(rule_match)
        except MediaGenerationError as exc:
            self._write_error_receipt(rule_match, exc)
            raise

        asset_sha256 = hashlib.sha256(generated.body).hexdigest()
        metadata = {
            "run-id": generated.run_id,
            "asset-key": rule_match.key,
            "asset-sha256": asset_sha256,
            "rule-sha256": rule_match.rule_sha256,
            "origin-status": "final",
            "generator": generated.provider,
            "genblaze-provider": generated.provider,
            "genblaze-model": generated.model,
        }
        if generated.manifest_key:
            metadata["genblaze-manifest-key"] = generated.manifest_key
        if generated.manifest_sha256:
            metadata["genblaze-manifest-sha256"] = generated.manifest_sha256
        if generated.winner_candidate_id:
            metadata["quality-winner-candidate-id"] = generated.winner_candidate_id
            metadata["quality-reject-count"] = str(len(generated.reject_keys))
            metadata["quality-status"] = "passed"
        self.storage.put_object(
            final_key,
            generated.body,
            content_type=generated.content_type,
            metadata=metadata,
        )
        return OriginResult(
            key=rule_match.key,
            body=generated.body,
            content_type=generated.content_type,
            cache_status="MISS-GENERATED",
            run_id=generated.run_id,
            asset_sha256=asset_sha256,
            provider=generated.provider,
            model=generated.model,
            manifest_key=generated.manifest_key,
            winner_candidate_id=generated.winner_candidate_id,
            reject_count=len(generated.reject_keys),
        )

    def _write_error_receipt(
        self,
        rule_match: RuleMatch,
        error: MediaGenerationError,
    ) -> None:
        receipt = {
            "run_id": error.run_id,
            "asset_key": rule_match.key,
            "status": "failed",
            "failed_at": datetime.now(UTC).isoformat(),
            "rule": {
                "id": rule_match.rule.id,
                "sha256": rule_match.rule_sha256,
            },
            "genblaze": {
                "provider": error.provider,
                "model": error.model,
                "error_type": error.error_type,
            },
        }
        body = json.dumps(
            receipt,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        self.storage.put_object(
            f"receipts/errors/{error.run_id}.json",
            body,
            content_type="application/json",
            metadata={
                "run-id": error.run_id,
                "asset-key": rule_match.key,
                "origin-status": "failed",
            },
        )

    def _key_lock(self, key: str) -> threading.Lock:
        with self._locks_guard:
            return self._locks.setdefault(key, threading.Lock())


@lru_cache(maxsize=1)
def get_origin_service() -> OriginService:
    settings = get_settings()
    rules_path = Path(settings.origin_rules_path)
    if not rules_path.is_absolute():
        rules_path = PROJECT_ROOT / rules_path
    rules = RuleEngine.from_path(
        rules_path,
        allowed_prefixes=settings.origin_allowed_prefixes,
    )
    storage = B2StorageClient(settings=settings)
    generator = GenblazeImageGenerator(settings, storage)
    return OriginService(storage, rules, generator)
