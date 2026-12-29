"""Download the free stock media, make the responsive WebP / video files and write CREDITS.md.

    python tools/make_media.py            # only processes what is missing
    python tools/make_media.py --force    # rebuild every output

Needs Pillow (pip install pillow) and, for the video, ffmpeg on PATH or the
imageio-ffmpeg package (pip install imageio-ffmpeg), which bundles one.

Photos come from Pexels (Pexels License) and the hero clips from Mixkit (Mixkit Stock Video
Free License). Photos are fetched from the public Pexels image CDN by photo id, then cropped
(aspect ratio, focus point, optional zoom for detail shots) and saved as WebP 480 / 800 / 1200.
Add a line to PHOTOS, run the script, then use the name in build.py.
Colour variants (RECOLORS) are made from a product shot by shifting the hue of the garment
only: pixels inside a hue band and saturation range, with a feathered mask.
Downloads are cached in .media-cache/ (not deployed).
"""
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.media-cache'
MEDIA = ROOT / 'assets' / 'media'
VIDEO = ROOT / 'assets' / 'video'
WIDTHS = (480, 800, 1200)
QUALITY = 74
FORCE = '--force' in sys.argv
P = 3 / 4      # product shots: portrait 3:4
SQ = 1.0

# Photographers named on the Pexels listings found while sourcing (others: see the photo page).
BY = {
    13776526: 'rehman yousaf', 35324630: 'Malbus PVT Ltd', 6700373: 'Polina Tankilevitch', 6700361: 'Polina Tankilevitch',
    17293347: 'Pew Nguyen', 8581406: 'RDNE Stock project', 32797485: 'Hatice genç',
}

