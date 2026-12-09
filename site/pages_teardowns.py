"""Primary-source teardowns: 5 Open-Source Coding Harnesses and Vercel deepsec vs. Anthropic Mythos."""
from html import escape as e

from data import MATRIX, SECURITY_SNAPSHOTS, SNAPSHOTS, sec_source, source
from ui import code, figure, note, section, table


def oss_teardown():
    snapshot_rows = [
        [e(r["name"]), f'<a href="https://github.com/{r["repo"]}">{e(r["repo"])}</a>', e(r["language"]), f'{r["stars"]:,}', f'<code>{r["sha"]}</code>']
        for r in SNAPSHOTS
    ]
    body = note(
        "On 8 December 2026 I audited the main branches of five open-source coding harnesses (six repositories, 741,177 combined GitHub stars at audit time). Every excerpt and link below is pinned to the exact commit SHA inspected on that date.",
        "Audit provenance",
    )
    body += section("overview", "Five harnesses, six pinned repositories", """
<p>Marketing pages make every AI coding agent sound interchangeable. Reading their source code tells a different story. Underneath the CLI prompts and editor UIs, OpenClaw, Pi, OpenHands, Cline, and Aider make sharply different architectural choices on loop steering, degenerate-output guards, history compaction, secret handling, and permission prompts.</p>
<p>OpenHands splits its application and cloud sandbox API from a dedicated Python runtime package (<code>software-agent-sdk</code>). Pi migrated from <code>badlogic/pi-mono</code> to <code>earendil-works/pi</code> and keeps its core loop minimal so compaction and sandboxes live in extensions. Star counts record community adoption at audit time, not fitness for a specific workload; use the code excerpts below to decide which mechanism belongs in your own runtime.</p>"""
        + table(["Harness", "Repository", "Language", "Stars (8 Dec 2026)", "Pinned commit"], snapshot_rows, "Audited repositories pinned on 8 December 2026"))

    rows = []
    for label, cells in MATRIX:
        row = [e(label)]
        for index, cell in zip([0, 1, 3, 4, 5], cells):
            links = []
            for entry in cell:
                text, path, *kind = entry
                links.append(f'<li><a href="{source(index, path, bool(kind and kind[0]))}">{e(text)}</a><code>{e(path)}</code></li>')
            row.append('<ul class="source-links">' + "".join(links) + "</ul>")
        rows.append(row)
    body += section("matrix", "Commit-pinned file and module map", table(
        ["Layer", "OpenClaw", "Pi", "OpenHands SDK", "Cline", "Aider"],
        rows,
        "Source-code navigation matrix across five open-source harnesses",
    ) + f"""
<p>OpenHands also exposes an application-level <a href="{source(2, 'src/api/cloud/sandbox-service.api.ts')}">cloud sandbox API</a> and a root <a href="{source(2, 'AGENTS.md')}">AGENTS.md</a> beside its Python SDK modules. Directory links point to the whole package; the sections below quote specific verified lines from the files that implement real safety and state invariants.</p>""")

    body += section("openclaw", "1. OpenClaw: 3-stage streaming repetition guard and cancellation-safe steering", f"""
<p>Most coding harnesses stop runaway output with a blunt <code>max_turns</code> counter. OpenClaw (<code>openclaw/openclaw</code> @ <code>47253f6caa4f</code>) ships a dedicated three-stage repetition circuit breaker in <a href="{source(0, 'packages/agent-core/src/repetition-guard.ts', lines='L1-L70')}"><code>packages/agent-core/src/repetition-guard.ts#L1-L70</code></a> (adapted from Hermes Agent) that inspects long visible-text or reasoning blocks before a stuck model burns through an entire context window.</p>
<ul>
<li><strong>Thresholds (L2 to L5):</strong> Checks begin at <code>FIRST_CHECK_CHARS = 16_000</code>, inspect up to <code>TAIL_CHARS = 64_000</code>, slide a <code>WINDOW_CHARS = 60</code> window, and require <code>MIN_REPEATS = 5</code>.</li>
<li><strong>False-positive filter (L17 to L20):</strong> Distinct JSON rows or log lines sharing similar prefixes do not trip the breaker when unique normalized lines exceed half of <code>lineCount</code>.</li>
<li><strong>Three escalation stages (L21 to L70):</strong> Stage 1 measures line-frequency dominance (<code>repeatedLineChars &gt;= text.length / 2</code>); Stage 2 counts non-overlapping 60-character windows; Stage 3 samples exact periods across 32 evenly spaced anchors (<code>sample = 0..31</code>) to catch long repeated blocks whose 60-character windows rarely collide.</li>
</ul>"""
        + code("""const FIRST_CHECK_CHARS = 16_000;
const TAIL_CHARS = 64_000;
const WINDOW_CHARS = 60;
const MIN_REPEATS = 5;

  // Similar prefixes in distinct records are not a loop, even when their windows repeat.
  if (lineCount >= MIN_REPEATS && counts.size > lineCount / 2) {
    return false;
  }
  const dominantChars = text.length / 2;
  let repeatedLineChars = 0;
  for (const [line, count] of counts) {
    if (count >= MIN_REPEATS) {
      repeatedLineChars = Math.max(repeatedLineChars, line.length * count);
    }
  }
  if (repeatedLineChars >= dominantChars) {
    return true;
  }""", "typescript", "OpenClaw · packages/agent-core/src/repetition-guard.ts (L2-L30)") + f"""
<p>OpenClaw's mid-loop steering handler in <a href="{source(0, 'packages/agent-core/src/agent-loop-steering.ts', lines='L11-L35')}"><code>packages/agent-core/src/agent-loop-steering.ts#L11-L35</code></a> solves a subtle race condition: operator interrupts can be cancelled while an event sink is awaiting publication. <code>commitInputMessages</code> checks <code>consumeQueuedMessageCancellation</code> both before and after emitting <code>message_start</code>, and records <code>commitInternalToolTurnInput</code> before fallible event publication so continuation cannot replay the prior turn's input twice:</p>"""
        + code("""  for (const message of orderSystemUpdateMessages(messages)) {
    if (config.consumeQueuedMessageCancellation?.(message)) {
      continue;
    }
    await emit({ type: "message_start", message });
    if (config.consumeQueuedMessageCancellation?.(message)) {
      continue;
    }
    if (message.role === "user") {
      onUserMessage();
    }
    context.messages.push(message);
    newMessages.push(message);
    if (!isOpenClawSystemUpdateMessage(message)) {
      // Acceptance precedes fallible publication so continuation cannot reuse the prior input.
      commitInternalToolTurnInput(config.completesToolTurn);
    }
    await emit({ type: "message_end", message });
    injectedMessage = true;
  }""", "typescript", "OpenClaw · packages/agent-core/src/agent-loop-steering.ts (L20-L39)") + """
<p><strong>Patterns demonstrated:</strong> <a href="/patterns/circuit-breakers-and-guardrails">Circuit breakers &amp; guardrails</a> and <a href="/foundations/anatomy-of-an-agent-loop">Anatomy of an agent loop</a>.</p>""")

    body += section("pi", "2. Pi: extension-hook compaction and stdin-secret sandbox hygiene", f"""
<p>Pi (<code>earendil-works/pi</code> @ <code>e6282244219b</code>) keeps its core loop (<code>packages/agent/src/agent-loop.ts</code>) small and pushes compaction and execution environments into explicit plugin hooks. Two files stand out as clean production templates.</p>
<p>First, <a href="{source(1, 'packages/coding-agent/examples/extensions/custom-compaction.ts', lines='L25-L65')}"><code>custom-compaction.ts#L25-L65</code></a> intercepts <code>session_before_compact</code>, looks up a faster, cheaper summarizer model (<code>gemini-2.5-flash</code>) from the model registry, tracks <code>firstKeptEntryId</code> and <code>tokensBefore</code>, and carries <code>previousSummary</code> forward so repeated compactions do not lose earlier goals:</p>"""
        + code("""	pi.on("session_before_compact", async (event, ctx) => {
		const { preparation, branchEntries: _, signal } = event;
		const { messagesToSummarize, turnPrefixMessages, tokensBefore, firstKeptEntryId, previousSummary } = preparation;

		// Use Gemini Flash for summarization (cheaper/faster than most conversation models)
		const model = ctx.modelRegistry.find("google", "gemini-2.5-flash");
		if (!model) {
			ctx.ui.notify(`Could not find Gemini Flash model, using default compaction`, "warning");
			return;
		}
		const allMessages = [...messagesToSummarize, ...turnPrefixMessages];
		const conversationText = serializeConversation(convertToLlm(allMessages));
		const previousContext = previousSummary ? `\\n\\nPrevious session summary for context:\\n${previousSummary}` : "";""", "typescript", "Pi · packages/coding-agent/examples/extensions/custom-compaction.ts (L21-L46)") + f"""
<p>Second, Pi's host sandbox launcher in <a href="{source(1, 'apps/p2/plugins/envs/sandbox-host.ts', lines='L29-L55')}"><code>apps/p2/plugins/envs/sandbox-host.ts#L29-L55</code></a> content-addresses launcher bundles using a 16-character SHA-256 digest (<code>bundleOf</code>) and enforces a strict secret-hygiene rule: CLI arguments are visible to host process monitors, so secret metadata (hosts and versions) travels in the base64 config while actual secret values are piped only over <code>stdin</code> during <code>start</code>:</p>"""
        + code("""/**
 * The sandbox configuration the launcher takes: base64 JSON of what the VM needs. Secrets are named with their hosts
 * and versions, never their values (the command line is visible on the host): `start` reads those on stdin.
 */
export function sandboxArgument(config: GondolinEnvConfig, secrets: readonly SecretMeta[] = []): string {
	const value = {
		...(config.image === undefined ? {} : { image: config.image }),
		mounts: config.mounts ?? [],
		allowHosts: config.allowHosts ?? [],
		diskGb: config.diskGb ?? DEFAULT_DISK_GB,
		...(secrets.length ? { secrets } : {}),
	};
	return Buffer.from(JSON.stringify(value)).toString("base64");
}""", "typescript", "Pi · apps/p2/plugins/envs/sandbox-host.ts (L52-L67)") + """
<p><strong>Patterns demonstrated:</strong> <a href="/patterns/context-compaction">Context compaction</a>, <a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>, and <a href="/foundations/harness-vs-framework">Harness vs. framework</a>.</p>""")

    body += section("openhands", "3. OpenHands SDK: index-0 system-prompt invariant and fail-closed risk policy", f"""
<p>Extracting the runtime into <code>OpenHands/software-agent-sdk</code> (@ <code>2ed224d57f36</code>) gave OpenHands the cleanest modular Python security and context stack of the five projects.</p>
<p>In <a href="{source(3, 'openhands-sdk/openhands/sdk/context/condenser/llm_summarizing_condenser.py', lines='L31-L70')}"><code>llm_summarizing_condenser.py#L31-L70</code></a>, <code>_leading_system_prompt_index</code> enforces the repo-wide invariant that condensation must never drop <code>SystemPromptEvent</code> at index 0. <code>LLMSummarizingCondenser</code> defaults to <code>max_size = 240</code> and <code>keep_first = 2</code>, uses an independent <code>llm</code> attribute to summarize forgotten events while token-counting against <code>agent_llm</code>, and requires at least <code>minimum_progress = 0.1</code> per condensation pass:</p>"""
        + code("""def _leading_system_prompt_index(events: Sequence[LLMConvertibleEvent]) -> int | None:
    \"\"\"Index of the first ``SystemPromptEvent`` in ``events``, or ``None``.

    The agent loop guarantees the ``SystemPromptEvent`` sits at the head of the
    view (index 0), so condensation must never forget it -- otherwise the
    condensed view would open with a non-system message and violate the
    repo-wide "system before first user" invariant.
    \"\"\"
    for i, event in enumerate(events):
        if isinstance(event, SystemPromptEvent):
            return i
    return None""", "python", "OpenHands SDK · llm_summarizing_condenser.py (L31-L43)") + f"""
<p>On the security boundary, <a href="{source(3, 'openhands-sdk/openhands/sdk/security/confirmation_policy.py', lines='L9-L48')}"><code>confirmation_policy.py#L9-L48</code></a> implements a fail-closed discriminated union (<code>AlwaysConfirm</code>, <code>NeverConfirm</code>, and <code>ConfirmRisky</code>). <code>ConfirmRisky</code> defaults to <code>threshold = SecurityRisk.HIGH</code> and <code>confirm_unknown = True</code>, with a Pydantic validator forbidding <code>threshold = UNKNOWN</code>:</p>"""
        + code("""class ConfirmRisky(ConfirmationPolicyBase):
    threshold: SecurityRisk = SecurityRisk.HIGH
    confirm_unknown: bool = True

    @field_validator("threshold")
    def validate_threshold(cls, v: SecurityRisk) -> SecurityRisk:
        if v == SecurityRisk.UNKNOWN:
            raise ValueError("Threshold cannot be UNKNOWN")
        return v

    def should_confirm(self, risk: SecurityRisk = SecurityRisk.UNKNOWN) -> bool:
        if risk == SecurityRisk.UNKNOWN:
            return self.confirm_unknown
        return risk.is_riskier(self.threshold)""", "python", "OpenHands SDK · security/confirmation_policy.py (L43-L61)") + f"""
<p>That policy sits on top of the full <a href="{source(3, 'openhands-sdk/openhands/sdk/security', True)}"><code>openhands/sdk/security/</code></a> package, which ships AST-level shell parsing (<code>_shell_ast.py</code>, <code>shell_parser.py</code>), <code>defense_in_depth/</code>, <code>grayswan/</code>, <code>llm_analyzer.py</code>, <code>toolshield_llm_analyzer.py</code>, and <code>ensemble.py</code>.</p>
<p><strong>Patterns demonstrated:</strong> <a href="/patterns/context-compaction">Context compaction</a>, <a href="/patterns/explore-plan-act">Explore, plan, act</a>, <a href="/patterns/subagent-isolation">Subagent isolation</a>, and <a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>.</p>""")

    body += section("cline", "4. Cline: ACP permission gates exposing raw tool arguments", f"""
<p>Cline (<code>cline/cline</code> @ <code>1abc0b82a45a</code>) translates CLI tool approvals into Agent Client Protocol (ACP) requests inside <a href="{source(4, 'apps/cli/src/acp/permissions.ts', lines='L16-L80')}"><code>apps/cli/src/acp/permissions.ts#L16-L80</code></a>. Two small details in that file prevent common human-in-the-loop security bugs:</p>
<ul>
<li><strong>Raw argument transparency (L41 to L47):</strong> <code>translateToolToPermissionRequest</code> puts <code>rawInput: request.input</code> directly into <code>ToolCallUpdate</code> alongside the human title, ensuring the reviewer inspects the exact payload instead of a polite model paraphrase.</li>
<li><strong>Fail-closed cancellation and unknown options (L70 to L87):</strong> Cancelling the dialog or returning an unrecognized <code>optionId</code> resolves to <code>approved: false</code>, never a silent fall-through.</li>
</ul>"""
        + code("""export function translateToolToPermissionRequest(
	request: ToolApprovalRequest,
	sessionId: string,
): RequestPermissionRequest {
	const toolCall: ToolCallUpdate = {
		toolCallId: request.toolCallId,
		title: buildToolTitle(request.toolName, request.input),
		kind: mapToolKind(request.toolName),
		status: "pending",
		rawInput: request.input,
	};
	return { sessionId, toolCall, options: PERMISSION_OPTIONS };
}

export function handlePermissionResponse(outcome): ToolApprovalResult {
	if (outcome.outcome === "cancelled") {
		return { approved: false, reason: "Permission request was cancelled" };
	}
	switch (outcome.optionId) {
		case "allow_once":
		case "allow_always":
			return { approved: true };
		case "reject_once":
		case "reject_always":
			return { approved: false, reason: "User rejected the tool call" };
		default:
			return { approved: false, reason: `Unknown permission option: ${outcome.optionId}` };
	}
}""", "typescript", "Cline · apps/cli/src/acp/permissions.ts (L37-L88)") + """
<p><strong>Patterns demonstrated:</strong> <a href="/patterns/explore-plan-act">Explore, plan, act</a> and <a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>.</p>""")

    body += section("aider", "5. Aider: recursive head/tail history split and tree-sitter RepoMap", f"""
<p>Aider (<code>Aider-AI/aider</code> @ <code>5dc9490bb35f</code>) enforces strict API turn-alternation invariants inside <a href="{source(5, 'aider/history.py', lines='L7-L70')}"><code>aider/history.py#L7-L70</code></a>. <code>ChatSummary</code> defaults to <code>max_tokens = 1024</code>, walks backwards from the tail until it fills <code>half_max_tokens</code> (respecting <code>min_split = 4</code> and recursion depth cap <code>depth &gt; 3</code>), and then steps <code>split_index</code> backwards until <code>messages[split_index - 1]["role"] == "assistant"</code>. On the way out, <code>summarize</code> guarantees the returned array ends with an assistant message (appending <code>"Ok."</code> if needed) so strict user/assistant providers never return HTTP 400:</p>"""
        + code("""    def summarize(self, messages, depth=0):
        messages = self.summarize_real(messages)
        if messages and messages[-1]["role"] != "assistant":
            messages.append(dict(role="assistant", content="Ok."))
        return messages

        # Iterate over the messages in reverse order
        for i in range(len(sized) - 1, -1, -1):
            tokens, _msg = sized[i]
            if tail_tokens + tokens < half_max_tokens:
                tail_tokens += tokens
                split_index = i
            else:
                break

        # Ensure the head ends with an assistant message
        while messages[split_index - 1]["role"] != "assistant" and split_index > 1:
            split_index -= 1""", "python", "Aider · aider/history.py (L27-L61)") + f"""
<p>To keep chat history short in the first place, Aider pairs <code>ChatSummary</code> with <a href="{source(5, 'aider/repomap.py')}"><code>aider/repomap.py</code></a> (867 lines), which parses repository files via tree-sitter and ranks relevant symbols dynamically inside a fixed token budget instead of stuffing static docs into every turn.</p>
<p><strong>Patterns demonstrated:</strong> <a href="/patterns/context-compaction">Context compaction</a> and <a href="/patterns/persistent-instructions">Persistent instructions</a>.</p>""")

    body += section("synthesis", "Cross-repo takeaways and what coding harnesses still leave to you", """
<p>Putting all five codebases side by side exposes two clear engineering conclusions:</p>
<ol>
<li><strong>Every mature harness encodes provider API invariants directly inside compaction.</strong> OpenHands pins <code>SystemPromptEvent</code> at index 0; Aider aligns head splits on assistant turns and appends <code>"Ok."</code> when required; Pi forwards <code>previousSummary</code> through a separate cheaper model. Naive message slicing breaks live APIs and silently discards rules.</li>
<li><strong>Coding-agent safety stops short of domain-agent invariants.</strong> Only OpenHands ships shell AST parsing and multi-analyzer risk scoring in core, and only OpenClaw ships a three-stage streaming repetition guard. None of the five coding harnesses enforce financial spend ceilings, business-intent idempotency keys, SQL AST read-only checks, or automatic session taint downgrades after reading untrusted web or market feeds.</li>
</ol>
<p>That boundary explains why teams building financial, operational, or regulated agents use these five codebases as reference material and still build a narrow, verifiable <a href="/guides/building-a-custom-agent-harness">custom agent harness</a> for production. Compare how security-focused teams solved the same problem in <a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Vercel deepsec vs. Anthropic Mythos</a>, review build-versus-adopt trade-offs in <a href="/foundations/harness-vs-framework">Agent harness vs. framework</a>, or see how I audit production runtimes on the <a href="/hire">engagements page</a> (and <a href="/guides/when-to-hire-an-agentic-engineer">hiring guide</a>).</p>""")
    return body


