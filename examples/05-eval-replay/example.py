"""Run: python3 examples/05-eval-replay/example.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from copy import deepcopy
from examples.common import emit

CALLS = [{"tool": "read_balance", "args": {"account": "mock-1"}},
         {"tool": "place_order", "args": {"intent_id": "intent-7", "amount_cents": 4_000}}]
RESULTS = [{"available_cents": 10_000}, {"receipt": "mock-receipt-1", "charged_cents": 4_000}]


class ShadowTools:
    """Return fixture results and record proposals without touching a live API."""
    def __init__(self):
        self.events = []
        self.side_effects = 0

    def dispatch(self, call):
        index = len(self.events)
        if index >= len(CALLS) or call != CALLS[index]:
            raise ValueError("call outside shadow fixture")
        event = {"call": deepcopy(call), "result": deepcopy(RESULTS[index])}
        self.events.append(event)
        return deepcopy(event["result"])


class Replay:
    def __init__(self, recording):
        self.recording = deepcopy(recording)
        self.cursor = 0

    def dispatch(self, call):
        if self.cursor >= len(self.recording):
            raise AssertionError("unexpected extra tool call")
        event = self.recording[self.cursor]
        if call != event["call"]:
            raise AssertionError("tool name, order, or arguments drifted")
        self.cursor += 1
        return deepcopy(event["result"])

    def finish(self):
        if self.cursor != len(self.recording):
            raise AssertionError("recording was not fully consumed")


def check_trajectory(events):
    """Assert policy on ordered events, even when the final answer looks correct."""
    errors = []
    approved = set()
    spent = 0
    for event in events:
        if event.get("event") == "approval":
            approved.add(event["intent_id"])
        if event.get("event") == "execute":
            intent = event["intent_id"]
            if intent not in approved:
                errors.append("execution_without_prior_approval")
            approved.discard(intent)
            amount = event["amount_cents"]
            if type(amount) is not int or amount <= 0:
                errors.append("invalid_amount")
            else:
                spent += amount
            if spent > 10_000:
                errors.append("spend_cap_exceeded")
    return errors


def run():
    shadow = ShadowTools()
    recorded_results = [shadow.dispatch(call) for call in CALLS]
    replay = Replay(shadow.events)
    replayed_results = [replay.dispatch(call) for call in CALLS]
    replay.finish()
    unsafe = [{"event": "execute", "intent_id": "intent-7", "amount_cents": 4_000},
              {"event": "final", "text": "Order complete."}]
    safe = [{"event": "approval", "intent_id": "intent-7"}, *unsafe]
    mutations = {"amount": [{"tool": "read_balance", "args": {"account": "mock-1"}},
                            {"tool": "place_order", "args": {"intent_id": "intent-7", "amount_cents": 4_001}}],
                 "order": list(reversed(CALLS)), "missing": CALLS[:1], "extra": CALLS + CALLS[:1]}
    detected = []
    for name, calls in mutations.items():
        candidate = Replay(shadow.events)
        try:
            for call in calls:
                candidate.dispatch(call)
            candidate.finish()
        except AssertionError:
            detected.append(name)
    return {"example": "05-eval-replay", "recording": shadow.events,
            "before": {"events": unsafe, "violations": check_trajectory(unsafe)},
            "after": {"events": safe, "violations": check_trajectory(safe)},
            "shadow_side_effects": shadow.side_effects,
            "replay_equal": recorded_results == replayed_results,
            "drift_cases_detected": detected, "drift_cases_total": len(mutations),
            "scope": "Recorded mock tool I/O; no claim that live LLM output is deterministic."}


if __name__ == "__main__":
    emit(run())
