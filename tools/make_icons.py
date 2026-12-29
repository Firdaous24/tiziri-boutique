"""Render the PNG favicons and the 1200×630 Open Graph image from the site's own SVG/CSS.

    python -m http.server 8791 --bind 127.0.0.1     # from the project folder, in another terminal
    python tools/make_icons.py

Needs Playwright (pip install playwright; playwright install chromium) and Pillow.
"""
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  (reuses the picture helper and site settings)

BASE = 'http://127.0.0.1:8791/'

OG_HTML = f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><link rel="stylesheet" href="style.css">
<style>
html, body {{ width: 1200px; height: 630px; overflow: hidden; margin: 0; }}
.og {{ display: grid; grid-template-columns: 1fr 470px; height: 630px; background: var(--ivory); }}
.og-text {{ display: flex; flex-direction: column; justify-content: center; padding: 0 64px 0 70px; }}
.og .kicker {{ margin: 0 0 34px; font-size: 13px; }}
.og .og-word {{ font: 300 92px/1 var(--serif); color: var(--ink); letter-spacing: .34em; text-transform: uppercase; margin: 0 0 26px; }}
.og h1 {{ font: 300 54px/1.02 var(--serif); letter-spacing: -.01em; margin: 0 0 30px; }}
.og h1 em {{ color: var(--henna); }}
.og .og-lead {{ font: 400 19px/1.5 var(--sans); color: var(--taupe); margin: 0; max-width: 34em; }}
.og .pill {{ align-self: flex-start; margin-top: 30px; padding: 9px 16px 8px; border: 1px solid var(--ink); font: 500 13px/1 var(--sans); letter-spacing: .2em; text-transform: uppercase; }}
.og-img {{ position: relative; overflow: hidden; }}
.og-img img {{ width: 100%; height: 100%; object-fit: cover; object-position: 50% 60%; }}
</style></head><body><div class="og">
<div class="og-text"><p class="kicker">Casablanca · Mode féminine &amp; modest fashion</p>
<p class="og-word">{build.SITE_NAME}</p>
<h1>L’élégance <em>au clair de lune.</em></h1>
<p class="og-lead">Abayas, robes, kimonos, ensembles et accessoires. Livraison partout au Maroc, paiement à la livraison.</p>
<span class="pill">Projet concept</span></div>
<div class="og-img">{build.picture('cat-abayas', '', '470px', lazy=False)}</div>
</div></body></html>'''


def icon_html(svg, transparent):
    bg = 'transparent' if transparent else '#16130F'
    return (f'<!doctype html><html><head><style>html,body{{margin:0;background:{bg}}}svg{{display:block;width:100vw;height:100vh}}</style>'
            f'</head><body>{svg}</body></html>')


def main():
    svg = (ROOT / 'favicon.svg').read_text(encoding='utf-8')
    square = svg.replace(' rx="14"', '')   # full-bleed for touch and manifest icons (the OS rounds them)
    (ROOT / '_og.html').write_text(OG_HTML, encoding='utf-8')
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            for size, name, rounded in [(32, 'favicon-32.png', True), (180, 'apple-touch-icon.png', False),
                                        (192, 'icon-192.png', False), (512, 'icon-512.png', False)]:
                page.set_viewport_size({'width': size, 'height': size})
                page.set_content(icon_html(svg if rounded else square, rounded))
                page.screenshot(path=str(ROOT / name), omit_background=rounded)
                print('icon', name)
            og = browser.new_page(viewport={'width': 1200, 'height': 630})
            og.goto(BASE + '_og.html', wait_until='networkidle')
            og.wait_for_timeout(600)
            png = og.screenshot(type='png')
            Image.open(io.BytesIO(png)).convert('RGB').save(ROOT / 'assets' / 'og-image.jpg', 'JPEG', quality=86, optimize=True, progressive=True)
            print('og-image.jpg')
            browser.close()
    finally:
        (ROOT / '_og.html').unlink(missing_ok=True)


if __name__ == '__main__':
    main()
