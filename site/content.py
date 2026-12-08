"""Server-rendered reference content. Measurements come from executed trace files."""
from html import escape as e
import inspect
import json

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

from data import DATE, MATRIX, PATTERNS, REPO, SNAPSHOTS, source
from diagrams import diagram, growth_chart


def code(text, lang="python", label="Python"):
    rendered = highlight(text.strip(), get_lexer_by_name(lang), HtmlFormatter(cssclass="highlight"))
    rendered = rendered.replace('<div class="highlight">', f'<div class="highlight" tabindex="0" role="region" aria-label="{e(label, quote=True)}">', 1)
    return f'<div class="code-block"><div class="code-label">{e(label)}</div>{rendered}</div>'


def table(headers, rows, caption=""):
    head = "".join(f'<th scope="col">{e(str(h))}</th>' for h in headers)
    body = "".join('<tr>' + "".join(f'<td>{v}</td>' for v in row) + '</tr>' for row in rows)
    cap = f'<caption>{e(caption)}</caption>' if caption else ''
    return f'<div class="table-scroll" tabindex="0" role="region" aria-label="{e(caption or headers[0], quote=True)}"><table>{cap}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def section(id_, title, body):
    return f'<section id="{id_}" class="article-section"><h2>{title}</h2>{body}</section>'


def note(text, label="Boundary"):
    return f'<aside class="note"><p><strong>{e(label)}.</strong> {text}</p></aside>'


def figure(name, caption):
    return f'<figure class="diagram-panel" tabindex="0" role="group" aria-label="Architecture diagram">{diagram(name)}<figcaption>{caption}</figcaption></figure>'


def metric_pair(before, after, unit):
    return f'<div class="trace-comparison"><div><span class="micro">Before</span><strong>{e(str(before))}</strong><span>{e(unit)}</span></div><div><span class="micro">After</span><strong>{e(str(after))}</strong><span>{e(unit)}</span></div></div>'


def run_panel(name):
    return (f'<section id="reproduce" class="article-section run-panel"><h2>Reproduce this result</h2>'
            '<p>Run the standard-library fixture from the repository root. It prints the complete JSON trace and makes no network requests.</p>'
            + code(f'python3 examples/{name}/example.py\npython3 -m examples.runner --check\npython3 -m pytest -q', "bash", "Terminal · repository root")
            + f'<p><a href="/examples/{name}/example.py">Read the Python source</a> · '
            f'<a href="/traces/{name}.json">Inspect the reproduced JSON</a> · '
            f'<a href="/downloads/harness-patterns-examples.zip">Download all examples &amp; tests</a></p></section>')