# (output name, Pexels photo id, subject, aspect w/h or None to keep, focus (x, y) 0-1, zoom)
PHOTOS = [
    # --- Abayas
    ('p-abaya-nour-1', 13776526, 'Black and ivory satin abaya, studio, front', P, (0.5, 0.52), 1.0),
    ('p-abaya-nour-2', 13776540, 'Black and ivory satin abaya, studio, back', P, (0.5, 0.52), 1.0),
    ('p-abaya-nour-3', 13776539, 'Black and ivory satin abaya, studio, movement', P, (0.5, 0.52), 1.0),
    ('p-abaya-ambre-1', 13791251, 'Black abaya with amber satin lining, studio', P, (0.5, 0.52), 1.0),
    ('p-abaya-ambre-2', 13791248, 'Black abaya with amber satin lining, studio, side', P, (0.5, 0.52), 1.0),
    ('p-abaya-ambre-3', 13791247, 'Black abaya with amber satin lining, studio, open', P, (0.5, 0.52), 1.0),
    ('p-abaya-saphir-1', 13791333, 'Navy satin abaya with embroidery, studio', P, (0.5, 0.52), 1.0),
    ('p-abaya-saphir-2', 13791334, 'Navy satin abaya with embroidery, studio, side', P, (0.5, 0.52), 1.0),
    ('p-abaya-saphir-3', 13791336, 'Navy satin abaya, studio, open', P, (0.5, 0.52), 1.0),
    ('p-abaya-perle-1', 13776835, 'Pearl grey abaya, studio', P, (0.5, 0.52), 1.0),
    ('p-abaya-perle-2', 13776837, 'Pearl grey abaya, studio, back', P, (0.5, 0.52), 1.0),
    ('p-abaya-perle-3', 13776832, 'Pearl grey abaya with matching scarf, studio', P, (0.5, 0.52), 1.0),
    ('p-abaya-indigo-1', 35344029, 'Indigo satin abaya with white embroidery, outdoors', P, (0.55, 0.6), 1.0),
    ('p-abaya-indigo-2', 35344031, 'Indigo abaya, embroidered sleeve detail', P, (0.5, 0.5), 1.0),
    ('p-abaya-indigo-3', 35344030, 'Indigo abaya with ivory clutch, detail', P, (0.5, 0.5), 1.0),
    ('p-abaya-dentelle-1', 13791309, 'Black lace and chiffon abaya, studio', P, (0.5, 0.52), 1.0),
    ('p-abaya-dentelle-2', 13791307, 'Black lace and chiffon abaya, studio, back', P, (0.5, 0.52), 1.0),
    ('p-abaya-dentelle-3', 13791305, 'Black lace abaya, studio, movement', P, (0.5, 0.52), 1.0),
    # --- Robes
    ('p-robe-celeste-1', 13776733, 'Celadon satin midi dress, studio', P, (0.5, 0.52), 1.0),
    ('p-robe-celeste-2', 13776727, 'Celadon satin midi dress, studio, back', P, (0.5, 0.52), 1.0),
    ('p-robe-celeste-3', 13776735, 'Celadon satin midi dress, studio, walking', P, (0.5, 0.52), 1.0),
    ('p-robe-plume-1', 13776796, 'Ivory satin dress with feather cuffs, studio', P, (0.5, 0.52), 1.0),
    ('p-robe-plume-2', 13776799, 'Ivory satin dress with feather cuffs, studio, side', P, (0.5, 0.52), 1.0),
    ('p-robe-plume-3', 13776795, 'Ivory satin dress, studio, front', P, (0.5, 0.52), 1.0),
    ('p-robe-lin-1', 8190290, 'Natural linen dress with bow, back view', P, (0.5, 0.5), 1.0),
    ('p-robe-lin-2', 8190290, 'Natural linen dress, bow detail', P, (0.5, 0.56), 1.9),
    ('p-robe-dune-1', 20331933, 'Cream maxi dress against a white wall', P, (0.5, 0.62), 1.0),
    ('p-robe-dune-2', 20331933, 'Cream maxi dress, fabric detail', P, (0.5, 0.72), 2.0),
    # --- Kimonos
    ('p-kimono-sable-1', 13791545, 'Sand open kimono abaya over black dress, studio', P, (0.5, 0.52), 1.0),
    ('p-kimono-sable-2', 13791548, 'Sand open kimono abaya, studio, back with scarf', P, (0.5, 0.52), 1.0),
    ('p-kimono-sable-3', 13791546, 'Sand open kimono abaya, studio', P, (0.5, 0.52), 1.0),
    ('p-kimono-sable-4', 13791549, 'Sand open kimono with scarf, studio', P, (0.5, 0.52), 1.0),
    ('p-kimono-nuit-1', 13791297, 'Black crepe kimono over satin slip, studio', P, (0.5, 0.52), 1.0),
    ('p-kimono-nuit-2', 13791313, 'Black crepe kimono, studio, side', P, (0.5, 0.52), 1.0),
    ('p-kimono-or-1', 13791331, 'Black kimono with gold trim, studio', P, (0.5, 0.52), 1.0),
    ('p-kimono-or-2', 13791332, 'Black kimono with gold trim, studio, back', P, (0.5, 0.52), 1.0),
    ('p-kimono-or-3', 13791329, 'Black kimono with gold trim, studio, front', P, (0.5, 0.52), 1.0),
    # --- Ensembles
    ('p-ensemble-azur-1', 13791572, 'Two-tone satin set, navy top and sky blue skirt, studio', P, (0.5, 0.52), 1.0),
    ('p-ensemble-azur-2', 13791570, 'Two-tone satin set with scarf, studio, back', P, (0.5, 0.52), 1.0),
    ('p-ensemble-azur-3', 13791571, 'Two-tone satin set, studio, side', P, (0.5, 0.52), 1.0),
    ('p-ensemble-cape-1', 39885924, 'Ivory embellished cape and wide trousers', P, (0.5, 0.5), 1.0),
    ('p-ensemble-cape-2', 39885924, 'Ivory cape, embellishment detail', P, (0.42, 0.33), 2.0),
    ('p-ensemble-safran-1', 6700373, 'Saffron tailored suit with black scarf', P, (0.47, 0.55), 1.0),
    ('p-ensemble-safran-2', 6700361, 'Saffron tailored suit, detail', P, (0.5, 0.5), 1.0),
    # --- Accessoires
    ('p-etole-1', 11770736, 'Wool stoles draped over a white chair', P, (0.5, 0.5), 1.0),
    ('p-etole-2', 11770736, 'Wool stole fringes, detail', P, (0.45, 0.62), 2.0),
    ('p-panier-1', 5211546, 'Woven straw bag on a white wall', P, (0.5, 0.55), 1.0),
    ('p-panier-2', 8356229, 'Woven straw bags on a sand background', P, (0.6, 0.55), 1.0),
    ('p-creoles-1', 32797485, 'Sculpted gold hoop earrings on a white stone', P, (0.5, 0.5), 1.0),
    ('p-creoles-2', 32797485, 'Gold hoop earrings, detail', P, (0.5, 0.45), 2.0),
    ('p-foulard-1', 6070103, 'Lilac silk scarf on burlap with dried flowers', P, (0.45, 0.5), 1.0),
    ('p-foulard-2', 6070103, 'Lilac silk scarf, drape detail', P, (0.42, 0.45), 1.8),
    # --- Editorial / lookbook
    ('lb-desert-trio', 9880850, 'Three women in long dresses and scarves on desert dunes', None, (0.5, 0.5), 1.0),
    ('lb-desert-walk', 9880843, 'Women in long dresses walking across dunes', None, (0.5, 0.5), 1.0),
    ('lb-desert-blanc', 9881568, 'Woman in a white modest outfit in the desert', None, (0.5, 0.5), 1.0),
    ('lb-arches', 3889986, 'Arcades of the Hassan II Mosque, Casablanca, a woman walking', None, (0.5, 0.5), 1.0),
    ('lb-porte', 4942581, 'Woman in a flowing robe walking through an arched doorway', None, (0.5, 0.5), 1.0),
    ('lb-duo', 35324622, 'Two women in pastel abayas outside a white villa', None, (0.5, 0.5), 1.0),
    ('lb-duo-2', 35324621, 'Two women in mauve and lilac abayas', None, (0.5, 0.5), 1.0),
    ('lb-lilas', 35324628, 'Lilac embroidered abaya, full length', None, (0.5, 0.5), 1.0),
    ('lb-indigo', 35344025, 'Indigo satin abaya with embroidery', None, (0.5, 0.5), 1.0),
    ('lb-chambre', 9218640, 'Woman in a white dress and beige scarf, back view, bright room', None, (0.5, 0.5), 1.0),
    ('lb-soie', 8426345, 'Folds of champagne silk', None, (0.5, 0.5), 1.0),
    ('lb-kimono-dos', 13791548, 'Sand kimono, back view, studio', SQ, (0.5, 0.55), 1.0),
    ('rack-minimal', 8581406, 'Minimal clothing rack with hat and straw bag', None, (0.5, 0.5), 1.0),
    ('boutique-neutre', 17293347, 'Neutral clothes on rails in a boutique', None, (0.5, 0.5), 1.0),
    ('rack-blanc', 5706275, 'Neutral jackets on a white rail', None, (0.5, 0.5), 1.0),
    ('detail-pantalon', 36100701, 'Wide olive trousers in motion, shadow play', None, (0.5, 0.5), 1.0),
    ('detail-broderie', 35263646, 'Embroidered sleeve detail on an indigo abaya', None, (0.5, 0.5), 1.0),
    ('detail-blazer', 7959592, 'Beige tailored jacket, hand in pocket', None, (0.5, 0.5), 1.0),
    ('cat-abayas', 35324622, 'Two women in pastel abayas outside a white villa', P, (0.5, 0.6), 1.0),
    ('cat-robes', 13776733, 'Celadon satin dress', P, (0.5, 0.5), 1.0),
    ('cat-ensembles', 39885924, 'Ivory cape and trousers set', P, (0.5, 0.5), 1.0),
    ('cat-kimonos', 13791545, 'Sand open kimono', P, (0.5, 0.5), 1.0),
    ('cat-accessoires', 5211546, 'Woven straw bag', P, (0.5, 0.55), 1.0),
]

