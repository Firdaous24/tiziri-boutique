"""Portfolio mockups (1600×1000 PNG) from screenshots of the live site.

    python tools/make_mockups.py                                             # live site
    python tools/make_mockups.py http://127.0.0.1:8791/tiziri-boutique/ docs   # local server, into docs/

Writes (by default into portfolio/) 01-hero.png, 02-desktop-and-mobile.png, 03-boutique.png, 04-quick-view-size-advisor.png
(the quick view open on the shop, desktop; the size advisor's answer on a product page, mobile).

The frame style (background, browser window, phone, shadows, proportions) is fixed so every
set of mockups looks the same. Layouts, in mockup pixels:
  single window : browser 1360 wide at (120, 56), 42 px bar + 1440×900 page scaled to 1360×850
  window + phone: browser 1040 wide at (86, 155) (page 1040×650), phone 324×673 at (1186, 163)
                  with a 300×649 screen = 35 px status band + 390 px wide page
Each page waits for web fonts, the images in view, the hero video and every finite CSS
animation/transition (scroll reveals, drawer slide) before it is captured. The Netlify badge
is removed, and the welcome pop-up is kept away. Dialogs are opened as a visitor would (hover, click).
"""
import base64
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'portfolio'
FONT = Path(__file__).resolve().parent / 'fonts' / 'inter-latin-var.woff2'
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'https://firdaous24.github.io/tiziri-boutique/').rstrip('/') + '/'
HOST = 'firdaous24.github.io/tiziri-boutique'   # address shown in the mockup's browser bar
MOBILE_H = 799           # 390×799 page under a 35 px band fills the 300×649 phone screen

# --------------------------------------------------------------------------- capture

SETTLE_JS = '''async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const inView = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < innerHeight; };
  await document.fonts.ready;
  const imgs = [...document.images].filter(inView);
  imgs.forEach((i) => { if (i.loading === 'lazy') i.loading = 'eager'; });
  await Promise.all(imgs.map((i) => Promise.race([
    (i.complete ? Promise.resolve() : new Promise((r) => { i.addEventListener('load', r, { once: true }); i.addEventListener('error', r, { once: true }); }))
      .then(() => i.decode().catch(() => {})),
    sleep(15000)])));
  if (document.querySelector('[data-hero-media]') && innerWidth >= 768) {
    for (let t = 0; t < 120 && !document.querySelector('.hero-video.is-playing'); t++) await sleep(100);
    await sleep(1800);   // video fade-in
  }
  for (let round = 0; round < 6; round++) {
    const running = document.getAnimations().filter((a) => {
      const t = a.effect && a.effect.getComputedTiming();
      return t && Number.isFinite(t.endTime) && a.playState === 'running';
    });
    if (!running.length) break;
    await Promise.race([Promise.all(running.map((a) => a.finished.catch(() => {}))), sleep(6000)]);
    await sleep(150);
  }
  await sleep(400);
}'''

CLEAN_JS = '''() => {
  document.querySelectorAll('#nl-badge-frame, [id^="nl-badge"]').forEach((e) => e.remove());
  if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur();
  const hidden = [...document.querySelectorAll('.reveal:not(.visible)')].filter((el) => {
    const r = el.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < innerHeight; }).length;
  return { badge: !!document.querySelector('#nl-badge-frame, [id^="nl-badge"]'), hiddenReveals: hidden,
           brokenImages: [...document.images].filter((i) => i.complete && !i.naturalWidth && i.getBoundingClientRect().width).length };
}'''


def quick_view(page):
    """Shop: hover the Abaya Saphir card, « Aperçu rapide », bordeaux, size M."""
    card = page.locator('.card[data-slug="abaya-saphir"]')
    card.hover()
    page.wait_for_timeout(500)
    card.locator('.qv-btn').click()
    page.wait_for_selector('#quick-view[open]')
    qv = page.locator('#quick-view')
    qv.locator('label.color-opt:has(input[value="bordeaux"])').click()
    qv.locator('label.size-opt:has(input[value="M"])').click()
    page.wait_for_timeout(700)


def size_advisor(page):
    """Product page: « Trouver ma taille » with its defaults (165 cm, 62 kg, « juste »), answer shown."""
    page.click('[data-open-modal="size-advisor"]')
    page.wait_for_selector('#size-advisor[open]')
    page.wait_for_timeout(500)
    page.click('#size-advisor button[type="submit"]')
    page.wait_for_timeout(700)


