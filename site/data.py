"""Editorial metadata and commit-pinned repository snapshots."""
ORIGIN = "https://harnesspatterns.com"
REPO = "https://github.com/smowden/harness-patterns"
DATE = "2026-12-08"
AUTHOR_ID = ORIGIN + "/#christian-smorra"

FOUNDATIONS = [
    {
        "slug": "what-is-an-agent-harness",
        "label": "What is an agent harness?",
        "title": "What Is an Agent Harness? Architecture & Production Layers",
        "meta_title": "What Is an Agent Harness? Architecture & Layers",
        "description": "Learn what an AI agent harness is, how harness engineering separates model proposals from runtime control, the seven core layers, and when a plain script wins.",
        "deck": "The model generates candidate tool calls. The harness decides what enters the context window, which calls may run, and how failures stop.",
        "category": "Foundations · 1 of 3",
        "diagram": "agent",
        "summary": "The Model + Harness split, the seven layers of a production runtime, and when not to build an agent.",
    },
    {
        "slug": "anatomy-of-an-agent-loop",
        "label": "Anatomy of an agent loop",
        "title": "Anatomy of an Agent Loop: Cache Prefixes, Tools & Stopping",
        "meta_title": "Anatomy of an Agent Loop: Cache, Tools & Stopping",
        "description": "Turn-by-turn breakdown of a production LLM tool loop: message arrays, prompt-cache prefix stability, parallel calls, mid-loop steering, and exit invariants.",
        "deck": "A working agent loop fits in sixty lines of Python. The engineering work sits in cache stability, error re-injection, steering, and hard stopping rules.",
        "category": "Foundations · 2 of 3",
        "diagram": "loop",
        "summary": "Message arrays, prompt-cache stability, parallel tool calls, mid-loop steering, and stopping invariants.",
    },
    {
        "slug": "harness-vs-framework",
        "label": "Harness vs. framework",
        "title": "Agent Harness vs. Framework: Custom Loop, Managed Agents, or SDK?",
        "meta_title": "Agent Harness vs. Framework: Build or Adopt?",
        "description": "Compare a 150-line custom harness with Claude Managed Agents, LangGraph, Pydantic AI, OpenHands SDK, Pi, and Vercel AI SDK on control, caching, and EU hosting.",
        "deck": "Hosted runtimes and frameworks speed up prototypes, then get in the way when you need byte-level cache control, taint isolation, or financial invariants.",
        "category": "Foundations · 3 of 3",
        "diagram": "custom",
        "summary": "Honest trade-off matrix comparing custom loops, Claude Managed Agents, LangGraph, Pydantic AI, and OSS SDKs.",
    },
]

