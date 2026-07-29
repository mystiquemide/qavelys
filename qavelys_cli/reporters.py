from __future__ import annotations

import json
from html import escape
from pathlib import Path

from qavelys_cli.models import CommandResult


def write_artifacts(repo: Path, result: CommandResult) -> list[str]:
    artifact_dir = repo / "artifacts" / "qa"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    json_path = artifact_dir / "summary.json"
    markdown_path = artifact_dir / "summary.md"
    junit_path = artifact_dir / "junit.xml"
    result.artifacts = [
        str(json_path.relative_to(repo)),
        str(markdown_path.relative_to(repo)),
        str(junit_path.relative_to(repo)),
    ]
    json_path.write_text(
        json.dumps(result.to_dict(), indent=2) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# Qavelys QA Report",
        "",
        f"- Command: `{result.command}`",
        f"- Result: **{result.status.upper()}**",
        f"- Environment: `{result.environment}`",
        f"- Duration: `{result.duration_ms} ms`",
        "",
        "| Status | Check | Duration | Evidence |",
        "|---|---|---:|---|",
    ]
    for check in result.checks:
        evidence = "<br>".join(check.evidence) or "-"
        lines.append(
            f"| {check.status.upper()} | {check.name} | {check.duration_ms} ms | {evidence} |"
        )
        if check.error:
            label = "Failure" if check.status == "fail" else "Warning"
            lines.append(f"|  | {label} |  | {check.error} |")
        if check.suggested_fix:
            lines.append(f"|  | Suggested fix |  | {check.suggested_fix} |")
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<testsuite name="qavelys-qa" tests="{len(result.checks)}" '
            f'failures="{result.counts()["fail"]}" '
            f'skipped="{result.counts()["skip"]}" '
            f'time="{result.duration_ms / 1000:.3f}">'
        ),
    ]
    for check in result.checks:
        xml_lines.append(
            f'  <testcase classname="qavelys.qa" name="{escape(check.id, quote=True)}" '
            f'time="{check.duration_ms / 1000:.3f}">'
        )
        if check.status == "fail":
            xml_lines.append(
                f'    <failure message="{escape(check.error or "Check failed", quote=True)}">'
                f'{escape(check.suggested_fix or "")}</failure>'
            )
        elif check.status == "skip":
            xml_lines.append("    <skipped />")
        xml_lines.append(
            f'    <system-out>{escape(chr(10).join(check.evidence))}</system-out>'
        )
        xml_lines.append("  </testcase>")
    xml_lines.append("</testsuite>")
    junit_path.write_text("\n".join(xml_lines) + "\n", encoding="utf-8")
    return result.artifacts


def print_human(result: CommandResult, quiet: bool = False) -> None:
    if quiet:
        print(result.status.upper())
        return
    print("Qavelys QA")
    print()
    for check in result.checks:
        duration = f"{check.duration_ms}ms"
        detail = check.evidence[0] if check.evidence else ""
        print(f"{check.status.upper():4}  {check.name:<34} {duration:>8}  {detail}")
        if check.error:
            label = "Failure" if check.status == "fail" else "Warning"
            print(f"      {label}: {check.error}")
        if check.suggested_fix:
            print(f"      Fix: {check.suggested_fix}")
    print()
    print(f"Result: {result.status.upper()}")
    print("Artifacts: artifacts/qa/summary.json, summary.md, junit.xml")
