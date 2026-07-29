from __future__ import annotations

import hashlib
from dataclasses import dataclass
from io import BytesIO
from tempfile import TemporaryDirectory
from typing import Protocol
from uuid import uuid4

from genblaze_core import KeyStrategy, Modality, ObjectStorageSink, Pipeline
from genblaze_nvidia import NvidiaImageProvider
from genblaze_s3 import S3StorageBackend
from PIL import Image, ImageDraw

from app.config import Settings
from app.prompting import (
    PromptRefinement,
    PromptRefiner,
    bound_prompt_refinement,
    build_prompt_refiner,
)
from app.quality import (
    ImageCandidate,
    QualityOutcome,
    evaluate_image_candidates,
)
from app.rules import RuleMatch
from app.storage import B2StorageClient

MAX_DECODED_IMAGE_PIXELS = 16_000_000
Image.MAX_IMAGE_PIXELS = MAX_DECODED_IMAGE_PIXELS


@dataclass(frozen=True)
class GeneratedMedia:
    body: bytes
    content_type: str
    run_id: str
    provider: str
    model: str
    manifest_key: str
    manifest_sha256: str
    winner_candidate_id: str = ""
    reject_keys: tuple[str, ...] = ()
    quality_outcome: QualityOutcome | None = None
    prompt_refinement: PromptRefinement | None = None


class MediaGenerator(Protocol):
    def generate(self, rule_match: RuleMatch) -> GeneratedMedia: ...


class MediaGenerationError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        run_id: str,
        provider: str,
        model: str,
        error_type: str,
    ) -> None:
        super().__init__(message)
        self.run_id = run_id
        self.provider = provider
        self.model = model
        self.error_type = error_type


class GenblazeImageGenerator:
    provider_name = "nvidia-image"

    def __init__(
        self,
        settings: Settings,
        storage: B2StorageClient,
        prompt_refiner: PromptRefiner | None = None,
    ) -> None:
        if not settings.genblaze_configured:
            raise MediaGenerationError(
                "NVIDIA NIM configuration is incomplete",
                run_id=_failure_run_id(),
                provider=self.provider_name,
                model=settings.genblaze_image_model,
                error_type="configuration_error",
            )
        self.settings = settings
        self.storage = storage
        self.prompt_refiner = prompt_refiner or build_prompt_refiner(settings)

    def generate(self, rule_match: RuleMatch) -> GeneratedMedia:
        model = self.settings.genblaze_image_model
        prompt_refinement = bound_prompt_refinement(
            self.prompt_refiner.refine(rule_match)
        )
        backend = S3StorageBackend.for_backblaze(
            self.settings.backblaze_b2_bucket,
            region=self.settings.backblaze_b2_region,
            key_id=self.settings.backblaze_b2_key_id,
            app_key=self.settings.backblaze_b2_application_key,
        )
        sink = ObjectStorageSink(
            backend,
            prefix="genblaze",
            key_strategy=KeyStrategy.HIERARCHICAL,
        )

        try:
            with TemporaryDirectory(prefix="genblaze-nvidia-") as output_dir:
                pipeline = Pipeline(
                    "generative-s3-origin-image",
                    tenant_id="origin",
                    preflight=False,
                )
                for candidate_index in range(rule_match.rule.candidate_count):
                    pipeline.step(
                        NvidiaImageProvider(
                            api_key=self.settings.nvidia_api_key,
                            http_timeout=60,
                            nvcf_timeout=180,
                            output_dir=output_dir,
                        ),
                        model=model,
                        prompt=prompt_refinement.generation_prompt,
                        modality=Modality.IMAGE,
                        width=_dimensions(rule_match)[0],
                        height=_dimensions(rule_match)[1],
                        samples=1,
                        steps=4,
                        seed=candidate_index + 1,
                        metadata={
                            "asset_key": rule_match.key,
                            "candidate_id": f"candidate_{candidate_index + 1}",
                            "prompt_provider": prompt_refinement.provider,
                            "prompt_refinement_status": prompt_refinement.status,
                            "rule_id": rule_match.rule.id,
                            "rule_sha256": rule_match.rule_sha256,
                        },
                    )
                result = pipeline.run(
                    sink=sink,
                    timeout=self.settings.genblaze_timeout_seconds,
                    max_retries=1,
                )
        except Exception as exc:
            raise MediaGenerationError(
                "Genblaze image generation failed",
                run_id=_failure_run_id(),
                provider=self.provider_name,
                model=model,
                error_type=type(exc).__name__,
            ) from exc

        successful_steps = tuple(step for step in result.run.steps if step.assets)
        if not successful_steps:
            raise MediaGenerationError(
                "All Genblaze provider steps failed",
                run_id=result.run.run_id,
                provider=self.provider_name,
                model=model,
                error_type="provider_failure",
            )
        if not result.manifest.verify():
            raise MediaGenerationError(
                "Genblaze manifest verification failed",
                run_id=result.run.run_id,
                provider=self.provider_name,
                model=model,
                error_type="manifest_verification_failed",
            )

        candidates = tuple(
            self._load_candidate(
                step,
                candidate_index,
                backend,
                rule_match,
                result.run.run_id,
            )
            for candidate_index, step in enumerate(successful_steps, start=1)
        )
        quality_outcome = evaluate_image_candidates(
            candidates,
            rule_match.rule.quality,
        )
        reject_keys = self._store_rejects(
            result.run.run_id,
            quality_outcome,
            rule_match,
        )
        if quality_outcome.winner is None:
            raise MediaGenerationError(
                "No generated candidate passed the quality gate",
                run_id=result.run.run_id,
                provider=self.provider_name,
                model=model,
                error_type="quality_gate_failed",
            )

        winner = quality_outcome.winner.candidate
        return GeneratedMedia(
            body=winner.body,
            content_type=rule_match.rule.media_type,
            run_id=result.run.run_id,
            provider=winner.provider,
            model=winner.model,
            manifest_key=sink.manifest_key_for(result.run),
            manifest_sha256=result.manifest.canonical_hash,
            winner_candidate_id=winner.id,
            reject_keys=reject_keys,
            quality_outcome=quality_outcome,
            prompt_refinement=prompt_refinement,
        )

    def _load_candidate(
        self,
        step: object,
        candidate_index: int,
        backend: S3StorageBackend,
        rule_match: RuleMatch,
        run_id: str,
    ) -> ImageCandidate:
        asset = step.assets[0]
        asset_key = backend.key_from_url(asset.url)
        if asset_key is None:
            raise MediaGenerationError(
                "Genblaze asset URL does not map to the configured B2 bucket",
                run_id=run_id,
                provider=self.provider_name,
                model=step.model,
                error_type="foreign_asset_url",
            )
        stored = self.storage.get_object(asset_key)
        if stored is None:
            raise MediaGenerationError(
                "Genblaze asset is missing from B2 after pipeline completion",
                run_id=run_id,
                provider=self.provider_name,
                model=step.model,
                error_type="missing_stored_asset",
            )
        if asset.sha256 != stored.sha256:
            raise MediaGenerationError(
                "Genblaze asset hash does not match B2 bytes",
                run_id=run_id,
                provider=self.provider_name,
                model=step.model,
                error_type="asset_hash_mismatch",
            )

        body = stored.body
        if len(body) <= rule_match.rule.quality.max_bytes:
            try:
                body = _encode_for_promotion(body, rule_match.rule.media_type)
            except (Image.DecompressionBombError, OSError, ValueError):
                # Keep bad provider output as reject evidence and evaluate the
                # remaining candidates instead of failing the whole run.
                pass
        return ImageCandidate(
            id=f"candidate_{candidate_index}",
            body=body,
            content_type=rule_match.rule.media_type,
            provider=step.provider,
            model=step.model,
        )

    def _store_rejects(
        self,
        run_id: str,
        outcome: QualityOutcome,
        rule_match: RuleMatch,
    ) -> tuple[str, ...]:
        extension = rule_match.rule.quality.required_format
        keys: list[str] = []
        for evaluation in outcome.rejected:
            key = f"rejects/{run_id}/{evaluation.candidate.id}.{extension}"
            self.storage.put_object(
                key,
                evaluation.candidate.body,
                content_type=evaluation.candidate.content_type,
                metadata={
                    "run-id": run_id,
                    "candidate-id": evaluation.candidate.id,
                    "quality-passed": str(evaluation.passed).lower(),
                    "quality-reasons": ",".join(evaluation.reasons),
                    "width": str(evaluation.width),
                    "height": str(evaluation.height),
                    "format": evaluation.format,
                    "rule-sha256": rule_match.rule_sha256,
                    "origin-status": "rejected",
                },
            )
            keys.append(key)
        return tuple(keys)


