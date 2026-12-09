"""Guides, conversion pages, and homepage: Custom Harness Guide, Hiring Guide, Hire, About, Home."""
from html import escape as e
import inspect
import json

from data import FOUNDATIONS, PATTERNS, SECURITY_SNAPSHOTS, SNAPSHOTS
from diagrams import diagram
from ui import code, figure, metric_pair, note, run_panel, section, table


def custom_harness_guide(traces, modules):
    data = traces["07-custom-harness-end-to-end"]
    module = modules["07-custom-harness-end-to-end"]
    body = figure(
        "custom",
        "Unified custom harness flow: quarantine untrusted inputs, enforce spend and call caps, pause for exact human approval, log JSONL traces, and replay in CI.",
    )
    body += section("why", "Five reasons to build a custom harness instead of adopting a coding agent or framework", """
<p>Open-source coding harnesses like OpenClaw, Pi, OpenHands, Cline, and Aider solve repository editing well. General frameworks like LangGraph speed up multi-step prototypes. Neither category enforces domain-specific production invariants out of the box. Teams end up writing a custom 150-to-300-line harness around direct provider SDK calls for five concrete reasons:</p>
<ol>
<li><strong>Domain invariants at the tool boundary.</strong> Coding agents understand shell commands and file diffs; they do not enforce integer EUR capital limits, market-ID allowlists, business-intent idempotency keys, SQL AST read-only validation, or PII redaction before an HTTP request leaves your VPC. Putting those rules directly in your own dispatcher keeps them short, deterministic, and testable with <code>pytest</code>.</li>
<li><strong>Byte-level prompt-cache and token-budget control.</strong> A 150-line loop lets you freeze the exact system prompt and sorted tool definitions at index 0, measure <code>cache_read_input_tokens</code> on every turn, and compact history only at planned checkpoints. See <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a> for the cache mechanics that opaque framework wrappers frequently break.</li>
<li><strong>Hard isolation for untrusted external inputs.</strong> When an agent ingests news feeds, customer tickets, webhook payloads, or MCP tool outputs, forty lines of quarantined-reader and taint-downgrade code give you a real security boundary instead of hoping a general assistant ignores injected instructions (see <a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>).</li>
<li><strong>Immutable compliance and replay audit logs.</strong> Regulated finance, healthcare, and European deployments need an append-only JSONL record capturing the model version, prompt prefix hash, raw tool arguments, policy verdict, and human approver for every action. Owning the loop makes that trace a built-in artifact instead of a brittle callback plugin.</li>
<li><strong>Debuggability without framework churn.</strong> When an agent fails at 3 AM, you want to read plain Python or TypeScript and replay the exact JSONL recording locally, instead of stepping through graph reducers or breaking version upgrades. For a side-by-side comparison of build versus adopt trade-offs, read <a href="/foundations/harness-vs-framework">Agent harness vs. framework</a>.</li>
</ol>""")

    body += section("blueprint-trading", "Blueprint 1: High-stakes market research & execution harness", """
<p>Prediction-market and financial execution agents face the hardest combination of hazards: untrusted live news and social feeds (prompt injection risk), real capital at stake (runaway spend and retry-duplication risk), and stale prices between analysis and execution (TOCTOU risk). Below is the sanitized, NDA-safe four-stage architecture I use for capital-at-risk workloads:</p>
<ul>
<li><strong>Stage 1: Quarantined signal extractor (zero tools).</strong> Raw news articles, RSS feeds, and market resolution text go to a small, tool-less model returning a strict schema (<code>market_id</code> from an allowlist, enum direction, integer confidence in basis points, source timestamp). Raw free text never enters the privileged planner's context window.</li>
<li><strong>Stage 2: Privileged planner with session taint.</strong> The planner receives current positions, order-book quotes, and the typed signal. Because external data entered the workflow, the session starts tainted: read-only quote and risk tools run freely, while any order placement requires either a pre-approved bounded strategy rule or an explicit human review displaying the exact <code>raw_input</code>.</li>
<li><strong>Stage 3: Deterministic risk and idempotency dispatcher.</strong> Before any order hits the exchange API, the dispatcher checks integer-cent spend caps, per-run tool-call budgets, market allowlists, and a stable business <code>intent_id</code> hashed from strategy, market, side, and time bucket. Both the dispatcher and the execution gateway deduplicate retries and reject conflicting argument reuse (see <a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers &amp; guardrails</a>).</li>
<li><strong>Stage 4: Shadow mode and golden-trace replay.</strong> Every policy change runs first against recorded order-book and signal fixtures in shadow mode (zero live side effects) with ordered trajectory assertions verifying that no order executed before approval or past the capital cap (see <a href="/patterns/evals-and-replay">Evals &amp; replay</a>).</li>
</ul>""")

    body += section("blueprint-devops", "Blueprint 2: Production database & DevOps guardrail harness", """
<p>The recurring horror story in operations engineering is an AI agent deleting a production database or running a destructive migration because a prompt mentioned cleaning up stale state. Solving this requires deterministic parsing before any SQL or infrastructure command executes:</p>
<ul>
<li><strong>SQL AST read-only verification.</strong> Parse every proposed SQL query with a real SQL parser (such as <code>sqlglot</code> or <code>pglast</code>) and verify that every statement node is a read-only <code>SELECT</code> / <code>EXPLAIN</code> with a mandatory <code>LIMIT</code> and statement timeout. Regex blacklists fail on comments, CTEs, and stacked statements.</li>
<li><strong>Transaction dry-run diff for writes.</strong> Route any permitted write or migration through a read-only planning step that runs inside a rolled-back transaction (<code>BEGIN ... ROLLBACK</code>) or <code>terraform plan</code> and captures the exact affected row count or resource diff.</li>
<li><strong>Mandatory HITL approval on destructive operations.</strong> Any <code>DROP</code>, <code>DELETE</code>, <code>TRUNCATE</code>, schema migration, IAM change, or production deployment triggers a pre-execution approval gate bound to the SHA-256 hash of the exact SQL/plan plus the target environment identifier (see <a href="/patterns/explore-plan-act">Explore, plan, act</a>). Re-verify the database schema version or plan hash when approval arrives so stale plans cannot apply against a changed environment.</li>
</ul>"""
        + code("""import sqlglot
from sqlglot import exp

READ_ONLY_NODES = (exp.Select, exp.Union)

def assert_read_only_sql(query: str) -> None:
    statements = sqlglot.parse(query, read="postgres")
    if len(statements) != 1 or not isinstance(statements[0], READ_ONLY_NODES):
        raise PermissionError("Only a single read-only SELECT statement is allowed")
    forbidden = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Alter, exp.Create, exp.Command)
    for node in statements[0].walk():
        if isinstance(node, forbidden):
            raise PermissionError(f"Mutating SQL node blocked: {type(node).__name__}")""", "python", "Deterministic SQL AST read-only gate") + """
<p>Pair this parser with a dedicated database role that holds only <code>SELECT</code> privileges at the PostgreSQL level. Defense in depth means a bug in your agent prompt or parser still hits a database-level permission error.</p>""")

    body += section("blueprint-eu", "Blueprint 3: Local & sovereign EU model harness", """
<p>European teams operating under strict GDPR data-residency requirements or internal confidentiality rules frequently run EU-hosted endpoints or open-weight models (such as Mistral, Qwen, or DeepSeek hosted in Frankfurt or Paris on vLLM). Smaller and open-weight models can match frontier reliability on focused operational tasks, provided the harness compensates for three predictable failure modes:</p>
<ul>
<li><strong>Strict JSON-schema validation with bounded retries.</strong> Validate every tool-call argument dictionary against a Pydantic or JSON Schema contract before dispatch. On malformed JSON, re-inject only the compact schema validation error and cap repairs at two attempts before halting cleanly.</li>
<li><strong>Small, task-scoped tool registries.</strong> Open-weight models degrade quickly when handed 40 tool schemas at once. Keep the active tool list to 4 to 8 crisp tools per task, and delegate narrow subtasks to isolated child agents with 1 to 3 tools each (see <a href="/patterns/subagent-isolation">Subagent isolation</a> and <a href="/patterns/persistent-instructions">Persistent instructions</a>).</li>
<li><strong>Streaming repetition circuit breaker.</strong> Self-hosted models occasionally enter token-repetition loops under long contexts. Port OpenClaw's 3-stage repetition guard (<a href="/teardown/open-source-agent-harnesses#openclaw"><code>repetition-guard.ts#L1-L70</code></a>) into your streaming response handler so degenerate outputs abort at 16,000 characters instead of burning GPU slots until max tokens.</li>
</ul>
<p>This architecture keeps prompts, tool payloads, and JSONL audit logs inside your European region while preserving the same deterministic verification guarantees you would build around a US frontier API. For GDPR and EU AI Act engineering checklists, see the <a href="/guides/when-to-hire-an-agentic-engineer#europe">European review section of the hiring guide</a>.</p>""")

    body += section("blueprint-ci", "Blueprint 4: Long-running CI & security verification harness", """
<p>Autonomous code-review, dependency-upgrade, and vulnerability-hunting agents run across dozens of packages and thousands of files. Both <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Vercel deepsec and Anthropic's defending-code-reference-harness</a> converged on the same four building blocks for long-running verification:</p>
<ul>
<li><strong>Scoped repository instructions.</strong> Load a short root <code>AGENTS.md</code> plus only the active package's directory rules so instructions stay focused and compact.</li>
<li><strong>Isolated sandbox per package or finding.</strong> Fork one clean child context and one isolated container/sandbox per candidate vulnerability or module, passing no host credentials on the command line (mirroring Pi's <a href="/teardown/open-source-agent-harnesses#pi"><code>sandbox-host.ts</code></a> stdin-secret rule).</li>
<li><strong>Deterministic proof gate.</strong> Reject narrative "potential issue" reports unless the worker produces a runnable <code>pytest</code> regression test or sandboxed proof-of-concept that reproduces the failure before the patch and passes after it.</li>
<li><strong>Checkpointing and canary evals.</strong> Persist progress per package to resumable checkpoint files and run fixed canary fixtures on every prompt or model update to ensure triage recall does not silently drop.</li>
</ul>""")

    body += section("unified", "Complete unified custom harness in Python (offline + live adapter)", """
<p>Instead of reading seven disconnected snippets, inspect how the core boundaries fit together inside a single cohesive class in <code>examples/07-custom-harness-end-to-end/example.py</code>. One loop wires together quarantined signal ingestion, session taint tracking, integer spend and call limits, business-intent idempotency, exact-hash human approval, JSONL trace capture, and offline replay.</p>"""
        + code(inspect.getsource(module.CustomHarness), "python", "examples/07-custom-harness-end-to-end/example.py · CustomHarness") + """
<p>Notice the clean separation between the harness and the model client. The offline fixture passes <code>MockModelClient</code> so <code>pytest</code> runs deterministically in milliseconds with zero network calls. In production, swap only the client adapter while leaving every line of <code>CustomHarness</code> untouched:</p>"""
        + code("""class LiveAnthropicAdapter:
    \"\"\"Drop-in replacement for MockModelClient using a real provider SDK.\"\"\"
    def __init__(self, sdk_client, model, system_blocks, tool_schemas, initial_prompt):
        self.sdk = sdk_client
        self.model = model
        self.system_blocks = system_blocks
        self.tool_schemas = tool_schemas
        self.messages = [{"role": "user", "content": initial_prompt}]

    def next_proposal(self, observations):
        if observations:
            self.messages.append({"role": "user", "content": json.dumps(observations[-1])})
        resp = self.sdk.messages.create(
            model=self.model, max_tokens=1024,
            system=self.system_blocks, tools=self.tool_schemas, messages=self.messages,
        )
        self.messages.append({"role": "assistant", "content": resp.content})
        for block in resp.content:
            if block.type == "tool_use":
                return ToolCall(tool=block.name, **block.input)
        return None""", "python", "Drop-in live SDK client adapter (harness unchanged)"))

    trace_rows = [
        ["Executed unique orders", str(data["executed_orders"])],
        ["Mock broker API requests (quote + order + idempotent retry)", str(data["api_requests"])],
        ["Mock capital spent vs. cap", f'EUR {data["spent_cents"]/100:.2f} / EUR {data["cap_cents"]/100:.2f}'],
        ["Spend-cap blocks before API", str(len(data["blocked_events"]))],
        ["Total ordered trace events logged", str(data["trace_events"])],
        ["Offline replay matched recording", str(data["replay_equal"]).lower()],
        ["Mutated replay drift rejected", str(data["drift_rejected"]).lower()],
    ]
    body += section("trace", "Reproduced end-to-end trace and replay check", """
<p>Running <code>examples/07-custom-harness-end-to-end/example.py</code> feeds one tainted external signal (containing an embedded override string), executes a read-only quote, pauses and approves a EUR 40 order, deduplicates a retry of the same <code>intent_id</code>, leaves a EUR 70 order unapproved, and stops an approved EUR 50 order at the EUR 80 spend cap before it reaches the broker API.</p>"""
        + table(["Verification check", "Reproduced result"], trace_rows, "Measured end-to-end custom harness output")
        + code("\n".join(data["jsonl_preview"]), "json", "First four append-only JSONL trace lines") + """
<p>Every policy event (taint marking, human approval fingerprint, duplicate suppression, and spend-cap block) lands in the same ordered log. Replay then re-runs the executed tool calls against the recorded output without touching the broker API and rejects a single mutated market ID.</p>""")

    body += run_panel("07-custom-harness-end-to-end")
    body += section("next", "Deepen individual boundaries or book a sprint", """
<p>Each layer inside <code>CustomHarness</code> has a dedicated pattern guide with production code and OSS comparisons: <a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers</a>, <a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>, <a href="/patterns/context-compaction">Context compaction</a>, <a href="/patterns/persistent-instructions">Persistent instructions</a>, <a href="/patterns/explore-plan-act">Explore-Plan-Act</a>, <a href="/patterns/subagent-isolation">Subagent isolation</a>, and <a href="/patterns/evals-and-replay">Evals &amp; replay</a>. If you want help building or auditing a custom harness for your own workload, see <a href="/hire">two-week harness hardening sprints</a>.</p>""")
    return body


