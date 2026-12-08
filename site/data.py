"""Editorial metadata. Source snapshots are deliberately pinned, never refreshed at build time."""
ORIGIN = "https://harnesspatterns.com"
REPO = "https://github.com/smowden/harness-patterns"
DATE = "2026-12-08"
AUTHOR_ID = ORIGIN + "/#christian-smorra"

PATTERNS = [
    {"slug": "circuit-breakers-and-guardrails", "label": "Circuit breakers & guardrails",
     "title": "Circuit Breakers & Deterministic Guardrails for AI Agents",
     "description": "Stop runaway agent tool calls with spend caps, call budgets, and idempotency keys. Run an offline Python example and inspect its reproduced trace.",
     "deck": "Put limits in the execution path. A model can propose another order; the harness decides whether that call may run.",
     "category": "Execution control", "diagram": "breaker", "example": "01-circuit-breaker",
     "summary": "Bound tool calls and capital before dispatch. Deduplicate retries by business intent."},
    {"slug": "context-compaction", "label": "Context compaction",
     "title": "Progressive Context Compaction Without Dropping Constraints",
     "description": "Compare naive truncation with structured context compaction. Reproduce constraint retention and context growth with a deterministic offline Python fixture.",
     "deck": "Keep hard rules outside the history being summarized. Compact observations and decisions while carrying constraints and pending approvals forward.",
     "category": "Context engineering", "diagram": "compaction", "example": "02-context-compaction",
     "summary": "Shrink working history while preserving constraints, decisions, and pending approvals."},
    {"slug": "persistent-instructions", "label": "Persistent instructions",
     "title": "Persistent Instruction Files (AGENTS.md / CLAUDE.md) & Scoped Context",
     "meta_title": "Persistent Instruction Files (AGENTS.md / CLAUDE.md)",
     "description": "Design persistent agent instructions with root and directory scopes. Compare measured context overhead and make rule precedence explicit in the harness.",
     "deck": "Load stable project rules from disk, then add only the instructions that apply to the current task. Make precedence visible to the person debugging the run.",
     "category": "Instruction architecture", "diagram": "instructions", "example": "02-context-compaction",
     "summary": "Keep project rules durable and load directory instructions where the task needs them."},
    {"slug": "explore-plan-act", "label": "Explore, plan, act",
     "title": "Explore-Plan-Act & Human-in-the-Loop Approval Gates",
     "description": "Build a pre-execution approval hook that pauses destructive and high-value tool calls, binds approval to exact arguments, and runs offline in Python.",
     "deck": "Separate inspection from execution. Pause risky proposals before the tool runs, and bind a reviewer's approval to the exact action being requested.",
     "category": "Human oversight", "diagram": "approval", "example": "03-hitl-approval-gate",
     "summary": "Pause destructive or high-value calls for a human review of the exact arguments."},
    {"slug": "subagent-isolation", "label": "Subagent isolation",
     "title": "Context-Isolated Subagents & Fork-Join Execution",
     "description": "Give child agents a clean task context, a restricted tool registry, and typed results. Reproduce a four-fixture isolation comparison in offline Python.",
     "deck": "Give each worker the facts and tools needed for one task. Join small, validated results into the parent run instead of sharing the parent's entire scratchpad.",
     "category": "Delegation boundaries", "diagram": "isolation", "example": "04-subagent-isolation",
     "summary": "Fork a small task context, restrict tool access, and join typed results."},
    {"slug": "evals-and-replay", "label": "Evals & replay",
     "title": "Shadow-Mode Evals, Trajectory Traces & Deterministic Replay",
     "description": "Evaluate ordered agent trajectories and replay recorded mock tool calls to catch changed arguments, missing calls, and drift before live deployment.",
     "deck": "Check the path an agent took. Record tool inputs and outputs, assert policy on the trajectory, and reject drift when replaying the recording.",
     "category": "Verification", "diagram": "replay", "example": "05-eval-replay",
     "summary": "Assert execution order and policy. Replay recorded tool I/O to expose regressions."},
]

