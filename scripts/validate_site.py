"""Validate built HTML, identity schema, feeds, assets, links, and trace parity offline."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import sys
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site'))
sys.path.insert(0, str(ROOT))
from data import AUTHOR_ID, ORIGIN, PAGES, PATTERNS, SNAPSHOTS, source, MATRIX
from examples.runner import render

DIST = ROOT / 'site/dist'


class HTML(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.links = []
        self.ids = []
        self.schema = []
        self.capture_schema = False
        self.h1_count = 0
        self.title = ''
        self.in_title = False
        self.errors = []
        self.svg_labels = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == 'h1':
            self.h1_count += 1
        if tag == 'title':
            self.in_title = True
        if tag == 'script' and attrs.get('type') == 'application/ld+json':
            self.capture_schema = True
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if 'href' in attrs and tag in {'a', 'link'}:
            self.links.append(attrs['href'])
        if 'src' in attrs:
            self.links.append(attrs['src'])
        if tag == 'svg' and attrs.get('role') == 'img':
            self.svg_labels.append(attrs.get('aria-labelledby', '').split())
        if tag == 'img' and not attrs.get('alt'):
            self.errors.append('image is missing alt text')

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == 'script':
            self.capture_schema = False
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.capture_schema:
            self.schema.append(data)
        if self.in_title:
            self.title += data

    def attributes(self, tag, **conditions):
        return [attrs for name, attrs in self.tags if name == tag and all(attrs.get(k) == v for k, v in conditions.items())]


def fail(message):
    raise AssertionError(message)


def need(condition, message):
    if not condition:
        fail(message)


def target_path(url):
    route = unquote(urlsplit(url).path)
    path = DIST / route.lstrip('/')
    if route == '/':
        return DIST / 'index.html'
    if path.exists():
        return path
    if not path.suffix:
        return path.with_suffix('.html')
    return path


SCHEMA_ALLOWED = {
    'WebSite': {'@type', '@id', 'url', 'name', 'description', 'publisher'},
    'Person': {'@type', '@id', 'name', 'alternateName', 'url', 'jobTitle', 'description', 'homeLocation', 'knowsAbout', 'sameAs'},
    'Service': {'@type', '@id', 'name', 'serviceType', 'description', 'url', 'provider', 'areaServed'},
    'WebPage': {'@type', '@id', 'url', 'name', 'description', 'isPartOf', 'mainEntity', 'about', 'breadcrumb'},
    'CollectionPage': {'@type', '@id', 'url', 'name', 'description', 'about', 'author', 'isPartOf'},
    'ProfilePage': {'@type', '@id', 'url', 'name', 'description', 'dateCreated', 'dateModified', 'mainEntity', 'isPartOf', 'breadcrumb'},
    'TechArticle': {'@type', '@id', 'headline', 'url', 'mainEntityOfPage', 'image', 'description', 'datePublished', 'dateModified', 'author', 'publisher', 'isPartOf', 'inLanguage', 'hasPart'},
    'SoftwareSourceCode': {'@type', '@id', 'name', 'codeRepository', 'url', 'programmingLanguage', 'runtimePlatform', 'license', 'author', 'isPartOf'},
    'BreadcrumbList': {'@type', '@id', 'itemListElement'},
}


def validate():
    parsed = {}
    known_files = {DIST / ('index.html' if p['path'] == '/' else p['path'].lstrip('/') + '.html') for p in PAGES}
    need(len(PAGES) == len({p['path'] for p in PAGES}) == 11, 'Expected exactly eleven distinct content routes')
    need(set(DIST.rglob('*.html')) == known_files | {DIST / '404.html'}, 'Unexpected or missing generated HTML')
    descriptions = set()
    titles = set()
    graph_count = Counter()
    for page in PAGES:
        path = target_path(ORIGIN + page['path'])
        need(path.is_file(), f'Missing {path}')
        html = path.read_text()
        doc = HTML(html)
        parsed[path] = doc
        need(doc.h1_count == 1, f'{path}: must contain one H1')
        # SVG title elements also contain accessible labels, so inspect the HTML head title explicitly.
        title = re.search(r'<title>(.*?)</title>', html, re.S).group(1)
        need(title and title not in titles, f'{path}: missing or duplicate document title')
        titles.add(title)
        meta = doc.attributes('meta', name='description')
        need(len(meta) == 1 and meta[0].get('content'), f'{path}: missing description')
        need(meta[0]['content'] not in descriptions, f'{path}: duplicate description')
        descriptions.add(meta[0]['content'])
        canonical = doc.attributes('link', rel='canonical')
        need(len(canonical) == 1 and canonical[0].get('href') == ORIGIN + page['path'], f'{path}: wrong canonical')
        for field in ['title', 'description', 'url', 'type', 'image', 'image:alt', 'site_name']:
            need(len(doc.attributes('meta', property='og:' + field)) == 1, f'{path}: missing OG {field}')
        need(doc.attributes('meta', property='og:url')[0]['content'] == ORIGIN + page['path'], f'{path}: wrong og:url')
        need(doc.attributes('meta', name='twitter:card')[0]['content'] == 'summary_large_image', f'{path}: wrong Twitter card')
        need(len(doc.schema) == 1, f'{path}: expected one JSON-LD graph')
        graph = json.loads(doc.schema[0])
        need(graph.get('@context') == 'https://schema.org', f'{path}: wrong schema context')
        entities = graph['@graph']
        by_type = {x['@type']: x for x in entities}
        for node in entities:
            allowed = SCHEMA_ALLOWED.get(node['@type'])
            need(allowed is not None, f'{path}: unexpected schema type {node["@type"]}')
            invalid = set(node.keys()) - allowed
            need(not invalid, f'{path}: invalid properties for {node["@type"]}: {sorted(invalid)}')
        graph_count.update(x['@type'] for x in entities)
        need(by_type['Person']['@id'] == AUTHOR_ID, f'{path}: wrong author ID')
        need(by_type['Person']['alternateName'] == 'smowden', f'{path}: wrong author handle')
        need(by_type['Person']['name'] == 'Christian Smorra', f'{path}: wrong author name')
        need(by_type['Person']['homeLocation']['name'] == 'Berlin, Germany', f'{path}: wrong author location')
        need('areaServed' not in by_type['Person'], f'{path}: Person must not include areaServed')
        config = json.loads((ROOT / 'site/config.json').read_text())
        need(by_type['Person']['sameAs'] == config['verified_profiles'], f'{path}: invented profile')
        need(by_type['WebSite']['publisher']['@id'] == AUTHOR_ID, f'{path}: wrong publisher')
        if page['path'] == '/':
            need('CollectionPage' in by_type, f'{path}: homepage must emit CollectionPage')
        if page['path'] == '/about':
            need('ProfilePage' in by_type and by_type['ProfilePage']['mainEntity']['@id'] == AUTHOR_ID, f'{path}: /about must emit ProfilePage with mainEntity')
        if page['path'] == '/hire':
            need('Service' in by_type and by_type['Service']['provider']['@id'] == AUTHOR_ID and 'areaServed' in by_type['Service'], f'{path}: /hire must emit Service with areaServed')
        if page['path'] != '/':
            need('BreadcrumbList' in by_type, f'{path}: missing BreadcrumbList')
            crumb_match = re.search(r'<nav class="breadcrumb" aria-label="Breadcrumb"><ol><li><a href="/">Harness Patterns</a></li><li aria-current="page">(.*?)</li></ol></nav>', html)
            need(crumb_match is not None, f'{path}: BreadcrumbList must match visible breadcrumb navigation')
            crumb_items = by_type['BreadcrumbList']['itemListElement']
            need(crumb_items[1]['name'] == page.get('label', page['title']), f'{path}: BreadcrumbList label mismatch')
        if page.get('article'):
            need(by_type['TechArticle']['author']['@id'] == AUTHOR_ID, f'{path}: wrong article author')
            need(by_type['TechArticle']['url'] == ORIGIN + page['path'], f'{path}: wrong article URL')
            need('codeRepository' not in by_type['TechArticle'], f'{path}: TechArticle must not include codeRepository')
            need(by_type['TechArticle'].get('image') == ORIGIN + '/assets/social-card.png', f'{path}: TechArticle missing image')
            need(by_type['TechArticle'].get('mainEntityOfPage', {}).get('@id') == ORIGIN + page['path'] + '#page', f'{path}: TechArticle missing mainEntityOfPage')
            need(len(doc.attributes('meta', property='article:published_time')) == 1, f'{path}: missing article:published_time')
        if 'example' in page:
            need(by_type['SoftwareSourceCode']['programmingLanguage'] == 'Python', f'{path}: missing source schema')
        need('Written and maintained by' in html and 'Berlin, Germany' in html, f'{path}: missing author footer')
        need(not re.search(r'REPLACE_|TODO|lorem ipsum', html, re.I), f'{path}: public placeholder text')
        need(not doc.attributes('script', src=''), f'{path}: empty script')
        for tag, attrs in doc.tags:
            if tag == 'script':
                need(attrs.get('type') == 'application/ld+json', f'{path}: unexpected client JavaScript')
        need(len(set(doc.ids)) == len(doc.ids), f'{path}: duplicate HTML/SVG IDs')
        need(not doc.errors, f'{path}: {doc.errors}')
        for labels in doc.svg_labels:
            need(len(labels) >= 1 and all(label in doc.ids for label in labels), f'{path}: unlabelled architecture diagram')
        need(len(html.encode()) < 160_000, f'{path}: unexpected HTML bloat')
    parsed[DIST / '404.html'] = HTML((DIST / '404.html').read_text())
    need(parsed[DIST / '404.html'].attributes('meta', name='robots')[0]['content'] == 'noindex', '404 must be noindex')
    link_count = 0
    for path, doc in parsed.items():
        local_url = ORIGIN + ('/' if path.name == 'index.html' else '/' + str(path.relative_to(DIST)).removesuffix('.html'))
        for href in doc.links:
            resolved = urljoin(local_url, href)
            url = urlsplit(resolved)
            if url.scheme not in {'http', 'https'} or url.netloc != 'harnesspatterns.com':
                continue
            target = target_path(resolved)
            need(target.is_file(), f'{path}: broken internal link {href}')
            if url.fragment and target.suffix == '.html':
                need(target in parsed and unquote(url.fragment) in parsed[target].ids, f'{path}: broken anchor {href}')
            link_count += 1
    css = (DIST / 'assets/style.css').read_text() + (DIST / 'assets/syntax.css').read_text()
    need(not re.search(r'@import|https?://', css), 'Unexpected external stylesheet dependency')
    for url in re.findall(r'url\([\'"]?([^\)\'\"]+)', css):
        if not url.startswith('data:'):
            need(target_path(urljoin(ORIGIN + '/assets/style.css', url)).is_file(), f'Missing CSS asset {url}')
    png = (DIST / 'assets/social-card.png').read_bytes()
    need(png[:8] == b'\x89PNG\r\n\x1a\n', 'OG image must be PNG')
    need(struct.unpack('>II', png[16:24]) == (1200, 630), 'OG image dimensions must be 1200x630')
    sitemap = ET.parse(DIST / 'sitemap.xml')
    urls = [x.text for x in sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    need(set(urls) == {ORIGIN + p['path'] for p in PAGES} and len(urls) == 11, 'Wrong sitemap routes')
    need(not (DIST / 'assets/social-card.svg').exists(), 'Build-only social-card.svg should not be published to dist/assets')
    headers_txt = (DIST / '_headers').read_text()
    for prefix in ['/examples/*', '/traces/*', '/downloads/*', '/LICENSE.txt']:
        need(f'{prefix}\n  X-Robots-Tag: noindex' in headers_txt, f'Missing X-Robots-Tag noindex rule for {prefix}')
    rss = ET.parse(DIST / 'rss.xml')
    items = rss.findall('./channel/item')
    need(len(items) == 8, 'RSS must list six patterns, teardown, and hiring guide')
    atom_self = rss.find('./channel/{http://www.w3.org/2005/Atom}link[@rel="self"]')
    need(atom_self is not None and atom_self.get('href') == ORIGIN + '/rss.xml', 'RSS missing atom:link rel="self"')
    robots = (DIST / 'robots.txt').read_text()
    for bot in ['*', 'Googlebot', 'OAI-SearchBot', 'Claude-SearchBot', 'PerplexityBot']:
        need(f'User-agent: {bot}\nAllow: /' in robots, f'Missing explicit crawler rule for {bot}')
    llms = (DIST / 'llms.txt').read_text()
    need(all(ORIGIN + p['path'] in llms for p in PAGES), 'llms.txt does not index all pages')
    teardown_html = (DIST / 'teardown/open-source-agent-harnesses.html').read_text()
    for row in SNAPSHOTS:
        need(row['sha'] in teardown_html and f'{row["stars"]:,}' in teardown_html, 'Snapshot metadata changed')
    for _, cells in MATRIX:
        for repo, entries in zip([0, 1, 3, 4, 5], cells):
            for entry in entries:
                _, path, *kind = entry
                need(source(repo, path, bool(kind and kind[0])) in teardown_html, f'Missing pinned permalink: {path}')
    for name, actual in render().items():
        need((ROOT / 'traces' / name).read_text() == actual, f'Stale source trace {name}')
        need((DIST / 'traces' / name).read_text() == actual, f'Stale published trace {name}')
    with zipfile.ZipFile(DIST / 'downloads/harness-patterns-examples.zip') as archive:
        need(archive.testzip() is None, 'Example ZIP corrupt')
        for name in ['examples/common.py', 'examples/runner.py', 'tests/test_examples.py', 'LICENSE']:
            need('harness-patterns/' + name in archive.namelist(), f'Example ZIP missing {name}')
    print(f'Validated 11 content pages + utility 404; {link_count} internal links/anchors; valid JSON-LD ({dict(graph_count)}); crawler files, feeds, PNG, exact pinned sources, five executed traces, and example ZIP.')


if __name__ == '__main__':
    validate()
