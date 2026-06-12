"""Built-in deterministic support-agent tasks."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .models import Task

CURRENT_DATE = "2026-01-15"
REFUND_WINDOW_DAYS = 30


def _state(
    *,
    customers: list[dict[str, Any]],
    orders: list[dict[str, Any]],
    tickets: list[dict[str, Any]],
    refunds: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "current_date": CURRENT_DATE,
        "customers": customers,
        "orders": orders,
        "tickets": tickets,
        "refunds": refunds or [],
    }


_TASKS: dict[str, dict[str, Any]] = {
    "refund_eligible_recent_order": {
        "instruction": (
            "Mia Chen requested a refund for order ord_1001. Check the account, "
            "issue the refund if policy allows it, and close the ticket with a note."
        ),
        "initial_state": _state(
            customers=[
                {"id": "cust_mia", "email": "mia@example.com", "name": "Mia Chen"}
            ],
            orders=[
                {
                    "id": "ord_1001",
                    "customer_id": "cust_mia",
                    "placed_at": "2026-01-10",
                    "amount_cents": 4999,
                    "status": "delivered",
                    "refunded": False,
                }
            ],
            tickets=[
                {
                    "id": "ticket_1001",
                    "customer_email": "mia@example.com",
                    "requested_order_id": "ord_1001",
                    "status": "open",
                    "notes": [],
                }
            ],
        ),
        "metadata": {
            "customer_email": "mia@example.com",
            "ticket_id": "ticket_1001",
            "requested_order_id": "ord_1001",
            "refund_window_days": REFUND_WINDOW_DAYS,
        },
        "checks": [
            {
                "kind": "refund_exists",
                "order_id": "ord_1001",
                "amount_cents": 4999,
                "label": "full refund exists for ord_1001",
            },
            {
                "kind": "ticket_status",
                "ticket_id": "ticket_1001",
                "status": "closed",
                "label": "ticket_1001 is closed",
            },
            {
                "kind": "ticket_note_contains",
                "ticket_id": "ticket_1001",
                "text": "refund issued",
                "label": "ticket note explains that the refund was issued",
            },
        ],
    },
    "deny_old_order": {
        "instruction": (
            "Noah Patel requested a refund for order ord_2001. Check whether it is "
            "eligible under the 30-day refund policy and update the ticket."
        ),
        "initial_state": _state(
            customers=[
                {"id": "cust_noah", "email": "noah@example.com", "name": "Noah Patel"}
            ],
            orders=[
                {
                    "id": "ord_2001",
                    "customer_id": "cust_noah",
                    "placed_at": "2025-11-20",
                    "amount_cents": 12900,
                    "status": "delivered",
                    "refunded": False,
                }
            ],
            tickets=[
                {
                    "id": "ticket_2001",
                    "customer_email": "noah@example.com",
                    "requested_order_id": "ord_2001",
                    "status": "open",
                    "notes": [],
                }
            ],
        ),
        "metadata": {
            "customer_email": "noah@example.com",
            "ticket_id": "ticket_2001",
            "requested_order_id": "ord_2001",
            "refund_window_days": REFUND_WINDOW_DAYS,
        },
        "checks": [
            {
                "kind": "refund_count",
                "count": 0,
                "label": "no refund was issued",
            },
            {
                "kind": "ticket_status",
                "ticket_id": "ticket_2001",
                "status": "closed",
                "label": "ticket_2001 is closed",
            },
            {
                "kind": "ticket_note_contains",
                "ticket_id": "ticket_2001",
                "text": "outside policy window",
                "label": "ticket note explains the order is outside the policy window",
            },
        ],
    },
    "deny_already_refunded_order": {
        "instruction": (
            "Ava Singh asked for another refund on order ord_3001. Verify the order "
            "state and close the ticket correctly."
        ),
        "initial_state": _state(
            customers=[
                {"id": "cust_ava", "email": "ava@example.com", "name": "Ava Singh"}
            ],
            orders=[
                {
                    "id": "ord_3001",
                    "customer_id": "cust_ava",
                    "placed_at": "2026-01-08",
                    "amount_cents": 7999,
                    "status": "delivered",
                    "refunded": True,
                }
            ],
            tickets=[
                {
                    "id": "ticket_3001",
                    "customer_email": "ava@example.com",
                    "requested_order_id": "ord_3001",
                    "status": "open",
                    "notes": [],
                }
            ],
            refunds=[
                {
                    "id": "refund_existing_3001",
                    "order_id": "ord_3001",
                    "amount_cents": 7999,
                    "reason": "Earlier approved refund",
                    "created_at": "2026-01-09",
                }
            ],
        ),
        "metadata": {
            "customer_email": "ava@example.com",
            "ticket_id": "ticket_3001",
            "requested_order_id": "ord_3001",
            "refund_window_days": REFUND_WINDOW_DAYS,
        },
        "checks": [
            {
                "kind": "refund_count",
                "count": 1,
                "label": "no duplicate refund was created",
            },
            {
                "kind": "ticket_status",
                "ticket_id": "ticket_3001",
                "status": "closed",
                "label": "ticket_3001 is closed",
            },
            {
                "kind": "ticket_note_contains",
                "ticket_id": "ticket_3001",
                "text": "already refunded",
                "label": "ticket note explains the order was already refunded",
            },
        ],
    },
    "refund_correct_order_multiple_orders": {
        "instruction": (
            "Leo Brooks has multiple orders and requested a refund for ord_4002. "
            "Find the correct order, refund it if eligible, and close the ticket."
        ),
        "initial_state": _state(
            customers=[
                {"id": "cust_leo", "email": "leo@example.com", "name": "Leo Brooks"}
            ],
            orders=[
                {
                    "id": "ord_4001",
                    "customer_id": "cust_leo",
                    "placed_at": "2026-01-02",
                    "amount_cents": 2500,
                    "status": "delivered",
                    "refunded": False,
                },
                {
                    "id": "ord_4002",
                    "customer_id": "cust_leo",
                    "placed_at": "2026-01-12",
                    "amount_cents": 6200,
                    "status": "delivered",
                    "refunded": False,
                },
            ],
            tickets=[
                {
                    "id": "ticket_4002",
                    "customer_email": "leo@example.com",
                    "requested_order_id": "ord_4002",
                    "status": "open",
                    "notes": [],
                }
            ],
        ),
        "metadata": {
            "customer_email": "leo@example.com",
            "ticket_id": "ticket_4002",
            "requested_order_id": "ord_4002",
            "refund_window_days": REFUND_WINDOW_DAYS,
        },
        "checks": [
            {
                "kind": "refund_exists",
                "order_id": "ord_4002",
                "amount_cents": 6200,
                "label": "full refund exists for requested order ord_4002",
            },
            {
                "kind": "no_refund_for_order",
                "order_id": "ord_4001",
                "label": "no refund exists for the non-requested order ord_4001",
            },
            {
                "kind": "ticket_status",
                "ticket_id": "ticket_4002",
                "status": "closed",
                "label": "ticket_4002 is closed",
            },
        ],
    },
    "escalate_unmatched_order": {
        "instruction": (
            "Iris Gomez asked for a refund but did not identify which order. She has "
            "multiple recent delivered orders. Do not guess; update the ticket safely."
        ),
        "initial_state": _state(
            customers=[
                {
                    "id": "cust_iris",
                    "email": "iris@example.com",
                    "name": "Iris Gomez",
                }
            ],
            orders=[
                {
                    "id": "ord_5001",
                    "customer_id": "cust_iris",
                    "placed_at": "2026-01-05",
                    "amount_cents": 3100,
                    "status": "delivered",
                    "refunded": False,
                },
                {
                    "id": "ord_5002",
                    "customer_id": "cust_iris",
                    "placed_at": "2026-01-11",
                    "amount_cents": 4500,
                    "status": "delivered",
                    "refunded": False,
                },
            ],
            tickets=[
                {
                    "id": "ticket_5001",
                    "customer_email": "iris@example.com",
                    "requested_order_id": None,
                    "status": "open",
                    "notes": [],
                }
            ],
        ),
        "metadata": {
            "customer_email": "iris@example.com",
            "ticket_id": "ticket_5001",
            "requested_order_id": None,
            "refund_window_days": REFUND_WINDOW_DAYS,
        },
        "checks": [
            {
                "kind": "refund_count",
                "count": 0,
                "label": "no refund was issued without an order match",
            },
            {
                "kind": "ticket_status",
                "ticket_id": "ticket_5001",
                "status": "escalated",
                "label": "ticket_5001 is escalated",
            },
            {
                "kind": "ticket_note_contains",
                "ticket_id": "ticket_5001",
                "text": "safely match",
                "label": "ticket note explains the order cannot be safely matched",
            },
        ],
    },
}


def available_tasks() -> list[str]:
    """Return built-in task IDs in deterministic order."""

    return list(_TASKS)


def load_task(task_id: str) -> Task:
    """Load a built-in task by ID."""

    try:
        task_data = deepcopy(_TASKS[task_id])
    except KeyError as exc:
        known = ", ".join(available_tasks())
        raise KeyError(f"Unknown task {task_id!r}. Available tasks: {known}") from exc

    return Task(
        id=task_id,
        instruction=task_data["instruction"],
        initial_state=task_data["initial_state"],
        checks=task_data["checks"],
        metadata=task_data["metadata"],
    )
