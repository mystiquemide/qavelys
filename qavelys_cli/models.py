from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal


Status = Literal["pass", "fail", "warn", "skip"]


@dataclass
class CheckResult:
    id: str
    name: str
    status: Status
    duration_ms: int
    evidence: list[str] = field(default_factory=list)
    error: str | None = None
    suggested_fix: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "durationMs": self.duration_ms,
            "evidence": self.evidence,
            "error": self.error,
            "suggestedFix": self.suggested_fix,
        }


@dataclass
class CommandResult:
    command: str
    environment: str
    started_at: datetime
    checks: list[CheckResult]
    completed_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    artifacts: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return "failed" if any(check.status == "fail" for check in self.checks) else "passed"

    @property
    def duration_ms(self) -> int:
        return int((self.completed_at - self.started_at).total_seconds() * 1000)

    def counts(self) -> dict[str, int]:
        return {
            status: sum(check.status == status for check in self.checks)
            for status in ("pass", "fail", "warn", "skip")
        }

    def to_dict(self) -> dict[str, object]:
        counts = self.counts()
        return {
            "schemaVersion": "1.0",
            "command": self.command,
            "status": self.status,
            "startedAt": self.started_at.isoformat(),
            "completedAt": self.completed_at.isoformat(),
            "durationMs": self.duration_ms,
            "environment": self.environment,
            "summary": {
                "passed": counts["pass"],
                "failed": counts["fail"],
                "warnings": counts["warn"],
                "skipped": counts["skip"],
            },
            "checks": [check.to_dict() for check in self.checks],
            "artifacts": self.artifacts,
        }
