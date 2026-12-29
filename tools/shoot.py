"""Screenshots of the local site, for design review and QA.

    python -m http.server 8791 --bind 127.0.0.1      # in another terminal, from the site folder
    python tools/shoot.py index boutique 1440 390 --browser chromium --out _review/

Scrolls each page first so scroll reveals have run, then captures it (full page by default).
For a full-page capture the pinned horizontal section is laid out flat and scroll-linked
fades are settled, otherwise the still image would show the empty scroll runway.
Prints console errors, failed requests and horizontal overflow (exit code 1 if any).
Needs: pip install playwright; playwright install
"""
import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

FLAT = """
.hscroll{height:auto!important;padding-block:var(--sec)}
.hscroll .hs-sticky{position:static!important;height:auto!important;padding-top:0!important}
.hscroll .hs-track{transform:none!important}
.sw-word{--o:1!important}
.img-reveal-wide{clip-path:none!important}
"""

p = argparse.ArgumentParser()
p.add_argument('pages', nargs='+', help='page slugs followed by viewport widths, e.g. index boutique 1440 390')
p.add_argument('--browser', default='chromium', choices=['chromium', 'firefox', 'webkit'])
p.add_argument('--base', default='http://127.0.0.1:8791/')
p.add_argument('--out', default='_review')
p.add_argument('--viewport-only', action='store_true', help='capture the first screen only')
p.add_argument('--scroll', type=int, default=None, help='with --viewport-only: scroll to this y before capturing')
p.add_argument('--suffix', default='')
args = p.parse_args()

slugs = [a for a in args.pages if not a.isdigit() or a == '404']
widths = [int(a) for a in args.pages if a.isdigit() and a != '404'] or [1440, 390]
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
problems = 0


def report(kind, text):
    global problems
    problems += 1
    print(f'  {kind}: {text}')


with sync_playwright() as pw:
    browser = getattr(pw, args.browser).launch()
    for w in widths:
        mobile = w < 700
        ctx = browser.new_context(viewport={'width': w, 'height': 844 if mobile else 900},
                                  device_scale_factor=2 if mobile else 1,
                                  has_touch=mobile and args.browser != 'firefox', is_mobile=mobile and args.browser == 'chromium')
        page = ctx.new_page()
        page.on('console', lambda m: m.type == 'error' and report('console error', m.text))
        page.on('pageerror', lambda e: report('page error', e))
        page.on('requestfailed', lambda r: 'hero.' not in r.url and report('failed request', f'{r.url} {r.failure}'))
        page.on('response', lambda r: r.status >= 400 and not r.url.endswith('favicon.ico') and report(f'HTTP {r.status}', r.url))
        for slug in slugs:
            page.goto(f'{args.base}{"" if slug == "index" else slug + ".html"}', wait_until='networkidle')
            page.wait_for_timeout(1500)
            height = page.evaluate('document.documentElement.scrollHeight')
            for y in range(0, height, 450):
                page.evaluate(f'window.scrollTo(0, {y})')
                page.wait_for_timeout(80)
            page.wait_for_timeout(1500)
            overflow = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
            if overflow > 0:
                report('horizontal overflow', f'{slug} @ {w}: {overflow}px')
            if args.viewport_only:
                page.evaluate(f'window.scrollTo(0, {args.scroll or 0})')
                page.wait_for_timeout(1300)
            else:
                page.add_style_tag(content=FLAT)
                page.evaluate('window.scrollTo(0, 0)')
                page.wait_for_timeout(900)
            name = out / f'{slug}-{w}-{args.browser}{args.suffix}.png'
            page.screenshot(path=str(name), full_page=not args.viewport_only)
            print('saved', name)
        ctx.close()
    browser.close()
sys.exit(1 if problems else 0)
