#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
# Git runs through a resolved executable and never through a shell.
import subprocess  # nosec B404
import sys
from datetime import UTC, datetime
from pathlib import Path


REQUIRED_GIT_NAME = "MystiqueMide"
REQUIRED_GIT_EMAIL = "splashmediahub@gmail.com"
NEXT_STEPS_HEADING = "## Next Steps"


def run_git(repo: Path, *args: str, capture: bool = False) -> str:
    git = shutil.which("git")
    if not git:
        raise RuntimeError("git is not installed or not available on PATH")
    result = subprocess.run(
        [git, *args],
        cwd=repo,
        check=True,
        text=True,
        capture_output=capture,
    )  # nosec B603
    return result.stdout.strip() if capture else ""


def render_memory_update(current: str, entry: str, date: str) -> str:
    line = f"- {date}: {entry.strip()}"
    if line in current.splitlines():
        raise ValueError("This checkpoint is already recorded in memory.md")

    marker = f"\n{NEXT_STEPS_HEADING}\n"
    if marker in current:
        before, after = current.split(marker, 1)
        return f"{before.rstrip()}\n{line}\n\n{NEXT_STEPS_HEADING}\n{after}"
    return f"{current.rstrip()}\n{line}\n"


def verify_identity(repo: Path) -> None:
    name = run_git(repo, "config", "user.name", capture=True)
    email = run_git(repo, "config", "user.email", capture=True)
    if (name, email) != (REQUIRED_GIT_NAME, REQUIRED_GIT_EMAIL):
        raise RuntimeError(
            "Git identity must be "
            f"{REQUIRED_GIT_NAME} <{REQUIRED_GIT_EMAIL}> before checkpointing"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Record a Qavelys checkpoint, commit it, and push it."
    )
    parser.add_argument("entry", help="One factual sentence for memory.md")
    parser.add_argument(
        "--commit",
        required=True,
        help="Git commit message for this checkpoint",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs and print the memory entry without changing files",
    )
    parser.add_argument(
        "--no-push",
        action="store_true",
        help="Commit locally without pushing. Use only when explicitly required.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo = Path(__file__).resolve().parents[1]
    memory_path = repo / "memory.md"
    date = datetime.now(UTC).date().isoformat()

    try:
        run_git(repo, "rev-parse", "--show-toplevel", capture=True)
        verify_identity(repo)
        updated = render_memory_update(
            memory_path.read_text(encoding="utf-8"),
            args.entry,
            date,
        )
        if args.dry_run:
            print(f"- {date}: {args.entry.strip()}")
            return 0

        memory_path.write_text(updated, encoding="utf-8")
        run_git(repo, "add", "-A")
        if not run_git(repo, "diff", "--cached", "--name-only", capture=True):
            raise RuntimeError("No checkpoint changes are staged")
        run_git(repo, "commit", "-m", args.commit)
        if not args.no_push:
            run_git(repo, "push", "origin", "HEAD")
        print(run_git(repo, "rev-parse", "--short", "HEAD", capture=True))
        return 0
    except (OSError, subprocess.CalledProcessError, RuntimeError, ValueError) as exc:
        print(f"checkpoint failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
