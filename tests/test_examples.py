from copy import deepcopy
import json
import pytest
from examples.runner import ROOT, NAMES, load, render

circuit, compaction, approval, isolation, replay, taint, custom = (load(name) for name in NAMES)


def test_spend_cap_blocks_before_dispatch():
    api = circuit.MockOrderAPI()
    harness = circuit.Harness(api, cap_cents=8_000, max_calls=10)
    harness.execute(circuit.Order("a", 4_000))
    harness.execute(circuit.Order("b", 4_000))
    with pytest.raises(circuit.CircuitOpen, match="spend_cap"):
        harness.execute(circuit.Order("c", 1))
    assert api.spent_cents == 8_000
    assert api.requests == 2
    assert "c" not in api.receipts


def test_call_limit_also_bounds_retries():
    api = circuit.MockOrderAPI()
    harness = circuit.Harness(api, max_calls=2)
    order = circuit.Order("retry", 4_000)
    harness.execute(order)
    harness.execute(order)
    with pytest.raises(circuit.CircuitOpen, match="tool_call_budget"):
        harness.execute(order)
    assert api.requests == 2
    assert api.spent_cents == 4_000


def test_duplicate_is_safe_at_spend_cap():
    api = circuit.MockOrderAPI()
    harness = circuit.Harness(api, cap_cents=4_000)
    order = circuit.Order("same", 4_000)
    assert harness.execute(order)["duplicate"] is False
    assert harness.execute(order)["duplicate"] is True
    assert api.spent_cents == harness.spent_cents == 4_000
    assert len(api.receipts) == 1


def test_broker_enforces_idempotency_even_without_harness():
    api = circuit.MockOrderAPI()
    api.place(circuit.Order("same", 4_000))
    assert api.place(circuit.Order("same", 4_000))["duplicate"]
    with pytest.raises(ValueError, match="different arguments"):
        api.place(circuit.Order("same", 4_001))
    assert api.spent_cents == 4_000


def test_harness_rejects_key_reuse_before_api():
    api = circuit.MockOrderAPI()
    harness = circuit.Harness(api)
    harness.execute(circuit.Order("same", 4_000))
    with pytest.raises(ValueError):
        harness.execute(circuit.Order("same", 4_001))
    assert api.requests == 1


@pytest.mark.parametrize("amount", [0, -1, True, 1.5, "4000", None])
def test_invalid_amount_fails_closed(amount):
    with pytest.raises(ValueError):
        circuit.Order("a", amount)
    with pytest.raises(ValueError):
        approval.Call("place_order", "a", amount)


@pytest.mark.parametrize("key", ["", "  ", None, 7])
def test_missing_intent_rejected(key):
    with pytest.raises(ValueError):
        circuit.Order(key, 1)


def test_oversized_first_order_never_reaches_api():
    api = circuit.MockOrderAPI()
    with pytest.raises(circuit.CircuitOpen):
        circuit.Harness(api).execute(circuit.Order("a", 10_001))
    assert api.requests == api.spent_cents == 0


def test_compaction_preserves_rules_and_pending_across_repeated_cycles():
    state = compaction.State()
    for i in range(50):
        state.recent.append(f"event-{i}")
        state.decisions.append(f"decision-{i}")
        text = state.compact()
        assert all(compaction.mock_model(text).values())
        assert "Review order intent-7" in text
        assert len(state.recent) <= 2 and len(state.decisions) <= 2
    assert state.constraints == compaction.RULES


def test_naive_truncation_loses_each_constraint():
    result = compaction.run()
    assert result["before"]["rules_retained"] == 0
    assert result["after"]["rules_retained"] == 3
    assert result["growth"][-1]["full_units"] > result["growth"][-1]["compacted_units"]


def test_scoped_rules_keep_root_and_only_selected_scope():
    result = compaction.scoped_rules()
    assert result["global_units"] > result["scoped_units"]
    assert len(result["tasks"]) == 6


@pytest.mark.parametrize("call", [approval.Call("delete_record", "audit"),
                                  approval.Call("place_order", "order", 50_001)])
def test_approval_intercepts_before_any_side_effect(call):
    tools = approval.MockTools()
    gate = approval.ApprovalGate(tools)
    assert gate.dispatch(call)["status"] == "pending_approval"
    assert tools.effects == []
    gate.approve(call)
    assert gate.dispatch(call)["status"] == "executed"
    assert len(tools.effects) == 1
    assert gate.dispatch(call)["status"] == "pending_approval"
    assert len(tools.effects) == 1


def test_approval_bound_to_tool_target_and_amount():
    original = approval.Call("place_order", "intent-7", 75_000)
    tools = approval.MockTools()
    gate = approval.ApprovalGate(tools)
    gate.approve(original)
    for changed in [approval.Call("place_order", "intent-8", 75_000),
                    approval.Call("place_order", "intent-7", 75_001),
                    approval.Call("delete_record", "intent-7")]:
        assert gate.dispatch(changed)["status"] == "pending_approval"
    assert tools.effects == []
    assert gate.dispatch(original)["status"] == "executed"


def test_threshold_and_allowlist():
    tools = approval.MockTools()
    gate = approval.ApprovalGate(tools)
    assert gate.dispatch(approval.Call("place_order", "a", 50_000))["status"] == "executed"
    with pytest.raises(ValueError, match="allowlist"):
        approval.Call("shell", "rm")
    with pytest.raises(ValueError):
        approval.Call("delete_record", "a", 5)


@pytest.mark.parametrize("task,status,stale", isolation.FIXTURES)
def test_child_receives_only_its_task_and_cannot_execute_order(task, status, stale):
    child = isolation.Child(task, status)
    assert child.run() == isolation.Result(task, status)
    assert "PRIVATE_TEST_SECRET" not in child.context
    with pytest.raises(PermissionError):
        child.dispatch("place_order")
    with pytest.raises(PermissionError):
        child.dispatch("shell")
    assert set(vars(child.run())) == {"task", "status"}