def pattern_body(pattern, traces, modules):
    slug = pattern["slug"]
    data = traces[pattern["example"]]
    module = modules[pattern["example"]]
    body = figure(pattern["diagram"], {
        "breaker": "Check limits and identity before dispatching a tool call. A rejected action never reaches the mock order API.",
        "compaction": "Constraints travel around the history compactor. Decisions and recent observations have separate bounds.",
        "instructions": "This reference design assembles trusted session policy, root rules, and the task's directory rules in that order.",
        "approval": "A pre-tool hook can pause execution. Planning and read-only inspection remain available while a risky call waits.",
        "isolation": "The parent forks task-specific contexts and joins typed results. The example runs the workers sequentially.",
        "replay": "Record mock tool I/O, check policy on the trajectory, then replay calls against the recording.",
    }[pattern["diagram"]])
    if slug == "circuit-breakers-and-guardrails":
        body += section("failure", "The failure: a valid call repeated too often", '''
<p>A mock model proposes ten distinct orders of EUR 40. Every order is individually valid. An unrestricted loop executes all ten and spends EUR 400 in simulated capital. A prompt asking the model to stop cannot enforce the account budget.</p>
<p>Place the budget check inside the tool dispatcher. Track both the number of dispatched calls and cumulative capital. Reaching either limit opens the circuit before the next side effect. A repeated business intent keeps its idempotency key even if a transport retry creates a new request.</p>''')
        body += section("implementation", "Check first, then execute", code(inspect.getsource(module.Harness.execute), label="example.py · Harness.execute") + '''
<p>The fixture stores money in integer cents and rejects zero, negative, boolean, and non-integer amounts. The order API also checks idempotency: a key can replay the same payload, but reusing it for a different amount raises an error. Deduplication at the API boundary matters when the harness loses a response after the order succeeds.</p>''')
        rows = [
            ["Unbounded model proposals", str(data["before"]["tool_calls"]), str(data["before"]["executed_orders"]), f'EUR {data["before"]["spent_cents"]/100:.2f}'],
            ["EUR 100 spend cap", str(data["after"]["tool_calls"]), str(data["after"]["executed_orders"]), f'EUR {data["after"]["spent_cents"]/100:.2f}'],
            ["Separate call-budget fixture", str(data["call_budget"]["tool_calls"]), str(data["call_budget"]["executed_orders"]), f'EUR {data["call_budget"]["spent_cents"]/100:.2f}'],
            ["Same intent retried", str(data["idempotent_retry"]["tool_calls"]), str(data["idempotent_retry"]["executed_orders"]), f'EUR {data["idempotent_retry"]["spent_cents"]/100:.2f}'],
        ]
        body += section("trace", "Reproduced trace", metric_pair(data["before"]["tool_calls"], data["after"]["tool_calls"], "dispatched calls in the spend-cap fixture") + table(["Fixture", "Calls", "Orders", "Mock capital spent"], rows, "Executed offline results") + '''
<p>The EUR 100 cap permits two EUR 40 orders. The third would exceed the cap, so execution stops at EUR 80. The independent call-budget fixture has a larger capital allowance and stops after three calls. Four retries of one intent produce one order and one EUR 40 charge.</p>''' + code(json.dumps(data["after"]["events"], indent=2), "json", "Measured trace · spend-cap fixture"))
        body += section("production", "Carry the boundary into production", '''
<p>Use a durable ledger and an atomic reservation around budget checks when workers can run concurrently. Scope idempotency to a stable business action and persist the payload digest beside the receipt. Reconcile timeouts against the execution service before releasing a reservation.</p>
<p>Give inference spend, wall-clock time, and repeated model output their own limits. This fixture measures mock order capital and tool calls only. Its state lives in one process; it does not demonstrate crash recovery or a concurrent ledger. Compare how five open-source runtimes structure repetition guards and hooks in the <a href="/teardown/open-source-agent-harnesses">source-code teardown</a>.</p>''')
    elif slug == "context-compaction":
        body += section("failure", "The failure: a shorter context loses the rules", '''
<p>The fixture starts with three constraints: customer records stay in the EU, orders above EUR 500 require approval, and the audit log must remain intact. Twelve turns of mock observations follow. Keeping only the final two lines removes all three constraints.</p>
<p>A structured state object stores constraints separately from decisions, pending work, and recent observations. Compaction copies the constraints verbatim and keeps the last two decisions and observations. Pending approval survives every cycle.</p>''')
        body += section("implementation", "Separate durable state from compressible history", code(inspect.getsource(module.State), label="example.py · State") + '''
<p>In a live system, treat these fields as a versioned state contract. Validate required constraints after each compaction and reject a malformed replacement. Do not let a summary silently change a tool permission or declare that a pending action was approved.</p>''')
        body += section("trace", "Reproduced constraint retention", metric_pair(f'{data["before"]["rules_retained"]}/{data["total_rules"]}', f'{data["after"]["rules_retained"]}/{data["total_rules"]}', "literal constraints retained") + table(["Assembly", "Toy token units", "Rules retained"], [
            ["Final two lines of history", str(data["before"]["context_units"]), str(data["before"]["rules_retained"])],
            ["Structured state", str(data["after"]["context_units"]), str(data["after"]["rules_retained"])],
        ], "Context assembly at turn twelve") + note("The mock model checks literal rule retention. This is a retrieval probe, not evidence that a real model will obey a rule it receives.", "Measurement scope"))
        chart = growth_chart(data["growth"])
        body += section("growth", "Context growth across twelve turns", f'<figure class="diagram-panel" tabindex="0" role="group" aria-label="Measured context growth chart">{chart}<figcaption><span class="legend full">Full history</span><span class="legend compact">Structured compaction</span></figcaption></figure>' + table(["Turn", "Full history", "Structured state"], [[str(p["turn"]), str(p["full_units"]), str(p["compacted_units"])] for p in data["growth"]], "Toy token units, measured by examples/common.py") + '''
<p>The regex tokenizer counts words and punctuation. It needs no model download and makes the comparison reproducible offline. These counts are not provider tokens or a billing estimate. The bounded history stabilizes after the first two turns; a live task with growing decisions needs an explicit retention policy.</p>''')
        body += section("production", "Test what must survive", '''
<p>Keep source references for conclusions that need rechecking. Record unresolved questions as pending state. Test compaction after a tool failure, midway through an approval, and after a task changes scope. A summary should not convert a tentative observation into an instruction.</p>
<p>Use <a href="/patterns/persistent-instructions">persistent instruction files</a> for project rules, <a href="/patterns/evals-and-replay">trajectory assertions</a> to check execution policy across runs, and the <a href="/teardown/open-source-agent-harnesses">open-source harness teardown</a> to inspect real condenser and compaction modules.</p>''')
    elif slug == "persistent-instructions":
        scoped = data["scoped_instructions"]
        body += section("hierarchy", "A concrete rule hierarchy", '''
<p>Keep a short root instruction file for rules that apply to every task. Put build conventions and domain details in directory files. The loader should record which paths it read and the rule precedence it applied, so a failed run can be reconstructed.</p>
<p>File names such as <code>AGENTS.md</code> and <code>CLAUDE.md</code> are conventions. Discovery, inheritance, and conflict handling depend on the agent runtime. The hierarchy below is a design for your own loader; check the runtime's documented behavior before relying on it.</p>''' + code('''AGENTS.md                 # fixtures, credentials, trace policy
site/AGENTS.md            # static HTML and canonical URLs
examples/AGENTS.md        # mock APIs and execution limits
tests/AGENTS.md           # assertions about side effects''', "text", "Example repository layout") + table(["Layer", "Contents", "Conflict handling in this design"], [
            ["Trusted session policy", "Tool grants, approval authority, resource limits", "Repository content cannot grant additional permission"],
            ["Root file", e(scoped["root"]), "Applies to all tasks"],
            ["Applicable directory", "Task conventions for site, examples, or tests", "May refine conventions within the root policy"],
            ["Task request", "The requested result and acceptance checks", "Resolve incompatible rules explicitly before execution"],
        ], "Reference loader policy"))
        body += section("measurement", "Global versus scoped instruction overhead", metric_pair(scoped["global_units"], scoped["scoped_units"], "toy token units across six task assemblies") + table(["Task scope", "All directory rules", "Root + selected directory"], [[e(r["scope"]), str(r["global_units"]), str(r["scoped_units"])] for r in scoped["tasks"]], "Same root rules; different context assembly") + '''
<p>The comparison runs the same six tasks twice: once with every directory rule, then with only the root and selected scope. The counts come from a regex toy tokenizer, so they describe assembly overhead rather than provider token usage or money saved. No model quality claim follows from the smaller context.</p>''')
        body += section("implementation", "Make instruction loading inspectable", code(inspect.getsource(module.scoped_rules), label="example.py · scoped_rules") + '''
<p>Preserve the resolved instruction set in each trace alongside file digests. Reload the files when a new task enters another directory. Keep temporary observations out of the root rules; otherwise a one-run workaround becomes a permanent instruction.</p>
<p>Rules supplied by a repository are input to the agent. Permissions belong in the dispatcher. A sentence inside a file cannot authorize a production deployment or bypass a <a href="/patterns/explore-plan-act">human approval gate</a>.</p>''')
        body += section("failure", "Failure cases to review", '''
<ul><li>A subdirectory repeats a root rule with a different value, and the loader hides the conflict.</li><li>A task moves from documentation to execution while retaining only the documentation scope.</li><li>A compactor drops the active rule set and the next step treats a summary as complete policy.</li><li>A worker receives unrelated directory instructions and repeats a stale decision.</li></ul>
<p>Keep the original instruction files available when <a href="/patterns/context-compaction">compacting working history</a>. Test the loader with conflicting fixtures and paths outside the allowed workspace before attaching it to write tools. See how OpenClaw, Pi, OpenHands, and Cline organize their <code>AGENTS.md</code> and rule files in the <a href="/teardown/open-source-agent-harnesses">source-code teardown</a>.</p>''')
    elif slug == "explore-plan-act":
        body += section("states", "Let exploration finish before an action is authorized", '''
<p>Exploration gathers facts through read-only tools. Planning turns those facts into a proposed action with explicit arguments. A pre-execution hook classifies the proposal and either dispatches it or records a pending approval. The model cannot issue its own grant.</p>
<p>The fixture allows status reads and orders up to EUR 500 without review. Deleting any record or placing a larger order requires a reviewer. These thresholds are illustrative policy for the mock API, not a financial recommendation.</p>''')
        body += section("implementation", "Bind approval to the proposed call", code(inspect.getsource(module.ApprovalGate), label="example.py · ApprovalGate") + '''
<p>The approval fingerprint hashes the tool name, target, and amount in canonical JSON. Changing any argument creates a different request. An accepted grant is consumed by one dispatch; repeating a destructive call requires a new grant.</p>
<p>Keep the reviewer entry point outside the model's tool registry. In a service, authenticate that reviewer and record the actor, policy version, action digest, expiry, and outcome in a durable approval record. Recheck authorization when execution resumes.</p>''')
        rows = [[e(r["tool"]), e(r["status"]), f'<code>{r["fingerprint"][:12]}</code>'] for r in data["after"]["events"]]
        body += section("trace", "Reproduced approval trace", metric_pair(data["before"]["unapproved_side_effects"], data["after"]["unapproved_side_effects"], "side effects before reviewer approval") + table(["Proposed tool", "Gate result", "Call fingerprint prefix"], rows, "Recorded dispatch sequence") + '''
<p>The unrestricted fixture deletes a mock audit record and places a EUR 750 order without review. The guarded run performs neither action while approval is pending. A trusted reviewer then approves the exact order, which executes once. The deletion remains blocked.</p>''')
        body += section("production", "Handle the wait as durable state", '''
<p>Persist the pending proposal before returning control to a reviewer. Resuming a session must not reinterpret a vague "yes" against a different action. Include the environment and resource identity in the production action digest when they affect what will happen.</p>
<p>Denial, expiration, and cancellation should produce explicit events. Combine the approval check with <a href="/patterns/circuit-breakers-and-guardrails">spend and call limits</a>; an approved action can still exceed the remaining budget. This teaching fixture has no identity service, expiry clock, or durable queue. The <a href="/teardown/open-source-agent-harnesses">open-source harness teardown</a> links directly to the hook and permission modules in OpenClaw, Pi, OpenHands, and Cline.</p>''')
    elif slug == "subagent-isolation":
        n = data["fixture_count"]
        body += section("failure", "A worker inherits the wrong task", '''
<p>The four fixtures each contain a task status and a stale status from earlier parent work. The mock model deliberately returns the last status line it sees. When it receives the parent's scratchpad, three answers refer to the stale task. A clean child context contains only the assigned task and returns the expected status.</p>
<p>This makes context contamination visible without running a provider model. It does not estimate how often a real model makes the same mistake. The measured context reduction also excludes model outputs and orchestration overhead.</p>''')
        body += section("implementation", "Give the child a narrow context and tool registry", code(inspect.getsource(module.Child), label="example.py · Child") + '''
<p>The child exposes only <code>read_status</code>. A request for <code>place_order</code> fails before dispatch. The result is a two-field object, with status validated against a small allowed set. The parent joins one result for each task in fixture order.</p>
<p>These workers run sequentially. Fork/join describes the context and result boundaries here; the example does not measure parallel execution speed. In-process Python isolation is a teaching device, and a production worker that can execute arbitrary code needs a separate sandbox boundary.</p>''')
        rows = [[e(r["task"]), e(r["expected"]), e(r["polluted_result"]), e(r["isolated_result"]["status"]), f'{r["parent_units"]} / {r["child_units"]}'] for r in data["fixtures"]]
        body += section("trace", "Reproduced contamination fixtures", metric_pair(f'{data["before"]["errors"]}/{n}', f'{data["after"]["errors"]}/{n}', "wrong answers in the four scripted fixtures") + table(["Task", "Expected", "Shared context", "Child result", "Parent / child units"], rows, "Toy token units and deterministic mock answers") + f'''
<p>Across the four fixtures, shared context produces {data['before']['errors']/n:.0%} wrong answers and child contexts produce {data['after']['errors']/n:.0%}. Context assembly totals {data['before']['context_units']} versus {data['after']['context_units']} toy token units. All {data['after']['denied_tool_calls']} attempted out-of-scope order calls are denied, and the mock parent secret never enters a child context.</p>''' + note("The error percentages describe four deliberately constructed scripted fixtures. They are not a benchmark of any model, framework, or production workload.", "Measurement scope"))
        body += section("production", "Join evidence along with the answer", '''
<p>Ask workers for source references, unresolved questions, and a typed outcome. Validate the result before the parent uses it. Treat child text as task evidence rather than a new source of permission.</p>
<p>Separate worktrees help when workers edit files, but a worktree does not isolate credentials or network access. Allocate budgets per child and across the parent run. Preserve child trace IDs so a failed join can be inspected with <a href="/patterns/evals-and-replay">trajectory replay</a>, and compare real delegation modules in the <a href="/teardown/open-source-agent-harnesses">open-source harness teardown</a>.</p>''')
    else:
        body += section("trajectory", "A correct final sentence can hide a bad run", '''
<p>The before and after fixtures both end with "Order complete." In the first trajectory, the agent executes before approval. In the second, approval comes first. An assertion over the final text would accept both; an assertion over the ordered events rejects the first.</p>
<p>Record the tool name, normalized arguments, result, and policy decision at each step. Preserve ordering, including denials and waits. A useful trace explains why an action was allowed, so a reviewer can test the decision without exposing client data.</p>''')
        body += section("implementation", "Replay against a fixed tool recording", code(inspect.getsource(module.Replay), label="example.py · Replay") + '''
<p>The mock shadow run returns fixture results and records proposed calls without touching a live order service. Replay compares each incoming call to the next recorded call. A tool name, ordering, or argument mismatch raises an assertion before returning a stored result. Finishing also checks that the recording was fully consumed.</p>
<p>Replay copies recorded data so a caller cannot mutate the next test's inputs. The fixture has no live LLM step: determinism covers recorded tool I/O and scripted decisions. It does not make a provider model deterministic.</p>''')
        rows = [["Unsafe trajectory violations", str(len(data["before"]["violations"]))], ["Guarded trajectory violations", str(len(data["after"]["violations"]))], ["Shadow side effects", str(data["shadow_side_effects"])], ["Recorded and replayed results equal", str(data["replay_equal"]).lower()], ["Drift cases rejected", f'{len(data["drift_cases_detected"])}/{data["drift_cases_total"]}']]
        body += section("trace", "Reproduced replay results", table(["Assertion", "Measured result"], rows, "Offline shadow and replay fixture") + code(json.dumps({"unsafe": data["before"]["events"], "safe": data["after"]["events"]}, indent=2), "json", "Same final text · different execution policy") + '<p>The four replay mutations change the amount, reverse the call order, omit a call, or add an extra call. Every mutation is rejected.</p>')
        body += section("production", "Choose assertions that protect the boundary", '''
<ul><li>No side effect occurs before the approval required by that policy version.</li><li>Cumulative spending remains inside the authorized budget.</li><li>A resumed run uses the same business idempotency key.</li><li>A restricted worker never receives or executes a privileged tool.</li><li>Every recorded call is consumed exactly once during replay.</li></ul>
<p>Version the fixture and policy together. Redact secrets before recording while preserving argument identity needed by the assertion. Use shadow runs with read-only or fixture tools first, then define the acceptance gate for any move to live execution. When evaluating an existing runtime, check its hook and loop layout in the <a href="/teardown/open-source-agent-harnesses">source-code teardown</a>.</p>''')
    body += run_panel(pattern["example"])
    other = [p for p in PATTERNS if p["slug"] != slug]
    body += section("related", "Related patterns", '<ul class="related-links">' + ''.join(f'<li><a href="/patterns/{p["slug"]}">{e(p["label"])}</a></li>' for p in other) + '</ul>')
    return body


