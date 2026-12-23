/* bedsizer interactions. Pages work without this file: it only adds the controls. */
(function () {
  'use strict';
  var D = window.BedDraw;
  var dataEl = document.getElementById('bed-data');
  if (!D || !dataEl) return;
  var BEDS = JSON.parse(dataEl.textContent);
  var byId = {};
  BEDS.forEach(function (b) { byId[b.id] = b; });

  var store = {
    get: function (k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  };
  var unit = store.get('bz-unit') === 'cm' ? 'cm' : 'in';

  function applyUnits() {
    document.querySelectorAll('[data-len]').forEach(function (el) {
      el.textContent = D.len(parseFloat(el.getAttribute('data-len')), unit);
    });
    document.querySelectorAll('[data-dims]').forEach(function (el) {
      var p = el.getAttribute('data-dims').split('x');
      el.textContent = D.len(parseFloat(p[0]), unit) + ' × ' + D.len(parseFloat(p[1]), unit);
    });
    document.querySelectorAll('[data-area]').forEach(function (el) {
      var p = el.getAttribute('data-area').split('x'), a = parseFloat(p[0]) * parseFloat(p[1]);
      el.textContent = unit === 'cm' ? (a * 6.4516 / 10000).toFixed(2) + ' m²' : (a / 144).toFixed(1) + ' sq ft';
    });
    document.querySelectorAll('[data-height]').forEach(function (el) {
      var h = parseFloat(el.getAttribute('data-height'));
      el.textContent = unit === 'cm' ? Math.round(h * 2.54) + ' cm' : Math.floor(h / 12) + '\u2032' + (h % 12) + '\u2033';
    });
    document.querySelectorAll('[data-room]').forEach(function (el) {
      var p = el.getAttribute('data-room').split('x');
      el.textContent = unit === 'cm' ? (p[0] * 0.3048).toFixed(1) + '×' + (p[1] * 0.3048).toFixed(1) : p[0] + '×' + p[1];
    });
    document.querySelectorAll('select[data-frame] option').forEach(function (o) {
      var f = o.value.split('x').map(parseFloat);
      o.textContent = o.value === '0x0' ? 'Mattress only'
        : o.value === '2x2' ? 'Slim frame, +' + D.len(f[0], unit)
        : o.value === '4x4' ? 'Platform bed, +' + D.len(f[0], unit)
        : 'Head and footboard, +' + D.len(f[0], unit) + ' × ' + D.len(f[1], unit);
    });
    document.querySelectorAll('[data-unit-label]').forEach(function (el) { el.textContent = unit === 'cm' ? '(m)' : '(ft)'; });
    document.querySelectorAll('[data-unit]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-unit') === unit ? 'true' : 'false');
    });
    tools.forEach(function (t) { t.render(); });
  }

  function Tool(root) {
    var cfg = JSON.parse(root.getAttribute('data-tool'));
    var s = {
      bed: cfg.bed, ghost: cfg.ghost || 'none', w: cfg.roomW, l: cfg.roomL,
      nightstands: cfg.nightstands !== false, person: cfg.person !== false, frame: cfg.frame || '0x0'
    };
    var drawing = root.querySelector('.tool-drawing');
    var verdict = root.querySelector('.tool-verdict');
    var line = root.querySelector('.tool-line');
    var id = root.id || 'tool';

    function clamp(v) { return Math.min(30, Math.max(5, Math.round(v * 12) / 12)); }
    function framed(B) {
      var f = s.frame.split('x').map(parseFloat);
      if (!f[0] && !f[1]) return B;
      return { id: B.id, name: B.name, split: B.split, w: B.w + f[0], l: B.l + f[1] };
    }

    this.render = function () {
      var B = framed(byId[s.bed]), G = s.ghost !== 'none' ? framed(byId[s.ghost]) : null;
      drawing.innerHTML = D.room({ id: id, roomW: s.w, roomL: s.l, bed: B, ghost: G,
        nightstands: s.nightstands, person: s.person, unit: unit });
      var f = D.fit(B, s.w, s.l);
      verdict.textContent = D.VERDICT[f.level];
      verdict.setAttribute('data-level', f.level);
      var art = /^([AEIO]|RV)/.test(B.name) ? 'An ' : 'A ';
      var what = s.frame === '0x0' ? B.name : B.name + ' on this frame';
      var msg = f.level === 'no' ? (f.side < 0 || f.foot < 0 ? art + what + ' is bigger than this room.'
        : art + what + ' leaves only ' + D.len(Math.max(0, Math.min(f.side, f.foot)), unit) + ' to walk past: too tight to use.')
        : art + what + ' leaves ' + D.len(f.side, unit) + ' on each side and ' + D.len(f.foot, unit) + ' at the foot.';
      if (s.nightstands && f.level !== 'no' && f.side < 22) msg += ' No room for nightstands.';
      line.textContent = msg;
      root.querySelectorAll('[data-bed]').forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-bed') === s.bed ? 'true' : 'false');
      });
      ['w', 'l'].forEach(function (k) {
        root.querySelectorAll('[data-value="' + k + '"]').forEach(function (e) {
          if (document.activeElement !== e) e.value = D.feet(s[k], unit);
        });
      });
      var fr = root.querySelector('select[data-frame]');
      if (fr) fr.value = s.frame;
      root.querySelectorAll('[data-toggle]').forEach(function (b) {
        b.setAttribute('aria-pressed', s[b.getAttribute('data-toggle')] ? 'true' : 'false');
      });
      var sel = root.querySelector('select[data-ghost]');
      if (sel) sel.value = s.ghost;
    };

    var self = this;
    root.addEventListener('click', function (e) {
      var t = e.target.closest('button');
      if (!t || !root.contains(t)) return;
      if (t.hasAttribute('data-bed')) s.bed = t.getAttribute('data-bed');
      else if (t.hasAttribute('data-step')) {
        var p = t.getAttribute('data-step').split(':');
        s[p[0]] = clamp(s[p[0]] + parseFloat(p[1]));
      } else if (t.hasAttribute('data-preset')) {
        var q = t.getAttribute('data-preset').split('x');
        s.w = parseFloat(q[0]); s.l = parseFloat(q[1]);
      } else if (t.hasAttribute('data-toggle')) {
        var k = t.getAttribute('data-toggle'); s[k] = !s[k];
      } else if (t.hasAttribute('data-share')) {
        share(t); return;
      } else return;
      self.render();
    });
    root.addEventListener('change', function (e) {
      var el = e.target;
      if (el.matches('select[data-ghost]')) s.ghost = el.value;
      else if (el.matches('select[data-frame]')) s.frame = el.value;
      else if (el.matches('input[data-value]')) {
        var v = D.parseFeet(el.value);
        if (v) s[el.getAttribute('data-value')] = clamp(v);
        el.blur();
      } else return;
      self.render();
    });
    root.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && e.target.matches('input[data-value]')) e.target.blur();
    });

    function link() {
      var q = 'bed=' + s.bed + '&w=' + +s.w.toFixed(3) + '&l=' + +s.l.toFixed(3);
      if (s.ghost !== 'none') q += '&vs=' + s.ghost;
      if (s.frame !== '0x0') q += '&frame=' + s.frame;
      var canon = document.querySelector('link[rel="canonical"]');
      var base = canon ? canon.href.split('?')[0].split('#')[0] : location.origin + location.pathname;
      return base + '?' + q + '#' + id;
    }
    function share(btn) {
      var url = link(), label = btn.querySelector('span'), box = btn.parentNode, field = box.querySelector('.share-url');
      var text = label.textContent;
      try { history.replaceState(null, '', location.pathname + url.slice(url.indexOf('?'))); } catch (err) { /* ignore */ }
      function shown(ok) {
        btn.classList.toggle('is-done', ok);
        label.textContent = ok ? 'Link copied' : 'Copy this link:';
        if (!ok && field) { field.hidden = false; field.value = url; field.focus(); field.select(); }
        if (ok) { if (field) field.hidden = true; setTimeout(function () { label.textContent = text; btn.classList.remove('is-done'); }, 2500); }
      }
      try {
        navigator.clipboard.writeText(url).then(function () { shown(true); }, function () { shown(false); });
      } catch (err) { shown(false); }
    }

    this.load = function (p) {
      if (p.get('bed') && byId[p.get('bed')]) s.bed = p.get('bed');
      if (p.get('vs') && byId[p.get('vs')]) s.ghost = p.get('vs');
      var w = parseFloat(p.get('w')), l = parseFloat(p.get('l'));
      if (w) s.w = clamp(w);
      if (l) s.l = clamp(l);
      if (/^[0-9]+x[0-9]+$/.test(p.get('frame') || '')) s.frame = p.get('frame');
    };
    root.classList.add('is-live');
    this.state = s;
  }

  /* "What size bed fits my room?" finder */
  function Finder(root) {
    var cfg = JSON.parse(root.getAttribute('data-finder'));
    var s = { w: cfg.w, l: cfg.l, frame: '0x0' };
    var clamp = function (v) { return Math.min(40, Math.max(5, Math.round(v * 12) / 12)); };
    this.render = function () {
      var f = s.frame.split('x').map(parseFloat), best = null, bestArea = 0, fits = [];
      root.querySelectorAll('[data-bed-row]').forEach(function (li) {
        var b = byId[li.getAttribute('data-bed-row')];
        var B = { w: b.w + f[0], l: b.l + f[1] }, r = D.fit(B, s.w, s.l), r2 = D.fit(B, s.l, s.w), rank = { no: 0, tight: 1, good: 2 };
        var turned = rank[r2.level] > rank[r.level]; if (turned) r = r2;  // try the bed against both walls
        li.setAttribute('data-level', r.level);
        var v = li.querySelector('.fv'); v.textContent = D.VERDICT[r.level]; v.setAttribute('data-level', r.level);
        li.querySelector('.fs').textContent = r.level === 'no' ? (r.side < 0 || r.foot < 0 ? 'Bigger than the room'
          : 'Only ' + D.len(Math.max(0, Math.min(r.side, r.foot)), unit) + ' to walk past')
          : D.len(r.side, unit) + ' each side · ' + D.len(r.foot, unit) + ' at the foot' + (turned ? ' · on the ' + (s.l > s.w ? 'longer' : 'shorter') + ' wall' : '');
        li.querySelector('.fo').href = '/?bed=' + b.id + '&w=' + +(turned ? s.l : s.w).toFixed(3) + '&l=' + +(turned ? s.w : s.l).toFixed(3) +
          (s.frame !== '0x0' ? '&frame=' + s.frame : '') + '#home-tool';
        if (r.level === 'good') fits.push(b);
        if (r.level === 'good' && b.group === 'standard' && b.w * b.l > bestArea) { best = b; bestArea = b.w * b.l; }
      });
      root.querySelector('[data-best]').textContent = best ? best.name : 'none, even a twin is tight';
      var more = fits.filter(function (b) { return b.group !== 'standard' && b.w * b.l > bestArea; }).map(function (b) { return b.name; });
      root.querySelector('[data-extra]').textContent = more.length ? 'Bigger, less common sizes that also fit: ' + more.join(', ') : '';
      root.querySelectorAll('[data-f]').forEach(function (i) {
        if (document.activeElement !== i) i.value = D.feet(s[i.getAttribute('data-f')], unit);
      });
    };
    var self = this;
    root.addEventListener('change', function (e) {
      var el = e.target;
      if (el.matches('[data-f]')) { var v = D.parseFeet(el.value); if (v) s[el.getAttribute('data-f')] = clamp(v); el.blur(); }
      else if (el.matches('select[data-frame]')) s.frame = el.value;
      else return;
      self.render();
    });
    root.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.matches('[data-f]')) e.target.blur(); });
    root.addEventListener('input', function (e) {
      if (!e.target.matches('[data-f]')) return;
      var v = D.parseFeet(e.target.value);
      if (v && v >= 5) { s[e.target.getAttribute('data-f')] = clamp(v); self.render(); }
    });
    root.addEventListener('click', function (e) {
      if (!e.target.closest('[data-finder-go]')) return;
      root.querySelectorAll('[data-f]').forEach(function (i) { var v = D.parseFeet(i.value); if (v) s[i.getAttribute('data-f')] = clamp(v); });
      self.render();
      var list = root.querySelector('.finder-best'); if (list && list.scrollIntoView) list.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    root.classList.add('is-live');
  }

  /* Fitted sheet pocket depth helper */
  var SHEET = { 'twin': [40, 75], 'twin-xl': [40, 80], 'full': [55, 75], 'queen': [60, 80], 'king': [80, 80], 'california-king': [70, 85] };
  document.querySelectorAll('[data-pocket]').forEach(function (root) {
    function run() {
      var bed = root.querySelector('[data-p="bed"]').value, raw = root.querySelector('[data-p="h"]').value;
      var t = String(raw).toLowerCase(), n = parseFloat(t.replace(',', '.'));
      if (!n) return;
      var h = /cm/.test(t) ? n / 2.54 : n;
      var lo = Math.ceil(h + 1), hi = Math.ceil(h + 3);
      var kind = h <= 8 ? 'low-profile pocket' : h <= 14 ? 'standard pocket' : h <= 18 ? 'deep pocket' : 'extra-deep pocket';
      var s = SHEET[bed], name = root.querySelector('[data-p="bed"] option:checked').textContent;
      var size = unit === 'cm' ? Math.round(s[0] * 2.54) + ' × ' + Math.round(s[1] * 2.54) + ' cm' : s[0] + ' × ' + s[1] + ' in';
      var pocket = unit === 'cm' ? Math.round(lo * 2.54) + '–' + Math.round(hi * 2.54) + ' cm' : lo + '–' + hi + ' in';
      var out = root.querySelector('[data-p-out]');
      out.textContent = '';
      out.appendChild(document.createTextNode('Get a ' + name.toLowerCase().replace('california king', 'California king').replace('twin xl', 'twin XL') + ' fitted sheet (about ' + size + ') with a '));
      var b = document.createElement('b'); b.textContent = kind + ', ' + pocket; out.appendChild(b);
      out.appendChild(document.createTextNode('.'));
    }
    root.addEventListener('input', run); root.addEventListener('change', run);
  });

  /* Pillow scene (pillow-sizes): same geometry as ps_geom in build.py, in a 760 × 640 frame at 6 px per inch. */
  function PillowScene(root) {
    var s = { bed: root.getAttribute('data-bed'), pil: root.getAttribute('data-pil') };
    var bedBtns = root.querySelectorAll('[data-psbed]'), pilBtns = root.querySelectorAll('[data-pspil]');
    var q = function (c) { return root.querySelector(c); };
    var pct = function (el, x, y, w, h) {
      el.style.left = (x / 7.6) + '%'; el.style.top = (y / 6.4) + '%'; el.style.width = (w / 7.6) + '%'; el.style.height = (h / 6.4) + '%';
    };
    var ns = root.querySelectorAll('.ps-ns'), pils = root.querySelectorAll('.ps-pil'), spares = root.querySelectorAll('.ps-spare');
    this.render = function () {
      var bb = root.querySelector('[data-psbed="' + s.bed + '"]'), pb = root.querySelector('[data-pspil="' + s.pil + '"]');
      var W = +bb.getAttribute('data-w'), L = +pb.getAttribute('data-l'), name = pb.getAttribute('data-name');
      var bedName = bb.firstChild.textContent, f = function (v) { return D.len(v, unit); };
      var S = 6, CX = 380, n = Math.max(1, Math.min(3, Math.floor((W + 2) / L))), spare = W - n * L;
      var step = (n > 1 && spare < 0) ? (W - L) / (n - 1) : L, row = (n - 1) * step + L, start = (W - row) / 2;
      var bw = W * S, bx = CX - bw / 2, rx = bx + start * S, rug = Math.min(720, bw + 210), zone = Math.max(0, start * S - 8);
      pct(q('.ps-rug'), CX - rug / 2, 318, rug, 300);
      pct(ns[0], bx - 144, 38, 120, 96); pct(ns[1], bx + bw + 24, 38, 120, 96);
      pct(q('.ps-frame'), bx - 8, 46, bw + 16, 500); pct(q('.ps-head-b'), bx - 14, 30, bw + 28, 26);
      pct(q('.ps-mat'), bx, 56, bw, 480); pct(q('.ps-duv'), bx - 7, 214, bw + 14, 336);
      pct(root.querySelector('.ps-dim:not(.ps-dim-w)'), rx, 190, row * S, 14); pct(q('.ps-dim-w'), bx, 567, bw, 16);
      pct(spares[0], bx + 4, 68, zone, 116); pct(spares[1], rx + row * S + 4, 68, zone, 116);
      for (var i = 0; i < 3; i++) {
        pils[i].hidden = i >= n;
        if (i < n) pct(pils[i], bx + (start + i * step) * S, 64, L * S, 120);
      }
      spares.forEach(function (sp) { sp.hidden = spare <= 0; var c = sp.firstChild; c.hidden = zone < 46; c.textContent = '+' + f(spare / 2); });
      q('.ps-rowlab').textContent = n + ' × ' + f(L) + ' = ' + f(n * L);
      var ov = q('.ps-over'); ov.hidden = spare >= 0; ov.textContent = 'Pressed together ' + f(-spare);
      q('.ps-bedlab').textContent = bedName + ' mattress · ' + f(W);
      var v = q('.ps-verdict');
      v.className = 'ps-verdict ' + (spare >= 0 ? 'good' : 'tight');
      v.textContent = spare >= 6 ? 'Room to spare' : spare >= 0 ? 'Fills the width' : 'Snug fit';
      q('.ps-head').textContent = ['', 'One', 'Two', 'Three'][n] + ' ' + name.toLowerCase() + ' pillow' + (n > 1 ? 's' : '');
      q('.ps-line').textContent = spare > 0 ? f(spare / 2) + ' of open sheet on each side of the row.'
        : spare === 0 ? 'The row matches the mattress edge to edge.' : 'They press together by ' + f(-spare) + ', which still lies flat.';
      q('.ps-scene').setAttribute('aria-label', 'Top view of a ' + bedName + ' bed with ' + n + ' ' + name + ' pillow' + (n > 1 ? 's' : '') + ', nightstands and a rug, drawn to scale');
      var rec = bb.getAttribute('data-rec');
      bedBtns.forEach(function (b) { b.setAttribute('aria-pressed', b === bb ? 'true' : 'false'); });
      pilBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b === pb ? 'true' : 'false');
        b.querySelector('.ps-best').hidden = b.getAttribute('data-pspil') !== rec;
      });
    };
    var self = this;
    root.addEventListener('click', function (e) {
      var b = e.target.closest('[data-psbed]'), p = e.target.closest('[data-pspil]');
      if (b) { s.bed = b.getAttribute('data-psbed'); s.pil = b.getAttribute('data-rec'); self.render(); }
      else if (p) { s.pil = p.getAttribute('data-pspil'); self.render(); }
    });
  }

  /* Bunk scene (bunk-bed-sizes): same geometry as bs_geom in build.py, in a 150 × 134 inch frame. */
  function BunkScene(root) {
    var T = JSON.parse(root.querySelector('.bs-data').textContent);
    var s = { type: root.getAttribute('data-type'), ceil: +root.getAttribute('data-ceil'), mat: +root.getAttribute('data-mat') };
    var UP = 52, LOW = 10, LMT = 8, RAIL = 64, SIT = 28;
    var q = function (c) { return root.querySelector(c); }, all = function (c) { return root.querySelectorAll(c); };
    var box = function (el, x, y, w, h) {
      el.style.left = (x / 1.5) + '%'; el.style.top = ((130 - y - h) / 1.34) + '%'; el.style.width = (w / 1.5) + '%'; el.style.height = (h / 1.34) + '%';
    };
    var pt = function (el, x, y) { el.style.left = (x / 1.5) + '%'; el.style.top = ((130 - y) / 1.34) + '%'; };
    var ft = function (i) { return unit === 'cm' ? (i * 0.0254).toFixed(2) + ' m' : Math.floor(i / 12) + ' ft' + (i % 12 ? ' ' + (i % 12) + ' in' : ''); };
    var posts = all('.bs-post'), decks = all('.bs-deck:not(.bs-rail)'), mats = all('.bs-mat'), dims = all('.bs-vdim'), chips = all('.bs-chip');
    this.render = function () {
      var t = T[s.type], uw = t[1], lw = t[3], ceil = s.ceil, m = s.mat, f = function (v) { return D.len(v, unit); };
      var cx = 78, fw = Math.max(uw, lw) + 4, fx = cx - fw / 2, head = ceil - UP - m, rail = RAIL - UP - m, low = UP - 3 - LOW - LMT;
      box(q('.bs-slab'), 0, ceil, 150, 134);
      box(posts[0], fx, 0, 3, RAIL + 2); box(posts[1], fx + fw - 3, 0, 3, RAIL + 2);
      box(decks[0], fx, LOW - 3, fw, 3); box(mats[0], cx - lw / 2, LOW, lw, LMT);
      box(decks[1], fx, UP - 3, fw, 3); box(mats[1], cx - uw / 2, UP, uw, m);
      box(q('.bs-rail'), fx, RAIL - 3, fw, 3); box(q('.bs-ladder'), fx + fw + 1, 0, 8, RAIL);
      var kid = q('.bs-kid'); box(kid, cx + uw / 2 - 17, UP + m, 12, SIT); kid.classList.toggle('hit', head < SIT);
      box(dims[0], fx - 6, UP + m, 4, head); box(dims[1], cx - lw / 2 + 3, LOW + LMT, 4, low);
      var hc = head >= 33 ? ['good', 'Room to sit up'] : head >= 28 ? ['tight', "Kids can sit up, adults can't"] : ['no', 'Too low to sit up'];
      var rc = rail >= 5 ? ['good', 'Meets the 5 in rule'] : ['no', 'Below the 5 in rule'];
      pt(chips[0], fx - 8, UP + m + head / 2); chips[0].className = 'ps-chip bs-chip bs-r ' + hc[0]; chips[0].textContent = f(head) + ' to ceiling';
      pt(chips[1], cx - lw / 2 + 9, (LOW + LMT + UP - 3) / 2); chips[1].textContent = f(low) + ' sitting room';
      pt(chips[2], fx + fw + 11, RAIL); chips[2].className = 'ps-chip bs-chip ' + rc[0]; chips[2].textContent = 'Rail +' + f(rail);
      pt(chips[3], 3, ceil + 5); chips[3].textContent = ft(ceil) + ' ceiling';
      q('[data-v="head"]').textContent = f(head); q('[data-v="rail"]').textContent = f(rail); q('[data-v="low"]').textContent = f(low);
      var th = q('[data-t="head"]'), tr = q('[data-t="rail"]');
      th.className = 'bs-tag ' + hc[0]; th.textContent = hc[1]; tr.className = 'bs-tag ' + rc[0]; tr.textContent = rc[1];
      q('.bs .ps-head').textContent = (hc[0] !== 'no' && rc[0] !== 'no') ? 'Works with your ' + ft(ceil) + ' ceiling' : 'Not right as set up';
      q('.bs-scene').setAttribute('aria-label', 'End view of a ' + t[0].toLowerCase() + ' over ' + t[2].toLowerCase() + ' bunk bed under a ' + ceil + ' inch ceiling, to scale');
      [['bstype', s.type], ['bsceil', s.ceil], ['bsmat', s.mat]].forEach(function (p) {
        all('[data-' + p[0] + ']').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-' + p[0]) === String(p[1]) ? 'true' : 'false'); });
      });
    };
    var self = this;
    root.addEventListener('click', function (e) {
      var b = e.target.closest('[data-bstype],[data-bsceil],[data-bsmat]');
      if (!b) return;
      if (b.hasAttribute('data-bstype')) s.type = b.getAttribute('data-bstype');
      if (b.hasAttribute('data-bsceil')) s.ceil = +b.getAttribute('data-bsceil');
      if (b.hasAttribute('data-bsmat')) s.mat = +b.getAttribute('data-bsmat');
      self.render();
    });
  }

  /* Headboard scene (headboard-sizes): same geometry as hs_geom in build.py, in a 150 × 114 inch frame. */
  function HeadboardScene(root) {
    var s = { bed: root.getAttribute('data-bed'), hb: root.getAttribute('data-hb'), h: +root.getAttribute('data-h') };
    var DECK = 24, q = function (c) { return root.querySelector(c); }, all = function (c) { return root.querySelectorAll(c); };
    var box = function (el, x, y, w, h) {
      el.style.left = (x / 1.5) + '%'; el.style.top = ((110 - y - h) / 1.14) + '%'; el.style.width = (w / 1.5) + '%'; el.style.height = (h / 1.14) + '%';
    };
    var pt = function (el, x, y) { el.style.left = (x / 1.5) + '%'; el.style.top = ((110 - y) / 1.14) + '%'; };
    var legs = all('.hs-leg'), ns = all('.hs-ns'), lamps = all('.hs-lamp'), pil = all('.hs-pil'), guides = all('.hs-guide'), chips = all('.hs-chip');
    this.render = function () {
      var bb = q('[data-hsbed="' + s.bed + '"]'), hbb = q('[data-hshb="' + s.hb + '"]');
      var bw = +bb.getAttribute('data-w'), hw = +hbb.getAttribute('data-w'), h = s.h, f = function (v) { return D.len(v, unit); };
      var bn = bb.firstChild.textContent, hn = hbb.getAttribute('data-name');
      var cx = 75, bx = cx - bw / 2, hx = cx - hw / 2, top = DECK + h, two = bw >= 50, pw = two ? bw / 2 - 5 : bw - 8, over = (hw - bw) / 2;
      box(legs[0], hx + 3, 0, 2.2, DECK); box(legs[1], hx + hw - 5.2, 0, 2.2, DECK);
      var panel = q('.hs-panel'); box(panel, hx, DECK - 4, hw, h + 4); panel.style.backgroundSize = (900 / hw).toFixed(2) + '% ' + (900 / (h + 4)).toFixed(2) + '%,100% 100%';
      box(q('.hs-frame'), bx - 1, 4, bw + 2, 9); box(q('.hs-mat'), bx, 13, bw, 11);
      box(ns[0], hx - 21, 0, 20, 25); box(ns[1], hx + hw + 1, 0, 20, 25);
      box(lamps[0], hx - 18, 25, 14, 20); box(lamps[1], hx + hw + 4, 25, 14, 20);
      box(q('.hs-art'), cx - 18, Math.min(Math.max(60, top + 6), 88), 36, 20);
      var vc = over < 0 ? ['no', 'Narrower than the mattress'] : over <= 3 ? ['good', 'Lines up with the mattress'] : over <= 6 ? ['tight', 'Runs a little past the bed'] : ['no', 'Too wide for this bed'];
      box(guides[0], bx - 0.5, DECK, 1, h + 5); box(guides[1], bx + bw - 0.5, DECK, 1, h + 5);
      guides.forEach(function (g) { g.className = 'hs-guide ' + vc[0]; });
      box(q('.ps-dim'), hx, top + 1, hw, 4); box(q('.hs-vdim'), hx + hw - 7, DECK, 3, h);
      box(pil[0], bx + (two ? 3 : 4), DECK - 2, pw, 9); box(pil[1], bx + 3 + pw + 4, DECK - 2, pw, 9); pil[1].hidden = !two;
      pt(chips[0], cx, top + 3); chips[0].textContent = f(hw) + ' headboard';
      pt(chips[1], hx + hw - 9, DECK + h / 2); chips[1].textContent = f(h) + (h >= 20 ? ' above mattress' : '');
      pt(chips[2], cx, 8.5); chips[2].textContent = f(bw) + ' mattress';
      var ov = q('[data-v="over"]'), sign = over < 0 ? '−' : '';
      ov.textContent = sign + (unit === 'cm' ? Math.round(Math.abs(over) * 2.54) + ' cm' : Math.abs(over) + ' in');
      var t = q('[data-t="over"]'); t.className = 'bs-tag ' + vc[0]; t.textContent = vc[1];
      q('[data-v="top"]').textContent = f(DECK + h); q('[data-v="wall"]').textContent = f(hw + 42);
      q('.hs .ps-head').textContent = hn + ' headboard on a ' + (bn === 'Cal King' ? bn : bn.toLowerCase()) + ' bed';
      q('.hs-scene').setAttribute('aria-label', 'Front view of a ' + bn + ' bed with a ' + hw + ' inch ' + hn + ' headboard, ' + h + ' in above the mattress, to scale');
      [['hsbed', s.bed], ['hshb', s.hb], ['hsh', String(s.h)]].forEach(function (p) {
        all('[data-' + p[0] + ']').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-' + p[0]) === p[1] ? 'true' : 'false'); });
      });
    };
    var self = this;
    root.addEventListener('click', function (e) {
      var b = e.target.closest('[data-hsbed],[data-hshb],[data-hsh]');
      if (!b) return;
      if (b.hasAttribute('data-hsbed')) { s.bed = b.getAttribute('data-hsbed'); s.hb = b.getAttribute('data-rec'); }
      if (b.hasAttribute('data-hshb')) s.hb = b.getAttribute('data-hshb');
      if (b.hasAttribute('data-hsh')) s.h = +b.getAttribute('data-hsh');
      self.render();
    });
  }

  /* Bed height scene (bed-height): same math as ht_geom in build.py, in a 110 × 81 inch frame. */
  function HeightScene(root) {
    var s = { f: +root.getAttribute('data-f'), t: +root.getAttribute('data-t'), h: +root.getAttribute('data-h') };
    var q = function (c) { return root.querySelector(c); }, all = function (c) { return root.querySelectorAll(c); };
    var box = function (el, x, y, w, h) {
      el.style.left = (x / 1.1) + '%'; el.style.top = ((78 - y - h) / 0.81) + '%'; el.style.width = (w / 1.1) + '%'; el.style.height = (h / 0.81) + '%';
    };
    var pt = function (el, x, y) { el.style.left = (x / 1.1) + '%'; el.style.top = ((78 - y) / 0.81) + '%'; };
    var legs = all('.hs-leg'), pil = all('.hs-pil'), chips = all('.hs-chip');
    this.render = function () {
      var F = s.f, T = s.t, H = s.h, f = function (v) { return D.len(v, unit); }, r1 = function (v) { return Math.round(v * 10) / 10; };
      var top = F + T, seat = top - 4, pop = H * 0.25 + 1, L = H * 0.245;
      var a = Math.asin(Math.max(-0.8, Math.min(0.8, (seat - pop) / L)));
      var bx = 8, bw = 60, hip = bx + bw - 4, kx = hip + L * Math.cos(a), ky = seat - L * Math.sin(a), torso = H * 0.52 - 9, d = seat - pop;
      box(q('.ht-hb'), bx - 1, top - 4, bw + 2, 30); box(q('.hs-frame'), bx - 1, 2, bw + 2, F - 2);
      box(legs[0], bx + 1, 0, 3, 3); box(legs[1], bx + bw - 4, 0, 3, 3);
      box(q('.ht-mat'), bx, F, bw, T); box(pil[0], bx + 3, top - 1, 26, 7); box(pil[1], bx + 31, top - 1, 26, 7);
      box(q('.ht-line'), bx, top - 0.25, 110 - bx, 0.5);
      box(q('.ht-torso'), hip - 5, seat, 10, torso); box(q('.ht-head'), hip - 4.5, seat + torso - 1, 9, 9); box(q('.ht-arm'), hip + 1, seat + 2, 3.6, torso - 5);
      var th = q('.ht-thigh'); box(th, hip, seat - 3, L, 6); th.style.transform = 'rotate(' + (a * 180 / Math.PI).toFixed(2) + 'deg)';
      box(q('.ht-shin'), kx - 2.25, 0, 4.5, ky); box(q('.ht-foot'), kx - 2, 0, 10, 3);
      var vc = d < -7 ? ['no', 'Very low: knees well above your hips'] : d < -2 ? ['tight', 'Low: knees above your hips']
        : d <= 4 ? ['good', 'Knees about level: a good height'] : d <= 7 ? ['tight', 'High: thighs slope down'] : ['no', 'Very high: feet barely reach the floor'];
      th.className = 'ht-p ht-thigh ' + vc[0];
      pt(chips[0], bx + bw / 2, F / 2 + 1); chips[0].textContent = 'Frame ' + f(F);
      pt(chips[1], bx + bw / 2, F + T / 2); chips[1].textContent = 'Mattress ' + f(T);
      pt(chips[2], 108, top + 3.2); chips[2].textContent = f(top) + ' to the top';
      pt(chips[3], kx + 4, Math.min(ky - 6, top - 6)); chips[3].className = 'ps-chip hs-chip ht-l ' + vc[0];
      chips[3].textContent = 'Knee ' + (unit === 'cm' ? Math.round(pop * 2.54) + ' cm' : r1(pop) + ' in');
      q('.ht .ps-head').textContent = f(top) + ' from the floor';
      q('[data-v="knee"]').textContent = 'knee ' + (unit === 'cm' ? Math.round(pop * 2.54) + ' cm' : r1(pop) + ' in');
      var tg = q('[data-t="sit"]'); tg.className = 'bs-tag ' + vc[0]; tg.textContent = vc[1];
      q('[data-v="pocket"]').textContent = unit === 'cm' ? Math.round((T + 1) * 2.54) + '–' + Math.round((T + 3) * 2.54) + ' cm' : (T + 1) + '–' + (T + 3) + ' in';
      q('.ht-scene').setAttribute('aria-label', 'End view of a bed ' + top + ' in high with a person ' + H + ' in tall sitting on its edge, to scale');
      [['htf', s.f], ['htt', s.t], ['hth', s.h]].forEach(function (p) {
        all('[data-' + p[0] + ']').forEach(function (b) { b.setAttribute('aria-pressed', +b.getAttribute('data-' + p[0]) === p[1] ? 'true' : 'false'); });
      });
    };
    var self = this;
    root.addEventListener('click', function (e) {
      var b = e.target.closest('[data-htf],[data-htt],[data-hth]');
      if (!b) return;
      ['htf', 'htt', 'hth'].forEach(function (k) { if (b.hasAttribute('data-' + k)) s[k.slice(2)] = +b.getAttribute('data-' + k); });
      self.render();
    });
  }

  /* Murphy scene (murphy-bed-dimensions): same geometry as mb_geom in build.py, in a 150 × 105 inch frame. */
  function MurphyScene(root) {
    var M = JSON.parse(root.querySelector('.mb-data').textContent);
    var s = { kind: root.getAttribute('data-kind'), size: root.getAttribute('data-size'), room: +root.getAttribute('data-mbroom'), open: root.getAttribute('data-open') === 'open' };
    var q = function (c) { return root.querySelector(c); }, all = function (c) { return root.querySelectorAll(c); };
    var box = function (el, x, y, w, h) {
      el.style.left = (x / 1.5) + '%'; el.style.top = ((102 - y - h) / 1.05) + '%'; el.style.width = (w / 1.5) + '%'; el.style.height = (h / 1.05) + '%';
    };
    var pt = function (el, x, y) { el.style.left = (x / 1.5) + '%'; el.style.top = ((102 - y) / 1.05) + '%'; };
    var chips = all('.hs-chip');
    this.render = function () {
      if (!M[s.kind][s.size]) s.size = 'queen';
      var v = M[s.kind][s.size], h = v[0], ww = v[1], d = v[2], p = v[3], room = s.room, W = 4, walk = room - p, f = function (x) { return D.len(x, unit); };
      var vc = walk >= 30 ? ['good', 'Room to walk past'] : walk >= 24 ? ['tight', 'Tight walkway'] : ['no', 'Too tight to walk past'];
      box(q('.mb-far'), W + room, 0, 150 - W - room, 96); box(q('.mb-cab'), W, 0, d, h); q('.mb-cab').classList.toggle('shut', !s.open);
      box(q('.mb-bed .hs-frame'), W + 2, 8, p - 2, 4); box(q('.mb-mat'), W + 2, 12, p - 4, 10); box(q('.mb-bed .hs-pil'), W + 4, 21, 18, 5); box(q('.mb-bed .hs-leg'), W + p - 6, 0, 3, 8);
      q('.mb-bed').hidden = !s.open;
      var gh = q('.mb-ghost'); box(gh, W, 0, p, 1.5); gh.hidden = s.open;
      var wk = q('.mb-walk'); box(wk, W + p, 0, Math.max(0, walk), 1.5); wk.className = 'mb-walk ' + vc[0];
      box(q('.mb-dimp'), W, 29, p, 3); var dw = q('.mb-dimw'); box(dw, W + p, 73, Math.max(0, walk), 3); dw.className = 'ps-dim mb-dimw ' + vc[0];
      box(q('.mb-dimr'), W, 88, room, 3);
      var per = q('.mb-person'); box(per, W + p + walk / 2 - 8, 0, 16, 69); per.hidden = walk < 18;
      pt(chips[0], W + p / 2, 30.5); chips[0].textContent = (s.open ? '' : 'Opens to ') + f(p) + ' from the wall';
      pt(chips[1], W + p + Math.max(0, walk) / 2, 74.5); chips[1].className = 'ps-chip hs-chip ' + vc[0]; chips[1].textContent = f(walk) + ' walkway';
      pt(chips[2], W + room / 2, 89.5); chips[2].textContent = 'Room ' + (unit === 'cm' ? (room * 0.0254).toFixed(2) + ' m' : room / 12 + ' ft') + ' deep';
      pt(chips[3], W + d + 2, h - 5); chips[3].textContent = f(h) + ' tall';
      var kn = s.kind.charAt(0).toUpperCase() + s.kind.slice(1);
      q('.mb .ps-head').textContent = kn + ' ' + s.size + ': ' + vc[1].toLowerCase();
      q('[data-v="p"]').textContent = f(p); q('[data-v="walk"]').textContent = f(walk);
      q('[data-v="cab"]').textContent = unit === 'cm' ? [h, ww, d].map(function (x) { return Math.round(x * 2.54); }).join(' × ') + ' cm' : h + ' × ' + ww + ' × ' + d + ' in';
      var tg = q('[data-t="walk"]'); tg.className = 'bs-tag ' + vc[0]; tg.textContent = vc[1];
      q('.mb-scene').setAttribute('aria-label', 'Side view of a ' + s.kind + ' ' + s.size + ' murphy bed in a room ' + room + ' in deep, to scale');
      all('[data-mbs]').forEach(function (b) {
        var k = b.getAttribute('data-mbs'), x = M[s.kind][k];
        b.hidden = !x; if (x) { var sp = b.querySelector('[data-len]'); sp.setAttribute('data-len', x[3]); sp.textContent = f(x[3]); }
      });
      [['mbk', s.kind], ['mbs', s.size], ['mbr', String(s.room)], ['mbo', s.open ? 'open' : 'closed']].forEach(function (pr) {
        all('[data-' + pr[0] + ']').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-' + pr[0]) === pr[1] ? 'true' : 'false'); });
      });
    };
    var self = this;
    root.addEventListener('click', function (e) {
      var b = e.target.closest('[data-mbk],[data-mbs],[data-mbr],[data-mbo]');
      if (!b) return;
      if (b.hasAttribute('data-mbk')) s.kind = b.getAttribute('data-mbk');
      if (b.hasAttribute('data-mbs')) s.size = b.getAttribute('data-mbs');
      if (b.hasAttribute('data-mbr')) s.room = +b.getAttribute('data-mbr');
      if (b.hasAttribute('data-mbo')) s.open = b.getAttribute('data-mbo') === 'open';
      self.render();
    });
  }

  var tools = [];
  document.querySelectorAll('[data-finder]').forEach(function (el) { tools.push(new Finder(el)); });
  document.querySelectorAll('[data-tool]').forEach(function (el) { tools.push(new Tool(el)); });
  document.querySelectorAll('[data-ps]').forEach(function (el) { tools.push(new PillowScene(el)); });
  document.querySelectorAll('[data-bs]').forEach(function (el) { tools.push(new BunkScene(el)); });
  document.querySelectorAll('[data-hs]').forEach(function (el) { tools.push(new HeadboardScene(el)); });
  document.querySelectorAll('[data-ht]').forEach(function (el) { tools.push(new HeightScene(el)); });
  document.querySelectorAll('[data-mb]').forEach(function (el) { tools.push(new MurphyScene(el)); });
  try {
    var params = new URLSearchParams(location.search);
    if (params.get('bed') && tools[0]) tools[0].load(params);
  } catch (err) { /* old browser: ignore the link */ }

  document.addEventListener('click', function (e) {
    var u = e.target.closest('[data-unit]');
    if (u) { unit = u.getAttribute('data-unit'); store.set('bz-unit', unit); applyUnits(); return; }
    var pick = e.target.closest('[data-pick]');
    if (pick && tools[0]) {
      var parts = pick.getAttribute('data-pick').split(',');
      tools[0].state.bed = parts[0];
      if (parts[1]) tools[0].state.ghost = parts[1];
      tools[0].render();
    }
  });

  /* Save the drawing next to a [data-dl] button: "png" draws it on a canvas at 2x with a caption band;
     "print" prints only that drawing, so the browser's "Save as PDF" gives a one-page plan. */
  function planCaption(fig) {
    var h1 = document.querySelector('h1'), v = fig && fig.querySelector('.tool-verdict, [data-pv-head]');
    return [(v ? v.textContent.trim() + ' · ' : '') + (h1 ? h1.textContent.trim() : ''), 'bedsizer.com · drawn to scale'];
  }
  function savePng(svg, lines, name) {
    var vb = (svg.getAttribute('viewBox') || '0 0 300 300').split(/[ ,]+/).map(parseFloat);
    var W = 1400, H = Math.round(W * vb[3] / vb[2]), band = 110;
    var c = svg.cloneNode(true);
    c.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); c.setAttribute('width', W); c.setAttribute('height', H);
    var data = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(c));
    var img = new Image();
    img.onload = function () {
      var cv = document.createElement('canvas'); cv.width = W + 80; cv.height = H + band + 80;
      var g = cv.getContext('2d');
      g.fillStyle = '#F6F1E9'; g.fillRect(0, 0, cv.width, cv.height);
      g.drawImage(img, 40, 40, W, H);
      g.fillStyle = '#2A2622'; g.font = '600 30px "Hanken Grotesk", Arial, sans-serif'; g.fillText(lines[0].slice(0, 90), 40, H + 95);
      g.fillStyle = '#2F6B62'; g.font = '24px "DM Mono", monospace'; g.fillText(lines[1], 40, H + 135);
      cv.toBlob(function (b) {
        var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name + '.png';
        document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
      }, 'image/png');
    };
    img.src = data;
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-dl]');
    if (!b) return;
    var box = b.closest('[data-tool], [data-planner], section') || document;
    var svg = box.querySelector('.tool-drawing svg, .planner-drawing svg');
    if (!svg) return;
    var fig = svg.closest('figure') || box, lines = planCaption(fig);
    var name = 'bedsizer-' + (location.pathname.replace(/^\/|\/$/g, '').replace(/\//g, '-') || 'room');
    if (b.getAttribute('data-dl') === 'png') { savePng(svg, lines, name); return; }
    var root = document.createElement('div'); root.className = 'print-root';
    var copy = fig.cloneNode(true); copy.querySelectorAll('details, .hint, button').forEach(function (n) { n.remove(); });
    /* the original stays in the page, hidden; give the copy its own ids so its patterns and filters still resolve */
    copy.innerHTML = copy.innerHTML.replace(/id="([^"]+)"/g, 'id="$1-p"').replace(/url\(#([^)]+)\)/g, 'url(#$1-p)').replace(/href="#([^"]+)"/g, 'href="#$1-p"');
    var cap = document.createElement('p'); cap.className = 'print-cap'; cap.textContent = lines[0] + ' · ' + lines[1];
    root.appendChild(copy); root.appendChild(cap); document.body.appendChild(root); document.body.classList.add('print-plan');
    var done = function () { document.body.classList.remove('print-plan'); root.remove(); window.removeEventListener('afterprint', done); };
    window.addEventListener('afterprint', done);
    window.print();
  });

  applyUnits();
})();
