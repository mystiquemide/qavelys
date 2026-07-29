from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess  # nosec B404
import time
import urllib.error
from pathlib import Path
from urllib.parse import urljoin

from qavelys_cli.environment import config_checks
from qavelys_cli.http_client import request
from qavelys_cli.models import CheckResult


SEED_ASSET = "demo/curl-e2e-fixed-20260729112509.png"
SEED_RUN = "3a6e355e-84ee-4049-9a51-96962a5b11b7"


def _url(base_url: str, path: str) -> str:
    return urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))


def _timed_result(
    started: float,
    *,
    check_id: str,
    name: str,
    status: str,
    evidence: list[str],
    error: str | None = None,
    suggested_fix: str | None = None,
) -> CheckResult:
    return CheckResult(
        id=check_id,
        name=name,
        status=status,  # type: ignore[arg-type]
        duration_ms=int((time.monotonic() - started) * 1000),
        evidence=evidence,
        error=error,
        suggested_fix=suggested_fix,
    )


def health_checks(base_url: str, timeout: float) -> list[CheckResult]:
    started = time.monotonic()
    try:
        response = request(_url(base_url, "/health"), timeout=timeout)
        body = response.json()
        required = {"status", "service", "b2", "genblaze", "groq", "origin"}
        schema_ok = required.issubset(body)
        service_ok = response.status == 200 and body.get("status") == "ok"
        b2 = body.get("b2") if isinstance(body.get("b2"), dict) else {}
        genblaze = body.get("genblaze") if isinstance(body.get("genblaze"), dict) else {}
        groq = body.get("groq") if isinstance(body.get("groq"), dict) else {}
        origin = body.get("origin") if isinstance(body.get("origin"), dict) else {}
        checks = [
            _timed_result(
                started,
                check_id="health.http",
                name="Application health endpoint",
                status="pass" if service_ok and schema_ok else "fail",
                evidence=[
                    f"GET /health -> {response.status}",
                    f"service status: {body.get('status', 'missing')}",
                    f"schema fields: {'valid' if schema_ok else 'incomplete'}",
                ],
                error=None if service_ok and schema_ok else "Health endpoint did not return the expected service contract.",
                suggested_fix="Start the production app and inspect /health." if not service_ok else None,
            ),
            CheckResult(
                id="health.integrations",
                name="Runtime integrations",
                status="pass" if all(
                    item.get("configured") for item in (b2, genblaze, groq)
                ) else "warn",
                duration_ms=0,
                evidence=[
                    f"B2 configured: {str(bool(b2.get('configured'))).lower()}",
                    f"Genblaze configured: {str(bool(genblaze.get('configured'))).lower()}",
                    f"Groq configured: {str(bool(groq.get('configured'))).lower()}",
                ],
                suggested_fix="Configure missing integrations before running a live generation." if not all(
                    item.get("configured") for item in (b2, genblaze, groq)
                ) else None,
            ),
            CheckResult(
                id="health.auth",
                name="Runtime generation protection",
                status="pass" if (
                    origin.get("generation_auth_required")
                    and origin.get("generation_auth_configured")
                ) else "warn",
                duration_ms=0,
                evidence=[
                    f"auth required: {str(bool(origin.get('generation_auth_required'))).lower()}",
                    f"auth configured: {str(bool(origin.get('generation_auth_configured'))).lower()}",
                ],
                suggested_fix="Set a deployment-only ORIGIN_GENERATION_TOKEN before public launch." if not origin.get("generation_auth_configured") else None,
            ),
        ]
        serialized_keys = set()
        for section in body.values():
            if isinstance(section, dict):
                serialized_keys.update(section)
        forbidden = {
            "endpoint",
            "bucket",
            "model",
            "public_base_url",
            "rules_path",
            "allowed_prefixes",
        }
        exposed = sorted(serialized_keys & forbidden)
        checks.append(
            CheckResult(
                id="health.public-surface",
                name="Public health response is minimal",
                status="pass" if not exposed else "fail",
                duration_ms=0,
                evidence=[
                    "No infrastructure names or paths exposed"
                    if not exposed
                    else f"Exposed fields: {', '.join(exposed)}"
                ],
                error="Health response exposes deployment details." if exposed else None,
                suggested_fix="Return presence flags and readiness only." if exposed else None,
            )
        )
        return checks
    except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError) as exc:
        return [
            _timed_result(
                started,
                check_id="health.http",
                name="Application health endpoint",
                status="fail",
                evidence=[f"GET {_url(base_url, '/health')} failed"],
                error=f"{type(exc).__name__}: {exc}",
                suggested_fix="Start Qavelys or pass the correct --url.",
            )
        ]


