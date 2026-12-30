"""End-to-end checks of the shop in real browsers: pages, filters, cart, wishlist, search, quick view,
colour swatches, complete-the-look, recently viewed, size advisor, sticky bar, reviews, stock alerts,
mega menu, lookbook hotspots, checkout (zones, promo codes, gift wrap, WhatsApp message preview), order
tracking, welcome pop-up, demo forms, call/WhatsApp preview buttons, menu, blocked storage and reduced motion.

The site is served from /tiziri-boutique/ (as on GitHub Pages), so run the server from the folder
that contains the project folder, named tiziri-boutique:

    python -m http.server 8791 --bind 127.0.0.1      # in another terminal, from the parent folder
    python tools/qa_flow.py                           # all browsers
    python tools/qa_flow.py --browser webkit --base https://firdaous24.github.io/tiziri-boutique/ --live

Demo site: every form must succeed without sending anything. Any request that is not a GET to the
site itself (a form POST, another host) is recorded and fails the test. With --live only the page
checks run. Exit code 1 on any failure.
"""
import argparse
import re
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')

ap = argparse.ArgumentParser()
ap.add_argument('--browser', choices=['chromium', 'firefox', 'webkit'], action='append')
ap.add_argument('--base', default='http://127.0.0.1:8791/tiziri-boutique/')
ap.add_argument('--live', action='store_true', help='read-only checks against a deployed site')
args = ap.parse_args()
BASE = args.base if args.base.endswith('/') else args.base + '/'
BROWSERS = args.browser or ['chromium', 'firefox', 'webkit']
PAGES = ['index', 'boutique', 'produit-abaya-nour', 'produit-etole-douceur', 'produit-abaya-saphir', 'lookbook', 'a-propos',
         'contact', 'faq', 'favoris', 'commande', 'mentions', '404', 'produit-kimono-sable', 'produit-robe-lin', 'recherche',
         'suivi', 'journal', 'journal-abaya-au-bureau', 'journal-couleurs-saison', 'journal-entretien-matieres']
NOTE = 'Site de démonstration : la commande n’est transmise à personne et aucun article ne sera livré.'
ORIGIN = '/'.join(BASE.split('/')[:3]) + '/'
DESKTOP_NAV = 1200        # desktop navigation (mega menu, labels) from this width
SHOP_DRAWER = 1100        # shop filters become a drawer below this width

failures = []


def check(cond, label):
    print(('  ok   ' if cond else '  FAIL ') + label)
    if not cond:
        failures.append(label)


def new_ctx(browser, name, width, popup=False, **extra):
    mobile = width < 700
    opts = dict(viewport={'width': width, 'height': 844 if mobile else 900}, device_scale_factor=2 if mobile else 1)
    if mobile and name != 'firefox':
        opts.update(has_touch=True)
    if mobile and name == 'chromium':
        opts.update(is_mobile=True)
    opts.update(extra)
    ctx = browser.new_context(**opts)
    ctx.sent = []     # anything that would send data: non-GET requests, other hosts
    ctx.errors = []

    def on_request(req):
        if req.url.startswith(('data:', 'blob:', 'about:')):
            return
        if req.method != 'GET' or not req.url.startswith(ORIGIN):
            ctx.sent.append(f'{req.method} {req.url}')
    ctx.on('request', on_request)
    # Record any attempt to open another window (the WhatsApp preview must open nothing)
    ctx.add_init_script('window.__wa = []; window.open = function (u) { window.__wa.push(String(u)); return null; };')
    if not popup:   # keep the welcome pop-up out of the way, except in its own test
        ctx.add_init_script("try { if (!localStorage.getItem('tiziri-popup-v1')) localStorage.setItem('tiziri-popup-v1', '1'); } catch (e) {}")
    return ctx


def page_of(ctx):
    page = ctx.new_page()
    page.on('pageerror', lambda e: ctx.errors.append(f'pageerror: {e}'))
    page.on('console', lambda m: m.type == 'error' and 'favicon' not in m.text and ctx.errors.append(f'console: {m.text}'))
    page.on('response', lambda r: r.status >= 400 and not r.url.endswith('404-not-there.html') and ctx.errors.append(f'HTTP {r.status} {r.url}'))
    return page


def url(slug):
    return BASE + ('' if slug == 'index' else f'{slug}.html')


def visible_cards(page, grid='[data-shop-grid]'):
    return page.evaluate(f"[...document.querySelectorAll('{grid} .card')].filter(c => !c.hidden).map(c => c.dataset.slug)")


def cart_count(page):
    return int(page.locator('[data-cart-count]').first.inner_text() or 0)


def norm(s):
    return s.replace(' ', ' ').replace('\xa0', ' ').strip()


def is_open(page, dlg_id):
    return page.evaluate(f"!!document.getElementById('{dlg_id}') && document.getElementById('{dlg_id}').open")


def set_range(page, sel, v):
    page.eval_on_selector(sel, '(e, v) => { e.value = v; e.dispatchEvent(new Event("input", { bubbles: true })); }', v)


def pages_sweep(browser, name, width):
    ctx = new_ctx(browser, name, width)
    page = page_of(ctx)
    for slug in PAGES:
        page.goto(url(slug), wait_until='load')
        page.wait_for_timeout(300)
        h = page.evaluate('document.documentElement.scrollHeight')
        for y in range(0, h, 700):
            page.evaluate(f'window.scrollTo(0, {y})')
            page.wait_for_timeout(40)
        page.wait_for_timeout(300)
        over = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
        check(over <= 0, f'{name} {width} {slug}: no horizontal scroll ({over}px)')
        odd = page.evaluate("""[...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))
          .filter(h => /^[a-z][a-z0-9+.-]*:/i.test(h) && !h.startsWith('https://www.openstreetmap.org/'))""")
        check(not odd, f'{name} {width} {slug}: only local links (and the map) {odd[:3]}')
        check(page.locator('.wa-float.is-preview').count() == 1, f'{name} {width} {slug}: WhatsApp button in preview mode')
    # header: nothing overlaps the centred logo
    page.goto(url('boutique'), wait_until='load')
    gap = page.evaluate("""() => { const r = (s) => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').map(e => e.getBoundingClientRect());
      const l = r('.logo')[0]; const left = Math.max(...r('.header-start .burger, .header-start .hdr-search-m, .main-nav ul').map(b => b.right));
      const right = Math.min(...r('.header-actions > *').map(b => b.left));
      return Math.min(l.left - left, right - l.right); }""")
    check(gap >= 8, f'{name} {width} header: logo clear of nav and actions ({round(gap)}px)')
    check(not ctx.errors, f'{name} {width}: no console errors / failed requests {ctx.errors[:4]}')
    ctx.close()