# Colour variants: (output name, source PHOTOS name, hue band (lo, hi) in degrees, hue shift,
# min / max saturation of the garment, saturation and value multipliers, saturation added,
# max value (skip lighter pixels))
_CELADON_ROSE = dict(band=(150, 205), shift=168, s_min=0.10, sat=0.85, val=1.0)
_INDIGO_EMERAUDE = dict(band=(195, 250), shift=-72, s_min=0.12, sat=0.9, val=0.95)
_NUIT_BORDEAUX = dict(band=(185, 245), shift=128, s_min=0.10, sat=1.4, val=1.3, sat_add=0.12, v_max=0.6)
_LILAS_SAUGE = dict(band=(255, 355), shift=120, s_min=0.03, s_max=0.32, sat=1.2, val=1.0)
_TERRA_OLIVE = dict(band=(0, 30), shift=40, s_min=0.25, sat=0.5, val=0.64)
RECOLORS = [
    *[(f'p-robe-celeste-rose-{i}', f'p-robe-celeste-{i}', _CELADON_ROSE) for i in (1, 2, 3)],
    *[(f'p-abaya-indigo-emeraude-{i}', f'p-abaya-indigo-{i}', _INDIGO_EMERAUDE) for i in (1, 2, 3)],
    *[(f'p-abaya-saphir-bordeaux-{i}', f'p-abaya-saphir-{i}', _NUIT_BORDEAUX) for i in (1, 2, 3)],
    *[(f'p-foulard-sauge-{i}', f'p-foulard-{i}', _LILAS_SAUGE) for i in (1, 2)],
    *[(f'p-etole-olive-{i}', f'p-etole-{i}', _TERRA_OLIVE) for i in (1, 2)],
]

