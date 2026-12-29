"""Static checks on the generated pages: every local link, image and anchor resolves (colour
variants and assets/catalog.json included); one <h1> per page; every <img> has alt; ids are
unique; no leftover template markers.

    python tools/check_links.py        # exit code 1 if anything is wrong
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parent.parent
pages = sorted(ROOT.glob('*.html'))
problems = []


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids, self.h1, self.imgs_no_alt = [], [], 0, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'h1':
            self.h1 += 1
        if tag == 'img' and 'alt' not in a:
            self.imgs_no_alt += 1
        for k in ('href', 'src', 'data-full', 'data-src-webm', 'data-src-mp4', 'data-img', 'data-url', 'poster',
                  'data-src1', 'data-src2', 'data-thumb', 'data-catalog'):
            if a.get(k) and not (k == 'data-thumb' and a[k].isdigit()):   # gallery thumbs use data-thumb for an index
                self.refs.append(a[k])
        for k in ('srcset', 'imagesrcset', 'data-srcset1', 'data-srcset2'):
            if a.get(k):
                self.refs += srcset(a[k])
        if a.get('data-imgs'):            # colour galleries on product pages
            for m in json.loads(a['data-imgs']):
                self.refs += [m['src'], m['full'], m['thumb']] + srcset(m['srcset'])


def srcset(value):
    return [part.strip().split(' ')[0] for part in value.split(',')]


ids_by_page = {}
parsed = {}
for page in pages:
    p = Page()
    text = page.read_text(encoding='utf-8')
    p.feed(text)
    parsed[page.name] = p
    ids_by_page[page.name] = set(p.ids)
    dup = {i for i in p.ids if p.ids.count(i) > 1}
    if dup:
        problems.append(f'{page.name}: duplicate ids {sorted(dup)}')
    if p.h1 != 1 and page.name not in ('commande.html',):
        problems.append(f'{page.name}: {p.h1} <h1>')
    if p.imgs_no_alt:
        problems.append(f'{page.name}: {p.imgs_no_alt} <img> without alt')
    if re.search(r'\{[a-z_]+\}|\bNone\b|undefined', re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.S)):
        problems.append(f'{page.name}: leftover template text')

for name, p in parsed.items():
    for ref in p.refs:
        u = urlsplit(ref)
        if u.scheme in ('http', 'https', 'mailto', 'tel', 'data') or ref.startswith('//'):
            continue
        path = unquote(u.path) or name
        target = ROOT / path.lstrip('/')
        if path in ('/', ''):
            target = ROOT / 'index.html'
        if not target.exists():
            problems.append(f'{name}: missing {ref}')
            continue
        if u.fragment and target.suffix == '.html' and u.fragment not in ids_by_page.get(target.name, set()):
            problems.append(f'{name}: missing anchor {ref}')

# the catalogue fetched by search, quick view and "recently viewed"
cat = json.loads((ROOT / 'assets' / 'catalog.json').read_text(encoding='utf-8'))
for prod in cat['products']:
    if not (ROOT / prod['url']).exists():
        problems.append(f"catalog.json: missing page {prod['url']}")
    for c in prod['colors']:
        for m in c['imgs']:
            for suffix, _w in m['v']:
                if not (ROOT / f"assets/media/{m['n']}-{suffix}.webp").exists():   # same rule as mUrl() in app.js
                    problems.append(f"catalog.json: missing image {m['n']}-{suffix}.webp")

print(f'{len(pages)} pages checked, {len(cat["products"])} catalogue products')
for pr in problems:
    print('  ', pr)
sys.exit(1 if problems else 0)