def shop_tests(browser, name, width):
    ctx = new_ctx(browser, name, width)
    page = page_of(ctx)
    page.goto(url('boutique'), wait_until='load')
    check(len(visible_cards(page)) == 20, f'{name} {width} shop: 20 pieces')
    page.click('[data-cat-tab="robes"]')
    check(len(visible_cards(page)) == 4 and 'categorie=robes' in page.url, f'{name} {width} shop: Robes tab -> 4, URL updated')
    if width < SHOP_DRAWER:
        page.click('[data-filters-open]')
        page.wait_for_timeout(700)
        check(page.locator('#filters').is_visible() and 'is-open' in page.get_attribute('#filters', 'class'), f'{name} {width} shop: filters drawer opens')
    page.click('label.chip:has(input[value="XS"])')
    check(len(visible_cards(page)) == 4, f'{name} {width} shop: Robes + XS -> 4')
    if width < SHOP_DRAWER:
        page.click('.filters-apply')
        page.wait_for_timeout(700)
    page.click('[data-cat-tab="all"]')
    check(sorted(visible_cards(page)) == sorted(['robe-celeste', 'robe-plume', 'robe-lin', 'robe-dune', 'ensemble-azur', 'ensemble-cape', 'ensemble-safran']),
          f'{name} {width} shop: XS across all -> 7')
    check(page.locator('.af-pill').count() == 1, f'{name} {width} shop: active filter pill shown')
    page.click('.af-pill')
    check(len(visible_cards(page)) == 20, f'{name} {width} shop: pill removes filter')
    page.select_option('[data-sort]', 'prix-asc')
    prices = page.evaluate("[...document.querySelectorAll('[data-shop-grid] .card')].filter(c => !c.hidden).map(c => +c.dataset.price)")
    check(prices == sorted(prices) and prices[0] == 290, f'{name} {width} shop: sort by price ascending')
    page.goto(url('boutique') + '?couleur=bleu', wait_until='load')
    check(sorted(visible_cards(page)) == ['abaya-indigo', 'abaya-saphir', 'ensemble-azur'], f'{name} {width} shop: colour from URL (bleus -> 3)')
    page.goto(url('boutique') + '?couleur=vert', wait_until='load')
    check(sorted(visible_cards(page)) == ['abaya-indigo', 'etole-douceur', 'foulard-soie', 'robe-celeste'], f'{name} {width} shop: colour family from the new variants (verts -> émeraude, olive, sauge, céladon)')
    page.goto(url('boutique') + '?categorie=accessoires&tri=prix-desc', wait_until='load')
    v = visible_cards(page)
    check(len(v) == 4 and v[0] == 'creoles-lune', f'{name} {width} shop: category + sort from URL')
    page.goto(url('boutique') + '?prix-min=1400', wait_until='load')
    check(sorted(visible_cards(page)) == ['abaya-dentelle', 'abaya-indigo', 'ensemble-cape'], f'{name} {width} shop: price filter from URL')
    page.goto(url('boutique') + '?taille=XS&prix-max=350', wait_until='load')
    check(page.locator('[data-shop-empty]').is_visible(), f'{name} {width} shop: empty state')
    page.locator('[data-shop-empty] [data-filters-reset]').click()
    check(len(visible_cards(page)) == 20, f'{name} {width} shop: reset from empty state')
    # colour swatches on a card change its photos and links
    card = page.locator('.card[data-slug="robe-celeste"]')
    card.scroll_into_view_if_needed()
    card.locator('.sw-btn[data-swatch="rose"]').click()
    page.wait_for_timeout(700)
    src = card.locator('.card-img-1').get_attribute('src') or ''
    check('celeste-rose' in src and card.locator('.sw-btn[data-swatch="rose"]').get_attribute('aria-pressed') == 'true'
          and 'couleur=rose' in (card.locator('.card-link').get_attribute('href') or '') and 'Rose' in card.locator('[data-sw-label]').inner_text(),
          f'{name} {width} card swatch: photos, link and label follow the colour')
    check(not ctx.errors, f'{name} {width} shop: no errors {ctx.errors[:3]}')
    ctx.close()


