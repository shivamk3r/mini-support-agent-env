# Mini Support Agent Env

A small learning project for building AI-agent evaluation environments end to
end.

Agents interact with a fake customer-support API and must complete refund
workflow tasks. The environment owns hidden state, exposes tool calls, and
scores whether the final state is correct.

## What This Includes

- Five deterministic refund-workflow tasks.
- API-like tools for customers, orders, refunds, and tickets.
- Binary scoring with human-readable passed and failed checks.
- A scripted baseline agent that solves every built-in task.
- A CLI for listing tasks and running the baseline.
- Pytest coverage and GitHub Actions CI.

## Quickstart

```bash
uv sync --dev
uv run pytest
uv run mini-support-agent-env list-tasks
uv run mini-support-agent-env run --task refund_eligible_recent_order --agent scripted
```

Machine-readable run output:

```bash
uv run mini-support-agent-env run --task refund_eligible_recent_order --agent scripted --json
```

Run the example baseline across every task:

```bash
uv run python examples/scripted_agent.py
```

## Python API

```python
from mini_support_agent_env import SupportEnv, load_task

task = load_task("refund_eligible_recent_order")
env = SupportEnv(task)

observation = env.reset()
print(observation["instruction"])

env.call_tool("get_customer", {"email": "mia@example.com"})
env.call_tool("list_orders", {"customer_id": "cust_mia"})
env.call_tool(
    "issue_refund",
    {
        "order_id": "ord_1001",
        "amount_cents": 4999,
        "reason": "Eligible customer refund request",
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
print(score.score)
print(score.passed_checks)
print(score.failed_checks)
```

## Environment Shape

The environment state contains:

- `customers`: customer records with IDs and emails.
- `orders`: order records with dates, amounts, statuses, and refund flags.
- `tickets`: support tickets with requested order IDs, statuses, and notes.
- `refunds`: refund records created by agents.

Agents can use these tools:

- `get_customer(email)`
- `list_orders(customer_id)`
- `get_order(order_id)`
- `issue_refund(order_id, amount_cents, reason)`
- `update_ticket(ticket_id, status, note)`

All built-in tasks use the fixed date `2026-01-15`, so scoring is deterministic.

## Built-In Tasks

- `refund_eligible_recent_order`
- `deny_old_order`
- `deny_already_refunded_order`
- `refund_correct_order_multiple_orders`
- `escalate_unmatched_order`

## Roadmap

- Add more workflow domains, such as subscription changes and ticket triage.
- Add an optional LLM baseline behind environment variables.
- Add richer partial-credit scoring.
- Add a Gym-style wrapper for RL experiments.