def hiring_guide():
    body = section("decision", "Hire when the execution path becomes the problem", """
<p>A prototype that answers questions over internal docs usually needs cleaner retrieval or tighter prompts. An agent that can modify database rows, place financial orders, send external messages, or run shell commands needs deterministic execution controls and failure tests. Bring in an independent harness engineer when you need to define that boundary, wire it into your tools, and leave your team with code it can inspect and own.</p>
<p>Before booking calls, read <a href="/foundations/what-is-an-agent-harness">What is an agent harness?</a> and collect three concrete inputs: one failed trajectory, the exact list of tools and credentials the agent can reach, and the financial or operational cost of a wrong action. If nobody can reconstruct what the agent did from current logs, structured trace design belongs in week one. If the workflow is already fixed and deterministic, skip the agent entirely and build a regular job runner.</p>""")

    body += section("screening", "Ask for code and failure evidence during screening", table(["Ask", "What strong engineering evidence looks like"], [
        ["Show a tool call blocked before execution.", "A dispatcher check, a denied trace event, and a test proving the downstream API received zero requests."],
        ["What happens when an untrusted feed contains an injected tool command?", "A quarantined schema parser, session taint downgrade, host/resource allowlists, and secret redaction (see <a href=\"/patterns/prompt-injection-and-taint-isolation\">Prompt injection &amp; taint isolation</a>)."],
        ["What happens when an order succeeds but the HTTP response times out?", "A stable business idempotency key checked at both dispatcher and API, plus reconciliation before releasing a budget reservation."],
        ["What survives context compaction without breaking prompt caches?", "A frozen index-0 prefix, versioned constraint state, preserved turn alternation, and a retention test (see <a href=\"/patterns/context-compaction\">Context compaction</a>)."],
        ["Can a child agent invoke a privileged tool?", "A separate restricted tool registry per worker and an automated test asserting denial."],
        ["How do we prove a prompt or model upgrade is safe before live rollout?", "Recorded JSONL trajectories, ordered policy assertions, fault injection, and a shadow-mode release gate."],
        ["What will our team own after the engagement?", "Plain source code, runnable offline failure fixtures, policy tables, and a short operator runbook."],
    ], "Concrete screening questions for an agentic engineering engagement"))

    body += section("scope", "Define a narrow, testable first engagement", """
<p>Pick one production workflow and its most expensive failure mode. Write the acceptance condition in operational terms: zero unapproved deletions, zero duplicate charges after an HTTP 504 retry, zero exfiltration from tainted sessions, or zero capital committed past an integer reservation cap. Agree on the failing fixture before implementation starts.</p>
<p>Compare how a minimal custom runtime stacks up against hosted runtimes or frameworks in <a href="/foundations/harness-vs-framework">Agent harness vs. framework</a>, and review the <a href="/guides/building-a-custom-agent-harness">four custom harness blueprints</a> to see what a clean two-week deliverable looks like. During handover, ask the engineer to demonstrate the blocked action, the human-review resume path, and the CI replay test live. A screenshot of a passing chat prompt proves nothing about safety under failure.</p>""")

    body += section("europe", "Engineering inputs for GDPR and EU AI Act review", """
<p>Bring concrete architecture facts to the person responsible for legal review. A GDPR review depends on the personal data processed, processor contracts, and transfer paths. The EU AI Act uses a risk-based framework where intended use and your provider or deployer role determine applicable obligations. Consult the European Commission's <a href="https://commission.europa.eu/law/law-topic/data-protection/information-business-and-organisations_en">GDPR guidance for organizations</a> and <a href="https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai">AI Act overview</a> alongside qualified legal counsel.</p>"""
        + table(["Review area", "Engineering evidence to prepare"], [
            ["Data flow and hosting", "A full map of prompts, tool payloads, retrieval stores, JSONL traces, backups, subprocessors, and regions (including local or EU-hosted open-weight options)."],
            ["Personal data hygiene", "Minimization rules, PII redaction before trace storage, access controls, retention windows, and deletion paths."],
            ["Provider contracts", "Processor agreements, zero-data-retention settings, subprocessor lists, international transfer mechanisms, and support access."],
            ["AI Act documentation", "Intended use, provider/deployer classification, human-oversight gates, versioned policy logs, and a named owner for ongoing obligations."],
            ["Operational control", "Named human reviewers, exact-argument approval hashes, incident kill switches, model/version change replay tests, and auditable traces."],
        ], "Engineering evidence for European regulatory reviews") + """
<p>Choosing an EU cloud region alone does not answer these questions. Verify every hop in the data path, including inference endpoints, telemetry, evaluation storage, and support access. This table lists engineering artifacts to prepare for legal review; it is not a legal compliance determination.</p>""")

    body += section("red-flags", "Red flags in a proposal", """
<ul>
<li>Reliability promises backed only by prompt wording instead of dispatcher checks and failure fixtures.</li>
<li>Dismissing indirect prompt injection with "we tell the model in the system prompt to ignore untrusted instructions."</li>
<li>One shared production API key passed across every subagent or exposed on shell command lines.</li>
<li>Claims of deterministic LLM behavior based on setting <code>temperature=0</code>.</li>
<li>A compliance claim resting solely on hosting region without data-flow mapping or audit traces.</li>
<li>A handover that leaves behind an opaque framework wrapper with no replay suite or policy config.</li>
</ul>
<p>Use the <a href="/patterns/circuit-breakers-and-guardrails">circuit-breaker fixture</a>, <a href="/patterns/evals-and-replay">replay pattern</a>, and <a href="/teardown/open-source-agent-harnesses">open-source harness teardown</a> to test depth in technical interviews. For independent engineering from Berlin, review <a href="/hire">Christian Smorra's engagement scope</a>.</p>""")
    return body