PATTERNS = [
    {
        "slug": "circuit-breakers-and-guardrails",
        "label": "Circuit breakers & guardrails",
        "title": "Circuit Breakers & Deterministic Guardrails for AI Agents",
        "description": "Stop runaway agent tool calls with spend caps, call budgets, repetition guards, and idempotency keys. Includes production code and a verified Python trace.",
        "deck": "Put limits in the tool dispatcher. A model can keep proposing valid orders; the harness decides whether the next side effect is allowed to run.",
        "category": "Execution control",
        "diagram": "breaker",
        "example": "01-circuit-breaker",
        "summary": "Bound tool calls, capital, and repetition before dispatch. Deduplicate retries by business intent.",
    },
    {
        "slug": "prompt-injection-and-taint-isolation",
        "label": "Prompt injection & taint isolation",
        "title": "Indirect Prompt Injection & Taint Isolation for AI Agents",
        "meta_title": "Prompt Injection & Taint Isolation for AI Agents",
        "description": "Defend agents reading untrusted feeds and MCP outputs with quarantined schema parsers, session taint downgrades, host allowlists, and secret redaction.",
        "deck": "System-prompt warnings fail against indirect prompt injection. Separate untrusted parsing from privileged tools, track taint, and fail closed at dispatch.",
        "category": "Security boundaries",
        "diagram": "taint",
        "example": "06-prompt-injection-taint",
        "summary": "Quarantine untrusted text into closed schemas, downgrade tainted sessions, and enforce allowlists.",
    },
    {
        "slug": "context-compaction",
        "label": "Context compaction",
        "title": "Progressive Context Compaction Without Dropping Constraints",
        "description": "Compact long agent histories without breaking prompt caches, turn alternation, or hard rules. Compares OpenHands, Pi, and Aider with an offline Python fixture.",
        "deck": "Keep hard rules outside the history being summarized. Preserve prompt-cache prefixes, enforce API turn invariants, and carry pending approvals forward.",
        "category": "Context engineering",
        "diagram": "compaction",
        "example": "02-context-compaction",
        "summary": "Shrink working history while protecting prompt caches, API invariants, and hard constraints.",
    },
    {
        "slug": "persistent-instructions",
        "label": "Persistent instructions",
        "title": "Persistent Instruction Files (AGENTS.md / CLAUDE.md) & Scoped Context",
        "meta_title": "Persistent Instruction Files (AGENTS.md / CLAUDE.md)",
        "description": "Design root and directory-scoped instruction files without bloating the prompt budget. Compare rule precedence with Aider RepoMap and offline Python fixtures.",
        "deck": "Load durable repository rules from disk, scope directory conventions to the active task, and keep permission authority inside the dispatcher.",
        "category": "Instruction architecture",
        "diagram": "instructions",
        "example": "02-context-compaction",
        "summary": "Keep root rules short, load directory scopes on demand, and make rule precedence inspectable.",
    },
    {
        "slug": "explore-plan-act",
        "label": "Explore, plan, act",
        "title": "Explore-Plan-Act & Human-in-the-Loop Approval Gates",
        "description": "Build pre-execution approval hooks that expose raw tool arguments, prevent stale-state TOCTOU execution, and bind one-use grants to exact call hashes.",
        "deck": "Separate read-only inspection from state mutation. Show reviewers the exact raw arguments and recheck state before executing after a pause.",
        "category": "Human oversight",
        "diagram": "approval",
        "example": "03-hitl-approval-gate",
        "summary": "Pause risky calls for human review of exact raw arguments and guard against stale state.",
    },
    {
        "slug": "subagent-isolation",
        "label": "Subagent isolation",
        "title": "Context-Isolated Subagents & Fork-Join Execution",
        "description": "Give child agents a clean task context, a narrow tool registry, and typed outputs. Includes context-pollution math, sandbox trade-offs, and Python fixtures.",
        "deck": "Give each worker only the facts and tools needed for one subtask. Join small typed results into the parent instead of passing the entire scratchpad.",
        "category": "Delegation boundaries",
        "diagram": "isolation",
        "example": "04-subagent-isolation",
        "summary": "Fork clean task contexts, restrict child tool surfaces, and join validated typed results.",
    },
    {
        "slug": "evals-and-replay",
        "label": "Evals & replay",
        "title": "Shadow-Mode Evals, Trajectory Traces & Deterministic Replay",
        "description": "Test agent policy with ordered trajectory assertions, golden-trace diffs, HTTP 429 fault injection, and shadow-mode dry runs before live execution.",
        "deck": "A correct final answer can hide an unapproved write or a broken retry. Record every tool call, inject faults, and reject trajectory drift in CI.",
        "category": "Verification",
        "diagram": "replay",
        "example": "05-eval-replay",
        "summary": "Assert execution order, diff golden traces, inject API faults, and run shadow dry runs.",
    },
]

