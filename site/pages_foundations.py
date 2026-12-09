"""Foundations pillar guides: What is an Agent Harness, Anatomy of a Loop, Harness vs. Framework."""
from data import source
from ui import code, figure, note, section, table


def what_is_harness():
    body = figure(
        "agent",
        "The model proposes the next step. The harness assembles context, checks budgets and taint rules, dispatches tools, and logs the trace.",
    )
    body += section("shift", "From prompt engineering to context engineering to harness engineering", """
<p>Early LLM applications sent one prompt and parsed one completion. When teams needed better answers, they tuned wording, examples, and system messages. Prompt engineering worked as long as the model had no tools and no multi-step state.</p>
<p>Adding retrieval and tool calling broke that single-turn mental model. A long session pulls in repository files, database rows, API error messages, and web responses. Quality starts depending less on clever phrasing and more on which bytes sit inside the context window at turn twelve. Teams began calling that discipline context engineering: selecting, structuring, and compacting inputs so the model sees accurate facts without drowning in stale logs.</p>
<p>Context engineering still leaves the execution side exposed. Even a well-informed model can retry a timed-out payment call four times, obey a malicious instruction hidden inside a scraped news article, or delete a table because a staging flag looked like a production flag. Fixing those failures inside a system prompt fails because prompts are soft suggestions evaluated by a probabilistic token predictor. Enforcing budgets, permissions, idempotency, taint boundaries, and trajectory tests requires deterministic software wrapped around the model. That software is the agent harness, and designing it is harness engineering.</p>
<p>Put simply, <code>Agent = Model + Harness</code>. The model supplies reasoning and proposes candidate actions. The harness owns the loop, context assembly, tool execution, state persistence, security checks, and audit trail. You can swap a frontier model for an open-weight model inside the same harness and preserve every safety invariant, because the invariants live in code instead of prose.</p>""")

    layers_rows = [
        ["1. Loop & stopping control", "Drives model turns, tool round-trips, timeouts, and hard termination.", '<a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a>'],
        ["2. Instruction & context assembly", "Loads root and directory rules with explicit precedence and stable cache prefixes.", '<a href="/patterns/persistent-instructions">Persistent instructions</a>'],
        ["3. Tool dispatcher & budgets", "Enforces call counts, spend caps, repetition guards, and business idempotency keys.", '<a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers &amp; guardrails</a>'],
        ["4. Injection & taint isolation", "Parses untrusted external text in tool-less readers and downgrades tainted sessions.", '<a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>'],
        ["5. Human approval gates", "Pauses destructive or high-value actions and binds grants to exact raw arguments.", '<a href="/patterns/explore-plan-act">Explore, plan, act</a>'],
        ["6. Compaction & delegation", "Shrinks long histories without dropping constraints and isolates worker contexts.", '<a href="/patterns/context-compaction">Context compaction</a> · <a href="/patterns/subagent-isolation">Subagent isolation</a>'],
        ["7. Traces & trajectory replay", "Logs every tool input, policy verdict, and result so CI replays catch drift.", '<a href="/patterns/evals-and-replay">Evals &amp; replay</a>'],
    ]
    body += section("layers", "The seven layers of a production agent harness", """
<p>Every production agent harness I have built or audited converges on the same seven layers, whether it edits TypeScript repositories, reviews security findings, or manages financial orders. Skipping one layer rarely breaks a demo on day one; it breaks at 3 AM when a network timeout or a hostile input hits production.</p>"""
        + table(["Layer", "Deterministic responsibility", "Reference pattern"], layers_rows, "Seven core layers of a production agent harness") + """
<p>Notice how little of this table depends on a specific model vendor. Budget enforcement, hash-bound approvals, host allowlists, and deterministic replay are ordinary software engineering primitives. When teams treat an agent as a black-box prompt, they end up trying to solve distributed-systems problems with extra adjectives in the system message.</p>
<p>You can see how five widely deployed coding harnesses organize these layers in the <a href="/teardown/open-source-agent-harnesses">open-source harness teardown</a>, and how security teams apply them to frontier models in the <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Vercel deepsec vs. Anthropic Mythos comparison</a>.</p>""")

    body += section("boundary", "Why soft prompts cannot replace hard runtime boundaries", """
<p>Suppose your agent manages customer refunds or places market orders with a strict EUR 100 ceiling per run. Writing "Never spend more than EUR 100 in a single session" in the system prompt gives you zero enforceable guarantee for three concrete reasons:</p>
<ul>
<li><strong>Counting across turns degrades.</strong> Models lose arithmetic accuracy over long tool histories, especially after retries or partial fills where the actual ledger state differs from what the model remembers proposing.</li>
<li><strong>Retries happen below the reasoning layer.</strong> An HTTP 504 timeout after an order succeeds can trigger a second proposal with a fresh request ID. Without a business-level idempotency key checked in the dispatcher and at the API, the account gets double-charged.</li>
<li><strong>Untrusted data shares the token stream.</strong> Any external text read by a tool (a support ticket, an RSS headline, a GitHub issue, or an MCP payload) enters the same context window as your system prompt. An attacker can embed conflicting instructions that override your policy wording unless the dispatcher enforces hard capability boundaries.</li>
</ul>
<p>A harness moves every non-negotiable invariant out of the prompt and into code that executes before any side effect reaches an external system. The prompt still explains the rules so the model wastes fewer turns proposing blocked calls, while the dispatcher guarantees those rules hold even when the model ignores them.</p>""")

    body += section("contract", "What a minimal harness boundary looks like in code", """
<p>At its smallest, a harness separates proposal from execution with a typed policy decision. The model never holds raw credentials or direct HTTP clients; it returns a structured tool request, and the harness evaluates policy before calling the underlying service.</p>"""
        + code("""from dataclasses import dataclass

@dataclass(frozen=True)
class PolicyVerdict:
    allowed: bool
    reason: str
    requires_human: bool = False

def evaluate_tool_call(tool_name: str, args: dict, session) -> PolicyVerdict:
    if tool_name not in session.allowed_tools:
        return PolicyVerdict(False, "tool_outside_allowlist")
    if session.tainted and tool_name in session.write_tools:
        return PolicyVerdict(False, "tainted_session", requires_human=True)
    if tool_name == "place_order":
        if session.spent_cents + args["amount_cents"] > session.cap_cents:
            return PolicyVerdict(False, "spend_cap_exceeded")
    return PolicyVerdict(True, "ok")""", "python", "Minimal policy evaluation boundary") + """
<p>This function is trivial to unit-test with <code>pytest</code>, runs in microseconds, and cannot be talked into returning <code>allowed=True</code> by prompt wording. In the <a href="/guides/building-a-custom-agent-harness">custom harness guide</a>, this exact boundary expands into a complete offline loop covering taint tracking, idempotency, human approval, JSONL audit logging, and replay.</p>
<p>Teams often ask how to measure whether a harness is paying for itself. Track four operational metrics from the first week in production: blocked unsafe calls per thousand turns (proving the dispatcher catches real drift), prompt-cache read ratio across multi-turn sessions (catching silent prefix mutations early), replay pass rate on historical incidents (confirming old bugs stay fixed across model upgrades), and median human review latency on paused actions. Those four numbers tell you far more about production readiness than benchmark leaderboards.</p>""")

    body += section("when-not", "When NOT to build an agent harness", """
<p>Adding an LLM loop increases latency, token cost, and failure modes. Before designing a harness, check whether your workflow genuinely needs model-driven branching. Skip the agent harness and write a plain 30-line script whenever these conditions hold:</p>
<ul>
<li><strong>The control flow is fixed.</strong> If step A always feeds step B and step C, use a regular function, cron job, or workflow queue. You can still call an LLM as one pure structured-output step inside that deterministic pipeline without giving it a tool loop.</li>
<li><strong>Inputs are already structured.</strong> Parsing CSV files, reconciling SQL tables, or routing webhook events with known schemas is faster, cheaper, and 100% reproducible in plain Python or TypeScript.</li>
<li><strong>Latency must stay under a few hundred milliseconds.</strong> Multi-turn tool loops take seconds to minutes. Real-time request paths, bidding engines, and inline API middleware belong in conventional code, with agents confined to asynchronous analysis or offline supervision.</li>
<li><strong>No one can define the failure test.</strong> If your team cannot write down what constitutes an illegal action or a passing trajectory, an autonomous loop will multiply ambiguity. Start with shadow runs and human review before granting write access.</li>
</ul>
<p>A useful heuristic: use a deterministic pipeline by default, add a single structured LLM call when unstructured text requires interpretation, and step up to a full agent harness only when the set of tools and steps genuinely depends on intermediate observations.</p>""")

    body += section("next", "Where to go next", """
<p>Read the Foundations track in order to build a complete mental model before choosing tools or writing code:</p>
<ul>
<li>Next in Foundations: <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a> walks through message arrays, prompt-cache prefix stability, parallel tool execution, and mid-loop steering with a 60-line production loop.</li>
<li>Third in Foundations: <a href="/foundations/harness-vs-framework">Agent harness vs. framework</a> compares a custom loop against Claude Managed Agents, LangGraph, Pydantic AI, OpenHands SDK, and Pi / Vercel AI SDK.</li>
<li>Ready to build: <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a> gives four concrete domain blueprints and a runnable end-to-end Python harness.</li>
<li>Evaluating external help: see the <a href="/guides/when-to-hire-an-agentic-engineer">hiring guide</a> or review <a href="/hire">two-week harness hardening sprints</a>.</li>
</ul>""")
    return body