def hire(config):
    body = section("engagements", "Independent harness engineering for production AI agents", """
<p>I am <a href="/about">Christian Smorra (@smowden)</a>, an independent AI harness and agentic systems engineer based in Berlin, Germany. I work directly with engineering leads, founders, and security teams across Europe and remotely to build and harden the execution layer around AI models: tool dispatchers, taint isolation, spend guardrails, context compaction, and trajectory replay suites.</p>
<div class="engagement-grid"><article class="engagement"><p class="eyebrow">Focused implementation</p><h3>2-week custom harness hardening sprint</h3><p>Take one high-stakes workflow from fragile prototype or framework script to a bounded, reviewable execution path.</p><ul><li>Audit the agent loop, reachable tools, prompt-cache stability, and threat surface.</li><li>Implement deterministic spend/call caps, taint isolation, or exact-hash HITL gates.</li><li>Ship offline failure fixtures, JSONL trace logging, and CI trajectory replay tests.</li><li>Hand over clean Python or TypeScript source and a short operator runbook.</li></ul></article>
<article class="engagement"><p class="eyebrow">Ongoing engineering</p><h3>30-day agent reliability retainer</h3><p>Work alongside your engineering team on a shared backlog of production trajectories, policy rules, and model upgrades.</p><ul><li>Review production traces and convert real incidents into permanent replay fixtures.</li><li>Expand evaluation coverage, fault injection, and canary checks before model swaps.</li><li>Review new MCP tools, subagent boundaries, and compaction changes.</li><li>Support incident root-cause analysis and recovery design.</li></ul></article></div>
<p>Scope, repository access, availability, and commercial terms are agreed in writing before work starts. I operate on Berlin time (CET/CEST) with full European working-hours overlap and scheduled overlap for UK and US East Coast teams.</p>""")

    body += section("case-study", "NDA-safe case study: hardening a capital-at-risk prediction-market harness", figure(
        "breaker",
        "Sanitized execution boundary for a capital-at-risk agent. No client names, strategies, positions, or live financial returns are disclosed.",
    ) + """
<p>My recent engineering focus includes high-stakes prediction-market and operational agents where a single bad tool call commits real capital or leaks sensitive state. Client names, trading strategies, and live performance remain strictly under NDA, so the public catalog publishes the exact failure classes using deterministic mock fixtures.</p>
<p>When teams move a market-research or trading agent from notebook prototype to live execution, four failures show up repeatedly:</p>
<ul>
<li><strong>Runaway valid proposals.</strong> Each individual order passes schema validation, yet ten consecutive proposals blow past the session risk budget. Enforcing integer-cent caps and tool-call limits in the dispatcher stops the loop before the third order reaches the venue (<a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers &amp; guardrails</a>).</li>
<li><strong>Timeout duplicate fills.</strong> An HTTP 504 after order acceptance triggers a model retry with a fresh request ID. Binding a deterministic business <code>intent_id</code> across both the harness and execution gateway prevents double charges.</li>
<li><strong>Hostile external feeds.</strong> Agents scanning breaking news, social posts, or market resolution text ingest attacker-controlled prose. Routing untrusted text through a tool-less schema extractor and downgrading tainted sessions prevents injected tool calls (<a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>).</li>
<li><strong>Unverifiable prompt and model upgrades.</strong> Swapping models or tweaking system prompts silently alters tool ordering. Recording append-only JSONL traces and replaying them in CI catches argument and policy drift before live capital is exposed (<a href="/patterns/evals-and-replay">Evals &amp; replay</a>).</li>
</ul>
<p>You can inspect all four boundaries composed into one runnable file in <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a>, or see how I evaluate real-world runtimes in the <a href="/teardown/open-source-agent-harnesses">OSS harness teardown</a> and <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">security harness comparison</a>.</p>""")

    body += section("sprint-plan", "How a 2-week hardening sprint runs", table(["Window", "Focus", "Concrete artifact delivered"], [
        ["Days 1 to 2", "Loop, tool, and threat audit", "Written map of reachable tools, credentials, prompt-cache misses, and top 3 failure scenarios."],
        ["Days 3 to 5", "Offline failure fixtures", "Runnable pytest or TypeScript fixtures reproducing runaway spend, injection, or retry bugs locally."],
        ["Days 6 to 9", "Dispatcher & trace implementation", "Hardened custom dispatcher (caps, idempotency, taint/HITL gate) plus structured JSONL trace logger."],
        ["Days 10 to 12", "CI replay & handover", "Deterministic replay gate in CI, operator runbook, and live demo of blocked actions and recovery."],
    ], "Typical two-week custom harness hardening sprint"))

    body += section("contact", "Start with one workflow and one failure", f"""
<p>The fastest way to scope a sprint is to share one sanitized failure trace, the list of tools your agent can call, and the action that must never happen without approval. Keep API keys, credentials, and personal customer data out of the initial message. If you are still deciding how to scope the role internally, read the <a href="/guides/when-to-hire-an-agentic-engineer">hiring guide</a> first.</p>
<p><a class="button primary" href="{e(config['contact_url'], quote=True)}">{e(config['contact_label'])}</a></p>
<!-- Public contact/booking URL: configure site/config.json when supplied by the owner. -->
<p><a href="https://github.com/smowden">Christian Smorra (@smowden) on GitHub</a> · <a href="/about">About Christian</a> · <a href="/foundations/what-is-an-agent-harness">Read the Foundations</a></p>""")
    return body