def product_cart_tests(browser, name, width):
    ctx = new_ctx(browser, name, width)
    page = page_of(ctx)
    page.goto(url('produit-abaya-nour'), wait_until='load')
    page.click('[data-add-btn]')
    check(page.locator('[data-size-error]').is_visible() and cart_count(page) == 0, f'{name} {width} pdp: size required')
    # sold-out size: selectable, the button becomes a stock alert
    page.click('label.size-opt:has(input[value="XL"])')
    check('is-alert' in (page.get_attribute('[data-add-btn]', 'class') or '') and 'prévenir' in page.inner_text('[data-add-btn]').lower(),
          f'{name} {width} pdp: sold-out size turns the button into "Me prévenir"')
    page.click('[data-add-btn]')
    page.wait_for_timeout(500)
    check(is_open(page, 'stock-alert') and page.input_value('#st-size') == 'XL' and cart_count(page) == 0,
          f'{name} {width} stock alert: dialog opens with the size chosen, nothing added')
    page.click('#stock-form button[type="submit"]')
    check(page.locator('#stock-form .field.has-error').count() == 1 and not ctx.sent, f'{name} {width} stock alert: e-mail required')
    page.fill('#st-email', 'amina@example.com')
    page.click('#stock-form button[type="submit"]')
    page.wait_for_timeout(600)
    check(page.locator('#stock-form .form-success').is_visible() and 'démonstration' in page.inner_text('#stock-form .form-success')
          and not ctx.sent, f'{name} {width} stock alert: demo success, nothing sent {ctx.sent[:2]}')
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)
    page.click('label.size-opt:has(input[value="M"])')
    check('M' in page.inner_text('[data-stock-text]') and 'is-alert' not in (page.get_attribute('[data-add-btn]', 'class') or ''),
          f'{name} {width} pdp: stock line follows size, button back to normal')
    page.click('[data-add-btn]')
    if width >= DESKTOP_NAV:     # on a phone the photo is off-screen when the button is tapped: only the badge moves
        try:
            page.wait_for_selector('.fly-ghost', state='attached', timeout=700)
            ghost = True
        except Exception:
            ghost = False
        page.wait_for_timeout(1100)
        check(ghost and page.locator('.fly-ghost').count() == 0, f'{name} {width} pdp: photo flies to the bag, then is removed')
    else:
        page.wait_for_timeout(1150)
        check('is-bumping' in (page.get_attribute('#bag-btn', 'class') or ''), f'{name} {width} pdp: bag icon bounces')
    check(cart_count(page) == 1 and not is_open(page, 'cart') and page.locator('[data-toast-action]').is_visible(),
          f'{name} {width} pdp: added (badge 1), drawer stays closed, toast offers "Voir le panier"')
    page.click('[data-toast-action]')
    page.wait_for_timeout(800)
    check(is_open(page, 'cart'), f'{name} {width} cart: toast action opens the drawer')
    page.click('.cart-item [data-qty="1"]')
    check(page.inner_text('.cart-item .qty-val') == '2' and '2' in page.inner_text('[data-cart-subtotal]').replace(' ', ''), f'{name} {width} cart: quantity +')
    check('offerte' in page.inner_text('[data-ship-text]').lower(), f'{name} {width} cart: free-shipping meter reached')
    page.click('.cart-item [data-qty="-1"]')
    check(page.inner_text('.cart-item .qty-val') == '1', f'{name} {width} cart: quantity -')
    page.keyboard.press('Escape')
    page.wait_for_timeout(700)
    check(not is_open(page, 'cart'), f'{name} {width} cart: Escape closes drawer')
    page.click('[data-open-size-guide]')
    page.wait_for_timeout(400)
    check(is_open(page, 'size-guide'), f'{name} {width} pdp: size guide opens')
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)
    check(not is_open(page, 'size-guide'), f'{name} {width} pdp: size guide closes')
    page.locator('[data-zoom]').first.click()
    page.wait_for_timeout(300)
    check(is_open(page, 'lightbox'), f'{name} {width} pdp: lightbox opens')
    page.keyboard.press('ArrowRight')
    check('2 / 3' in page.inner_text('.lb-caption'), f'{name} {width} pdp: lightbox next image')
    page.keyboard.press('Escape')
    # cart persists across pages; one-size product adds directly
    page.goto(url('produit-etole-douceur'), wait_until='load')
    check(cart_count(page) == 1, f'{name} {width} cart: kept across pages (localStorage)')
    page.click('label.color-opt:has(input[value="olive"])')
    page.wait_for_timeout(400)
    check('olive' in page.inner_text('[data-color-name]').lower() and 'etole-olive' in (page.locator('.g-img').first.get_attribute('src') or ''),
          f'{name} {width} pdp: colour choice swaps the photos')
    page.click('[data-add-btn]')
    page.wait_for_timeout(900)
    check(cart_count(page) == 2, f'{name} {width} cart: one-size product added without choosing')
    page.click('#bag-btn')
    page.wait_for_timeout(700)
    variants = page.evaluate("[...document.querySelectorAll('.cart-item .ci-variant')].map(e => e.textContent)")
    check(any('Olive' in v and 'Taille unique' in v for v in variants), f'{name} {width} cart: colour and size shown')
    page.locator('.cart-item [data-remove]').first.click()
    page.wait_for_timeout(600)
    check(cart_count(page) == 1, f'{name} {width} cart: remove line')
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)
    # wishlist
    page.goto(url('boutique'), wait_until='load')
    page.locator('.card [data-wish]').first.click()
    check(page.inner_text('[data-wish-count]') == '1', f'{name} {width} wish: heart counts')
    page.goto(url('favoris'), wait_until='load')
    check(page.evaluate("[...document.querySelectorAll('[data-wish-grid] .card')].filter(c => !c.hidden).length") == 1, f'{name} {width} wish: favourites page lists it')
    page.locator('[data-wish-grid] .card:not([hidden]) [data-wish]').click()
    check(page.locator('[data-wish-empty]').is_visible(), f'{name} {width} wish: removing shows empty state')
    if width >= SHOP_DRAWER:
        page.goto(url('boutique'), wait_until='load')
        card = page.locator('.card[data-slug="abaya-perle"]')
        card.scroll_into_view_if_needed()
        card.hover()
        page.wait_for_timeout(700)
        card.locator('[data-quick="S"]').click()
        page.wait_for_timeout(300)
        check(cart_count(page) == 2, f'{name} {width} cart: quick add from card')
    check(not ctx.errors, f'{name} {width} pdp/cart: no errors {ctx.errors[:3]}')
    ctx.close()