class DeterministicImageGenerator:
    provider_name = "deterministic-fixture"
    model_name = "pillow-fixture-v1"

    def generate(self, rule_match: RuleMatch) -> GeneratedMedia:
        if rule_match.rule.media_type != "image/png":
            raise MediaGenerationError(
                f"Fixture generator does not support {rule_match.rule.media_type!r}",
                run_id=_failure_run_id(),
                provider=self.provider_name,
                model=self.model_name,
                error_type="unsupported_media_type",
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
        draw.multiline_text(
            (inner + margin, height // 2),
            f"Generated origin fixture\n{rule_match.key}",
            fill=(20, 24, 31),
            spacing=10,
            anchor="lm",
        )

        output = BytesIO()
        image.save(output, format="PNG", optimize=True)
        return GeneratedMedia(
            body=output.getvalue(),
            content_type="image/png",
            run_id=f"run_fixture_{uuid4().hex[:12]}",
            provider=self.provider_name,
            model=self.model_name,
            manifest_key="",
            manifest_sha256="",
        )


def _dimensions(rule_match: RuleMatch) -> tuple[int, int]:
    width = rule_match.rule.quality.min_width
    height = rule_match.rule.quality.min_height
    return (1024, 1024) if width == height else (1328, 800)


def _encode_for_promotion(body: bytes, target_media_type: str) -> bytes:
    with Image.open(BytesIO(body)) as image:
        if image.width * image.height > MAX_DECODED_IMAGE_PIXELS:
            raise ValueError("Decoded image exceeds the pixel safety limit")
        target_format = {
            "image/jpeg": "JPEG",
            "image/png": "PNG",
        }.get(target_media_type)
        if target_format is None:
            raise ValueError(f"Unsupported promotion media type: {target_media_type}")
        if image.format == target_format:
            return body

        output = BytesIO()
        converted = image.convert("RGB") if target_format == "JPEG" else image
        converted.save(output, format=target_format, optimize=True)
        return output.getvalue()


def _failure_run_id() -> str:
    return f"run_failed_{uuid4().hex[:12]}"