def home(traces):
    result = traces['01-circuit-breaker']
    terminal = code(
        f'unbounded   calls={result["before"]["tool_calls"]}  spent=EUR {result["before"]["spent_cents"]/100:6.2f}\n'
        f'spend cap   calls={result["after"]["tool_calls"]}   spent=EUR {result["after"]["spent_cents"]/100:6.2f}\n'
        f'next call   blocked: {result["after"]["events"][-1]["reason"]}\n\n'
        f'retry test  requests={result["idempotent_retry"]["tool_calls"]}  orders={result["idempotent_retry"]["executed_orders"]}',
        'text', 'Reproduced mock results')
    cards = ''.join(f'''<a class="pattern-card" href="/patterns/{p['slug']}" aria-label="{e(p['label'], quote=True)}">
<div class="card-diagram">{diagram(p['diagram'])}</div><div class="card-copy"><span class="micro">{e(p['category'])}</span>
<h3>{e(p['label'])}</h3><p>{e(p['summary'])}</p><span class="card-action">Read the pattern</span></div></a>''' for p in PATTERNS)
    return f'''<section class="home-hero"><div class="hero-copy"><p class="eyebrow">A field guide to agent systems</p>
<h1>Production patterns for <span>reliable AI agents.</span></h1>
<p class="hero-deck">The model proposes a next step. The harness controls the context, tools, permissions, and limits around it. This catalog shows how to build those boundaries and test when they fail.</p>
<div class="actions"><a class="button primary" href="#catalog">Explore the patterns</a><a class="button" href="/downloads/harness-patterns-examples.zip">Get the Python examples</a></div>
<p class="hero-credit">By <a href="/about">Christian Smorra (@smowden)</a><br>Independent AI harness &amp; agentic engineer · Berlin, Germany</p></div>
<figure class="hero-diagram">{diagram('agent')}<figcaption>Model reasoning inside an explicit execution boundary.</figcaption></figure></section>
<div class="reference-strip"><span><strong>6</strong> core patterns</span><span><strong>5</strong> runnable Python examples</span><span><strong>6</strong> source repositories pinned</span><span>MIT licensed · Runs offline</span></div>
<section id="catalog" class="catalog"><div class="section-intro"><div><p class="eyebrow">The pattern catalog</p><h2>Start at the failure.</h2></div><p>Each pattern includes an architecture diagram, implementation notes, and a reproducible fixture. Choose the boundary your agent needs next.</p></div>
<div class="pattern-grid">{cards}</div></section>
<section class="evidence-band"><div><p class="eyebrow">Run the failure yourself</p><h2>Ten orders become two.</h2><p>The unrestricted mock loop spends EUR 400. A EUR 100 cap stops it after two EUR 40 orders, before the next call reaches the execution API. The complete trace ships with the example.</p><a class="text-link" href="/patterns/circuit-breakers-and-guardrails#trace">Inspect the measured trace</a></div>
<div class="terminal"><div class="terminal-head">python3 -m examples.runner</div>{terminal}</div></section>
<section class="source-feature"><div><p class="eyebrow">Inside the source</p><h2>Five harnesses.<br>Shared engineering problems.</h2><p>Follow the loop, compaction, permissions, and instruction boundaries in OpenClaw, Pi, OpenHands, Cline, and Aider. Every source link points to a commit from the supplied 8 December 2026 research snapshot.</p><a class="button" href="/teardown/open-source-agent-harnesses">Open the source-code matrix</a></div><div class="repo-list">{''.join(f'<div><strong>{e(r["name"])}</strong><code>{r["sha"]}</code></div>' for r in SNAPSHOTS)}</div></section>
<section class="work-callout"><div><p class="eyebrow">Put the patterns to work</p><h2>A production agent needs a reviewable execution path.</h2><p>I work independently with European and remote teams on harness architecture, guardrails, and evaluations.</p></div><div class="actions"><a class="button primary" href="/hire">Work with Christian</a><a href="/guides/when-to-hire-an-agentic-engineer">Read the hiring guide</a></div></section>'''


