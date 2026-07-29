from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from qavelys_cli.checks import (
    api_checks,
    auth_checks,
    deployment_checks,
    doctor_checks,
    health_checks,
    process_check,
    read_only_proof_checks,
)
from qavelys_cli.environment import config_checks
from qavelys_cli.models import CheckResult, CommandResult
from qavelys_cli.reporters import print_human, write_artifacts


REPO = Path(__file__).resolve().parents[1]


def add_runtime_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--url",
        default=os.getenv("QAVELYS_URL", "http://127.0.0.1:8000"),
        help="Application base URL (default: QAVELYS_URL or localhost:8000)",
    )
    parser.add_argument(
        "--environment",
        choices=("local", "ci", "production"),
        default=os.getenv("QAVELYS_ENVIRONMENT", "local"),
    )
    parser.add_argument("--timeout", type=float, default=120.0, help="Timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Print stable JSON output")
    parser.add_argument("--quiet", action="store_true", help="Print only the final status")
    parser.add_argument("--verbose", action="store_true", help="Reserved for expanded evidence")
    parser.add_argument("--ci", action="store_true", help="Use CI-oriented output and exit codes")


def leaf(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    name: str,
    help_text: str,
) -> argparse.ArgumentParser:
    parser = subparsers.add_parser(name, help=help_text)
    add_runtime_flags(parser)
    return parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qavelys",
        description="Read-only production QA, diagnostics, and release verification.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    leaf(sub, "health", "Check the running application and integration readiness")
    leaf(sub, "doctor", "Inspect local runtime, dependencies, configuration, and service")

    config = sub.add_parser("config", help="Validate configuration without printing secrets")
    config_sub = config.add_subparsers(dest="config_command", required=True)
    leaf(config_sub, "check", "Validate local and environment-specific configuration")

    auth = sub.add_parser("auth", help="Verify generation authentication")
    auth_sub = auth.add_subparsers(dest="auth_command", required=True)
    leaf(auth_sub, "check", "Probe missing and invalid bearer codes without generating")

    api = sub.add_parser("api", help="Verify the real HTTP API")
    api_sub = api.add_subparsers(dest="api_command", required=True)
    leaf(api_sub, "check", "Validate OpenAPI and read-only proof routes")

    flow = sub.add_parser("flow", help="List or run real product flows")
    flow_sub = flow.add_subparsers(dest="flow_command", required=True)
    leaf(flow_sub, "list", "List implemented safe product flows")
    flow_run = leaf(flow_sub, "run", "Run a named product flow")
    flow_run.add_argument("flow_name", choices=("read-only-proof",))

    test = leaf(sub, "test", "Run repository verification suites")
    test.add_argument(
        "suite",
        nargs="?",
        choices=("backend", "frontend", "e2e", "all"),
        default="all",
    )
    leaf(sub, "lint", "Run backend security lint and frontend lint")
    leaf(sub, "typecheck", "Run frontend and Cloudflare type checks")
    leaf(sub, "build", "Build frontend, Cloudflare bundle, and production image")

    qa = leaf(sub, "qa", "Run standard or full release QA")
    qa.add_argument("level", nargs="?", choices=("full",), default=None)

    deploy = sub.add_parser("deploy", help="Verify an existing deployment")
    deploy_sub = deploy.add_subparsers(dest="deploy_command", required=True)
    leaf(deploy_sub, "check", "Run read-only static, header, API, auth, and proof checks")

    leaf(sub, "diagnose", "Collect ranked local and service diagnostics")
    report = leaf(sub, "report", "Print the latest QA artifact")
    report.add_argument("--format", choices=("human", "json"), default="human")
    return parser


def _process_suite(args: argparse.Namespace, suite: str) -> list[CheckResult]:
    timeout = max(args.timeout, 30)
    checks: list[CheckResult] = []
    if suite in {"backend", "all"}:
        checks.append(
            process_check(
                REPO,
                check_id="test.backend",
                name="Backend test suite",
                command=[".venv/bin/python", "-m", "pytest", "-q"],
                timeout=timeout,
            )
        )
    if suite in {"frontend", "all"}:
        checks.extend(
            [
                process_check(
                    REPO,
                    check_id="test.frontend-lint",
                    name="Frontend lint",
                    command=["npm", "run", "lint"],
                    timeout=timeout,
                    cwd=REPO / "frontend",
                ),
                process_check(
                    REPO,
                    check_id="test.frontend-build",
                    name="Frontend typecheck and build",
                    command=["npm", "run", "build"],
                    timeout=timeout,
                    cwd=REPO / "frontend",
                ),
            ]
        )
    if suite in {"e2e", "all"}:
        checks.append(
            process_check(
                REPO,
                check_id="test.e2e",
                name="Desktop and mobile browser tests",
                command=["npm", "run", "test:e2e"],
                timeout=max(timeout, 180),
                cwd=REPO / "frontend",
            )
        )
    return checks


def _lint_checks(args: argparse.Namespace) -> list[CheckResult]:
    return [
        process_check(
            REPO,
            check_id="lint.frontend",
            name="Frontend lint",
            command=["npm", "run", "lint"],
            timeout=args.timeout,
            cwd=REPO / "frontend",
        ),
        process_check(
            REPO,
            check_id="lint.backend-security",
            name="Backend static security scan",
            command=[
                ".venv/bin/python",
                "-m",
                "bandit",
                "-r",
                "backend/app",
                "backend/scripts",
                "qavelys_cli",
                "-x",
                "qavelys_cli/tests",
                "-q",
            ],
            timeout=args.timeout,
        ),
    ]


