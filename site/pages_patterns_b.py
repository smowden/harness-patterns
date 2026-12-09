"""Deep production patterns 5-7: Explore-Plan-Act, Subagent Isolation, Evals & Replay."""
from html import escape as e
import inspect
import json

from data import PATTERNS, sec_source, source
from ui import code, figure, metric_pair, note, run_panel, section, table


def _related(slug):
    other = [p for p in PATTERNS if p["slug"] != slug]
    return section(
        "related",
        "Related patterns",
        '<ul class="related-links">'
        + "".join(f'<li><a href="/patterns/{p["slug"]}">{e(p["label"])}</a></li>' for p in other)
        + "</ul>",
    )


def pattern_explore_plan_act(pattern, traces, modules):
    data = traces[pattern["example"]]
    module = modules[pattern["example"]]
    body = figure(
        "approval",
        "Separate read-only inspection from state mutation. Pause risky proposals before execution, show exact raw arguments, and recheck state before running.",
    )
    body += section("failure", "The real production failure: paraphrased approvals and stale-state TOCTOU bugs", """
<p>Teams adding human-in-the-loop (HITL) approval to an AI agent usually hit two subtle security and reliability failures within the first month:</p>
<ul>
<li><strong>Paraphrased approval prompts.</strong> The UI asks the reviewer: "Approve order update?" using a natural-language summary written by the model, while the actual tool payload deletes an audit table or sends EUR 750 to a different market. Under <a href="/patterns/prompt-injection-and-taint-isolation">indirect prompt injection</a>, a compromised model deliberately writes a benign summary to hide a hostile tool call.</li>
<li><strong>Stale-state time-of-check to time-of-use (TOCTOU) hazards.</strong> An agent inspects a database schema or market order book at 10:00, proposes a migration or EUR 750 limit order, and pauses for human sign-off. A reviewer clicks Approve forty minutes later at 10:40. Meanwhile, the market price moved 15% or another engineer migrated the table. Blindly executing a forty-minute-old plan against mutated production state causes silent corruption or terrible fills.</li>
<li><strong>Replayable or over-broad grants.</strong> Approving a tool by name ("allow <code>delete_record</code> for this session") lets the model run five more deletions after the reviewer intended to authorize one specific record.</li>
</ul>
<p>See where the pre-execution pause fits into the turn lifecycle in <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a>.</p>""")

    body += section("implementation", "How the harness enforces exact-argument, freshness-checked approvals", """
<p>Separate the session into three explicit phases: <strong>Explore</strong> (read-only tools run freely), <strong>Plan</strong> (the model emits a concrete tool proposal with exact arguments and observed preconditions), and <strong>Act</strong> (the dispatcher hashes the canonical payload plus environment and state version, pauses for an out-of-band reviewer, and re-verifies freshness on resume).</p>
<p>Every production approval record needs five fields: <code>action_hash</code> (SHA-256 of tool name, canonical arguments, and target environment), <code>expected_state_etag</code> (order-book snapshot ID, git commit SHA, or DB migration version), <code>expires_at</code> (short TTL such as 10 minutes), <code>reviewer_id</code> (authenticated outside the model's tool surface), and <code>consumed</code> (single-use flag).</p>"""
        + code("""import hashlib
import json
import time
from dataclasses import dataclass

@dataclass(frozen=True)
class ApprovalTicket:
    ticket_id: str
    action_hash: str
    environment: str
    expected_etag: str
    raw_input: dict
    expires_at: float

def compute_action_hash(tool: str, raw_input: dict, environment: str) -> str:
    canonical = json.dumps(
        {"tool": tool, "raw_input": raw_input, "environment": environment},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode()).hexdigest()

def execute_approved_ticket(ticket: ApprovalTicket, approval_store, state_service, tools):
    # 1. Fail closed if expired, denied, cancelled, or already consumed.
    grant = approval_store.consume_once(ticket.ticket_id, ticket.action_hash)
    if grant is None or time.time() > ticket.expires_at:
        raise PermissionError("approval missing, expired, cancelled, or already consumed")

    # 2. Prevent TOCTOU: verify underlying state has not drifted since Plan phase.
    current_etag = state_service.current_etag(ticket.environment, ticket.raw_input)
    if current_etag != ticket.expected_etag:
        raise RuntimeError(
            f"stale_state_toctou: planned on {ticket.expected_etag}, live is {current_etag}; re-plan required"
        )

    # 3. Execute exact raw_input from the signed ticket, never re-read from model text.
    return tools.execute(ticket.raw_input)""", "python", "Production TOCTOU-safe, one-use approval gate") + """
<p>Notice step 3: when execution resumes, dispatch the exact <code>raw_input</code> saved on the verified ticket instead of letting the model regenerate arguments after approval. Always stack this gate with <a href="/patterns/circuit-breakers-and-guardrails">spend and call limits</a> because a human-approved order can still exceed a session capital ceiling.</p>
<p>Plan explicitly for timeout and denial paths as well. If a ticket expires after ten minutes with no reviewer response, write a <code>timeout_expired</code> event into the trace and return a structured message to the agent (or close the job cleanly) so the run never stalls forever holding open locks or reservations. For high-impact production changes such as database migrations or large capital reallocations, require dual confirmation or restrict approval tokens to an authenticated ops role outside the requester's session.</p>""")

    rows = [[e(r["tool"]), e(r["status"]), f'<code>{r["fingerprint"][:12]}</code>'] for r in data["after"]["events"]]
    body += section("trace", "Reproduced offline test and trace", metric_pair(
        data["before"]["unapproved_side_effects"],
        data["after"]["unapproved_side_effects"],
        "side effects before reviewer approval",
    ) + table(["Proposed tool", "Gate result", "Call fingerprint prefix"], rows, "Recorded dispatch sequence (examples/03-hitl-approval-gate)") + """
<p>In <code>examples/03-hitl-approval-gate/example.py</code>, read-only status checks run immediately, while deleting a record or placing an order above EUR 500 pauses with <code>pending_approval</code>. Approving the EUR 750 order unlocks that exact fingerprint for one execution; changing a single cent or retrying the same call pauses again, and the unapproved deletion remains blocked.</p>"""
        + code(inspect.getsource(module.ApprovalGate), "python", "examples/03-hitl-approval-gate/example.py · ApprovalGate")
        + note("The offline fixture proves exact-fingerprint binding and single-use consumption in memory. Production services must add authenticated reviewer identity, durable storage, expiry TTLs, and state-ETag re-checks.", "Fixture boundary"))

    body += section("oss", "How Cline and OpenHands implement permission gates in source code", f"""
<p>My December 2026 audit of open-source harnesses turned up two clean reference implementations worth mirroring:</p>
<ul>
<li><strong>Cline ACP permission prompts (<a href="{source(4, 'apps/cli/src/acp/permissions.ts', lines='L16-L80')}"><code>permissions.ts#L16-L80</code></a>):</strong> Cline translates CLI tool requests into three explicit Agent Client Protocol options (<code>allow_once</code>, <code>allow_always</code>, <code>reject_once</code>), attaches <code>rawInput: request.input</code> directly to the <code>ToolCallUpdate</code> object so reviewers inspect real arguments instead of model summaries, and fails closed on cancellation (<code>outcome === "cancelled"</code> returns <code>approved: false</code>) (<a href="/teardown/open-source-agent-harnesses#cline">Cline teardown</a>).</li>
<li><strong>OpenHands fail-closed risk policy (<a href="{source(3, 'openhands-sdk/openhands/sdk/security/confirmation_policy.py', lines='L9-L48')}"><code>confirmation_policy.py#L9-L48</code></a>):</strong> OpenHands defines <code>AlwaysConfirm</code>, <code>NeverConfirm</code>, and <code>ConfirmRisky(threshold=SecurityRisk.HIGH, confirm_unknown=True)</code> with a Pydantic validator forbidding <code>threshold=UNKNOWN</code> so unclassified actions default to requiring confirmation instead of silently running (<a href="/teardown/open-source-agent-harnesses#openhands">OpenHands teardown</a>).</li>
</ul>""")

    body += section("tradeoffs", "Trade-offs and when NOT to add human approval gates", """
<ul>
<li><strong>Approval fatigue destroys security.</strong> If an agent asks a human to click Approve twenty times per hour on routine low-risk operations, reviewers stop reading <code>rawInput</code> and rubber-stamp everything. Reserve human review for irreversible writes, high-value capital moves, production DB/infra mutations, and tainted sessions.</li>
<li><strong>Async wait complexity.</strong> Pausing an agent loop for twenty minutes means your HTTP request cannot stay open. You must serialize message state and pending tickets to a durable store (PostgreSQL, Redis, or workflow storage) and resume on a webhook or UI action.</li>
<li><strong>Batch autonomous pipelines.</strong> Unattended nightly CI jobs or read-only research runs cannot block on a human reviewer. Use strict read-only tool registries, isolated sandboxes, and deterministic verification gates instead (see <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Vercel deepsec vs. Anthropic Mythos</a> and <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a>).</li>
</ul>
<p>Verify that unapproved executions never slip through with ordered checks in <a href="/patterns/evals-and-replay">Evals &amp; replay</a>. If you need help designing durable approval queues for high-stakes workflows, see <a href="/hire">work with Christian</a>.</p>""")
    body += run_panel(pattern["example"])
    body += _related(pattern["slug"])
    return body


