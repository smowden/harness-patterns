"""Regenerate the checked-in OpenGraph PNG from its native SVG source."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def browser_executable():
    cached = Path.home() / '.cache/ms-playwright'
    candidates = sorted(cached.glob('chromium-*/chrome-linux64/chrome'))
    return str(candidates[-1]) if candidates else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable')
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.executable or browser_executable(), headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        page.goto((ROOT / 'site/assets/social-card.svg').as_uri())
        page.screenshot(path=str(ROOT / 'site/assets/social-card.png'))
        browser.close()
    print('Rendered site/assets/social-card.png (1200 × 630)')


if __name__ == '__main__':
    main()