def teardown():
    snapshot_rows = [[e(r["name"]), f'<a href="https://github.com/{r["repo"]}">{e(r["repo"])}</a>', e(r["language"]), f'{r["stars"]:,}', f'<code>{r["sha"]}</code>'] for r in SNAPSHOTS]
    body = note("This is a historical source map from research captured on 8 December 2026, not a current release comparison or a complete security audit. Stars are recorded snapshot values. The supplied commit identifiers are 12 characters; links preserve them exactly.", "Snapshot scope")
    body += section("snapshot", "Six pinned repositories, five harnesses", '''
<p>These projects expose the same recurring engineering concerns: execution loops, context assembly, permissions, durable instructions, and delegation boundaries. The code organizes those concerns differently. OpenHands separates its application from a Python runtime SDK; Pi moved from <code>badlogic/pi-mono</code> to <code>earendil-works/pi</code>.</p>
<p>The supplied snapshot records 741,177 combined stars across the six repositories. Popularity does not establish suitability for a workload. Use the matrix to locate the boundary you need to inspect.</p>''' + table(["Harness", "Repository", "Language", "Snapshot stars", "Commit"], snapshot_rows, "Repository snapshot · 8 December 2026"))
    rows = []
    for label, cells in MATRIX:
        row = [e(label)]
        for index, cell in zip([0, 1, 3, 4, 5], cells):
            links = []
            for entry in cell:
                text, path, *kind = entry
                links.append(f'<li><a href="{source(index, path, bool(kind and kind[0]))}">{e(text)}</a><code>{e(path)}</code></li>')
            row.append('<ul class="source-links">' + ''.join(links) + '</ul>')
        rows.append(row)
    body += section("matrix", "Follow each boundary into the source", table(["Layer", "OpenClaw", "Pi", "OpenHands SDK", "Cline", "Aider"], rows, "Commit-pinned source-code matrix") + '''
<p>These are file and directory permalinks. The research supplied no line ranges; directory links identify a module rather than a particular behavior inside it. Read the surrounding implementation before relying on a security property.</p>''')
    detail_rows = [[e(r["name"]), e(r["note"])] for r in SNAPSHOTS]
    body += section("differences", "What the layouts make visible", table(["Project", "Architectural detail in the snapshot"], detail_rows, "Source layout observations") + f'''
<p>OpenClaw's snapshot names dedicated repetition guards in agent-core. That is positive evidence for a specific mechanism there. The source list does not identify equivalent dedicated guard files in the other harnesses; it does not establish that repetition handling is absent throughout those projects.</p>
<p>OpenHands adds an application-level <a href="{source(2, 'src/api/cloud/sandbox-service.api.ts')}">cloud sandbox API</a> and a root <a href="{source(2, 'AGENTS.md')}">AGENTS.md</a> beside the SDK modules linked above. Aider's architect/editor split separates planning from execution; the linked files do not establish an OS sandbox.</p>
<p>Each layer in the matrix has a standalone offline pattern in this catalog: <a href="/patterns/context-compaction">structured context compaction</a>, <a href="/patterns/persistent-instructions">persistent instruction files</a>, <a href="/patterns/explore-plan-act">pre-execution approval hooks</a>, and <a href="/patterns/subagent-isolation">isolated child contexts</a>.</p>''')
    body += section("capital", "Add workload-specific policy at the tool boundary", '''
<p>The supplied research did not identify a built-in financial idempotency and capital-spend gate in these coding-harness source paths. That is a limit of the source map, not a repository-wide proof of absence. A coding tool permission and an account-level capital reservation solve different problems.</p>
<p>The companion <a href="/patterns/circuit-breakers-and-guardrails">circuit-breaker fixture</a> shows the missing workload-specific contract explicitly: a stable business intent, an integer spend limit, an API-side duplicate check, and a bounded number of calls. It uses mock orders and publishes no proprietary trading logic.</p>''')
    body += section("review", "Questions to answer before choosing a runtime", '''
<ul><li>Can a new or retried tool call reach the API without passing the permission hook?</li><li>Which constraints survive compaction, session restore, and a worker handoff?</li><li>Does a sandbox isolate the process, filesystem, network, and credentials needed by this workload?</li><li>Can an operator interrupt a loop while it is waiting on a tool?</li><li>Can you replay a failure against a pinned policy and tool recording?</li></ul>
<p>Inspect tests and configuration around the linked files, then check your boundary with <a href="/patterns/evals-and-replay">recorded trajectory replay</a> before connecting the runtime to a privileged API. Teams scoping external help for this layer can use the <a href="/guides/when-to-hire-an-agentic-engineer">hiring guide</a> or review <a href="/hire">independent sprint and retainer scopes</a>.</p>''')
    return body