# Mixkit clips for the hero film: (clip id, page slug, subject, start s, length s)
CLIPS = [
    (41512, 'a-woman-walking-through-a-vintage-house-corridor-41512', 'Woman in a long-sleeved white gown walking through an arched interior (back view)', 6.0, 6.0,
     'eq=saturation=0.52:contrast=1.04:gamma=1.06,colorchannelmixer=rr=1.02:gg=0.97:bb=0.88'),
    (40225, 'bright-gray-fabric-texture-40225', 'Satin fabric moving slowly (graded to champagne)', 3.0, 6.0,
     'hue=s=0,eq=brightness=0.13:contrast=1.1:gamma=1.08,colorchannelmixer=rr=1.03:gg=0.95:bb=0.83'),
]


def fetch(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (media build script)'})
    with urllib.request.urlopen(req, timeout=90) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f)
    print('  downloaded', dest.name)
    return dest


def crop(im, aspect, focus, zoom):
    W, H = im.size
    if aspect:
        if W / H > aspect:
            bh, bw = H, H * aspect
        else:
            bw, bh = W, W / aspect
    else:
        bw, bh = W, H
    bw, bh = bw / zoom, bh / zoom
    cx = min(max(focus[0] * W, bw / 2), W - bw / 2)
    cy = min(max(focus[1] * H, bh / 2), H - bh / 2)
    box = (round(cx - bw / 2), round(cy - bh / 2), round(cx + bw / 2), round(cy + bh / 2))
    return im.crop(box)


def webp_set(src_img, name, widths=WIDTHS):
    """Write name-<w>.webp for each width (never upscaled)."""
    im = src_img.convert('RGB')
    made = set()
    for w in widths:
        out = MEDIA / f'{name}-{w}.webp'
        tw = min(w, im.width)
        if tw in made:       # source too small for this width: skip the duplicate
            out.unlink(missing_ok=True)
            continue
        made.add(tw)
        if out.exists() and not FORCE:
            continue
        copy = im if im.width == tw else im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS)
        copy.save(out, 'WEBP', quality=QUALITY, method=6)
    print('  webp', name, im.size)


