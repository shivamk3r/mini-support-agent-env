from __future__ import annotations

import json
import subprocess
import sys


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "mini_support_agent_env.cli", *args],
        check=False,
        capture_output=True,
        text=True,
    )


def test_list_tasks_prints_task_ids() -> None:
    result = run_cli("list-tasks")

    assert result.returncode == 0
    assert "refund_eligible_recent_order" in result.stdout
    assert "escalate_unmatched_order" in result.stdout


def test_run_scripted_agent_prints_score() -> None:
    result = run_cli(
        "run",
        "--task",
        "refund_eligible_recent_order",
        "--agent",
        "scripted",
    )

    assert result.returncode == 0
    assert "Score: 1.0" in result.stdout
    assert "Tool calls:" in result.stdout


def test_run_json_returns_valid_json() -> None:
    result = run_cli(
        "run",
        "--task",
        "refund_eligible_recent_order",
        "--agent",
        "scripted",
        "--json",
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["task_id"] == "refund_eligible_recent_order"
    assert payload["score"] == 1.0
    assert payload["failed_checks"] == []
    assert payload["tool_calls"]