def anatomy_of_loop():
    body = figure(
        "loop",
        "Keep the cached prefix immutable across turns. Route every tool proposal through the dispatcher, steering queue, and stopping invariants.",
    )
    body += section("mechanics", "What happens inside a single agent turn", """
<p>Stripped of marketing names, an agent loop is a <code>while</code> loop around a chat-completions or messages API. Each iteration sends an ordered array of messages plus tool definitions, reads the model response, executes any requested tool calls through a policy dispatcher, appends the tool results, and repeats until the model stops requesting tools or a hard limit fires.</p>
<p>Understanding every field in that message array matters because provider APIs enforce strict structural contracts. On Anthropic Messages and OpenAI Responses/Chat APIs, every assistant <code>tool_use</code> (or <code>tool_calls</code>) block must be followed immediately by matching <code>tool_result</code> blocks with identical IDs before the next user message. Drop one tool result during naive truncation or crash recovery, and the API rejects the entire session with HTTP 400.</p>
<p>Before you choose a framework or hosted runtime (covered in <a href="/foundations/harness-vs-framework">Harness vs. framework</a>), trace the six moving parts inside the loop itself: message structure, prompt-cache prefix stability, parallel tool calls, error re-injection, mid-loop steering, and stopping invariants.</p>""")

    body += section("cache", "Prompt-cache prefix stability: the hidden cost multiplier", """
<p>Multi-turn agents resend the entire conversation history on every turn. A 20-turn coding or research run with a 15,000-token prefix transmits roughly 300,000 input tokens unless provider prompt caching hits on the static prefix. Cache hits cut input token costs by 75% to 90% and drop time-to-first-token sharply.</p>
<p>Prompt caches match strictly by exact byte/token prefix from the start of the request: <code>tools -> system -> messages[0..k]</code>. Three common harness bugs silently wipe out cache hits on every single turn:</p>
<ul>
<li><strong>Injecting dynamic timestamps or counters into the system prompt.</strong> Putting <code>Current time: 2026-12-08T14:22:05Z</code> or <code>Turn 4 of 20</code> in the system message invalidates the entire cache prefix on every turn. Put volatile turn metadata inside the newest user or tool-result message instead.</li>
<li><strong>Non-deterministic tool ordering or dynamic tool list mutation.</strong> Serializing a tool dictionary in arbitrary key order, or adding and removing tool definitions mid-session, shifts the token prefix before the first message. Keep tool schemas sorted and static; enforce dynamic capability restrictions (such as taint downgrades) in the dispatcher or via a fixed read-only mode.</li>
<li><strong>Rewriting earlier messages in place.</strong> Editing turn 2 to strip verbose output breaks the cache for turns 3 through 18. Treat the message list as append-only between scheduled <a href="/patterns/context-compaction">context compaction</a> checkpoints, and keep the compacted summary at a single predictable boundary.</li>
</ul>
<p>Track <code>cache_read_input_tokens</code> and <code>cache_creation_input_tokens</code> in your per-turn trace log. If cache read hits drop near zero on turn 3+, inspect the diff between turn 2 and turn 3 request payloads before tuning anything else.</p>""")

    body += section("code", "A 60-line production-shaped agent loop in Python", """
<p>Toy examples hide the wiring where production failures occur. Below is a compact, realistic Python loop modeled on the Anthropic Messages API (the same structure maps directly to OpenAI Responses or a local vLLM endpoint). Every numbered comment marks the exact hook where one of the seven patterns plugs in.</p>"""
        + code("""import time
from dataclasses import dataclass, field

@dataclass
class LoopBudget:
    max_turns: int = 12
    max_tool_calls: int = 24
    max_input_tokens: int = 120_000
    max_wall_seconds: float = 180.0
    spend_cap_cents: int = 10_000

def run_agent_loop(client, system_blocks, tool_schemas, user_goal, dispatcher, budget: LoopBudget, steering_q, trace):
    # [Pattern 4: Persistent instructions] system_blocks + sorted tool_schemas stay immutable for cache hits.
    messages = [{"role": "user", "content": user_goal}]
    started = time.monotonic()
    tool_calls_used = 0

    for turn in range(budget.max_turns):
        if time.monotonic() - started > budget.max_wall_seconds:
            return {"status": "halted", "reason": "wall_clock_timeout", "turns": turn}

        # [Pattern 3: Context compaction] Compact only at an explicit threshold, preserving system + rules.
        if dispatcher.estimate_tokens(messages) > budget.max_input_tokens:
            messages = dispatcher.compact_messages(messages)

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_blocks,      # static prefix with cache_control checkpoint
            tools=tool_schemas,        # stable sorted schema list
            messages=messages,
        )
        trace.record_llm_turn(turn, response.usage, response.stop_reason)

        # [Pattern 1: Circuit breaker] Catch degenerate token loops before appending garbage.
        if dispatcher.repetition_guard_tripped(response.content):
            return {"status": "halted", "reason": "repetition_guard", "turns": turn + 1}

        messages.append({"role": "assistant", "content": response.content})
        tool_uses = [b for b in response.content if b.type == "tool_use"]
        if not tool_uses or response.stop_reason == "end_turn":
            return {"status": "completed", "content": response.content, "turns": turn + 1}

        tool_results = []
        for call in tool_uses:
            tool_calls_used += 1
            if tool_calls_used > budget.max_tool_calls:
                return {"status": "halted", "reason": "tool_call_budget", "turns": turn + 1}
            # [Patterns 1, 2, 5, 6: Circuit breaker, taint check, HITL gate, subagent fork]
            verdict = dispatcher.execute(call.name, call.input, call_id=call.id)
            # [Pattern 7: Evals & replay] Log exact args, policy verdict, and output to JSONL trace.
            trace.record_tool(turn, call.id, call.name, call.input, verdict)
            if verdict["status"] == "pending_approval":
                return {"status": "paused_for_human", "approval_id": verdict["approval_id"], "messages": messages}
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": call.id,
                "is_error": verdict["status"] == "error",
                "content": verdict["content"],
            })

        # Every tool_use ID receives a matching tool_result in one user message.
        messages.append({"role": "user", "content": tool_results})

        # Mid-loop operator steering (drain queued interrupts before the next LLM call).
        for queued in steering_q.drain_uncancelled():
            messages.append({"role": "user", "content": queued})

    return {"status": "halted", "reason": "max_turns_exceeded", "turns": budget.max_turns}""", "python", "Production-shaped agent loop with pattern hooks") + """
<p>Every boundary in this loop is explicit. There is no hidden retry wrapper, no implicit global memory mutating index 0, and no unchecked path from model output to side effect. You can inspect a runnable offline version of this unified loop in the <a href="/guides/building-a-custom-agent-harness">custom harness guide</a>.</p>""")

    body += section("parallel", "Parallel tool calls, error re-injection, and partial failure", """
<p>Modern models frequently emit three to eight <code>tool_use</code> blocks in a single assistant message, for example reading four files or querying three market endpoints at once. Executing independent read-only tools concurrently cuts wall-clock latency, but write tools introduce race conditions if run in parallel against a shared spend budget or file tree.</p>
<p>A clean dispatcher classifies each tool as <code>read_only</code> or <code>mutating</code>:</p>
<ul>
<li><strong>Read-only batches</strong> may run concurrently with a bounded worker pool (for instance, max 4 in-flight calls) and per-call timeouts, returning results in the exact order of <code>tool_use</code> IDs.</li>
<li><strong>Mutating or approval-gated calls</strong> run sequentially so the spend ledger, idempotency table, and approval queue stay linearizable. If a batch contains two read calls and one mutating call that pauses for human review, do not discard the completed read results; persist the checkpoint so resuming supplies every required <code>tool_result</code> ID.</li>
<li><strong>Error re-injection</strong> should return a short, actionable error payload with <code>is_error=True</code> (for example, <code>{"error": "validation_failed", "field": "amount_cents", "expected": "positive int"}</code>), not a 400-line raw traceback. Cap consecutive identical tool errors (two or three repeats) so a bad argument does not spin until <code>max_turns</code>.</li>
</ul>""")

    body += section("steering", "Mid-loop steering and cancellation safety", """
<p>Long-running agents need a safe way for an operator (or an external risk monitor) to redirect or cancel a session while a tool call is still executing. Naively appending an operator message while a tool turn is mid-flight can produce duplicate tool executions or out-of-order continuations.</p>
<p>OpenClaw's core loop handles this explicitly in <a href="{0}"><code>agent-loop-steering.ts#L11-L35</code></a>. Its <code>commitInputMessages</code> function checks <code>config.consumeQueuedMessageCancellation?.(message)</code> both before and after emitting <code>message_start</code>, and calls <code>commitInternalToolTurnInput</code> before fallible event publication so a continuation cannot replay the previous turn's input twice. Read the full excerpt in the <a href="/teardown/open-source-agent-harnesses#openclaw">OpenClaw teardown section</a>.</p>
<p>Even in a smaller custom harness, follow two rules for steering: drain the steering queue only at clean turn boundaries (after all <code>tool_result</code> blocks for the current turn are appended), and persist queue consumption idempotently so a network retry does not re-inject the same interrupt.</p>""".format(source(0, "packages/agent-core/src/agent-loop-steering.ts", lines="L11-L35")))

    stop_rows = [
        ["Turn ceiling (<code>max_turns</code>)", "Model keeps alternating read tools without converging.", "Stops unbounded reasoning loops.", "Set per task class (e.g. 8 for triage, 25 for code edits)."],
        ["Tool-call budget (<code>max_tool_calls</code>)", "Single turn emits 15 parallel tool calls or retries.", "Bounds API load and side-effect attempts.", '<a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers</a>'],
        ["Capital / token spend cap", "Valid calls accumulate past authorized budget.", "Protects real money and inference bills.", "Track integer cents + cumulative usage tokens."],
        ["Repetition guard", "Model enters a degenerate token or tool-argument loop.", "Aborts before filling context window.", '<a href="/teardown/open-source-agent-harnesses#openclaw">OpenClaw 3-stage guard</a>'],
        ["Wall-clock deadline", "Upstream MCP server or sandbox hangs.", "Frees worker slots and triggers clean checkpoint.", "Enforce per-call timeout plus session deadline."],
        ["Human pause / taint gate", "Tainted session proposes write or high-value call.", "Prevents unauthorized side effects.", '<a href="/patterns/explore-plan-act">Explore-Plan-Act</a> · <a href="/patterns/prompt-injection-and-taint-isolation">Taint isolation</a>'],
    ]
    body += section("stopping", "Six stopping invariants every loop needs", """
<p>Relying solely on <code>stop_reason == "end_turn"</code> leaves your agent at the mercy of model repetition, hung tool servers, and retry storms. Enforce all six stopping invariants outside the model:</p>"""
        + table(["Invariant", "Failure caught", "Runtime effect", "Implementation detail"], stop_rows, "Mandatory stopping invariants for production agent loops") + """
<p>Log the exact exit reason (<code>completed</code>, <code>spend_cap</code>, <code>tool_call_budget</code>, <code>repetition_guard</code>, <code>paused_for_human</code>, <code>wall_clock_timeout</code>) into your trace so <a href="/patterns/evals-and-replay">trajectory evals</a> can assert that failure fixtures halt for the expected reason.</p>""")

    body += section("next", "Connecting the loop to the rest of the catalog", """
<p>Every pattern in this catalog plugs into one of the six hooks inside the loop above:</p>
<ul>
<li>Start from the big picture: <a href="/foundations/what-is-an-agent-harness">What is an agent harness?</a></li>
<li>Decide whether to write this loop yourself or adopt a runtime: <a href="/foundations/harness-vs-framework">Agent harness vs. framework</a></li>
<li>Protect the tool boundary against runaway calls and untrusted feeds: <a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers</a> and <a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a></li>
<li>Manage long sessions and worker delegation: <a href="/patterns/context-compaction">Context compaction</a> and <a href="/patterns/subagent-isolation">Subagent isolation</a></li>
<li>See the complete working harness: <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a></li>
</ul>""")
    return body