def guide():
    return section("decision", "Hire when the execution path becomes the problem", '''
<p>A prototype that answers questions may need better retrieval or prompts. An agent that can change records, place orders, or run shell commands needs an explicit execution policy and tests for failure. An independent harness engineer can define that boundary, connect it to your tools, and leave the team with a system it can inspect.</p>
<p>Start by collecting one failed trajectory, the tools the agent can reach, and the cost of a wrong action. If nobody can reconstruct what happened from the current logs, trace design is part of the work. If the workflow is already deterministic and well specified, a conventional service or job runner may be sufficient.</p>''') + section("screening", "Ask for evidence during the screening call", table(["Ask", "What to look for"], [
        ["Show a tool call that was blocked before execution.", "A dispatcher check, its denied event, and a test that the API saw no request."],
        ["What happens after an order succeeds but the response is lost?", "Stable business idempotency and reconciliation with the execution service."],
        ["What survives context compaction?", "A versioned state contract, constraints, pending actions, and a retention test."],
        ["Can a child agent request a privileged tool?", "A restricted registry and a test for the denied call."],
        ["How do we know the new version is safe to try?", "Recorded trajectories, explicit assertions, a shadow phase, and release criteria."],
        ["What will our team own after the engagement?", "Source, fixtures, runbooks, policy configuration, and a reproducible build."],
    ], "Concrete questions for an agentic engineering engagement")) + section("scope", "Define a small first engagement", '''
<p>Choose one workflow and its most expensive failure. Write the acceptance condition in operational terms: no unapproved deletion, no duplicate execution after a retry, or no capital use beyond a stated reservation. Agree on the fixture that will demonstrate it before implementation begins.</p>
<p>A useful handover includes a diagram of the dispatch path, a policy table, runnable failure fixtures, and a short operator runbook. Ask the engineer to show the denied action and the recovery path during the handover. A final-answer screenshot cannot establish those properties.</p>''') + section("europe", "Questions for European data and deployment review", '''
<p>Bring the engineering facts to the person responsible for legal review. The GDPR review should cover the data being processed and the organization's responsibilities. The EU AI Act uses a risk-based framework; the system's intended use and your role affect the assessment. See the European Commission's <a href="https://commission.europa.eu/law/law-topic/data-protection/information-business-and-organisations_en">GDPR guidance for organizations</a> and <a href="https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai">AI Act overview</a>.</p>''' + table(["Review area", "Evidence to request"], [
        ["Data flow and hosting", "A map of prompts, tool payloads, retrieval stores, logs, backups, subprocessors, and their regions."],
        ["Personal data", "Purpose, legal basis, minimization, access controls, retention, deletion, and subject-request handling reviewed by the responsible owner."],
        ["Provider contracts", "Processor terms, model data-use settings, subprocessors, international transfers, and support access."],
        ["AI Act assessment", "Intended use, provider/deployer roles, applicable risk category, documentation, oversight, and an owner for current obligations."],
        ["Operational control", "Named reviewers, permission boundaries, incident process, model/version change review, and auditable traces."],
    ], "Engineering inputs for GDPR and EU AI Act review") + '''
<p>EU hosting alone does not answer all of these questions. Confirm the full data flow, including inference, telemetry, and support access. Use current official guidance and qualified legal review for applicability and deadlines; this checklist defines engineering evidence, not a compliance determination.</p>''') + section("red-flags", "Red flags in a proposal", '''
<ul><li>Claims of reliability without a failure fixture or a measurable acceptance condition.</li><li>Permission controls that exist only in the system prompt.</li><li>A production API key shared across every worker.</li><li>A promise of deterministic LLM output based only on a temperature setting.</li><li>A compliance claim based solely on the cloud region.</li><li>A handover that excludes traces, tests, or the policy configuration.</li></ul>
<p>The <a href="/patterns/evals-and-replay">replay pattern</a> and <a href="/patterns/explore-plan-act">approval-gate example</a> give you small fixtures to discuss with a candidate. For independent work from Berlin, read <a href="/hire">Christian Smorra's engagement scope</a>.</p>''')


