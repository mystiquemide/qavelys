from __future__ import annotations

from dataclasses import dataclass, replace
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from app.rules import QualityRule

MAX_DECODED_IMAGE_PIXELS = 16_000_000
Image.MAX_IMAGE_PIXELS = MAX_DECODED_IMAGE_PIXELS


@dataclass(frozen=True)
class ImageCandidate:
    id: str
    body: bytes
    content_type: str
    provider: str
    model: str


@dataclass(frozen=True)
class CandidateEvaluation:
    candidate: ImageCandidate
    passed: bool
    selected: bool
    reasons: tuple[str, ...]
    width: int
    height: int
    format: str


@dataclass(frozen=True)
class QualityOutcome:
    winner: CandidateEvaluation | None
    evaluations: tuple[CandidateEvaluation, ...]

    @property
    def rejected(self) -> tuple[CandidateEvaluation, ...]:
        return tuple(item for item in self.evaluations if not item.selected)


def evaluate_image_candidates(
    candidates: tuple[ImageCandidate, ...],
    rule: QualityRule,
) -> QualityOutcome:
    evaluations = tuple(_evaluate(candidate, rule) for candidate in candidates)
    passing = tuple(item for item in evaluations if item.passed)
    if not passing:
        return QualityOutcome(winner=None, evaluations=evaluations)

    winner = max(
        passing,
        key=lambda item: (
            item.width * item.height,
            -len(item.candidate.body),
        ),
    )
    finalized = tuple(
        replace(item, selected=True)
        if item.candidate.id == winner.candidate.id
        else replace(
            item,
            reasons=item.reasons or ("not_selected",),
        )
        for item in evaluations
    )
    selected = next(item for item in finalized if item.selected)
    return QualityOutcome(winner=selected, evaluations=finalized)


def _evaluate(
    candidate: ImageCandidate,
    rule: QualityRule,
) -> CandidateEvaluation:
    reasons: list[str] = []
    width = 0
    height = 0
    image_format = "unknown"

    if len(candidate.body) > rule.max_bytes:
        reasons.append("file_too_large")
    else:
        try:
            with Image.open(BytesIO(candidate.body)) as image:
                width, height = image.size
                image_format = (image.format or "unknown").lower()
                if width * height > MAX_DECODED_IMAGE_PIXELS:
                    reasons.append("pixel_count_above_limit")
                else:
                    image.verify()
        except (Image.DecompressionBombError, OSError, UnidentifiedImageError):
            reasons.append("unreadable_image")

    if width < rule.min_width:
        reasons.append("width_below_minimum")
    if height < rule.min_height:
        reasons.append("height_below_minimum")
    if _normalize_format(image_format) != _normalize_format(rule.required_format):
        reasons.append("format_mismatch")

    return CandidateEvaluation(
        candidate=candidate,
        passed=not reasons,
        selected=False,
        reasons=tuple(reasons),
        width=width,
        height=height,
        format=image_format,
    )


def _normalize_format(value: str) -> str:
    clean = value.lower()
    return "jpeg" if clean in {"jpg", "jpeg"} else clean
