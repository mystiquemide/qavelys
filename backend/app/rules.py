from __future__ import annotations

import hashlib
import json
import re
import string
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


class RuleEngineError(ValueError):
    pass


class InvalidAssetKey(RuleEngineError):
    pass


class RuleConfigurationError(RuleEngineError):
    pass


@dataclass(frozen=True)
class QualityRule:
    min_width: int
    min_height: int
    max_bytes: int
    required_format: str


@dataclass(frozen=True)
class GenerationRule:
    id: str
    match: str
    media_type: str
    prompt_template: str
    providers: tuple[str, ...]
    candidate_count: int
    quality: QualityRule

    @property
    def sha256(self) -> str:
        payload = json.dumps(
            asdict(self),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
        return hashlib.sha256(payload).hexdigest()

    def render_prompt(self, key: str) -> str:
        try:
            return self.prompt_template.format(key=key)
        except (KeyError, ValueError) as exc:
            raise RuleConfigurationError(
                f"Rule {self.id!r} has an invalid prompt template"
            ) from exc


@dataclass(frozen=True)
class RuleMatch:
    key: str
    prompt: str
    rule: GenerationRule

    @property
    def rule_sha256(self) -> str:
        return self.rule.sha256


class RuleEngine:
    def __init__(
        self,
        rules: tuple[GenerationRule, ...],
        *,
        allowed_prefixes: tuple[str, ...],
    ) -> None:
        if not rules:
            raise RuleConfigurationError("At least one generation rule is required")
        self.rules = rules
        self.allowed_prefixes = tuple(
            _normalize_allowed_prefix(prefix) for prefix in allowed_prefixes
        )
        if not self.allowed_prefixes:
            raise RuleConfigurationError("At least one allowed asset prefix is required")

    @classmethod
    def from_path(
        cls,
        path: str | Path,
        *,
        allowed_prefixes: tuple[str, ...],
    ) -> RuleEngine:
        rules_path = Path(path)
        try:
            payload = json.loads(rules_path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise RuleConfigurationError(f"Rules file not found: {rules_path}") from exc
        except json.JSONDecodeError as exc:
            raise RuleConfigurationError(f"Rules file is invalid JSON: {rules_path}") from exc
        return cls.from_dict(payload, allowed_prefixes=allowed_prefixes)

    @classmethod
    def from_dict(
        cls,
        payload: dict[str, Any],
        *,
        allowed_prefixes: tuple[str, ...],
    ) -> RuleEngine:
        if set(payload) != {"rules"} or not isinstance(payload["rules"], list):
            raise RuleConfigurationError("Rules document must contain only a rules list")

        rules = tuple(_parse_rule(item, index) for index, item in enumerate(payload["rules"]))
        ids = [rule.id for rule in rules]
        if len(ids) != len(set(ids)):
            raise RuleConfigurationError("Rule IDs must be unique")
        return cls(rules, allowed_prefixes=allowed_prefixes)

    def match(self, raw_key: str) -> RuleMatch | None:
        key = normalize_asset_key(raw_key, allowed_prefixes=self.allowed_prefixes)
        for rule in self.rules:
            if _glob_matches(key, rule.match):
                return RuleMatch(
                    key=key,
                    prompt=rule.render_prompt(key),
                    rule=rule,
                )
        return None


def normalize_asset_key(
    raw_key: str,
    *,
    allowed_prefixes: tuple[str, ...],
) -> str:
    if not isinstance(raw_key, str) or not raw_key:
        raise InvalidAssetKey("Asset key must be a non-empty string")
    if len(raw_key.encode("utf-8")) > 512:
        raise InvalidAssetKey("Asset key exceeds the 512-byte limit")
    if raw_key.startswith("/"):
        raise InvalidAssetKey("Absolute asset keys are not allowed")
    if "\\" in raw_key:
        raise InvalidAssetKey("Backslashes are not allowed in asset keys")
    if any(ord(character) < 32 or ord(character) == 127 for character in raw_key):
        raise InvalidAssetKey("Control characters are not allowed in asset keys")

    parts = raw_key.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise InvalidAssetKey("Asset key contains an empty or unsafe path segment")
    if any(len(part.encode("utf-8")) > 128 for part in parts):
        raise InvalidAssetKey("Asset key contains a segment over 128 bytes")
    if re.fullmatch(r"[A-Za-z0-9._/-]+", raw_key) is None:
        raise InvalidAssetKey("Asset key contains unsupported characters")

    prefixes = tuple(_normalize_allowed_prefix(prefix) for prefix in allowed_prefixes)
    if not any(raw_key.startswith(prefix) for prefix in prefixes):
        raise InvalidAssetKey("Asset key is outside the allowed prefixes")
    return raw_key


def _parse_rule(payload: Any, index: int) -> GenerationRule:
    if not isinstance(payload, dict):
        raise RuleConfigurationError(f"Rule at index {index} must be an object")

    required_fields = {
        "id",
        "match",
        "media_type",
        "prompt_template",
        "providers",
        "candidate_count",
        "quality",
    }
    if set(payload) != required_fields:
        missing = sorted(required_fields - set(payload))
        extra = sorted(set(payload) - required_fields)
        raise RuleConfigurationError(
            f"Rule at index {index} has invalid fields; missing={missing}, extra={extra}"
        )

    rule_id = _required_string(payload["id"], f"rules[{index}].id")
    match = _required_string(payload["match"], f"rules[{index}].match")
    _validate_glob(match, rule_id)
    media_type = _required_string(payload["media_type"], f"rules[{index}].media_type")
    prompt_template = _required_string(
        payload["prompt_template"],
        f"rules[{index}].prompt_template",
    )
    _validate_prompt_template(prompt_template, rule_id)

    providers_payload = payload["providers"]
    if not isinstance(providers_payload, list) or not providers_payload:
        raise RuleConfigurationError(f"Rule {rule_id!r} must declare providers")
    providers = tuple(
        _required_string(provider, f"rules[{index}].providers")
        for provider in providers_payload
    )

    candidate_count = payload["candidate_count"]
    if (
        not isinstance(candidate_count, int)
        or isinstance(candidate_count, bool)
        or not 1 <= candidate_count <= 4
    ):
        raise RuleConfigurationError(
            f"Rule {rule_id!r} candidate_count must be between 1 and 4"
        )

    quality = _parse_quality(payload["quality"], rule_id)
    return GenerationRule(
        id=rule_id,
        match=match,
        media_type=media_type,
        prompt_template=prompt_template,
        providers=providers,
        candidate_count=candidate_count,
        quality=quality,
    )


def _parse_quality(payload: Any, rule_id: str) -> QualityRule:
    required_fields = {"min_width", "min_height", "max_bytes", "required_format"}
    if not isinstance(payload, dict) or set(payload) != required_fields:
        raise RuleConfigurationError(f"Rule {rule_id!r} has invalid quality settings")

    numeric: dict[str, int] = {}
    for name in ("min_width", "min_height", "max_bytes"):
        value = payload[name]
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise RuleConfigurationError(
                f"Rule {rule_id!r} quality.{name} must be a positive integer"
            )
        numeric[name] = value

    return QualityRule(
        min_width=numeric["min_width"],
        min_height=numeric["min_height"],
        max_bytes=numeric["max_bytes"],
        required_format=_required_string(
            payload["required_format"],
            f"rule {rule_id}.quality.required_format",
        ).lower(),
    )


def _required_string(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RuleConfigurationError(f"{field_name} must be a non-empty string")
    return value.strip()


def _validate_prompt_template(template: str, rule_id: str) -> None:
    try:
        parsed = tuple(string.Formatter().parse(template))
    except ValueError as exc:
        raise RuleConfigurationError(
            f"Rule {rule_id!r} has an invalid prompt template"
        ) from exc

    for _, field_name, format_spec, conversion in parsed:
        if field_name is None:
            continue
        if field_name != "key" or format_spec or conversion:
            raise RuleConfigurationError(
                f"Rule {rule_id!r} may only use the plain {{key}} prompt variable"
            )


def _validate_glob(pattern: str, rule_id: str) -> None:
    if pattern.startswith("/") or "\\" in pattern:
        raise RuleConfigurationError(f"Rule {rule_id!r} has an unsafe match pattern")
    parts = pattern.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise RuleConfigurationError(f"Rule {rule_id!r} has an unsafe match pattern")
    if "[" in pattern or "]" in pattern:
        raise RuleConfigurationError(
            f"Rule {rule_id!r} uses unsupported character-class glob syntax"
        )


def _normalize_allowed_prefix(prefix: str) -> str:
    clean = prefix.strip()
    if not clean or clean.startswith("/") or "\\" in clean:
        raise RuleConfigurationError(f"Invalid allowed prefix: {prefix!r}")
    if not clean.endswith("/"):
        clean = f"{clean}/"
    parts = clean[:-1].split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise RuleConfigurationError(f"Invalid allowed prefix: {prefix!r}")
    return clean


def _glob_matches(key: str, pattern: str) -> bool:
    expression: list[str] = []
    index = 0
    while index < len(pattern):
        character = pattern[index]
        if character == "*":
            if index + 1 < len(pattern) and pattern[index + 1] == "*":
                expression.append(".*")
                index += 2
                continue
            expression.append("[^/]*")
        elif character == "?":
            expression.append("[^/]")
        else:
            expression.append(re.escape(character))
        index += 1
    return re.fullmatch("".join(expression), key) is not None