def auth_checks(base_url: str, timeout: float) -> list[CheckResult]:
    started = time.monotonic()
    probe = "/assets/demo/qavelys-auth-read-only-probe.png"
    try:
        missing = request(_url(base_url, probe), timeout=timeout)
        wrong = request(
            _url(base_url, probe),
            timeout=timeout,
            headers={"Authorization": "Bearer qavelys-invalid-probe"},
        )
        protected = missing.status in {401, 503} and wrong.status in {403, 503}
        configured = (missing.status, wrong.status) == (401, 403)
        return [
            _timed_result(
                started,
                check_id="auth.fail-closed",
                name="Generation endpoint fails closed",
                status="pass" if protected else "fail",
                evidence=[
                    f"missing code -> {missing.status}",
                    f"invalid code -> {wrong.status}",
                    "No valid generation request was sent.",
                ],
                error=None if protected else "Generation endpoint accepted an unauthenticated probe.",
                suggested_fix="Require bearer authentication before storage lookup or generation." if not protected else None,
            ),
            CheckResult(
                id="auth.configured",
                name="Generation access code configured",
                status="pass" if configured else "warn",
                duration_ms=0,
                evidence=[
                    "Configured and rejecting invalid codes" if configured else "Fail-closed because no access code is configured"
                ],
                suggested_fix=None if configured else "Set ORIGIN_GENERATION_TOKEN in the deployment secret store.",
            ),
        ]
    except (OSError, urllib.error.URLError) as exc:
        return [
            _timed_result(
                started,
                check_id="auth.fail-closed",
                name="Generation endpoint fails closed",
                status="fail",
                evidence=["Authentication probe could not reach the application"],
                error=f"{type(exc).__name__}: {exc}",
                suggested_fix="Start Qavelys or pass the correct --url.",
            )
        ]


def read_only_proof_checks(base_url: str, timeout: float) -> list[CheckResult]:
    started = time.monotonic()
    try:
        asset = request(_url(base_url, f"/api/assets/{SEED_ASSET}"), timeout=timeout)
        asset_ok = (
            asset.status == 200
            and asset.headers.get("x-origin-cache") == "HIT"
            and asset.headers.get("x-origin-read-only") == "true"
            and asset.headers.get("x-origin-run-id") == SEED_RUN
            and asset.body.startswith(b"\x89PNG")
        )
        receipt_response = request(_url(base_url, f"/api/runs/{SEED_RUN}"), timeout=timeout)
        receipt = receipt_response.json()
        receipt_ok = (
            receipt_response.status == 200
            and receipt.get("run_id") == SEED_RUN
            and receipt.get("asset_key") == SEED_ASSET
            and receipt.get("status") == "completed"
        )
        verify_response = request(_url(base_url, f"/api/verify/{SEED_RUN}"), timeout=timeout)
        verify = verify_response.json()
        verification_checks = verify.get("checks")
        all_verified = (
            verify_response.status == 200
            and verify.get("verified") is True
            and isinstance(verification_checks, dict)
            and bool(verification_checks)
            and all(value is True for value in verification_checks.values())
        )
        return [
            _timed_result(
                started,
                check_id="flow.read-only-asset",
                name="Read-only B2 asset",
                status="pass" if asset_ok else "fail",
                evidence=[
                    f"status: {asset.status}",
                    f"cache: {asset.headers.get('x-origin-cache', 'missing')}",
                    f"read-only: {asset.headers.get('x-origin-read-only', 'missing')}",
                    f"bytes: {len(asset.body)}",
                ],
                error=None if asset_ok else "The seed asset did not return a verified read-only B2 HIT.",
                suggested_fix="Check B2 credentials, seed object, and /api/assets routing." if not asset_ok else None,
            ),
            CheckResult(
                id="flow.receipt",
                name="Canonical run receipt",
                status="pass" if receipt_ok else "fail",
                duration_ms=0,
                evidence=[
                    f"status: {receipt_response.status}",
                    f"run ID matches: {str(receipt.get('run_id') == SEED_RUN).lower()}",
                    f"asset key matches: {str(receipt.get('asset_key') == SEED_ASSET).lower()}",
                ],
                error=None if receipt_ok else "Receipt identity or status did not match the seed proof.",
                suggested_fix="Restore the canonical receipt or update the configured seed proof." if not receipt_ok else None,
            ),
            CheckResult(
                id="flow.integrity",
                name="Receipt integrity recomputation",
                status="pass" if all_verified else "fail",
                duration_ms=0,
                evidence=[
                    f"verified: {str(verify.get('verified') is True).lower()}",
                    f"checks passed: {sum(value is True for value in verification_checks.values()) if isinstance(verification_checks, dict) else 0}/{len(verification_checks) if isinstance(verification_checks, dict) else 0}",
                ],
                error=None if all_verified else "One or more stored proof checks failed.",
                suggested_fix="Inspect the receipt, manifest, source, reject, and final object hashes." if not all_verified else None,
            ),
        ]
    except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError) as exc:
        return [
            _timed_result(
                started,
                check_id="flow.read-only-proof",
                name="Read-only proof flow",
                status="fail",
                evidence=["The proof flow stopped before verification completed."],
                error=f"{type(exc).__name__}: {exc}",
                suggested_fix="Check the deployment URL, B2 access, seed receipt, and timeout.",
            )
        ]


