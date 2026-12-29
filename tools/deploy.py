"""Package the site into dist/ and (optionally) deploy it to Netlify through the API.

    python tools/deploy.py                              # build + copy the public files into dist/
    python tools/deploy.py --deploy                     # ... then upload dist/ to Netlify (production)
    python tools/deploy.py --notify you@example.com     # add an e-mail notification for form submissions

1. Runs build.py with SITE_URL (default: the Netlify address below).
2. Copies only what the pages reference (plus icons, manifest, robots, sitemap, licences, _headers).
3. --deploy: creates the site on first run (name SITE_NAME_NETLIFY, or a fallback if taken),
   turns on form detection (Netlify Forms) and uploads a zip of dist/.
4. --notify ADDRESS: makes sure Netlify e-mails ADDRESS on every new form submission (any form).
   The address is passed on the command line so it never sits in the repository.

Auth: NETLIFY_AUTH_TOKEN, or the token the Netlify CLI stored after `netlify login`.
The token is never printed. The site id is remembered in .netlify-site (not deployed).
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
SITE_NAME_NETLIFY = ['tiziri-boutique', 'tiziri-boutique-concept', 'tiziri-maison-concept']
STATE = ROOT / '.netlify-site'


def site_url():
    if os.environ.get('SITE_URL'):
        return os.environ['SITE_URL']
    if STATE.exists():
        data = STATE.read_text().strip().split()
        if len(data) > 1:
            return data[1]
    return f'https://{SITE_NAME_NETLIFY[0]}.netlify.app/'


ALWAYS = ['style.css', 'app.js', 'robots.txt', 'sitemap.xml', 'site.webmanifest', 'favicon.svg', 'favicon-32.png',
          'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'assets/og-image.jpg', 'CREDITS.md',
          'assets/fonts/OFL-cormorant.txt', 'assets/fonts/OFL-jost.txt']
HEADERS = """# Response headers (Netlify and Cloudflare Pages both read this file)
/assets/fonts/*
  Cache-Control: public, max-age=31536000, immutable
  Access-Control-Allow-Origin: *
/assets/media/*
  Cache-Control: public, max-age=2592000
/assets/video/*
  Cache-Control: public, max-age=2592000
/assets/icons/*
  Cache-Control: public, max-age=2592000
/assets/og-image.jpg
  Cache-Control: public, max-age=86400
/style.css
  Cache-Control: public, max-age=604800
/app.js
  Cache-Control: public, max-age=604800
/site.webmanifest
  Content-Type: application/manifest+json
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  X-Frame-Options: SAMEORIGIN
  X-Robots-Tag: noindex
"""


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for key in ('href', 'src', 'data-full', 'data-video-mp4', 'data-video-webm', 'data-img', 'content', 'poster',
                    'data-src1', 'data-src2', 'data-thumb', 'data-catalog'):
            if a.get(key) and not (key == 'data-thumb' and a[key].isdigit()):   # gallery thumbs use data-thumb for an index
                self.refs.add(a[key])
        for key in ('srcset', 'imagesrcset', 'data-srcset1', 'data-srcset2'):   # data-srcset*: colour swatches on cards
            if a.get(key):
                self.refs.update(part.strip().split(' ')[0] for part in a[key].split(','))
        if a.get('data-imgs'):            # colour galleries on product pages
            for m in json.loads(a['data-imgs']):
                self.refs.update([m['src'], m['full'], m['thumb']] + [x.strip().split(' ')[0] for x in m['srcset'].split(',')])


def local(ref, base):
    if ref.startswith(base):
        ref = ref[len(base):]
    if not ref or ref.startswith(('#', '//')) or re.match(r'[a-z][a-z0-9+.-]*:', ref, re.I):   # anchors, other sites, any URL scheme
        return None
    ref = ref.split('#', 1)[0].split('?', 1)[0].lstrip('/')
    p = (ROOT / ref).resolve()
    return p if p.is_file() and ROOT in p.parents else None


def package():
    base = site_url()
    subprocess.run([sys.executable, str(ROOT / 'build.py')], check=True, env={**os.environ, 'SITE_URL': base})
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    files = set(ALWAYS)
    for page in sorted(p.name for p in ROOT.glob('*.html')):
        files.add(page)
        parser = Refs()
        parser.feed((ROOT / page).read_text(encoding='utf-8'))
        for ref in parser.refs:
            p = local(ref, base)
            if p:
                files.add(p.relative_to(ROOT).as_posix())
    # assets/catalog.json (search, quick view, recently viewed) names its images: same rule as mUrl() in app.js
    files.add('assets/catalog.json')
    for prod in json.loads((ROOT / 'assets' / 'catalog.json').read_text(encoding='utf-8'))['products']:
        for c in prod['colors']:
            for m in c['imgs']:
                files.update(f"assets/media/{m['n']}-{suffix}.webp" for suffix, _w in m['v'])
    css = (ROOT / 'style.css').read_text(encoding='utf-8')
    files.update(re.findall(r"url\('([^']+)'\)", css))
    for f in sorted(files):
        src = ROOT / f
        if not src.is_file():
            sys.exit(f'missing file referenced by the site: {f}')
        dest = DIST / f
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    (DIST / '_headers').write_text(HEADERS, encoding='utf-8')
    size = sum(p.stat().st_size for p in DIST.rglob('*') if p.is_file())
    print(f'dist/: {len(files) + 1} files, {size / 1e6:.1f} MB, site URL {base}')
    home = (DIST / 'index.html').read_text(encoding='utf-8')
    for prop in ('og:title', 'og:description', 'og:url', 'og:image'):
        m = re.search(rf'property="{prop}" content="([^"]+)"', home)
        assert m, f'missing {prop}'
        if prop in ('og:url', 'og:image'):
            assert m.group(1).startswith('https://'), f'{prop} must be absolute https'


def token():
    if os.environ.get('NETLIFY_AUTH_TOKEN'):
        return os.environ['NETLIFY_AUTH_TOKEN']
    cfg = Path(os.environ.get('APPDATA', Path.home() / '.config')) / 'netlify' / 'Config' / 'config.json'
    data = json.loads(cfg.read_text(encoding='utf-8'))
    return data['users'][data['userId']]['auth']['token']


def api(method, path, body=None, content_type='application/json'):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    req = urllib.request.Request(f'https://api.netlify.com/api/v1{path}', data=data, method=method,
                                 headers={'Authorization': f'Bearer {token()}', 'Content-Type': content_type,
                                          'User-Agent': 'site-deploy-script'})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors='replace')[:300]


def site_id():
    return STATE.read_text().strip().split()[0] if STATE.exists() else None


def create_site():
    for name in SITE_NAME_NETLIFY:
        status, site = api('POST', '/sites', {'name': name, 'processing_settings': {'ignore_html_forms': False}})
        if status in (200, 201):
            url = (site.get('ssl_url') or site['url']).rstrip('/') + '/'
            STATE.write_text(f"{site['id']} {url}")
            print('created site', url)
            return site['id']
        print(f'name {name} unavailable ({status})')
    sys.exit('could not create a Netlify site')


def deploy():
    sid = site_id() or create_site()
    package()   # rebuild with the final URL (it may be a fallback name)
    # Form detection is off by default on new sites: turn it on so Netlify Forms registers the forms.
    # Production stays public (the account protects every deploy by default); previews stay behind team login.
    api('PATCH', f'/sites/{sid}', {'processing_settings': {'ignore_html_forms': False, 'html': {'pretty_urls': False}},
                                   'sso_login_context': 'non_production'})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(DIST.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(DIST).as_posix())
    status, dep = api('POST', f'/sites/{sid}/deploys', buf.getvalue(), 'application/zip')
    if status not in (200, 201):
        sys.exit(f'deploy failed: {status} {dep}')
    print('deploy', dep['id'], dep['state'])
    for _ in range(80):
        status, dep = api('GET', f'/deploys/{dep["id"]}')
        if dep['state'] in ('ready', 'error'):
            break
        time.sleep(3)
    print('state:', dep['state'], '·', dep.get('ssl_url') or dep.get('url'))
    status, forms = api('GET', f'/sites/{sid}/forms')
    print('forms:', [f['name'] for f in forms] if isinstance(forms, list) else forms)


def notify(address):
    sid = site_id()
    if not sid:
        sys.exit('deploy first (no .netlify-site)')
    status, hooks = api('GET', f'/hooks?site_id={sid}')
    if isinstance(hooks, list) and any(h.get('type') == 'email' and h.get('event') == 'submission_created'
                                       and (h.get('data') or {}).get('email') == address for h in hooks):
        print('e-mail notification already set')
        return
    status, hook = api('POST', f'/hooks?site_id={sid}', {'type': 'email', 'event': 'submission_created', 'data': {'email': address}})
    print('e-mail notification on new submissions:', 'set' if status in (200, 201) else f'failed {status} {hook}')


if __name__ == '__main__':
    if '--notify' in sys.argv:
        notify(sys.argv[sys.argv.index('--notify') + 1])
        sys.exit(0)
    if '--deploy' in sys.argv:
        deploy()
    else:
        package()