def pattern_subagent_isolation(pattern, traces, modules):
    data = traces[pattern["example"]]
    module = modules[pattern["example"]]
    n = data["fixture_count"]
    body = figure(
        "isolation",
        "Fork clean task-specific contexts with narrow read-only tool registries. Join validated typed results into the parent instead of sharing the full scratchpad.",
    )
    body += section("failure", "The real production failure: context pollution, over-privileged workers, and N-squared token bloat", """
<p>When a single agent tackles a multi-part task (inspecting six services, auditing twelve repository packages, or checking four external data sources), keeping everything in one flat conversation degrades along three measurable axes:</p>
<ul>
<li><strong>Context-pollution math.</strong> Suppose the parent session has accumulated 18,000 tokens of prior scratchpad, stale file snippets, and earlier errors, and now needs to inspect 6 independent modules of 3,000 tokens each. Running sequentially in one context means task 6 pays for 18,000 + 15,000 = 33,000 tokens of unrelated history, and total input volume across the 6 tasks balloons past 150,000 tokens. Worse, stale identifiers and earlier hypotheses from module 1 bleed into module 6's conclusions.</li>
<li><strong>Over-privileged tool surfaces.</strong> A parent orchestrator often holds write tools (git push, order placement, ticket creation) and secrets. When the same session parses untrusted external docs or investigates noisy logs, every step inherits write capability and risks <a href="/patterns/prompt-injection-and-taint-isolation">indirect prompt injection</a>.</li>
<li><strong>Unbounded fan-out cost.</strong> Naive multi-agent frameworks let subagents spawn sub-subagents recursively without a parent-level token or call cap, turning one task into a runaway tree of API bills.</li>
</ul>
<p>See how subagent calls plug into the parent dispatcher in <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a>.</p>""")

    body += section("implementation", "How the harness enforces clean context, minimal tools, and typed joins", """
<p>Treat every subagent as a pure, bounded function call with three hard boundaries: a <strong>clean task brief</strong> (only the facts and files for that single unit of work, zero parent scratchpad or secrets), a <strong>restricted tool registry</strong> (typically 1 to 4 read-only tools), and a <strong>validated typed output contract</strong> (JSON schema with explicit enums, citations, and unresolved flags) checked before the parent reads the result.</p>"""
        + code("""from concurrent.futures import ThreadPoolExecutor, as_completed
from pydantic import BaseModel, Field
from typing import Literal

class AuditResult(BaseModel):
    package: str
    status: Literal["clean", "issue_found", "inconclusive"]
    evidence_paths: list[str] = Field(default_factory=list, max_length=10)
    summary: str = Field(max_length=500)

READ_ONLY_TOOLS = frozenset({"read_file", "grep_code", "run_pytest_readonly"})

def run_isolated_worker(client, package: str, scoped_rules: str, max_turns: int = 6) -> AuditResult:
    # Fresh message array: zero parent history, zero write tools, zero parent credentials.
    system_prompt = f"Audit only package {package}. Return strict AuditResult JSON.\\n{scoped_rules}"
    messages = [{"role": "user", "content": f"Inspect {package} for invariant violations."}]
    # Dispatcher inside worker rejects any tool outside READ_ONLY_TOOLS and caps max_turns.
    raw_output = client.run_bounded(
        system=system_prompt,
        messages=messages,
        allowed_tools=READ_ONLY_TOOLS,
        max_turns=max_turns,
    )
    return AuditResult.model_validate_json(raw_output)

def fork_join_packages(client, packages: list[str], rules_by_pkg: dict[str, str], max_workers: int = 4):
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(run_isolated_worker, client, p, rules_by_pkg[p]): p for p in packages}
        for fut in as_completed(futures):
            pkg = futures[fut]
            results[pkg] = fut.result()
    return [results[p] for p in packages]  # deterministic parent join order""", "python", "Production fork-join worker with restricted tools and typed output") + """
<p>Two operational details matter in production: always assign a <strong>per-child budget plus a parent aggregate budget</strong> (see <a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers &amp; guardrails</a>), and never confuse in-process context isolation with operating-system isolation. If a worker can run shell commands or arbitrary code, place it inside an actual container, Firecracker microVM, or isolated sandbox with no host credentials.</p>""")

    rows = [
        [e(r["task"]), e(r["expected"]), e(r["polluted_result"]), e(r["isolated_result"]["status"]), f'{r["parent_units"]} / {r["child_units"]}']
        for r in data["fixtures"]
    ]
    body += section("trace", "Reproduced offline test and trace", metric_pair(
        f'{data["before"]["errors"]}/{n}',
        f'{data["after"]["errors"]}/{n}',
        "wrong answers across four scripted contamination fixtures",
    ) + table(["Task", "Expected", "Shared parent context", "Isolated child result", "Parent / child units"], rows, "Measured contamination fixtures (examples/04-subagent-isolation)") + f"""
<p>In <code>examples/04-subagent-isolation/example.py</code>, each fixture places stale status text from prior parent work after the active task line. Sharing the parent scratchpad produces {data['before']['errors']} wrong answers out of {n} and consumes {data['before']['context_units']} toy token units. Forking clean child contexts reduces assembly volume to {data['after']['context_units']} units, produces 0 wrong answers, denies all {data['after']['denied_tool_calls']} attempted out-of-scope <code>place_order</code> calls, and keeps the mock parent secret completely out of child contexts.</p>"""
        + code(inspect.getsource(module.Child), "python", "examples/04-subagent-isolation/example.py · Child")
        + note("The four scripted fixtures make context contamination and tool restriction testable offline. They are not a live LLM benchmark, workers run sequentially in one Python process, and in-process isolation is not an OS sandbox.", "Measurement scope"))

    body += section("oss", "How OpenHands, OpenClaw, and Vercel deepsec isolate workers", f"""
<p>Production coding and security harnesses show how context isolation scales up to real sandboxes:</p>
<ul>
<li><strong>OpenHands SDK and OpenClaw:</strong> OpenHands isolates delegation logic inside <a href="{source(3, 'openhands-sdk/openhands/sdk/subagent', True)}"><code>openhands/sdk/subagent/</code></a>, while OpenClaw documents delegation and git-worktree separation in <a href="{source(0, 'docs/concepts/delegate-architecture.md')}"><code>delegate-architecture.md</code></a> and <a href="{source(0, 'docs/concepts/managed-worktrees.md')}"><code>managed-worktrees.md</code></a> (<a href="/teardown/open-source-agent-harnesses">OSS teardown</a>).</li>
<li><strong>Vercel <code>deepsec</code> (<a href="{sec_source(0)}"><code>vercel-labs/deepsec</code> @ <code>631c499e3a5e</code></a>):</strong> Fans out vulnerability investigations across 1,000+ isolated Vercel Sandboxes (<code>sandbox-all.ts</code>, <code>sandbox-process.ts</code>) so model-chosen commands never execute on the host disk, then runs a separate secondary <code>Revalidate</code> agent pass specifically to filter false positives (<a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Security harnesses teardown</a>).</li>
</ul>""")

    body += section("tradeoffs", "Trade-offs and when NOT to split into subagents", """
<ul>
<li><strong>Cold prompt-cache penalty.</strong> Every fresh child session with a unique system prompt pays a cache-write cost instead of reusing the parent's warm cache prefix. If five workers share the same static instructions and tool definitions, keep their system prefix byte-identical so workers share prompt-cache hits.</li>
<li><strong>Coordination and serialization overhead.</strong> Spinning up a subagent for a tiny two-step file edit adds latency, extra orchestration code, and risk of losing cross-cutting context between tightly coupled modules. Keep tightly coupled refactoring inside one well-compacted session (<a href="/patterns/context-compaction">Context compaction</a>).</li>
<li><strong>Hidden worktree traps.</strong> Git worktrees prevent file-edit collisions between parallel workers, yet they share the same host filesystem, environment variables, and outbound network unless paired with container/VM isolation.</li>
<li><strong>Partial failure and cancellation semantics.</strong> When four isolated workers run in parallel and worker 2 hits a schema error or timeout, decide upfront whether the parent fails fast (cancelling remaining workers to save tokens) or returns partial typed results tagged <code>status="inconclusive"</code>. Never silently drop a failed worker during the parent join; propagate explicit failure entries with child trace IDs so operators see exactly which subtask failed.</li>
<li><strong>Nested delegation limits.</strong> Disallow child workers from spawning further subagents unless you enforce a strict recursion depth cap (usually <code>max_depth = 1</code>) and deduct every child token from the parent's aggregate budget.</li>
</ul>
<p>Record parent and child trace IDs together so failed joins remain debuggable in <a href="/patterns/evals-and-replay">Evals &amp; replay</a>, and see how isolated package workers fit into Blueprint 4 of <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a>.</p>""")
    body += run_panel(pattern["example"])
    body += _related(pattern["slug"])
    return body


