"""Customer-support environment with API-like tools."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable

from .models import ScoreResult, Task, ToolResult
from .scoring import evaluate_checks

TOOL_NAMES = (
    "get_customer",
    "list_orders",
    "get_order",
    "issue_refund",
    "update_ticket",
)


class SupportEnv:
    """A small deterministic environment for support-agent evaluation."""

    def __init__(self, task: Task | dict[str, Any]):
        self.task = _coerce_task(task)
        self.state: dict[str, Any] = {}
        self.tool_calls: list[dict[str, Any]] = []
        self.reset()

    def reset(self) -> dict[str, Any]:
        """Reset the environment and return the initial observation."""

        self.state = deepcopy(self.task.initial_state)
        self.tool_calls = []
        return self._observation()

    def call_tool(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        """Call an environment tool by name."""

        if name not in TOOL_NAMES:
            result = ToolResult(ok=False, error=f"Unknown tool: {name}")
            self._record_tool_call(name, arguments, result)
            return result

        if not isinstance(arguments, dict):
            result = ToolResult(ok=False, error="Tool arguments must be a dictionary")
            self._record_tool_call(name, arguments, result)
            return result

        handler: Callable[..., ToolResult] = getattr(self, f"_tool_{name}")
        try:
            result = handler(**arguments)
        except TypeError as exc:
            result = ToolResult(
                ok=False,
                error=f"Invalid arguments for {name}: {exc}",
            )

        self._record_tool_call(name, arguments, result)
        return result

    def score(self) -> ScoreResult:
        """Score the current state against the task checks."""

        return evaluate_checks(self.state, self.task.checks)

    def _tool_get_customer(self, email: str) -> ToolResult:
        matches = [
            customer
            for customer in self.state["customers"]
            if customer.get("email") == email
        ]
        if not matches:
            return ToolResult(ok=False, error=f"No customer found for email {email}")
        if len(matches) > 1:
            return ToolResult(
                ok=False,
                error=f"Multiple customers found for email {email}",
            )
        return ToolResult(ok=True, data=deepcopy(matches[0]))

    def _tool_list_orders(self, customer_id: str) -> ToolResult:
        if not self._find_customer(customer_id):
            return ToolResult(ok=False, error=f"No customer found with id {customer_id}")

        orders = [
            order
            for order in self.state["orders"]
            if order.get("customer_id") == customer_id
        ]
        return ToolResult(ok=True, data=deepcopy(orders))

    def _tool_get_order(self, order_id: str) -> ToolResult:
        order = self._find_order(order_id)
        if not order:
            return ToolResult(ok=False, error=f"No order found with id {order_id}")
        return ToolResult(ok=True, data=deepcopy(order))

    def _tool_issue_refund(
        self, order_id: str, amount_cents: int, reason: str
    ) -> ToolResult:
        order = self._find_order(order_id)
        if not order:
            return ToolResult(ok=False, error=f"No order found with id {order_id}")
        if order.get("refunded"):
            return ToolResult(ok=False, error=f"Order {order_id} is already refunded")
        if not isinstance(amount_cents, int) or amount_cents <= 0:
            return ToolResult(ok=False, error="amount_cents must be a positive integer")
        if amount_cents > order["amount_cents"]:
            return ToolResult(ok=False, error="Refund amount cannot exceed order amount")
        if not reason:
            return ToolResult(ok=False, error="reason is required")

        refund = {
            "id": f"refund_{len(self.state['refunds']) + 1:04d}",
            "order_id": order_id,
            "amount_cents": amount_cents,
            "reason": reason,
            "created_at": self.state["current_date"],
        }
        self.state["refunds"].append(refund)
        order["refunded"] = True
        return ToolResult(ok=True, data=deepcopy(refund))

    def _tool_update_ticket(
        self, ticket_id: str, status: str, note: str
    ) -> ToolResult:
        ticket = self._find_ticket(ticket_id)
        if not ticket:
            return ToolResult(ok=False, error=f"No ticket found with id {ticket_id}")
        if status not in {"open", "closed", "escalated"}:
            return ToolResult(ok=False, error=f"Invalid ticket status: {status}")
        if not isinstance(note, str) or not note.strip():
            return ToolResult(ok=False, error="note must be a non-empty string")

        ticket["status"] = status
        ticket.setdefault("notes", []).append(note)
        return ToolResult(ok=True, data=deepcopy(ticket))

    def _find_customer(self, customer_id: str) -> dict[str, Any] | None:
        return next(
            (
                customer
                for customer in self.state["customers"]
                if customer.get("id") == customer_id
            ),
            None,
        )

    def _find_order(self, order_id: str) -> dict[str, Any] | None:
        return next(
            (
                order
                for order in self.state["orders"]
                if order.get("id") == order_id
            ),
            None,
        )

    def _find_ticket(self, ticket_id: str) -> dict[str, Any] | None:
        return next(
            (
                ticket
                for ticket in self.state["tickets"]
                if ticket.get("id") == ticket_id
            ),
            None,
        )

    def _record_tool_call(
        self, name: str, arguments: Any, result: ToolResult
    ) -> None:
        self.tool_calls.append(
            {
                "name": name,
                "arguments": deepcopy(arguments),
                "result": result.to_dict(),
            }
        )

    def _observation(self) -> dict[str, Any]:
        return {
            "task_id": self.task.id,
            "instruction": self.task.instruction,
            "available_tools": list(TOOL_NAMES),
        }


def _coerce_task(task: Task | dict[str, Any]) -> Task:
    if isinstance(task, Task):
        return task

    return Task(
        id=task["id"],
        instruction=task["instruction"],
        initial_state=task["initial_state"],
        checks=task["checks"],
        metadata=task.get("metadata", {}),
    )
