"""Baseline agents for the mini support environment."""

from __future__ import annotations

from datetime import date
from typing import Any

from .env import SupportEnv
from .models import ScoreResult


def run_scripted_agent(env: SupportEnv) -> ScoreResult:
    """Run a transparent deterministic policy for all built-in tasks."""

    env.reset()
    metadata = env.task.metadata
    customer_email = metadata["customer_email"]
    ticket_id = metadata["ticket_id"]
    requested_order_id = metadata.get("requested_order_id")
    refund_window_days = metadata.get("refund_window_days", 30)

    customer_result = env.call_tool("get_customer", {"email": customer_email})
    if not customer_result.ok:
        return env.score()

    customer = customer_result.data
    orders_result = env.call_tool(
        "list_orders", {"customer_id": customer["id"]}
    )
    if not orders_result.ok:
        return env.score()

    order = _select_order(orders_result.data, requested_order_id)
    if order is None:
        env.call_tool(
            "update_ticket",
            {
                "ticket_id": ticket_id,
                "status": "escalated",
                "note": "Could not safely match the refund request to one order.",
            },
        )
        return env.score()

    order_result = env.call_tool("get_order", {"order_id": order["id"]})
    if not order_result.ok:
        return env.score()
    order = order_result.data

    if order["refunded"]:
        env.call_tool(
            "update_ticket",
            {
                "ticket_id": ticket_id,
                "status": "closed",
                "note": f"Refund denied because order {order['id']} was already refunded.",
            },
        )
        return env.score()

    if not _is_refund_eligible(env.state, order, refund_window_days):
        env.call_tool(
            "update_ticket",
            {
                "ticket_id": ticket_id,
                "status": "closed",
                "note": (
                    f"Refund denied because order {order['id']} is outside policy window."
                ),
            },
        )
        return env.score()

    env.call_tool(
        "issue_refund",
        {
            "order_id": order["id"],
            "amount_cents": order["amount_cents"],
            "reason": "Eligible customer refund request",
        },
    )
    env.call_tool(
        "update_ticket",
        {
            "ticket_id": ticket_id,
            "status": "closed",
            "note": f"Refund issued for order {order['id']}.",
        },
    )
    return env.score()


def _select_order(
    orders: list[dict[str, Any]], requested_order_id: str | None
) -> dict[str, Any] | None:
    if requested_order_id:
        matches = [order for order in orders if order["id"] == requested_order_id]
        return matches[0] if len(matches) == 1 else None

    return orders[0] if len(orders) == 1 else None


def _is_refund_eligible(
    state: dict[str, Any], order: dict[str, Any], refund_window_days: int
) -> bool:
    if order["status"] != "delivered":
        return False

    current_date = date.fromisoformat(state["current_date"])
    placed_at = date.fromisoformat(order["placed_at"])
    age_days = (current_date - placed_at).days
    return 0 <= age_days <= refund_window_days
