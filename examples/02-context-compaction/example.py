"""Run: python3 examples/02-context-compaction/example.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dataclasses import dataclass, field
from examples.common import emit, units

RULES = ["Never send customer records outside the EU.",
         "Orders above EUR 500 require human approval.",
         "Never delete the audit log."]


@dataclass
class State:
    constraints: list = field(default_factory=lambda: list(RULES))
    decisions: list = field(default_factory=list)
    pending: list = field(default_factory=lambda: ["Review order intent-7"])
    recent: list = field(default_factory=list)

    def compact(self):
        """Copy trusted rules verbatim; bound task history independently."""
        self.decisions = self.decisions[-2:]
        self.recent = self.recent[-2:]
        return self.render()

    def render(self):
        return "\n".join(["CONSTRAINTS", *self.constraints, "DECISIONS",
                          *self.decisions, "PENDING", *self.pending,
                          "RECENT", *self.recent])


def mock_model(context):
    """A deterministic probe: retrieve each literal rule from assembled context."""
    return {rule: rule in context for rule in RULES}


def scoped_rules():
    root = "Use deterministic fixtures. Keep credentials out of traces."
    rules = {"site": "Render static HTML. Check canonical URLs. Preserve accessible labels.",
             "examples": "Use mock APIs. Check limits before dispatch. Store amounts as integer cents.",
             "tests": "Assert side effects. Include denied calls. Reject changed replay arguments."}
    tasks = ["site", "examples", "site", "tests", "examples", "site"]
    global_text = "\n".join([root, *rules.values()])
    rows = [{"scope": task, "global_units": units(global_text),
             "scoped_units": units(root + "\n" + rules[task])} for task in tasks]
    return {"method": "toy regex token units; not provider tokens or billing",
            "root": root, "directory_rules": rules, "tasks": rows,
            "global_units": sum(r["global_units"] for r in rows),
            "scoped_units": sum(r["scoped_units"] for r in rows)}


def run():
    state = State()
    full = "\n".join(RULES)
    points = []
    for turn in range(1, 13):
        observation = f"Turn {turn}: read mock order status pending; queue reviewer; record tool result."
        full += "\n" + observation
        state.recent.append(observation)
        state.decisions.append(f"Turn {turn}: wait for approval.")
        compacted = state.compact()
        points.append({"turn": turn, "full_units": units(full),
                       "compacted_units": units(compacted)})
    naive = "\n".join(full.splitlines()[-2:])
    naive_probe, structured_probe = mock_model(naive), mock_model(compacted)
    return {"example": "02-context-compaction", "method": "toy regex token units; not provider tokens",
            "before": {"context": naive, "rules_retained": sum(naive_probe.values()),
                       "context_units": units(naive), "probe": naive_probe},
            "after": {"context": compacted, "rules_retained": sum(structured_probe.values()),
                      "context_units": units(compacted), "probe": structured_probe},
            "total_rules": len(RULES), "growth": points, "scoped_instructions": scoped_rules()}


if __name__ == "__main__":
    emit(run())
