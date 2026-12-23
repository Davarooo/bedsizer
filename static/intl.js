/* International sizes: the to-scale comparator (data-intl) and the cm lookup (data-cmlook).
   Same file runs at build time (Node) and in the browser, so the static page and the live one always say the same. */
(function (root) {
  'use strict';
  var node = typeof module !== 'undefined' && module.exports;
  var D = node ? require('./draw.js') : root.BedDraw;
  var CLOSE = 1.5;  /* inches a fitted sheet can be off in either direction and still count as close */
  var SAME = 0.75;  /* inches off, each way, that still counts as the same size in the lookup */

  function r(n) { return Math.round(n * 100) / 100; }
  function one(n) { return String(Math.round(n * 10) / 10); }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function len(i, unit) { return unit === 'cm' ? Math.round(i * 2.54) + ' cm' : one(i) + ' in'; }
  function size(b, unit) {
    return unit === 'cm' ? Math.round(b.w * 2.54) + ' × ' + Math.round(b.l * 2.54) + ' cm' : one(b.w) + ' × ' + one(b.l) + ' in';
  }
  /* "UK super king" for sentences; European sizes are named by their numbers. */
  function full(b) { return b.r === 'us' ? 'US ' + b.name : b.r === 'ikea' ? b.name : b.r === 'eu' ? 'European ' + b.name : (b.r === 'uk' ? 'UK ' : 'Australian ') + b.name; }

  /* How much a (abroad) differs from u (US). Under 0.1 in counts as equal. */
  function part(d, more, less, unit) { return Math.abs(d) < 0.1 ? '' : len(Math.abs(d), unit) + ' ' + (d > 0 ? more : less); }
  function diff(a, u, unit, than) {
    than = than || '';
    var w = part(a.w - u.w, 'wider', 'narrower', unit), l = part(a.l - u.l, 'longer', 'shorter', unit);
    return w && l ? w + ' and ' + l + (than && ' than ' + than) : w || l ? (w || l) + (than && ' than ' + than) + ', same ' + (w ? 'length' : 'width') : 'the same size' + (than && ' as ' + than);
  }
  /* A US fitted sheet is cut to the US mattress, so the gap between the two mattresses is the sheet's error. */
  function sheet(a, u) {
    var w = u.w - a.w, l = u.l - a.l;
    if (w < -CLOSE || l < -CLOSE) return { level: 'no', text: 'Too small' };
    if (w <= CLOSE && l <= CLOSE) return { level: 'good', text: 'Close fit' };
    return { level: 'tight', text: 'Loose' };
  }
  function area(a, u) { return Math.round((a.w * a.l / (u.w * u.l) - 1) * 100); }

  function words(a, u, unit) {
    var s = sheet(a, u), p = area(a, u), us = 'US ' + u.name.toLowerCase().replace('xl', 'XL').replace('california', 'California');
    var head = s.level === 'good' ? 'Nearly the same bed' : p === 0 ? 'Same area, other shape' : Math.abs(p) + '% ' + (p > 0 ? 'more' : 'less') + ' surface';
    return { head: head, line: full(a) + ': ' + diff(a, u, unit, 'a ' + us) + '.', sheet: s, wide: part(a.w - u.w, 'wider', 'narrower', unit) || 'same',
      long: part(a.l - u.l, 'longer', 'shorter', unit) || 'same' };
  }

  function tag(x, y, t, fill, ink, edge) {
    var w = t.length * 2.9 + 6;
    return '<rect x="' + r(x - w / 2) + '" y="' + r(y - 3.9) + '" width="' + r(w) + '" height="7.8" rx="3.9" fill="' + fill + '" stroke="' + edge + '" stroke-width=".4"/>' +
      '<text x="' + r(x) + '" y="' + r(y + 1.65) + '" text-anchor="middle" font-family="DM Mono, monospace" font-size="4.8" fill="' + ink + '">' + esc(t) + '</text>';
  }
  function rule(x1, y1, x2, y2, col) {
    var v = x1 === x2, a = v ? 'M' + r(x1 - 1.8) + ' ' + r(y1) + 'h3.6M' + r(x1 - 1.8) + ' ' + r(y2) + 'h3.6' : 'M' + r(x1) + ' ' + r(y1 - 1.8) + 'v3.6M' + r(x2) + ' ' + r(y1 - 1.8) + 'v3.6';
    return '<path d="M' + r(x1) + ' ' + r(y1) + 'L' + r(x2) + ' ' + r(y2) + a + '" stroke="' + col + '" stroke-width=".7" fill="none"/>';
  }
  function turned(x, y, g) { return '<g transform="rotate(-90 ' + r(x) + ' ' + r(y) + ')">' + g + '</g>'; }

  /* The bed from abroad, made up, with the US size as a dashed outline. Headboards aligned, one unit = one inch. */
  function draw(a, u, unit, id) {
    var W = 150, H = 124, cx = W / 2, top = 21, mw = Math.max(a.w, u.w), ml = Math.max(a.l, u.l), T = '#A84B29', K = '#1E4D46';
    var bed = D.single({ id: 'x-' + id, name: a.name, w: a.w, l: a.l }, 1, false).replace('<svg ', '<svg x="' + r(cx - a.w / 2 - 2) + '" y="' + r(top - 4.5) + '" ');
    var lx = cx - mw / 2 - 10, rx = cx + mw / 2 + 10, by = top + ml + 9;
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' +
      esc(full(a) + ' mattress, ' + size(a, unit) + ', with a US ' + u.name + ', ' + size(u, unit) + ', outlined at the same scale') + '">' +
      '<defs><pattern id="' + id + '-floor" width="15" height="72" patternUnits="userSpaceOnUse"><rect width="15" height="72" fill="#E7D3B3"/><rect x="5" width="5" height="72" fill="#E2CCA9"/>' +
      '<path d="M5 0V72M10 0V72M15 0V72M0 22H5M5 50H10M10 9H15" stroke="#CDB48D" stroke-width=".3"/></pattern></defs>' +
      '<rect width="' + W + '" height="' + H + '" rx="5" fill="url(#' + id + '-floor)"/>' + bed +
      '<rect data-us x="' + r(cx - u.w / 2) + '" y="' + top + '" width="' + r(u.w) + '" height="' + r(u.l) + '" rx="2" fill="none" stroke="' + T + '" stroke-width="1.2" stroke-dasharray="4 2.4"/>' +
      rule(cx - a.w / 2, 9, cx + a.w / 2, 9, K) + tag(cx, 9, len(a.w, unit), '#fff', K, K) +
      rule(lx, top, lx, top + a.l, K) + turned(lx, top + a.l / 2, tag(lx, top + a.l / 2, len(a.l, unit), '#fff', K, K)) +
      rule(cx - u.w / 2, by, cx + u.w / 2, by, T) + tag(cx, by, 'US ' + len(u.w, unit), T, '#fff', T) +
      rule(rx, top, rx, top + u.l, T) + turned(rx, top + u.l / 2, tag(rx, top + u.l / 2, 'US ' + len(u.l, unit), T, '#fff', T)) + '</svg>';
  }

  /* Which size is w × l inches, in any country we list? */
  function lookup(w, l, all) {
    var a = { w: Math.min(w, l), l: Math.max(w, l) }, hits = [], best = null, d = 1e9;
    all.forEach(function (b) {
      var dw = Math.abs(b.w - a.w), dl = Math.abs(b.l - a.l);
      if (dw <= SAME && dl <= SAME) hits.push(b);
      if (b.r === 'us' && dw + dl < d - 0.05) { d = dw + dl; best = b; }
    });
    return { hits: hits, us: best, bed: a };
  }
  function answer(w, l, unit, all) {
    var q = lookup(w, l, all), names = q.hits.map(full), you = size(q.bed, unit), out;
    if (q.bed.w < 20 || q.bed.l > 130) return '<b>Check the numbers.</b> ' + you + ' is outside the range of adult mattresses.';
    if (names.length) {
      var last = names.length > 1 ? names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1] : names[0];
      out = you + ' matches: <b>' + esc(last) + '</b>.';
    } else out = you + ' is <b>not a standard size</b> in the countries we list.';
    if (!q.hits.some(function (h) { return h.r === 'us'; })) {
      out += ' The closest US size is ' + esc(q.us.name) + ' (' + size(q.us, unit) + '): yours is ' + diff(q.bed, q.us, unit) + '.';
    }
    return out;
  }

  var api = { words: words, diff: diff, sheet: sheet, draw: draw, lookup: lookup, answer: answer, area: area, len: len, size: size, full: full };
  if (node) { module.exports = api; return; }
  if (!D) return;

  var unit = 'in';
  try { if (root.localStorage.getItem('bz-unit') === 'cm') unit = 'cm'; } catch (e) { /* private mode */ }
  var live = [];

  function Compare(el) {
    var data = JSON.parse(el.querySelector('.it-data').textContent), byId = {};
    data.forEach(function (b) { byId[b.id] = b; });
    var s = { a: el.getAttribute('data-a'), u: el.getAttribute('data-u') };
    var q = function (c) { return el.querySelector(c); };
    function sizes(rg) { return data.filter(function (b) { return b.r === rg && b.m; }); }
    function render(rebuilt) {
      var a = byId[s.a], u = byId[s.u], w = words(a, u, unit);
      if (rebuilt) {
        q('[data-it-sizes]').innerHTML = sizes(a.r).map(function (b) {
          return '<button type="button" data-it-a="' + b.id + '"><span>' + esc(b.name.replace('IKEA ', '')) + '</span><span>' + esc(b.t) + '</span></button>';
        }).join('');
      }
      [['r', a.r], ['a', s.a], ['u', s.u]].forEach(function (p) {
        el.querySelectorAll('[data-it-' + p[0] + ']').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-it-' + p[0]) === p[1] ? 'true' : 'false'); });
      });
      q('.it-drawing').innerHTML = draw(a, u, unit, el.id);
      q('.ps-head').textContent = w.head; q('.ps-line').textContent = w.line;
      q('[data-v="a"]').textContent = size(a, unit); q('[data-k="a"]').textContent = full(a);
      q('[data-v="u"]').textContent = size(u, unit); q('[data-k="u"]').textContent = full(u);
      var t = q('[data-v="s"]'); t.textContent = w.sheet.text; t.className = 'bs-v it-s ' + w.sheet.level;
      q('[data-k="s"]').textContent = 'US ' + u.name + ' fitted sheet';
    }
    el.addEventListener('click', function (e) {
      var b = e.target.closest('button');
      if (!b) return;
      var rebuilt = false;
      if (b.hasAttribute('data-it-r')) {
        var list = sizes(b.getAttribute('data-it-r'));
        s.a = (list.filter(function (x) { return x.us === s.u; }).pop() || list[0]).id; s.u = byId[s.a].us; rebuilt = true;
      } else if (b.hasAttribute('data-it-a')) { s.a = b.getAttribute('data-it-a'); s.u = byId[s.a].us; }
      else if (b.hasAttribute('data-it-u')) s.u = b.getAttribute('data-it-u');
      else return;
      render(rebuilt);
    });
    el.classList.add('is-live');
    live.push(function () { render(false); });
  }

  function Look(el) {
    var data = JSON.parse(el.querySelector('.it-data').textContent);
    var W = el.querySelector('[data-cw]'), L = el.querySelector('[data-cl]'), U = el.querySelector('[data-cu]'), O = el.querySelector('[data-cout]');
    function num(v) { v = parseFloat(String(v).replace(',', '.')); return isNaN(v) ? null : v; }
    function go() {
      var a = num(W.value), b = num(L.value), k = U.value === 'cm' ? 1 / 2.54 : 1;
      if (!a || !b) { O.textContent = 'Type both numbers.'; return; }
      O.innerHTML = answer(a * k, b * k, U.value, data);
    }
    [W, L, U].forEach(function (x) { x.addEventListener('input', go); x.addEventListener('change', go); });
  }

  document.querySelectorAll('[data-intl]').forEach(Compare);
  document.querySelectorAll('[data-cmlook]').forEach(Look);
  live.forEach(function (f) { f(); });
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-unit]');
    if (b) { unit = b.getAttribute('data-unit'); live.forEach(function (f) { f(); }); }
  });
})(typeof window !== 'undefined' ? window : this);
