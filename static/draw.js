/* bedsizer drawing engine. Same code runs in the browser and at build time (Node),
   so the static SVG in each page and the interactive one always match. */
(function (root) {
  'use strict';

  var C = {
    floorA: '#E3CFAF', floorB: '#DDC7A4', floorC: '#E8D6B8', joint: '#C9B08A',
    rug: '#B4CBC1', rugEdge: '#5E8A7E', wall: '#2A2622', head: '#8A6447',
    sheet: '#FFFFFF', duvet: '#F1EADD', fold: '#FFFFFF', edge: '#CDBFA8',
    stand: '#A27A57', standEdge: '#8A6447', bulb: '#FBE7C3', glow: '#E9AE5B',
    accent: '#2F6B62', accentDark: '#1E4D46', ghost: '#C2603A', muted: '#6B6258', panel: '#FBF8F2'
  };

  function r(n) { return Math.round(n * 100) / 100; }

  function len(inch, unit) {
    return unit === 'cm' ? Math.round(inch * 2.54) + ' cm' : Math.round(inch) + ' in';
  }

  function feet(ft, unit) {
    if (unit === 'cm') return (ft * 0.3048).toFixed(2) + ' m';
    var total = Math.round(ft * 12), f = Math.floor(total / 12), i = total % 12;
    return i ? f + ' ft ' + i + ' in' : f + ' ft';
  }

  /* Reads what people type for a room side: 10, 10.5, 10'6", 10 ft 6 in, 126 in, 3.2 m, 320 cm. Returns feet. */
  function parseFeet(text) {
    var t = String(text).toLowerCase().replace(/,/g, '.').trim();
    var n = t.match(/[0-9]+(?:\.[0-9]+)?/g);
    if (!n) return null;
    var a = parseFloat(n[0]), b = n[1] ? parseFloat(n[1]) : 0;
    if (/cm/.test(t)) return a / 30.48;
    if (/\bm\b|[0-9]\s*m$|meter|metre/.test(t)) return a / 0.3048;
    if (/^[0-9.]+\s*(in|inch|inches|")$/.test(t)) return a / 12;
    return a + b / 12;
  }

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* Fit verdict. Comfortable = 24 in beside the bed and 30 in at the foot.
     Under 12 in beside it or 18 in at the foot nobody can walk past, so it counts as not fitting. */
  function fit(bed, roomW, roomL) {
    var W = roomW * 12, L = roomL * 12;
    var side = (W - bed.w) / 2, foot = L - 4 - bed.l;
    var level = 'good';
    if (side < 12 || foot < 18) level = 'no';
    else if (side < 24 || foot < 30) level = 'tight';
    return { side: side, foot: foot, level: level };
  }

  var VERDICT = { good: 'Fits comfortably', tight: 'Tight squeeze', no: "Won't fit" };

  /* Shared look with the room planner: oak floor, patterned rug, warm lamps, soft shadows, a dressed bed. Units are inches. */
  function defs(id) {
    /* Shared materials: warm oak planks, a deep green rug, oat duvet with quilting, shaded pillows, upholstered headboard. */
    return '<defs><pattern id="' + id + '-oak" width="15" height="72" patternUnits="userSpaceOnUse"><rect width="15" height="72" fill="#D8B88E"/>' +
      '<rect width="5" height="72" fill="#DDBE95"/><rect x="5" width="5" height="72" fill="#D2B185"/><rect x="10" width="5" height="72" fill="#DABB90"/>' +
      '<path d="M5 0V72M10 0V72M15 0V72M0 22H5M5 50H10M10 9H15M10 61H15" stroke="#B9966C" stroke-width=".35"/>' +
      '<path d="M1.4 3c.5 6-.5 12 0 18M3.6 30c.4 7-.4 13 0 19M7.2 12c-.5 8 .5 14 0 22M8.6 54c.4 5-.4 10 0 14M12.4 26c.5 7-.5 13 0 20" stroke="#C9A77C" stroke-width=".22" fill="none"/></pattern>' +
      '<pattern id="' + id + '-rug" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="3" fill="#4F6B5F"/><path d="M0 1.5h3" stroke="#567366" stroke-width=".3"/><path d="M0 .4h3" stroke="rgba(255,255,255,.05)" stroke-width=".4"/></pattern>' +
      '<pattern id="' + id + '-quilt" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="none"/><path d="M0 0H12M0 0V12" stroke="#B9A383" stroke-width=".25" opacity=".55"/></pattern>' +
      '<pattern id="' + id + '-tuft" width="7" height="4.2" patternUnits="userSpaceOnUse"><circle cx="3.5" cy="2.1" r=".55" fill="#2F4A43" opacity=".7"/></pattern>' +
      '<radialGradient id="' + id + '-lamp"><stop offset="0" stop-color="#FFE2A0" stop-opacity=".85"/><stop offset="1" stop-color="#FFE2A0" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + id + '-shade" cx=".42" cy=".38" r=".7"><stop offset="0" stop-color="#FFF8E6"/><stop offset=".55" stop-color="#F3E2BE"/><stop offset="1" stop-color="#D6BE8E"/></radialGradient>' +
      '<linearGradient id="' + id + '-duv" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#DCCBB0"/><stop offset=".1" stop-color="#E8DAC4"/><stop offset=".9" stop-color="#E8DAC4"/><stop offset="1" stop-color="#DCCBB0"/></linearGradient>' +
      '<linearGradient id="' + id + '-foldg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFCF6"/><stop offset=".7" stop-color="#F3ECDF"/><stop offset="1" stop-color="#E0D3BE"/></linearGradient>' +
      '<linearGradient id="' + id + '-sheet" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#EFE8DC"/><stop offset=".08" stop-color="#FBF7F0"/><stop offset=".5" stop-color="#FFFDF9"/><stop offset=".92" stop-color="#FBF7F0"/><stop offset="1" stop-color="#EFE8DC"/></linearGradient>' +
      '<linearGradient id="' + id + '-wood" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9C7A5A"/><stop offset="1" stop-color="#7A5B42"/></linearGradient>' +
      '<linearGradient id="' + id + '-hbu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#809C92"/><stop offset="1" stop-color="#5A766C"/></linearGradient>' +
      '<radialGradient id="' + id + '-pil" cx=".5" cy=".42" r=".62"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".5" stop-color="#FAF5EC"/><stop offset=".85" stop-color="#EDE3D3"/><stop offset="1" stop-color="#DFD2BE"/></radialGradient>' +
      '<filter id="' + id + '-sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="1.6" stdDeviation="1.5" flood-color="#3B2A1A" flood-opacity=".3"/></filter></defs>';
  }

  /* A made bed seen from above: mattress at (x, y), w × l inches, headboard bar above it. */
  function bedArt(id, x, y, w, l, b, opt) {
    opt = opt || {};
    var o = [], fold = y + Math.min(25, l * 0.32), two = w >= 50, gap = Math.min(4, w * 0.06), pw = two ? (w - 3 * gap) / 2 : w - 2 * gap;
    var ph = Math.min(14, l * 0.17), rx = Math.min(2.2, w * 0.05);
    if (opt.head !== false) o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(x - 2) + '" y="' + r(y - 4.4) + '" width="' + r(w + 4) + '" height="4.6" rx="1.6" fill="url(#' + id + '-hbu)"/></g>' +
      '<rect x="' + r(x - 2) + '" y="' + r(y - 4.4) + '" width="' + r(w + 4) + '" height="4.6" rx="1.6" fill="url(#' + id + '-tuft)"/>');
    o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(x) + '" y="' + r(y) + '" width="' + r(w) + '" height="' + r(l) + '" rx="' + r(rx) + '" fill="url(#' + id + '-sheet)" stroke="#D9CCB6" stroke-width=".3"/></g>');
    o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(x - 0.8) + '" y="' + r(fold) + '" width="' + r(w + 1.6) + '" height="' + r(y + l - fold + 0.8) + '" rx="' + r(rx + 0.6) + '" fill="url(#' + id + '-duv)"/></g>');
    o.push('<rect x="' + r(x - 0.8) + '" y="' + r(fold) + '" width="' + r(w + 1.6) + '" height="' + r(y + l - fold + 0.8) + '" rx="' + r(rx + 0.6) + '" fill="url(#' + id + '-quilt)"/>');
    o.push('<rect x="' + r(x - 0.8) + '" y="' + r(fold) + '" width="' + r(w + 1.6) + '" height="' + r(Math.min(6, l * 0.075)) + '" rx="' + r(rx) + '" fill="url(#' + id + '-foldg)"/>');
    if (opt.throwBlanket !== false && l > 40) o.push('<rect x="' + r(x) + '" y="' + r(y + l - Math.min(11, l * 0.13)) + '" width="' + r(w) + '" height="' + r(Math.min(8.5, l * 0.1)) + '" fill="#C2603A" opacity=".85"/>');
    if (b && b.split) o.push('<line x1="' + r(x + w / 2) + '" y1="' + r(y) + '" x2="' + r(x + w / 2) + '" y2="' + r(y + l) + '" stroke="#D9CCB6" stroke-width=".4"/>');
    if (opt.pillows) {
      /* Real pillows: n of them, w inches across the bed and d inches deep, overlapping when they don't fit side by side. */
      var P = opt.pillows, n = P.n, tot = n * P.w, sp = tot <= w ? (w - tot) / (n + 1) : 0, step = tot <= w ? P.w + sp : (w - P.w) / Math.max(1, n - 1);
      for (var i = 0; i < n; i++) {
        var px = tot <= w ? x + sp + i * step : x + i * step;
        o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(px) + '" y="' + r(y + 2) + '" width="' + r(P.w) + '" height="' + r(P.d) + '" rx="' + r(Math.min(6, P.d * 0.3)) + '" fill="url(#' + id + '-pil)"/></g>');
        o.push('<path d="M' + r(px + 3) + ' ' + r(y + 2 + P.d / 2) + 'h' + r(P.w - 6) + '" stroke="#E6DCCB" stroke-width=".4" stroke-dasharray="1.2 1"/>');
      }
      return o.join('');
    }
    o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(x + gap) + '" y="' + r(y + 3) + '" width="' + r(pw) + '" height="' + r(ph) + '" rx="' + r(Math.min(5, ph * 0.35)) + '" fill="url(#' + id + '-pil)"/>' +
      (two ? '<rect x="' + r(x + 2 * gap + pw) + '" y="' + r(y + 3) + '" width="' + r(pw) + '" height="' + r(ph) + '" rx="' + r(Math.min(5, ph * 0.35)) + '" fill="url(#' + id + '-pil)"/>' : '') + '</g>');
    return o.join('');
  }

  /* Measurement in a rounded tag, like the planner. */
  function pill(x, y, t, vertical) {
    var w = t.length * 2.55 + 4, h = 6;
    var g = '<g' + (vertical ? ' transform="rotate(90 ' + r(x) + ' ' + r(y) + ')"' : '') + '><rect x="' + r(x - w / 2) + '" y="' + r(y - h / 2) + '" width="' + r(w) + '" height="' + h + '" rx="3" fill="#FFFFFF" stroke="#1E4D46" stroke-width=".35"/>' +
      '<text x="' + r(x) + '" y="' + r(y + 1.4) + '" text-anchor="middle" font-family="DM Mono, monospace" font-size="4" fill="#1E4D46">' + t + '</text></g>';
    return g;
  }

  /* A 5 ft 9 in person lying on their back, seen from above, head at y: hair, face, shirt, arms, jeans, shoes. */
  function personTop(id, cx, y) {
    return '<g filter="url(#' + id + '-sh)">' +
      '<rect x="' + r(cx - 11.6) + '" y="' + r(y + 11.5) + '" width="4" height="24" rx="2" fill="#5F7F76"/><rect x="' + r(cx + 7.6) + '" y="' + r(y + 11.5) + '" width="4" height="24" rx="2" fill="#5F7F76"/>' +
      '<circle cx="' + r(cx - 9.6) + '" cy="' + r(y + 37) + '" r="2" fill="#C99B7A"/><circle cx="' + r(cx + 9.6) + '" cy="' + r(y + 37) + '" r="2" fill="#C99B7A"/>' +
      '<rect x="' + r(cx - 7.6) + '" y="' + r(y + 34) + '" width="7.2" height="30" rx="3" fill="#465A72"/><rect x="' + r(cx + 0.4) + '" y="' + r(y + 34) + '" width="7.2" height="30" rx="3" fill="#465A72"/>' +
      '<ellipse cx="' + r(cx - 4) + '" cy="' + r(y + 65) + '" rx="3" ry="3.6" fill="#2F2A25"/><ellipse cx="' + r(cx + 4) + '" cy="' + r(y + 65) + '" rx="3" ry="3.6" fill="#2F2A25"/>' +
      '<rect x="' + r(cx - 8.4) + '" y="' + r(y + 10) + '" width="16.8" height="27" rx="6.5" fill="#6F8F86"/>' +
      '<rect x="' + r(cx - 2) + '" y="' + r(y + 8.4) + '" width="4" height="3" fill="#C99B7A"/>' +
      '<circle cx="' + r(cx) + '" cy="' + r(y + 4.6) + '" r="4.9" fill="#3A2A20"/><ellipse cx="' + r(cx) + '" cy="' + r(y + 5.6) + '" rx="3.9" ry="3.8" fill="#D2A584"/>' +
      '</g>';
  }

  /* Top view of a room with one bed against the top (width) wall. */
  function room(o) {
    var id = o.id || 'r';
    var unit = o.unit || 'in';
    var W = o.roomW * 12, L = o.roomL * 12, B = o.bed;
    var bx = (W - B.w) / 2, side = bx, foot = L - 4 - B.l;
    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="' + [-16, -18, r(W + 26), r(L + 26)].join(' ') +
      '" role="img" aria-label="' + esc('Top view of a ' + feet(o.roomW, unit) + ' by ' + feet(o.roomL, unit) +
      ' room with ' + (/^([AEIO]|RV)/.test(B.name) ? 'an ' : 'a ') + B.name + ' mattress (' + len(B.w, unit) + ' by ' + len(B.l, unit) + ') drawn to scale') + '">');
    out.push(defs(id) + '<defs><clipPath id="' + id + '-c"><rect width="' + r(W) + '" height="' + r(L) + '"/></clipPath></defs>');
    out.push('<rect width="' + r(W) + '" height="' + r(L) + '" fill="url(#' + id + '-oak)"/>');

    var rugW = Math.min(W - 8, B.w + 36);
    var rugY = 4 + B.l * 0.4;
    var rugH = Math.max(10, Math.min(L - rugY - 4, B.l * 0.6 + 24));
    out.push('<rect x="' + r((W - rugW) / 2) + '" y="' + r(rugY) + '" width="' + r(rugW) + '" height="' + r(rugH) +
      '" rx="1.3" fill="url(#' + id + '-rug)" filter="url(#' + id + '-sh)"/>');
    out.push('<rect x="' + r((W - rugW) / 2 + 2.2) + '" y="' + r(rugY + 2.2) + '" width="' + r(rugW - 4.4) + '" height="' + r(rugH - 4.4) + '" rx=".6" fill="none" stroke="#E6D9C2" stroke-width=".55"/>' +
      '<rect x="' + r((W - rugW) / 2 + 4.2) + '" y="' + r(rugY + 4.2) + '" width="' + r(rugW - 8.4) + '" height="' + r(rugH - 8.4) + '" rx=".4" fill="none" stroke="#E6D9C2" stroke-width=".25" opacity=".6"/>');

    /* Nightstands sit beside the wider of the two beds, so a compared size never runs over them. */
    var nsW = Math.max(B.w, o.ghost ? o.ghost.w : 0), nx = (W - nsW) / 2;
    if (o.nightstands && nx >= 22) {
      var lx = nx - 11, rx = nx + nsW + 11;
      out.push('<g clip-path="url(#' + id + '-c)"><circle cx="' + r(lx) + '" cy="11" r="22" fill="url(#' + id + '-lamp)"/>' +
        '<circle cx="' + r(rx) + '" cy="11" r="22" fill="url(#' + id + '-lamp)"/></g>');
      out.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(nx - 21) + '" y="2" width="20" height="16" rx="1.2" fill="url(#' + id + '-wood)"/>' +
        '<rect x="' + r(nx + nsW + 1) + '" y="2" width="20" height="16" rx="1.2" fill="url(#' + id + '-wood)"/></g>');
      out.push('<circle cx="' + r(lx) + '" cy="10" r="5" fill="url(#' + id + '-shade)"/><circle cx="' + r(rx) + '" cy="10" r="5" fill="url(#' + id + '-shade)"/>' +
        '<rect x="' + r(rx - 8) + '" y="13" width="5.5" height="4" rx=".5" fill="#C2603A" transform="rotate(-12 ' + r(rx - 5) + ' 15)"/>');
    }

    out.push(bedArt(id, bx, 4, B.w, B.l, B));
    /* Exact mattress outline, kept for the scale check and for screen readers' sake of a clean shape. */
    out.push('<rect x="' + r(bx) + '" y="4" width="' + r(B.w) + '" height="' + r(B.l) + '" rx="2.2" fill="none" stroke="#D8CBB5" stroke-width=".3"/>');
    var two = B.w >= 50, pw = two ? (B.w - 3 * Math.min(4, B.w * 0.06)) / 2 : B.w - 8;

    if (o.person && B.l >= 70) {
      var cx = two ? bx + 4 + pw / 2 : W / 2;
      out.push(personTop(id, cx, 8));
    }

    if (o.ghost && o.ghost.id !== B.id) {
      var G = o.ghost;
      out.push('<rect x="' + r((W - G.w) / 2) + '" y="4" width="' + r(G.w) + '" height="' + r(G.l) + '" rx="2.5" fill="none" stroke="' + C.ghost + '" stroke-width="1.3" stroke-dasharray="4 2.5"/>');
      out.push('<text x="' + r((W + G.w) / 2 - 2) + '" y="' + r(Math.min(L - 3, G.l + 10)) + '" font-family="Hanken Grotesk, sans-serif" font-size="4.6" font-weight="700" fill="' + C.ghost + '" text-anchor="end">' + esc(G.name) + '</text>');
    }

    out.push('<rect x="-1.4" y="-1.4" width="' + r(W + 2.8) + '" height="' + r(L + 2.8) + '" fill="none" stroke="' + C.wall + '" stroke-width="2.8"/>');
    if (W > 70) out.push('<rect x="' + r(W * 0.62) + '" y="-2.4" width="' + r(Math.min(40, W * 0.3)) + '" height="2.2" fill="#DDEBF0" stroke="' + C.wall + '" stroke-width=".45"/>');
    var d1 = L - 40, d2 = L - 8;
    if (L > 60) {
      out.push('<line x1="' + r(W + 1.4) + '" y1="' + r(d1) + '" x2="' + r(W + 1.4) + '" y2="' + r(d2) + '" stroke="' + C.panel + '" stroke-width="3.4"/>');
      out.push('<path d="M ' + r(W - 32) + ' ' + r(d2) + ' A 32 32 0 0 1 ' + r(W) + ' ' + r(d1) + '" fill="rgba(42,38,34,.04)" stroke="#8C8276" stroke-width="0.45" stroke-dasharray="1.2 1.2"/>');
      out.push('<line x1="' + r(W) + '" y1="' + r(d2) + '" x2="' + r(W - 32) + '" y2="' + r(d2) + '" stroke="' + C.wall + '" stroke-width="1.2"/>');
    }

    var gy = 4 + B.l * 0.78;
    var line = function (x1, y1, x2, y2) {
      return '<path d="M' + r(x1) + ' ' + r(y1) + 'L' + r(x2) + ' ' + r(y2) + '" stroke="#1E4D46" stroke-width=".45" stroke-dasharray=".5 1.2" stroke-linecap="round"/>';
    };
    if (side > 6 && gy < L) {
      var st = len(side, unit), roomy = side >= st.length * 2.55 + 6;
      /* A narrow gap can't hold its tag across: the tag turns and runs down the gap, just under the line it measures. */
      out.push(line(0, gy, bx, gy) + line(bx + B.w, gy, W, gy));
      out.push(roomy ? pill(bx / 2, gy, st) : pill(bx / 2, gy + st.length * 1.3 + 3.5, st, true));
      out.push(roomy ? pill(bx + B.w + side / 2, gy, st) : pill(bx + B.w + side / 2, gy + st.length * 1.3 + 3.5, st, true));
    }
    if (foot > 10) out.push(line(W / 2 - 14, 4 + B.l, W / 2 - 14, L) + pill(W / 2 - 14, 4 + B.l + foot / 2, len(foot, unit)));
    out.push('<text x="' + r(W / 2) + '" y="-8" text-anchor="middle" font-family="DM Mono, monospace" font-size="5" fill="' + C.muted + '">' + feet(o.roomW, unit) + '</text>');
    out.push('<text x="-8" y="' + r(L / 2) + '" text-anchor="middle" font-family="DM Mono, monospace" font-size="5" fill="' + C.muted + '" transform="rotate(-90 -8 ' + r(L / 2) + ')">' + feet(o.roomL, unit) + '</text>');
    out.push('</svg>');
    return out.join('');
  }

  /* Two mattresses at the same scale, headboards aligned: the first dressed (pillows, duvet), the second as a dashed
     outline, with the difference in width and length written beside the drawing. */
  function pair(a, b, size) {
    var box = 112, pad = 16, S = (box - pad) / Math.max(a.w, a.l, b.w, b.l, 84);
    var w = box + 26, h = box + 10, cx = box / 2, top = 6;
    var ax = cx - a.w * S / 2, bx = cx - b.w * S / 2, aw = a.w * S, al = a.l * S, bw = b.w * S, bl = b.l * S;
    var o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + r(w) + ' ' + r(h) + '" role="img" aria-label="' +
      esc(a.name + ' (' + a.w + ' by ' + a.l + ' in) and ' + b.name + ' (' + b.w + ' by ' + b.l + ' in) at the same scale') + '">'];
    var pid = 'pr-' + a.id + '-' + b.id;
    o.push(defs(pid) + '<g transform="translate(' + r(ax) + ' ' + top + ') scale(' + r(S) + ')">' + bedArt(pid, 0, 0, a.w, a.l, a, { throwBlanket: a.l > 60 }) + '</g>');
    o.push('<rect x="' + r(bx) + '" y="' + top + '" width="' + r(bw) + '" height="' + r(bl) + '" rx="2.5" fill="none" stroke="' + C.ghost + '" stroke-width="1.3" stroke-dasharray="3.5 2.2"/>');
    var dw = b.w - a.w, dl = b.l - a.l, sgn = function (n) { return (n > 0 ? '+' : '−') + Math.abs(Math.round(n * 10) / 10) + '″'; };
    var by = top + Math.max(al, bl) + 12;
    if (dw) o.push('<text x="' + r(cx) + '" y="' + r(by) + '" text-anchor="middle" font-family="DM Mono, monospace" font-size="10.5" font-weight="500" fill="' + C.ghost + '">' + sgn(dw) + ' wide</text>');
    if (dl) {
      var lx = cx + Math.max(aw, bw) / 2 + 6, ly = top + Math.max(al, bl) / 2;
      o.push('<text x="' + r(lx) + '" y="' + r(ly) + '" font-family="DM Mono, monospace" font-size="10.5" font-weight="500" fill="' + C.ghost + '" transform="rotate(90 ' + r(lx) + ' ' + r(ly) + ')" text-anchor="middle">' + sgn(dl) + ' long</text>');
    }
    o.push('</svg>');
    return o.join('');
  }

  /* One mattress, scaled so every size shares the same inches-per-pixel: headboard, pillows and a folded duvet
     drawn the same way as in the room drawing, so the lineup reads as beds and not as blank boxes. */
  function single(b, scale, selected) {
    var S = scale || 1.2, id = 'sg-' + b.id;
    var w = (b.w + 4) * S, h = (b.l + 7) * S;
    return '<svg xmlns="http://www.w3.org/2000/svg" width="' + r(w) + '" height="' + r(h) + '" viewBox="0 0 ' + r(b.w + 4) + ' ' + r(b.l + 7) + '" aria-hidden="true">' +
      defs(id) + bedArt(id, 2, 4.5, b.w, b.l, b) + '</svg>';
  }

  /* A bed from above with real pillows on it, to scale: n pillows w × d inches. */
  function pillowBed(b, p, n, scale) {
    var S = scale || 1.6, id = 'pb-' + b.id + '-' + p.id, vw = b.w + 8, vh = Math.min(b.l, 46) + 16;
    var o = '<svg xmlns="http://www.w3.org/2000/svg" width="' + r(vw * S) + '" height="' + r(vh * S) + '" viewBox="0 0 ' + r(vw) + ' ' + r(vh) + '" role="img" aria-label="' +
      esc(n + ' ' + p.name + ' pillows (' + p.d + ' by ' + p.w + ' in) on a ' + b.name + ' mattress (' + b.w + ' in wide), to scale') + '">' +
      defs(id) + '<clipPath id="' + id + '-c"><rect width="' + r(vw) + '" height="' + r(vh - 9) + '"/></clipPath><g clip-path="url(#' + id + '-c)">' +
      bedArt(id, 4, 5.5, b.w, b.l, b, { pillows: { w: p.w, d: p.d, n: n }, throwBlanket: false }) + '</g>';
    var left = b.w - n * p.w;
    o += pill(4 + b.w / 2, vh - 4, left >= 0 ? b.w + '″ bed · ' + r(left) + '″ spare' : b.w + '″ bed · overlap ' + r(-left) + '″');
    return o + '</svg>';
  }

  /* Front view of a bed against the wall with an upholstered headboard hb.w inches wide, its top hb.h inches above the mattress. */
  function headboard(b, hb, scale) {
    var S = scale || 1.5, id = 'hb-' + b.id, side = 16, top = 12, frame = 13, thick = 11;
    var vw = Math.max(hb.w, b.w) + 2 * side, deck = frame + thick, H = deck + hb.h + top + 4, vh = H + 12;
    var fx = (vw - b.w) / 2, hx = (vw - hb.w) / 2, floor = H, mt = floor - deck, ht = mt - hb.h;
    var o = ['<svg xmlns="http://www.w3.org/2000/svg" width="' + r(vw * S) + '" height="' + r(vh * S) + '" viewBox="0 0 ' + r(vw) + ' ' + r(vh) + '" role="img" aria-label="' +
      esc(b.name + ' bed with a ' + hb.w + ' inch wide headboard, ' + hb.h + ' in above the mattress, front view to scale') + '">' + defs(id)];
    o.push('<defs><linearGradient id="' + id + '-uph" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5F8A80"/><stop offset="1" stop-color="#3F6A61"/></linearGradient>' +
      '<linearGradient id="' + id + '-wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4EEE4"/><stop offset="1" stop-color="#EADFCF"/></linearGradient></defs>');
    o.push('<rect width="' + r(vw) + '" height="' + r(floor) + '" fill="url(#' + id + '-wall)"/>');
    o.push('<rect y="' + r(floor) + '" width="' + r(vw) + '" height="' + r(vh - floor) + '" fill="url(#' + id + '-oak)"/>');
    o.push('<rect y="' + r(floor - 3) + '" width="' + r(vw) + '" height="3" fill="#FBF8F2" stroke="#E2D7C5" stroke-width=".3"/>');
    /* headboard: panel, legs to the floor, tufting */
    o.push('<rect x="' + r(hx + 3) + '" y="' + r(mt) + '" width="2.2" height="' + r(deck) + '" fill="url(#' + id + '-wood)"/><rect x="' + r(hx + hb.w - 5.2) + '" y="' + r(mt) + '" width="2.2" height="' + r(deck) + '" fill="url(#' + id + '-wood)"/>');
    o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(hx) + '" y="' + r(ht) + '" width="' + r(hb.w) + '" height="' + r(hb.h + 4) + '" rx="3" fill="url(#' + id + '-uph)"/></g>');
    var cols = Math.max(2, Math.round(hb.w / 9)), rows = Math.max(1, Math.round(hb.h / 9));
    for (var i = 1; i < cols; i++) for (var j = 1; j <= rows; j++) {
      var bx = hx + hb.w * i / cols, by = ht + (hb.h - 2) * j / (rows + 1);
      if (by < mt - 3) o.push('<circle cx="' + r(bx) + '" cy="' + r(by) + '" r=".7" fill="#2F544C"/>');
    }
    /* bed: frame, mattress, duvet, pillows seen from the foot */
    o.push('<rect x="' + r(fx - 1) + '" y="' + r(floor - frame) + '" width="' + r(b.w + 2) + '" height="' + r(frame - 4) + '" rx="1" fill="url(#' + id + '-wood)"/>');
    o.push('<rect x="' + r(fx + 1) + '" y="' + r(floor - 4) + '" width="2" height="4" fill="#5E4330"/><rect x="' + r(fx + b.w - 3) + '" y="' + r(floor - 4) + '" width="2" height="4" fill="#5E4330"/>');
    var two = b.w >= 50, pw = two ? b.w / 2 - 5 : b.w - 8;
    for (var k = 0; k < (two ? 2 : 1); k++) {
      var px = fx + (two ? 3 + k * (pw + 4) : 4);
      o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(px) + '" y="' + r(mt - 7) + '" width="' + r(pw) + '" height="9" rx="4.5" fill="url(#' + id + '-pil)" stroke="#D6C8B1" stroke-width=".35"/></g>');
    }
    o.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(fx) + '" y="' + r(mt) + '" width="' + r(b.w) + '" height="' + r(thick) + '" rx="2" fill="url(#' + id + '-duv)" stroke="#E2D7C5" stroke-width=".3"/></g>');
    o.push('<rect x="' + r(fx) + '" y="' + r(mt + thick - 4) + '" width="' + r(b.w) + '" height="3.2" fill="#C2603A" opacity=".85"/>');
    /* measurements */
    o.push('<path d="M' + r(hx) + ' ' + r(ht - 6) + 'h' + r(hb.w) + 'M' + r(hx) + ' ' + r(ht - 8) + 'v4M' + r(hx + hb.w) + ' ' + r(ht - 8) + 'v4" stroke="#1E4D46" stroke-width=".4"/>');
    o.push(pill(vw / 2, ht - 6, hb.w + '″ headboard'));
    o.push('<path d="M' + r(fx) + ' ' + r(floor + 5) + 'h' + r(b.w) + '" stroke="#1E4D46" stroke-width=".4" stroke-dasharray="1 1"/>');
    o.push(pill(vw / 2, floor + 5, b.w + '″ mattress'));
    var lx = hx + hb.w + 5;
    o.push('<path d="M' + r(lx) + ' ' + r(ht) + 'v' + r(hb.h) + '" stroke="#1E4D46" stroke-width=".4"/>');
    o.push(pill(lx + 3.5, ht + hb.h / 2, hb.h + '″ above', true));
    o.push('</svg>');
    return o.join('');
  }

  /* Scene helpers for the elevation drawings: a wall, an oak floor and a bed seen from the foot end. */
  function scene(id, vw, floor, vh) {
    return '<defs><linearGradient id="' + id + '-wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4EEE4"/><stop offset="1" stop-color="#EADFCF"/></linearGradient></defs>' +
      '<rect width="' + r(vw) + '" height="' + r(floor) + '" fill="url(#' + id + '-wall)"/>' +
      '<rect y="' + r(floor) + '" width="' + r(vw) + '" height="' + r(vh - floor) + '" fill="url(#' + id + '-oak)"/>';
  }
  function endBed(id, x, top, w, t) {
    /* mattress top at y=top, t inches thick, with a pillow and duvet edge */
    return '<g filter="url(#' + id + '-sh)"><rect x="' + r(x + 3) + '" y="' + r(top - 6) + '" width="' + r(Math.max(10, w - 6)) + '" height="7.5" rx="3.7" fill="url(#' + id + '-pil)" stroke="#D6C8B1" stroke-width=".35"/></g>' +
      '<g filter="url(#' + id + '-sh)"><rect x="' + r(x) + '" y="' + r(top) + '" width="' + r(w) + '" height="' + r(t) + '" rx="1.8" fill="url(#' + id + '-duv)" stroke="#E2D7C5" stroke-width=".3"/></g>' +
      '<rect x="' + r(x) + '" y="' + r(top + t - 3) + '" width="' + r(w) + '" height="2.4" fill="#C2603A" opacity=".85"/>';
  }
  function vline(x, y1, y2, label, side) {
    var o = '<path d="M' + r(x) + ' ' + r(y1) + 'V' + r(y2) + 'M' + r(x - 1.5) + ' ' + r(y1) + 'h3M' + r(x - 1.5) + ' ' + r(y2) + 'h3" stroke="#1E4D46" stroke-width=".4"/>';
    return o + pill(x + (side || 0), (y1 + y2) / 2, label, true);
  }

  /* Bunk bed from the foot end: o = {lower:{w,name}, upper:{w,name}, ceil, lowDeck, upDeck, mt, guard} in inches. */
  function bunk(o, scale) {
    var S = scale || 2, id = 'bk-' + o.key, side = 22, fw = Math.max(o.lower.w, o.upper.w) + 4;
    var vw = fw + 2 * side + 14, top = 6, floor = top + o.ceil, vh = floor + 12, fx = side, out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + r(vw * S) + '" height="' + r(vh * S) + '" viewBox="0 0 ' + r(vw) + ' ' + r(vh) + '" role="img" aria-label="' +
      esc(o.upper.name + ' over ' + o.lower.name + ' bunk bed under a ' + o.ceil + ' inch ceiling, end view to scale') + '">' + defs(id) + scene(id, vw, floor, vh));
    out.push('<rect x="0" y="0" width="' + r(vw) + '" height="' + top + '" fill="#D9CDBA"/>');
    var low = floor - o.lowDeck, up = floor - o.upDeck, post = up - o.mt - o.guard - 3;
    [fx, fx + fw - 2.4].forEach(function (x) { out.push('<rect x="' + r(x) + '" y="' + r(post) + '" width="2.4" height="' + r(floor - post) + '" rx=".6" fill="url(#' + id + '-wood)"/>'); });
    out.push('<rect x="' + r(fx) + '" y="' + r(low) + '" width="' + r(fw) + '" height="3" fill="url(#' + id + '-wood)"/>');
    out.push('<rect x="' + r(fx) + '" y="' + r(up) + '" width="' + r(fw) + '" height="3" fill="url(#' + id + '-wood)"/>');
    out.push(endBed(id, fx + (fw - o.lower.w) / 2, low - o.lmt, o.lower.w, o.lmt));
    out.push(endBed(id, fx + (fw - o.upper.w) / 2, up - o.mt, o.upper.w, o.mt));
    out.push('<rect x="' + r(fx) + '" y="' + r(post) + '" width="' + r(fw) + '" height="2.2" fill="url(#' + id + '-wood)"/>');
    var lx = fx + fw + 2;
    for (var y = up + 4; y < floor - 2; y += 10) out.push('<rect x="' + r(lx) + '" y="' + r(y) + '" width="7" height="1.4" fill="url(#' + id + '-wood)"/>');
    out.push('<rect x="' + r(lx) + '" y="' + r(up - 2) + '" width="1.4" height="' + r(floor - up + 2) + '" fill="url(#' + id + '-wood)"/><rect x="' + r(lx + 6) + '" y="' + r(up - 2) + '" width="1.4" height="' + r(floor - up + 2) + '" fill="url(#' + id + '-wood)"/>');
    out.push(vline(8, top, up - o.mt, (o.ceil - o.upDeck - o.mt) + '″ to ceiling', 0));
    out.push(pill(fx + fw / 2, post - 4, 'rail ' + o.guard + '″ above mattress'));
    out.push(vline(fx + fw / 2 + 14, up + 3, low - o.lmt, (o.upDeck - 3 - o.lowDeck - o.lmt) + '″ sitting room', 0));
    out.push(pill(vw / 2, floor + 6, o.lower.w + '″ ' + o.lower.name.toLowerCase() + ' below · ' + o.upper.w + '″ ' + o.upper.name.toLowerCase() + ' on top'));
    return out.join('') + '</svg>';
  }

  /* Murphy bed from the side: cabinet d deep against the wall, the open bed projecting p inches. */
  function murphy(o, scale) {
    var S = scale || 1.6, id = 'mb-' + o.key, wall = 6, vw = wall + o.p + 34, floor = o.h + 14, vh = floor + 12, out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + r(vw * S) + '" height="' + r(vh * S) + '" viewBox="0 0 ' + r(vw) + ' ' + r(vh) + '" role="img" aria-label="' +
      esc(o.name + ' murphy bed, side view: ' + o.d + ' inch deep cabinet, ' + o.p + ' inches from the wall when open') + '">' + defs(id) + scene(id, vw, floor, vh));
    out.push('<rect x="0" y="0" width="' + wall + '" height="' + r(floor) + '" fill="#2A2622"/>');
    var cx = wall, ct = floor - o.h;
    out.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(cx) + '" y="' + r(ct) + '" width="' + r(o.d) + '" height="' + r(o.h) + '" rx="1" fill="url(#' + id + '-wood)"/></g>');
    out.push('<rect x="' + r(cx + 2) + '" y="' + r(ct + 3) + '" width="' + r(o.d - 4) + '" height="' + r(o.h - 6) + '" rx="1" fill="none" stroke="#5E4330" stroke-width=".5"/>');
    var bt = floor - 21, bl = o.p - o.d;
    out.push('<rect x="' + r(cx + o.d) + '" y="' + r(bt + 10) + '" width="' + r(bl) + '" height="4" fill="url(#' + id + '-wood)" opacity=".9"/>');
    out.push('<rect x="' + r(cx + o.p - 5) + '" y="' + r(bt + 14) + '" width="2.4" height="' + r(floor - bt - 14) + '" fill="#5E4330"/>');
    out.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(cx + o.d) + '" y="' + r(bt) + '" width="' + r(bl) + '" height="10" rx="2" fill="url(#' + id + '-duv)" stroke="#E2D7C5" stroke-width=".3"/></g>');
    out.push('<rect x="' + r(cx + o.d + 2) + '" y="' + r(bt - 5) + '" width="20" height="6.5" rx="3" fill="url(#' + id + '-pil)" stroke="#D6C8B1" stroke-width=".35"/>');
    out.push('<rect x="' + r(cx + o.p - 22) + '" y="' + r(bt) + '" width="10" height="10" fill="#C2603A" opacity=".85"/>');
    out.push('<path d="M' + r(cx) + ' ' + r(floor + 5) + 'h' + r(o.p) + '" stroke="#1E4D46" stroke-width=".4" stroke-dasharray="1 1"/>');
    out.push(pill(cx + o.p / 2, floor + 5, o.p + '″ from the wall, open'));
    out.push(pill(cx + o.d / 2, ct - 5, o.d + '″ deep'));
    out.push(vline(cx + o.p + 14, ct, floor, o.h + '″ cabinet', 0));
    return out.join('') + '</svg>';
  }

  /* Side view of a bed: frame f inches, mattress t inches, total written beside it. */
  function bedSide(o, scale) {
    var S = scale || 2.2, id = 'bs-' + o.key, L = 80, vw = L + 40, floor = 44, vh = floor + 10, x = 8, out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + r(vw * S) + '" height="' + r(vh * S) + '" viewBox="0 0 ' + r(vw) + ' ' + r(vh) + '" role="img" aria-label="' +
      esc('Bed ' + (o.f + o.t) + ' inches high: ' + o.f + ' inch frame plus ' + o.t + ' inch mattress, side view to scale') + '">' + defs(id) + scene(id, vw, floor, vh));
    var ft = floor - o.f, mt = ft - o.t;
    out.push('<rect x="' + r(x) + '" y="' + r(ft) + '" width="' + L + '" height="' + r(Math.min(5, o.f - 2)) + '" rx="1" fill="url(#' + id + '-wood)"/>');
    [x + 1, x + L - 3.5].forEach(function (lx) { out.push('<rect x="' + r(lx) + '" y="' + r(ft) + '" width="2.5" height="' + r(o.f) + '" fill="#5E4330"/>'); });
    out.push('<rect x="' + r(x - 2.5) + '" y="' + r(mt - 18) + '" width="2.5" height="' + r(floor - mt + 18) + '" rx=".8" fill="url(#' + id + '-wood)"/>');
    out.push('<g filter="url(#' + id + '-sh)"><rect x="' + r(x) + '" y="' + r(mt) + '" width="' + L + '" height="' + r(o.t) + '" rx="2" fill="#FBF8F2" stroke="#E2D7C5" stroke-width=".3"/></g>');
    out.push('<rect x="' + r(x + 22) + '" y="' + r(mt - 1.6) + '" width="' + r(L - 22) + '" height="' + r(Math.min(o.t * 0.6, 7)) + '" rx="1.6" fill="url(#' + id + '-duv)" stroke="#E2D7C5" stroke-width=".25"/>');
    out.push('<rect x="' + r(x + 2) + '" y="' + r(mt - 5.5) + '" width="18" height="6" rx="3" fill="url(#' + id + '-pil)" stroke="#D6C8B1" stroke-width=".35"/>');
    out.push('<rect x="' + r(x + L - 12) + '" y="' + r(mt - 1.6) + '" width="9" height="' + r(Math.min(o.t * 0.6, 7)) + '" fill="#C2603A" opacity=".85"/>');
    var ax = x + L + 6;
    out.push(vline(ax, ft, floor, o.f + '″', 0));
    out.push(vline(ax + 10, mt, ft, o.t + '″', 0));
    out.push(vline(ax + 21, mt, floor, (o.f + o.t) + '″ total', 0));
    return out.join('') + '</svg>';
  }

  var api = { room: room, pair: pair, single: single, pillowBed: pillowBed, headboard: headboard, bunk: bunk, murphy: murphy, bedSide: bedSide, fit: fit, len: len, feet: feet, parseFeet: parseFeet, VERDICT: VERDICT };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.BedDraw = api;
})(typeof window !== 'undefined' ? window : this);
