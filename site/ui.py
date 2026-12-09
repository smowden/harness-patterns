"""Shared HTML rendering helpers for server-rendered pages."""
from html import escape as e

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

from diagrams import diagram


def code(text, lang="python", label="Python"):
    rendered = highlight(text.strip(), get_lexer_by_name(lang), HtmlFormatter(cssclass="highlight"))
    rendered = rendered.replace(
        '<div class="highlight">',
        f'<div class="highlight" tabindex="0" role="region" aria-label="{e(label, quote=True)}">',
        1,
    )
    return f'<div class="code-block"><div class="code-label">{e(label)}</div>{rendered}</div>'


def table(headers, rows, caption=""):
    head = "".join(f'<th scope="col">{e(str(h))}</th>' for h in headers)
    body = "".join('<tr>' + "".join(f'<td>{v}</td>' for v in row) + '</tr>' for row in rows)
    cap = f'<caption>{e(caption)}</caption>' if caption else ''
    return (
        f'<div class="table-scroll" tabindex="0" role="region" aria-label="{e(caption or headers[0], quote=True)}">'
        f'<table>{cap}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def section(id_, title, body):
    return f'<section id="{id_}" class="article-section"><h2>{title}</h2>{body}</section>'


def note(text, label="Boundary"):
    return f'<aside class="note"><p><strong>{e(label)}.</strong> {text}</p></aside>'


def figure(name, caption):
    return (
        f'<figure class="diagram-panel" tabindex="0" role="group" aria-label="Architecture diagram">'
        f'{diagram(name)}<figcaption>{caption}</figcaption></figure>'
    )


def metric_pair(before, after, unit):
    return (
        f'<div class="trace-comparison"><div><span class="micro">Before</span>'
        f'<strong>{e(str(before))}</strong><span>{e(unit)}</span></div>'
        f'<div><span class="micro">After</span><strong>{e(str(after))}</strong>'
        f'<span>{e(unit)}</span></div></div>'
    )


def run_panel(name):
    return (
        f'<section id="reproduce" class="article-section run-panel"><h2>Reproduce this result</h2>'
        '<p>Run the standard-library fixture from the repository root. It prints the complete JSON trace without network calls or API keys.</p>'
        + code(
            f'python3 examples/{name}/example.py\npython3 -m examples.runner --check\npython3 -m pytest -q',
            "bash",
            "Terminal · repository root",
        )
        + f'<p><a href="/examples/{name}/example.py">Read the Python source</a> · '
        f'<a href="/traces/{name}.json">Inspect the reproduced JSON</a> · '
        f'<a href="/downloads/harness-patterns-examples.zip">Download all examples &amp; tests</a></p></section>'
    )