def walkthrough(config):
    video_id = config.get("youtube_video_id")
    video = (
        f'<div class="video"><iframe title="Harness Patterns walkthrough by Christian Smorra" loading="lazy" '
        f'src="https://www.youtube-nocookie.com/embed/{e(video_id, quote=True)}" allow="fullscreen" '
        f'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
        if video_id
        else '<!-- Walkthrough video: set a verified youtube_video_id in site/config.json after publication. -->'
    )
    return video + """<p>Clone the repository and run the offline fixtures in order: start with the unbounded spend trace, test the prompt-injection taint guard, inspect the approval gate, and finish with the unified end-to-end custom harness and pytest suite.</p>""" + code("""python3 examples/01-circuit-breaker/example.py
python3 examples/06-prompt-injection-taint/example.py
python3 examples/07-custom-harness-end-to-end/example.py
python3 -m examples.runner --check
python3 -m pytest -q""", "bash", "Local walkthrough")


def about(config):
    return section("engineer", "The engineer behind Harness Patterns", """
<p>I am Christian Smorra (@smowden), an independent software and agentic systems engineer based in Berlin, Germany, and the author of HarnessPatterns.com. I design and harden the deterministic execution layer around AI models: tool dispatchers, capital and rate guardrails, indirect prompt-injection boundaries, context compaction, and trajectory evaluation harnesses.</p>
<p>This is the software engineering profile of Christian Smorra (@smowden). It is distinct from the CERN physicist with the same name.</p>
<p>A large part of my production work sits in high-stakes agentic systems, including prediction-market workflows where bad tool execution puts real capital at risk. Client identities, strategies, and production metrics stay under NDA. Every example published here uses deterministic mock APIs so engineers can inspect the exact failure mode and run the fix offline without API keys, live funds, or client records.</p>""") + section("philosophy", "Engineering philosophy: boring boundaries around probabilistic models", """
<p>My bias as an engineer is simple: treat LLMs as untrusted, probabilistic planners and wrap them in small, inspectable deterministic code. That view drives the structure of this site:</p>
<ul>
<li><strong>Start from the loop mechanics.</strong> Read <a href="/foundations/what-is-an-agent-harness">What is an agent harness?</a> and <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a> before reaching for heavy orchestration frameworks.</li>
<li><strong>Prove boundaries with runnable failure fixtures.</strong> Every pattern in the <a href="/">seven-pattern catalog</a> and the <a href="/guides/building-a-custom-agent-harness">custom harness guide</a> pairs production code with an offline Python fixture verified by <code>pytest</code>.</li>
<li><strong>Read primary source code, not marketing claims.</strong> Both the <a href="/teardown/open-source-agent-harnesses">five-harness OSS teardown</a> and the <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Vercel deepsec vs. Anthropic Mythos comparison</a> link directly to commit-pinned files and line ranges.</li>
<li><strong>Be blunt about scope limits.</strong> Regex toy token counts are labeled as toy token counts, in-process isolation is distinguished from OS sandboxes, and mock traces are never sold as live model benchmarks.</li>
</ul>""") + section("walkthrough", "Run the companion repository locally", walkthrough(config) + """
<p>The entire repository is MIT licensed and runs on Python 3.10+ with zero network dependencies. Grab the <a href="/downloads/harness-patterns-examples.zip">downloadable examples bundle</a>, read the <a href="/traces/SUMMARY.md">measured trace summary</a>, or browse the <a href="https://github.com/smowden/harness-patterns">GitHub repository</a>.</p>""") + section("profiles", "Verified profile and independent work", """
<p>Verified engineering profile: <a href="https://github.com/smowden">Christian Smorra (@smowden) on GitHub</a>. For two-week harness hardening sprints or 30-day reliability retainers, see <a href="/hire">work with Christian</a> or share the <a href="/guides/when-to-hire-an-agentic-engineer">hiring guide</a> with your team.</p>
<!-- X: add only a confirmed engineering profile URL. -->
<!-- Malt: add only after the profile is created and confirmed. -->
<!-- freelance.de: add only after the profile is created and confirmed. -->
<!-- YouTube and LinkedIn: add confirmed engineering profiles to site/config.json. -->""")


