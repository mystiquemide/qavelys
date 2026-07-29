from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from qavelys_cli.checks import SEED_ASSET, SEED_RUN, read_only_proof_checks
from qavelys_cli.environment import config_checks
from qavelys_cli.http_client import HttpResponse
from qavelys_cli.models import CheckResult, CommandResult
from qavelys_cli.reporters import write_artifacts


def test_config_checks_mask_secret_values(tmp_path: Path) -> None:
    secret = "gsk_secret-value-that-must-not-appear"
    (tmp_path / ".env.local").write_text(
        "\n".join(
            [
                "BACKBLAZE_B2_ENDPOINT=https://s3.us-east-005.backblazeb2.com",
                "BACKBLAZE_B2_REGION=us-east-005",
                "BACKBLAZE_B2_BUCKET=test",
                "BACKBLAZE_B2_KEY_ID=key-id",
                "BACKBLAZE_B2_APPLICATION_KEY=application-key",
                "NVIDIA_API_KEY=nvidia-key",
                f"GROQ_API_KEY={secret}",
                "ORIGIN_REQUIRE_GENERATION_AUTH=true",
                "ORIGIN_GENERATION_TOKEN=access-code",
            ]
        ),
        encoding="utf-8",
    )

    serialized = json.dumps(
        [check.to_dict() for check in config_checks(tmp_path, "production")]
    )

    assert secret not in serialized
    assert "application-key" not in serialized
    assert all(check.status == "pass" for check in config_checks(tmp_path, "production"))


def test_read_only_flow_cross_checks_asset_receipt_and_integrity(monkeypatch) -> None:
    def fake_request(url: str, *, timeout: float, headers=None) -> HttpResponse:
        del timeout, headers
        if "/api/assets/" in url:
            return HttpResponse(
                status=200,
                headers={
                    "x-origin-cache": "HIT",
                    "x-origin-read-only": "true",
                    "x-origin-run-id": SEED_RUN,
                },
                body=b"\x89PNG\r\n",
            )
        if "/api/runs/" in url:
            return HttpResponse(
                status=200,
                headers={},
                body=json.dumps(
                    {
                        "run_id": SEED_RUN,
                        "asset_key": SEED_ASSET,
                        "status": "completed",
                    }
                ).encode(),
            )
        return HttpResponse(
            status=200,
            headers={},
            body=json.dumps(
                {"verified": True, "checks": {"receipt": True, "asset": True}}
            ).encode(),
        )

    monkeypatch.setattr("qavelys_cli.checks.request", fake_request)

    results = read_only_proof_checks("https://example.test", 1)

    assert [result.status for result in results] == ["pass", "pass", "pass"]
    assert all("/assets/" not in item for result in results for item in result.evidence)


def test_reporters_write_stable_json_markdown_and_junit(tmp_path: Path) -> None:
    now = datetime.now(UTC)
    result = CommandResult(
        command="test",
        environment="ci",
        started_at=now,
        completed_at=now,
        checks=[
            CheckResult(
                id="test.pass",
                name="Passing check",
                status="pass",
                duration_ms=1,
                evidence=["verified"],
            )
        ],
    )

    artifacts = write_artifacts(tmp_path, result)

    assert artifacts == [
        "artifacts/qa/summary.json",
        "artifacts/qa/summary.md",
        "artifacts/qa/junit.xml",
    ]
    payload = json.loads(
        (tmp_path / "artifacts/qa/summary.json").read_text(encoding="utf-8")
    )
    assert payload["schemaVersion"] == "1.0"
    assert payload["status"] == "passed"
    assert "<testsuite" in (
        tmp_path / "artifacts/qa/junit.xml"
    ).read_text(encoding="utf-8")
