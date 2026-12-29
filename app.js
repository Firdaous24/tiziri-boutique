/* Tiziri: shared behaviour for every page (vanilla JS, no dependencies).
   Header (mega menu, live search), menu, reveals, hero video, horizontal collection, cart drawer
   (look discount, add-to-cart animation), wishlist, quick view, colour swatches, recently viewed,
   shop filters, search results, product page (gallery, size advisor, back-in-stock alert, sticky bar,
   complete-the-look, reviews), lookbook hotspots, welcome pop-up, forms (demo: nothing is sent unless
   the page enables Netlify Forms), checkout (zones, promo codes, gift wrap, WhatsApp message preview),
   call/WhatsApp preview buttons and order tracking (demo). */
(() => {
  'use strict';
  const root = document.documentElement;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const mqReduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const prefersReduced = () => mqReduce.matches;
  const NNBSP = ' ';
  const fmt = (n) => `${String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, NNBSP)} MAD`;
  const plain = (n) => `${String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} MAD`;
  const sizeLabel = (s) => (s === 'TU' ? 'Taille unique' : s);
  const plural = (n, one, many) => (n > 1 ? many : one);
  const idle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 1500 }) : setTimeout(fn, 200));
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  root.classList.add('js');

  /* ---------- Storage (private mode / blocked storage never breaks the page) ---------- */
  const store = {
    get(key, fallback) {
      try { const v = JSON.parse(localStorage.getItem(key)); return v == null ? fallback : v; } catch (e) { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
    },
  };
  const CART_KEY = 'tiziri-cart-v1';
  const WISH_KEY = 'tiziri-wish-v1';
  const RECENT_KEY = 'tiziri-recent-v1';
  const PROMO_KEY = 'tiziri-promo-v1';
  const ORDERS_KEY = 'tiziri-orders-v1';
  const POPUP_KEY = 'tiziri-popup-v1';
  const VIEWS_KEY = 'tiziri-views-v1';
  const FIT_KEY = 'tiziri-fit-v1';
  const SLUG_RE = /^[a-z0-9-]+$/;
  let renderCheckout = () => {};   // replaced on the checkout page

  /* ---------- Catalogue (assets/catalog.json, fetched only when a feature needs it) ---------- */
  const norm = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[’']/g, ' ');
  const mUrl = (n, suf) => `assets/media/${n}-${suf}.webp`;
  const mSrcset = (m) => m.v.map(([suf, w]) => `${mUrl(m.n, suf)} ${w}w`).join(', ');
  const mSrc = (m, want = 800) => { const v = m.v.find(([, w]) => w >= want) || m.v[m.v.length - 1]; return mUrl(m.n, v[0]); };
  const mSmall = (m) => mUrl(m.n, m.v[0][0]);
  let catalogP = null;
  function catalog() {
    if (!catalogP) {
      const src = document.body.dataset.catalog;
      catalogP = (src ? fetch(src).then((r) => (r.ok ? r.json() : { products: [] })) : Promise.resolve({ products: [] }))
        .then((d) => {
          const list = (d && Array.isArray(d.products)) ? d.products : [];
          list.forEach((p) => {
            p.searchName = norm(p.name);
            p.searchText = norm([p.name, p.catName, p.cat, p.material, p.desc, ...p.colors.map((c) => c.label)].join(' '));
          });
          return { list, by: Object.fromEntries(list.map((p) => [p.slug, p])) };
        })
        .catch(() => { catalogP = null; return { list: [], by: {} }; });
    }
    return catalogP;
  }
  // Every word must match (accents and plurals ignored); names weigh more than descriptions.
  function searchProducts(list, q) {
    const words = norm(q).split(/[\s,;.!?-]+/).filter((w) => w.length > 0);
    if (!words.length) return [];
    const forms = (w) => (w.length > 3 && w.endsWith('s') ? [w, w.slice(0, -1)] : [w]);
    return list.map((p) => {
      let score = 0;
      for (const w of words) {
        const f = forms(w);
        if (f.some((x) => p.searchName.startsWith(x))) score += 6;
        else if (f.some((x) => p.searchName.includes(x))) score += 4;
        else if (f.some((x) => p.searchText.includes(x))) score += 1;
        else return null;
      }
      return { p, score: score + p.pop / 1000 };
    }).filter(Boolean).sort((a, b) => b.score - a.score).map((r) => r.p);
  }

  /* ---------- Toast (with an optional action button) ---------- */
  const toastEl = $('[data-toast]');
  const toastMsg = toastEl && $('[data-toast-msg]', toastEl);
  const toastAct = toastEl && $('[data-toast-action]', toastEl);
  let toastTimer;
  function toast(msg, action) {
    if (!toastEl) return;
    toastMsg.textContent = msg;
    if (action) {
      toastAct.textContent = action.label;
      toastAct.hidden = false;
      toastAct.onclick = () => { toastEl.classList.remove('show'); action.fn(); };
    } else {
      toastAct.hidden = true;
      toastAct.onclick = null;
    }
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), action ? 4500 : 2800);
  }

  /* ---------- Header: solid after scrolling, hides on the way down ---------- */
  const header = $('#site-header');
  const overlay = header && header.classList.contains('is-overlay');
  let lastY = window.scrollY;
  let ticking = false;
  const scrollJobs = [];
  function onScroll() {
    ticking = false;
    const y = window.scrollY;
    if (header) {
      header.classList.toggle('is-solid', y > (overlay ? 60 : 4));
      const goingDown = y > lastY + 4;
      const goingUp = y < lastY - 4;
      if (goingDown && y > 480 && !root.classList.contains('menu-open') && !header.classList.contains('mega-open')) header.classList.add('is-hidden');
      else if (goingUp || y < 200) header.classList.remove('is-hidden');
    }
    lastY = y;
    scrollJobs.forEach((job) => job(y));
  }
  const queue = () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } };
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', queue);

  /* ---------- Netlify badge (free plan): keep the floating buttons clear ---------- */
  function makeRoomForNetlifyBadge() {
    const badge = document.getElementById('nl-badge-frame');
    if (!badge) return false;
    root.style.setProperty('--nf-badge-h', `${Math.ceil(badge.getBoundingClientRect().height) || 64}px`);
    root.classList.add('has-nf-badge');
    return true;
  }
  if (!makeRoomForNetlifyBadge() && 'MutationObserver' in window) {
    const badgeWatch = new MutationObserver(() => { if (makeRoomForNetlifyBadge()) badgeWatch.disconnect(); });
    badgeWatch.observe(document.body, { childList: true, subtree: true });
    setTimeout(() => badgeWatch.disconnect(), 15000);
  }

  /* ---------- Call / WhatsApp buttons in preview mode: no link, a short notice instead ---------- */
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-preview]');
    if (b) toast(b.dataset.preview);
  });

  /* ---------- Announcement bar ---------- */
  const msgs = $$('[data-announce] .announce-msg');
  if (msgs.length > 1) {
    let i = 0;
    setInterval(() => {
      if (document.hidden) return;
      msgs[i].classList.remove('is-on');
      i = (i + 1) % msgs.length;
      msgs[i].classList.add('is-on');
    }, prefersReduced() ? 7000 : 4500);
  }

  /* ---------- Mobile menu ---------- */
  const burger = $('#burger');
  const menu = $('#menu');
  function setMenu(open) {
    if (!burger || !menu) return;
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Fermer le menu' : 'Ouvrir le menu');
    root.classList.toggle('menu-open', open);
    if (open) {
      menu.hidden = false;
      requestAnimationFrame(() => requestAnimationFrame(() => menu.classList.add('is-open')));
    } else {
      menu.classList.remove('is-open');
      menu.hidden = true;
    }
  }
  if (burger && menu) {
    burger.addEventListener('click', () => setMenu(burger.getAttribute('aria-expanded') !== 'true'));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && root.classList.contains('menu-open')) { setMenu(false); burger.focus(); } });
    window.matchMedia('(min-width: 1200px)').addEventListener('change', (e) => { if (e.matches) setMenu(false); });
    $$('a', menu).forEach((a) => a.addEventListener('click', () => setMenu(false)));
  }

  /* ---------- Mega menu (desktop): hover or the chevron button, Escape to close ---------- */
  const megaToggle = $('[data-mega-toggle]');
  const mega = $('[data-mega]');
  if (megaToggle && mega && header) {
    const li = megaToggle.closest('.has-mega');
    let openT; let closeT;
    const isOpen = () => megaToggle.getAttribute('aria-expanded') === 'true';
    const setMega = (on) => {
      clearTimeout(openT); clearTimeout(closeT);
      if (on === isOpen()) return;
      megaToggle.setAttribute('aria-expanded', String(on));
      header.classList.toggle('mega-open', on);
      if (on) { mega.hidden = false; requestAnimationFrame(() => mega.classList.add('is-open')); } else { mega.classList.remove('is-open'); mega.hidden = true; }
    };
    megaToggle.addEventListener('click', () => setMega(!isOpen()));
    [li, mega].forEach((zone) => {
      zone.addEventListener('pointerenter', (e) => {
        if (e.pointerType !== 'mouse') return;
        clearTimeout(closeT);
        if (!isOpen()) openT = setTimeout(() => setMega(true), 140);
      });
      zone.addEventListener('pointerleave', (e) => {
        if (e.pointerType !== 'mouse') return;
        clearTimeout(openT);
        closeT = setTimeout(() => setMega(false), 260);
      });
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && isOpen()) { setMega(false); megaToggle.focus(); } });
    document.addEventListener('focusin', (e) => { if (isOpen() && !mega.contains(e.target) && !li.contains(e.target)) setMega(false); });
    document.addEventListener('click', (e) => { if (isOpen() && !mega.contains(e.target) && !li.contains(e.target)) setMega(false); });
    window.matchMedia('(max-width: 1199px)').addEventListener('change', (e) => { if (e.matches) setMega(false); });
  }

  /* ---------- Reveals: fade-ups, word masks, image clips ---------- */
  $$('[data-stagger]').forEach((group) => {
    const step = parseFloat(group.dataset.stagger) || 0.1;
    [...group.children].forEach((child, i) => {
      const t = child.classList.contains('reveal') ? child : child.querySelector('.reveal');
      if (t) t.style.setProperty('--reveal-delay', `${(i % 6) * step}s`);
    });
  });
  const revealTargets = $$('.reveal, .split, .img-reveal');
  const show = (t) => t.classList.add(t.classList.contains('reveal') ? 'visible' : 'is-in');
  if ('IntersectionObserver' in window && !prefersReduced()) {
    // A fully clipped element never intersects, so image masks are watched through their parent.
    const groups = new Map();
    revealTargets.forEach((t) => {
      const watch = t.classList.contains('img-reveal') ? t.parentElement : t;
      if (!groups.has(watch)) groups.set(watch, []);
      groups.get(watch).push(t);
    });
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        (groups.get(entry.target) || []).forEach(show);
        io.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0 });
    groups.forEach((_, t) => io.observe(t));
  } else {
    revealTargets.forEach(show);
  }

  /* ---------- Scroll-linked effects: wide clip reveals, parallax, word-by-word manifesto ---------- */
  const vh = () => window.innerHeight || 800;
  if (!prefersReduced()) {
    const wides = $$('.img-reveal-wide');
    const parallax = window.matchMedia('(min-width: 768px)').matches ? $$('[data-parallax]') : [];
    const splitScroll = $$('[data-split-scroll]').map((box) => {
      const words = [];
      const walk = (node) => {
        [...node.childNodes].forEach((child) => {
          if (child.nodeType === 3) {
            const frag = document.createDocumentFragment();
            child.textContent.split(/(\s+)/).forEach((part) => {
              if (!part) return;
              if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
              const span = el('span', 'sw-word', part);
              words.push(span);
              frag.appendChild(span);
            });
            child.replaceWith(frag);
          } else if (child.nodeType === 1) walk(child);
        });
      };
      walk(box);
      return { box, words };
    });
    // 0 when the element's top is at `start` × viewport height, 1 when it reaches `end` × viewport height
    const progress = (t, start, end) => {
      const top = t.getBoundingClientRect().top;
      const h = vh();
      return Math.min(1, Math.max(0, (h * start - top) / (h * (start - end))));
    };
    // The manifesto reads in full until the visitor first scrolls; then words light up as they pass.
    let scrolled = window.scrollY > 0;
    window.addEventListener('scroll', () => { scrolled = true; }, { passive: true, once: true });
    scrollJobs.push(() => {
      wides.forEach((w) => {
        const r = w.getBoundingClientRect();
        if (r.bottom < 0 || r.top > vh()) return;
        const p = Math.min(1, Math.max(0, (vh() - r.top) / (vh() * 0.75)));
        w.style.setProperty('--r', p.toFixed(3));
      });
      parallax.forEach((img) => {
        const box = img.closest('[data-parallax-wrap], .look-media, .img-reveal') || img.parentElement;
        const r = box.getBoundingClientRect();
        if (r.bottom < -100 || r.top > vh() + 100) return;
        const k = parseFloat(img.dataset.parallax) || 0.1;
        const center = r.top + r.height / 2 - vh() / 2;
        img.style.transform = `translate3d(0, ${(-center * k).toFixed(1)}px, 0)`;
      });
      splitScroll.forEach(({ box, words }) => {
        if (!scrolled) return;
        const p = progress(box, 0.9, 0.35);
        const n = words.length;
        words.forEach((w, i) => {
          const local = Math.min(1, Math.max(0, p * (n + 4) - i) / 4);
          w.style.setProperty('--o', (0.16 + 0.84 * local).toFixed(3));
        });
      });
    });
  }

  /* ---------- Hero video: desktop only, never with reduced motion or Save-Data ---------- */
  const heroMedia = $('[data-hero-media]');
  const videoToggle = $('[data-video-toggle]');
  if (heroMedia && (heroMedia.dataset.videoWebm || heroMedia.dataset.videoMp4)) {
    const saveData = navigator.connection && navigator.connection.saveData;
    const wide = window.matchMedia('(min-width: 768px)').matches;
    if (wide && !prefersReduced() && !saveData) {
      // Created after the load event, so the poster image (LCP) and the page come first.
      let video = null;
      let userPaused = false;
      const play = () => { if (!video) return; const p = video.play(); if (p && p.catch) p.catch(() => {}); };
      const start = () => {
        video = el('video', 'hero-video');
        video.muted = true; video.loop = true; video.playsInline = true;
        video.setAttribute('muted', ''); video.setAttribute('playsinline', '');
        video.setAttribute('aria-hidden', 'true'); video.tabIndex = -1;
        video.preload = 'auto';
        [['videoWebm', 'video/webm'], ['videoMp4', 'video/mp4']].forEach(([k, type]) => {
          if (!heroMedia.dataset[k]) return;
          const s = el('source');
          s.src = heroMedia.dataset[k]; s.type = type;
          video.appendChild(s);
        });
        video.addEventListener('playing', () => { video.classList.add('is-playing'); if (videoToggle) videoToggle.hidden = false; }, { once: true });
        heroMedia.appendChild(video);
        play();
        if ('IntersectionObserver' in window) {
          new IntersectionObserver(([e]) => {
            if (e.isIntersecting && !userPaused) play(); else video.pause();
          }, { threshold: 0.1 }).observe(video);
        }
      };
      if (document.readyState === 'complete') setTimeout(start, 300);
      else window.addEventListener('load', () => setTimeout(start, 300), { once: true });
      if (videoToggle) {
        videoToggle.addEventListener('click', () => {
          if (!video) return;
          userPaused = !video.paused;
          if (userPaused) video.pause(); else play();
          videoToggle.setAttribute('aria-pressed', String(userPaused));
          videoToggle.setAttribute('aria-label', userPaused ? 'Lire la vidéo' : 'Mettre la vidéo en pause');
        });
      }
    }
  }
  const heroScroll = $('.hero-scroll');
  if (heroScroll) {
    heroScroll.addEventListener('click', (e) => {
      const target = $(heroScroll.getAttribute('href'));
      if (!target) return;
      e.preventDefault();
      target.scrollIntoView({ behavior: prefersReduced() ? 'auto' : 'smooth' });
    });
  }

  /* ---------- Horizontal "Nouvelle collection": pinned on desktop, swipe on mobile ---------- */
  const hs = $('[data-hscroll]');
  if (hs) {
    const track = $('[data-hs-track]', hs);
    const viewport = $('[data-hs-viewport]', hs);
    const bar = $('[data-hs-bar]', hs);
    const mqPin = window.matchMedia('(min-width: 900px) and (min-height: 600px)');
    let pinned = false;
    let distance = 0;
    const update = () => {
      if (!pinned) return;
      const r = hs.getBoundingClientRect();
      const p = distance ? Math.min(1, Math.max(0, -r.top / distance)) : 0;
      track.style.transform = `translate3d(${(-p * distance).toFixed(1)}px, 0, 0)`;
      if (bar) bar.parentElement.style.setProperty('--hs', p.toFixed(3));
    };
    const layout = () => {
      pinned = mqPin.matches && !prefersReduced();
      hs.classList.toggle('is-native', !pinned);
      if (!pinned) { hs.style.height = ''; track.style.transform = ''; return; }
      distance = Math.max(0, track.scrollWidth - window.innerWidth);
      hs.style.height = `${window.innerHeight + distance}px`;
      update();
    };
    scrollJobs.push(update);
    viewport.addEventListener('scroll', () => {
      if (pinned || !bar) return;
      const max = viewport.scrollWidth - viewport.clientWidth;
      bar.parentElement.style.setProperty('--hs', max > 0 ? (viewport.scrollLeft / max).toFixed(3) : '0');
    }, { passive: true });
    // Keyboard users tabbing through the pinned track: scroll the page to the focused card.
    track.addEventListener('focusin', (e) => {
      if (!pinned) return;
      const item = e.target.closest('.hs-item');
      if (!item) return;
      const idx = [...track.children].indexOf(item);
      const p = Math.min(1, idx / Math.max(1, track.children.length - 1));
      window.scrollTo({ top: window.scrollY + hs.getBoundingClientRect().top + p * distance, behavior: 'auto' });
      viewport.scrollLeft = 0;
    });
    layout();
    let rt;
    window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(layout, 150); });
    window.addEventListener('load', layout, { once: true });
    mqPin.addEventListener('change', layout);
  }

  /* ---------- Cart ---------- */
  const drawer = $('#cart');
  const FREE_FROM = drawer ? parseInt(drawer.dataset.freeFrom, 10) || 0 : 1000;
  const BUNDLE_RATE = drawer ? parseInt(drawer.dataset.bundle, 10) || 0 : 10;
  const MAX_QTY = 10;
  const keyOf = (i) => `${i.slug}|${i.size}|${i.color}|${i.bundle || ''}`;
  let cart = sanitizeCart(store.get(CART_KEY, []));

  function sanitizeCart(list) {
    if (!Array.isArray(list)) return [];
    return list.filter((i) => i && typeof i.slug === 'string' && typeof i.name === 'string' && Number.isFinite(+i.price) && +i.qty > 0)
      .map((i) => {
        const line = { slug: i.slug, name: String(i.name).slice(0, 80), price: Math.max(0, +i.price),
          size: String(i.size || 'TU'), color: String(i.color || ''), colorLabel: String(i.colorLabel || ''), img: String(i.img || ''),
          url: String(i.url || ''), bundle: /^look-[a-z0-9-]+$/.test(i.bundle || '') ? i.bundle : '',
          qty: Math.min(+i.max || MAX_QTY, MAX_QTY, Math.floor(+i.qty)), max: Math.min(+i.max || MAX_QTY, MAX_QTY) };
        line.key = keyOf(line);
        return line;
      })
      .filter((i) => SLUG_RE.test(i.slug) && /^(assets\/media\/[\w.-]+\.webp)?$/.test(i.img) && /^(produit-[a-z0-9-]+\.html(\?couleur=[a-z-]+)?)?$/.test(i.url));
  }
  const count = () => cart.reduce((n, i) => n + i.qty, 0);
  const subtotal = () => cart.reduce((n, i) => n + i.qty * i.price, 0);
  // A look's pieces get the discount while at least two different pieces of it are in the cart.
  const activeBundles = (list = cart) => {
    const groups = {};
    list.forEach((i) => { if (i.bundle) (groups[i.bundle] = groups[i.bundle] || new Set()).add(i.slug); });
    return new Set(Object.keys(groups).filter((k) => groups[k].size >= 2));
  };
  const bundleDiscount = (list = cart) => {
    const on = activeBundles(list);
    return list.reduce((n, i) => n + (on.has(i.bundle) ? Math.round(i.qty * i.price * BUNDLE_RATE / 100) : 0), 0);
  };
  const merch = () => subtotal() - bundleDiscount();   // articles, after the look discount
  const saveCart = () => store.set(CART_KEY, cart);

  function addToCart(item, qty = 1, quiet = false) {
    const key = keyOf(item);
    const max = Math.min(item.max || MAX_QTY, MAX_QTY);
    const line = cart.find((i) => i.key === key);
    if (line) {
      if (line.qty >= max) { if (!quiet) toast(`Plus que ${max} ${plural(max, 'pièce disponible', 'pièces disponibles')} dans cette taille.`); return false; }
      line.qty = Math.min(max, line.qty + qty);
    } else {
      cart.push({ ...item, bundle: item.bundle || '', key, qty: Math.min(qty, max), max });
    }
    saveCart();
    renderCart();
    return true;
  }
  function setQty(key, qty) {
    const line = cart.find((i) => i.key === key);
    if (!line) return;
    if (qty <= 0) { removeLine(key); return; }
    line.qty = Math.min(qty, line.max || MAX_QTY);
    saveCart();
    renderCart();
  }
  function removeLine(key) {
    const list = $('[data-cart-list]');
    const li = list && $$('.cart-item', list).find((x) => x.dataset.key === key);
    const done = () => {
      const idx = cart.findIndex((i) => i.key === key);
      cart = cart.filter((i) => i.key !== key);
      saveCart();
      renderCart();
      if (drawer && drawer.open) {
        const rows = $$('.cart-item', list);
        const next = rows[Math.min(idx, rows.length - 1)];
        (next ? $('.ci-remove', next) : $('#cart-title')).focus();
      }
    };
    if (li && !prefersReduced()) { li.classList.add('is-leaving'); setTimeout(done, 280); } else done();
  }
  function clearCart() { cart = []; saveCart(); renderCart(); }

  function renderCounts() {
    const n = count();
    $$('[data-cart-count]').forEach((c) => {
      c.textContent = String(n);
      c.classList.toggle('is-zero', n === 0);
    });
    const bag = $('#bag-btn');
    if (bag) bag.setAttribute('aria-label', `Panier : ${n} ${plural(n, 'article', 'articles')}`);
  }
  function bumpCart() {
    $$('[data-cart-count]').forEach((c) => { c.classList.remove('bump'); void c.offsetWidth; c.classList.add('bump'); });
    const bag = $('#bag-btn');
    if (bag) { bag.classList.remove('is-bumping'); void bag.offsetWidth; bag.classList.add('is-bumping'); }
  }
  function renderCart() {
    renderCounts();
    if (!drawer) { renderCheckout(); return; }
    const list = $('[data-cart-list]', drawer);
    const tpl = $('#cart-item-tpl');
    const n = count();
    const sub = subtotal();
    const look = bundleDiscount();
    const on = activeBundles();
    $('[data-cart-title-count]', drawer).textContent = n ? `(${n})` : '';
    $('[data-cart-empty]', drawer).hidden = n > 0;
    $('[data-cart-foot]', drawer).hidden = n === 0;
    list.hidden = n === 0;
    $('[data-cart-subtotal]', drawer).textContent = fmt(sub);
    $('[data-cart-bundle-row]', drawer).hidden = !look;
    $('[data-cart-bundle]', drawer).textContent = `−${fmt(look)}`;
    // free-shipping meter
    const meter = $('[data-ship-meter]', drawer);
    const text = $('[data-ship-text]', drawer);
    const barEl = $('[data-ship-bar]', drawer);
    meter.hidden = n === 0;
    const base = sub - look;
    const left = FREE_FROM - base;
    text.replaceChildren();
    if (left > 0) {
      text.append('Plus que ', el('strong', '', fmt(left)), ' pour la livraison offerte.');
    } else {
      text.append(el('strong', '', 'Livraison offerte'), ' partout au Maroc.');
    }
    barEl.style.setProperty('--p', Math.min(1, base / FREE_FROM).toFixed(3));
    barEl.setAttribute('aria-valuenow', String(Math.max(0, Math.min(base, FREE_FROM))));
    barEl.setAttribute('aria-valuetext', left > 0 ? `${plain(base)} sur ${plain(FREE_FROM)}` : 'Livraison offerte');
    // lines
    list.replaceChildren(...cart.map((i) => {
      const li = tpl.content.firstElementChild.cloneNode(true);
      li.dataset.key = i.key;
      const thumb = $('.ci-thumb', li);
      if (i.url) thumb.href = i.url; else thumb.removeAttribute('href');
      thumb.tabIndex = -1;
      thumb.setAttribute('aria-hidden', 'true');
      const img = $('img', li);
      if (i.img) img.src = i.img; else img.remove();
      const a = $('.ci-name a', li);
      a.textContent = i.name;
      if (i.url) a.href = i.url;
      $('.ci-variant', li).textContent = [i.colorLabel, sizeLabel(i.size)].filter(Boolean).join(' · ');
      const tag = $('.ci-bundle', li);
      if (on.has(i.bundle)) { tag.hidden = false; $('span', tag).textContent = `Look complet · −${BUNDLE_RATE} %`; }
      $('.ci-unit', li).textContent = i.qty > 1 ? `${fmt(i.price)} l’unité` : '';
      $('.qty-val', li).textContent = String(i.qty);
      const [minus, plus] = $$('.qty-btn', li);
      minus.setAttribute('aria-label', i.qty === 1 ? `Retirer « ${i.name} »` : `Diminuer la quantité de « ${i.name} »`);
      plus.setAttribute('aria-label', `Augmenter la quantité de « ${i.name} »`);
      plus.disabled = i.qty >= (i.max || MAX_QTY);
      $('.ci-line', li).textContent = fmt(i.qty * i.price);
      $('.ci-remove', li).setAttribute('aria-label', `Retirer « ${i.name} » du panier`);
      return li;
    }));
    renderCheckout();
  }

  // Drawer open / close with a slide; native <dialog> keeps focus inside.
  const bagBtn = $('#bag-btn');
  let lastFocus = null;
  function openCart() {
    if (!drawer || drawer.open) return;
    lastFocus = document.activeElement;
    drawer.showModal();
    root.classList.add('drawer-open');
    requestAnimationFrame(() => drawer.classList.add('is-open'));
    if (bagBtn) bagBtn.setAttribute('aria-expanded', 'true');
    $('#cart-title').focus();
  }
  function closeCart() {
    if (!drawer || !drawer.open) return;
    drawer.classList.remove('is-open');
    root.classList.remove('drawer-open');
    if (bagBtn) bagBtn.setAttribute('aria-expanded', 'false');
    const finish = () => { if (drawer.open) drawer.close(); if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true }); };
    if (prefersReduced()) finish(); else setTimeout(finish, 450);
  }
  if (drawer) {
    if (bagBtn) bagBtn.addEventListener('click', openCart);
    drawer.addEventListener('cancel', (e) => { e.preventDefault(); closeCart(); });
    drawer.addEventListener('click', (e) => {
      if (e.target === drawer) { closeCart(); return; }
      if (e.target.closest('[data-drawer-close]')) { closeCart(); return; }
      const row = e.target.closest('.cart-item');
      if (!row) return;
      const line = cart.find((i) => i.key === row.dataset.key);
      if (!line) return;
      const q = e.target.closest('[data-qty]');
      if (q) {
        const d = parseInt(q.dataset.qty, 10);
        setQty(line.key, line.qty + d);
        const again = $$('.cart-item', drawer).find((x) => x.dataset.key === line.key);
        if (again) $(`[data-qty="${d}"]`, again).focus();
        return;
      }
      if (e.target.closest('[data-remove]')) removeLine(line.key);
    });
  }

  /* ---------- Add-to-cart feedback: the photo flies to the bag, the count bounces ---------- */
  function flyToCart(img) {
    if (header) header.classList.remove('is-hidden');
    const bag = $('#bag-btn');
    const done = () => { bumpCart(); };
    if (!img || !bag || prefersReduced() || !img.animate) { done(); return; }
    const from = img.getBoundingClientRect();
    if (!from.width || from.bottom < 0 || from.top > vh()) { done(); return; }
    const target = $('[data-cart-count]', bag) && getComputedStyle($('.icon', bag)).display === 'none' ? $('[data-cart-count]', bag) : $('.icon', bag);
    const to = (target || bag).getBoundingClientRect();
    const ghost = el('img', 'fly-ghost');
    ghost.src = img.currentSrc || img.src;
    ghost.alt = '';
    Object.assign(ghost.style, { left: `${from.left}px`, top: `${from.top}px`, width: `${from.width}px`, height: `${from.height}px` });
    document.body.appendChild(ghost);
    const dx = to.left + to.width / 2 - (from.left + from.width / 2);
    const dy = to.top + to.height / 2 - (from.top + from.height / 2);
    const s = Math.max(0.05, 26 / from.width);
    const anim = ghost.animate([
      { transform: 'translate(0, 0) scale(1)', opacity: 1, borderRadius: '0%' },
      { transform: `translate(${dx * 0.45}px, ${dy * 0.45 - 70}px) scale(${(0.55 + s) / 2})`, opacity: 0.95, borderRadius: '12%', offset: 0.5 },
      { transform: `translate(${dx}px, ${dy}px) scale(${s})`, opacity: 0.25, borderRadius: '50%' },
    ], { duration: 800, easing: 'cubic-bezier(.55, 0, .3, 1)' });
    const end = () => { ghost.remove(); done(); };
    anim.onfinish = end;
    anim.oncancel = end;
  }
  function added(msg, img) {
    flyToCart(img);
    toast(msg, drawer ? { label: 'Voir le panier', fn: openCart } : null);
  }

  /* ---------- Product cards: quick add, colour swatches ---------- */
  const parseStock = (str) => Object.fromEntries((str || '').split(' ').filter(Boolean).map((p) => { const [s, q] = p.split(':'); return [s, parseInt(q, 10) || 0]; }));
  function itemFromCard(card, size) {
    const stock = parseStock(card.dataset.stock);
    return { slug: card.dataset.slug, name: card.dataset.name, price: parseInt(card.dataset.price, 10) || 0, size,
      color: card.dataset.color, colorLabel: card.dataset.colorLabel, img: card.dataset.img,
      url: card.dataset.url + (card.dataset.colorUrl || ''), max: stock[size] || MAX_QTY };
  }
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-quick]');
    if (!btn || btn.disabled) return;
    const card = btn.closest('.card');
    if (!card) return;
    const item = itemFromCard(card, btn.dataset.quick);
    if (addToCart(item)) {
      btn.classList.add('is-added');
      setTimeout(() => btn.classList.remove('is-added'), 1400);
      added(`« ${item.name} » (${sizeLabel(item.size)}) ajoutée au panier`, $('.card-img-1', card));
    }
  });
  function swapImg(img, src, set) {
    if (!img || !src) return;
    const apply = () => { img.srcset = set || ''; img.src = src; img.classList.remove('is-swapping'); };
    if (prefersReduced()) { apply(); return; }
    img.classList.add('is-swapping');
    const pre = new Image();
    if (img.sizes) pre.sizes = img.sizes;
    if (set) pre.srcset = set;
    pre.src = src;
    (pre.decode ? pre.decode() : Promise.resolve()).catch(() => {}).then(apply);
  }
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-swatch]');
    if (!b) return;
    const card = b.closest('.card');
    if (!card) return;
    const all = $$('[data-swatch]', card);
    all.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    swapImg($('.card-img-1', card), b.dataset.src1, b.dataset.srcset1);
    if (b.dataset.src2) swapImg($('.card-img-2', card), b.dataset.src2, b.dataset.srcset2);
    card.dataset.color = b.dataset.swatch;
    card.dataset.colorLabel = b.dataset.label;
    card.dataset.img = b.dataset.thumb;
    const first = all[0] === b;
    card.dataset.colorUrl = first ? '' : `?couleur=${b.dataset.swatch}`;
    $$('.card-link, .card-name a', card).forEach((a) => { a.href = card.dataset.url + card.dataset.colorUrl; });
    const lbl = $('[data-sw-label]', card);
    if (lbl) lbl.textContent = b.dataset.label;
  });

  /* ---------- Wishlist ---------- */
  let wish = store.get(WISH_KEY, []);
  if (!Array.isArray(wish)) wish = [];
  wish = wish.filter((s) => typeof s === 'string' && SLUG_RE.test(s));
  function renderWish(bump) {
    $$('[data-wish]').forEach((b) => {
      const on = wish.includes(b.dataset.wish);
      b.setAttribute('aria-pressed', String(on));
      const host = b.closest('[data-name]');
      const name = host ? host.dataset.name : '';
      if (name) b.setAttribute('aria-label', on ? `Retirer « ${name} » des favoris` : `Ajouter « ${name} » aux favoris`);
    });
    $$('[data-wish-count]').forEach((c) => {
      c.textContent = String(wish.length);
      c.classList.toggle('is-zero', wish.length === 0);
      if (bump) { c.classList.remove('bump'); void c.offsetWidth; c.classList.add('bump'); }
    });
    $$('[data-wish-link]').forEach((a) => a.setAttribute('aria-label', `Favoris : ${wish.length}`));
    const grid = $('[data-wish-grid]');
    if (grid) {
      const cards = $$('.card', grid);
      let shown = 0;
      // keep the order in which they were liked, most recent first
      const order = [...wish].reverse();
      cards.forEach((c) => {
        const idx = order.indexOf(c.dataset.slug);
        c.hidden = idx < 0;
        c.style.order = idx < 0 ? '' : String(idx);
        if (idx >= 0) { shown += 1; c.classList.add('visible'); }
      });
      $('[data-wish-empty]').hidden = shown > 0;
      grid.hidden = shown === 0;
      const sum = $('[data-wish-summary]');
      if (sum) sum.textContent = shown ? `${shown} ${plural(shown, 'pièce gardée', 'pièces gardées')}` : '';
    }
  }
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-wish]');
    if (!btn) return;
    const slug = btn.dataset.wish;
    const on = !wish.includes(slug);
    wish = on ? [...wish, slug] : wish.filter((s) => s !== slug);
    store.set(WISH_KEY, wish);
    renderWish(on);
    const host = btn.closest('[data-name]');
    const name = host ? host.dataset.name : 'La pièce';
    toast(on ? `« ${name} » ajoutée aux favoris` : `« ${name} » retirée des favoris`);
  });

  // Keep cart and wishlist in step across tabs.
  window.addEventListener('storage', (e) => {
    if (e.key === CART_KEY) { cart = sanitizeCart(store.get(CART_KEY, [])); renderCart(); }
    if (e.key === WISH_KEY) { const w = store.get(WISH_KEY, []); wish = Array.isArray(w) ? w : []; renderWish(); }
  });

  /* ---------- Modals: size guide, quick view, size advisor, alerts, reviews, pop-up ---------- */
  function openModal(dlg, opener) {
    if (!dlg || dlg.open) return;
    dlg._opener = opener || document.activeElement;
    dlg.showModal();
    requestAnimationFrame(() => dlg.classList.add('is-open'));
  }
  function closeModal(dlg, instant) {
    if (!dlg || !dlg.open) return;
    dlg.classList.remove('is-open');
    const finish = () => {
      if (dlg.open) dlg.close();
      const o = dlg._opener;
      if (o && o.focus && document.contains(o)) o.focus({ preventScroll: true });
      dlg.dispatchEvent(new CustomEvent('tiziri:closed'));
    };
    if (instant || prefersReduced()) finish(); else setTimeout(finish, 300);
  }
  $$('dialog.modal').forEach((dlg) => {
    dlg.addEventListener('click', (e) => { if (e.target === dlg || e.target.closest('[data-modal-close]')) closeModal(dlg); });
    dlg.addEventListener('cancel', (e) => { e.preventDefault(); closeModal(dlg); });
  });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-open-modal]');
    if (b) { const d = document.getElementById(b.dataset.openModal); if (d) openModal(d, b); return; }
    const g = e.target.closest('[data-open-size-guide]');
    if (g) openModal($('#size-guide'), g);
  });

  /* ---------- Live search (header) ---------- */
  const searchDlg = $('#search');
  if (searchDlg) {
    const input = $('#search-input', searchDlg);
    const list = $('[data-search-list]', searchDlg);
    const hints = $('[data-search-hints]', searchDlg);
    const empty = $('[data-search-empty]', searchDlg);
    const all = $('[data-search-all]', searchDlg);
    const status = $('[data-search-status]', searchDlg);
    let results = [];
    let active = -1;
    let timer;
    let seq = 0;
    const openSearch = (opener) => {
      if (searchDlg.open) return;
      searchDlg._opener = opener || document.activeElement;
      searchDlg.showModal();
      root.classList.add('search-open');
      requestAnimationFrame(() => searchDlg.classList.add('is-open'));
      input.focus();
      catalog();
      if (input.value.trim()) run();
    };
    const closeSearch = () => {
      if (!searchDlg.open) return;
      searchDlg.classList.remove('is-open');
      root.classList.remove('search-open');
      const finish = () => { if (searchDlg.open) searchDlg.close(); const o = searchDlg._opener; if (o && o.focus) o.focus({ preventScroll: true }); };
      if (prefersReduced()) finish(); else setTimeout(finish, 250);
    };
    document.addEventListener('click', (e) => {
      const t = e.target.closest('[data-search-open]');
      if (!t) return;
      e.preventDefault();
      openSearch(t);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey || searchDlg.open || document.querySelector('dialog[open]')) return;
      const t = e.target;
      if (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
      e.preventDefault();
      openSearch(document.activeElement);
    });
    $('[data-search-close]', searchDlg).addEventListener('click', closeSearch);
    searchDlg.addEventListener('cancel', (e) => { e.preventDefault(); closeSearch(); });
    searchDlg.addEventListener('click', (e) => { if (e.target === searchDlg) closeSearch(); });
    const setActive = (i) => {
      active = i;
      $$('[role="option"]', list).forEach((o, k) => {
        o.setAttribute('aria-selected', String(k === i));
        if (k === i) o.scrollIntoView({ block: 'nearest' });
      });
      if (i >= 0) input.setAttribute('aria-activedescendant', `search-opt-${i}`); else input.removeAttribute('aria-activedescendant');
    };
    const highlight = (name, q) => {
      const span = el('span', 'so-name');
      const w = norm(q).split(/\s+/).filter(Boolean)[0] || '';
      const at = w ? norm(name).indexOf(w) : -1;
      if (at < 0) { span.textContent = name; return span; }
      span.append(name.slice(0, at), el('mark', '', name.slice(at, at + w.length)), name.slice(at + w.length));
      return span;
    };
    const render = (q, total) => {
      hints.hidden = true;
      list.replaceChildren(...results.map((p, i) => {
        const li = el('li', 'search-opt');
        li.id = `search-opt-${i}`;
        li.setAttribute('role', 'option');
        li.setAttribute('aria-selected', 'false');
        li.dataset.url = p.url;
        const img = el('img');
        img.src = mSmall(p.colors[0].imgs[0]); img.alt = ''; img.width = 56; img.height = 75; img.decoding = 'async';
        const txt = el('span', 'so-text');
        txt.append(highlight(p.name, q), el('span', 'so-meta', `${p.catName} · ${p.material}`));
        li.append(img, txt, el('span', 'so-price', fmt(p.price)));
        return li;
      }));
      const n = results.length;
      list.hidden = !n;
      empty.hidden = n > 0;
      $('[data-search-q]', empty).textContent = q;
      all.hidden = !n;
      all.href = `recherche.html?q=${encodeURIComponent(q)}`;
      all.firstChild.textContent = total > n ? `Voir les ${total} résultats ` : `Voir ${plural(total, 'le résultat', `les ${total} résultats`)} `;
      input.setAttribute('aria-expanded', String(n > 0));
      status.textContent = n ? `${total} ${plural(total, 'résultat', 'résultats')}` : 'Aucun résultat';
      setActive(-1);
    };
    const run = () => {
      const q = input.value.trim();
      const mine = ++seq;
      if (!q) {
        results = [];
        list.hidden = true; empty.hidden = true; all.hidden = true; hints.hidden = false;
        input.setAttribute('aria-expanded', 'false');
        status.textContent = '';
        setActive(-1);
        return;
      }
      catalog().then(({ list: prods }) => {
        if (mine !== seq) return;
        const found = searchProducts(prods, q);
        results = found.slice(0, 6);
        render(q, found.length);
      });
    };
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 90); });
    input.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        if (!results.length) return;
        e.preventDefault();
        // -1 is the text field itself: Down from the last option, or Up from the first, goes back to it
        let next = active + (e.key === 'ArrowDown' ? 1 : -1);
        if (next >= results.length) next = -1;
        else if (next < -1) next = results.length - 1;
        setActive(next);
      } else if (e.key === 'Enter' && active >= 0 && results[active]) {
        e.preventDefault();
        location.href = results[active].url;
      } else if (e.key === 'Escape') {
        e.preventDefault();
        closeSearch();
      }
    });
    list.addEventListener('click', (e) => { const o = e.target.closest('[role="option"]'); if (o) location.href = o.dataset.url; });
    list.addEventListener('mousemove', (e) => {
      const o = e.target.closest('[role="option"]');
      if (o) { const i = $$('[role="option"]', list).indexOf(o); if (i !== active) setActive(i); }
    });
    $$('[data-search-term]', searchDlg).forEach((b) => b.addEventListener('click', () => { input.value = b.dataset.searchTerm; run(); input.focus(); }));
    $('[data-search-form]', searchDlg).addEventListener('submit', (e) => { if (!input.value.trim()) e.preventDefault(); });
  }

  /* ---------- Search results page ---------- */
  const resGrid = $('[data-results-grid]');
  if (resGrid) {
    const form = $('[data-results-form]');
    const input = $('#results-input');
    const countEl = $('[data-results-count]');
    const emptyBox = $('[data-results-empty]');
    const cards = $$('.card', resGrid);
    let timer;
    const run = (q) => catalog().then(({ list }) => {
      const hits = q ? searchProducts(list, q) : [];
      const order = new Map(hits.map((p, i) => [p.slug, i]));
      const frag = document.createDocumentFragment();
      [...cards].sort((a, b) => (order.has(a.dataset.slug) ? order.get(a.dataset.slug) : 99) - (order.has(b.dataset.slug) ? order.get(b.dataset.slug) : 99))
        .forEach((c) => { c.hidden = !order.has(c.dataset.slug); if (!c.hidden) c.classList.add('visible'); frag.appendChild(c); });
      resGrid.appendChild(frag);
      resGrid.hidden = !hits.length;
      emptyBox.hidden = hits.length > 0;
      $('.shop-empty-title', emptyBox).textContent = q ? `Aucun résultat pour « ${q} »` : 'Que cherchez-vous ?';
      countEl.textContent = q ? (hits.length ? `${hits.length} ${plural(hits.length, 'résultat', 'résultats')} pour « ${q} »` : '') : '';
      document.title = q ? `« ${q} » : recherche | Tiziri` : 'Recherche | Tiziri';
      document.documentElement.classList.remove('res-pending');
    });
    const go = () => {
      const q = input.value.trim().slice(0, 60);
      history.replaceState(null, '', q ? `${location.pathname}?q=${encodeURIComponent(q)}` : location.pathname);
      run(q);
    };
    form.addEventListener('submit', (e) => { e.preventDefault(); go(); });
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(go, 220); });
    input.value = (new URLSearchParams(location.search).get('q') || '').slice(0, 60);
    run(input.value.trim());
  }

  /* ---------- Quick view ---------- */
  const qv = $('#quick-view');
  if (qv) {
    const img = $('[data-qv-img]', qv);
    const thumbs = $('[data-qv-thumbs]', qv);
    const form = $('[data-qv-form]', qv);
    const colorsBox = $('[data-qv-colors]', qv);
    const sizesBox = $('[data-qv-sizes]', qv);
    const sizeGroup = $('[data-qv-size-group]', qv);
    const sizeName = $('[data-qv-size-name]', qv);
    const sizeErr = $('[data-qv-size-error]', qv);
    const stockLine = $('[data-qv-stock]', qv);
    const stockText = $('[data-qv-stock-text]', qv);
    const link = $('[data-qv-link]', qv);
    let prod = null; let color = null; let shown = 0;
    const showImg = (i) => {
      shown = i;
      const m = color.imgs[i];
      img.srcset = mSrcset(m); img.sizes = '(max-width: 700px) 90vw, 420px'; img.src = mSrc(m);
      img.alt = `${prod.name}, ${color.label.toLowerCase()}, vue ${i + 1}`;
      $$('button', thumbs).forEach((b, k) => b.setAttribute('aria-current', String(k === i)));
    };
    const fillGallery = () => {
      thumbs.replaceChildren(...color.imgs.map((m, i) => {
        const li = el('li');
        const b = el('button', 'qv-thumb');
        b.type = 'button';
        b.setAttribute('aria-label', `Voir l’image ${i + 1}`);
        const t = el('img'); t.src = mSmall(m); t.alt = ''; t.width = 60; t.height = 80;
        b.appendChild(t);
        b.addEventListener('click', () => showImg(i));
        li.appendChild(b);
        return li;
      }));
      showImg(0);
      link.href = prod.url + (color === prod.colors[0] ? '' : `?couleur=${color.key}`);
    };
    const selSize = () => { const r = $('input[name="qv-taille"]:checked', form); return r ? r.value : ''; };
    const updStock = () => {
      const s = selSize();
      const total = Object.values(prod.stock).reduce((a, b) => a + b, 0);
      const q = s ? prod.stock[s] : total;
      const low = s ? q > 0 && q <= 2 : total <= 4;
      stockText.textContent = s ? (low ? `Plus que ${q} ${plural(q, 'pièce', 'pièces')} en ${sizeLabel(s)}` : `En stock en ${sizeLabel(s)}`) : (low ? `Dernières pièces : plus que ${total}` : 'En stock, expédié sous 24 h');
      stockLine.classList.toggle('is-low', low);
      if (sizeName) sizeName.textContent = s ? sizeLabel(s) : 'à choisir';
    };
    async function openQV(slug, colorKey, opener) {
      const { by } = await catalog();
      const p = by[slug];
      if (!p) { location.href = `produit-${slug}.html`; return; }
      prod = p;
      color = p.colors.find((c) => c.key === colorKey) || p.colors[0];
      $('[data-qv-kicker]', qv).textContent = `${p.catName} · ${p.material}`;
      $('[data-qv-name]', qv).textContent = p.name;
      $('[data-qv-price]', qv).textContent = fmt(p.price);
      const rate = $('[data-qv-rating]', qv);
      const st = el('span', 'stars'); st.style.setProperty('--r', p.rating); st.setAttribute('role', 'img');
      st.setAttribute('aria-label', `Note : ${String(p.rating).replace('.', ',')} sur 5`);
      rate.replaceChildren(st, el('span', '', `${String(p.rating.toFixed(1)).replace('.', ',')} · ${p.reviews} avis exemples`));
      $('[data-qv-color-name]', qv).textContent = color.label;
      colorsBox.replaceChildren(...p.colors.map((c) => {
        const lab = el('label', 'color-opt');
        const inp = el('input'); inp.type = 'radio'; inp.name = 'qv-couleur'; inp.value = c.key; inp.checked = c === color;
        const sw = el('span', 'sw'); sw.style.setProperty('--sw', c.sw);
        lab.append(inp, sw, el('span', 'sr-only', c.label));
        return lab;
      }));
      const sizes = Object.entries(p.stock);
      const tu = sizes.length === 1 && sizes[0][0] === 'TU';
      sizeGroup.classList.toggle('is-one-size', tu);
      sizesBox.replaceChildren(...sizes.map(([s, q]) => {
        const lab = el('label', `size-opt${q === 0 ? ' is-out' : ''}`);
        const inp = el('input'); inp.type = 'radio'; inp.name = 'qv-taille'; inp.value = s; inp.disabled = q === 0; inp.checked = tu && q > 0;
        lab.append(inp, el('span', '', sizeLabel(s)));
        if (q === 0) lab.append(el('span', 'sr-only', ' (épuisée)'));
        return lab;
      }));
      sizeErr.hidden = true;
      sizeGroup.classList.remove('has-error');
      fillGallery();
      updStock();
      const addBtn = $('[data-qv-add]', qv);
      addBtn.classList.remove('is-added');
      $('span', addBtn).textContent = 'Ajouter au panier';
      openModal(qv, opener);
    }
    document.addEventListener('click', (e) => {
      const b = e.target.closest('[data-qv]');
      if (!b) return;
      e.preventDefault();
      const card = b.closest('.card');
      openQV(b.dataset.qv, card ? card.dataset.color : null, b);
    });
    form.addEventListener('change', (e) => {
      if (e.target.name === 'qv-couleur') {
        color = prod.colors.find((c) => c.key === e.target.value) || prod.colors[0];
        $('[data-qv-color-name]', qv).textContent = color.label;
        fillGallery();
      }
      if (e.target.name === 'qv-taille') { sizeErr.hidden = true; sizeGroup.classList.remove('has-error'); updStock(); }
    });
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const s = selSize();
      if (!s) {
        sizeErr.hidden = false;
        sizeGroup.classList.add('has-error');
        const first = $('input[name="qv-taille"]:not(:disabled)', form);
        if (first) first.focus();
        return;
      }
      const item = { slug: prod.slug, name: prod.name, price: prod.price, size: s, color: color.key, colorLabel: color.label,
        img: mSmall(color.imgs[0]), url: prod.url + (color === prod.colors[0] ? '' : `?couleur=${color.key}`), max: prod.stock[s] || 1 };
      if (!addToCart(item)) return;
      // The photo flies from the dialog, so it closes at once (the clone sits above the page).
      added(`« ${item.name} » (${sizeLabel(s)}) ajoutée au panier`, img);
      closeModal(qv, true);
    });
  }

  /* ---------- Recently viewed ---------- */
  let recent = store.get(RECENT_KEY, []);
  recent = Array.isArray(recent) ? recent.filter((s) => typeof s === 'string' && SLUG_RE.test(s)).slice(0, 8) : [];
  const pdp = $('[data-product]');
  if (pdp) {
    recent = [pdp.dataset.slug, ...recent.filter((s) => s !== pdp.dataset.slug)].slice(0, 8);
    store.set(RECENT_KEY, recent);
  }
  const recentBox = $('[data-recent]');
  if (recentBox) {
    const slugs = recent.filter((s) => !pdp || s !== pdp.dataset.slug);
    if (slugs.length) {
      idle(() => catalog().then(({ by }) => {
        const items = slugs.map((s) => by[s]).filter(Boolean).slice(0, 6);
        if (!items.length) return;
        $('[data-recent-list]', recentBox).replaceChildren(...items.map((p) => {
          const li = el('li');
          const a = el('a', 'recent-card'); a.href = p.url;
          const fig = el('span', 'recent-media');
          const im = el('img'); im.src = mSrc(p.colors[0].imgs[0], 480); im.alt = ''; im.width = 240; im.height = 320; im.loading = 'lazy'; im.decoding = 'async';
          fig.appendChild(im);
          a.append(fig, el('span', 'recent-name', p.name), el('span', 'recent-price', fmt(p.price)));
          li.appendChild(a);
          return li;
        }));
        recentBox.hidden = false;
      }));
    }
    $('[data-recent-clear]', recentBox).addEventListener('click', () => {
      recent = pdp ? [pdp.dataset.slug] : [];
      store.set(RECENT_KEY, recent);
      recentBox.hidden = true;
      toast('Historique effacé');
    });
  }

  /* ---------- Product page: gallery, zoom, lightbox, colours, sizes, add to cart ---------- */
  if (pdp) {
    const gTrack = $('[data-g-track]', pdp);
    const slides = $$('.g-slide', pdp);
    const thumbs = $$('[data-thumb]', pdp);
    const dots = $$('.g-dots span', pdp);
    let current = 0;
    const setCurrent = (i) => {
      current = i;
      thumbs.forEach((t, k) => t.setAttribute('aria-current', String(k === i)));
      dots.forEach((d, k) => d.classList.toggle('is-on', k === i));
    };
    setCurrent(0);
    const goTo = (i, instant) => { gTrack.scrollTo({ left: slides[i].offsetLeft - gTrack.offsetLeft, behavior: instant || prefersReduced() ? 'auto' : 'smooth' }); setCurrent(i); };
    thumbs.forEach((t) => t.addEventListener('click', () => goTo(parseInt(t.dataset.thumb, 10))));
    let st;
    gTrack.addEventListener('scroll', () => {
      clearTimeout(st);
      st = setTimeout(() => setCurrent(Math.round(gTrack.scrollLeft / Math.max(1, gTrack.clientWidth))), 60);
    }, { passive: true });
    gTrack.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight' && current < slides.length - 1) { e.preventDefault(); goTo(current + 1); }
      if (e.key === 'ArrowLeft' && current > 0) { e.preventDefault(); goTo(current - 1); }
    });
    // Hover zoom (mouse only)
    const fine = window.matchMedia('(hover: hover) and (pointer: fine)');
    $$('[data-zoom]', pdp).forEach((z) => {
      z.addEventListener('pointermove', (e) => {
        if (!fine.matches || e.pointerType !== 'mouse') return;
        const r = z.getBoundingClientRect();
        z.style.setProperty('--zx', `${((e.clientX - r.left) / r.width) * 100}%`);
        z.style.setProperty('--zy', `${((e.clientY - r.top) / r.height) * 100}%`);
        z.classList.add('is-zooming');
      });
      z.addEventListener('pointerleave', () => z.classList.remove('is-zooming'));
    });
    // Lightbox (reads the current colour's photos when it opens)
    const lb = $('#lightbox');
    if (lb) {
      const lbImg = $('img', lb);
      const cap = $('.lb-caption', lb);
      let li = 0;
      const full = () => $$('[data-zoom]', pdp).map((z) => ({ src: z.dataset.full, alt: ($('img', z) || {}).alt || '' }));
      const showLb = (i) => {
        const f = full();
        li = (i + f.length) % f.length;
        lbImg.src = f[li].src; lbImg.alt = f[li].alt;
        cap.textContent = `${f[li].alt} · ${li + 1} / ${f.length}`;
      };
      $$('[data-zoom]', pdp).forEach((z, i) => z.addEventListener('click', () => {
        z.classList.remove('is-zooming');
        showLb(i);
        lb._opener = z;
        lb.showModal();
      }));
      $('[data-lightbox-close]', lb).addEventListener('click', () => lb.close());
      $('[data-lightbox-prev]', lb).addEventListener('click', () => showLb(li - 1));
      $('[data-lightbox-next]', lb).addEventListener('click', () => showLb(li + 1));
      lb.addEventListener('click', (e) => { if (e.target === lb) lb.close(); });
      lb.addEventListener('keydown', (e) => { if (e.key === 'ArrowRight') showLb(li + 1); if (e.key === 'ArrowLeft') showLb(li - 1); });
      lb.addEventListener('close', () => { if (lb._opener) lb._opener.focus({ preventScroll: true }); });
      if (slides.length < 2) $$('.lb-nav', lb).forEach((b) => { b.hidden = true; });
    }

    // Options
    const form = $('[data-add-form]', pdp);
    const colorName = $('[data-color-name]', pdp);
    const sizeName = $('[data-size-name]', pdp);
    const sizeError = $('[data-size-error]', pdp);
    const stockLine = $('[data-stock-line]', pdp);
    const stockText = $('[data-stock-text]', pdp);
    const sizeInputs = $$('input[name="taille"]', form);
    const sizeGroup = sizeInputs.length ? sizeInputs[0].closest('.opt-group') : null;
    const qtyOf = (i) => parseInt(i.dataset.stock, 10) || 0;
    const available = sizeInputs.filter((i) => qtyOf(i) > 0);
    if (sizeInputs.length === 1 && available.length === 1) available[0].checked = true;
    const addBtn = $('[data-add-btn]', form);
    const addLabel = $('span', addBtn);
    const sticky = $('[data-sticky-atc]');
    const stickySize = sticky && $('[data-sticky-size]', sticky);
    const stockAlert = $('#stock-alert');
    const bundleMain = $('.bundle-item[data-main]');
    const selected = () => sizeInputs.find((i) => i.checked);
    const updateStock = () => {
      const sel = selected();
      const total = parseInt(stockLine.dataset.total, 10) || 0;
      let msg; let low = false; let out = false;
      if (sel) {
        const q = qtyOf(sel);
        out = q === 0;
        low = q > 0 && q <= 2;
        msg = out ? `Épuisée en ${sizeLabel(sel.value)} : nous pouvons vous prévenir de son retour` : low ? `Plus que ${q} ${plural(q, 'pièce', 'pièces')} en ${sizeLabel(sel.value)}` : `En stock en ${sizeLabel(sel.value)}, expédiée sous 24 h`;
      } else {
        out = total === 0;
        low = total > 0 && total <= 4;
        msg = out ? 'Épuisé' : low ? `Dernières pièces : plus que ${total} en stock` : 'En stock, expédié sous 24 h';
      }
      stockText.textContent = msg;
      stockLine.classList.toggle('is-low', low);
      stockLine.classList.toggle('is-out', out);
      const alertMode = !!(sel && out);
      addBtn.classList.toggle('is-alert', alertMode);
      addLabel.textContent = alertMode ? 'Me prévenir du retour' : 'Ajouter au panier';
      if (stickySize) stickySize.textContent = sel ? `Taille ${sizeLabel(sel.value)}${out ? ' (épuisée)' : ''}` : 'Taille à choisir';
    };
    updateStock();
    // Colour: swap the gallery photos, keep the choice in the address (?couleur=)
    const applyColor = (input, initial) => {
      if (colorName) colorName.textContent = input.dataset.label;
      let data = null;
      try { data = input.dataset.imgs ? JSON.parse(input.dataset.imgs) : null; } catch (err) { data = null; }
      if (data) {
        slides.forEach((s, i) => {
          const d = data[i];
          if (!d) return;
          const im = $('img', s);
          im.alt = `${pdp.dataset.name}, ${input.dataset.label.toLowerCase()}, vue ${i + 1}`;
          if (initial) { im.srcset = d.srcset; im.src = d.src; } else swapImg(im, d.src, d.srcset);
          $('[data-zoom]', s).dataset.full = d.full;
        });
        thumbs.forEach((t, i) => { if (data[i]) $('img', t).src = data[i].thumb; });
        pdp.dataset.img = data[0].thumb;
        if (sticky) $('[data-sticky-img]', sticky).src = data[0].thumb;
        if (!initial) goTo(0, true);
      }
      const first = $('input[name="couleur"]', form) === input;
      pdp.dataset.colorUrl = first ? '' : `?couleur=${input.value}`;
      if (!initial && data) history.replaceState(null, '', `${location.pathname}${pdp.dataset.colorUrl}${location.hash}`);
      if (bundleMain) {
        bundleMain.dataset.color = input.value;
        bundleMain.dataset.colorLabel = input.dataset.label;
        if (data) { bundleMain.dataset.img = data[0].thumb; const bi = $('.bundle-thumb img', bundleMain); if (bi) { bi.srcset = data[0].srcset; bi.src = data[0].src; } }
      }
      const sc = stockAlert && $('[data-stock-color]', stockAlert);
      if (sc) sc.value = input.dataset.label;
    };
    const wanted = new URLSearchParams(location.search).get('couleur');
    const wantedInput = wanted && $$('input[name="couleur"]', form).find((i) => i.value === wanted);
    if (wantedInput && !wantedInput.checked) { wantedInput.checked = true; applyColor(wantedInput, true); }
    form.addEventListener('change', (e) => {
      if (e.target.name === 'couleur') applyColor(e.target, false);
      if (e.target.name === 'taille') {
        if (sizeName) sizeName.textContent = sizeLabel(e.target.value);
        sizeError.hidden = true;
        if (sizeGroup) sizeGroup.classList.remove('has-error');
        updateStock();
        // the look below starts with the same size
        const bs = bundleMain && $('[data-bundle-size]', bundleMain);
        if (bs && qtyOf(e.target) > 0) { bs.value = e.target.value; bs.dispatchEvent(new Event('change', { bubbles: true })); }
      }
    });
    const askSize = () => {
      sizeError.hidden = false;
      if (sizeGroup) sizeGroup.classList.add('has-error');
      (available[0] || sizeInputs[0]).focus({ preventScroll: true });
      if (sizeGroup) sizeGroup.scrollIntoView({ block: 'center', behavior: prefersReduced() ? 'auto' : 'smooth' });
    };
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const size = selected();
      if (!size) { askSize(); return; }
      if (qtyOf(size) === 0) {
        if (stockAlert) { const s = $('#st-size', stockAlert); if (s) s.value = size.value; openModal(stockAlert, addBtn); }
        return;
      }
      const color = $('input[name="couleur"]:checked', form);
      const item = { slug: pdp.dataset.slug, name: pdp.dataset.name, price: parseInt(pdp.dataset.price, 10) || 0, size: size.value,
        color: color ? color.value : '', colorLabel: color ? color.dataset.label : '', img: pdp.dataset.img,
        url: pdp.dataset.url + (pdp.dataset.colorUrl || ''), max: qtyOf(size) || 1 };
      if (!addToCart(item)) return;
      addBtn.classList.add('is-added');
      addLabel.textContent = 'Ajoutée au panier';
      setTimeout(() => { addBtn.classList.remove('is-added'); updateStock(); }, 2200);
      const visible = slides[current] && $('img', slides[current]);
      added(`« ${item.name} » (${sizeLabel(item.size)}) ajoutée au panier`, visible);
    });

    // Sticky add-to-cart bar (mobile), once the main button has scrolled away
    // (a scroll check, not an IntersectionObserver: a jump to #avis skips the button without ever crossing it)
    if (sticky) {
      const mq = window.matchMedia('(max-width: 900px)');
      let shown = false; let ticking = false;
      const setSticky = () => {
        ticking = false;
        const on = mq.matches && addBtn.getBoundingClientRect().bottom < 0;
        if (on === shown) return;
        shown = on;
        sticky.classList.toggle('is-on', on);
        sticky.toggleAttribute('inert', !on);
        root.classList.toggle('sticky-atc-on', on);
      };
      window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(setSticky); } }, { passive: true });
      mq.addEventListener('change', setSticky);
      setSticky();
      $('[data-sticky-add]', sticky).addEventListener('click', () => {
        if (!selected()) { askSize(); return; }
        if (form.requestSubmit) form.requestSubmit(); else form.dispatchEvent(new Event('submit', { cancelable: true }));
      });
    }

    // Size advisor
    const adv = $('#size-advisor');
    if (adv) {
      const aForm = $('[data-advisor-form]', adv);
      const result = $('[data-advisor-result]', adv);
      const h = $('#sa-height', adv);
      const w = $('#sa-weight', adv);
      const ORDER = ['XS', 'S', 'M', 'L', 'XL'];
      const sizes = sizeInputs.map((i) => i.value).filter((s) => ORDER.includes(s));
      let advice = null;
      const syncOut = () => { $('[data-out="cm"]', adv).textContent = `${h.value} cm`; $('[data-out="kg"]', adv).textContent = `${w.value} kg`; };
      const saved = store.get(FIT_KEY, null);
      if (saved && typeof saved === 'object') {
        if (+saved.h >= 145 && +saved.h <= 190) h.value = saved.h;
        if (+saved.w >= 40 && +saved.w <= 120) w.value = saved.w;
        const r = saved.fit && $(`input[name="coupe"][value="${saved.fit}"]`, aForm);
        if (r) r.checked = true;
      }
      syncOut();
      [h, w].forEach((r) => r.addEventListener('input', syncOut));
      aForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const hv = +h.value; const wv = +w.value;
        const fit = ($('input[name="coupe"]:checked', aForm) || {}).value || 'juste';
        store.set(FIT_KEY, { h: hv, w: wv, fit });
        const ample = ['abayas', 'kimonos'].includes(aForm.dataset.cat);
        const ref = wv - (hv - 165) * 0.45;   // weight brought back to a 1.65 m reference
        let i = ref < 50 ? 0 : ref < 57 ? 1 : ref < 66 ? 2 : ref < 77 ? 3 : 4;
        if (fit === 'ample') i += 1;
        if (fit === 'ajustee' && ample) i -= 1;
        i = Math.max(0, Math.min(4, i));
        let size = ORDER[i];
        if (!sizes.includes(size)) size = sizes.slice().sort((a, b) => Math.abs(ORDER.indexOf(a) - i) - Math.abs(ORDER.indexOf(b) - i))[0];
        const input = sizeInputs.find((x) => x.value === size);
        const q = input ? qtyOf(input) : 0;
        const fitTxt = { ajustee: 'ajustée', juste: 'juste', ample: 'ample' }[fit];
        let txt = `Pour ${hv} cm et ${wv} kg, avec une coupe ${fitTxt}, nous vous conseillons le ${size}.`;
        if (ample) txt += ' Nos abayas et kimonos sont amples : c’est déjà pris en compte.';
        if (q === 0) txt += ' Cette taille est épuisée pour le moment : choisissez-la pour être prévenue de son retour.';
        else if (q <= 2) txt += ` Plus que ${q} ${plural(q, 'pièce', 'pièces')} dans cette taille.`;
        advice = size;
        $('[data-adv-size]', adv).textContent = size;
        $('[data-adv-text]', adv).textContent = txt;
        $('[data-adv-apply]', adv).textContent = `Choisir la taille ${size}`;
        aForm.hidden = true;
        result.hidden = false;
        result.focus();
      });
      $('[data-adv-apply]', adv).addEventListener('click', () => {
        const input = sizeInputs.find((x) => x.value === advice);
        if (input) { input.checked = true; input.dispatchEvent(new Event('change', { bubbles: true })); adv._opener = input; }
        closeModal(adv);
        toast(`Taille ${advice} sélectionnée`);
      });
      $('[data-adv-retry]', adv).addEventListener('click', () => { result.hidden = true; aForm.hidden = false; h.focus(); });
      adv.addEventListener('tiziri:closed', () => { result.hidden = true; aForm.hidden = false; });
    }
  }

  /* ---------- Complete the look (bundle) ---------- */
  const bundleForm = $('[data-bundle-form]');
  if (bundleForm) {
    const sec = bundleForm.closest('[data-bundle]');
    const id = sec.dataset.bundle;
    const rate = parseInt(sec.dataset.rate, 10) || 0;
    const rows = $$('.bundle-item', bundleForm);
    const btn = $('[data-bundle-add]', bundleForm);
    const err = $('[data-bundle-error]', bundleForm);
    const picked = () => rows.filter((r) => $('[data-bundle-pick]', r).checked);
    const upd = () => {
      const p = picked();
      const full = p.reduce((n, r) => n + (+r.dataset.price), 0);
      const cut = p.length >= 2 ? p.reduce((n, r) => n + Math.round(+r.dataset.price * rate / 100), 0) : 0;
      rows.forEach((r) => r.classList.toggle('is-off', !p.includes(r)));
      $('[data-bundle-full]', bundleForm).textContent = cut ? fmt(full) : '';
      $('[data-bundle-price]', bundleForm).textContent = fmt(full - cut);
      $('[data-bundle-save]', bundleForm).textContent = cut ? `Vous économisez ${fmt(cut)}` : (p.length === 1 ? `Ajoutez une autre pièce pour profiter des −${rate} %` : '');
      $('span', btn).textContent = p.length >= 2 ? `Ajouter les ${p.length} pièces` : p.length ? 'Ajouter la pièce' : 'Choisissez une pièce';
      btn.disabled = !p.length;
      err.hidden = true;
    };
    bundleForm.addEventListener('change', (e) => {
      if (e.target.matches('[data-bundle-size]')) e.target.classList.remove('has-error');
      upd();
    });
    bundleForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const p = picked();
      if (!p.length) return;
      const missing = p.filter((r) => { const s = $('[data-bundle-size]', r); return s && !s.value; });
      if (missing.length) {
        missing.forEach((r) => $('[data-bundle-size]', r).classList.add('has-error'));
        err.textContent = `Choisissez la taille : ${missing.map((r) => r.dataset.name).join(', ')}.`;
        err.hidden = false;
        $('[data-bundle-size]', missing[0]).focus();
        return;
      }
      const tag = p.length >= 2 ? id : '';
      let n = 0;
      p.forEach((r) => {
        const s = $('[data-bundle-size]', r);
        const size = s ? s.value : 'TU';
        const stock = parseStock(r.dataset.stock);
        const colorUrl = r.hasAttribute('data-main') && pdp ? (pdp.dataset.colorUrl || '') : '';
        if (addToCart({ slug: r.dataset.slug, name: r.dataset.name, price: +r.dataset.price, size, color: r.dataset.color,
          colorLabel: r.dataset.colorLabel, img: r.dataset.img, url: r.dataset.url + colorUrl, max: stock[size] || 1, bundle: tag }, 1, true)) n += 1;
      });
      if (!n) { toast('Ces pièces sont déjà dans votre panier, au maximum du stock.'); return; }
      added(p.length >= 2 ? `Le look est dans votre panier (${n} ${plural(n, 'pièce', 'pièces')}, −${rate} %)` : `« ${p[0].dataset.name} » ajoutée au panier`, $('.bundle-thumb img', p[0]));
    });
    upd();
  }

  /* ---------- Reviews: filter by rating, star input ---------- */
  const revBox = $('[data-reviews]');
  if (revBox) {
    const items = $$('.rev', revBox);
    const countEl = $('[data-rev-count]', revBox);
    const allBtn = $('.rev-toolbar [data-rev-filter="all"]', revBox);
    const bars = $$('.rev-bar', revBox);
    const total = items.length;
    const setFilter = (k) => {
      items.forEach((li) => { li.hidden = k !== 'all' && li.dataset.rating !== k; });
      bars.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.revFilter === k)));
      const n = items.filter((li) => !li.hidden).length;
      countEl.textContent = k === 'all' ? `${total} avis exemples` : `${n} ${plural(n, 'avis exemple', 'avis exemples')} à ${k} ${plural(+k, 'étoile', 'étoiles')}`;
      allBtn.hidden = k === 'all';
    };
    revBox.addEventListener('click', (e) => {
      const b = e.target.closest('[data-rev-filter]');
      if (!b || b.disabled) return;
      const k = b.dataset.revFilter;
      setFilter(b.getAttribute('aria-pressed') === 'true' ? 'all' : k);
    });
  }
  $$('.rate[data-rate]').forEach((rate) => {
    const inputs = $$('input', rate);
    const paint = (v) => { rate.dataset.value = String(v || 0); };
    const current = () => { const c = inputs.find((i) => i.checked); return c ? +c.value : 0; };
    rate.addEventListener('change', () => { paint(current()); const f = inputs[0]; if (f.closest('.has-error')) validate(f); });
    rate.addEventListener('pointerover', (e) => { const l = e.target.closest('.rate-star'); if (l) paint($('input', l).value); });
    rate.addEventListener('pointerleave', () => paint(current()));
    const form = rate.closest('form');
    if (form) form.addEventListener('reset', () => setTimeout(() => paint(0)));
  });

  /* ---------- Lookbook hotspots ---------- */
  const spotBoxes = $$('[data-spots-box]');
  if (spotBoxes.length) {
    const place = () => spotBoxes.forEach((box) => {
      const img = $('img', box);
      if (!img) return;
      const bw = box.clientWidth; const bh = box.clientHeight;
      const nw = +img.getAttribute('width') || 1; const nh = +img.getAttribute('height') || 1;
      const s = Math.max(bw / nw, bh / nh);
      const dw = nw * s; const dh = nh * s;
      const ox = (bw - dw) / 2; const oy = (bh - dh) / 2;   // object-fit: cover, centred
      $$('.spot', box).forEach((sp) => {
        const x = ox + (+sp.dataset.x) * dw; const y = oy + (+sp.dataset.y) * dh;
        sp.style.left = `${x}px`; sp.style.top = `${y}px`;
        sp.hidden = x < 16 || y < 16 || x > bw - 16 || y > bh - 16;
        sp.classList.toggle('flip-x', x > bw * 0.55);
        sp.classList.toggle('flip-y', y > bh * 0.62);
      });
    });
    const closeAll = (except) => $$('.spot-dot[aria-expanded="true"]').forEach((d) => {
      if (d === except) return;
      d.setAttribute('aria-expanded', 'false');
      document.getElementById(d.getAttribute('aria-controls')).hidden = true;
      d.closest('.spot').classList.remove('is-open');
    });
    // keep the open card inside the visible photo (it is clipped by the frame)
    const fit = (pop) => {
      const frame = pop.closest('.look-media');
      if (!frame) return;
      pop.style.setProperty('--dx', '0px');
      const b = frame.getBoundingClientRect(); const r = pop.getBoundingClientRect();
      let dx = 0;
      if (r.left < b.left + 10) dx = b.left + 10 - r.left;
      else if (r.right > b.right - 10) dx = b.right - 10 - r.right;
      pop.style.setProperty('--dx', `${Math.round(dx)}px`);
    };
    document.addEventListener('click', (e) => {
      const d = e.target.closest('.spot-dot');
      if (!d) { if (!e.target.closest('.spot-pop')) closeAll(); return; }
      const on = d.getAttribute('aria-expanded') !== 'true';
      closeAll(d);
      d.setAttribute('aria-expanded', String(on));
      const pop = document.getElementById(d.getAttribute('aria-controls'));
      pop.hidden = !on;
      d.closest('.spot').classList.toggle('is-open', on);
      if (on) fit(pop);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      const open = $('.spot-dot[aria-expanded="true"]');
      if (open) { closeAll(); open.focus(); }
    });
    place();
    let rt;
    window.addEventListener('resize', () => { cancelAnimationFrame(rt); rt = requestAnimationFrame(place); });
    window.addEventListener('load', place, { once: true });
  }

  /* ---------- Shop: filters, sorting, URL state (no reload) ---------- */
  const shopGrid = $('[data-shop-grid]');
  if (shopGrid) {
    const cards = $$('.card', shopGrid);
    const fform = $('[data-filter-form]');
    const filters = $('[data-filters]');
    const scrim = $('.filters-scrim');
    const openBtn = $('[data-filters-open]');
    const sortSel = $('[data-sort]');
    const tabs = $$('[data-cat-tab]');
    const rMin = $('#price-min');
    const rMax = $('#price-max');
    const PMAX = parseInt(rMax.max, 10);
    const CAT_LABEL = Object.fromEntries(tabs.map((t) => [t.dataset.catTab, t.firstChild.textContent.trim()]));
    const COLOR_LABEL = Object.fromEntries($$('input[name="couleur"]', fform).map((i) => [i.value, i.closest('label').title]));
    const state = { cat: 'all', sizes: [], colors: [], min: 0, max: PMAX, nouveautes: false, sort: 'nouveautes' };

    const readURL = () => {
      const q = new URLSearchParams(location.search);
      const cat = q.get('categorie');
      state.cat = cat && CAT_LABEL[cat] ? cat : 'all';
      state.sizes = (q.get('taille') || '').split(',').filter((s) => ['XS', 'S', 'M', 'L', 'XL', 'TU'].includes(s));
      state.colors = (q.get('couleur') || '').split(',').filter((c) => COLOR_LABEL[c]);
      const mn = parseInt(q.get('prix-min'), 10); const mx = parseInt(q.get('prix-max'), 10);
      state.min = Number.isFinite(mn) ? Math.max(0, Math.min(mn, PMAX)) : 0;
      state.max = Number.isFinite(mx) ? Math.max(state.min, Math.min(mx, PMAX)) : PMAX;
      state.nouveautes = q.get('nouveautes') === '1';
      const t = q.get('tri');
      state.sort = ['nouveautes', 'popularite', 'prix-asc', 'prix-desc'].includes(t) ? t : 'nouveautes';
    };
    const writeURL = () => {
      const q = new URLSearchParams();
      if (state.cat !== 'all') q.set('categorie', state.cat);
      if (state.sizes.length) q.set('taille', state.sizes.join(','));
      if (state.colors.length) q.set('couleur', state.colors.join(','));
      if (state.min > 0) q.set('prix-min', String(state.min));
      if (state.max < PMAX) q.set('prix-max', String(state.max));
      if (state.nouveautes) q.set('nouveautes', '1');
      if (state.sort !== 'nouveautes') q.set('tri', state.sort);
      const s = q.toString();
      history.replaceState(null, '', `${location.pathname}${s ? `?${s}` : ''}`);
    };
    const paintRange = () => {
      const box = $('[data-range]');
      const fill = $('[data-range-fill]');
      fill.style.setProperty('--a', `${(state.min / PMAX) * 100}%`);
      fill.style.setProperty('--b', `${100 - (state.max / PMAX) * 100}%`);
      $('[data-range-min]').textContent = plain(state.min);
      $('[data-range-max]').textContent = plain(state.max);
      rMin.setAttribute('aria-valuetext', plain(state.min));
      rMax.setAttribute('aria-valuetext', plain(state.max));
      box.classList.toggle('is-set', state.min > 0 || state.max < PMAX);
    };
    const syncControls = () => {
      tabs.forEach((t) => t.setAttribute('aria-pressed', String(t.dataset.catTab === state.cat)));
      $$('input[name="taille"]', fform).forEach((i) => { i.checked = state.sizes.includes(i.value); });
      $$('input[name="couleur"]', fform).forEach((i) => { i.checked = state.colors.includes(i.value); });
      $('input[name="nouveautes"]', fform).checked = state.nouveautes;
      rMin.value = String(state.min); rMax.value = String(state.max);
      sortSel.value = state.sort;
      paintRange();
    };
    const matches = (c) => {
      if (state.cat !== 'all' && c.dataset.cat !== state.cat) return false;
      if (state.nouveautes && c.dataset.new !== '1') return false;
      const price = parseInt(c.dataset.price, 10);
      if (price < state.min || price > state.max) return false;
      if (state.sizes.length) { const s = c.dataset.sizes.split(' '); if (!state.sizes.some((x) => s.includes(x))) return false; }
      if (state.colors.length) { const f = c.dataset.colors.split(' '); if (!state.colors.some((x) => f.includes(x))) return false; }
      return true;
    };
    const sorters = {
      nouveautes: (a, b) => (b.dataset.new - a.dataset.new) || (a.dataset.order - b.dataset.order),
      popularite: (a, b) => b.dataset.pop - a.dataset.pop,
      'prix-asc': (a, b) => (a.dataset.price - b.dataset.price) || (a.dataset.order - b.dataset.order),
      'prix-desc': (a, b) => (b.dataset.price - a.dataset.price) || (a.dataset.order - b.dataset.order),
    };
    let apply;
    const renderPills = () => {
      const box = $('[data-active-filters]');
      const pills = [];
      const pill = (label, fn) => {
        const b = el('button', 'af-pill');
        b.type = 'button';
        b.setAttribute('aria-label', `Retirer le filtre ${label}`);
        b.innerHTML = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
        b.prepend(document.createTextNode(label));
        b.addEventListener('click', () => { fn(); apply(); });
        pills.push(b);
      };
      state.sizes.forEach((s) => pill(sizeLabel(s), () => { state.sizes = state.sizes.filter((x) => x !== s); }));
      state.colors.forEach((c) => pill(COLOR_LABEL[c], () => { state.colors = state.colors.filter((x) => x !== c); }));
      if (state.min > 0 || state.max < PMAX) pill(`${plain(state.min)} – ${plain(state.max)}`, () => { state.min = 0; state.max = PMAX; });
      if (state.nouveautes) pill('Nouveautés', () => { state.nouveautes = false; });
      box.replaceChildren(...pills);
      const n = state.sizes.length + state.colors.length + (state.min > 0 || state.max < PMAX ? 1 : 0) + (state.nouveautes ? 1 : 0);
      const fc = $('[data-filter-count]');
      fc.textContent = String(n);
      fc.hidden = n === 0;
    };
    apply = (animate = true) => {
      syncControls();
      writeURL();
      const shown = cards.filter(matches).sort(sorters[state.sort]);
      const order = new Map(shown.map((c, i) => [c, i]));
      // reorder the DOM so keyboard order follows the visual order
      const frag = document.createDocumentFragment();
      [...shown, ...cards.filter((c) => !order.has(c))].forEach((c) => frag.appendChild(c));
      shopGrid.appendChild(frag);
      cards.forEach((c) => {
        const on = order.has(c);
        c.hidden = !on;
        if (on) {
          c.classList.add('visible');
          if (animate && !prefersReduced()) {
            c.classList.remove('is-entering'); void c.offsetWidth;
            c.style.setProperty('--n', String(Math.min(order.get(c), 8)));
            c.classList.add('is-entering');
          }
        }
      });
      const n = shown.length;
      $('[data-result-count]').textContent = String(n);
      const rc = $('[data-result-count]').parentElement;
      rc.lastChild.textContent = n > 1 ? ' pièces' : ' pièce';
      const btnCount = $('[data-result-count-btn]');
      if (btnCount) btnCount.textContent = String(n);
      $('[data-shop-empty]').hidden = n > 0;
      shopGrid.hidden = n === 0;
      renderPills();
      document.title = `${state.cat === 'all' ? (state.nouveautes ? 'Nouveautés' : 'Boutique') : CAT_LABEL[state.cat]} | Tiziri`;
      queue();
    };
    tabs.forEach((t) => t.addEventListener('click', () => { state.cat = t.dataset.catTab; apply(); }));
    fform.addEventListener('change', (e) => {
      const t = e.target;
      if (t.name === 'taille') state.sizes = $$('input[name="taille"]:checked', fform).map((i) => i.value);
      if (t.name === 'couleur') state.colors = $$('input[name="couleur"]:checked', fform).map((i) => i.value);
      if (t.name === 'nouveautes') state.nouveautes = t.checked;
      if (t.type === 'range') return;
      apply();
    });
    const onRange = (e) => {
      let a = parseInt(rMin.value, 10); let b = parseInt(rMax.value, 10);
      if (a > b) { if (e.target === rMin) a = b; else b = a; }
      state.min = a; state.max = b;
      rMin.value = String(a); rMax.value = String(b);
      paintRange();
    };
    [rMin, rMax].forEach((r) => {
      r.addEventListener('input', onRange);
      r.addEventListener('change', () => apply());
    });
    sortSel.addEventListener('change', () => { state.sort = sortSel.value; apply(); });
    $$('[data-filters-reset]').forEach((b) => b.addEventListener('click', () => {
      Object.assign(state, { sizes: [], colors: [], min: 0, max: PMAX, nouveautes: false });
      apply();
    }));
    fform.addEventListener('submit', (e) => e.preventDefault());
    // Mobile filters drawer
    const setFilters = (open) => {
      filters.classList.toggle('is-open', open);
      scrim.hidden = !open;
      openBtn.setAttribute('aria-expanded', String(open));
      root.classList.toggle('menu-open-lock', open);
      document.body.style.overflow = open ? 'hidden' : '';
      if (open) { const c = $('[data-filters-close]', filters); if (c) c.focus(); } else if (window.matchMedia('(max-width: 1099px)').matches) openBtn.focus();
    };
    openBtn.addEventListener('click', () => setFilters(true));
    $$('[data-filters-close]').forEach((b) => b.addEventListener('click', () => setFilters(false)));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && filters.classList.contains('is-open')) setFilters(false); });
    window.matchMedia('(min-width: 1100px)').addEventListener('change', (e) => { if (e.matches && filters.classList.contains('is-open')) setFilters(false); });

    readURL();
    apply(false);
  }

  /* ---------- FAQ: highlight the section in view ---------- */
  const tocLinks = $$('.faq-toc a[href^="#"]');
  if (tocLinks.length && 'IntersectionObserver' in window) {
    const map = new Map(tocLinks.map((a) => [a.getAttribute('href').slice(1), a]));
    const tocObs = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        tocLinks.forEach((a) => a.classList.remove('is-current'));
        const a = map.get(en.target.id);
        if (a) a.classList.add('is-current');
      });
    }, { rootMargin: '-30% 0px -60% 0px' });
    map.forEach((_, id) => { const s = document.getElementById(id); if (s) tocObs.observe(s); });
  }

  /* ---------- Forms: validation, then demo success (or Netlify Forms when the page enables it) ---------- */
  const ORDER_RE = /^TZ-\d{6}-[A-Z2-9]{4}$/;
  const CHECKS = {
    name: (v) => (/^\p{L}[\p{L}\s.'’-]*$/u.test(v) && (v.match(/\p{L}/gu) || []).length >= 2 && v.length <= 60
      ? '' : 'Indiquez un nom valide (lettres uniquement).'),
    phone: (v) => {
      const digits = v.replace(/\D/g, '').length;
      return /^\+?[\d\s().-]+$/.test(v) && digits >= 9 && digits <= 15 ? '' : 'Indiquez un numéro de 9 à 15 chiffres, ex. 06 00 00 00 00.';
    },
    email: (v) => (/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v) && v.length <= 120 ? '' : 'Indiquez une adresse e-mail valide, ex. prenom@exemple.com.'),
    message: (v) => (v.length >= 10 ? (v.length <= 2000 ? '' : 'Votre message est trop long (2 000 caractères au plus).') : 'Votre message est un peu court (10 caractères au moins).'),
    city: (v) => (/^\p{L}[\p{L}\s.'’-]*$/u.test(v) && v.length >= 2 && v.length <= 40 ? '' : 'Indiquez une ville valide.'),
    address: (v) => (v.length >= 8 ? (v.length <= 300 ? '' : 'Adresse trop longue.') : 'Précisez l’adresse : rue, numéro, quartier.'),
    select: () => '',
    radio: (v, f) => (f.form && f.form.querySelector(`input[name="${f.name}"]:checked`) ? '' : 'Choisissez une note, de 1 à 5 étoiles.'),
    order: (v) => (ORDER_RE.test(v.toUpperCase()) ? '' : 'Le numéro ressemble à TZ-261212-ABCD (lettres et chiffres).'),
    none: (v) => (v.length <= 500 ? '' : '500 caractères au plus.'),
  };
  const labelText = (field) => {
    const l = field.id && document.querySelector(`label[for="${field.id}"]`);
    return l ? l.childNodes[0].textContent.trim().toLowerCase() : 'ce champ';
  };
  function setError(field, message) {
    const wrap = field.closest('.field');
    const err = field.id && document.getElementById(`${field.id}-error`);
    if (wrap) wrap.classList.toggle('has-error', !!message);
    if (err) err.textContent = message;
    field.setAttribute('aria-invalid', message ? 'true' : 'false');
  }
  function validate(field) {
    if (field.disabled) { setError(field, ''); return true; }
    const value = field.value.trim();
    let message = '';
    if (!value) {
      if (field.required) message = field.tagName === 'SELECT' ? `Choisissez : ${labelText(field)}.` : `Merci de renseigner : ${labelText(field)}.`;
    } else {
      message = (CHECKS[field.dataset.rule] || (() => ''))(value, field);
    }
    setError(field, message);
    return !message;
  }
  const fieldsOf = (form) => $$('[data-rule]', form);
  function validateForm(form) {
    const bad = fieldsOf(form).filter((f) => !validate(f));
    const banner = $('.form-banner', form);
    if (banner) banner.hidden = bad.length === 0;
    if (bad.length) bad[0].focus();
    return bad.length === 0;
  }
  function wireLiveValidation(form) {
    fieldsOf(form).forEach((f) => {
      f.addEventListener('blur', () => { if ((f.value.trim() && f.type !== 'radio') || f.dataset.touched) { f.dataset.touched = '1'; validate(f); } });
      f.addEventListener(f.tagName === 'SELECT' ? 'change' : 'input', () => {
        if (f.closest('.field.has-error')) validate(f);
        const banner = $('.form-banner', form);
        if (banner && !banner.hidden && !$('.field.has-error', form)) banner.hidden = true;
      });
    });
  }
  async function sendForm(form) {
    const data = new FormData(form);
    if (data.get('bot-field')) return { ok: true, bot: true };   // honeypot filled: pretend it worked
    if (location.protocol === 'file:' || form.dataset.submit !== 'netlify') return { ok: true, demo: true };
    const body = new URLSearchParams([...data].filter(([, v]) => typeof v === 'string')).toString();
    const r = await fetch('/', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body });
    return { ok: r.ok };
  }
  const SUCCESS = {
    contact: 'Merci ! Site de démonstration : aucun message n’est envoyé.',
    newsletter: 'Merci ! Site de démonstration : aucune inscription n’est enregistrée.',
  };
  $$('form[data-form]').forEach((form) => {
    wireLiveValidation(form);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!validateForm(form)) return;
      const btn = $('button[type="submit"]', form);
      const label = btn.innerHTML;
      btn.disabled = true;
      btn.textContent = 'Envoi…';
      const ok = $('.form-success', form);
      const banner = $('.form-banner', form);
      try {
        const res = await sendForm(form);
        if (!res.ok) throw new Error('send failed');
        form.reset();
        fieldsOf(form).forEach((f) => { setError(f, ''); delete f.dataset.touched; });
        ok.textContent = form.dataset.success || SUCCESS[form.dataset.form] || 'Merci, c’est envoyé.';
        ok.hidden = false;
        ok.focus();
        form.dispatchEvent(new CustomEvent('tiziri:sent'));
      } catch (err) {
        if (banner) { banner.textContent = 'L’envoi n’a pas abouti. Réessayez dans un instant.'; banner.hidden = false; }
      } finally {
        btn.disabled = false;
        btn.innerHTML = label;
      }
    });
  });

  /* ---------- Welcome pop-up: once per visitor, after 25 s or on exit intent (desktop) ---------- */
  const popup = $('[data-popup]');
  let views = parseInt(store.get(VIEWS_KEY, 0), 10) || 0;
  views += 1;
  store.set(VIEWS_KEY, views);
  if (popup) {
    const pform = $('#popup-form', popup);
    pform.addEventListener('tiziri:sent', () => {
      $('.nl-field', pform).hidden = true;
      $('#pop-lead', popup).hidden = true;
      $('[data-popup-code]', popup).hidden = false;
      $('.popup-no', popup).textContent = 'Fermer';
      if (!store.get(PROMO_KEY, '')) store.set(PROMO_KEY, $('[data-copy]', popup).dataset.copy);
    });
    $('[data-copy]', popup).addEventListener('click', (e) => {
      const b = e.currentTarget;
      const done = () => { b.textContent = 'Copié'; setTimeout(() => { b.textContent = 'Copier'; }, 2000); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(b.dataset.copy).then(done, done); else done();
    });
    const desktop = window.matchMedia('(min-width: 900px) and (hover: hover) and (pointer: fine)').matches;
    if (!store.get(POPUP_KEY, false) && (desktop || views >= 2)) {
      let timer;
      const t0 = Date.now();
      const onOut = (e) => { if (!e.relatedTarget && e.clientY <= 0 && Date.now() - t0 > 4000) showPopup(); };
      const cleanup = () => { clearTimeout(timer); document.removeEventListener('mouseout', onOut); };
      function showPopup() {
        if (popup.open || store.get(POPUP_KEY, false)) { cleanup(); return; }
        if (document.querySelector('dialog[open]') || root.classList.contains('menu-open')) { clearTimeout(timer); timer = setTimeout(showPopup, 6000); return; }
        cleanup();
        if (!store.set(POPUP_KEY, Date.now())) return;   // no storage: never show it (it would come back on every page)
        openModal(popup, document.activeElement);
      }
      timer = setTimeout(showPopup, 25000);
      if (desktop) document.addEventListener('mouseout', onOut);
    }
  }

  /* ---------- Checkout: zones, promo codes, gift wrap; demo order + WhatsApp message preview ---------- */
  const co = $('[data-checkout]');
  if (co) {
    const form = $('[data-order-form]', co);
    const main = $('[data-co-main]', co);
    const empty = $('[data-co-empty]', co);
    const done = $('[data-co-done]', co);
    const submitBtn = $('[data-order-submit]', co);
    const waBtn = $('[data-order-wa]', co);
    const addrWrap = $('[data-address-wrap]', co);
    const addrFields = $$('input, textarea, select', addrWrap);
    const citySel = $('#o-city', co);
    const etaEl = $('[data-eta]', co);
    const giftBox = $('[data-gift-toggle]', co);
    const giftMsgWrap = $('[data-gift-msg]', co);
    const giftMsg = $('#o-gift', co);
    const promoIn = $('#promo-input', co);
    const promoMsg = $('[data-promo-msg]', co);
    const ZONES = JSON.parse(co.dataset.zones || '{}');
    const PROMOS = JSON.parse(co.dataset.promos || '{}');
    const GIFT = parseInt(co.dataset.gift, 10) || 0;
    const CO_FREE = parseInt(co.dataset.freeFrom, 10) || 0;
    const MIN_FEE = Math.min(...Object.values(ZONES).map((z) => z.fee));
    let finished = false;
    let promo = String(store.get(PROMO_KEY, '') || '').toUpperCase();
    if (!PROMOS[promo]) promo = '';
    const isDelivery = () => ($('input[name="mode"]:checked', form) || {}).value !== 'Retrait en boutique';
    const zoneKey = () => { const o = citySel.selectedOptions[0]; return o && o.dataset.zone ? o.dataset.zone : ''; };
    const dayFmt = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' });
    const addWorkingDays = (from, n) => { const d = new Date(from); let k = 0; while (k < n) { d.setDate(d.getDate() + 1); if (d.getDay() !== 0) k += 1; } return d; };
    const eta = () => {
      const now = new Date();
      if (!isDelivery()) { const d = addWorkingDays(now, 1); return { text: `Prête à retirer dès le ${dayFmt.format(d)}`, date: d }; }
      const z = ZONES[zoneKey()];
      if (!z) return null;
      const a = addWorkingDays(now, z.min); const b = addWorkingDays(now, z.max);
      return { text: z.min === z.max ? `Livraison estimée le ${dayFmt.format(a)}` : `Livraison estimée entre le ${dayFmt.format(a)} et le ${dayFmt.format(b)}`, date: b };
    };
    // Every amount of the order, from the cart and the form
    const totals = () => {
      const sub = subtotal();
      const look = bundleDiscount();
      const articles = sub - look;
      const p = promo ? PROMOS[promo] : null;
      let promoAmt = 0; let promoShip = false; let promoNote = '';
      if (p) {
        if (p.type === 'percent') promoAmt = Math.round(articles * p.value / 100);
        else if (p.type === 'amount') { if (articles >= (p.min || 0)) promoAmt = Math.min(p.value, articles); else promoNote = `Le code ${promo} s’applique dès ${plain(p.min)} d’articles : il manque ${plain(p.min - articles)}.`; }
        else if (p.type === 'shipping') promoShip = true;
      }
      const delivery = isDelivery();
      const z = ZONES[zoneKey()];
      const freeShip = articles >= CO_FREE;
      let fee = 0; let feeKnown = true;
      if (delivery) {
        if (promoShip || freeShip) fee = 0;
        else if (z) fee = z.fee;
        else { feeKnown = false; fee = 0; }
      }
      const gift = giftBox.checked ? GIFT : 0;
      return { sub, look, articles, promoAmt, promoShip, promoNote, delivery, zone: z, fee, feeKnown, freeShip, gift,
        total: articles - promoAmt + fee + gift };
    };
    const itemRow = (i) => {
      const li = el('li', 'co-item');
      if (i.img) { const img = el('img'); img.src = i.img; img.alt = ''; img.width = 56; img.height = 75; img.loading = 'lazy'; li.appendChild(img); } else li.appendChild(el('span'));
      const mid = el('span');
      mid.append(el('span', 'co-item-name', i.name), el('span', 'co-item-var', `${[i.colorLabel, sizeLabel(i.size)].filter(Boolean).join(' · ')} · Qté ${i.qty}`));
      const pr = el('span', '', fmt(i.qty * i.price));
      li.append(mid, pr);
      return li;
    };
    const promoMessage = (t) => {
      if (!promo) return;
      const p = PROMOS[promo];
      if (t.promoNote) { promoMsg.textContent = t.promoNote; promoMsg.className = 'promo-msg is-warn'; return; }
      let txt = `Code ${promo} appliqué : ${p.label}.`;
      if (p.type === 'shipping' && !t.delivery) txt += ' (Le retrait en boutique est déjà gratuit.)';
      else if (p.type === 'shipping' && t.freeShip) txt += ' (Votre livraison était déjà offerte.)';
      promoMsg.textContent = txt;
      promoMsg.className = 'promo-msg is-ok';
    };
    renderCheckout = () => {
      if (finished) return;
      document.documentElement.classList.remove('co-pre-empty');
      const n = count();
      empty.hidden = n > 0;
      main.hidden = n === 0;
      if (!n) return;
      $('[data-co-count]', co).textContent = `(${n} ${plural(n, 'article', 'articles')})`;
      $('[data-co-items]', co).replaceChildren(...cart.map(itemRow));
      const t = totals();
      $('[data-co-subtotal]', co).textContent = fmt(t.sub);
      $('[data-co-bundle-row]', co).hidden = !t.look;
      $('[data-co-bundle]', co).textContent = `−${fmt(t.look)}`;
      $('[data-co-promo-row]', co).hidden = !promo || !!t.promoNote;
      $('[data-co-promo-code]', co).textContent = promo;
      $('[data-co-promo]', co).textContent = t.promoAmt ? `−${fmt(t.promoAmt)}` : (t.promoShip ? 'Livraison offerte' : '');
      const zoneEl = $('[data-co-zone]', co);
      zoneEl.textContent = t.delivery && t.zone ? `(${t.zone.label})` : '';
      $('[data-co-fee]', co).textContent = !t.delivery ? 'Gratuit (retrait)' : !t.feeKnown ? `dès ${fmt(MIN_FEE)}` : t.fee ? fmt(t.fee) : 'Offerte';
      $('[data-co-gift-row]', co).hidden = !t.gift;
      $('[data-co-total]', co).textContent = fmt(t.total);
      const free = $('[data-co-free]', co);
      free.textContent = t.delivery && !t.freeShip && !t.promoShip ? `Plus que ${fmt(CO_FREE - t.articles)} pour la livraison offerte.` : '';
      const e = eta();
      etaEl.textContent = e ? e.text : 'Choisissez votre ville pour voir le tarif et la date de livraison.';
      etaEl.classList.toggle('is-set', !!e);
      promoMessage(t);
    };
    const syncMode = () => {
      const d = isDelivery();
      addrWrap.hidden = !d;
      addrFields.forEach((f) => { f.disabled = !d; if (!d) setError(f, ''); });
      renderCheckout();
    };
    form.addEventListener('change', (e) => {
      if (e.target.name === 'mode') syncMode();
      if (e.target === citySel) renderCheckout();
      if (e.target === giftBox) { giftMsgWrap.hidden = !giftBox.checked; giftMsg.disabled = !giftBox.checked; renderCheckout(); }
    });
    const giftCount = $('[data-gift-count]', co);
    giftMsg.addEventListener('input', () => { giftCount.textContent = String(200 - giftMsg.value.length); });
    giftMsg.disabled = true;
    // Promo codes
    const applyPromo = () => {
      const code = promoIn.value.trim().toUpperCase().replace(/\s+/g, '');
      if (!code) { promoMsg.textContent = 'Saisissez un code.'; promoMsg.className = 'promo-msg is-error'; promoIn.focus(); return; }
      const p = PROMOS[code];
      if (!p) { promoMsg.textContent = `Le code « ${code} » n’existe pas. Vérifiez l’orthographe.`; promoMsg.className = 'promo-msg is-error'; promoIn.setAttribute('aria-invalid', 'true'); return; }
      const articles = subtotal() - bundleDiscount();
      if (p.type === 'amount' && articles < (p.min || 0)) {
        promoMsg.textContent = `Le code ${code} s’applique dès ${plain(p.min)} d’articles : il vous manque ${plain(p.min - articles)}.`;
        promoMsg.className = 'promo-msg is-error';
        promoIn.setAttribute('aria-invalid', 'true');
        return;
      }
      promo = code;
      store.set(PROMO_KEY, code);
      promoIn.value = '';
      promoIn.setAttribute('aria-invalid', 'false');
      renderCheckout();
    };
    $('[data-promo-apply]', co).addEventListener('click', applyPromo);
    promoIn.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); applyPromo(); } });
    $('[data-promo-remove]', co).addEventListener('click', () => {
      promo = '';
      store.set(PROMO_KEY, '');
      promoMsg.textContent = 'Code retiré.';
      promoMsg.className = 'promo-msg';
      renderCheckout();
      promoIn.focus();
    });
    syncMode();
    wireLiveValidation(form);

    function makeOrderNo() {
      const d = new Date();
      const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
      const rnd = new Uint32Array(4);
      if (window.crypto && crypto.getRandomValues) crypto.getRandomValues(rnd); else rnd.forEach((_, i) => { rnd[i] = Math.random() * 1e9; });
      const code = [...rnd].map((n) => chars[n % chars.length]).join('');
      return `TZ-${String(d.getFullYear()).slice(2)}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}-${code}`;
    }
    const val = (name) => ((form.elements[name] && form.elements[name].value) || '').trim();
    function snapshot() {
      const t = totals();
      const e = eta();
      return {
        ...t, number: makeOrderNo(), date: new Date().toISOString(), items: cart.map((i) => ({ ...i })), promo: promo && !t.promoNote ? promo : '',
        eta: e ? e.text : '', etaDate: e ? e.date.toISOString() : '', zoneLabel: t.zone ? t.zone.label : '',
        name: val('nom'), phone: val('telephone'), email: val('email'), city: t.delivery ? val('ville') : '', address: t.delivery ? val('adresse') : '',
        notes: val('notes'), giftMsg: t.gift ? val('message_cadeau') : '', mode: t.delivery ? 'Livraison à domicile' : 'Retrait en boutique',
      };
    }
    const itemLine = (i) => `${i.qty} × ${i.name} (${[i.colorLabel, sizeLabel(i.size)].filter(Boolean).join(', ')}) : ${plain(i.qty * i.price)}`;
    const feeText = (o) => (o.delivery ? (o.fee ? plain(o.fee) : 'Offerte') : 'Retrait en boutique (gratuit)');
    const promoText = (o) => (o.promo ? `${o.promo} (${PROMOS[o.promo].label})` : '');
    function fillHidden(o, channel) {
      const set = (n, v) => { const f = $(`[data-o="${n}"]`, form); if (f) f.value = v; };
      set('numero', o.number);
      set('articles', o.items.map(itemLine).join('\n'));
      set('sous_total', plain(o.sub));
      set('remise_look', o.look ? `−${plain(o.look)}` : '');
      set('code_promo', promoText(o));
      set('remise_code', o.promoAmt ? `−${plain(o.promoAmt)}` : (o.promoShip ? 'Livraison offerte' : ''));
      set('livraison_zone', o.delivery ? `${o.zoneLabel} (${o.city})` : 'Retrait en boutique');
      set('livraison_frais', feeText(o));
      set('emballage_cadeau', o.gift ? `Oui (+${plain(o.gift)})` : 'Non');
      set('total', plain(o.total));
      set('livraison_estimee', o.eta);
      set('canal', channel);
    }
    function whatsappText(o) {
      const lines = [
        `Bonjour ${co.dataset.shop}, je souhaite passer commande :`, '',
        `Commande n° ${o.number}`,
        ...o.items.map((i) => `• ${itemLine(i)}`), '',
        `Sous-total : ${plain(o.sub)}`,
      ];
      if (o.look) lines.push(`Remise look : −${plain(o.look)}`);
      if (o.promo) lines.push(`Code promo ${o.promo} : ${o.promoAmt ? `−${plain(o.promoAmt)}` : 'livraison offerte'}`);
      lines.push(`Livraison : ${o.delivery ? `${o.fee ? plain(o.fee) : 'offerte'} (${o.zoneLabel})` : 'retrait en boutique'}`);
      if (o.gift) lines.push(`Emballage cadeau : +${plain(o.gift)}`);
      lines.push(`Total : ${plain(o.total)}`, 'Paiement à la livraison', '');
      lines.push(`Nom : ${o.name}`, `Téléphone : ${o.phone}`, `E-mail : ${o.email}`,
        o.delivery ? `Adresse : ${o.address}, ${o.city}` : 'Retrait à la boutique de Gauthier');
      if (o.eta) lines.push(o.eta);
      if (o.gift && o.giftMsg) lines.push(`Message cadeau : ${o.giftMsg}`);
      if (o.notes) lines.push(`Notes : ${o.notes}`);
      return lines.join('\n');
    }
    function saveOrder(o) {
      const list = store.get(ORDERS_KEY, []);
      const keep = Array.isArray(list) ? list.filter((x) => x && ORDER_RE.test(x.number)).slice(0, 9) : [];
      keep.unshift({ number: o.number, date: o.date, total: o.total, delivery: o.delivery, mode: o.mode, city: o.city, eta: o.eta, etaDate: o.etaDate,
        items: o.items.map((i) => ({ name: i.name, size: i.size, colorLabel: i.colorLabel, qty: i.qty, price: i.price, img: i.img })) });
      store.set(ORDERS_KEY, keep);
    }
    function showDone(o, waText) {
      finished = true;
      main.hidden = true;
      empty.hidden = true;
      done.hidden = false;
      $('[data-done-number]', done).textContent = o.number;
      $('[data-done-title]', done).textContent = `Merci, ${o.name.split(' ')[0]} !`;
      $('[data-done-items]', done).replaceChildren(...o.items.map(itemRow));
      const dl = $('[data-done-details]', done);
      const rows = [['Total', `${plain(o.total)}${o.fee ? ` (dont livraison ${plain(o.fee)})` : ''}`]];
      if (o.look || o.promoAmt) rows.push(['Remises', [o.look ? `look −${plain(o.look)}` : '', o.promoAmt ? `code ${o.promo} −${plain(o.promoAmt)}` : ''].filter(Boolean).join(' · ')]);
      if (o.promoShip && o.promo) rows.push(['Code', `${o.promo} : livraison offerte`]);
      rows.push(['Paiement', 'À la livraison'], ['Mode', o.mode],
        [o.delivery ? 'Adresse' : 'Retrait', o.delivery ? `${o.address}, ${o.city}` : '9, rue des Jasmins, Gauthier, Casablanca']);
      if (o.eta) rows.push(['Date', o.eta]);
      if (o.gift) rows.push(['Cadeau', o.giftMsg ? `Emballage cadeau, carte : « ${o.giftMsg} »` : 'Emballage cadeau']);
      rows.push(['Contact', `${o.phone} · ${o.email}`]);
      if (o.notes) rows.push(['Notes', o.notes]);
      dl.replaceChildren(...rows.flatMap(([k, v]) => [el('dt', '', k), el('dd', '', v)]));
      const wa = $('[data-done-wa]', done);
      $('[data-done-wa-text]', wa).textContent = waText || '';
      wa.hidden = !waText;
      $('[data-done-track]', done).href = `suivi.html?numero=${encodeURIComponent(o.number)}`;
      const stepForm = $('[data-co-step="form"]', co); const stepDone = $('[data-co-step="done"]', co);
      stepForm.removeAttribute('aria-current'); stepForm.classList.add('is-done');
      $$('.co-steps li', co)[0].classList.add('is-done');
      stepDone.setAttribute('aria-current', 'step');
      saveOrder(o);
      if (o.promo === 'BIENVENUE10') store.set(PROMO_KEY, '');   // the welcome code is for the first order
      clearCart();
      window.scrollTo({ top: 0, behavior: 'auto' });
      done.focus({ preventScroll: true });
      document.title = `Commande ${o.number} confirmée | Tiziri`;
    }
    async function placeOrder(channel) {
      if (!count()) { renderCheckout(); return; }
      if (!validateForm(form)) return;
      const o = snapshot();
      fillHidden(o, channel);
      // Demo: the WhatsApp channel opens nothing; the confirmation shows the message instead.
      const waText = channel === 'WhatsApp' ? whatsappText(o) : '';
      const btn = channel === 'WhatsApp' ? waBtn : submitBtn;
      const label = btn.innerHTML;
      submitBtn.disabled = true; waBtn.disabled = true;
      btn.textContent = 'Envoi en cours…';
      const banner = $('.form-banner', form);
      try {
        const res = await sendForm(form);
        if (!res.ok) throw new Error('send failed');
        showDone(o, waText);
      } catch (err) {
        banner.textContent = 'La commande n’a pas pu être envoyée. Réessayez dans un instant.';
        banner.hidden = false;
      } finally {
        submitBtn.disabled = false; waBtn.disabled = false;
        btn.innerHTML = label;
      }
    }
    form.addEventListener('submit', (e) => { e.preventDefault(); placeOrder('Site'); });
    waBtn.addEventListener('click', () => placeOrder('WhatsApp'));
  }

  /* ---------- Order tracking (demo: orders placed from this browser, accelerated timeline) ---------- */
  const track = $('[data-track]');
  if (track) {
    const form = $('[data-track-form]', track);
    const input = $('#t-number', track);
    const result = $('[data-track-result]', track);
    const missing = $('[data-track-missing]', track);
    const emptyBox = $('[data-track-empty]', track);
    const orders = () => { const l = store.get(ORDERS_KEY, []); return Array.isArray(l) ? l.filter((o) => o && typeof o.number === 'string' && ORDER_RE.test(o.number)) : []; };
    const when = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });
    const shortDate = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short' });
    const STEP_MIN = [0, 2, 5, 9, 14];   // demo: minutes after the order for each step
    let timer;
    const render = (o) => {
      clearInterval(timer);
      const base = new Date(o.date);
      const ok = !Number.isNaN(base.getTime());
      const titles = o.delivery
        ? [['Commande reçue', 'Votre commande nous est parvenue.'], ['Confirmée', 'Nous avons confirmé votre commande par téléphone.'],
          ['Préparée à l’atelier', 'Repassée, pliée, emballée avec soin.'], ['Remise au livreur', `En route vers ${o.city || 'chez vous'}.`], ['Livrée', 'Paiement à la réception.']]
        : [['Commande reçue', 'Votre commande nous est parvenue.'], ['Confirmée', 'Nous avons confirmé votre commande par téléphone.'],
          ['Préparée à l’atelier', 'Repassée, pliée, emballée avec soin.'], ['Prête en boutique', '9, rue des Jasmins, Gauthier.'], ['Retirée', 'Paiement au retrait.']];
      const paint = () => {
        const elapsed = ok ? (Date.now() - base.getTime()) / 60000 : 0;
        let cur = 0;
        STEP_MIN.forEach((m, k) => { if (elapsed >= m) cur = k; });
        $('[data-track-no]', result).textContent = o.number;
        $('[data-track-status]', result).textContent = titles[cur][0];
        $('[data-track-meta]', result).textContent = [`Passée le ${ok ? when.format(base) : '?'}`, plain(o.total), o.mode + (o.city ? ` · ${o.city}` : '')].join(' · ')
          + (o.eta && cur < 4 ? `. ${o.eta}.` : '');
        $('[data-track-steps]', result).replaceChildren(...titles.map(([t, d], k) => {
          const li = el('li', k < cur ? 'is-done' : k === cur ? 'is-current' : 'is-next');
          if (k === cur) li.setAttribute('aria-current', 'step');
          const at = new Date(base.getTime() + STEP_MIN[k] * 60000);
          li.append(el('span', 'tl-dot'), el('span', 'tl-title', t), el('span', 'tl-text', d),
            el('span', 'tl-time', k <= cur ? (ok ? when.format(at) : '') : 'À venir'));
          return li;
        }));
        return cur;
      };
      const cur = paint();
      $('[data-track-items]', result).replaceChildren(...(o.items || []).map((i) => {
        const li = el('li', 'co-item');
        if (i.img && /^assets\/media\/[\w.-]+\.webp$/.test(i.img)) { const im = el('img'); im.src = i.img; im.alt = ''; im.width = 56; im.height = 75; li.appendChild(im); } else li.appendChild(el('span'));
        const mid = el('span');
        mid.append(el('span', 'co-item-name', i.name), el('span', 'co-item-var', `${[i.colorLabel, sizeLabel(i.size)].filter(Boolean).join(' · ')} · Qté ${i.qty}`));
        li.append(mid, el('span', '', fmt(i.qty * i.price)));
        return li;
      }));
      emptyBox.hidden = true; missing.hidden = true; result.hidden = false;
      if (cur < 4) timer = setInterval(() => { if (paint() >= 4) clearInterval(timer); }, 20000);
    };
    const lookup = (num, focus) => {
      const n = num.trim().toUpperCase();
      input.value = n;
      if (!validate(input)) return;
      history.replaceState(null, '', `${location.pathname}?numero=${encodeURIComponent(n)}`);
      const o = orders().find((x) => x.number === n);
      if (o) { render(o); if (focus) result.focus(); return; }
      clearInterval(timer);
      $('[data-track-missing-no]', missing).textContent = n;
      emptyBox.hidden = true; result.hidden = true; missing.hidden = false;
      if (focus) missing.focus();
    };
    wireLiveValidation(form);
    form.addEventListener('submit', (e) => { e.preventDefault(); lookup(input.value, true); });
    const list = orders();
    if (list.length) {
      $('[data-track-recent]', track).hidden = false;
      $('[data-track-list]', track).replaceChildren(...list.map((o) => {
        const li = el('li');
        const b = el('button', 'track-pick');
        b.type = 'button';
        const d = new Date(o.date);
        b.append(el('strong', '', o.number), el('span', '', `${Number.isNaN(d.getTime()) ? '' : shortDate.format(d)} · ${plain(o.total)}`));
        b.addEventListener('click', () => lookup(o.number, true));
        li.appendChild(b);
        return li;
      }));
    }
    const q = new URLSearchParams(location.search).get('numero');
    if (q) lookup(q.slice(0, 20), false);
  }

  /* ---------- Page transitions: fade out when cross-document View Transitions are unsupported ---------- */
  const hasCrossDocVT = window.CSS && CSS.supports && CSS.supports('view-transition-name: none') && 'onpagereveal' in window;
  if (!hasCrossDocVT && !prefersReduced()) {
    document.addEventListener('click', (e) => {
      const a = e.target.closest('a[href]');
      if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if (a.target === '_blank' || a.hasAttribute('download')) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin) return;
      if (url.pathname === location.pathname && (url.hash || url.search === location.search)) return;
      if (!/(\.html|\/|\/[^./]+)$/.test(url.pathname)) return;
      e.preventDefault();
      document.body.classList.add('is-leaving');
      setTimeout(() => { location.href = url.href; }, 220);
    });
    window.addEventListener('pageshow', (e) => { if (e.persisted) document.body.classList.remove('is-leaving'); });
  }

  $$('[data-year]').forEach((y) => { y.textContent = String(new Date().getFullYear()); });

  renderCart();
  renderWish();
  onScroll();
})();