def discovery_tests(browser, name, width):
    """Search, quick view, PDP colours, complete the look, recently viewed, advisor, sticky bar, reviews."""
    ctx = new_ctx(browser, name, width)
    page = page_of(ctx)
    # --- live search
    page.goto(url('index'), wait_until='load')
    page.click('.hdr-search-d' if width >= DESKTOP_NAV else '.hdr-search-m')
    page.wait_for_timeout(500)
    check(is_open(page, 'search') and page.evaluate("document.activeElement.id") == 'search-input', f'{name} {width} search: opens, input focused')
    page.keyboard.type('satin')
    page.wait_for_timeout(700)
    opts = page.locator('#search-list .search-opt')
    n = opts.count()
    rich = page.evaluate("[...document.querySelectorAll('#search-list .search-opt')].every(o => o.querySelector('img') && o.querySelector('.so-name') && /MAD/.test(o.querySelector('.so-price').textContent))")
    check(n >= 5 and rich, f'{name} {width} search: suggestions with image, name and price ({n})')
    page.keyboard.press('ArrowDown')
    first_id = opts.first.get_attribute('id')
    check(page.get_attribute('#search-input', 'aria-activedescendant') == first_id and opts.first.get_attribute('aria-selected') == 'true',
          f'{name} {width} search: arrow keys move the active option')
    page.fill('#search-input', 'zzqx')
    page.wait_for_timeout(600)
    check(page.locator('[data-search-empty]').is_visible() and 'Aucun résultat' in page.inner_text('[data-search-empty]'), f'{name} {width} search: "Aucun résultat" state')
    page.fill('#search-input', 'kimono')
    page.wait_for_timeout(600)
    page.keyboard.press('Enter')
    page.wait_for_url('**/recherche.html?q=kimono*', timeout=5000)
    page.wait_for_timeout(800)
    res = visible_cards(page, '[data-results-grid]')
    check({'kimono-nuit', 'kimono-or', 'kimono-sable'} <= set(res) and 'résultat' in page.inner_text('[data-results-count]'),
          f'{name} {width} search: Enter opens the results page ({len(res)} results)')
    page.goto(url('recherche') + '?q=zzqx', wait_until='load')
    page.wait_for_timeout(600)
    check(page.locator('[data-results-empty]').is_visible() and not visible_cards(page, '[data-results-grid]')
          and 'Aucun résultat' in page.text_content('[data-results-empty] .shop-empty-title')
          and not page.evaluate("document.documentElement.classList.contains('res-pending')"), f'{name} {width} search page: empty state')
    page.click('.hdr-search-d' if width >= DESKTOP_NAV else '.hdr-search-m')
    page.wait_for_timeout(400)
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)
    check(not is_open(page, 'search'), f'{name} {width} search: Escape closes')
    # --- quick view
    page.goto(url('boutique'), wait_until='load')
    card = page.locator('.card[data-slug="abaya-saphir"]')
    card.scroll_into_view_if_needed()
    card.hover()
    page.wait_for_timeout(500)
    card.locator('.qv-btn').click()
    page.wait_for_timeout(900)
    qv = page.locator('#quick-view')
    check(is_open(page, 'quick-view') and qv.locator('[data-qv-name]').inner_text() == 'Abaya Saphir'
          and qv.locator('input[name="qv-couleur"]').count() == 2 and qv.locator('.qv-thumb').count() == 3,
          f'{name} {width} quick view: opens with gallery, colours and sizes')
    qv.locator('label.color-opt:has(input[value="bordeaux"])').click()
    page.wait_for_timeout(400)
    check('saphir-bordeaux' in (qv.locator('[data-qv-img]').get_attribute('src') or ''), f'{name} {width} quick view: colour swaps the photo')
    qv.locator('[data-qv-add]').click()
    check(qv.locator('[data-qv-size-error]').is_visible() and cart_count(page) == 0, f'{name} {width} quick view: size required')
    qv.locator('label.size-opt:has(input[value="M"])').click()
    qv.locator('[data-qv-add]').click()
    page.wait_for_timeout(1000)
    item = page.evaluate("JSON.parse(localStorage.getItem('tiziri-cart-v1') || '[]')[0] || {}")
    check(cart_count(page) == 1 and not is_open(page, 'quick-view') and item.get('color') == 'bordeaux' and item.get('size') == 'M',
          f'{name} {width} quick view: added in bordeaux, M; dialog closed')
    # --- product page colours from the URL
    page.goto(url('produit-abaya-saphir'), wait_until='load')
    page.click('label.color-opt:has(input[value="bordeaux"])')
    page.wait_for_timeout(500)
    check('saphir-bordeaux' in (page.locator('.g-img').first.get_attribute('src') or '') and 'couleur=bordeaux' in page.url
          and page.text_content('[data-color-name]') == 'Bordeaux', f'{name} {width} pdp: colour swaps the gallery and the URL')
    page.goto(url('produit-abaya-saphir') + '?couleur=bordeaux', wait_until='load')
    check(page.is_checked('input[name="couleur"][value="bordeaux"]') and 'saphir-bordeaux' in (page.locator('.g-img').first.get_attribute('src') or ''),
          f'{name} {width} pdp: ?couleur= opens the right colour')
    # --- size advisor
    page.goto(url('produit-robe-celeste'), wait_until='load')
    page.click('[data-open-modal="size-advisor"]')
    page.wait_for_timeout(500)
    page.click('#size-advisor button[type="submit"]')
    page.wait_for_timeout(300)
    check(page.inner_text('[data-adv-size]') == 'M', f'{name} {width} advisor: 165 cm, 62 kg, juste -> M')
    page.click('[data-adv-retry]')
    set_range(page, '#sa-height', 160)
    set_range(page, '#sa-weight', 50)
    page.click('label.fit-card:has(input[value="ample"])')
    check('160 cm' in page.inner_text('[data-out="cm"]'), f'{name} {width} advisor: sliders show their value')
    page.click('#size-advisor button[type="submit"]')
    page.wait_for_timeout(300)
    check(page.inner_text('[data-adv-size]') == 'M', f'{name} {width} advisor: 160 cm, 50 kg, ample -> M (S + 1)')
    page.click('[data-adv-apply]')
    page.wait_for_timeout(500)
    check(not is_open(page, 'size-advisor') and page.is_checked('input[name="taille"][value="M"]') and page.text_content('[data-size-name]') == 'M',
          f'{name} {width} advisor: suggested size is selected')
    # --- reviews (sample, clearly labelled) and the review form
    check(page.inner_text('.rev-badge').strip().lower() == 'avis exemples' and page.locator('.rev').count() == page.locator('.rev .rev-tag').count() > 0,
          f'{name} {width} reviews: labelled "Avis exemples", every review tagged')
    ld = ' '.join(page.locator('script[type="application/ld+json"]').all_inner_texts())
    check('aggregateRating' not in ld and '"review"' not in ld, f'{name} {width} reviews: no sample reviews in JSON-LD')
    page.locator('#avis').scroll_into_view_if_needed()
    page.click('[data-rev-filter="4"]')
    vis = page.evaluate("[...document.querySelectorAll('.rev')].filter(r => !r.hidden).map(r => r.dataset.rating)")
    check(vis and all(r == '4' for r in vis) and '4 étoiles' in page.inner_text('[data-rev-count]'), f'{name} {width} reviews: filter by rating')
    page.click('.rev-toolbar [data-rev-filter="all"]')
    check(page.evaluate("[...document.querySelectorAll('.rev')].every(r => !r.hidden)"), f'{name} {width} reviews: show all again')
    page.click('[data-open-modal="review-dialog"]')
    page.wait_for_timeout(500)
    page.click('#review-form button[type="submit"]')
    check(page.locator('#review-form .has-error').count() >= 3 and not ctx.sent,
          f'{name} {width} review form: note, name and text required')
    page.locator('#review-form .rate-star').nth(3).click()
    check(page.get_attribute('#review-form .rate', 'data-value') == '4', f'{name} {width} review form: star picker')
    page.fill('#r-name', 'Hiba')
    page.fill('#r-text', 'Très belle robe, le satin tombe parfaitement.')
    page.click('#review-form button[type="submit"]')
    page.wait_for_timeout(600)
    check(page.locator('#review-form .form-success').is_visible() and 'démonstration' in page.inner_text('#review-form .form-success')
          and not ctx.sent, f'{name} {width} review form: demo success, nothing sent {ctx.sent[:2]}')
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)
    # --- complete the look
    page.locator('[data-bundle-add]').scroll_into_view_if_needed()
    before = cart_count(page)
    page.click('[data-bundle-add]')
    check(page.locator('[data-bundle-error]').is_visible() and cart_count(page) == before, f'{name} {width} bundle: sizes required')
    page.select_option('#b-size-robe-celeste', 'M')
    page.select_option('#b-size-kimono-sable', 'M')
    check('2 187' in norm(page.inner_text('[data-bundle-price]')) and '243' in page.inner_text('[data-bundle-save]'), f'{name} {width} bundle: look price with 10 % off')
    page.click('[data-bundle-add]')
    page.wait_for_timeout(1100)
    check(cart_count(page) == before + 3, f'{name} {width} bundle: 3 pieces added in one click')
    page.click('#bag-btn')
    page.wait_for_timeout(700)
    check(page.locator('[data-cart-bundle-row]').is_visible() and '243' in page.inner_text('[data-cart-bundle]')
          and page.locator('.cart-item .ci-bundle:not([hidden])').count() == 3, f'{name} {width} bundle: discount row in the cart')
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)
    # --- sticky add-to-cart bar (mobile only)
    sticky = page.locator('[data-sticky-atc]')
    if width <= 900:
        page.goto(url('produit-robe-plume'), wait_until='load')
        check('is-on' not in (sticky.get_attribute('class') or '') and sticky.get_attribute('inert') is not None, f'{name} {width} sticky bar: hidden at the top')
        page.click('.pdp-rating')      # a jump past the button
        page.wait_for_timeout(700)
        check('is-on' in (sticky.get_attribute('class') or '') and sticky.get_attribute('inert') is None, f'{name} {width} sticky bar: shown once the button is out of view')
        page.click('[data-sticky-add]')
        page.wait_for_timeout(900)
        check(page.locator('[data-size-error]').is_visible(), f'{name} {width} sticky bar: asks for the size first')
        page.click('label.size-opt:has(input[value="S"])')
        page.evaluate('window.scrollTo(0, document.documentElement.scrollHeight)')
        page.wait_for_timeout(700)
        n0 = cart_count(page)
        page.click('[data-sticky-add]')
        page.wait_for_timeout(900)
        check(cart_count(page) == n0 + 1 and 'S' in page.inner_text('[data-sticky-size]'), f'{name} {width} sticky bar: adds the chosen size')
    else:
        check(sticky.evaluate('e => getComputedStyle(e).display') == 'none', f'{name} {width} sticky bar: not on desktop')
    # --- recently viewed
    page.goto(url('produit-robe-lin'), wait_until='load')
    page.goto(url('produit-kimono-sable'), wait_until='load')
    page.wait_for_timeout(1200)
    links = page.evaluate("[...document.querySelectorAll('[data-recent-list] a')].map(a => a.getAttribute('href'))")
    check(page.locator('[data-recent]').is_visible() and 'produit-robe-lin.html' in links and 'produit-kimono-sable.html' not in links,
          f'{name} {width} recently viewed: on product pages, without the current one')
    page.goto(url('boutique'), wait_until='load')
    page.wait_for_timeout(1200)
    links = page.evaluate("[...document.querySelectorAll('[data-recent-list] a')].map(a => a.getAttribute('href'))")
    check(page.locator('[data-recent]').is_visible() and links[:2] == ['produit-kimono-sable.html', 'produit-robe-lin.html'], f'{name} {width} recently viewed: on the shop page, newest first')
    page.click('[data-recent-clear]')
    check(not page.locator('[data-recent]').is_visible(), f'{name} {width} recently viewed: clear history')
    check(not ctx.errors, f'{name} {width} discovery: no errors {ctx.errors[:3]}')
    ctx.close()


