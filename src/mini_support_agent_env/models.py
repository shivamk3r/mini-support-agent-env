"""Shared data models for tasks, tool calls, and scoring."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Task:
    """A deterministic support-agent task."""

    id: str
    instruction: str
    initial_state: dict[str, Any]
    checks: list[dict[str, Any]]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolResult:
    """Result returned by every tool call."""

    ok: bool
    data: Any = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "data": self.data, "error": self.error}


@dataclass
class ScoreResult:
    """Binary score plus human-readable check details."""

    score: float
    passed_checks: list[str]
    failed_checks: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "passed_checks": self.passed_checks,
            "failed_checks": self.failed_checks,
        }