def home(traces):
    result = traces["01-circuit-breaker"]
    taint_res = traces["06-prompt-injection-taint"]
    custom_res = traces["07-custom-harness-end-to-end"]
    terminal = code(
        f'01 breaker  unbounded={result["before"]["tool_calls"]} calls (EUR {result["before"]["spent_cents"]/100:.0f}) -> cap={result["after"]["tool_calls"]} calls (EUR {result["after"]["spent_cents"]/100:.0f})\n'
        f'06 taint    unguarded={taint_res["before"]["unauthorized_actions"]} hijacks, {taint_res["before"]["leaked_secrets"]} leak -> guarded=0 hijacks, {taint_res["after"]["blocked_attempts"]} blocked\n'
        f'07 custom   orders={custom_res["executed_orders"]}  spent=EUR {custom_res["spent_cents"]/100:.0f}/{custom_res["cap_cents"]/100:.0f}  replay_equal={str(custom_res["replay_equal"]).lower()}  drift_rejected={str(custom_res["drift_rejected"]).lower()}',
        "text",
        "Reproduced offline trace summary",
    )
    foundation_cards = "".join(
        f"""<a class="foundation-card" href="/foundations/{f['slug']}">
<span class="micro">{e(f['category'])}</span>
<h3>{e(f['label'])}</h3>
<p>{e(f['summary'])}</p>
<span class="card-action">Read the guide</span></a>"""
        for f in FOUNDATIONS
    )
    pattern_cards = "".join(
        f"""<a class="pattern-card" href="/patterns/{p['slug']}" aria-label="{e(p['label'], quote=True)}">
<div class="card-diagram">{diagram(p['diagram'])}</div><div class="card-copy"><span class="micro">{e(p['category'])}</span>
<h3>{e(p['label'])}</h3><p>{e(p['summary'])}</p><span class="card-action">Read the pattern</span></div></a>"""
        for p in PATTERNS
    )
    return f"""<section class="home-hero"><div class="hero-copy"><p class="eyebrow">A field guide to production AI agent harnesses</p>
<h1>Production patterns for <span>reliable AI agents.</span></h1>
<p class="hero-deck">The model proposes the next tool call. The harness controls the loop, prompt cache, taint boundaries, spend limits, human approvals, and replay traces around it. Every pattern here pairs real production code with an offline Python fixture and primary-source teardowns.</p>
<div class="actions"><a class="button primary" href="/foundations/what-is-an-agent-harness">Start with Foundations</a><a class="button" href="#catalog">Browse 7 patterns</a><a class="button" href="/guides/building-a-custom-agent-harness">Build a custom harness</a></div>
<p class="hero-credit">By <a href="/about">Christian Smorra (@smowden)</a><br>Independent AI harness &amp; agentic engineer · Berlin, Germany</p></div>
<figure class="hero-diagram">{diagram('agent')}<figcaption>Agent = Model + Harness. Put non-negotiable invariants in deterministic code, never in prompt prose alone.</figcaption></figure></section>
<div class="reference-strip"><span><strong>3</strong> foundation guides</span><span><strong>7</strong> production patterns</span><span><strong>7</strong> runnable Python fixtures</span><span><strong>8</strong> pinned OSS &amp; security repos</span><span>MIT licensed · Zero client JS</span></div>

<section id="foundations" class="foundations-band"><div class="section-intro"><div><p class="eyebrow">Start here: Foundations</p><h2>Understand the runtime before choosing tools.</h2></div><p>Most production agent failures happen inside the loop, the prompt cache, or an opaque framework abstraction. Read these three pillar guides to ground every boundary in plain code.</p></div>
<div class="foundation-grid">{foundation_cards}</div></section>

<section id="catalog" class="catalog"><div class="section-intro"><div><p class="eyebrow">The 7-pattern catalog</p><h2>Start at the failure mode.</h2></div><p>Each reference covers the real LLM/API failure, production dispatcher code, an offline reproducible fixture, commit-pinned comparisons to real open-source harnesses, and honest trade-offs.</p></div>
<div class="pattern-grid">{pattern_cards}</div></section>

<section class="evidence-band"><div><p class="eyebrow">Hands-on centerpiece</p><h2>Build a custom harness from scratch.</h2><p>General coding agents and graph frameworks do not enforce EUR capital caps, SQL AST read-only checks, or taint downgrades on untrusted news feeds. Walk through four real production blueprints (trading, DB/DevOps, sovereign EU models, and CI security) and inspect one unified 180-line Python harness wired with replay tests.</p><div class="actions"><a class="button primary" href="/guides/building-a-custom-agent-harness">Read the custom harness guide</a><a class="text-link" href="/downloads/harness-patterns-examples.zip">Download all 7 examples (.zip)</a></div></div>
<div class="terminal"><div class="terminal-head">python3 -m examples.runner --check</div>{terminal}</div></section>

<section class="teardowns-band"><div class="section-intro"><div><p class="eyebrow">Primary-source teardowns</p><h2>How real production harnesses are built in code.</h2></div><p>On 8 December 2026 I audited the main branches of five coding harnesses and two frontier security harnesses. Every excerpt links directly to pinned commit SHAs and line ranges.</p></div>
<div class="teardown-grid">
<article class="teardown-card"><p class="eyebrow">Coding harnesses · 5 repositories</p><h3>OpenClaw, Pi, OpenHands, Cline &amp; Aider</h3><p>Verbatim code excerpts covering OpenClaw's 3-stage streaming repetition guard, Pi's stdin-secret sandbox launcher, OpenHands' fail-closed <code>ConfirmRisky</code> policy and index-0 condenser, Cline's ACP <code>rawInput</code> prompts, and Aider's assistant-turn history split.</p><div class="repo-list compact">{''.join(f'<div><strong>{e(r["name"])}</strong><code>{r["sha"]}</code></div>' for r in SNAPSHOTS)}</div><p><a class="button" href="/teardown/open-source-agent-harnesses">Read the OSS coding teardown</a></p></article>
<article class="teardown-card"><p class="eyebrow">Security harnesses · 2026 case study</p><h3>Vercel deepsec vs. Anthropic Mythos</h3><p>Why frontier models still drown security teams in false positives when run raw. Side-by-side comparison of Vercel's 5-stage 1,000-sandbox pipeline (<code>vercel-labs/deepsec</code>) and Anthropic's threat-model-first PoC verification harness (<code>defending-code-reference-harness</code>) with canary triage evals.</p><div class="repo-list compact">{''.join(f'<div><strong>{e(r["name"])}</strong><code>{r["sha"]}</code></div>' for r in SECURITY_SNAPSHOTS)}</div><p><a class="button" href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Read the security harness comparison</a></p></article>
</div></section>

<section class="work-callout"><div><p class="eyebrow">Put the patterns to work</p><h2>A production agent needs a reviewable execution path.</h2><p>I work independently from Berlin with European and remote engineering teams on custom harness architecture, deterministic guardrails, prompt-injection isolation, and CI replay suites. No hype, no black-box framework lock-in, and full ownership of clean source code.</p></div><div class="actions"><a class="button primary" href="/hire">Work with Christian</a><a href="/guides/when-to-hire-an-agentic-engineer">Read the hiring &amp; EU review guide</a><a href="/about">About Christian (@smowden)</a></div></section>"""
