"""Dispatch pattern slugs to their dedicated engineering reference builders."""
from pages_patterns_a import (
    pattern_circuit_breakers,
    pattern_context_compaction,
    pattern_persistent_instructions,
    pattern_prompt_injection,
)
from pages_patterns_b import (
    pattern_evals_and_replay,
    pattern_explore_plan_act,
    pattern_subagent_isolation,
)

PATTERN_HANDLERS = {
    "circuit-breakers-and-guardrails": pattern_circuit_breakers,
    "prompt-injection-and-taint-isolation": pattern_prompt_injection,
    "context-compaction": pattern_context_compaction,
    "persistent-instructions": pattern_persistent_instructions,
    "explore-plan-act": pattern_explore_plan_act,
    "subagent-isolation": pattern_subagent_isolation,
    "evals-and-replay": pattern_evals_and_replay,
}


def pattern_body(pattern, traces, modules):
    return PATTERN_HANDLERS[pattern["slug"]](pattern, traces, modules)