PAGES = [
    {
        "path": "/",
        "title": "Harness Patterns: Production Patterns for Reliable AI Agents",
        "description": "Foundations, seven production AI agent harness patterns, custom harness blueprints, code-backed OSS teardowns, and runnable offline Python by Christian Smorra.",
    }
]
PAGES += [{**f, "path": "/foundations/" + f["slug"], "article": True} for f in FOUNDATIONS]
PAGES += [{**p, "path": "/patterns/" + p["slug"], "article": True} for p in PATTERNS]
PAGES += [
    {
        "path": "/teardown/open-source-agent-harnesses",
        "label": "OSS harness teardown",
        "title": "Inside Real AI Agent Harnesses: OpenClaw, Pi, OpenHands, Cline & Aider",
        "meta_title": "AI Agent Harness Teardown: Pi, OpenClaw, Cline, Aider, OpenHands",
        "description": "Line-numbered source-code teardown of OpenClaw, Pi, OpenHands SDK, Cline, and Aider across loops, repetition guards, compaction, permissions, and sandboxes.",
        "deck": "On 8 December 2026 I audited the main branches of five open-source coding harnesses. Below are the exact files, line numbers, and design choices that matter.",
        "category": "Primary-source teardown",
        "article": True,
    },
    {
        "path": "/teardown/security-harnesses-vercel-deepsec-vs-mythos",
        "label": "Security harnesses teardown",
        "title": "Security Harnesses Compared: Vercel deepsec vs. Anthropic Mythos",
        "meta_title": "Security Harnesses: Vercel deepsec vs. Anthropic Mythos",
        "description": "Architectural teardown comparing Vercel deepsec and Anthropic's defending-code-reference-harness for Mythos: sandboxes, PoC verification, and canary evals.",
        "deck": "Frontier models still drown security teams in false positives when run raw. Both Vercel and Anthropic built multi-stage, sandboxed verification harnesses.",
        "category": "Security harness case study",
        "diagram": "security",
        "article": True,
    },
    {
        "path": "/guides/building-a-custom-agent-harness",
        "label": "Building a custom harness",
        "title": "Building a Custom AI Agent Harness from Scratch: Blueprints & Code",
        "meta_title": "Building a Custom AI Agent Harness from Scratch",
        "description": "Why build a custom harness, four production blueprints (trading, DB/DevOps, sovereign EU models, CI security), and a unified offline Python harness with replay.",
        "deck": "General coding agents and orchestration frameworks do not enforce domain invariants. Here are four production blueprints and one complete custom harness.",
        "category": "Hands-on engineering guide",
        "diagram": "custom",
        "example": "07-custom-harness-end-to-end",
        "article": True,
    },
    {
        "path": "/guides/when-to-hire-an-agentic-engineer",
        "label": "Hiring guide",
        "title": "When to Hire an Independent AI Harness & Agentic Engineer",
        "description": "Production hiring guide for European teams: screening questions on guardrails and prompt injection, deliverables, and a GDPR and EU AI Act review checklist.",
        "deck": "How to screen for engineers who build verifiable execution boundaries instead of fragile prompt chains, plus an engineering checklist for European reviews.",
        "category": "Hiring & compliance",
        "article": True,
    },
    {
        "path": "/hire",
        "label": "Work with Christian",
        "title": "Hire Christian Smorra: Independent AI Harness Engineer (Berlin)",
        "meta_title": "Hire Christian Smorra: AI Harness & Agentic Engineer (Berlin)",
        "description": "Work with Christian Smorra (@smowden), an independent AI harness and agentic engineer in Berlin. Two-week guardrail sprints and 30-day reliability retainers.",
        "deck": "Two-week custom harness hardening sprints and 30-day reliability retainers for European and remote engineering teams putting AI agents into production.",
        "category": "Independent engineering",
    },
    {
        "path": "/about",
        "label": "About Christian",
        "title": "About Christian Smorra (@smowden)",
        "meta_title": "About Christian Smorra (@smowden) | Harness Patterns",
        "description": "Christian Smorra (@smowden) is a Berlin-based independent AI harness and agentic systems engineer and creator of Harness Patterns.",
        "deck": "Independent software and agentic systems engineer in Berlin, focused on deterministic execution boundaries, evaluation harnesses, and high-stakes agents.",
        "category": "Author profile",
    },
]

SNAPSHOTS = [
    {
        "name": "OpenClaw",
        "repo": "openclaw/openclaw",
        "sha": "47253f6caa4f",
        "stars": 395851,
        "language": "TypeScript",
        "note": "3-stage streaming repetition guard and cancellation-safe mid-loop steering.",
    },
    {
        "name": "Pi",
        "repo": "earendil-works/pi",
        "sha": "e6282244219b",
        "stars": 126198,
        "language": "TypeScript",
        "note": "Minimal core loop with extension hooks for separate-model compaction and stdin-secret sandboxes.",
    },
    {
        "name": "OpenHands",
        "repo": "OpenHands/OpenHands",
        "sha": "93226e733797",
        "stars": 95140,
        "language": "TypeScript + Python",
        "note": "Application and cloud sandbox API; core harness logic lives in software-agent-sdk.",
    },
    {
        "name": "OpenHands SDK",
        "repo": "OpenHands/software-agent-sdk",
        "sha": "2ed224d57f36",
        "stars": 1470,
        "language": "Python",
        "note": "System-prompt-preserving condenser, fail-closed ConfirmRisky policy, and shell AST analyzers.",
    },
    {
        "name": "Cline",
        "repo": "cline/cline",
        "sha": "1abc0b82a45a",
        "stars": 72117,
        "language": "TypeScript",
        "note": "IDE and CLI runtimes with ACP rawInput permission prompts and fail-closed cancellation.",
    },
    {
        "name": "Aider",
        "repo": "Aider-AI/aider",
        "sha": "5dc9490bb35f",
        "stars": 50401,
        "language": "Python",
        "note": "Recursive head/tail ChatSummary with assistant-turn invariant and tree-sitter RepoMap.",
    },
]

SECURITY_SNAPSHOTS = [
    {
        "name": "Vercel deepsec",
        "repo": "vercel-labs/deepsec",
        "sha": "631c499e3a5e",
        "stars": 8698,
        "language": "TypeScript",
        "note": "Five-stage scan, investigate, revalidate, enrich, and export pipeline across 1,000+ Vercel Sandboxes.",
    },
    {
        "name": "Anthropic Defending Code Reference Harness",
        "repo": "anthropics/defending-code-reference-harness",
        "sha": "d3bea6b5793b",
        "stars": 8034,
        "language": "Python",
        "note": "Threat-model-first skill pipeline with container PoC execution, canary triage fixtures, and checkpoints.",
    },
]


