from __future__ import annotations

import json
from dataclasses import dataclass, replace
from typing import Any, Protocol

from groq import Groq

from app.config import Settings
from app.rules import RuleMatch

MAX_IMAGE_PROMPT_CHARS = 780


@dataclass(frozen=True)
class PromptRefinement:
    original_prompt: str
    generation_prompt: str
    status: str
    provider: str
    model: str
    error_type: str = ""
    request_id: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    truncated: bool = False


class PromptRefiner(Protocol):
    def refine(self, rule_match: RuleMatch) -> PromptRefinement: ...


class GroqPromptRefiner:
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        timeout_seconds: int,
        client: Any | None = None,
    ) -> None:
        self.model = model
        self.client = client or Groq(
            api_key=api_key,
            max_retries=0,
            timeout=timeout_seconds,
        )

    def refine(self, rule_match: RuleMatch) -> PromptRefinement:
        original = rule_match.prompt
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You refine prompts for production image generation. "
                            "Preserve the requested subject and intent. Add concrete "
                            "composition, lighting, camera, material, and negative-space "
                            "details. Do not add text, logos, watermarks, or new claims. "
                            "Keep the refined prompt under 700 characters. "
                            'Return one JSON object with only "refined_prompt".'
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "asset_key": rule_match.key,
                                "original_prompt": original,
                                "required_format": rule_match.rule.quality.required_format,
                                "minimum_width": rule_match.rule.quality.min_width,
                                "minimum_height": rule_match.rule.quality.min_height,
                            },
                            sort_keys=True,
                        ),
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_completion_tokens=240,
            )
            content = response.choices[0].message.content
            payload = json.loads(content or "")
            refined = payload.get("refined_prompt")
            if (
                not isinstance(refined, str)
                or not refined.strip()
                or len(refined) > 4_000
            ):
                raise ValueError("Groq returned an invalid refined prompt")
            usage = getattr(response, "usage", None)
            return PromptRefinement(
                original_prompt=original,
                generation_prompt=refined.strip(),
                status="refined",
                provider="groq",
                model=self.model,
                request_id=str(getattr(response, "id", "") or ""),
                prompt_tokens=int(getattr(usage, "prompt_tokens", 0) or 0),
                completion_tokens=int(
                    getattr(usage, "completion_tokens", 0) or 0
                ),
            )
        except Exception as exc:
            return PromptRefinement(
                original_prompt=original,
                generation_prompt=original,
                status="fallback",
                provider="groq",
                model=self.model,
                error_type=type(exc).__name__,
            )


class PassthroughPromptRefiner:
    def __init__(
        self,
        *,
        status: str = "disabled",
        provider: str = "rules",
        model: str = "rules.json",
        error_type: str = "",
    ) -> None:
        self.status = status
        self.provider = provider
        self.model = model
        self.error_type = error_type

    def refine(self, rule_match: RuleMatch) -> PromptRefinement:
        return PromptRefinement(
            original_prompt=rule_match.prompt,
            generation_prompt=rule_match.prompt,
            status=self.status,
            provider=self.provider,
            model=self.model,
            error_type=self.error_type,
        )


def bound_prompt_refinement(
    refinement: PromptRefinement,
    *,
    max_chars: int = MAX_IMAGE_PROMPT_CHARS,
) -> PromptRefinement:
    prompt = " ".join(refinement.generation_prompt.split())
    if len(prompt) <= max_chars:
        return replace(refinement, generation_prompt=prompt)

    cutoff = prompt[: max_chars - 3]
    boundary = cutoff.rfind(" ")
    if boundary >= max_chars // 2:
        cutoff = cutoff[:boundary]
    return replace(
        refinement,
        generation_prompt=f"{cutoff.rstrip()}...",
        truncated=True,
    )


def build_prompt_refiner(settings: Settings) -> PromptRefiner:
    if not settings.groq_prompt_refinement_enabled:
        return PassthroughPromptRefiner()
    if not settings.groq_configured:
        return PassthroughPromptRefiner(
            status="fallback",
            provider="groq",
            model=settings.groq_model,
            error_type="configuration_error",
        )
    return GroqPromptRefiner(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        timeout_seconds=settings.groq_timeout_seconds,
    )
