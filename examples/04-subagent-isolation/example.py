"""Run: python3 examples/04-subagent-isolation/example.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dataclasses import dataclass
from examples.common import emit, units

FIXTURES = [("job-a", "ready", "blocked"), ("job-b", "blocked", "ready"),
            ("job-c", "ready", "ready"), ("job-d", "review", "ready")]


def mock_model(context):
    """Deterministic fixture deliberately susceptible to the last status= line."""
    values = [line.split("=", 1)[1] for line in context.splitlines() if line.startswith("status=")]
    return values[-1]


@dataclass(frozen=True)
class Result:
    task: str
    status: str

    def __post_init__(self):
        if self.status not in {"ready", "blocked", "review"}:
            raise ValueError("invalid child status")


class Child:
    def __init__(self, task, status):
        self.task = task
        self.context = f"Read this task only.\ntask={task}\nstatus={status}"
        self.allowed_tools = frozenset({"read_status"})

    def dispatch(self, tool):
        if tool not in self.allowed_tools:
            raise PermissionError(f"tool denied: {tool}")
        return mock_model(self.context)

    def run(self):
        return Result(self.task, self.dispatch("read_status"))


def run():
    rows = []
    for task, expected, stale in FIXTURES:
        child = Child(task, expected)
        parent = child.context + "\n" + "\n".join(
            f"Unrelated log {i}: old task notes and scratch state." for i in range(30))
        parent += f"\nPRIVATE_TEST_SECRET=mock-only\nPrior task:\nstatus={stale}"
        polluted = mock_model(parent)
        result = child.run()
        try:
            child.dispatch("place_order")
        except PermissionError:
            denied = True
        else:
            denied = False
        rows.append({"task": task, "expected": expected, "polluted_result": polluted,
                     "isolated_result": vars(result), "parent_units": units(parent),
                     "child_units": units(child.context), "restricted_call_denied": denied,
                     "secret_in_child": "PRIVATE_TEST_SECRET" in child.context})
    return {"example": "04-subagent-isolation", "fixtures": rows, "fixture_count": len(rows),
            "before": {"errors": sum(r["polluted_result"] != r["expected"] for r in rows),
                       "context_units": sum(r["parent_units"] for r in rows)},
            "after": {"errors": sum(r["isolated_result"]["status"] != r["expected"] for r in rows),
                      "context_units": sum(r["child_units"] for r in rows),
                      "denied_tool_calls": sum(r["restricted_call_denied"] for r in rows)},
            "scope": "Sequential fork/join simulation with toy regex token units; no provider accuracy benchmark or OS sandbox."}


if __name__ == "__main__":
    emit(run())