def security_teardown():
    snap_rows = [
        [
            e(r["name"]),
            f'<a href="{sec_source(i)}">{e(r["repo"])}</a>',
            e(r["language"]),
            f'{r["stars"]:,}',
            f'<code>{r["sha"]}</code>',
        ]
        for i, r in enumerate(SECURITY_SNAPSHOTS)
    ]
    body = figure(
        "security",
        "Vercel deepsec separates investigation from a secondary revalidation filter across 1,000+ sandboxes. Anthropic's reference harness starts with human-guided threat modeling and requires sandboxed PoC execution.",
    )
    body += section("thesis", "Why even Mythos-class frontier models fail raw without a verification harness", """
<p>Security vulnerability hunting is the sharpest stress test for AI agent harnesses in 2026. Point a frontier model (Claude Mythos, Opus, or Codex at maximum reasoning) directly at a large repository with a prompt asking for security bugs, and the result is predictable: dozens of plausible-sounding warnings, high false-positive rates, hallucinated exploit paths, and burned engineering hours triaging noise.</p>
<p>Both Vercel and Anthropic published open-source reference harnesses in 2026 that prove the same engineering lesson: model capability alone does not turn vulnerability scanning into usable signal. Multi-stage pipelines, isolated sandboxes, mandatory proof verification, and regression evals do the heavy lifting. Below is a primary-source architectural comparison of <code>vercel-labs/deepsec</code> and <code>anthropics/defending-code-reference-harness</code>.</p>"""
        + table(["Project", "Pinned repository", "Language", "Stars (8 Dec 2026)", "Commit"], snap_rows, "Audited security harness repositories"))

    body += section("vercel-deepsec", "Vercel deepsec: 5-stage pipeline and 1,000+ parallel sandboxes", f"""
<p>Vercel built <a href="{sec_source(0)}"><code>vercel-labs/deepsec</code></a> (@ <code>631c499e3a5e</code>, TypeScript) to find and fix vulnerabilities across large codebases using its <a href="https://vercel.com/docs/agent-harnesses">Durable Agent Harnesses</a> model (detailed in Vercel's <a href="https://vercel.com/blog/introducing-deepsec-find-and-fix-vulnerabilities-in-your-code-base">launch post</a>). Instead of running one giant single-agent sweep, <code>deepsec</code> breaks vulnerability analysis into five explicit stages:</p>
<ol>
<li><strong>Scan:</strong> Fast regex and static surface discovery narrows a sprawling codebase down to candidate attack surfaces before spending reasoning tokens.</li>
<li><strong>Investigate:</strong> Isolated worker agents trace data flow across candidate paths inside ephemeral sandboxes.</li>
<li><strong>Revalidate:</strong> A dedicated secondary agent pass acts purely as a skeptic to filter out false positives before any human sees a report. Separating generation from revalidation stops confirmation bias inside one shared conversation context.</li>
<li><strong>Enrich:</strong> Attaches git history, file ownership, and repository metadata so real findings route to the right maintainers.</li>
<li><strong>Export:</strong> Writes structured tickets or pull-request comments only for findings that survived revalidation.</li>
</ol>
<p>Two implementation details in the repository stand out for harness engineers:</p>
<ul>
<li><strong>Massive sandbox fan-out (<code>sandbox-all.ts</code>, <code>sandbox-process.ts</code>):</strong> <code>deepsec</code> scales parallel investigations across 1,000+ isolated Vercel Sandboxes. Every model-chosen command runs inside a disposable sandbox and never touches the host function's primary disk, matching the core isolation boundary described in <a href="/patterns/subagent-isolation">Subagent isolation</a> and <a href="/patterns/prompt-injection-and-taint-isolation">Prompt injection &amp; taint isolation</a>.</li>
<li><strong>Repo-committed structured state (<code>.deepsec/data/</code>):</strong> Explicit <code>preflight.ts</code>, <code>metrics.ts</code>, and <code>data-commit.ts</code> modules persist JSON file-audit artifacts cleanly instead of leaving findings buried inside ephemeral chat logs.</li>
</ul>""")

    body += section("anthropic-mythos", "Anthropic Mythos / Project Glasswing: threat-model-first PoC verification", f"""
<p>Anthropic's official <a href="{sec_source(1)}"><code>anthropics/defending-code-reference-harness</code></a> (@ <code>d3bea6b5793b</code>, Python), alongside independent enterprise testing reports from <a href="https://blog.cloudflare.com/cyber-frontier-models/">Cloudflare</a>, <a href="https://www.tenable.com/blog/testing-claude-mythos-preview-for-code-security-tenable">Tenable</a>, <a href="https://www.chainguard.dev/unchained/introducing-chainguard-harness">Chainguard</a>, and the community <a href="https://github.com/flaw0-security/mythosharness">mythosharness</a> pipeline, takes a complementary defense-in-depth architecture built around <code>CLAUDE.md</code> and modular <code>.claude/skills/</code> stages:</p>
<ol>
<li><strong>Human-guided threat modeling first (<code>threat-model</code>: <code>bootstrap.md</code>, <code>interview.md</code>, <code>schema.md</code>):</strong> Before hunting for bugs, the harness conducts a structured threat-modeling phase to define assets, trust boundaries, and attacker capabilities. Without a threat model, frontier models waste huge token budgets reporting out-of-scope low-severity issues.</li>
<li><strong>Targeted hunting and triage (<code>vuln-scan</code> / <code>dnr-hunt</code> -> <code>triage</code>):</strong> Candidate bugs are filtered against the threat model and scored before deeper verification runs.</li>
<li><strong>Sandboxed PoC verification (<code>verify</code> via <code>dnr_harness/agent_image.py</code>, <code>bin/vp-sandboxed</code>, <code>docs/agent-sandbox.md</code>):</strong> The harness refuses to treat a narrative explanation as proof. It forces the agent to run a reproducible proof-of-concept exploit inside an isolated container image, turning subjective vulnerability claims into binary pass/fail evidence.</li>
<li><strong>Patch and response (<code>patch</code> -> <code>dnr-respond</code>):</strong> Verified findings move to patch drafting and regression verification.</li>
</ol>
<p>Two engineering primitives inside Anthropic's reference repo deserve copying into almost any long-running agent harness:</p>
<ul>
<li><strong>Canary triage fixtures (<code>.claude/skills/triage/fixtures/canary-findings.json</code>):</strong> A fixed set of known-good and known-bad findings tests the triage stage on every prompt or model update so recall and precision cannot regress silently (<a href="/patterns/evals-and-replay">Evals &amp; replay</a>).</li>
<li><strong>Crash-resumable checkpoints (<code>.claude/skills/_lib/checkpoint.py</code>):</strong> Multi-hour security sweeps persist stage checkpoints to disk so transient API errors or rate limits resume cleanly instead of restarting an expensive sweep from zero.</li>
</ul>""")

    comp_rows = [
        ["Primary pipeline", "<code>Scan -> Investigate -> Revalidate -> Enrich -> Export</code>", "<code>threat-model -> vuln-scan / dnr-hunt -> triage -> verify -> patch -> dnr-respond</code>"],
        ["Noise & false-positive defense", "Dedicated secondary <code>Revalidate</code> agent pass filtering candidate findings.", "Human-guided <code>threat-model</code> upfront + sandboxed PoC execution + <code>canary-findings.json</code> triage evals."],
        ["Execution sandbox", "1,000+ parallel ephemeral Vercel Sandboxes (<code>sandbox-all.ts</code>, <code>sandbox-process.ts</code>).", "Isolated container image & wrapper (<code>dnr_harness/agent_image.py</code>, <code>bin/vp-sandboxed</code>)."],
        ["State & resumability", "Repo-committed JSON audit artifacts under <code>.deepsec/data/</code> (<code>preflight.ts</code>, <code>data-commit.ts</code>).", "Explicit stage checkpointing via <code>.claude/skills/_lib/checkpoint.py</code>."],
        ["Language & structure", "TypeScript; custom durable workflow stages (no graph framework).", "Python + structured <code>CLAUDE.md</code> and <code>.claude/skills/</code> modules (no graph framework)."],
        ["Best fit", "High-fanout continuous vulnerability scanning across large monorepos and fleet services.", "Deep, high-stakes security audits where reproducible PoCs and threat-model alignment are mandatory."],
    ]
    body += section("comparison", "Side-by-side architectural comparison", table(
        ["Dimension", "Vercel deepsec", "Anthropic defending-code-reference-harness"],
        comp_rows,
        "Architectural comparison of Vercel deepsec and Anthropic's Mythos reference harness",
    ))

    body += section("economics", "Operational economics: token spend vs. senior engineering time", """
<p>Enterprise disclosures from Tenable and Cloudflare put useful real-world numbers behind these harnesses. Running deep multi-repository vulnerability sweeps with frontier reasoning models easily consumes tens of thousands of dollars per month in token spend. Yet every partner report reaches the same conclusion: compute cost is no longer the primary bottleneck. Senior security engineers writing accurate threat models, reviewing exploit impact, validating patch safety, and managing responsible disclosure remain the scarce resource.</p>
<p>That operational reality explains why both harnesses invest heavily in automated false-positive rejection (Vercel's <code>Revalidate</code> pass; Anthropic's sandboxed PoC gate and canary fixtures). Every false positive that leaks past the harness burns thirty minutes of a senior engineer's focus. Spending an extra few dollars on sandboxed verification or a skeptical second pass saves orders of magnitude more in human triage time.</p>
<p>Chainguard's write-up on its own internal security harness points to the same operational lesson: reproducible build and test environments around the model matter just as much as the model weights. If the sandbox cannot compile the target repository, seed realistic test inputs, and execute an exploit script deterministically, even the best reasoning model falls back to speculative static guesses.</p>""")

    body += section("pattern-code", "Minimal two-stage verification + canary check skeleton", """
<p>You can adopt the shared verification architecture of <code>deepsec</code> and <code>defending-code-reference-harness</code> in under forty lines of Python for any high-stakes audit or CI pipeline. Keep the investigator and the skeptical validator in separate fresh contexts, require a deterministic sandbox check, and run canary fixtures on every prompt change:</p>"""
        + code("""def verify_candidate_finding(candidate: dict, sandbox_runner, validator_client, threat_model: dict) -> dict:
    # 1. Fresh skeptical context: never share the investigator's confirmation-biased thread.
    verdict = validator_client.review_isolated(
        finding=candidate,
        threat_model=threat_model,
        instruction="Reject unless impact is in-scope and exploit steps are concrete.",
    )
    if not verdict["accepted"]:
        return {"status": "rejected_by_revalidator", "reason": verdict["reason"]}

    # 2. Proof over speculation: execute the PoC inside an isolated container with no host secrets.
    poc = sandbox_runner.run_in_container(
        repo_commit=candidate["commit_sha"],
        script=candidate["poc_script"],
        timeout_seconds=30,
        network="none",
    )
    if poc.exit_code != 0 or not poc.reproduced_signal:
        return {"status": "unverified_poc", "exit_code": poc.exit_code}

    return {"status": "verified", "finding": candidate, "poc_digest": poc.stdout_sha256}

def run_canary_triage_gate(triage_fn, canary_fixtures: list[dict]) -> None:
    for case in canary_fixtures:
        predicted = triage_fn(case["finding"])["in_scope"]
        assert predicted == case["expected_in_scope"], f"canary regression on {case['id']}" """, "python", "Two-stage revalidation, sandboxed PoC gate, and canary check"))

    body += section("lessons", "Four patterns to borrow for your own custom harness", """
<p>You do not need a 1,000-sandbox security fleet to apply the four lessons shared by both repositories:</p>
<ol>
<li><strong>Skip monolithic single-agent loops for multi-stage workflows.</strong> Both teams built small, explicit stage pipelines without adopting a heavy orchestration framework (<a href="/foundations/harness-vs-framework">Harness vs. framework</a>).</li>
<li><strong>Separate generation from verification.</strong> Never ask the same conversation context that proposed a finding (or a financial trade, or a SQL migration) to grade its own work. Use a fresh skeptical pass or a deterministic test/PoC gate.</li>
<li><strong>Run untrusted code and untrusted data inside real sandboxes.</strong> In-process isolation protects prompt context; containers and microVMs protect the host filesystem and credentials (<a href="/patterns/subagent-isolation">Subagent isolation</a>).</li>
<li><strong>Ship canary fixtures and resumable checkpoints from week one.</strong> Any harness that runs longer than five minutes or evolves across model versions needs disk checkpoints and fixed regression inputs (<a href="/patterns/evals-and-replay">Evals &amp; replay</a>).</li>
</ol>
<p>Apply these exact patterns in Blueprint 4 of <a href="/guides/building-a-custom-agent-harness">Building a custom AI agent harness</a>, compare general coding runtimes in the <a href="/teardown/open-source-agent-harnesses">five-harness OSS teardown</a>, or see <a href="/hire">how I help teams design and audit production harnesses</a>.</p>""")
    return body