def _rgb2hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rr = (mx == r) & m
    gg = (mx == g) & m & ~rr
    bb = m & ~rr & ~gg
    h[rr] = ((g - b)[rr] / d[rr]) % 6
    h[gg] = (b - r)[gg] / d[gg] + 2
    h[bb] = (r - g)[bb] / d[bb] + 4
    return h * 60, np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0), mx


def _hsv2rgb(h, s, v):
    h = (h % 360) / 60
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    out = np.zeros(h.shape + (3,), np.float32)
    for k, (a, b, c) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = i == k
        out[..., 0][m], out[..., 1][m], out[..., 2][m] = a[m], b[m], c[m]
    return out


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def recolor(im, band, shift, s_min=0.1, s_max=None, sat=1.0, val=1.0, sat_add=0.0, v_max=None, feather=12):
    """Shift the hue of the pixels whose hue is inside band (soft edges), keep the rest."""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    h, s, v = _rgb2hsv(a)
    lo, hi = band
    centre, half = ((lo + hi) / 2) % 360, ((hi - lo) % 360) / 2
    dist = np.abs(((h - centre + 180) % 360) - 180)
    w = (1 - _smooth(dist, half, half + feather)) * _smooth(s, s_min * 0.6, s_min)
    if s_max is not None:
        w *= 1 - _smooth(s, s_max, s_max + 0.1)
    if v_max is not None:
        w *= 1 - _smooth(v, v_max, v_max + 0.15)
    mask = Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    w = (np.asarray(mask).astype(np.float32) / 255)[..., None]
    new = _hsv2rgb(h + shift, np.clip(s * sat + sat_add, 0, 1), np.clip(v * val, 0, 1))
    out = a * (1 - w) + new * w
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))


def source_crop(name):
    """The cropped (unscaled) source image of a PHOTOS entry."""
    _, pid, _subject, aspect, focus, zoom = next(e for e in PHOTOS if e[0] == name)
    src = fetch(f'https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg?cs=srgb&w=2400', CACHE / f'px-{pid}.jpg')
    return crop(ImageOps.exif_transpose(Image.open(src)), aspect, focus, zoom)


def ffmpeg_exe():
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit('ffmpeg not found: install it or run  pip install imageio-ffmpeg')


def clip_src(cid):
    for q in (1080, 720):
        try:
            return fetch(f'https://assets.mixkit.co/videos/{cid}/{cid}-{q}.mp4', CACHE / f'clip-{cid}-{q}.mp4')
        except Exception:
            continue
    sys.exit(f'clip {cid} not available')


def make_video():
    mp4, webm = VIDEO / 'hero.mp4', VIDEO / 'hero.webm'
    ff = ffmpeg_exe()
    first = clip_src(CLIPS[0][0])
    # Poster: the graded first frame, so the switch from poster to video is seamless.
    if FORCE or not (MEDIA / 'hero-poster-1200.webp').exists():
        png = CACHE / 'hero-poster.png'
        subprocess.run([ff, '-y', '-v', 'error', '-ss', str(CLIPS[0][3] + 0.05), '-i', str(first), '-frames:v', '1', '-vf', CLIPS[0][5], str(png)], check=True)
        webp_set(Image.open(png), 'hero-poster')
    if mp4.exists() and webm.exists() and not FORCE:
        return
    VIDEO.mkdir(parents=True, exist_ok=True)
    inputs, parts = [], []
    for i, (cid, _slug, _subject, start, length, grade) in enumerate(CLIPS):
        src = clip_src(cid)
        inputs += ['-ss', str(start), '-t', str(length), '-i', str(src)]
        parts.append(f'[{i}:v]scale=1280:720:force_original_aspect_ratio=increase:flags=lanczos,crop=1280:720,fps=24,setsar=1,{grade},format=yuv420p[v{i}]')
    durations = [c[4] for c in CLIPS]
    chain, last, offset = [], '[v0]', 0.0
    for i in range(1, len(CLIPS)):
        offset += durations[i - 1] - 1.0
        chain.append(f'{last}[v{i}]xfade=transition=fade:duration=1.0:offset={offset:.2f}[x{i}]')
        last = f'[x{i}]'
    graph = ';'.join(parts + chain)
    common = ['-y', '-v', 'error', *inputs, '-filter_complex', graph, '-map', last, '-an', '-pix_fmt', 'yuv420p']
    subprocess.run([ff, *common, '-c:v', 'libx264', '-preset', 'slow', '-crf', '23', '-profile:v', 'high',
                    '-movflags', '+faststart', str(mp4)], check=True)
    subprocess.run([ff, *common, '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '34', '-row-mt', '1',
                    '-deadline', 'good', '-cpu-used', '2', str(webm)], check=True)
    for f in (mp4, webm):
        print(f'  {f.name}: {f.stat().st_size / 1e6:.2f} MB')