def source(repo_index, path, tree=False, lines=None):
    row = SNAPSHOTS[repo_index]
    suffix = f"#{lines}" if lines else ""
    return f"https://github.com/{row['repo']}/{'tree' if tree else 'blob'}/{row['sha']}/{path}{suffix}"


def sec_source(repo_index, path="", tree=False):
    row = SECURITY_SNAPSHOTS[repo_index]
    if not path:
        return f"https://github.com/{row['repo']}/tree/{row['sha']}"
    return f"https://github.com/{row['repo']}/{'tree' if tree else 'blob'}/{row['sha']}/{path}"


MATRIX = [
    ("Loop & steering", [
        [("Core loop", "packages/agent-core/src/agent-loop.ts"), ("Steering", "packages/agent-core/src/agent-loop-steering.ts"), ("Tool execution", "packages/agent-core/src/agent-loop-tool-execution.ts"), ("Architecture", "docs/concepts/agent-loop.md")],
        [("Core loop", "packages/agent/src/agent-loop.ts"), ("Session runtime", "packages/coding-agent/src/core/agent-session-runtime.ts")],
        [("Agent module", "openhands-sdk/openhands/sdk/agent", True), ("Conversation module", "openhands-sdk/openhands/sdk/conversation", True)],
        [("Controller", "apps/vscode/src/core/controller", True)],
        [("Base coder", "aider/coders/base_coder.py"), ("Architect coder", "aider/coders/architect_coder.py")],
    ]),
    ("Compaction & context", [
        [("Compaction", "docs/concepts/compaction.md"), ("Session pruning", "docs/concepts/session-pruning.md"), ("Context engine", "docs/concepts/context-engine.md")],
        [("Compaction", "packages/coding-agent/docs/compaction.md"), ("Custom compaction", "packages/coding-agent/examples/extensions/custom-compaction.ts"), ("Trigger hook", "packages/coding-agent/examples/extensions/trigger-compact.ts")],
        [("Base condenser", "openhands-sdk/openhands/sdk/context/condenser/base.py"), ("Summarizing condenser", "openhands-sdk/openhands/sdk/context/condenser/llm_summarizing_condenser.py")],
        [("CLI compaction", "apps/cli/src/runtime/interactive/compaction.ts"), ("SDK coordinator", "apps/vscode/src/sdk/sdk-compaction-coordinator.ts")],
        [("History", "aider/history.py"), ("Repository map", "aider/repomap.py")],
    ]),
    ("Permissions & hooks", [
        [("Repetition guard", "packages/agent-core/src/repetition-guard.ts"), ("Assistant repetition guard", "packages/agent-core/src/assistant-repetition-guard.ts"), ("Internal hooks", "packages/agent-core/src/internal-hooks.ts"), ("Model failover", "docs/concepts/model-failover.md")],
        [("Plugin hooks", "apps/p2/docs/plugin-hooks.md"), ("Sandbox host", "apps/p2/plugins/envs/sandbox-host.ts")],
        [("Security", "openhands-sdk/openhands/sdk/security", True), ("Confirmation policy", "openhands-sdk/openhands/sdk/security/confirmation_policy.py"), ("Hooks", "openhands-sdk/openhands/sdk/hooks", True), ("Critic", "openhands-sdk/openhands/sdk/critic", True)],
        [("ACP permissions", "apps/cli/src/acp/permissions.ts"), ("Hook commands", "apps/cli/src/commands/hook.ts"), ("Core hooks", "apps/vscode/src/core/hooks", True)],
        [("Shell execution", "aider/run_cmd.py"), ("Linter", "aider/linter.py")],
    ]),
    ("Instructions & isolation", [
        [("Scoped instructions", ".agents/skills/AGENTS.md"), ("Delegation", "docs/concepts/delegate-architecture.md"), ("Managed worktrees", "docs/concepts/managed-worktrees.md")],
        [("AGENTS.md", "AGENTS.md"), ("Claude rules extension", "packages/coding-agent/examples/extensions/claude-rules.ts")],
        [("Subagent module", "openhands-sdk/openhands/sdk/subagent", True)],
        [("AGENTS.md", "AGENTS.md"), ("Debug harness rules", ".clinerules/debug-harness.md"), ("Hook instructions", ".clinerules/hooks/README.md")],
        [("Architect/editor split", "aider/coders/architect_coder.py")],
    ]),
]
