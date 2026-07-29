from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
from collections import deque
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Iterator, Protocol

from genblaze_core.models.manifest import Manifest

from app.config import PROJECT_ROOT, get_settings
from app.generation import (
    GeneratedMedia,
    GenblazeImageGenerator,
    MediaGenerationError,
    MediaGenerator,
)
from app.rules import RuleEngine, RuleMatch, normalize_asset_key
from app.storage import B2StorageClient, ObjectInfo, StoredObject

logger = logging.getLogger("qavelys")


class NoMatchingRule(LookupError):
    pass


class InvalidRunId(ValueError):
    pass


class RunNotFound(LookupError):
    pass


class StoredAssetNotFound(LookupError):
    pass


class GenerationRateLimitExceeded(RuntimeError):
    def __init__(self, message: str, *, retry_after: int, scope: str) -> None:
        super().__init__(message)
        self.retry_after = retry_after
        self.scope = scope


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

    def list_prefix(self, prefix: str) -> list[str]: ...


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
    receipt_key: str
    receipt_sha256: str


class OriginService:
    def __init__(
        self,
        storage: StorageAdapter,
        rules: RuleEngine,
        generator: MediaGenerator,
        *,
        max_generations_per_minute: int = 10,
        max_generations_per_client_per_hour: int = 3,
        max_generations_per_day: int = 25,
    ) -> None:
        limits = (
            max_generations_per_minute,
            max_generations_per_client_per_hour,
            max_generations_per_day,
        )
        if any(limit <= 0 for limit in limits):
            raise ValueError("Generation rate limits must be positive")
        self.storage = storage
        self.rules = rules
        self.generator = generator
        self.max_generations_per_minute = max_generations_per_minute
        self.max_generations_per_client_per_hour = (
            max_generations_per_client_per_hour
        )
        self.max_generations_per_day = max_generations_per_day
        self._locks: dict[str, tuple[threading.Lock, int]] = {}
        self._locks_guard = threading.Lock()
        self._generation_timestamps: deque[float] = deque()
        self._daily_generation_timestamps: deque[float] = deque()
        self._client_generation_timestamps: dict[str, deque[float]] = {}
        self._rate_limit_guard = threading.Lock()

    def resolve(
        self,
        raw_key: str,
        *,
        client_id: str = "anonymous",
    ) -> OriginResult:
        key = normalize_asset_key(
            raw_key,
            allowed_prefixes=self.rules.allowed_prefixes,
        )
        final_key = f"final/{key}"
        existing = self._load_existing(final_key, key)
        if existing is not None:
            logger.info("origin_cache_hit key=%s run_id=%s", key, existing.run_id)
            return existing

        rule_match = self.rules.match(key)
        if rule_match is None:
            raise NoMatchingRule(f"No generation rule matches asset key {key!r}")

        with self._key_lock(key):
            existing = self._load_existing(final_key, key)
            if existing is not None:
                logger.info(
                    "origin_cache_hit_after_wait key=%s run_id=%s",
                    key,
                    existing.run_id,
                )
                return existing
            self._claim_generation_slot(client_id)
            logger.info(
                "origin_generation_start key=%s rule_id=%s",
                key,
                rule_match.rule.id,
            )
            return self._generate_fixture(final_key, rule_match)

    def get_stored_asset(self, raw_key: str) -> OriginResult:
        key = normalize_asset_key(
            raw_key,
            allowed_prefixes=self.rules.allowed_prefixes,
        )
        existing = self._load_existing(f"final/{key}", key)
        if existing is None:
            raise StoredAssetNotFound(f"Asset key {key!r} is not stored in B2")
        logger.info("origin_read_only_hit key=%s run_id=%s", key, existing.run_id)
        return existing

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
            receipt_key=stored.info.metadata.get("receipt-key", ""),
            receipt_sha256=stored.info.metadata.get("receipt-sha256", ""),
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
            logger.warning(
                "origin_generation_failed key=%s run_id=%s error_type=%s",
                rule_match.key,
                exc.run_id,
                exc.error_type,
            )
            raise

        asset_sha256 = hashlib.sha256(generated.body).hexdigest()
        source_entries = self._write_source_records(rule_match, generated)
        receipt_key, receipt_sha256 = self._write_success_receipt(
            final_key,
            rule_match,
            generated,
            asset_sha256,
            source_entries,
        )
        metadata = {
            "run-id": generated.run_id,
            "asset-key": rule_match.key,
            "asset-sha256": asset_sha256,
            "rule-sha256": rule_match.rule_sha256,
            "origin-status": "final",
            "generator": generated.provider,
            "genblaze-provider": generated.provider,
            "genblaze-model": generated.model,
            "receipt-key": receipt_key,
            "receipt-sha256": receipt_sha256,
        }
        if generated.prompt_refinement is not None:
            metadata["prompt-provider"] = generated.prompt_refinement.provider
            metadata["prompt-model"] = generated.prompt_refinement.model
            metadata["prompt-refinement-status"] = (
                generated.prompt_refinement.status
            )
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
        logger.info(
            "origin_generation_complete key=%s run_id=%s rejects=%d",
            rule_match.key,
            generated.run_id,
            len(generated.reject_keys),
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
            receipt_key=receipt_key,
            receipt_sha256=receipt_sha256,
        )

    def get_run(self, raw_run_id: str) -> dict[str, object]:
        run_id = _normalize_run_id(raw_run_id)
        _, stored = self._load_receipt(run_id)
        try:
            payload = json.loads(stored.body)
        except json.JSONDecodeError as exc:
            raise RunNotFound(f"Run {run_id!r} has an unreadable receipt") from exc
        if not isinstance(payload, dict):
            raise RunNotFound(f"Run {run_id!r} has an invalid receipt")
        return payload

    def list_runs(self, limit: int = 20) -> dict[str, object]:
        if not 1 <= limit <= 100:
            raise ValueError("Run list limit must be between 1 and 100")
        keys = self.storage.list_prefix("receipts/")
        receipt_keys = [
            key
            for key in keys
            if re.fullmatch(r"receipts/(?:errors/)?[A-Za-z0-9_-]{1,100}\.json", key)
        ]
        runs: list[dict[str, object]] = []
        for key in receipt_keys:
            stored = self.storage.get_object(key)
            if stored is None:
                continue
            try:
                payload = json.loads(stored.body)
            except json.JSONDecodeError:
                continue
            if not isinstance(payload, dict):
                continue
            genblaze = payload.get("genblaze", {})
            error_type = payload.get("error_type", "")
            if not error_type and isinstance(genblaze, dict):
                error_type = genblaze.get("error_type", "") or ""
            runs.append(
                {
                    "run_id": payload.get("run_id", ""),
                    "asset_key": payload.get("asset_key", ""),
                    "status": payload.get("status", ""),
                    "timestamp": payload.get(
                        "completed_at",
                        payload.get("failed_at", ""),
                    ),
                    "provider": (
                        genblaze.get("provider", "")
                        if isinstance(genblaze, dict)
                        else ""
                    ),
                    "model": (
                        genblaze.get("model", "")
                        if isinstance(genblaze, dict)
                        else ""
                    ),
                    "error_type": error_type if isinstance(error_type, str) else "",
                    "receipt_key": key,
                    "receipt_sha256": stored.sha256,
                }
            )
        runs.sort(key=lambda item: str(item["timestamp"]), reverse=True)
        return {
            "runs": runs[:limit],
            "count": min(len(runs), limit),
        }

    def verify_run(self, raw_run_id: str) -> dict[str, object]:
        run_id = _normalize_run_id(raw_run_id)
        receipt_key, receipt = self._load_receipt(run_id)

        checks: dict[str, bool] = {}
        checks["receipt_hash"] = (
            receipt.sha256 == receipt.info.metadata.get("receipt-sha256")
        )
        try:
            payload = json.loads(receipt.body)
        except json.JSONDecodeError:
            return {
                "run_id": run_id,
                "verified": False,
                "checks": {**checks, "receipt_json": False},
            }
        checks["receipt_json"] = isinstance(payload, dict)
        checks["run_id"] = bool(
            isinstance(payload, dict) and payload.get("run_id") == run_id
        )
        if isinstance(payload, dict) and payload.get("status") == "failed":
            checks["failure_status"] = True
            return {
                "run_id": run_id,
                "verified": all(checks.values()),
                "checks": checks,
                "receipt_key": receipt_key,
                "receipt_sha256": receipt.sha256,
                "final_key": "",
            }

        b2 = payload.get("b2", {}) if isinstance(payload, dict) else {}
        hashes = payload.get("hashes", {}) if isinstance(payload, dict) else {}
        final_key = b2.get("final_key", "") if isinstance(b2, dict) else ""
        final = self.storage.get_object(final_key) if isinstance(final_key, str) else None
        checks["final_present"] = final is not None
        checks["final_hash"] = bool(
            final
            and isinstance(hashes, dict)
            and final.sha256 == hashes.get("asset_sha256")
            and final.info.metadata.get("asset-sha256") == final.sha256
        )
        checks["final_receipt_link"] = bool(
            final
            and final.info.metadata.get("receipt-key") == receipt_key
            and final.info.metadata.get("receipt-sha256") == receipt.sha256
        )

        genblaze = payload.get("genblaze", {}) if isinstance(payload, dict) else {}
        manifest_key = (
            genblaze.get("manifest_key", "") if isinstance(genblaze, dict) else ""
        )
        manifest_hash = (
            genblaze.get("manifest_sha256", "") if isinstance(genblaze, dict) else ""
        )
        checks["manifest"] = self._verify_manifest(manifest_key, manifest_hash)

        rejects = b2.get("rejects", []) if isinstance(b2, dict) else []
        checks["rejects"] = self._verify_hashed_objects(rejects)
        sources = b2.get("sources", []) if isinstance(b2, dict) else []
        checks["sources"] = self._verify_hashed_objects(sources)
        return {
            "run_id": run_id,
            "verified": all(checks.values()),
            "checks": checks,
            "receipt_key": receipt_key,
            "receipt_sha256": receipt.sha256,
            "final_key": final_key,
        }

    def _load_receipt(self, run_id: str) -> tuple[str, StoredObject]:
        for key in (
            f"receipts/{run_id}.json",
            f"receipts/errors/{run_id}.json",
        ):
            stored = self.storage.get_object(key)
            if stored is not None:
                return key, stored
        raise RunNotFound(f"Run {run_id!r} was not found")

    def _write_success_receipt(
        self,
        final_key: str,
        rule_match: RuleMatch,
        generated: GeneratedMedia,
        asset_sha256: str,
        source_entries: list[dict[str, str]],
    ) -> tuple[str, str]:
        receipt_key = f"receipts/{generated.run_id}.json"
        reject_entries = []
        for key in generated.reject_keys:
            stored = self.storage.get_object(key)
            reject_entries.append(
                {
                    "key": key,
                    "sha256": stored.sha256 if stored else "",
                }
            )

        quality = {
            "winner_candidate_id": generated.winner_candidate_id,
            "winner": None,
            "rejected": [],
        }
        if generated.quality_outcome is not None:
            winner = generated.quality_outcome.winner
            if winner is not None:
                quality["winner"] = {
                    "candidate_id": winner.candidate.id,
                    "width": winner.width,
                    "height": winner.height,
                    "format": winner.format,
                    "bytes": len(winner.candidate.body),
                }
            quality["rejected"] = [
                {
                    "candidate_id": item.candidate.id,
                    "passed": item.passed,
                    "reasons": list(item.reasons),
                    "width": item.width,
                    "height": item.height,
                    "format": item.format,
                    "bytes": len(item.candidate.body),
                }
                for item in generated.quality_outcome.rejected
            ]

        receipt = {
            "schema_version": "1.0",
            "run_id": generated.run_id,
            "asset_key": rule_match.key,
            "status": "completed",
            "completed_at": datetime.now(UTC).isoformat(),
            "rule": {
                "id": rule_match.rule.id,
                "sha256": rule_match.rule_sha256,
                "prompt": rule_match.prompt,
            },
            "genblaze": {
                "provider": generated.provider,
                "model": generated.model,
                "manifest_key": generated.manifest_key,
                "manifest_sha256": generated.manifest_sha256,
            },
            "prompt_refinement": self._prompt_refinement_payload(
                rule_match,
                generated,
            ),
            "b2": {
                "final_key": final_key,
                "rejects": reject_entries,
                "receipt_key": receipt_key,
                "sources": source_entries,
            },
            "quality_gate": quality,
            "hashes": {
                "asset_sha256": asset_sha256,
            },
        }
        body = _canonical_json(receipt)
        receipt_sha256 = hashlib.sha256(body).hexdigest()
        self.storage.put_object(
            receipt_key,
            body,
            content_type="application/json",
            metadata={
                "run-id": generated.run_id,
                "asset-key": rule_match.key,
                "receipt-sha256": receipt_sha256,
                "origin-status": "completed",
            },
        )
        pointer = _canonical_json(
            {
                "run_id": generated.run_id,
                "receipt_key": receipt_key,
                "receipt_sha256": receipt_sha256,
            }
        )
        self.storage.put_object(
            f"receipts/by-key/{rule_match.key}.json",
            pointer,
            content_type="application/json",
            metadata={
                "run-id": generated.run_id,
                "asset-key": rule_match.key,
            },
        )
        return receipt_key, receipt_sha256

    def _write_source_records(
        self,
        rule_match: RuleMatch,
        generated: GeneratedMedia,
    ) -> list[dict[str, str]]:
        prompt_payload = self._prompt_refinement_payload(rule_match, generated)
        input_payload = {
            "schema_version": "1.0",
            "run_id": generated.run_id,
            "asset_key": rule_match.key,
            "captured_at": datetime.now(UTC).isoformat(),
            "prompt_refinement": prompt_payload,
        }
        rule_payload = {
            "schema_version": "1.0",
            "run_id": generated.run_id,
            "rule": asdict(rule_match.rule),
            "rule_sha256": rule_match.rule_sha256,
        }
        return [
            self._put_source_record(
                f"sources/{generated.run_id}/input.json",
                input_payload,
                generated.run_id,
                rule_match.key,
            ),
            self._put_source_record(
                f"sources/{generated.run_id}/rule.json",
                rule_payload,
                generated.run_id,
                rule_match.key,
            ),
        ]

    def _put_source_record(
        self,
        key: str,
        payload: dict[str, object],
        run_id: str,
        asset_key: str,
    ) -> dict[str, str]:
        body = _canonical_json(payload)
        sha256 = hashlib.sha256(body).hexdigest()
        self.storage.put_object(
            key,
            body,
            content_type="application/json",
            metadata={
                "run-id": run_id,
                "asset-key": asset_key,
                "source-sha256": sha256,
                "origin-status": "source",
            },
        )
        return {"key": key, "sha256": sha256}

    def _prompt_refinement_payload(
        self,
        rule_match: RuleMatch,
        generated: GeneratedMedia,
    ) -> dict[str, object]:
        refinement = generated.prompt_refinement
        if refinement is None:
            return {
                "original_prompt": rule_match.prompt,
                "generation_prompt": rule_match.prompt,
                "status": "passthrough",
                "provider": "rules",
                "model": "rules.json",
                "error_type": "",
                "request_id": "",
                "prompt_tokens": 0,
                "completion_tokens": 0,
            }
        return asdict(refinement)

    def _verify_manifest(self, key: object, expected_hash: object) -> bool:
        if key == "" and expected_hash == "":
            return True
        if not isinstance(key, str) or not isinstance(expected_hash, str):
            return False
        stored = self.storage.get_object(key)
        if stored is None:
            return False
        try:
            manifest = Manifest.model_validate_json(stored.body)
        except (ValueError, TypeError):
            return False
        return manifest.verify() and manifest.canonical_hash == expected_hash

    def _verify_hashed_objects(self, entries: object) -> bool:
        if not isinstance(entries, list):
            return False
        for item in entries:
            if not isinstance(item, dict):
                return False
            key = item.get("key")
            expected_hash = item.get("sha256")
            if not isinstance(key, str) or not isinstance(expected_hash, str):
                return False
            stored = self.storage.get_object(key)
            if stored is None or stored.sha256 != expected_hash:
                return False
        return True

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
        body = _canonical_json(receipt)
        receipt_sha256 = hashlib.sha256(body).hexdigest()
        self.storage.put_object(
            f"receipts/errors/{error.run_id}.json",
            body,
            content_type="application/json",
            metadata={
                "run-id": error.run_id,
                "asset-key": rule_match.key,
                "receipt-sha256": receipt_sha256,
                "origin-status": "failed",
            },
        )

    @contextmanager
    def _key_lock(self, key: str) -> Iterator[None]:
        with self._locks_guard:
            lock, users = self._locks.get(key, (threading.Lock(), 0))
            self._locks[key] = (lock, users + 1)
        lock.acquire()
        try:
            yield
        finally:
            lock.release()
            with self._locks_guard:
                current_lock, current_users = self._locks[key]
                if current_users == 1:
                    del self._locks[key]
                else:
                    self._locks[key] = (current_lock, current_users - 1)

    def _claim_generation_slot(self, client_id: str) -> None:
        now = time.monotonic()
        with self._rate_limit_guard:
            self._prune_timestamps(
                self._generation_timestamps,
                cutoff=now - 60,
            )
            self._prune_timestamps(
                self._daily_generation_timestamps,
                cutoff=now - 86_400,
            )
            client_timestamps = self._client_generation_timestamps.setdefault(
                client_id,
                deque(),
            )
            self._prune_timestamps(client_timestamps, cutoff=now - 3_600)

            if len(self._generation_timestamps) >= self.max_generations_per_minute:
                self._raise_rate_limit(
                    timestamps=self._generation_timestamps,
                    now=now,
                    window_seconds=60,
                    scope="global_minute",
                    limit=self.max_generations_per_minute,
                )
            if (
                len(client_timestamps)
                >= self.max_generations_per_client_per_hour
            ):
                self._raise_rate_limit(
                    timestamps=client_timestamps,
                    now=now,
                    window_seconds=3_600,
                    scope="client_hour",
                    limit=self.max_generations_per_client_per_hour,
                )
            if (
                len(self._daily_generation_timestamps)
                >= self.max_generations_per_day
            ):
                self._raise_rate_limit(
                    timestamps=self._daily_generation_timestamps,
                    now=now,
                    window_seconds=86_400,
                    scope="global_day",
                    limit=self.max_generations_per_day,
                )

            self._generation_timestamps.append(now)
            client_timestamps.append(now)
            self._daily_generation_timestamps.append(now)

    @staticmethod
    def _prune_timestamps(timestamps: deque[float], *, cutoff: float) -> None:
        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

    @staticmethod
    def _raise_rate_limit(
        *,
        timestamps: deque[float],
        now: float,
        window_seconds: int,
        scope: str,
        limit: int,
    ) -> None:
        retry_after = max(
            1,
            int(window_seconds - (now - timestamps[0])) + 1,
        )
        logger.warning(
            "origin_generation_throttled scope=%s active_window_count=%d limit=%d",
            scope,
            len(timestamps),
            limit,
        )
        raise GenerationRateLimitExceeded(
            "Generation rate limit exceeded; retry after the current window",
            retry_after=retry_after,
            scope=scope,
        )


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
    return OriginService(
        storage,
        rules,
        generator,
        max_generations_per_minute=settings.origin_max_generations_per_minute,
        max_generations_per_client_per_hour=(
            settings.origin_max_generations_per_client_per_hour
        ),
        max_generations_per_day=settings.origin_max_generations_per_day,
    )


def _canonical_json(payload: dict[str, object]) -> bytes:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode()


def _normalize_run_id(raw_run_id: str) -> str:
    if not isinstance(raw_run_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,100}",
        raw_run_id,
    ):
        raise InvalidRunId("Run ID contains unsupported characters")
    return raw_run_id
