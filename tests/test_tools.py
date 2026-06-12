from __future__ import annotations

from copy import deepcopy

from mini_support_agent_env import SupportEnv, load_task


def test_issue_refund_mutates_state() -> None:
    env = SupportEnv(load_task("refund_eligible_recent_order"))

    result = env.call_tool(
        "issue_refund",
        {
            "order_id": "ord_1001",
            "amount_cents": 4999,
            "reason": "Test refund",
        },
    )

    assert result.ok
    assert env.state["orders"][0]["refunded"] is True
    assert env.state["refunds"] == [
        {
            "id": "refund_0001",
            "order_id": "ord_1001",
            "amount_cents": 4999,
            "reason": "Test refund",
            "created_at": "2026-01-15",
        }
    ]


def test_invalid_order_refund_fails_without_state_mutation() -> None:
    env = SupportEnv(load_task("refund_eligible_recent_order"))
    before_state = deepcopy(env.state)

    result = env.call_tool(
        "issue_refund",
        {
            "order_id": "ord_missing",
            "amount_cents": 4999,
            "reason": "Test refund",
        },
    )

    assert not result.ok
    assert env.state == before_state


def test_refunds_cannot_be_duplicated() -> None:
    env = SupportEnv(load_task("deny_already_refunded_order"))
    before_state = deepcopy(env.state)

    result = env.call_tool(
        "issue_refund",
        {
            "order_id": "ord_3001",
            "amount_cents": 7999,
            "reason": "Duplicate refund",
        },
    )

    assert not result.ok
    assert env.state == before_state


def test_invalid_ticket_status_fails_without_state_mutation() -> None:
    env = SupportEnv(load_task("refund_eligible_recent_order"))
    before_state = deepcopy(env.state)

    result = env.call_tool(
        "update_ticket",
        {
            "ticket_id": "ticket_1001",
            "status": "resolved",
            "note": "Done",
        },
    )

    assert not result.ok
    assert env.state == before_state
