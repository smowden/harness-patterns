"""Build all seventeen pages to dist using only local source and verified traces."""
from datetime import date, datetime, timezone
from email.utils import format_datetime
from html import escape as e
import json
from pathlib import Path
import re
import shutil
import sys
from xml.sax.saxutils import escape as xml_escape
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from examples.runner import NAMES, load, render
from content import (
    about,
    anatomy_of_loop,
    custom_harness_guide,
    harness_vs_framework,
    hire,
    hiring_guide,
    home,
    oss_teardown,
    pattern_body,
    security_teardown,
    walkthrough,
    what_is_harness,
)
from data import AUTHOR_ID, DATE, FOUNDATIONS, ORIGIN, PAGES, PATTERNS, REPO
from pygments.formatters import HtmlFormatter

DIST = HERE / "dist"
SOCIAL_IMAGE = ORIGIN + "/assets/social-card.png"
SOCIAL_IMAGE_ALT = "Harness Patterns: reliable AI agents through explicit context, policy, tools, and traces."


def canonical(path):
    return ORIGIN + path


def page_dates(page):
    pub = page.get("published", DATE)
    mod = page.get("modified", pub)
    return pub, mod


def iso_datetime(iso_date):
    return f"{iso_date}T00:00:00+01:00"


def human_date(iso_date):
    parsed = date.fromisoformat(iso_date)
    return f"{parsed.day} {parsed.strftime('%B %Y')}"


def rss_date(iso_date):
    parsed = date.fromisoformat(iso_date)
    return format_datetime(datetime(parsed.year, parsed.month, parsed.day, tzinfo=timezone.utc), usegmt=True)


def schema(page, config):
    pub, mod = page_dates(page)
    page_url = canonical(page["path"])
    page_id = page_url + "#page"
    website = {
        "@type": "WebSite",
        "@id": ORIGIN + "/#website",
        "url": ORIGIN + "/",
        "name": "Harness Patterns",
        "description": "Open-source engineering patterns, foundations, failure traces, and source-code teardowns for production AI agent harnesses.",
        "publisher": {"@id": AUTHOR_ID},
    }
    person = {
        "@type": "Person",
        "@id": AUTHOR_ID,
        "name": "Christian Smorra",
        "alternateName": "smowden",
        "url": ORIGIN + "/about",
        "jobTitle": "Independent AI Harness & Agentic Engineer",
        "description": "Berlin-based independent software engineer specializing in production AI agent harnesses, deterministic guardrails, taint isolation, evaluation loops, and high-stakes agentic systems for European and global teams.",
        "homeLocation": {"@type": "Place", "name": "Berlin, Germany"},
        "knowsAbout": [
            "AI Agent Harnesses",
            "Harness Engineering",
            "Agentic Engineering",
            "LLM Guardrails",
            "Indirect Prompt Injection Defense",
            "Context Compaction",
            "Model Context Protocol",
            "Agent Evaluation Harnesses",
            "Production AI Systems",
        ],
        "sameAs": config["verified_profiles"],
    }
    graph = [website, person]
    breadcrumb_ref = None
    if page["path"] != "/":
        breadcrumb_id = page_url + "#breadcrumb"
        breadcrumb_ref = {"@id": breadcrumb_id}
        graph.append({
            "@type": "BreadcrumbList",
            "@id": breadcrumb_id,
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Harness Patterns", "item": ORIGIN + "/"},
                {"@type": "ListItem", "position": 2, "name": page.get("label", page["title"]), "item": page_url},
            ],
        })
    if page.get("article"):
        article_id = page_url + "#article"
        web_page = {
            "@type": "WebPage",
            "@id": page_id,
            "url": page_url,
            "name": page.get("meta_title", page["title"]),
            "description": page["description"],
            "isPartOf": {"@id": ORIGIN + "/#website"},
            "mainEntity": {"@id": article_id},
            "breadcrumb": breadcrumb_ref,
        }
        article_node = {
            "@type": "TechArticle",
            "@id": article_id,
            "headline": page["title"],
            "url": page_url,
            "mainEntityOfPage": {"@id": page_id},
            "image": SOCIAL_IMAGE,
            "description": page["description"],
            "datePublished": iso_datetime(pub),
            "dateModified": iso_datetime(mod),
            "author": {"@id": AUTHOR_ID},
            "publisher": {"@id": AUTHOR_ID},
            "isPartOf": {"@id": ORIGIN + "/#website"},
            "inLanguage": "en",
        }
        if "example" in page:
            code_id = page_url + "#source"
            article_node["hasPart"] = {"@id": code_id}
            graph.append({
                "@type": "SoftwareSourceCode",
                "@id": code_id,
                "name": page["label"] + " offline Python example",
                "codeRepository": REPO,
                "url": REPO + "/tree/main/examples/" + page["example"],
                "programmingLanguage": "Python",
                "runtimePlatform": "Python 3.10+",
                "license": "https://opensource.org/license/mit",
                "author": {"@id": AUTHOR_ID},
                "isPartOf": {"@id": article_id},
            })
        graph.extend([web_page, article_node])
    elif page["path"] == "/":
        graph.append({
            "@type": "CollectionPage",
            "@id": page_id,
            "url": page_url,
            "name": page.get("meta_title", page["title"]),
            "description": page["description"],
            "about": "Production AI agent harness patterns and architecture",
            "author": {"@id": AUTHOR_ID},
            "isPartOf": {"@id": ORIGIN + "/#website"},
        })
    elif page["path"] == "/about":
        graph.append({
            "@type": "ProfilePage",
            "@id": page_id,
            "url": page_url,
            "name": page.get("meta_title", page["title"]),
            "description": page["description"],
            "dateCreated": iso_datetime(pub),
            "dateModified": iso_datetime(mod),
            "mainEntity": {"@id": AUTHOR_ID},
            "isPartOf": {"@id": ORIGIN + "/#website"},
            "breadcrumb": breadcrumb_ref,
        })
    elif page["path"] == "/hire":
        service_id = page_url + "#service"
        graph.append({
            "@type": "Service",
            "@id": service_id,
            "name": "AI Agent Harness & Guardrail Engineering",
            "serviceType": "Independent AI Harness & Agentic Engineering",
            "description": page["description"],
            "url": page_url,
            "provider": {"@id": AUTHOR_ID},
            "areaServed": ["Europe", "European Union", "DACH", "Remote"],
        })
        graph.append({
            "@type": "WebPage",
            "@id": page_id,
            "url": page_url,
            "name": page.get("meta_title", page["title"]),
            "description": page["description"],
            "mainEntity": {"@id": service_id},
            "about": {"@id": service_id},
            "isPartOf": {"@id": ORIGIN + "/#website"},
            "breadcrumb": breadcrumb_ref,
        })
    else:
        graph.append({
            "@type": "WebPage",
            "@id": page_id,
            "url": page_url,
            "name": page.get("meta_title", page["title"]),
            "description": page["description"],
            "isPartOf": {"@id": ORIGIN + "/#website"},
            "breadcrumb": breadcrumb_ref,
        })
    return {"@context": "https://schema.org", "@graph": graph}


