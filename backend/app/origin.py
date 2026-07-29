from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from PIL import Image, ImageDraw

from app.config import PROJECT_ROOT, get_settings
from app.rules import RuleEngine, RuleMatch, normalize_asset_key
from app.storage import B2StorageClient, ObjectInfo, StoredObject


class NoMatchingRule(LookupError):
    pass


class FixtureGenerationError(RuntimeError):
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


class OriginService:
    def __init__(self, storage: StorageAdapter, rules: RuleEngine) -> None:
        self.storage = storage
        self.rules = rules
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
        )

    def _generate_fixture(
        self,
        final_key: str,
        rule_match: RuleMatch,
    ) -> OriginResult:
        body = _render_fixture(rule_match)
        asset_sha256 = hashlib.sha256(body).hexdigest()
        run_id = _new_run_id()
        metadata = {
            "run-id": run_id,
            "asset-key": rule_match.key,
            "asset-sha256": asset_sha256,
            "rule-sha256": rule_match.rule_sha256,
            "origin-status": "final",
            "generator": "deterministic-fixture",
        }
        self.storage.put_object(
            final_key,
            body,
            content_type=rule_match.rule.media_type,
            metadata=metadata,
        )
        return OriginResult(
            key=rule_match.key,
            body=body,
            content_type=rule_match.rule.media_type,
            cache_status="MISS-GENERATED",
            run_id=run_id,
            asset_sha256=asset_sha256,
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
    return OriginService(B2StorageClient(settings=settings), rules)


def _render_fixture(rule_match: RuleMatch) -> bytes:
    if rule_match.rule.media_type != "image/png":
        raise FixtureGenerationError(
            f"Fixture generator does not support {rule_match.rule.media_type!r}"
        )

    width = rule_match.rule.quality.min_width
    height = rule_match.rule.quality.min_height
    digest = hashlib.sha256(rule_match.key.encode()).digest()
    background = tuple(28 + component % 72 for component in digest[:3])
    accent = tuple(140 + component % 100 for component in digest[3:6])

    image = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)
    margin = max(32, min(width, height) // 14)
    draw.rounded_rectangle(
        (margin, margin, width - margin, height - margin),
        radius=max(12, margin // 3),
        fill=accent,
    )
    inner = margin * 2
    draw.rectangle(
        (inner, inner, width - inner, height - inner),
        fill=(245, 247, 250),
    )
    label = f"Generated origin fixture\n{rule_match.key}"
    draw.multiline_text(
        (inner + margin, height // 2),
        label,
        fill=(20, 24, 31),
        spacing=10,
        anchor="lm",
    )

    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def _new_run_id() -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"run_{timestamp}_{uuid4().hex[:10]}"