def navigation_tests(browser, name, width):
    """Mega menu / mobile menu, lookbook hotspots, journal."""
    ctx = new_ctx(browser, name, width)
    page = page_of(ctx)
    page.goto(url('index'), wait_until='load')
    if width >= DESKTOP_NAV:
        page.hover('.has-mega .nav-link')
        page.wait_for_timeout(600)
        mega = page.locator('#mega')
        check(mega.is_visible() and mega.locator('a[href^="boutique.html?categorie="]').count() == 5 and mega.locator('.mega-feature img').count() == 1,
              f'{name} {width} mega menu: opens on hover with 5 categories and a featured image')
        check('mega-open' in (page.get_attribute('#site-header', 'class') or ''), f'{name} {width} mega menu: header turns solid')
        page.keyboard.press('Escape')
        page.wait_for_timeout(300)
        check(not mega.is_visible(), f'{name} {width} mega menu: Escape closes')
        page.mouse.move(700, 600)
        page.click('[data-mega-toggle]')
        page.wait_for_timeout(300)
        check(mega.is_visible() and page.get_attribute('[data-mega-toggle]', 'aria-expanded') == 'true', f'{name} {width} mega menu: chevron button opens it (keyboard/touch)')
        mega.locator('a[href="boutique.html?categorie=kimonos"]').click()
        page.wait_for_url('**/boutique.html?categorie=kimonos', timeout=5000)
        page.wait_for_timeout(300)
        check(len(visible_cards(page)) == 3, f'{name} {width} mega menu: category link filters the shop')
    else:
        page.click('#burger')
        page.wait_for_timeout(900)
        check(page.locator('#menu').is_visible() and page.locator('#menu .menu-sub a').count() == 5 and page.locator('#menu a[href="suivi.html"]').is_visible(),
              f'{name} {width} menu: category shortcuts and order tracking link')
        page.keyboard.press('Escape')
        page.wait_for_timeout(400)
    check(page.locator('.site-footer a[href="journal.html"]').count() == 1 and page.locator('.site-footer a[href="suivi.html"]').count() == 1,
          f'{name} {width} footer: links to the journal and to order tracking')
    # lookbook hotspots
    page.goto(url('lookbook'), wait_until='load')
    look = page.locator('.look-duo').first
    look.scroll_into_view_if_needed()
    page.wait_for_timeout(1800)
    dot = look.locator('.spot:not([hidden]) .spot-dot').first
    dot.click()
    page.wait_for_timeout(500)
    pop_id = dot.get_attribute('aria-controls')
    pop = page.locator(f'#{pop_id}')
    inside = page.evaluate(f"""() => {{ const p = document.getElementById('{pop_id}').getBoundingClientRect(); const f = document.getElementById('{pop_id}').closest('.look-media').getBoundingClientRect();
      return p.left >= f.left - 1 && p.right <= f.right + 1 && p.top >= f.top - 1 && p.bottom <= f.bottom + 1; }}""")
    check(dot.get_attribute('aria-expanded') == 'true' and pop.is_visible() and (pop.locator('a.spot-card').get_attribute('href') or '').startswith('produit-'),
          f'{name} {width} lookbook: hotspot opens a product card')
    check(inside, f'{name} {width} lookbook: product card stays inside the photo')
    page.keyboard.press('Escape')
    page.wait_for_timeout(300)
    check(not pop.is_visible() and dot.get_attribute('aria-expanded') == 'false', f'{name} {width} lookbook: Escape closes the card')
    dot.click()
    page.wait_for_timeout(300)
    href = pop.locator('a.spot-card').get_attribute('href')
    pop.locator('a.spot-card').click()
    page.wait_for_url(f'**/{href}', timeout=5000)
    check(page.locator('[data-product]').count() == 1, f'{name} {width} lookbook: card leads to the product page')
    # journal
    page.goto(url('journal'), wait_until='load')
    check(page.locator('.j-card').count() == 3, f'{name} {width} journal: 3 articles listed')
    page.locator('.j-title a').first.click()
    page.wait_for_load_state('load')
    page.wait_for_timeout(400)
    check(page.locator('.art-body h2').count() >= 3 and page.locator('.art-products .card').count() >= 2 and page.locator('.j-grid-2 .j-card').count() == 2,
          f'{name} {width} journal: article with sections, shoppable pieces and 2 more articles')
    check(not ctx.errors, f'{name} {width} navigation: no errors {ctx.errors[:3]}')
    ctx.close()