def write_credits():
    lines = ['# Credits', '',
             'Every photo and video clip is free stock media used under its library licence. '
             'Files were cropped, resized, colour-graded (video), recoloured (product colour variants) and re-encoded by `tools/make_media.py`. '
             'No brand logo is visible in the selected images.', '',
             '## Video (Mixkit Stock Video Free License — https://mixkit.co/license/#videoFree)', '',
             '`assets/video/hero.mp4`, `hero.webm` and `assets/media/hero-poster-*.webp` combine:', '']
    for cid, slug, subject, *_ in CLIPS:
        lines.append(f'- {subject} — Mixkit clip {cid} — https://mixkit.co/free-stock-video/{slug}/')
    lines += ['', '## Photos (Pexels License — https://www.pexels.com/license/)', '',
              'Photographer named where the Pexels listing gave it; otherwise the photo page credits the author.', '']
    seen = {}
    for name, pid, subject, *_ in PHOTOS:
        seen.setdefault(pid, []).append((name, subject))
    for name, source, _params in RECOLORS:   # colour variants are credited with their source photo
        pid = next(e[1] for e in PHOTOS if e[0] == source)
        seen[pid].append((name, 'colour variant'))
    for pid, uses in seen.items():
        names = ', '.join(f'`{n}`' for n, _ in uses)
        by = f', photo by {BY[pid]}' if pid in BY else ''
        lines.append(f'- {names} — {uses[0][1]}{by} — https://www.pexels.com/photo/{pid}/')
    lines += ['', '## Fonts (SIL Open Font License 1.1)', '',
              '- Cormorant — The Cormorant Project Authors — `assets/fonts/OFL-cormorant.txt`',
              '- Jost — The Jost Project Authors — `assets/fonts/OFL-jost.txt`', '',
              '## Icons', '',
              '- WhatsApp and Instagram logos: Font Awesome Free 6.5.1 (CC BY 4.0) — https://fontawesome.com/license/free — `assets/icons/`',
              '- Line icons, wordmark, crescent mark and favicons: drawn for this project.', '']
    (ROOT / 'CREDITS.md').write_text('\n'.join(lines), encoding='utf-8')


def main():
    MEDIA.mkdir(parents=True, exist_ok=True)
    for name, pid, _subject, aspect, focus, zoom in PHOTOS:
        if not FORCE and (MEDIA / f'{name}-480.webp').exists():
            continue
        src = fetch(f'https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg?cs=srgb&w=2400', CACHE / f'px-{pid}.jpg')
        im = ImageOps.exif_transpose(Image.open(src))
        webp_set(crop(im, aspect, focus, zoom), name)
    for name, source, params in RECOLORS:
        if not FORCE and (MEDIA / f'{name}-480.webp').exists():
            continue
        im = source_crop(source).convert('RGB')
        if im.width > max(WIDTHS):
            im = im.resize((max(WIDTHS), round(im.height * max(WIDTHS) / im.width)), Image.LANCZOS)
        webp_set(recolor(im, **params), name)
    make_video()
    write_credits()
    print('done')


if __name__ == '__main__':
    main()
