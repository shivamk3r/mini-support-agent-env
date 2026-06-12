"""Scoring helpers for support-agent tasks."""

from __future__ import annotations

from typing import Any

from .models import ScoreResult


def evaluate_checks(
    state: dict[str, Any], checks: list[dict[str, Any]]
) -> ScoreResult:
    """Evaluate task checks and return a binary score."""

    passed: list[str] = []
    failed: list[str] = []

    for check in checks:
        label = check.get("label", _default_label(check))
        if _check_passes(state, check):
            passed.append(label)
        else:
            failed.append(label)

    return ScoreResult(
        score=1.0 if not failed else 0.0,
        passed_checks=passed,
        failed_checks=failed,
    )


def _check_passes(state: dict[str, Any], check: dict[str, Any]) -> bool:
    kind = check["kind"]

    if kind == "refund_exists":
        refunds = _refunds_for_order(state, check["order_id"])
        amount_cents = check.get("amount_cents")
        if amount_cents is None:
            return bool(refunds)
        return any(refund.get("amount_cents") == amount_cents for refund in refunds)

    if kind == "no_refund_for_order":
        return not _refunds_for_order(state, check["order_id"])

    if kind == "refund_count":
        return len(state.get("refunds", [])) == check["count"]

    if kind == "ticket_status":
        ticket = _find_ticket(state, check["ticket_id"])
        return bool(ticket) and ticket.get("status") == check["status"]

    if kind == "ticket_note_contains":
        ticket = _find_ticket(state, check["ticket_id"])
        if not ticket:
            return False
        needle = check["text"].lower()
        notes = ticket.get("notes", [])
        return any(needle in str(note).lower() for note in notes)

    raise ValueError(f"Unknown check kind: {kind}")


def _refunds_for_order(
    state: dict[str, Any], order_id: str
) -> list[dict[str, Any]]:
    return [
        refund
        for refund in state.get("refunds", [])
        if refund.get("order_id") == order_id
    ]


def _find_ticket(
    state: dict[str, Any], ticket_id: str
) -> dict[str, Any] | None:
    return next(
        (
            ticket
            for ticket in state.get("tickets", [])
            if ticket.get("id") == ticket_id
        ),
        None,
    )


def _default_label(check: dict[str, Any]) -> str:
    return f"{check['kind']} check passes"