def fill_order(page, pickup=False, city='Rabat'):
    page.fill('#o-name', 'Salma Bennani')
    page.fill('#o-phone', '06 12 34 56 78')
    page.fill('#o-email', 'salma@example.com')
    if pickup:
        page.click('label.mode-card:has(input[value="Retrait en boutique"])')
    else:
        page.select_option('#o-city', city)
        page.fill('#o-address', '12, avenue Fal Ould Oumeir, Agdal')
    page.fill('#o-notes', 'Livraison après 18 h')


def add_from_pdp(page, slug, size):
    page.goto(url(f'produit-{slug}'), wait_until='load')
    if size:
        page.click(f'label.size-opt:has(input[value="{size}"])')
    page.click('[data-add-btn]')
    page.wait_for_timeout(1000)


def order_fields(page):
    """What a real shop would receive: the fields of the order form once the order is placed."""
    return page.evaluate("Object.fromEntries([...new FormData(document.getElementById('order-form'))].filter(([, v]) => typeof v === 'string'))")


def total_of(page):
    return norm(page.inner_text('[data-co-total]'))


def checkout_tests(browser, name, width):
    ctx = new_ctx(browser, name, width)
    page = page_of(ctx)
    page.goto(url('commande'), wait_until='load')
    check(page.locator('[data-co-empty]').is_visible(), f'{name} {width} checkout: empty cart state')
    add_from_pdp(page, 'robe-lin', 'S')
    add_from_pdp(page, 'robe-celeste', 'M')
    page.goto(url('commande'), wait_until='load')
    check(page.locator('[data-co-items] .co-item').count() == 2, f'{name} {width} checkout: summary lists items')
    check(total_of(page) == '1 580 MAD', f'{name} {width} checkout: total 690 + 890 = 1 580 MAD, delivery free ({total_of(page)})')
    page.click('[data-order-submit]')
    check(page.locator('.co-form .form-banner').is_visible() and page.locator('.field.has-error').count() >= 5 and not ctx.sent,
          f'{name} {width} checkout: empty form blocked with errors (city included)')
    page.fill('#o-phone', '12')
    page.locator('#o-phone').blur()
    check('chiffres' in page.inner_text('#o-phone-error'), f'{name} {width} checkout: phone validated')
    fill_order(page, pickup=True)
    check(not page.locator('[data-address-wrap]').is_visible() and 'retirer' in page.inner_text('[data-eta]'), f'{name} {width} checkout: pickup hides address, shows pickup date')
    page.click('label.mode-card:has(input[value="Livraison à domicile"])')
    # promo codes
    page.fill('#promo-input', 'SOLDES50')
    page.click('[data-promo-apply]')
    check('n’existe pas' in page.inner_text('[data-promo-msg]') and 'is-error' in page.get_attribute('[data-promo-msg]', 'class'), f'{name} {width} promo: unknown code rejected')
    page.fill('#promo-input', 'bienvenue10')
    page.click('[data-promo-apply]')
    check('appliqué' in page.inner_text('[data-promo-msg]') and page.locator('[data-co-promo-row]').is_visible()
          and norm(page.inner_text('[data-co-promo]')) == '−158 MAD' and total_of(page) == '1 422 MAD', f'{name} {width} promo: BIENVENUE10 -> −10 % (1 422 MAD)')
    # gift wrap
    page.check('[data-gift-toggle]', force=True)
    check(page.locator('#o-gift').is_visible() and page.locator('[data-co-gift-row]').is_visible() and total_of(page) == '1 452 MAD',
          f'{name} {width} gift: +30 MAD, card message field shown')
    page.fill('#o-gift', 'Joyeux anniversaire Lina !')
    check(page.inner_text('[data-gift-count]') == str(200 - len('Joyeux anniversaire Lina !')), f'{name} {width} gift: characters left counter')
    fill_order(page)
    check('Livraison estimée' in page.inner_text('[data-eta]') and 'Rabat' in page.inner_text('[data-co-zone]') and page.inner_text('[data-co-fee]') == 'Offerte',
          f'{name} {width} delivery: Rabat zone, estimated date, free above 1 000 MAD')
    page.click('[data-order-submit]')
    page.wait_for_timeout(1200)
    check(page.locator('[data-co-done]').is_visible(), f'{name} {width} checkout: confirmation screen')
    num = page.inner_text('[data-done-number]')
    check(bool(re.fullmatch(r'TZ-\d{6}-[A-HJ-NP-Z2-9]{4}', num)), f'{name} {width} checkout: order number {num}')
    check(page.inner_text('.done-note').strip() == NOTE, f'{name} {width} checkout: concept note text exact')
    post = order_fields(page)
    check(post.get('numero') == num and 'Robe Lin Sahel' in post.get('articles', '')
          and post.get('total') == '1 452 MAD' and post.get('canal') == 'Site' and post.get('paiement') == 'Paiement à la livraison'
          and post.get('ville') == 'Rabat' and not ctx.sent, f'{name} {width} checkout: order summary complete, nothing sent {ctx.sent[:2]}')
    check(post.get('code_promo', '').startswith('BIENVENUE10') and post.get('remise_code') == '−158 MAD' and post.get('emballage_cadeau') == 'Oui (+30 MAD)'
          and post.get('message_cadeau') == 'Joyeux anniversaire Lina !' and post.get('livraison_zone', '').endswith('(Rabat)')
          and post.get('livraison_frais') == 'Offerte' and post.get('livraison_estimee', '').startswith('Livraison estimée'),
          f'{name} {width} checkout: promo, gift and delivery in the payload')
    check(cart_count(page) == 0 and page.evaluate("localStorage.getItem('tiziri-cart-v1')") == '[]', f'{name} {width} checkout: cart cleared')
    check(page.evaluate("localStorage.getItem('tiziri-promo-v1')") in ('""', None), f'{name} {width} promo: welcome code used once')
    # order tracking
    page.click('[data-done-track]')
    page.wait_for_url('**/suivi.html?numero=*', timeout=5000)
    page.wait_for_timeout(600)
    check(page.locator('[data-track-result]').is_visible() and page.inner_text('[data-track-no]') == num and page.inner_text('[data-track-status]') == 'Commande reçue'
          and page.locator('.timeline li').count() == 5 and page.locator('.timeline li.is-current').count() == 1,
          f'{name} {width} tracking: order found, status timeline')
    check(page.locator('.track-demo .rev-badge').inner_text().strip().lower() == 'démo', f'{name} {width} tracking: labelled as a demo')
    page.evaluate("""() => { const l = JSON.parse(localStorage.getItem('tiziri-orders-v1')); l[0].date = new Date(Date.now() - 10 * 60000).toISOString(); localStorage.setItem('tiziri-orders-v1', JSON.stringify(l)); }""")
    page.reload(wait_until='load')
    page.wait_for_timeout(500)
    check(page.inner_text('[data-track-status]') == 'Remise au livreur' and page.locator('.timeline li.is-done').count() == 3,
          f'{name} {width} tracking: status advances with time')
    page.fill('#t-number', 'ABC')
    page.click('[data-track-form] button[type="submit"]')
    check(page.inner_text('#t-number-error') != '', f'{name} {width} tracking: number format checked')
    page.fill('#t-number', 'TZ-261212-ZZZZ')
    page.click('[data-track-form] button[type="submit"]')
    page.wait_for_timeout(300)
    check(page.locator('[data-track-missing]').is_visible() and not page.locator('[data-track-result]').is_visible(), f'{name} {width} tracking: unknown number')
    page.locator('.track-pick').first.click()
    page.wait_for_timeout(300)
    check(page.locator('[data-track-result]').is_visible(), f'{name} {width} tracking: recent orders on this device')
    # WhatsApp channel, below free shipping: zone fees, promo rules
    add_from_pdp(page, 'foulard-soie', None)
    page.goto(url('commande'), wait_until='load')
    check(page.inner_text('[data-co-fee]').startswith('dès') and total_of(page) == '320 MAD', f'{name} {width} delivery: fee "dès 25 MAD" until a city is chosen')
    fees = {}
    for city in ('Casablanca', 'Rabat', 'Marrakech', 'Agadir'):
        page.select_option('#o-city', city)
        fees[city] = total_of(page)
    check(fees == {'Casablanca': '345 MAD', 'Rabat': '355 MAD', 'Marrakech': '360 MAD', 'Agadir': '370 MAD'}, f'{name} {width} delivery: fee per zone {fees}')
    page.fill('#promo-input', 'TIZIRI100')
    page.click('[data-promo-apply]')
    check('800' in page.inner_text('[data-promo-msg]') and 'is-error' in page.get_attribute('[data-promo-msg]', 'class') and total_of(page) == '370 MAD',
          f'{name} {width} promo: TIZIRI100 needs 800 MAD')
    page.fill('#promo-input', 'LIVRAISON')
    page.click('[data-promo-apply]')
    check(total_of(page) == '320 MAD' and 'Livraison offerte' in page.inner_text('[data-co-promo]'), f'{name} {width} promo: LIVRAISON -> free delivery')
    fill_order(page)
    check(total_of(page) == '320 MAD', f'{name} {width} promo: LIVRAISON kept after choosing Rabat')
    page.click('[data-order-wa]')
    page.wait_for_timeout(1200)
    text = page.inner_text('[data-done-wa-text]') if page.locator('[data-done-wa-text]').count() else ''
    check(not page.evaluate('window.__wa') and not ctx.sent, f'{name} {width} whatsapp: preview only, nothing opened or sent')
    check('Commande n° TZ-' in text and 'Foulard Soie' in text and 'Total : 320 MAD' in text and 'Paiement à la livraison' in text
          and 'Rabat' in text and 'Code promo LIVRAISON' in text and 'Livraison estimée' in text, f'{name} {width} whatsapp: full order summary in message')
    check(page.locator('[data-co-done]').is_visible() and page.locator('[data-done-wa]').is_visible(), f'{name} {width} whatsapp: confirmation + message preview')
    post = order_fields(page)
    check(post.get('canal') == 'WhatsApp' and post.get('remise_code') == 'Livraison offerte', f'{name} {width} whatsapp: order summary for this channel')
    # TIZIRI100 above 800 MAD, bundle discount first
    add_from_pdp(page, 'abaya-perle', 'M')
    page.goto(url('commande'), wait_until='load')
    page.fill('#promo-input', 'TIZIRI100')
    page.click('[data-promo-apply]')
    page.select_option('#o-city', 'Casablanca')
    check(total_of(page) == '915 MAD' and norm(page.inner_text('[data-co-promo]')) == '−100 MAD', f'{name} {width} promo: TIZIRI100 -> −100 MAD (990 − 100 + 25 delivery)')
    check(not ctx.errors, f'{name} {width} checkout: no errors {ctx.errors[:3]}')
    ctx.close()