def hire(config):
    return section("engagements", "Choose the boundary you need to improve", '''
<p>I am Christian Smorra (@smowden), an independent AI harness and agentic engineer based in Berlin, Germany. I work with European and remote teams on the execution layer around models: tool dispatch, permissions, context, evaluations, and recovery.</p>
<div class="engagement-grid"><article class="engagement"><p class="eyebrow">Focused implementation</p><h3>2-week production harness &amp; guardrail sprint</h3><p>One workflow, an agreed failure fixture, and a reviewable change to the execution path.</p><ul><li>Map the agent loop and privileged tools.</li><li>Implement a bounded dispatch or approval boundary.</li><li>Add runnable failure traces and acceptance checks.</li><li>Hand over the source and operator notes.</li></ul></article>
<article class="engagement"><p class="eyebrow">Ongoing engineering</p><h3>30-day agent reliability retainer</h3><p>Iterate on an existing agent with a shared backlog of observed failures and release criteria.</p><ul><li>Review trajectories and prioritize failure modes.</li><li>Expand evaluation fixtures and replay coverage.</li><li>Review model, tool, and policy changes.</li><li>Support incident analysis and recovery design.</li></ul></article></div>
<p>Scope, access, availability, and commercial terms are agreed before an engagement. Berlin follows CET in winter and CEST in summer. Remote collaboration can include European working hours and scheduled overlap with other regions.</p>''') + section("architecture", "An NDA-safe capital-at-risk architecture", figure("breaker", "Sanitized architecture sketch for a mock order boundary. No client names, strategy, positions, or production outcomes are disclosed.") + '''
<p>My engineering focus includes prediction-market systems where a bad tool call can put capital at risk. The public example separates the model's proposed order from the policy decision and the execution API. It uses simulated amounts and deterministic fixtures, with a stable intent ID for retries.</p>
<p>The runnable fixture shows ten unbounded EUR 40 proposals and a guarded run that stops at EUR 80 under a EUR 100 cap. These are local mock results. They are not client performance numbers or evidence of returns. Client specifics remain under NDA.</p>
<p>Inspect the <a href="/patterns/circuit-breakers-and-guardrails">implementation and trace</a> or use the <a href="/guides/when-to-hire-an-agentic-engineer">hiring guide</a> to frame a first technical discussion.</p>''') + section("contact", "Bring one workflow and one failure", f'''
<p>Useful starting material is a sanitized failure trace, a list of reachable tools, and the action that must never happen without review. Keep credentials and client records out of the first message.</p>
<p><a class="button primary" href="{e(config['contact_url'], quote=True)}">{e(config['contact_label'])}</a></p>
<!-- Public contact/booking URL: configure site/config.json when supplied by the owner. -->
<p><a href="https://github.com/smowden">Christian Smorra (@smowden) on GitHub</a> · <a href="/about">About the engineer</a></p>''')