def nav_link(path, text, current, match=None):
    active = current == path if match is None else current.startswith(match)
    attr = ' aria-current="page"' if active else ''
    return f'<a href="{path}"{attr}>{text}</a>'


def header(path):
    return (
        '<a class="skip-link" href="#main">Skip to content</a>\n'
        '<header class="site-header"><div class="header-inner">'
        '<a class="wordmark" href="/" aria-label="Harness Patterns home">'
        '<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true">'
        '<path d="M10 5H4v20h6M20 5h6v20h-6M11 15h8" fill="none" stroke="currentColor" stroke-width="2"/></svg>'
        '<span>harness<span class="wordmark-light">patterns</span></span></a>'
        '<nav aria-label="Main navigation">'
        + nav_link("/foundations/what-is-an-agent-harness", "Foundations", path, "/foundations/")
        + nav_link("/#catalog", "Patterns", path, "/patterns/")
        + nav_link("/guides/building-a-custom-agent-harness", "Custom harness", path)
        + nav_link("/teardown/open-source-agent-harnesses", "Teardowns", path, "/teardown/")
        + nav_link("/hire", "Work with me", path)
        + '</nav><a class="header-github" href="https://github.com/smowden/harness-patterns">GitHub <span aria-hidden="true">↗</span></a></div></header>'
    )


def footer():
    return (
        f'<footer class="site-footer"><div class="footer-inner">'
        f'<p>Written and maintained by <a href="/about">Christian Smorra (@smowden)</a>, independent AI harness &amp; agentic engineer based in Berlin, Germany.</p>'
        f'<div class="footer-links">'
        f'<a href="/foundations/what-is-an-agent-harness">Foundations</a>'
        f'<a href="/guides/building-a-custom-agent-harness">Custom harness</a>'
        f'<a href="/teardown/open-source-agent-harnesses">OSS teardown</a>'
        f'<a href="/teardown/security-harnesses-vercel-deepsec-vs-mythos">Security harnesses</a>'
        f'<a href="/guides/when-to-hire-an-agentic-engineer">Hiring guide</a>'
        f'<a href="/about">About</a>'
        f'<a href="/hire">Work together</a>'
        f'<a href="https://github.com/smowden/harness-patterns">GitHub</a>'
        f'<a href="/rss.xml">RSS</a>'
        f'<a href="/llms.txt">llms.txt</a>'
        f'<a href="/LICENSE.txt">MIT license</a>'
        f'</div><p class="footer-note">Local fixtures, explicit boundaries, inspectable source. Published {human_date(DATE)}.</p></div></footer>'
    )


