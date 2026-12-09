"""Accessible inline SVG. No external fonts, graphics requests, or runtime JS."""
from html import escape


def svg(name, title, body, height=260):
    return (f'<svg class="architecture" viewBox="0 0 760 {height}" role="img" '
            f'aria-labelledby="{name}-title {name}-desc" xmlns="http://www.w3.org/2000/svg">'
            f'<title id="{name}-title">{escape(title)}</title>'
            f'<desc id="{name}-desc">{escape(DESCRIPTIONS.get(name, title))}</desc>'
            '<defs><pattern id="grid-'+name+'" width="20" height="20" patternUnits="userSpaceOnUse">'
            '<circle cx="1" cy="1" r=".65" fill="currentColor" opacity=".15"/></pattern></defs>'
            f'<rect width="760" height="{height}" fill="url(#grid-{name})"/>{body}</svg>')


def box(x, y, w, text, sub="", accent=False, h=62):
    cls = "node accent" if accent else "node"
    return (f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/>'
            f'<text class="node-title" x="{x+w/2}" y="{y+26}" text-anchor="middle">{escape(text)}</text>'
            f'<text class="node-sub" x="{x+w/2}" y="{y+45}" text-anchor="middle">{escape(sub)}</text>')


def line(x1, y1, x2, y2, dashed=False):
    return f'<path class="wire" d="M{x1} {y1} L{x2} {y2}"'+(' stroke-dasharray="5 5"' if dashed else '')+'/>'


DESCRIPTIONS = {
    "agent": "A model proposes an action. The surrounding harness assembles context, checks permissions and budgets, dispatches tools, records traces, and returns observations to the model.",
    "loop": "Static cached prefix and append-only message history enter the LLM. Tool calls route through the dispatcher, steering queue, and stopping invariants before returning observations.",
    "breaker": "Model proposal passes through call and spend limits, then an idempotency check before execution. A rejected proposal halts before the tool API.",
    "taint": "Untrusted feeds pass through a tool-less quarantined parser into a closed schema. Session taint marks privileged tools for allowlist checks, secret filtering, and human approval.",
    "compaction": "Trusted constraints are kept separately from historical observations. Structured compaction copies constraints, recent decisions, and pending work into the next context.",
    "instructions": "Session policy contains root AGENTS.md rules. The task adds only the applicable directory rules before assembling model context.",
    "approval": "Explore, plan, and propose lead to a pre-execution hook. Risky actions wait for a reviewer. Exact approval permits execution; denial returns to planning.",
    "isolation": "Parent task forks two child contexts with read-only tools. Typed child results join in the parent; privileged tools remain outside the children.",
    "replay": "Mock shadow run records calls and results. Policy assertions check the trajectory. Replay checks every call against the recording before returning stored results.",
    "custom": "Unified custom harness pipeline connecting quarantined input parsing, taint tracking, spend and call limits, human approval gates, JSONL trace logging, and offline replay.",
    "security": "Side-by-side security pipelines: Vercel deepsec runs Scan, Investigate, Revalidate, Enrich, and Export across parallel sandboxes; Anthropic's reference harness runs Threat Model, Hunt, Triage, Verify PoC, and Patch with canary checks.",
}