def capture(browser, path, mobile=False, scroll_to=None, offset=130, action=None):
    """Screenshot one page at 1440×900 (desktop) or 390×MOBILE_H (mobile), 2× density."""
    size = {'width': 390, 'height': MOBILE_H} if mobile else {'width': 1440, 'height': 900}
    ctx = browser.new_context(viewport=size, device_scale_factor=2, is_mobile=mobile, has_touch=mobile, locale='fr-FR')
    ctx.add_init_script("try { localStorage.setItem('tiziri-popup-v1', '1'); } catch (e) {}")   # no welcome pop-up
    page = ctx.new_page()
    page.goto(BASE + path, wait_until='networkidle')
    page.add_style_tag(content='#nl-badge-frame, [id^="nl-badge"] { display: none !important; }')
    page.evaluate(SETTLE_JS)
    if scroll_to:  # put this element `offset` px below the top, header showing
        page.evaluate('''(sel) => { const el = document.querySelector(sel);
            window.scrollTo({ top: el.getBoundingClientRect().top + scrollY - OFFSET, behavior: 'instant' }); }'''.replace('OFFSET', str(offset)), scroll_to)
        page.wait_for_timeout(300)
        page.evaluate("document.getElementById('site-header').classList.remove('is-hidden')")
        page.evaluate(SETTLE_JS)
    if action:
        action(page)
        page.evaluate(SETTLE_JS)
    state = page.evaluate(CLEAN_JS)
    page.wait_for_timeout(300)
    if state['badge'] or state['hiddenReveals'] or state['brokenImages']:
        print(f'  warning {path or "index"} {"mobile" if mobile else "desktop"}: {state}')
    png = page.screenshot()
    ctx.close()
    return png


def data_url(png):
    return 'data:image/png;base64,' + base64.b64encode(png).decode()


def top_color(png):
    """Average colour of the page's top 3 CSS px: the phone status band takes it on."""
    im = Image.open(io.BytesIO(png)).convert('RGB')
    r, g, b = [round(c) for c in im.crop((0, 0, im.width, 6)).resize((1, 1), Image.BOX).getpixel((0, 0))]
    light = 0.299 * r + 0.587 * g + 0.114 * b > 150
    return f'rgb({r},{g},{b})', ('#000' if light else '#fff')

# --------------------------------------------------------------------------- frames

CSS = '''
@font-face { font-family: 'Inter'; src: url(FONT_URL) format('woff2'); font-weight: 100 900; }
* { margin: 0; padding: 0; box-sizing: border-box; }
body { width: 1600px; height: 1000px; overflow: hidden; position: relative;
  background: radial-gradient(ellipse 920px 829px at 1424px 913px, rgb(219,228,237), rgba(219,228,237,0)),
              radial-gradient(ellipse 667px 667px at 256px 121px, rgb(236,230,215), rgba(236,230,215,0)),
              rgb(241,241,240); }
.win { position: absolute; border-radius: 13px; overflow: hidden; background: #fff;
  box-shadow: 0 29px 51px 26px rgba(15,23,42,.108), 0 15px 25px -1px rgba(15,23,42,.153), 0 0 0 1px rgba(15,23,42,.09); }
.win .bar { position: relative; height: 42px; background: #F7F8FA; border-bottom: 1px solid #DCDFE3; }
.win .dot { position: absolute; top: 14.5px; width: 12px; height: 12px; border-radius: 50%; }
.win .url { position: absolute; top: 8px; left: 50%; width: 520px; margin-left: -260px; height: 26px; border-radius: 13px;
  background: #ECEFF3; display: flex; align-items: center; justify-content: center; gap: 8px;
  font: 400 13.3px/1 'Inter', sans-serif; color: #4B5565; padding-bottom: 1px; }
.win .url svg { flex: none; margin-top: -2px; }
.win > img { display: block; width: 100%; }
.phone { position: absolute; width: 324px; height: 673px; border-radius: 51px; background: #111418;
  box-shadow: inset 0 0 0 1px #31373E, inset 0 0 0 2px #282D35, 0 38px 64px 4px rgba(15,23,42,.246), 0 10px 24px rgba(15,23,42,.167); }
.phone .btn { position: absolute; width: 3px; background: #1C2128; }
.phone .btn.l { left: -3px; border-radius: 2px 0 0 2px; }
.phone .btn.r { right: -3px; border-radius: 0 2px 2px 0; }
.phone .screen { position: absolute; inset: 12px; border-radius: 39px; overflow: hidden; }
.phone .status { position: relative; height: 35px; }
.phone .time { position: absolute; left: 30px; top: 11px; font: 600 13.5px/1 'Inter', sans-serif; letter-spacing: .1px; }
.phone .island { position: absolute; top: 9px; left: 50%; width: 91px; margin-left: -45.5px; height: 26px; border-radius: 13px; background: #050608; }
.phone .status svg { position: absolute; }
.phone .screen > img { display: block; width: 100%; }
'''