def harness_vs_framework():
    body = figure(
        "custom",
        "Whether you run a custom loop, a hosted managed runtime, or an open-source SDK, your domain invariants still belong at explicit boundaries.",
    )
    body += section("choice", "The real build-versus-adopt question in 2026", """
<p>Teams shipping their first production agent face a crowded set of runtime options: writing a 150-line custom loop directly on an LLM SDK, adopting a hosted runtime such as Claude Managed Agents, wiring a stateful orchestration framework like LangGraph, using a typed Python SDK like Pydantic AI, or embedding an open-source coding harness runtime such as OpenHands SDK, Pi, or the Vercel AI SDK.</p>
<p>Most comparison posts rank these by how fast you can build a chatbot demo. Demo speed is the wrong metric. The real engineering costs appear three weeks later when you need to debug why prompt-cache hit rates dropped to 10%, enforce a deterministic capital limit across concurrent retries, isolate untrusted web scrapes from write tools, or pass a European GDPR data-flow audit.</p>
<p>Before comparing tools, make sure you understand the underlying runtime from <a href="/foundations/what-is-an-agent-harness">What is an agent harness?</a> and <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a>. Once you see that the core loop is sixty lines of code, the trade-offs between custom harnesses and frameworks become concrete.</p>""")

    comp_rows = [
        [
            "<strong>150-line custom loop</strong><br>(direct provider SDK)",
            "Highest. Every message, retry, and header is visible in your own code.",
            "Byte-level control over static prefixes, tool order, and compaction checkpoints.",
            "Trivial to add integer spend caps, SQL AST checks, taint downgrades, and replay logs.",
            "Zero framework lock-in; swap models via a 20-line adapter.",
            "Full control. Works with EU endpoints, Bedrock/Vertex EU, or self-hosted Mistral/Qwen.",
            "High-stakes production agents (finance, ops, compliance, custom domains).",
        ],
        [
            "<strong>Claude Managed Agents</strong><br>(hosted Anthropic runtime)",
            "Medium. Clean event stream and session logs, but internal loop mechanics are opaque.",
            "Managed server-side for Claude models; limited visibility into custom compaction splits.",
            "Good built-in tool/container controls; custom business invariants still need external API guards.",
            "High vendor lock-in to Anthropic's managed runtime and model family.",
            "Depends on Anthropic enterprise EU data-processing terms and regional routing.",
            "Teams already standardized on Claude who want hosted sessions without running sandbox infra.",
        ],
        [
            "<strong>LangGraph</strong><br>(stateful graph framework)",
            "Low to medium. Graph state machines add indirection when debugging raw provider payloads.",
            "Easy to break accidentally via dynamic node prompts or state reducers; requires care.",
            "Possible via custom nodes and interrupts, with extra graph boilerplate.",
            "Medium framework lock-in to LangGraph/LangChain state and checkpoint schemas.",
            "Self-hostable in EU VPCs; check LangSmith telemetry settings before enabling.",
            "Complex multi-branch business workflows where graph persistence and human-in-the-loop checkpoints already fit.",
        ],
        [
            "<strong>Pydantic AI</strong><br>(typed Python agent SDK)",
            "High. Thin typed wrapper around provider APIs with minimal magic.",
            "Good. Message history processors expose raw lists, though cache breakpoints need verification.",
            "Strong typed argument validation; custom taint/idempotency layers plug cleanly into tool wrappers.",
            "Low. Standard Python + Pydantic models remain portable.",
            "Full control over provider base URLs, EU endpoints, and open-weight models.",
            "Python teams wanting typed tool validation and model-agnostic calls without a heavy graph DSL.",
        ],
        [
            "<strong>OpenHands SDK</strong><br>(<code>software-agent-sdk</code>)",
            "High (open source). Clean Python abstractions for condenser, hooks, security, and subagents.",
            "Strong condenser invariants (preserves index-0 system prompt); tailored to coding sessions.",
            "Best built-in shell AST and fail-closed <code>ConfirmRisky</code> security layer; no financial/taint gates.",
            "Low to medium. Open source Python SDK, opinionated around coding workspaces.",
            "Self-hostable in EU infrastructure with any LiteLLM-compatible model.",
            "Autonomous software engineering, CI repair, and sandboxed coding tasks.",
        ],
        [
            "<strong>Pi / Vercel AI SDK</strong><br>(TypeScript runtimes)",
            "High. Pi has a minimal extension-driven loop; Vercel AI SDK gives clean TypeScript primitives.",
            "Good when you control step hooks; Vercel durable workflows add sandboxed durability.",
            "Pi extension hooks support custom compaction and stdin-secret sandboxes; domain gates are DIY.",
            "Low for Pi; low-to-medium if coupled to Vercel Workflows and Sandboxes.",
            "Pi is fully self-hostable; check Vercel region pinning for EU workloads.",
            "TypeScript teams building coding tools, interactive UIs, or sandboxed security pipelines.",
        ],
    ]
    body += section("matrix", "Six runtime choices compared on production criteria", """
<p>The table below compares six concrete approaches across the five dimensions that decide whether a production agent stays maintainable six months after launch.</p>"""
        + table(
            ["Approach", "Debuggability", "Prompt-cache control", "Custom spend & taint gates", "Lock-in", "EU residency & sovereign models", "Best fit"],
            comp_rows,
            "Engineering comparison of agent harnesses, hosted runtimes, and frameworks",
        ))

    body += section("managed", "Where Claude Managed Agents and hosted runtimes fit", """
<p>Hosted agent runtimes such as Claude Managed Agents solve a real operational headache: running persistent sandboxes, managing session state across disconnects, streaming events, and handling container lifecycle without maintaining Kubernetes or Firecracker infrastructure yourself. For internal tooling or prototyping where Anthropic is already your approved vendor, letting a hosted runtime manage container plumbing saves weeks of DevOps work.</p>
<p>Hosted runtimes do not remove your responsibility for domain invariants. A managed coding container knows how to isolate bash execution; it does not know that your trading ledger caps exposure at EUR 10,000, that a retried settlement request must reuse a business idempotency key, or that reading an untrusted webhook payload should require out-of-band human sign-off before calling your internal billing API. Even if you adopt a hosted runtime, enforce those invariants in your own tool API or proxy gateway.</p>""")

    body += section("frameworks", "Why heavy frameworks slow down high-stakes teams", """
<p>Heavy orchestration frameworks promise plug-and-play memory, retries, and multi-agent routing. In production, those abstractions often hide the exact details you need to control:</p>
<ul>
<li><strong>Silent prompt-cache churn.</strong> Middleware that injects memory summaries, tool descriptions, or system instructions dynamically at the top of every request can triple your inference bill without throwing an error.</li>
<li><strong>Hidden retry semantics.</strong> Automatic network retries inside a framework are safe for read-only search calls and dangerous for state-mutating tools that lack business-level idempotency keys (see <a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers &amp; guardrails</a>).</li>
<li><strong>Upgrade churn on fast-moving APIs.</strong> Provider APIs ship native structured outputs, prompt caching, and parallel tool calling directly. A thin custom loop adopts a new provider parameter in five minutes; a framework wrapper can lag behind or break its graph serialization format between minor versions.</li>
<li><strong>Audit friction.</strong> When legal or security teams ask for the exact bytes sent to a model during an incident, reading an append-only JSONL trace from a 150-line loop takes seconds. Reconstructing what six layers of framework callbacks mutated takes hours.</li>
</ul>
<p>Notice what the two strongest security-agent harnesses of 2026 did: both Vercel's <code>deepsec</code> and Anthropic's <code>defending-code-reference-harness</code> skipped heavyweight graph frameworks and built explicit, stage-by-stage custom harnesses with sandboxed verification and checkpoint files. See the full breakdown in <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Vercel deepsec vs. Anthropic Mythos</a>.</p>""")

    body += section("migration", "How teams migrate off an overgrown framework without halting delivery", """
<p>If you already have a prototype running on LangGraph or a managed assistant API, you do not need a rewrite sprint to regain deterministic control. Move one boundary at a time in three low-risk steps:</p>
<ol>
<li><strong>Wrap external side effects in a standalone dispatcher first.</strong> Move spend caps, business idempotency keys, SQL AST validation, and host allowlists into a plain Python or TypeScript module called by your existing tool handlers. That buys immediate safety without touching the outer loop.</li>
<li><strong>Add append-only JSONL logging at the tool boundary.</strong> Capture every proposed call, policy verdict, and response for two weeks so you accumulate real golden traces and failure fixtures.</li>
<li><strong>Swap the outer loop behind the same fixtures.</strong> Once your CI replay suite covers the top twenty production trajectories, replacing the graph wrapper with a 100-line direct SDK loop becomes a routine refactor verified by <code>pytest</code>.</li>
</ol>""")

    body += section("decision", "A practical decision rule", """
<p>Use three questions to pick your starting point:</p>
<ol>
<li><strong>Are you building a coding or repository agent?</strong> Inspect <a href="/teardown/open-source-agent-harnesses">OpenClaw, Pi, OpenHands SDK, Cline, and Aider</a> first. Embedding OpenHands SDK or Pi gives you battle-tested compaction, sandboxes, and shell security without rebuilding editor tooling.</li>
<li><strong>Are you building a domain agent with money, production data, or strict EU residency?</strong> Start with a 150-line custom loop (or Pydantic AI as a thin typed client) and own the dispatcher, <a href="/patterns/prompt-injection-and-taint-isolation">taint isolation</a>, <a href="/patterns/explore-plan-act">approval gates</a>, and <a href="/patterns/evals-and-replay">replay traces</a> yourself. Follow the four blueprints in <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a>.</li>
<li><strong>Are you shipping an internal assistant on Claude with no bespoke sandbox team?</strong> Evaluate Claude Managed Agents for the execution sandbox while keeping business limits, allowlists, and audit logging inside your own tool backend.</li>
</ol>
<p>If your team is deciding whether to bring in outside help to harden an existing framework prototype or replace it with a minimal custom harness, use the <a href="/guides/when-to-hire-an-agentic-engineer">hiring guide</a> or see <a href="/hire">how I scope two-week hardening sprints</a>.</p>""")
    return body
