from __future__ import annotations

from mini_support_agent_env import SupportEnv, available_tasks, load_task
from mini_support_agent_env.agents import run_scripted_agent


def test_scripted_baseline_solves_all_tasks() -> None:
    for task_id in available_tasks():
        env = SupportEnv(load_task(task_id))
        score = run_scripted_agent(env)

        assert score.score == 1.0, (task_id, score.failed_checks)


def test_noop_agent_scores_zero() -> None:
    env = SupportEnv(load_task("refund_eligible_recent_order"))

    score = env.score()

    assert score.score == 0.0
    assert score.failed_checks


def test_incorrect_refund_amount_fails_scoring() -> None:
    env = SupportEnv(load_task("refund_eligible_recent_order"))
    env.call_tool(
        "issue_refund",
        {
            "order_id": "ord_1001",
            "amount_cents": 100,
            "reason": "Wrong amount",
        },
    )
    env.call_tool(
        "update_ticket",
        {
            "ticket_id": "ticket_1001",
            "status": "closed",
            "note": "Refund issued for order ord_1001.",
        },
    )

    score = env.score()

    assert score.score == 0.0
    assert "full refund exists for ord_1001" in score.failed_checks


def test_incorrect_order_fails_scoring() -> None:
    env = SupportEnv(load_task("refund_correct_order_multiple_orders"))
    env.call_tool(
        "issue_refund",
        {
            "order_id": "ord_4001",
            "amount_cents": 2500,
            "reason": "Wrong order",
        },
    )
    env.call_tool(
        "update_ticket",
        {
            "ticket_id": "ticket_4002",
            "status": "closed",
            "note": "Refund issued for order ord_4001.",
        },
    )

    score = env.score()

    assert score.score == 0.0
    assert "full refund exists for requested order ord_4002" in score.failed_checks
    assert "no refund exists for the non-requested order ord_4001" in score.failed_checks


def test_incorrect_ticket_status_fails_scoring() -> None:
    env = SupportEnv(load_task("escalate_unmatched_order"))
    env.call_tool(
        "update_ticket",
        {
            "ticket_id": "ticket_5001",
            "status": "closed",
            "note": "Could not safely match the refund request to one order.",
        },
    )

    score = env.score()

    assert score.score == 0.0
    assert "ticket_5001 is escalated" in score.failed_checks