def pattern_evals_and_replay(pattern, traces, modules):
    data = traces[pattern["example"]]
    module = modules[pattern["example"]]
    body = figure(
        "replay",
        "Record every tool call, argument, and policy verdict during shadow runs. Assert ordered policy invariants and reject drift on deterministic replay.",
    )
    body += section("failure", "The real production failure: green final answers hiding broken execution policy", """
<p>Standard LLM evaluations grade the final text output: did the summary sound right, or did the agent finish with "Order complete"? In tool-using production agents, final-text grading misses the exact regressions that cause incidents:</p>
<ul>
<li><strong>Policy-order violations.</strong> After a prompt tweak or model upgrade, an agent calls <code>place_order</code> before requesting human approval, then finishes with the identical final text "Order complete." Any final-answer eval scores it 100% pass.</li>
<li><strong>Silent argument drift on model updates.</strong> A provider updates a model snapshot or a teammate edits <code>AGENTS.md</code> (<a href="/patterns/persistent-instructions">Persistent instructions</a>). Suddenly the agent drops an idempotency key, rounds EUR cents differently, or retries a non-idempotent endpoint on HTTP 429.</li>
<li><strong>Unreproducible live incidents.</strong> When a production run misbehaves at 2 AM against live market prices or third-party APIs, you cannot re-run the live APIs tomorrow morning to debug it. Without a recorded tool I/O log, fixes become guesswork.</li>
</ul>
<p>See where JSONL trace capture hooks into every turn of the runtime in <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a>.</p>""")

    body += section("implementation", "How the harness enforces trajectory assertions, fault injection, and shadow dry runs", """
<p>A production verification harness combines four concrete mechanisms:</p>
<ol>
<li><strong>Append-only JSONL trajectory logs.</strong> Record every turn's model ID, prompt prefix hash, canonical tool name, normalized arguments, policy verdict (<code>allowed</code>, <code>pending_approval</code>, <code>blocked</code>), and redacted tool result in strict order.</li>
<li><strong>Ordered trajectory assertions and golden-trace diffing.</strong> Assert invariants over the event sequence (no side effect before approval, cumulative spend within cap, zero secret leaks, zero out-of-scope tools) and diff critical tool sequences against pinned golden traces in CI.</li>
<li><strong>Fault injection (HTTP 429, 504 timeouts, malformed payloads).</strong> Wrap your mock/replay dispatcher to inject synthetic rate-limit errors, dropped responses after server commit, and prompt-injection strings so every release proves retry idempotency and fail-closed handling (<a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers</a> and <a href="/patterns/prompt-injection-and-taint-isolation">Taint isolation</a>).</li>
<li><strong>Shadow-mode dry runs for high-stakes agents.</strong> Before switching a trading, billing, or ops agent to live execution, run it on live inputs against a shadow tool adapter that logs every proposed write without calling the production venue. Promote to live only after shadow trajectories pass 100% of policy invariants across a fixed window.</li>
</ol>"""
        + code("""from dataclasses import dataclass

@dataclass
class FaultRule:
    step_index: int
    error: Exception

class FaultInjectingReplay:
    \"\"\"Replays recorded tool I/O, injects network/API faults, and checks trajectory policy.\"\"\"
    def __init__(self, golden_events: list[dict], faults: list[FaultRule] | None = None):
        self.golden = list(golden_events)
        self.faults = {f.step_index: f.error for f in (faults or [])}
        self.cursor = 0
        self.observed = []

    def dispatch(self, tool: str, args: dict):
        if self.cursor in self.faults:
            err = self.faults.pop(self.cursor)
            self.observed.append({"step": self.cursor, "tool": tool, "args": args, "fault": type(err).__name__})
            raise err
        if self.cursor >= len(self.golden):
            raise AssertionError(f"extra unexpected tool call at step {self.cursor}: {tool}")
        expected = self.golden[self.cursor]
        if expected["tool"] != tool or expected["args"] != args:
            raise AssertionError(
                f"golden trace drift at step {self.cursor}: expected {expected['tool']}({expected['args']}), "
                f"got {tool}({args})"
            )
        self.cursor += 1
        self.observed.append({"step": self.cursor - 1, "tool": tool, "args": args, "status": "ok"})
        return expected["result"]

    def assert_complete(self):
        if self.cursor != len(self.golden):
            raise AssertionError(f"incomplete replay: {self.cursor}/{len(self.golden)} recorded calls executed")""", "python", "Golden-trace replay with HTTP 429 / timeout fault injection"))

    rows = [
        ["Unsafe trajectory policy violations", str(len(data["before"]["violations"]))],
        ["Guarded trajectory policy violations", str(len(data["after"]["violations"]))],
        ["Live side effects during shadow run", str(data["shadow_side_effects"])],
        ["Recorded and replayed tool results identical", str(data["replay_equal"]).lower()],
        ["Replay drift mutations rejected (amount, order, missing, extra)", f'{len(data["drift_cases_detected"])}/{data["drift_cases_total"]}'],
    ]
    body += section("trace", "Reproduced offline test and trace", table(["Assertion", "Measured result"], rows, "Offline shadow and replay fixture (examples/05-eval-replay)")
        + code(inspect.getsource(module.Replay), "python", "examples/05-eval-replay/example.py · Replay")
        + code(json.dumps({"unsafe": data["before"]["events"], "safe": data["after"]["events"]}, indent=2), "json", "Identical final text, opposite execution policy") + """
<p>Both trajectories end with <code>"Order complete."</code>. The trajectory checker catches <code>execution_without_prior_approval</code> in the first run and passes the second. Replay deep-copies stored records so callers cannot mutate fixture state, and rejects all four drift mutations (changed amount, reversed order, omitted call, extra call).</p>"""
        + note("Deterministic replay covers tool I/O, policy checks, and scripted decisions. It does not make a live remote LLM deterministic; treat live model evals as statistical suites paired with hard deterministic policy assertions.", "Determinism scope"))

    body += section("oss", "How Anthropic's security harness uses canary fixtures and checkpoints", f"""
<p>In <a href="{sec_source(1)}"><code>anthropics/defending-code-reference-harness</code> @ <code>d3bea6b5793b</code></a>, Anthropic pairs multi-stage vulnerability hunting with two verification practices every agent team should copy:</p>
<ul>
<li><strong>Canary regression fixtures (<code>.claude/skills/triage/fixtures/canary-findings.json</code>):</strong> Known ground-truth findings are fed through the triage skill to verify that prompt edits or model updates do not silently drop recall or inflate false positives.</li>
<li><strong>Crash-resumable checkpoints (<code>.claude/skills/_lib/checkpoint.py</code>) and sandboxed PoC proof:</strong> Multi-hour sweeps persist structured state between stages and demand runnable proof-of-concept exploits instead of unverified LLM essays. Read the complete comparison in <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Vercel deepsec vs. Anthropic Mythos</a>.</li>
</ul>""")

    body += section("ci-gates", "Separating deterministic CI gates from statistical model evals", """
<p>A practical release pipeline splits verification into two fast, complementary tiers so teams never block deploys on flaky LLM scores while still catching real regressions:</p>
<ul>
<li><strong>Tier 1 (blocking, offline, 100% deterministic):</strong> Runs on every pull request in under two seconds using <code>pytest</code> and recorded fixtures. Verifies circuit-breaker thresholds, idempotency conflict rejection, taint-guard allowlists, approval hash binding, compaction rule retention, and golden-trace replay with injected HTTP 429 and 504 faults. Zero API keys and zero live network calls are required.</li>
<li><strong>Tier 2 (pre-release, live model, invariant-scored):</strong> Runs on model upgrades or major prompt changes against 20 to 50 realistic scenarios using shadow tool adapters. Instead of demanding identical wording, it enforces hard policy invariants (zero unapproved writes, zero cap violations, zero secret leaks) alongside task completion pass-rate thresholds (for example, <code>pass@1 &gt;= 90%</code> on canary fixtures).</li>
</ul>""")

    body += section("tradeoffs", "Trade-offs and when NOT to rely on exact replay alone", """
<ul>
<li><strong>Brittle exact-match tests on creative workflows.</strong> Exact step-for-step golden replay is ideal for deterministic policy checks, dispatcher unit tests, and financial/ops state machines. On open-ended coding or research tasks, a better model might validly solve a task in 3 calls instead of 5. Pair exact replay for dispatcher/retry tests with invariant-based trajectory assertions (e.g. "approval preceded execution", "tests passed", "spend stayed under cap") for live model evals.</li>
<li><strong>Secret leakage inside recorded traces.</strong> Recording full tool payloads can accidentally archive API keys, bearer tokens, or customer PII in CI artifacts. Redact secrets and personal fields at the trace writer before persisting JSONL to disk.</li>
<li><strong>Shadow drift from real market impact.</strong> A shadow trading or ops run proves policy safety and latency, not fill slippage or downstream concurrency contention. Graduate from shadow mode to tiny live caps before scaling volume.</li>
</ul>
<p>See how JSONL traces and replay wire directly into a complete agent loop in <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a>. Want a CI replay and fault-injection suite built for your existing agent? See <a href="/hire">work with Christian</a>.</p>""")
    body += run_panel(pattern["example"])
    body += _related(pattern["slug"])
    return body