def popup_tests(browser, name, width):
    ctx = new_ctx(browser, name, width, popup=True)
    page = page_of(ctx)
    page.clock.install()
    page.goto(url('index'), wait_until='load')
    if width >= 900:
        page.clock.run_for(2000)
        out = "document.dispatchEvent(new MouseEvent('mouseout', { clientY: 0, relatedTarget: null, bubbles: true }))"
        page.evaluate(out)
        check(not is_open(page, 'nl-popup'), f'{name} {width} pop-up: not in the first seconds')
        page.clock.run_for(3000)
        page.evaluate(out)
        page.clock.run_for(600)
        check(is_open(page, 'nl-popup'), f'{name} {width} pop-up: exit intent opens it')
        page.click('#nl-popup .popup-no')
        page.clock.run_for(800)
        check(not is_open(page, 'nl-popup'), f'{name} {width} pop-up: "Non merci" closes it')
        page.goto(url('boutique'), wait_until='load')
        page.clock.run_for(30000)
        check(not is_open(page, 'nl-popup'), f'{name} {width} pop-up: shown once per visitor')
    else:
        page.clock.run_for(30000)
        check(not is_open(page, 'nl-popup'), f'{name} {width} pop-up: never on the first mobile page view')
        page.goto(url('boutique'), wait_until='load')
        page.clock.run_for(24000)
        check(not is_open(page, 'nl-popup'), f'{name} {width} pop-up: not before 25 s')
        page.clock.run_for(2000)
        check(is_open(page, 'nl-popup'), f'{name} {width} pop-up: after 25 s on a later page view')
        page.click('#popup-form button[type="submit"]')
        check(page.locator('#popup-form .field.has-error').count() == 1, f'{name} {width} pop-up: e-mail checked')
        page.fill('#p-email', 'yasmine@example.com')
        page.click('#popup-form button[type="submit"]')
        page.wait_for_timeout(400)
        page.clock.run_for(600)
        check(not ctx.sent and page.locator('[data-popup-code]').is_visible() and page.evaluate("localStorage.getItem('tiziri-promo-v1')") == '"BIENVENUE10"',
              f'{name} {width} pop-up: demo sign-up, code shown and saved')
        page.keyboard.press('Escape')
        page.clock.run_for(800)
        check(not is_open(page, 'nl-popup'), f'{name} {width} pop-up: Escape closes it')
        page.goto(url('produit-foulard-soie'), wait_until='load')
        page.click('[data-add-btn]')
        page.clock.run_for(1500)
        page.goto(url('commande'), wait_until='load')
        page.clock.run_for(500)
        check(page.locator('[data-co-promo-row]').is_visible() and 'BIENVENUE10' in page.inner_text('[data-co-promo-code]'), f'{name} {width} pop-up: welcome code applied at checkout')
    check(not ctx.errors, f'{name} {width} pop-up: no errors {ctx.errors[:3]}')
    ctx.close()