def _typecheck_checks(args: argparse.Namespace) -> list[CheckResult]:
    return [
        process_check(
            REPO,
            check_id="typecheck.frontend",
            name="Frontend TypeScript",
            command=["npx", "tsc", "-b", "--pretty", "false"],
            timeout=args.timeout,
            cwd=REPO / "frontend",
        ),
        process_check(
            REPO,
            check_id="typecheck.cloudflare",
            name="Cloudflare Worker TypeScript",
            command=["npm", "run", "typecheck"],
            timeout=args.timeout,
            cwd=REPO / "cloudflare",
        ),
    ]


def _build_checks(args: argparse.Namespace) -> list[CheckResult]:
    return [
        process_check(
            REPO,
            check_id="build.frontend",
            name="Frontend production build",
            command=["npm", "run", "build"],
            timeout=args.timeout,
            cwd=REPO / "frontend",
        ),
        process_check(
            REPO,
            check_id="build.cloudflare",
            name="Cloudflare deployment dry-run",
            command=["npm", "run", "check"],
            timeout=max(args.timeout, 180),
            cwd=REPO / "cloudflare",
        ),
        process_check(
            REPO,
            check_id="build.container",
            name="Production container build",
            command=["docker", "build", "--tag", "qavelys:qa", "."],
            timeout=max(args.timeout, 300),
        ),
    ]


def _qa_checks(args: argparse.Namespace, full: bool) -> list[CheckResult]:
    checks = config_checks(REPO, args.environment)
    checks.extend(health_checks(args.url, args.timeout))
    checks.extend(auth_checks(args.url, args.timeout))
    checks.extend(api_checks(args.url, args.timeout))
    if full:
        checks.extend(
            [
                process_check(
                    REPO,
                    check_id="dependencies.python",
                    name="Python dependency consistency",
                    command=[".venv/bin/python", "-m", "pip", "check"],
                    timeout=args.timeout,
                ),
                *_lint_checks(args),
                *_typecheck_checks(args),
                *_process_suite(args, "all"),
                *_build_checks(args),
            ]
        )
        checks.extend(deployment_checks(args.url, args.timeout, args.environment))
    return checks


def execute(args: argparse.Namespace) -> tuple[str, list[CheckResult]]:
    command = args.command
    if command == "health":
        return "health", health_checks(args.url, args.timeout)
    if command == "doctor":
        return "doctor", doctor_checks(REPO, args.url, args.timeout, args.environment)
    if command == "config":
        return "config check", config_checks(REPO, args.environment)
    if command == "auth":
        return "auth check", auth_checks(args.url, args.timeout)
    if command == "api":
        return "api check", api_checks(args.url, args.timeout)
    if command == "flow" and args.flow_command == "list":
        return "flow list", [
            CheckResult(
                id="flow.read-only-proof",
                name="read-only-proof",
                status="pass",
                duration_ms=0,
                evidence=["B2 HIT -> receipt -> 9 integrity checks", "State changes: none"],
            )
        ]
    if command == "flow":
        return f"flow run {args.flow_name}", read_only_proof_checks(args.url, args.timeout)
    if command == "test":
        return f"test {args.suite}", _process_suite(args, args.suite)
    if command == "lint":
        return "lint", _lint_checks(args)
    if command == "typecheck":
        return "typecheck", _typecheck_checks(args)
    if command == "build":
        return "build", _build_checks(args)
    if command == "qa":
        full = args.level == "full"
        return "qa full" if full else "qa", _qa_checks(args, full)
    if command == "deploy":
        return "deploy check", deployment_checks(args.url, args.timeout, args.environment)
    if command == "diagnose":
        checks = doctor_checks(REPO, args.url, args.timeout, args.environment)
        checks.extend(auth_checks(args.url, args.timeout))
        checks.extend(api_checks(args.url, args.timeout))
        if any(
            check.id in {"config.generation-auth", "health.auth", "auth.configured"}
            and check.status == "warn"
            for check in checks
        ):
            checks.append(
                CheckResult(
                    id="diagnose.confirmed-generation-auth",
                    name="Confirmed finding: generation secret",
                    status="warn",
                    duration_ms=0,
                    evidence=[
                        "Confirmed: generation is fail-closed because no access secret is installed."
                    ],
                    suggested_fix="Install ORIGIN_GENERATION_TOKEN only in the final deployment secret store.",
                )
            )
        return "diagnose", checks
    raise ValueError(f"Unsupported command: {command}")


def print_latest_report(args: argparse.Namespace) -> int:
    path = REPO / "artifacts" / "qa" / "summary.json"
    if not path.is_file():
        print("No QA report exists. Run `python -m qavelys_cli qa` first.", file=sys.stderr)
        return 1
    payload = json.loads(path.read_text(encoding="utf-8"))
    if args.format == "json" or args.json:
        print(json.dumps(payload, indent=2))
    else:
        print((REPO / "artifacts" / "qa" / "summary.md").read_text(encoding="utf-8"))
    return 1 if payload.get("status") == "failed" else 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.ci and args.environment == "local":
        args.environment = "ci"
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.command == "report":
        return print_latest_report(args)

    started = datetime.now(UTC)
    try:
        command_name, checks = execute(args)
    except (OSError, ValueError) as exc:
        command_name = args.command
        checks = [
            CheckResult(
                id="cli.internal",
                name="CLI execution",
                status="fail",
                duration_ms=0,
                evidence=[],
                error=f"{type(exc).__name__}: {exc}",
                suggested_fix="Run with a valid command and inspect the generated report.",
            )
        ]
    result = CommandResult(
        command=command_name,
        environment=args.environment,
        started_at=started,
        completed_at=datetime.now(UTC),
        checks=checks,
    )
    write_artifacts(REPO, result)
    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print_human(result, quiet=args.quiet)
    return 1 if result.status == "failed" else 0