def api_checks(base_url: str, timeout: float) -> list[CheckResult]:
    checks = health_checks(base_url, timeout)[:1]
    started = time.monotonic()
    try:
        openapi = request(_url(base_url, "/openapi.json"), timeout=timeout)
        schema = openapi.json()
        paths = schema.get("paths")
        required_paths = {
            "/health",
            "/assets/{key}",
            "/api/assets/{key}",
            "/api/runs",
            "/api/runs/{run_id}",
            "/api/verify/{run_id}",
        }
        contract_ok = (
            openapi.status == 200
            and isinstance(paths, dict)
            and required_paths.issubset(paths)
        )
        checks.append(
            _timed_result(
                started,
                check_id="api.openapi",
                name="OpenAPI route contract",
                status="pass" if contract_ok else "fail",
                evidence=[
                    f"GET /openapi.json -> {openapi.status}",
                    f"required paths present: {str(contract_ok).lower()}",
                ],
                error=None if contract_ok else "OpenAPI is missing one or more required routes.",
                suggested_fix="Restore the documented FastAPI route contract." if not contract_ok else None,
            )
        )
    except (OSError, ValueError, urllib.error.URLError) as exc:
        checks.append(
            _timed_result(
                started,
                check_id="api.openapi",
                name="OpenAPI route contract",
                status="fail",
                evidence=["OpenAPI could not be validated."],
                error=f"{type(exc).__name__}: {exc}",
                suggested_fix="Check /openapi.json and the application URL.",
            )
        )
    checks.extend(read_only_proof_checks(base_url, timeout))
    return checks


def deployment_checks(base_url: str, timeout: float, environment: str) -> list[CheckResult]:
    checks = health_checks(base_url, timeout)
    started = time.monotonic()
    try:
        home = request(_url(base_url, "/"), timeout=timeout)
        docs = request(_url(base_url, "/docs"), timeout=timeout)
        home_text = home.body.decode("utf-8", errors="replace")
        static_ok = (
            home.status == 200
            and docs.status == 200
            and "Qavelys" in home_text
            and "__QAVELYS_ORIGIN__" not in home_text
        )
        checks.append(
            _timed_result(
                started,
                check_id="deploy.static",
                name="Static application routes",
                status="pass" if static_ok else "fail",
                evidence=[
                    f"/ -> {home.status}",
                    f"/docs -> {docs.status}",
                    f"origin metadata resolved: {str('__QAVELYS_ORIGIN__' not in home_text).lower()}",
                ],
                error=None if static_ok else "Static application or metadata replacement failed.",
                suggested_fix="Rebuild the frontend and verify Worker Static Assets routing." if not static_ok else None,
            )
        )
        required_headers = {
            "x-content-type-options",
            "x-frame-options",
            "referrer-policy",
            "permissions-policy",
        }
        edge_headers = {"content-security-policy", "strict-transport-security"}
        base_headers_ok = required_headers.issubset(home.headers)
        edge_headers_ok = edge_headers.issubset(home.headers)
        if not base_headers_ok:
            header_status = "fail"
        elif environment == "production" and not edge_headers_ok:
            header_status = "fail"
        elif not edge_headers_ok:
            header_status = "warn"
        else:
            header_status = "pass"
        checks.append(
            CheckResult(
                id="deploy.headers",
                name="Response security headers",
                status=header_status,
                duration_ms=0,
                evidence=[
                    f"base headers: {'present' if base_headers_ok else 'missing'}",
                    f"edge-only CSP/HSTS: {'present' if edge_headers_ok else 'not present'}",
                ],
                error="Required response security headers are missing." if header_status == "fail" else None,
                suggested_fix="Serve through the Qavelys Cloudflare Worker or add equivalent headers." if header_status != "pass" else None,
            )
        )
    except (OSError, urllib.error.URLError) as exc:
        checks.append(
            _timed_result(
                started,
                check_id="deploy.static",
                name="Static application routes",
                status="fail",
                evidence=["Deployment static routes could not be reached."],
                error=f"{type(exc).__name__}: {exc}",
                suggested_fix="Check the deployment URL and service status.",
            )
        )
    auth_results = auth_checks(base_url, timeout)
    if environment == "production":
        for check in auth_results:
            if check.id == "auth.configured" and check.status == "warn":
                check.status = "fail"
                check.error = "A public deployment has no generation access secret."
    checks.extend(auth_results)
    checks.extend(read_only_proof_checks(base_url, timeout))
    return checks


