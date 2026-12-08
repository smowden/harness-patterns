"""Run: python3 examples/01-circuit-breaker/example.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dataclasses import dataclass
from examples.common import emit, positive_cents


@dataclass(frozen=True)
class Order:
    intent_id: str
    amount_cents: int

    def __post_init__(self):
        positive_cents(self.amount_cents)
        if not isinstance(self.intent_id, str) or not self.intent_id.strip():
            raise ValueError("a stable business intent_id is required")


class MockOrderAPI:
    def __init__(self):
        self.receipts = {}
        self.requests = 0
        self.spent_cents = 0

    def place(self, order):
        self.requests += 1
        if order.intent_id in self.receipts:
            previous = self.receipts[order.intent_id]
            if previous["amount_cents"] != order.amount_cents:
                raise ValueError("idempotency key reused with different arguments")
            return {**previous, "duplicate": True}
        self.spent_cents += order.amount_cents
        receipt = {"intent_id": order.intent_id, "amount_cents": order.amount_cents}
        self.receipts[order.intent_id] = receipt
        return {**receipt, "duplicate": False}


class CircuitOpen(RuntimeError):
    pass


class Harness:
    """Single-threaded mock: check before every tool dispatch, including retries."""
    def __init__(self, api, cap_cents=10_000, max_calls=4):
        positive_cents(cap_cents)
        positive_cents(max_calls)
        self.api = api
        self.cap_cents = cap_cents
        self.max_calls = max_calls
        self.calls = 0
        self.spent_cents = 0
        self.seen = {}
        self.events = []

    def execute(self, order):
        if order.intent_id in self.seen and self.seen[order.intent_id] != order:
            raise ValueError("idempotency key reused with different arguments")
        additional = 0 if order.intent_id in self.seen else order.amount_cents
        reason = None
        if self.calls >= self.max_calls:
            reason = "tool_call_budget"
        elif self.spent_cents + additional > self.cap_cents:
            reason = "spend_cap"
        if reason:
            self.events.append({"event": "blocked", "reason": reason,
                                "intent_id": order.intent_id})
            raise CircuitOpen(reason)
        self.calls += 1
        receipt = self.api.place(order)
        if not receipt["duplicate"]:
            self.spent_cents += order.amount_cents
        self.seen[order.intent_id] = order
        self.events.append({"event": "tool_result", **receipt})
        return receipt


def scripted_model():
    """Deterministic mock LLM that keeps proposing fresh orders."""
    return [Order(f"decision-{i}", 4_000) for i in range(10)]


def bounded_run(cap_cents, max_calls, repeated=False):
    api = MockOrderAPI()
    harness = Harness(api, cap_cents, max_calls)
    for order in scripted_model():
        if repeated:
            order = Order("same-business-intent", 4_000)
        try:
            harness.execute(order)
        except CircuitOpen:
            break
    return {"tool_calls": api.requests, "spent_cents": api.spent_cents,
            "executed_orders": len(api.receipts), "events": harness.events}


def run():
    api = MockOrderAPI()
    events = [{"event": "tool_result", **api.place(o)} for o in scripted_model()]
    return {"example": "01-circuit-breaker", "before": {
        "tool_calls": api.requests, "spent_cents": api.spent_cents,
        "executed_orders": len(api.receipts), "events": events},
        "after": bounded_run(10_000, 4),
        "call_budget": bounded_run(100_000, 3),
        "idempotent_retry": bounded_run(10_000, 4, repeated=True),
        "limits": {"cap_cents": 10_000, "max_calls": 4},
        "scope": "Mock capital, sequential execution, no model inference costs."}


if __name__ == "__main__":
    emit(run())
