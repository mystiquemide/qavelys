from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_environment() -> None:
    load_dotenv(PROJECT_ROOT / ".env.local")
    load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    backblaze_b2_endpoint: str
    backblaze_b2_region: str
    backblaze_b2_bucket: str
    backblaze_b2_key_id: str = field(repr=False)
    backblaze_b2_application_key: str = field(repr=False)
    origin_public_base_url: str
    origin_allowed_prefixes: tuple[str, ...]
    origin_rules_path: str
    origin_max_generations_per_minute: int
    origin_max_generations_per_client_per_hour: int
    origin_max_generations_per_day: int
    origin_require_generation_auth: bool
    origin_trusted_client_ip_header: str
    origin_generation_token: str = field(repr=False)
    genblaze_provider_mode: str
    genblaze_default_image_provider: str
    genblaze_image_model: str
    genblaze_timeout_seconds: int
    nvidia_api_key: str = field(repr=False)
    groq_api_key: str = field(repr=False)
    groq_model: str
    groq_prompt_refinement_enabled: bool
    groq_timeout_seconds: int
    quality_gate_enable_model_check: bool
    quality_gate_min_width: int
    quality_gate_min_height: int
    quality_gate_max_bytes: int

    @property
    def backblaze_b2_key_id_present(self) -> bool:
        return bool(self.backblaze_b2_key_id)

    @property
    def backblaze_b2_application_key_present(self) -> bool:
        return bool(self.backblaze_b2_application_key)

    @property
    def b2_configured(self) -> bool:
        return all(
            [
                self.backblaze_b2_endpoint,
                self.backblaze_b2_region,
                self.backblaze_b2_bucket,
                self.backblaze_b2_key_id_present,
                self.backblaze_b2_application_key_present,
            ]
        )

    @property
    def genblaze_configured(self) -> bool:
        return self.nvidia_api_key_present

    @property
    def nvidia_api_key_present(self) -> bool:
        return bool(self.nvidia_api_key)

    @property
    def groq_configured(self) -> bool:
        return self.groq_api_key_present

    @property
    def groq_api_key_present(self) -> bool:
        return bool(self.groq_api_key)

    @property
    def groq_prompt_refinement_configured(self) -> bool:
        return self.groq_prompt_refinement_enabled and self.groq_configured

    @property
    def generation_auth_configured(self) -> bool:
        return bool(self.origin_generation_token)

    @property
    def generation_auth_required(self) -> bool:
        return (
            self.origin_require_generation_auth
            or self.generation_auth_configured
        )


def get_settings() -> Settings:
    load_environment()
    allowed_prefixes = tuple(
        prefix.strip()
        for prefix in os.getenv("ORIGIN_ALLOWED_PREFIXES", "product/,demo/,social/").split(",")
        if prefix.strip()
    )
    return Settings(
        backblaze_b2_endpoint=os.getenv("BACKBLAZE_B2_ENDPOINT", "").strip(),
        backblaze_b2_region=os.getenv("BACKBLAZE_B2_REGION", "").strip(),
        backblaze_b2_bucket=os.getenv("BACKBLAZE_B2_BUCKET", "").strip(),
        backblaze_b2_key_id=os.getenv("BACKBLAZE_B2_KEY_ID", "").strip(),
        backblaze_b2_application_key=os.getenv("BACKBLAZE_B2_APPLICATION_KEY", "").strip(),
        origin_public_base_url=os.getenv("ORIGIN_PUBLIC_BASE_URL", "http://localhost:8000").strip(),
        origin_allowed_prefixes=allowed_prefixes,
        origin_rules_path=os.getenv("ORIGIN_RULES_PATH", "./rules.json").strip(),
        origin_max_generations_per_minute=int(os.getenv("ORIGIN_MAX_GENERATIONS_PER_MINUTE", "10")),
        origin_max_generations_per_client_per_hour=int(
            os.getenv("ORIGIN_MAX_GENERATIONS_PER_CLIENT_PER_HOUR", "3")
        ),
        origin_max_generations_per_day=int(
            os.getenv("ORIGIN_MAX_GENERATIONS_PER_DAY", "25")
        ),
        origin_require_generation_auth=os.getenv(
            "ORIGIN_REQUIRE_GENERATION_AUTH",
            "false",
        ).lower()
        == "true",
        origin_trusted_client_ip_header=os.getenv(
            "ORIGIN_TRUSTED_CLIENT_IP_HEADER",
            "",
        ).strip(),
        origin_generation_token=os.getenv("ORIGIN_GENERATION_TOKEN", "").strip(),
        genblaze_provider_mode=os.getenv("GENBLAZE_PROVIDER_MODE", "live").strip(),
        genblaze_default_image_provider=os.getenv(
            "GENBLAZE_DEFAULT_IMAGE_PROVIDER",
            "nvidia",
        ).strip(),
        genblaze_image_model=os.getenv(
            "GENBLAZE_IMAGE_MODEL",
            "black-forest-labs/flux.2-klein-4b",
        ).strip(),
        genblaze_timeout_seconds=int(os.getenv("GENBLAZE_TIMEOUT_SECONDS", "300")),
        nvidia_api_key=os.getenv("NVIDIA_API_KEY", "").strip(),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
        groq_prompt_refinement_enabled=os.getenv(
            "GROQ_PROMPT_REFINEMENT_ENABLED",
            "true",
        ).lower()
        == "true",
        groq_timeout_seconds=int(os.getenv("GROQ_TIMEOUT_SECONDS", "10")),
        quality_gate_enable_model_check=os.getenv("QUALITY_GATE_ENABLE_MODEL_CHECK", "false").lower()
        == "true",
        quality_gate_min_width=int(os.getenv("QUALITY_GATE_MIN_WIDTH", "1024")),
        quality_gate_min_height=int(os.getenv("QUALITY_GATE_MIN_HEIGHT", "576")),
        quality_gate_max_bytes=int(os.getenv("QUALITY_GATE_MAX_BYTES", "5000000")),
    )
