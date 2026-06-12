"""Command-line interface for mini-support-agent-env."""

from __future__ import annotations

import argparse
import json
from typing import Any, Sequence

from .agents import run_scripted_agent
from .env import SupportEnv
from .tasks import available_tasks, load_task


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mini-support-agent-env",
        description="Run mini customer-support agent environment tasks.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list-tasks", help="List built-in task IDs")
    list_parser.add_argument("--json", action="store_true", help="Emit JSON")

    run_parser = subparsers.add_parser("run", help="Run an agent on one task")
    run_parser.add_argument("--task", required=True, help="Task ID to run")
    run_parser.add_argument(
        "--agent",
        choices=["scripted"],
        default="scripted",
        help="Agent implementation to run",
    )
    run_parser.add_argument("--json", action="store_true", help="Emit JSON")

    args = parser.parse_args(argv)

    if args.command == "list-tasks":
        return _list_tasks(as_json=args.json)

    if args.command == "run":
        return _run_task(task_id=args.task, agent=args.agent, as_json=args.json)

    parser.error(f"Unknown command {args.command}")
    return 2


def _list_tasks(*, as_json: bool) -> int:
    tasks = [load_task(task_id) for task_id in available_tasks()]
    if as_json:
        print(
            json.dumps(
                [
                    {"id": task.id, "instruction": task.instruction}
                    for task in tasks
                ],
                indent=2,
            )
        )
        return 0

    for task in tasks:
        print(f"{task.id}\t{task.instruction}")
    return 0


def _run_task(*, task_id: str, agent: str, as_json: bool) -> int:
    task = load_task(task_id)
    env = SupportEnv(task)

    if agent == "scripted":
        score = run_scripted_agent(env)
    else:
        raise ValueError(f"Unsupported agent: {agent}")

    payload: dict[str, Any] = {
        "task_id": task.id,
        "agent": agent,
        "score": score.score,
        "passed_checks": score.passed_checks,
        "failed_checks": score.failed_checks,
        "tool_calls": env.tool_calls,
    }

    if as_json:
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Task: {task.id}")
    print(f"Agent: {agent}")
    print(f"Score: {score.score:.1f}")
    print("Passed checks:")
    for check in score.passed_checks:
        print(f"- {check}")
    if score.failed_checks:
        print("Failed checks:")
        for check in score.failed_checks:
            print(f"- {check}")
    print(f"Tool calls: {len(env.tool_calls)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