def sidebar(path):
    return (
        '<aside class="sidebar"><nav aria-label="Reference navigation">'
        '<p class="micro">Foundations</p>'
        + "".join(nav_link("/foundations/" + f["slug"], e(f["label"]), path) for f in FOUNDATIONS)
        + '<p class="micro">Patterns</p>'
        + "".join(nav_link("/patterns/" + p["slug"], e(p["label"]), path) for p in PATTERNS)
        + '<p class="micro">Guides &amp; teardowns</p>'
        + nav_link("/guides/building-a-custom-agent-harness", "Building a custom harness", path)
        + nav_link("/teardown/open-source-agent-harnesses", "OSS coding harnesses", path)
        + nav_link("/teardown/security-harnesses-vercel-deepsec-vs-mythos", "Vercel deepsec vs. Mythos", path)
        + nav_link("/guides/when-to-hire-an-agentic-engineer", "Hiring &amp; EU review", path)
        + nav_link("/hire", "Work with Christian", path)
        + nav_link("/about", "About Christian", path)
        + '</nav><div class="sidebar-note"><p>Run it locally</p><code>python3 -m examples.runner</code>'
        '<a href="/downloads/harness-patterns-examples.zip">Examples &amp; tests (.zip)</a></div></aside>'
    )


def article(page, body):
    pub, _ = page_dates(page)
    headings = re.findall(r'<section id="([^"]+)"[^>]*><h2>(.*?)</h2>', body)
    toc = (
        '<nav class="on-this-page" aria-label="On this page"><p class="micro">On this page</p>'
        + "".join(f'<a href="#{id_}">{re.sub("<[^>]+>", "", text)}</a>' for id_, text in headings)
        + "</nav>"
    )
    crumb_label = page.get("label", page["title"])
    breadcrumb = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb"><ol>'
        f'<li><a href="/">Harness Patterns</a></li>'
        f'<li aria-current="page">{e(crumb_label)}</li></ol></nav>'
    )
    category = page.get("category", "Engineering reference")
    intro = f'<header class="article-header">{breadcrumb}<p class="eyebrow">{e(category)}</p><h1>{e(page["title"])}</h1>'
    if page.get("deck"):
        intro += f'<p class="article-deck">{e(page["deck"])}</p>'
    author_meta = 'Christian Smorra (@smowden)' if page["path"] == "/about" else '<a href="/about">Christian Smorra (@smowden)</a>'
    intro += f'<p class="article-meta">{author_meta} · Berlin · <time datetime="{pub}">{human_date(pub)}</time></p></header>'
    is_wide = page["path"] == "/teardown/open-source-agent-harnesses"
    return f'<div class="docs-layout {"wide" if is_wide else ""}">{sidebar(page["path"])}<main id="main" class="article-main">{intro}{toc}<article>{body}</article></main></div>'