PAGES = [{"path": "/", "title": "Harness Patterns — Production Patterns for Reliable AI Agents",
          "description": "Six production AI agent harness patterns with offline Python, reproduced traces, and pinned source-code teardowns by Christian Smorra (@smowden), Berlin."}]
PAGES += [{**p, "path": "/patterns/" + p["slug"], "article": True} for p in PATTERNS]
PAGES += [
    {"path": "/teardown/open-source-agent-harnesses", "label": "Source-code teardown",
     "title": "Inside Real AI Agent Harnesses: Pi, OpenClaw, Cline, Aider & OpenHands",
     "meta_title": "AI Agent Harness Teardown: Pi, OpenClaw, Cline, Aider, OpenHands",
     "description": "Source-code teardown of five open-source AI agent harnesses across loops, compaction, permissions, rules, and isolation, pinned to December 2026.", "article": True},
    {"path": "/guides/when-to-hire-an-agentic-engineer", "label": "Hiring guide",
     "title": "When to Hire an Independent AI Harness & Agentic Engineer",
     "description": "Production hiring guide for European teams: screening questions, deliverables, failure tests, and a GDPR and EU AI Act engineering review checklist.", "article": True},
    {"path": "/hire", "label": "Work with Christian",
     "title": "Hire Christian Smorra — Independent AI Harness & Agentic Engineer, Berlin",
     "meta_title": "Hire Christian Smorra — AI Harness & Agentic Engineer (Berlin)",
     "description": "Work with Christian Smorra (@smowden), an independent AI harness and agentic engineer in Berlin. Two-week guardrail sprints and 30-day retainers."},
    {"path": "/about", "label": "About Christian",
     "title": "About Christian Smorra (@smowden)",
     "meta_title": "About Christian Smorra (@smowden) | Harness Patterns",
     "description": "Christian Smorra (@smowden) is an independent AI harness and agentic engineer in Berlin, Germany, and creator of Harness Patterns."},
]

# Each row is an explicit path expansion of the supplied research, without invented line anchors.
SNAPSHOTS = [
    {"name": "OpenClaw", "repo": "openclaw/openclaw", "sha": "47253f6caa4f", "stars": 395851,
     "language": "TypeScript", "note": "Agent-core harness modules, repetition guards, and mid-loop steering."},
    {"name": "Pi", "repo": "earendil-works/pi", "sha": "e6282244219b", "stars": 126198,
     "language": "TypeScript", "note": "Migrated from badlogic/pi-mono; core loop with extension points."},
    {"name": "OpenHands", "repo": "OpenHands/OpenHands", "sha": "93226e733797", "stars": 95140,
     "language": "TypeScript + Python", "note": "Application and cloud sandbox API; runtime split into the SDK."},
    {"name": "OpenHands SDK", "repo": "OpenHands/software-agent-sdk", "sha": "2ed224d57f36", "stars": 1470,
     "language": "Python", "note": "Runtime modules for condenser, security, hooks, critic, and subagents."},
    {"name": "Cline", "repo": "cline/cline", "sha": "1abc0b82a45a", "stars": 72117,
     "language": "TypeScript", "note": "IDE and CLI runtimes, ACP permissions, hooks, SDK compaction."},
    {"name": "Aider", "repo": "Aider-AI/aider", "sha": "5dc9490bb35f", "stars": 50401,
     "language": "Python", "note": "Specialized coders, repository mapping, and history summarization."},
]


def source(repo_index, path, tree=False):
    row = SNAPSHOTS[repo_index]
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
        [("Security", "openhands-sdk/openhands/sdk/security", True), ("Hooks", "openhands-sdk/openhands/sdk/hooks", True), ("Critic", "openhands-sdk/openhands/sdk/critic", True)],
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
