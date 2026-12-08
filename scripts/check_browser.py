"""Local desktop/mobile QA. Starts and stops an owned loopback preview server."""
import argparse
import functools
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site'))
from data import PAGES
from serve import Handler, DIST
from render_social_card import browser_executable


class QuietHandler(Handler):
    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(DIST)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    artifacts = ROOT / 'artifacts'
    artifacts.mkdir(exist_ok=True)
    errors = []
    checks = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=args.executable or browser_executable(), headless=True)
            for width, label in [(1440, 'desktop'), (390, 'mobile'), (320, 'narrow-mobile')]:
                context = browser.new_context(viewport={"width": width, "height": 1000}, device_scale_factor=1)
                # All product assets should be local. Optional owner-confirmed video is excluded from this offline check.
                context.route('**/*', lambda route: route.continue_() if urlsplit(route.request.url).hostname == '127.0.0.1' else route.abort())
                page = context.new_page()
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('response', lambda response: errors.append(f'Asset HTTP {response.status}: {response.url}') if response.status >= 400 and urlsplit(response.url).path != '/does-not-exist' else None)
                for spec in PAGES:
                    response = page.goto(base + spec['path'], wait_until='networkidle')
                    assert response.status == 200, f'{spec["path"]}: HTTP {response.status}'
                    assert page.locator('h1').count() == 1
                    assert not page.locator('img').evaluate_all('(imgs) => imgs.some(img => !img.complete || img.naturalWidth === 0)')
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'{label} {spec["path"]}: page overflows horizontally'
                    assert page.locator('main').inner_text().strip(), f'{spec["path"]}: empty article'
                    assert not page.locator('a').evaluate_all('(links) => links.some(a => !a.textContent.trim() && !a.getAttribute("aria-label"))')
                    assert page.locator('script:not([type="application/ld+json"])').count() == 0
                    checks.append({"viewport": width, "route": spec['path'], "status": response.status, "overflow": False})
                    if spec['path'] in {'/', '/patterns/circuit-breakers-and-guardrails', '/teardown/open-source-agent-harnesses', '/hire'} and width != 320:
                        name = 'home' if spec['path'] == '/' else spec['path'].split('/')[-1]
                        page.screenshot(path=str(artifacts / f'{label}-{name}.png'), full_page=True)
                # Navigate the site's primary action with a keyboard and check the route and fragment.
                page.goto(base + '/')
                first = page.locator('.skip-link')
                page.keyboard.press('Tab')
                assert first.evaluate('(el) => el === document.activeElement'), 'Skip link is not first in keyboard order'
                first.press('Enter')
                assert page.evaluate('location.hash') == '#main'
                page.get_by_role('link', name='Explore the patterns', exact=True).click()
                assert page.evaluate('location.hash') == '#catalog'
                page.get_by_role('link', name='Circuit breakers & guardrails', exact=False).first.click()
                assert urlsplit(page.url).path == '/patterns/circuit-breakers-and-guardrails'
                assert page.goto(base + '/does-not-exist').status == 404
                assert page.get_by_role('heading', name='This path has no page.').count() == 1
                assert urlsplit(page.goto(base + '/about/').url).path == '/about'
                assert urlsplit(page.goto(base + '/about.html').url).path == '/about'
                context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    assert not errors, '\n'.join(errors)
    report = {"page_viewport_checks": len(checks), "checks": checks,
              "console_page_errors": errors, "screenshots": sorted(p.name for p in artifacts.glob('*.png')),
              "additional_checks": ['keyboard skip link', 'catalog navigation', 'pattern navigation', '404 status', 'slash/HTML canonical redirects']}
    (artifacts / 'browser-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Browser QA passed: {len(checks)} page/viewport checks, no horizontal overflow or page errors; keyboard navigation, 404, and redirects verified. Screenshots: {artifacts}')


if __name__ == '__main__':
    main()
