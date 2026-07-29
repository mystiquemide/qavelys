from __future__ import annotations

from fastapi import FastAPI

from app.config import get_settings


app = FastAPI(
    title="Generative S3 Origin",
    summary="A generative media origin backed by Backblaze B2 and Genblaze.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, object]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "generative-s3-origin",
        "b2": {
            "configured": settings.b2_configured,
            "endpoint": settings.backblaze_b2_endpoint,
            "region": settings.backblaze_b2_region,
            "bucket": settings.backblaze_b2_bucket,
            "key_id_present": settings.backblaze_b2_key_id_present,
            "application_key_present": settings.backblaze_b2_application_key_present,
        },
        "genblaze": {
            "configured": settings.genblaze_configured,
            "provider_mode": settings.genblaze_provider_mode,
            "default_image_provider": settings.genblaze_default_image_provider,
            "gmi_api_key_present": settings.gmi_api_key_present,
        },
        "groq": {
            "configured": settings.groq_configured,
            "model": settings.groq_model,
            "api_key_present": settings.groq_api_key_present,
        },
        "origin": {
            "public_base_url": settings.origin_public_base_url,
            "allowed_prefixes": settings.origin_allowed_prefixes,
            "rules_path": settings.origin_rules_path,
            "max_generations_per_minute": settings.origin_max_generations_per_minute,
        },
        "quality_gate": {
            "model_check_enabled": settings.quality_gate_enable_model_check,
            "min_width": settings.quality_gate_min_width,
            "min_height": settings.quality_gate_min_height,
            "max_bytes": settings.quality_gate_max_bytes,
        },
    }
