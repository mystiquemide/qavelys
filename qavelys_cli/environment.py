from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from qavelys_cli.models import CheckResult


SECRET_NAMES = {
    "BACKBLAZE_B2_KEY_ID",
    "BACKBLAZE_B2_APPLICATION_KEY",
    "NVIDIA_API_KEY",
    "GROQ_API_KEY",
    "ORIGIN_GENERATION_TOKEN",
}

REQUIRED_INTEGRATIONS = (
    "BACKBLAZE_B2_ENDPOINT",
    "BACKBLAZE_B2_REGION",
    "BACKBLAZE_B2_BUCKET",
    "BACKBLAZE_B2_KEY_ID",
    "BACKBLAZE_B2_APPLICATION_KEY",
    "NVIDIA_API_KEY",
    "GROQ_API_KEY",
)

NUMERIC_FIELDS = (
    "ORIGIN_MAX_GENERATIONS_PER_MINUTE",
    "ORIGIN_MAX_GENERATIONS_PER_CLIENT_PER_HOUR",
    "ORIGIN_MAX_GENERATIONS_PER_DAY",
    "GENBLAZE_TIMEOUT_SECONDS",
    "GROQ_TIMEOUT_SECONDS",
    "QUALITY_GATE_MIN_WIDTH",
    "QUALITY_GATE_MIN_HEIGHT",
    "QUALITY_GATE_MAX_BYTES",
)


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        values[name.strip()] = value.strip().strip("'\"")
    return values


def config_checks(repo: Path, environment: str) -> list[CheckResult]:
    env_path = repo / ".env.local"
    values = read_env(env_path)
    checks: list[CheckResult] = []
    checks.append(
        CheckResult(
            id="config.file",
            name="Local environment file",
            status="pass" if values else "warn",
            duration_ms=0,
            evidence=[f"{env_path.name}: {'found' if values else 'not found'}"],
            suggested_fix=None if values else "Create .env.local from .env.example.",
        )
    )

    missing = [name for name in REQUIRED_INTEGRATIONS if not values.get(name)]
    checks.append(
        CheckResult(
            id="config.integrations",
            name="Required integration configuration",
            status="pass" if not missing else ("fail" if environment == "production" else "warn"),
            duration_ms=0,
            evidence=[
                f"{name}: {'present' if values.get(name) else 'missing'}"
                for name in REQUIRED_INTEGRATIONS
            ],
            error=f"Missing {len(missing)} required values." if missing else None,
            suggested_fix="Set the missing values in an untracked environment file." if missing else None,
        )
    )

    endpoint = values.get("BACKBLAZE_B2_ENDPOINT", "")
    endpoint_valid = not endpoint or (
        urlparse(endpoint).scheme == "https"
        and endpoint.endswith(".backblazeb2.com")
    )
    checks.append(
        CheckResult(
            id="config.b2-endpoint",
            name="B2 endpoint format",
            status="pass" if endpoint_valid else "fail",
            duration_ms=0,
            evidence=["HTTPS Backblaze endpoint" if endpoint else "Endpoint not set"],
            error=None if endpoint_valid else "B2 endpoint is not an HTTPS Backblaze endpoint.",
            suggested_fix="Use the S3 endpoint shown on the Backblaze bucket page." if not endpoint_valid else None,
        )
    )

    invalid_numeric = []
    for name in NUMERIC_FIELDS:
        raw = values.get(name)
        if raw:
            try:
                if int(raw) <= 0:
                    invalid_numeric.append(name)
            except ValueError:
                invalid_numeric.append(name)
    checks.append(
        CheckResult(
            id="config.numeric",
            name="Numeric configuration",
            status="pass" if not invalid_numeric else "fail",
            duration_ms=0,
            evidence=[f"{len(NUMERIC_FIELDS) - len(invalid_numeric)} numeric fields valid or defaulted"],
            error=f"Invalid numeric fields: {', '.join(invalid_numeric)}" if invalid_numeric else None,
            suggested_fix="Use positive integers for quota, timeout, size, and dimension settings." if invalid_numeric else None,
        )
    )

    auth_required = values.get("ORIGIN_REQUIRE_GENERATION_AUTH", "false").lower() == "true"
    auth_token = bool(values.get("ORIGIN_GENERATION_TOKEN"))
    auth_status = "pass" if auth_required and auth_token else (
        "fail" if environment == "production" else "warn"
    )
    checks.append(
        CheckResult(
            id="config.generation-auth",
            name="Generation access protection",
            status=auth_status,
            duration_ms=0,
            evidence=[
                f"auth required: {str(auth_required).lower()}",
                f"access token: {'present' if auth_token else 'missing'}",
            ],
            error=None if auth_status == "pass" else "Public generation access is not fully configured.",
            suggested_fix="Set ORIGIN_REQUIRE_GENERATION_AUTH=true and add a random ORIGIN_GENERATION_TOKEN." if auth_status != "pass" else None,
        )
    )
    return checks