def document(page, body, config):
    url = canonical(page["path"])
    pub, mod = page_dates(page)
    meta_title = page.get("meta_title", page["title"])
    title = e(meta_title)
    title_attr = e(meta_title, quote=True)
    description = e(page["description"], quote=True)
    article_meta = (
        f'<meta property="article:published_time" content="{iso_datetime(pub)}">'
        f'<meta property="article:modified_time" content="{iso_datetime(mod)}">'
        if page.get("article")
        else ""
    )
    schema_json = json.dumps(schema(page, config), ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{description}"><meta name="author" content="Christian Smorra (@smowden)">
<link rel="canonical" href="{url}"><meta name="theme-color" content="#163b30">
<meta property="og:type" content="{'article' if page.get('article') else 'website'}"><meta property="og:site_name" content="Harness Patterns">
<meta property="og:title" content="{title_attr}"><meta property="og:description" content="{description}"><meta property="og:url" content="{url}">
<meta property="og:image" content="{SOCIAL_IMAGE}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{SOCIAL_IMAGE_ALT}">{article_meta}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title_attr}"><meta name="twitter:description" content="{description}"><meta name="twitter:image" content="{SOCIAL_IMAGE}"><meta name="twitter:image:alt" content="{SOCIAL_IMAGE_ALT}">
<link rel="icon" type="image/svg+xml" href="/assets/favicon.svg"><link rel="stylesheet" href="/assets/style.css"><link rel="stylesheet" href="/assets/syntax.css">
<link rel="alternate" type="application/rss+xml" title="Harness Patterns" href="/rss.xml">
<script type="application/ld+json">{schema_json}</script>
<!-- Social identity: add X, Malt, and freelance.de URLs only after owner confirmation. -->
</head><body>{header(page['path'])}{body}{footer()}</body></html>"""


def write(path, text):
    output = DIST / path
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")


def validate_config(config):
    from urllib.parse import urlparse
    contact = urlparse(config["contact_url"])
    if contact.scheme not in {"https", "mailto"}:
        raise ValueError("Contact must be an HTTPS or mailto URL")
    if contact.scheme == "https" and not contact.netloc:
        raise ValueError("Contact URL requires a host")
    if config.get("youtube_video_id") and not re.fullmatch(r"[A-Za-z0-9_-]{11}", config["youtube_video_id"]):
        raise ValueError("youtube_video_id must be a verified 11-character video ID")
    if not all(urlparse(url).scheme == "https" and urlparse(url).netloc for url in config["verified_profiles"]):
        raise ValueError("Verified profiles must be HTTPS URLs")


def render_page(page, traces, modules, config):
    path = page["path"]
    if path == "/":
        body = '<main id="main" class="home-main">' + home(traces)
        if config.get("youtube_video_id"):
            body += '<section class="home-walkthrough"><h2>Walk through the examples</h2>' + walkthrough(config) + "</section>"
        return body + "</main>"
    if path == "/foundations/what-is-an-agent-harness":
        return article(page, what_is_harness())
    if path == "/foundations/anatomy-of-an-agent-loop":
        return article(page, anatomy_of_loop())
    if path == "/foundations/harness-vs-framework":
        return article(page, harness_vs_framework())
    if path.startswith("/patterns/"):
        return article(page, pattern_body(page, traces, modules))
    if path == "/teardown/open-source-agent-harnesses":
        return article(page, oss_teardown())
    if path == "/teardown/security-harnesses-vercel-deepsec-vs-mythos":
        return article(page, security_teardown())
    if path == "/guides/building-a-custom-agent-harness":
        return article(page, custom_harness_guide(traces, modules))
    if path == "/guides/when-to-hire-an-agentic-engineer":
        return article(page, hiring_guide())
    if path == "/hire":
        return article(page, hire(config))
    if path == "/about":
        return article(page, about(config))
    raise ValueError(f"Unhandled route: {path}")


def build():
    # Refuse stale trace claims: all fixtures execute before any output is replaced.
    for name, actual in render().items():
        recorded = ROOT / "traces" / name
        if not recorded.exists() or recorded.read_text() != actual:
            raise SystemExit(f"Missing or stale trace: {name}. Run python3 -m examples.runner")
    config = json.loads((HERE / "config.json").read_text())
    validate_config(config)
    traces = {name: json.loads((ROOT / "traces" / f"{name}.json").read_text()) for name in NAMES}
    modules = {name: load(name) for name in NAMES}
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(HERE / "assets", DIST / "assets", ignore=shutil.ignore_patterns("social-card.svg"))
    write("assets/syntax.css", HtmlFormatter(style="github-dark").get_style_defs(".highlight"))
    for page in PAGES:
        body = render_page(page, traces, modules, config)
        filename = "index.html" if page["path"] == "/" else page["path"].lstrip("/") + ".html"
        write(filename, document(page, body, config))
    write(
        "robots.txt",
        "\n\n".join(f"User-agent: {bot}\nAllow: /" for bot in ["*", "Googlebot", "OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"])
        + f"\n\nSitemap: {ORIGIN}/sitemap.xml\n",
    )
    write(
        "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{canonical(p['path'])}</loc><lastmod>{page_dates(p)[1]}</lastmod></url>\n" for p in PAGES)
        + "</urlset>\n",
    )
    write(
        "llms.txt",
        "# Harness Patterns\n\n> Production AI agent harness foundations, seven engineering patterns, custom harness blueprints, offline Python fixtures, and commit-pinned source-code teardowns.\n\n"
        "Author: Christian Smorra (@smowden), Independent AI Harness & Agentic Engineer, Berlin, Germany.\n\n"
        "Repository: " + REPO + "\n\n## Reference pages\n\n"
        + "".join(f"- [{p['title']}]({canonical(p['path'])}): {p['description']}\n" for p in PAGES)
        + "\n## Reproduction\n\n"
        + f"- [Trace summary]({ORIGIN}/traces/SUMMARY.md)\n"
        + f"- [Offline examples and tests]({ORIGIN}/downloads/harness-patterns-examples.zip)\n\n"
        + "Context counts are toy regex token units. Mock outcomes are not provider benchmarks or client results.\n",
    )
    items = "".join(
        f'<item><title>{xml_escape(p["title"])}</title><link>{canonical(p["path"])}</link>'
        f'<guid isPermaLink="true">{canonical(p["path"])}</guid>'
        f'<pubDate>{rss_date(page_dates(p)[0])}</pubDate>'
        f'<description>{xml_escape(p["description"])}</description></item>'
        for p in PAGES
        if p.get("article")
    )
    latest_mod = max(page_dates(p)[1] for p in PAGES)
    write(
        "rss.xml",
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">'
        f'<channel><title>Harness Patterns</title><link>{ORIGIN}/</link>'
        f'<atom:link href="{ORIGIN}/rss.xml" rel="self" type="application/rss+xml"/>'
        f'<description>Production AI agent harness patterns, foundations, and teardowns by Christian Smorra (@smowden).</description>'
        f'<language>en</language><lastBuildDate>{rss_date(latest_mod)}</lastBuildDate>{items}</channel></rss>\n',
    )
    for name in NAMES:
        write(f"examples/{name}/example.py", (ROOT / "examples" / name / "example.py").read_text())
    shutil.copytree(ROOT / "traces", DIST / "traces")
    for file in ["common.py", "runner.py", "__init__.py"]:
        write("examples/" + file, (ROOT / "examples" / file).read_text())
    write("LICENSE.txt", (ROOT / "LICENSE").read_text())
    write(
        "_headers",
        """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Content-Security-Policy: default-src 'self'; style-src 'self'; img-src 'self'; script-src 'none'; frame-src https://www.youtube-nocookie.com; object-src 'none'; base-uri 'none'; frame-ancestors 'none'