LOCK = ('<svg width="9" height="10" viewBox="0 0 9 10"><path d="M2.1 4.6V3.1a2.4 2.4 0 0 1 4.8 0v1.5" fill="none" stroke="#8B97A5" '
        'stroke-width="1.5"/><rect y="4.3" width="9" height="5.7" rx="1.4" fill="#8B97A5"/></svg>')


def window(img, x, y, w):
    """Browser window: 42 px bar with traffic lights and URL pill, then the page at width w (16:10)."""
    dots = ''.join(f'<i class="dot" style="left:{16 + 20 * i}px;background:{c}"></i>'
                   for i, c in enumerate(('#FF5F57', '#FEBC2E', '#28C840')))
    return (f'<div class="win" style="left:{x}px;top:{y}px;width:{w}px"><div class="bar">{dots}'
            f'<span class="url">{LOCK}{HOST}</span></div><img src="{img}" style="height:{round(w * 900 / 1440)}px" alt=""></div>')


def status_icons(fg):
    signal = ''.join(f'<rect x="{0.2 + 4.65 * i:.2f}" y="{11 - h}" width="2.7" height="{h}" rx=".8"/>' for i, h in enumerate((4, 6, 8.2, 11)))
    wifi = ('<path d="M6.5 8.9 4.6 6.9a2.7 2.7 0 0 1 3.8 0Z"/>'
            '<path d="M2.6 4.9a5.5 5.5 0 0 1 7.8 0" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'
            '<path d="M.8 2.9a8.1 8.1 0 0 1 11.4 0" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>')
    battery = ('<rect x=".5" y=".5" width="21" height="10" rx="3" fill="none" stroke="currentColor" stroke-opacity=".4"/>'
               '<rect x="2" y="2" width="16.5" height="7" rx="1.6"/><path d="M23 3.6v3.8a2 2 0 0 0 0-3.8Z" fill-opacity=".45"/>')
    return (f'<svg style="left:209px;top:12px" width="17" height="11" fill="{fg}">{signal}</svg>'
            f'<svg style="left:231px;top:12.5px;color:{fg}" width="13" height="10" fill="{fg}">{wifi}</svg>'
            f'<svg style="left:251px;top:12px;color:{fg}" width="25" height="11" fill="{fg}">{battery}</svg>')


def phone(img, band, fg, x, y):
    """Phone: 324×673 body, side buttons, 300×649 screen with a 35 px status band and the island."""
    buttons = ('<i class="btn l" style="top:150px;height:34px"></i><i class="btn l" style="top:200px;height:58px"></i>'
               '<i class="btn r" style="top:190px;height:84px"></i>')
    return (f'<div class="phone" style="left:{x}px;top:{y}px">{buttons}<div class="screen" style="background:{band}">'
            f'<div class="status" style="color:{fg}"><span class="time">9:41</span><span class="island"></span>{status_icons(fg)}</div>'
            f'<img src="{img}" alt=""></div></div>')


def single(desktop_png):
    return window(data_url(desktop_png), 120, 56, 1360)


def duo(desktop_png, mobile_png):
    band, fg = top_color(mobile_png)
    return window(data_url(desktop_png), 86, 155, 1040) + phone(data_url(mobile_png), band, fg, 1186, 163)


def render(browser, body, name):
    font = 'data:font/woff2;base64,' + base64.b64encode(FONT.read_bytes()).decode()
    page = browser.new_page(viewport={'width': 1600, 'height': 1000}, device_scale_factor=1)
    page.set_content(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS.replace("FONT_URL", font)}</style></head><body>{body}</body></html>')
    page.evaluate('async () => { await document.fonts.ready; await Promise.all([...document.images].map((i) => i.decode())); }')
    png = page.screenshot()
    page.close()
    if name:
        path = OUT / name
        path.write_bytes(png)
        print(f'saved {path}  {Image.open(path).size}  {path.stat().st_size / 1e6:.2f} MB')
    return png


def main():
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--disable-lcd-text'])  # grayscale text antialiasing
        home = capture(b, '')
        home_m = capture(b, '', mobile=True)
        shop = capture(b, 'boutique.html', scroll_to='.cat-tabs', offset=104)
        qv = capture(b, 'boutique.html', scroll_to='.card[data-slug="abaya-saphir"]', offset=180, action=quick_view)
        adv_m = capture(b, 'produit-robe-celeste.html', mobile=True, action=size_advisor)
        render(b, single(home), '01-hero.png')
        render(b, duo(home, home_m), '02-desktop-and-mobile.png')
        render(b, single(shop), '03-boutique.png')
        render(b, duo(qv, adv_m), '04-quick-view-size-advisor.png')
        b.close()


if __name__ == '__main__':
    main()
