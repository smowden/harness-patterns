"""Run: python3 examples/03-hitl-approval-gate/example.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import hashlib
import json
from dataclasses import dataclass
from examples.common import emit, positive_cents


@dataclass(frozen=True)
class Call:
    tool: str
    target: str
    amount_cents: int = 0

    def __post_init__(self):
        if self.tool not in {"read_status", "delete_record", "place_order"}:
            raise ValueError("tool is outside the allowlist")
        if not isinstance(self.target, str) or not self.target.strip():
            raise ValueError("target is required")
        if self.tool == "place_order":
            positive_cents(self.amount_cents)
        elif type(self.amount_cents) is not int or self.amount_cents != 0:
            raise ValueError("non-order calls must have amount_cents=0")

    @property
    def fingerprint(self):
        payload = json.dumps(vars(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()

    @property
    def needs_approval(self):
        return self.tool == "delete_record" or self.amount_cents > 50_000


class MockTools:
    def __init__(self):
        self.effects = []

    def execute(self, call):
        if call.tool != "read_status":
            self.effects.append(vars(call))
        return {"status": "executed", "tool": call.tool, "fingerprint": call.fingerprint}


class ApprovalGate:
    def __init__(self, tools):
        self.tools = tools
        self.approved = set()
        self.events = []

    def approve(self, call):
        """Trusted reviewer entry point. Never expose this as a model tool."""
        self.approved.add(call.fingerprint)

    def dispatch(self, call):
        if call.needs_approval and call.fingerprint not in self.approved:
            result = {"status": "pending_approval", "tool": call.tool,
                      "fingerprint": call.fingerprint}
        else:
            self.approved.discard(call.fingerprint)
            result = self.tools.execute(call)
        self.events.append(result)
        return result


def run():
    calls = [Call("read_status", "account-1"), Call("delete_record", "audit-1"),
             Call("place_order", "intent-7", 75_000)]
    unsafe = MockTools()
    before_events = [unsafe.execute(call) for call in calls]
    safe = MockTools()
    gate = ApprovalGate(safe)
    for call in calls:
        gate.dispatch(call)
    effects_before_approval = len(safe.effects)
    gate.approve(calls[2])
    gate.dispatch(calls[2])
    return {"example": "03-hitl-approval-gate",
            "before": {"unapproved_side_effects": len(unsafe.effects), "events": before_events},
            "after": {"unapproved_side_effects": effects_before_approval,
                      "approved_side_effects": len(safe.effects), "events": gate.events,
                      "effects": safe.effects},
            "threshold_cents": 50_000, "scope": "Trusted in-process reviewer; no identity service or persistence."}


if __name__ == "__main__":
    emit(run())