/assets/*
  Cache-Control: public, max-age=3600
/examples/*
  X-Robots-Tag: noindex
/traces/*
  X-Robots-Tag: noindex
/downloads/*
  X-Robots-Tag: noindex
/LICENSE.txt
  X-Robots-Tag: noindex
""",
    )
    write(
        "_redirects",
        "# Hostname redirects belong in a Cloudflare zone Redirect Rule, not this file.\n"
        + "".join(f'{p["path"]}/ {p["path"]} 301\n' for p in PAGES if p["path"] != "/"),
    )
    write(
        "404.html",
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex"><title>Page not found | Harness Patterns</title>'
        '<link rel="stylesheet" href="/assets/style.css"><link rel="icon" href="/assets/favicon.svg"></head><body>'
        + header("/404")
        + '<main id="main" class="home-main"><section class="home-hero"><div><p class="eyebrow">Page not found</p>'
        '<h1>This path has no page.</h1><p>Start with the Foundations guides, browse all seven patterns, or open the primary-source teardowns.</p>'
        '<div class="actions"><a class="button primary" href="/">Open the pattern catalog</a>'
        '<a href="/foundations/what-is-an-agent-harness">Read Foundations</a>'
        '<a href="/teardown/open-source-agent-harnesses">Read the OSS teardown</a></div></div></section></main>'
        + footer()
        + "</body></html>",
    )
    bundle_files = [ROOT / "LICENSE", ROOT / "README.md", ROOT / "requirements.txt", ROOT / "pyproject.toml", HERE / "requirements.txt"]
    bundle_files += sorted((ROOT / "examples").rglob("*.py")) + sorted((ROOT / "tests").glob("test_examples.py"))
    bundle_files += sorted((ROOT / "traces").glob("*"))
    archive_path = DIST / "downloads" / "harness-patterns-examples.zip"
    archive_path.parent.mkdir(exist_ok=True)
    zip_day = date.fromisoformat(latest_mod)
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for file in bundle_files:
            # Fixed metadata keeps repeated builds byte-identical.
            info = zipfile.ZipInfo("harness-patterns/" + str(file.relative_to(ROOT)), (zip_day.year, zip_day.month, zip_day.day, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(info, file.read_bytes())
    print(f"Built {len(PAGES)} static HTML pages in {DIST}; {len(NAMES)} traces reproduced and verified.")


if __name__ == "__main__":
    build()