def forms_menu_tests(browser, name, width):
    ctx = new_ctx(browser, name, width)
    page = page_of(ctx)
    page.goto(url('contact'), wait_until='load')
    page.click('#contact-form button[type="submit"]')
    check(page.locator('#contact-form .field.has-error').count() == 4 and not ctx.sent, f'{name} {width} contact: required fields flagged')
    page.fill('#c-name', 'Nadia Alaoui')
    page.fill('#c-email', 'nadia@example.com')
    page.select_option('#c-subject', 'Une taille, un conseil')
    page.fill('#c-message', 'Bonjour, quelle taille pour 1,65 m ?')
    page.click('#contact-form button[type="submit"]')
    page.wait_for_timeout(600)
    check(page.locator('#contact-form .form-success').is_visible() and 'démonstration' in page.inner_text('#contact-form .form-success')
          and not ctx.sent, f'{name} {width} contact: demo success message, nothing sent {ctx.sent[:2]}')
    page.click('.c-card .is-preview >> nth=1')
    page.wait_for_timeout(300)
    check(page.locator('[data-toast]').is_visible() and 'Aperçu' in page.inner_text('[data-toast-msg]') and 'téléphone' in page.inner_text('[data-toast-msg]'),
          f'{name} {width} contact: "Appeler" shows the preview notice')
    page.goto(url('index'), wait_until='load')
    page.locator('#newsletter-form').scroll_into_view_if_needed()
    page.fill('#n-email', 'pas-un-email')
    page.click('#newsletter-form button[type="submit"]')
    check(page.locator('#newsletter-form .field.has-error').count() == 1, f'{name} {width} newsletter: invalid e-mail flagged')
    page.fill('#n-email', 'nadia@example.com')
    page.click('#newsletter-form button[type="submit"]')
    page.wait_for_timeout(600)
    check(not ctx.sent and 'démonstration' in page.inner_text('#newsletter-form .form-success'),
          f'{name} {width} newsletter: demo message, nothing sent')
    page.click('.wa-float')
    page.wait_for_timeout(300)
    check('WhatsApp' in page.inner_text('[data-toast-msg]') and not page.evaluate('window.__wa') and not ctx.sent,
          f'{name} {width} WhatsApp button: preview notice, no link')
    if width < DESKTOP_NAV:
        page.click('#burger')
        page.wait_for_timeout(600)
        check(page.locator('#menu').is_visible(), f'{name} {width} menu: opens')
        page.keyboard.press('Escape')
        page.wait_for_timeout(300)
        check(not page.locator('#menu').is_visible(), f'{name} {width} menu: Escape closes')
    check(not ctx.errors, f'{name} {width} forms: no errors {ctx.errors[:3]}')
    ctx.close()


def robustness_tests(browser, name):
    ctx = new_ctx(browser, name, 1440)
    ctx.add_init_script("""(() => { const t = () => { throw new Error('blocked'); };
      try { Object.defineProperty(window, 'localStorage', { get: t, configurable: true }); } catch (e) {} })();""")
    page = page_of(ctx)
    page.goto(url('produit-kimono-sable'), wait_until='load')
    page.click('label.size-opt:has(input[value="M"])')
    page.click('[data-add-btn]')
    page.wait_for_timeout(600)
    check(cart_count(page) == 1, f'{name} storage blocked: cart still works in the page')
    page.click('.hdr-search-d')
    page.keyboard.type('lin')
    page.wait_for_timeout(700)
    check(page.locator('#search-list .search-opt').count() >= 1, f'{name} storage blocked: search still works')
    check(not ctx.errors, f'{name} storage blocked: no errors {ctx.errors[:3]}')
    ctx.close()
    ctx = new_ctx(browser, name, 1440, popup=True)
    ctx.add_init_script("""(() => { const t = () => { throw new Error('blocked'); };
      try { Object.defineProperty(window, 'localStorage', { get: t, configurable: true }); } catch (e) {} })();""")
    page = page_of(ctx)
    page.clock.install()
    page.goto(url('index'), wait_until='load')
    page.clock.run_for(30000)
    check(not is_open(page, 'nl-popup'), f'{name} storage blocked: no welcome pop-up (it could not be remembered)')
    ctx.close()
    ctx = new_ctx(browser, name, 1440, reduced_motion='reduce')
    page = page_of(ctx)
    page.goto(url('index'), wait_until='load')
    page.wait_for_timeout(800)
    hidden = page.evaluate("[...document.querySelectorAll('.reveal')].filter(e => getComputedStyle(e).opacity !== '1').length")
    check(hidden == 0, f'{name} reduced motion: content visible without animation ({hidden} hidden)')
    check(page.evaluate("getComputedStyle(document.querySelector('.hero-photo')).animationName") == 'none', f'{name} reduced motion: hero photo not animated')
    check('is-native' in page.get_attribute('[data-hscroll]', 'class'), f'{name} reduced motion: collection not pinned')
    page.goto(url('produit-robe-lin'), wait_until='load')
    page.click('label.size-opt:has(input[value="M"])')
    page.click('[data-add-btn]')
    page.wait_for_timeout(100)
    check(page.locator('.fly-ghost').count() == 0 and cart_count(page) == 1, f'{name} reduced motion: no flying photo, item added')
    page.goto(url('lookbook'), wait_until='load')
    anim = page.evaluate("getComputedStyle(document.querySelector('.spot-dot span'), '::after').animationName")
    check(anim == 'none', f'{name} reduced motion: hotspots do not pulse')
    ctx.close()


with sync_playwright() as pw:
    for name in BROWSERS:
        print(f'== {name}')
        browser = getattr(pw, name).launch()
        for width in (1440, 390):
            pages_sweep(browser, name, width)
            if args.live:
                continue
            shop_tests(browser, name, width)
            product_cart_tests(browser, name, width)
            discovery_tests(browser, name, width)
            navigation_tests(browser, name, width)
            checkout_tests(browser, name, width)
            popup_tests(browser, name, width)
            forms_menu_tests(browser, name, width)
        if not args.live:
            robustness_tests(browser, name)
        browser.close()

print(f'\n{len(failures)} failure(s)')
for f in failures:
    print('  -', f)
sys.exit(1 if failures else 0)