def diagram(name):
    if name == "agent":
        body = '<rect class="harness-boundary" x="28" y="60" width="704" height="296" rx="8"/>'
        body += '<text class="diagram-label" x="52" y="91">HARNESS</text>'
        body += box(273, 119, 214, "Model", "proposes the next action", True, 76)
        body += box(52, 124, 180, "Context", "rules + working state")
        body += box(528, 124, 180, "Policy", "limits + taint + HITL")
        body += line(232, 155, 273, 155) + line(487, 155, 528, 155)
        body += box(52, 258, 180, "Traces & evals", "record the trajectory")
        body += box(273, 258, 214, "Observations", "tool results + feedback")
        body += box(528, 258, 180, "Tools", "execute allowed calls")
        body += line(618, 186, 618, 258) + line(528, 289, 487, 289)
        body += line(273, 289, 232, 289) + line(380, 258, 380, 195, True)
        body += '<text class="equation" x="380" y="32" text-anchor="middle">Agent = Model + Harness</text>'
        return svg(name, "Agent = Model + Harness", body, 382)
    if name == "loop":
        body = box(24, 34, 168, "Cached prefix", "system + tool defs", True)
        body += box(228, 34, 154, "LLM call", "stream + stop reason")
        body += box(418, 34, 160, "Dispatcher", "policy + limits + HITL", True)
        body += box(614, 34, 122, "Tools", "run calls")
        body += line(192, 65, 228, 65) + line(382, 65, 418, 65) + line(578, 65, 614, 65)
        body += box(24, 160, 168, "Stop / compact", "budget or token cap")
        body += box(228, 160, 154, "Steering queue", "operator interrupts")
        body += box(418, 160, 318, "Append-only message log", "tool_result + trace event")
        body += line(675, 96, 675, 160) + line(418, 191, 382, 191) + line(228, 191, 192, 191) + line(108, 160, 108, 96, True)
    elif name == "breaker":
        body = box(24, 58, 158, "Proposal", "tool call + args") + box(222, 58, 145, "Budget", "calls + spend", True)
        body += box(407, 58, 145, "Intent key", "deduplicate") + box(592, 58, 144, "Execute", "tool API")
        body += line(182, 89, 222, 89) + line(367, 89, 407, 89) + line(552, 89, 592, 89)
        body += box(222, 170, 330, "Halt before side effect", "limit exceeded or conflicting intent") + line(294, 120, 294, 170, True)
    elif name == "taint":
        body = box(24, 34, 160, "Untrusted feed", "web / news / MCP")
        body += box(216, 34, 164, "Quarantined parse", "tool-less schema", True)
        body += box(412, 34, 156, "Tainted planner", "read-only default")
        body += box(600, 34, 136, "Allowlist", "hosts + secrets", True)
        body += line(184, 65, 216, 65) + line(380, 65, 412, 65) + line(568, 65, 600, 65)
        body += box(216, 160, 352, "Human review on exact rawInput", "required before any privileged write or egress", True)
        body += line(490, 96, 490, 160, True) + line(568, 191, 668, 191) + line(668, 191, 668, 96)
    elif name == "compaction":
        body = box(24, 34, 210, "Trusted constraints", "verbatim, never summarized", True)
        body += box(24, 150, 210, "History", "observations + decisions")
        body += box(282, 150, 196, "Compact", "bound recent history") + box(526, 82, 210, "Next context", "rules + state + pending", True, 92)
        body += line(234, 65, 631, 65) + line(631, 65, 631, 82)
        body += line(234, 181, 282, 181) + line(478, 181, 506, 181) + line(506, 181, 526, 128)
    elif name == "instructions":
        body = box(24, 68, 160, "Session policy", "trusted permissions") + box(218, 68, 160, "Root rules", "AGENTS.md", True)
        body += box(412, 68, 160, "Task scope", "site/AGENTS.md") + box(606, 68, 130, "Context", "applicable rules")
        for x in [184, 378, 572]:
            body += line(x, 99, x+34, 99)
        body += '<text class="node-sub" x="380" y="202" text-anchor="middle">Resolve conflicts explicitly. Never grant permissions from repository text.</text>'
    elif name == "approval":
        body = box(24, 34, 130, "Explore", "read-only tools") + box(188, 34, 130, "Plan", "propose action")
        body += box(352, 34, 160, "Pre-tool hook", "classify risk", True) + box(568, 34, 168, "Act", "execute once")
        body += line(154, 65, 188, 65) + line(318, 65, 352, 65) + line(512, 65, 568, 65)
        body += box(352, 161, 210, "Wait for reviewer", "approve exact fingerprint", True)
        body += line(432, 96, 432, 161, True) + line(562, 192, 652, 192) + line(652, 192, 652, 96)
        body += '<text class="node-sub" x="532" y="53">safe</text>'
    elif name == "isolation":
        body = box(24, 88, 160, "Parent", "split tasks") + box(278, 26, 200, "Child A", "task A + read_status", True)
        body += box(278, 156, 200, "Child B", "task B + read_status", True) + box(570, 88, 166, "Join", "typed results")
        body += line(184, 119, 230, 119) + line(230, 57, 230, 187) + line(230, 57, 278, 57) + line(230, 187, 278, 187)
        body += line(478, 57, 524, 57) + line(478, 187, 524, 187) + line(524, 57, 524, 187) + line(524, 119, 570, 119)
    elif name == "custom":
        body = box(24, 34, 154, "1. Input", "quarantine + taint", True)
        body += box(210, 34, 154, "2. Limits", "spend + call cap")
        body += box(396, 34, 154, "3. Review", "exact HITL hash", True)
        body += box(582, 34, 154, "4. Execute", "idempotent API")
        body += line(178, 65, 210, 65) + line(364, 65, 396, 65) + line(550, 65, 582, 65)
        body += box(140, 160, 224, "5. JSONL audit log", "policy + args + verdict")
        body += box(404, 160, 224, "6. Offline replay", "reject drift in CI", True)
        body += line(659, 96, 659, 130) + line(659, 130, 252, 130) + line(252, 130, 252, 160) + line(364, 191, 404, 191)
    elif name == "security":
        body = '<text class="diagram-label" x="24" y="28">VERCEL DEEPSEC (1,000+ SANDBOXES)</text>'
        body += box(24, 42, 128, "Scan", "surface regex") + box(172, 42, 134, "Investigate", "data flow")
        body += box(326, 42, 138, "Revalidate", "FP filter pass", True) + box(484, 42, 116, "Enrich", "git owners")
        body += box(620, 42, 116, "Export", "PR / ticket")
        for x in [152, 306, 464, 600]:
            body += line(x, 73, x + 20, 73)
        body += '<text class="diagram-label" x="24" y="148">ANTHROPIC DEFENDING CODE (MYTHOS REFERENCE HARNESS)</text>'
        body += box(24, 162, 140, "Threat model", "human guided", True) + box(184, 162, 114, "Hunt", "vuln-scan")
        body += box(318, 162, 124, "Triage", "canary evals") + box(462, 162, 140, "Verify PoC", "sandboxed", True)
        body += box(622, 162, 114, "Patch", "checkpointed")
        for x in [164, 298, 442, 602]:
            body += line(x, 193, x + 20, 193)
        return svg(name, DESCRIPTIONS[name], body, 252)
    else:
        body = box(24, 62, 160, "Shadow run", "fixture tools only") + box(218, 62, 160, "Recording", "calls + results", True)
        body += box(412, 62, 146, "Assertions", "ordered policy") + box(592, 62, 144, "Replay", "reject drift", True)
        for x in [184, 378, 558]:
            body += line(x, 93, x+34, 93)
        body += '<text class="node-sub" x="380" y="198" text-anchor="middle">The final answer can match while the execution policy fails.</text>'
    return svg(name, DESCRIPTIONS[name], body)


def growth_chart(points):
    max_value = max(p["full_units"] for p in points)
    body = '<text class="diagram-label" x="58" y="28">CONTEXT SIZE · TOY TOKEN UNITS</text>'
    for value in [0, max_value//2, max_value]:
        y = 218 - 155 * value / max_value
        body += line(58, y, 716, y, True)
        body += f'<text class="chart-tick" x="46" y="{y+5}" text-anchor="end">{value}</text>'
    for key, cls in [("full_units", "full-line"), ("compacted_units", "compact-line")]:
        coords = " ".join(f"{58 + i*658/(len(points)-1):.2f},{218 - p[key]*155/max_value:.2f}" for i, p in enumerate(points))
        body += f'<polyline class="{cls}" points="{coords}" fill="none"/>'
    body += '<text class="chart-tick" x="58" y="244">Turn 1</text><text class="chart-tick" x="716" y="244" text-anchor="end">Turn 12</text>'
    return svg("growth", "Measured context growth over twelve mock turns: full history versus structured compaction", body, 264)
