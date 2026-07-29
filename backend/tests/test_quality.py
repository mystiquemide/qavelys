from io import BytesIO

from PIL import Image

from app.quality import ImageCandidate, evaluate_image_candidates
from app.rules import QualityRule


def test_quality_gate_selects_valid_candidate_and_rejects_invalid_candidate() -> None:
    candidates = (
        _candidate("too-small", (64, 64)),
        _candidate("winner", (320, 180)),
    )

    outcome = evaluate_image_candidates(
        candidates,
        QualityRule(
            min_width=320,
            min_height=180,
            max_bytes=1_000_000,
            required_format="png",
        ),
    )

    assert outcome.winner is not None
    assert outcome.winner.candidate.id == "winner"
    assert outcome.winner.selected is True
    assert outcome.rejected[0].candidate.id == "too-small"
    assert outcome.rejected[0].reasons == (
        "width_below_minimum",
        "height_below_minimum",
    )


def test_quality_gate_keeps_valid_non_winner_as_reject_evidence() -> None:
    candidates = (
        _candidate("larger-file", (320, 180), color="white"),
        _candidate("smaller-file", (320, 180), color="black"),
    )

    outcome = evaluate_image_candidates(
        candidates,
        QualityRule(
            min_width=320,
            min_height=180,
            max_bytes=1_000_000,
            required_format="png",
        ),
    )

    assert outcome.winner is not None
    assert len(outcome.rejected) == 1
    assert outcome.rejected[0].reasons == ("not_selected",)


def _candidate(
    candidate_id: str,
    size: tuple[int, int],
    *,
    color: str = "blue",
) -> ImageCandidate:
    output = BytesIO()
    Image.new("RGB", size, color).save(output, format="PNG")
    return ImageCandidate(
        id=candidate_id,
        body=output.getvalue(),
        content_type="image/png",
        provider="test-provider",
        model="test-model",
    )