def walkthrough(config):
    video_id = config.get("youtube_video_id")
    video = (f'<div class="video"><iframe title="Harness Patterns walkthrough by Christian Smorra" loading="lazy" src="https://www.youtube-nocookie.com/embed/{e(video_id, quote=True)}" allow="fullscreen" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>' if video_id else '<!-- Walkthrough video: set a verified youtube_video_id in site/config.json after publication. -->')
    return video + '''<p>Start with the unbounded order trace. Add the spend and call limits, then run the retry fixture to check that one intent produces one charge. Next, inspect the approval gate and finish by changing an argument in the replay fixture.</p>''' + code('''python3 examples/01-circuit-breaker/example.py
python3 examples/03-hitl-approval-gate/example.py
python3 examples/05-eval-replay/example.py
python3 -m pytest -q''', 'bash', 'Local walkthrough')


def about(config):
    return section("engineer", "The engineer behind the catalog", '''
<p>I am Christian Smorra (@smowden), a Berlin-based independent software and agentic systems engineer, and the creator of HarnessPatterns.com. I build the execution layer around AI models, with a focus on deterministic guardrails, context boundaries, and evaluations.</p>
<p>This is the engineering profile of Christian Smorra (@smowden). It is distinct from the CERN physicist with the same name.</p>
<p>My work includes high-stakes agentic prediction-market systems. Client details and trading logic stay under NDA. The examples on this site use mock APIs and deterministic decisions so the failure and the fix can be reproduced without client data, capital, or model credentials.</p>''') + section("method", "What this reference publishes", '''
<p>Each pattern in the <a href="/">six-pattern catalog</a> starts with a failure you can run locally. The trace records what executed and what was denied. The accompanying notes explain which parts are teaching fixtures and which production concerns still need engineering.</p>
<p>The <a href="/teardown/open-source-agent-harnesses">source-code teardown</a> preserves the supplied December 2026 repository snapshot. Its links point to specific commits, and observations are scoped to the source map. The site does not assign framework rankings or claim that a mock fixture establishes production reliability.</p>
<p>The companion code is MIT licensed. You can run the standard-library examples offline and use pytest for the assertion suite. See the <a href="/downloads/harness-patterns-examples.zip">downloadable examples</a>, <a href="/traces/SUMMARY.md">measured trace summary</a>, and <a href="https://github.com/smowden/harness-patterns">companion repository</a>.</p>''') + section("walkthrough", "Walk through the examples", walkthrough(config)) + section("profiles", "Verified profile and independent work", '''
<p><a href="https://github.com/smowden">Christian Smorra (@smowden) on GitHub</a>. For an engagement, read the <a href="/hire">sprint and retainer scope</a>.</p>
<!-- X: add only a confirmed engineering profile URL. -->
<!-- Malt: add only after the profile is created and confirmed. -->
<!-- freelance.de: add only after the profile is created and confirmed. -->
<!-- YouTube and LinkedIn: add confirmed engineering profiles to site/config.json. -->''')
