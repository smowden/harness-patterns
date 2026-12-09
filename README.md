# Harness Patterns

Production AI agent harness patterns with runnable offline Python, reproduced mock traces, and commit-pinned source-code teardowns. Companion to [harnesspatterns.com](https://harnesspatterns.com).

By **Christian Smorra (@smowden)**, independent AI harness & agentic engineer based in Berlin, Germany. [GitHub profile](https://github.com/smowden). This is the software engineering profile, distinct from the CERN physicist with the same name.

## Run the examples

Python 3.10 or later is sufficient. Examples use the standard library, deterministic mock decisions, and mock tool APIs. They make no network calls and need no keys, accounts, capital, or client data.

```bash
python3 examples/01-circuit-breaker/example.py
python3 examples/02-context-compaction/example.py
python3 examples/03-hitl-approval-gate/example.py
python3 examples/04-subagent-isolation/example.py
python3 examples/05-eval-replay/example.py
python3 examples/06-prompt-injection-taint/example.py
python3 examples/07-custom-harness-end-to-end/example.py
python3 -m examples.runner --check
```

Regenerate the checked-in JSON traces and summary after changing a fixture:

```bash
python3 -m examples.runner
```

| Example | Boundary demonstrated |
| --- | --- |
| [01-circuit-breaker](examples/01-circuit-breaker/example.py) | Spend cap, call budget, stable intent key, API-side idempotency |
| [02-context-compaction](examples/02-context-compaction/example.py) | Verbatim constraints, bounded history, pending state, scoped instruction overhead |
| [03-hitl-approval-gate](examples/03-hitl-approval-gate/example.py) | Pre-execution interception, exact-payload approval, one-use grants |
| [04-subagent-isolation](examples/04-subagent-isolation/example.py) | Clean task context, restricted registry, typed fork/join results |
| [05-eval-replay](examples/05-eval-replay/example.py) | Shadow recording, ordered trajectory assertions, argument/order drift rejection |
| [06-prompt-injection-taint](examples/06-prompt-injection-taint/example.py) | Quarantined schema extraction, session taint downgrade, host/market allowlists, secret filtering |
| [07-custom-harness-end-to-end](examples/07-custom-harness-end-to-end/example.py) | Unified custom harness wiring taint, spend/call caps, idempotency, HITL review, JSONL trace, and replay |

[traces/SUMMARY.md](traces/SUMMARY.md) contains reproduced before/after results. Context sizes use a regex toy tokenizer, not a provider tokenizer or a billing estimate. Error rates describe four constructed mock fixtures. Capital is simulated in integer EUR cents; model inference spend is excluded. Workers execute sequentially, and the in-process example is not an OS sandbox. The ledger and approvals are not durable or concurrency safe. Live LLM determinism is not claimed.

## Test and build locally

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python site/build.py
.venv/bin/python scripts/validate_site.py
.venv/bin/python site/serve.py
```

Open **http://127.0.0.1:4173**. The preview server binds only to loopback and serves extensionless article URLs. It returns 404 for unknown paths. Use `--port 4174` if needed.

If the operating system does not ship `venv`/`ensurepip`, an installed `uv` is an alternative:

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

The build is a small Python static-site generator with Pygments for build-time syntax highlighting. It executes every fixture and refuses to build if a trace or summary is stale. Article text, tables, code, SVG diagrams, metadata, and JSON-LD are present in the generated HTML. The site has no client JavaScript, remote fonts, analytics, or runtime dependency.

Browser QA is optional and separate from the build:

```bash
.venv/bin/python -m pip install -r requirements-browser.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python scripts/check_browser.py
```

If Chromium is already installed, pass `--executable /absolute/path/to/chrome`. This check starts and stops its own loopback server, checks all pages at desktop and mobile widths, and saves local screenshots under ignored `artifacts/`. It blocks external requests during QA. [scripts/render_social_card.py](scripts/render_social_card.py) regenerates the checked-in PNG share card with the same optional browser dependency.

## Site structure

- `site/build.py`: static generation, schema, feeds, trace verification, deterministic example ZIP.
- `site/content.py`, `site/pages_*.py`, `site/ui.py`: seventeen pages of foundations, patterns, teardowns, custom harness blueprints, and engagement content.
- `site/data.py`: routes, pattern metadata, exact pinned OSS and security repository snapshots and source paths.
- `site/diagrams.py`: accessible native SVG architecture diagrams and measured growth chart.
- `site/assets/`: CSS, favicon, and local social image. No external asset requests.
- `site/config.json`: confirmed public profiles, contact URL, optional published video ID.
- `site/dist/`: generated output, intentionally ignored by Git.
- `examples/`, `tests/`, `traces/`: seven offline demonstrations, policy assertions, reproduced recordings.

The seventeen content routes are `/`, three `/foundations/*` pillar guides, seven `/patterns/*` references, two `/teardown/*` source-code analyses, two `/guides/*` handbooks, `/hire`, and `/about`. A utility `404.html` prevents an unknown route from becoming a homepage response.

The build also emits `robots.txt` with explicit Googlebot and AI search crawler rules, `sitemap.xml`, `llms.txt`, `rss.xml`, a downloadable offline example ZIP, raw Python and trace files, Cloudflare `_headers` and `_redirects`, and `LICENSE.txt`.

Canonical URLs use HTTPS, the non-www domain, and no trailing slash on article paths. The homepage retains `/`. Article files use `slug.html`, served extensionless via Cloudflare Workers Static Assets (`html_handling = "drop-trailing-slash"` and `not_found_handling = "404-page"` in `wrangler.toml`). `_redirects` removes trailing slashes from the sixteen non-home paths with HTTP `301`. Before publication, connect both hostnames and configure a Cloudflare zone Redirect Rule from `www.harnesspatterns.com` to `https://harnesspatterns.com`, preserving path and query. `_redirects` does not support hostname-level redirects. The custom preview mirrors the article URL convention.

## Cloudflare Workers (Static Assets) configuration

Prepared for Cloudflare Workers Builds (`npx wrangler deploy`) using static assets. No deploy command runs during local build or validation.

| Workers Builds setting | Value |
| --- | --- |
| Root directory | *(leave empty / repository root)* |
| Build command | `python3 -m pip install -r site/requirements.txt && python3 site/build.py` |
| Deploy command | `npx wrangler deploy` |
| Assets directory (`wrangler.toml`) | `./site/dist` |

Building from the repository root matches root `wrangler.toml` (`[assets] directory = "./site/dist"`) and keeps `examples/`, `tests/`, `traces/`, README, and `LICENSE` available to the generator. `_headers` marks raw `/examples/*`, `/traces/*`, `/downloads/*`, and `/LICENSE.txt` with `X-Robots-Tag: noindex` while leaving them fetchable for readers and AI agents. Keep Cloudflare Email Address Obfuscation, Rocket Loader, and auto-injected RUM scripts disabled so they do not conflict with `script-src 'none'`.

Reference: Cloudflare's [Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/) and [routing behavior](https://developers.cloudflare.com/workers/static-assets/routing/).

## Editorial and identity rules

Use the author identity **Christian Smorra (@smowden), Independent AI Harness & Agentic Engineer, Berlin, Germany** consistently. JSON-LD uses `https://harnesspatterns.com/#christian-smorra` and `alternateName: "smowden"`. Only the supplied, confirmed GitHub profile is included in `sameAs`.

The teardown preserves the supplied 12-character commit IDs and historical star counts from 8 December 2026. Abbreviated paths in the research are expanded under their stated repository and commit. No line anchors or broader absence claims are invented. The site build makes no requests to refresh the snapshot.

The contact link currently points to the confirmed GitHub profile. Replace `contact_url` and `contact_label` in `site/config.json` when the owner supplies a public email or booking URL. A published walkthrough video was not supplied; set `youtube_video_id` to its verified 11-character ID to enable a lazy privacy-enhanced embed on the homepage and about page. X, Malt, freelance.de, YouTube, and LinkedIn profiles must be confirmed before being added. Placeholder comments do not generate fake public URLs or broken embeds.

The European hiring checklist links to official Commission guidance and asks for engineering evidence. It does not claim legal compliance or prescribe a legal deadline.

## Repository publication notes

Suggested description: `Production AI agent harness patterns with runnable offline Python, circuit breakers, compaction, HITL gates, and reproduced failure traces. Companion to harnesspatterns.com.`

Suggested topics: `agent-harness`, `harness-engineering`, `agentic-engineering`, `ai-agents`, `llm-guardrails`, `ai-evals`, `mcp`, `production-ai`.

MIT licensed; see [LICENSE](LICENSE).