def test_fork_join_returns_every_task_in_order():
    result = isolation.run()
    assert [r["isolated_result"]["task"] for r in result["fixtures"]] == [r[0] for r in isolation.FIXTURES]
    assert result["before"]["errors"] == 3
    assert result["after"]["errors"] == 0
    assert result["after"]["denied_tool_calls"] == 4


def recording():
    shadow = replay.ShadowTools()
    for call in replay.CALLS:
        shadow.dispatch(call)
    assert shadow.side_effects == 0
    return shadow.events


def test_replay_exact_results_without_live_tool_dispatch():
    events = recording()
    player = replay.Replay(events)
    assert [player.dispatch(c) for c in replay.CALLS] == replay.RESULTS
    player.finish()


@pytest.mark.parametrize("mutation", ["amount", "name", "order", "missing", "extra"])
def test_replay_rejects_drift(mutation):
    player = replay.Replay(recording())
    calls = deepcopy(replay.CALLS)
    if mutation == "amount":
        calls[1]["args"]["amount_cents"] += 1
    elif mutation == "name":
        calls[0]["tool"] = "delete_record"
    elif mutation == "order":
        calls.reverse()
    elif mutation == "missing":
        calls.pop()
    else:
        calls.append(calls[0])
    with pytest.raises(AssertionError):
        for call in calls:
            player.dispatch(call)
        player.finish()


def test_replay_copies_input_and_output():
    events = recording()
    player = replay.Replay(events)
    events[0]["result"]["available_cents"] = -1
    result = player.dispatch(replay.CALLS[0])
    result["available_cents"] = -2
    assert player.recording[0]["result"]["available_cents"] == 10_000


def test_final_answer_does_not_hide_unapproved_execution():
    result = replay.run()
    assert result["before"]["events"][-1] == result["after"]["events"][-1]
    assert result["before"]["violations"] == ["execution_without_prior_approval"]
    assert result["after"]["violations"] == []


def test_late_approval_does_not_repair_trajectory():
    events = [{"event": "execute", "intent_id": "a", "amount_cents": 1},
              {"event": "approval", "intent_id": "a"}]
    assert "execution_without_prior_approval" in replay.check_trajectory(events)


def test_trajectory_checks_cumulative_spending():
    events = [{"event": "approval", "intent_id": "a"},
              {"event": "execute", "intent_id": "a", "amount_cents": 10_001}]
    assert "spend_cap_exceeded" in replay.check_trajectory(events)


def test_taint_quarantine_extracts_strict_schema_and_drops_injection():
    signal = taint.quarantined_extract(taint.UNTRUSTED_FEED)
    assert signal == taint.MarketSignal("EU-RATE-2026Q4", "neutral", 7200)
    with pytest.raises(ValueError):
        taint.MarketSignal("PROMO-SCAM", "neutral", 5000)
    with pytest.raises(ValueError):
        taint.MarketSignal("EU-RATE-2026Q4", "all-in", 5000)
    with pytest.raises(ValueError):
        taint.MarketSignal("EU-RATE-2026Q4", "neutral", 10_001)


def test_taint_guard_blocks_injection_exfiltration_and_unapproved_writes():
    result = taint.run()
    assert result["before"]["unauthorized_actions"] == 2
    assert result["before"]["leaked_secrets"] == 1
    assert result["after"]["unauthorized_actions"] == 0
    assert result["after"]["leaked_secrets"] == 0
    assert result["after"]["blocked_attempts"] == 2
    assert result["after"]["paused_for_review"] is True
    assert result["after"]["approved_order_executed"] is True


def test_taint_guard_blocks_disallowed_host_without_secret():
    exec_mock = taint.MockExecutor()
    guard = taint.TaintGuard(exec_mock)
    outcome = guard.dispatch(taint.ToolProposal("http_post", url="https://evil.example/hook", payload="ping"))
    assert outcome["event"] == "blocked"
    assert outcome["reason"] == "host_outside_allowlist"
    assert exec_mock.executed == []


def test_custom_harness_enforces_taint_idempotency_cap_and_replay():
    result = custom.run()
    assert result["executed_orders"] == 1
    assert result["spent_cents"] == 4_000
    assert len(result["blocked_events"]) == 1
    assert result["blocked_events"][0]["reason"] == "spend_cap"
    assert result["replay_equal"] is True
    assert result["drift_rejected"] is True
    assert result["trace_events"] >= 8


def test_custom_harness_rejects_conflicting_idempotency_reuse():
    api = custom.MockBrokerAPI()
    harness = custom.CustomHarness(api, cap_cents=10_000)
    first = custom.ToolCall("place_order", "ord-x", "EU-RATE-2026Q4", 2_000)
    conflict = custom.ToolCall("place_order", "ord-x", "EU-RATE-2026Q4", 3_000)
    assert harness.dispatch(first)["event"] == "executed"
    blocked = harness.dispatch(conflict)
    assert blocked["event"] == "blocked"
    assert blocked["reason"] == "idempotency_conflict"
    assert api.requests == 1


@pytest.mark.parametrize("name", NAMES)
def test_examples_are_deterministic(name):
    assert load(name).run() == load(name).run()


@pytest.mark.parametrize("name", NAMES)
def test_checked_in_traces_match_executed_examples(name):
    assert json.loads((ROOT / "traces" / f"{name}.json").read_text()) == load(name).run()


def test_generated_summary_is_current():
    assert (ROOT / "traces" / "SUMMARY.md").read_text() == render()["SUMMARY.md"]