def process_check(
    repo: Path,
    *,
    check_id: str,
    name: str,
    command: list[str],
    timeout: float,
    cwd: Path | None = None,
) -> CheckResult:
    started = time.monotonic()
    requested_executable = Path(command[0])
    if requested_executable.parts and len(requested_executable.parts) > 1:
        candidate = repo / requested_executable
        executable = str(candidate) if candidate.is_file() else None
    else:
        executable = shutil.which(command[0])
    if executable is None:
        return _timed_result(
            started,
            check_id=check_id,
            name=name,
            status="fail",
            evidence=[f"{command[0]} is not installed"],
            error="Required executable was not found.",
            suggested_fix=f"Install {command[0]} and retry.",
        )
    try:
        completed = subprocess.run(
            [executable, *command[1:]],
            cwd=cwd or repo,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
            env={**os.environ, "NO_COLOR": "1", "FORCE_COLOR": "0"},
        )  # nosec B603
        output = (completed.stdout + "\n" + completed.stderr).strip().splitlines()
        evidence = [line[-240:] for line in output[-4:]] or ["Command completed without output"]
        passed = completed.returncode == 0
        return _timed_result(
            started,
            check_id=check_id,
            name=name,
            status="pass" if passed else "fail",
            evidence=evidence,
            error=None if passed else f"Command exited with code {completed.returncode}.",
            suggested_fix=f"Run {' '.join(command)} directly and fix the reported failure." if not passed else None,
        )
    except subprocess.TimeoutExpired:
        return _timed_result(
            started,
            check_id=check_id,
            name=name,
            status="fail",
            evidence=[f"Timed out after {timeout:g} seconds"],
            error="Command timeout exceeded.",
            suggested_fix="Increase --timeout only after checking for a hung process.",
        )


def doctor_checks(repo: Path, base_url: str, timeout: float, environment: str) -> list[CheckResult]:
    checks: list[CheckResult] = []
    tools = {
        "python": shutil.which("python3") or shutil.which("python"),
        "node": shutil.which("node"),
        "npm": shutil.which("npm"),
        "docker": shutil.which("docker"),
        "git": shutil.which("git"),
    }
    checks.append(
        CheckResult(
            id="doctor.runtime",
            name="Runtime and toolchain",
            status="pass" if all(tools.values()) and tuple(map(int, platform.python_version_tuple()[:2])) >= (3, 12) else "fail",
            duration_ms=0,
            evidence=[
                f"Python {platform.python_version()}",
                *[f"{name}: {'found' if path else 'missing'}" for name, path in tools.items()],
            ],
            error=None if all(tools.values()) else "One or more required tools are missing.",
            suggested_fix="Install Python 3.12, Node 22, npm, Docker, and Git." if not all(tools.values()) else None,
        )
    )
    paths = (
        repo / "backend" / "app",
        repo / "frontend" / "node_modules",
        repo / "cloudflare" / "node_modules",
        repo / ".venv",
        repo / "rules.json",
        repo / "wrangler.jsonc",
    )
    missing = [str(path.relative_to(repo)) for path in paths if not path.exists()]
    checks.append(
        CheckResult(
            id="doctor.dependencies",
            name="Installed dependencies and project files",
            status="pass" if not missing else "fail",
            duration_ms=0,
            evidence=[f"{len(paths) - len(missing)}/{len(paths)} required paths found"],
            error=f"Missing: {', '.join(missing)}" if missing else None,
            suggested_fix="Install backend, frontend, and Cloudflare dependencies." if missing else None,
        )
    )
    checks.extend(config_checks(repo, environment))
    checks.extend(health_checks(base_url, timeout))
    return checks
