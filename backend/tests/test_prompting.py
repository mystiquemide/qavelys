from __future__ import annotations

import json
from types import SimpleNamespace

from app.prompting import (
    MAX_IMAGE_PROMPT_CHARS,
    GroqPromptRefiner,
    PromptRefinement,
    bound_prompt_refinement,
)
from app.rules import RuleEngine


def test_groq_refiner_returns_structured_prompt_and_usage() -> None:
    response = SimpleNamespace(
        id="groq-request-1",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps(
                        {
                            "refined_prompt": (
                                "A crisp studio product photograph with soft side "
                                "lighting and clean negative space."
                            )
                        }
                    )
                )
            )
        ],
        usage=SimpleNamespace(prompt_tokens=42, completion_tokens=18),
    )
    client = _FakeGroqClient(response=response)
    refiner = GroqPromptRefiner(
        api_key="test-key",
        model="test-model",
        timeout_seconds=10,
        client=client,
    )

    result = refiner.refine(_rule_match())

    assert result.status == "refined"
    assert result.provider == "groq"
    assert result.request_id == "groq-request-1"
    assert result.prompt_tokens == 42
    assert result.completion_tokens == 18
    assert result.generation_prompt != result.original_prompt
    assert client.last_request["response_format"] == {"type": "json_object"}


def test_groq_refiner_falls_back_without_leaking_provider_error() -> None:
    refiner = GroqPromptRefiner(
        api_key="test-key",
        model="test-model",
        timeout_seconds=10,
        client=_FakeGroqClient(error=RuntimeError("secret-provider-detail")),
    )

    result = refiner.refine(_rule_match())

    assert result.status == "fallback"
    assert result.generation_prompt == result.original_prompt
    assert result.error_type == "RuntimeError"
    assert "secret-provider-detail" not in repr(result)


def test_bounds_long_refined_prompt_for_image_provider() -> None:
    refinement = PromptRefinement(
        original_prompt="Create demo/prompt.png",
        generation_prompt="detailed scene " * 100,
        status="refined",
        provider="groq",
        model="test-model",
    )

    result = bound_prompt_refinement(refinement)

    assert len(result.generation_prompt) <= MAX_IMAGE_PROMPT_CHARS
    assert result.generation_prompt.endswith("...")
    assert result.truncated is True


def test_normalizes_prompt_whitespace_without_marking_truncated() -> None:
    refinement = PromptRefinement(
        original_prompt="Create demo/prompt.png",
        generation_prompt="A studio   image\nwith clean light.",
        status="refined",
        provider="groq",
        model="test-model",
    )

    result = bound_prompt_refinement(refinement)

    assert result.generation_prompt == "A studio image with clean light."
    assert result.truncated is False


class _FakeCompletions:
    def __init__(self, parent: _FakeGroqClient) -> None:
        self.parent = parent

    def create(self, **kwargs: object) -> object:
        self.parent.last_request = kwargs
        if self.parent.error is not None:
            raise self.parent.error
        return self.parent.response


class _FakeGroqClient:
    def __init__(
        self,
        *,
        response: object | None = None,
        error: Exception | None = None,
    ) -> None:
        self.response = response
        self.error = error
        self.last_request: dict[str, object] = {}
        self.chat = SimpleNamespace(completions=_FakeCompletions(self))


def _rule_match() -> object:
    engine = RuleEngine.from_dict(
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
    match = engine.match("demo/prompt.png")
    assert match is not None
    return match
