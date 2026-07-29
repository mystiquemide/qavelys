from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.rules import (
    InvalidAssetKey,
    RuleConfigurationError,
    RuleEngine,
    normalize_asset_key,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_matches_rule_and_renders_prompt() -> None:
    engine = RuleEngine.from_dict(_rules_payload(), allowed_prefixes=("product/",))

    result = engine.match("product/hero.png")

    assert result is not None
    assert result.key == "product/hero.png"
    assert result.rule.id == "product-hero"
    assert "product/hero.png" in result.prompt
    assert len(result.rule_sha256) == 64


def test_returns_none_when_safe_key_has_no_matching_rule() -> None:
    engine = RuleEngine.from_dict(_rules_payload(), allowed_prefixes=("product/",))

    assert engine.match("product/hero.jpg") is None


@pytest.mark.parametrize(
    "key",
    [
        "",
        "/product/hero.png",
        "product//hero.png",
        "product/./hero.png",
        "product/../hero.png",
        "product\\hero.png",
        "product/\x00hero.png",
        "private/hero.png",
    ],
)
def test_rejects_unsafe_or_disallowed_keys(key: str) -> None:
    with pytest.raises(InvalidAssetKey):
        normalize_asset_key(key, allowed_prefixes=("product/",))


@pytest.mark.parametrize(
    "key",
    [
        f"product/{'a' * 129}.png",
        f"product/{'a' * 500}.png",
        "product/hero image.png",
        "product/héro.png",
        "product/hero%2Fimage.png",
    ],
)
def test_rejects_oversized_or_unsupported_asset_keys(key: str) -> None:
    with pytest.raises(InvalidAssetKey):
        normalize_asset_key(key, allowed_prefixes=("product/",))


def test_rule_hash_is_stable_across_json_field_order() -> None:
    payload = _rules_payload()
    reordered = json.loads(json.dumps(payload, sort_keys=True))

    first = RuleEngine.from_dict(payload, allowed_prefixes=("product/",))
    second = RuleEngine.from_dict(reordered, allowed_prefixes=("product/",))

    assert first.rules[0].sha256 == second.rules[0].sha256


def test_single_star_does_not_cross_path_segments() -> None:
    engine = RuleEngine.from_dict(_rules_payload(), allowed_prefixes=("product/",))

    assert engine.match("product/nested/hero.png") is None


def test_rejects_unknown_prompt_variables() -> None:
    payload = _rules_payload()
    payload["rules"][0]["prompt_template"] = "Create {asset_name}"

    with pytest.raises(RuleConfigurationError):
        RuleEngine.from_dict(payload, allowed_prefixes=("product/",))


def test_loads_repository_rules_file() -> None:
    engine = RuleEngine.from_path(
        PROJECT_ROOT / "rules.json",
        allowed_prefixes=("product/", "demo/", "social/"),
    )

    result = engine.match("demo/lifestyle.png")

    assert result is not None
    assert result.rule.id == "demo-lifestyle"


def _rules_payload() -> dict[str, object]:
    return {
        "rules": [
            {
                "id": "product-hero",
                "match": "product/*.png",
                "media_type": "image/png",
                "prompt_template": "Create an image for {key}",
                "providers": ["nvidia"],
                "candidate_count": 2,
                "quality": {
                    "min_width": 1024,
                    "min_height": 576,
                    "max_bytes": 5_000_000,
                    "required_format": "png",
                },
            }
        ]
    }
