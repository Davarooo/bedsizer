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

  /* Top view of a room with one bed against the top (width) wall. */
  function room(o) {
    var id = o.id || 'r';
    var unit = o.unit || 'in';
    var W = o.roomW * 12, L = o.roomL * 12, B = o.bed;
    var bx = (W - B.w) / 2, side = bx, foot = L - 4 - B.l;
    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="' + [-16, -18, r(W + 26), r(L + 26)].join(' ') +
      '" role="img" aria-label="' + esc('Top view of a ' + feet(o.roomW, unit) + ' by ' + feet(o.roomL, unit) +
      ' room with a ' + B.name + ' mattress (' + len(B.w, unit) + ' by ' + len(B.l, unit) + ') drawn to scale') + '">');
    out.push('<defs><pattern id="' + id + '-p" width="24" height="96" patternUnits="userSpaceOnUse">' +
      '<rect width="24" height="96" fill="' + C.floorA + '"/><rect x="6" width="6" height="96" fill="' + C.floorB + '"/>' +
      '<rect x="18" width="6" height="96" fill="' + C.floorC + '"/>' +
      '<path d="M0 0V96M6 0V96M12 0V96M18 0V96M0 40H6M12 70H18M6 20H12" stroke="' + C.joint + '" stroke-width="0.4"/></pattern>' +
      '<radialGradient id="' + id + '-g"><stop offset="0" stop-color="' + C.glow + '" stop-opacity="0.55"/>' +
      '<stop offset="1" stop-color="' + C.glow + '" stop-opacity="0"/></radialGradient>' +
      '<clipPath id="' + id + '-c"><rect width="' + r(W) + '" height="' + r(L) + '"/></clipPath></defs>');
    out.push('<rect width="' + r(W) + '" height="' + r(L) + '" fill="url(#' + id + '-p)"/>');

    var rugW = Math.min(W - 8, B.w + 36);
    var rugY = 4 + B.l * 0.4;
    var rugH = Math.max(10, Math.min(L - rugY - 4, B.l * 0.6 + 24));
    out.push('<rect x="' + r((W - rugW) / 2) + '" y="' + r(rugY) + '" width="' + r(rugW) + '" height="' + r(rugH) +
      '" fill="' + C.rug + '" stroke="' + C.rugEdge + '" stroke-width="1.4"/>');

    /* Nightstands sit beside the wider of the two beds, so a compared size never runs over them. */
    var nsW = Math.max(B.w, o.ghost ? o.ghost.w : 0), nx = (W - nsW) / 2;
    if (o.nightstands && nx >= 22) {
      var lx = nx - 11, rx = nx + nsW + 11;
      out.push('<g clip-path="url(#' + id + '-c)"><circle cx="' + r(lx) + '" cy="12" r="22" fill="url(#' + id + '-g)"/>' +
        '<circle cx="' + r(rx) + '" cy="12" r="22" fill="url(#' + id + '-g)"/></g>');
      out.push('<rect x="' + r(nx - 21) + '" y="3" width="20" height="17" rx="1.5" fill="' + C.stand + '" stroke="' + C.standEdge + '" stroke-width="0.8"/>');
      out.push('<rect x="' + r(nx + nsW + 1) + '" y="3" width="20" height="17" rx="1.5" fill="' + C.stand + '" stroke="' + C.standEdge + '" stroke-width="0.8"/>');
      out.push('<circle cx="' + r(lx) + '" cy="11.5" r="4.2" fill="' + C.bulb + '"/><circle cx="' + r(rx) + '" cy="11.5" r="4.2" fill="' + C.bulb + '"/>');
    }

    out.push('<rect x="' + r(bx - 2) + '" y="0" width="' + r(B.w + 4) + '" height="4.5" rx="1" fill="' + C.head + '"/>');
    out.push('<rect x="' + r(bx) + '" y="4" width="' + r(B.w) + '" height="' + r(B.l) + '" rx="2.5" fill="' + C.sheet + '" stroke="' + C.edge + '" stroke-width="0.8"/>');
    out.push('<rect x="' + r(bx) + '" y="30" width="' + r(B.w) + '" height="' + r(Math.max(4, B.l - 26)) + '" rx="2.5" fill="' + C.duvet + '"/>');
    out.push('<rect x="' + r(bx) + '" y="30" width="' + r(B.w) + '" height="7" fill="' + C.fold + '"/>');
    if (B.split) {
      out.push('<line x1="' + r(bx + B.w / 2) + '" y1="4" x2="' + r(bx + B.w / 2) + '" y2="' + r(4 + B.l) + '" stroke="' + C.edge + '" stroke-width="0.8"/>');
    }
    var two = B.w >= 50, pw = two ? (B.w - 12) / 2 : Math.max(8, B.w - 8);
    out.push('<rect x="' + r(bx + 4) + '" y="8" width="' + r(pw) + '" height="' + (B.l < 60 ? 8 : 15) + '" rx="4" fill="#FFFFFF" stroke="' + C.edge + '" stroke-width="0.6"/>');
    if (two) out.push('<rect x="' + r(bx + 8 + pw) + '" y="8" width="' + r(pw) + '" height="15" rx="4" fill="#FFFFFF" stroke="' + C.edge + '" stroke-width="0.6"/>');

    if (o.person && B.l >= 70) {
      var cx = two ? bx + 4 + pw / 2 : W / 2;
      out.push('<g fill="none" stroke="' + C.accent + '" stroke-width="1.2" stroke-dasharray="2 1.4">' +
        '<circle cx="' + r(cx) + '" cy="12.8" r="4.8"/><rect x="' + r(cx - 9) + '" y="18.5" width="18" height="26" rx="7"/>' +
        '<rect x="' + r(cx - 7.5) + '" y="42" width="6.5" height="35" rx="3.2"/><rect x="' + r(cx + 1) + '" y="42" width="6.5" height="35" rx="3.2"/></g>');
    }

    if (o.ghost && o.ghost.id !== B.id) {
      var G = o.ghost;
      out.push('<rect x="' + r((W - G.w) / 2) + '" y="4" width="' + r(G.w) + '" height="' + r(G.l) + '" rx="2.5" fill="none" stroke="' + C.ghost + '" stroke-width="1.3" stroke-dasharray="4 2.5"/>');
      out.push('<text x="' + r((W + G.w) / 2 - 2) + '" y="' + r(Math.min(L - 3, G.l + 10)) + '" font-family="Hanken Grotesk, sans-serif" font-size="4.6" font-weight="700" fill="' + C.ghost + '" text-anchor="end">' + esc(G.name) + '</text>');
    }

    out.push('<rect width="' + r(W) + '" height="' + r(L) + '" fill="none" stroke="' + C.wall + '" stroke-width="3"/>');
    var d1 = L - 40, d2 = L - 8;
    if (L > 60) {
      out.push('<line x1="' + r(W) + '" y1="' + r(d1) + '" x2="' + r(W) + '" y2="' + r(d2) + '" stroke="' + C.panel + '" stroke-width="4"/>');
      out.push('<path d="M ' + r(W - 32) + ' ' + r(d2) + ' A 32 32 0 0 1 ' + r(W) + ' ' + r(d1) + '" fill="none" stroke="' + C.muted + '" stroke-width="0.7" stroke-dasharray="1.5 1.5"/>');
      out.push('<line x1="' + r(W) + '" y1="' + r(d2) + '" x2="' + r(W - 32) + '" y2="' + r(d2) + '" stroke="' + C.wall + '" stroke-width="1.2"/>');
    }

    var gy = 4 + B.l * 0.78;
    var lab = function (x1, y1, x2, y2, tx, ty, t, vertical) {
      return '<line x1="' + r(x1) + '" y1="' + r(y1) + '" x2="' + r(x2) + '" y2="' + r(y2) + '" stroke="' + C.accent + '" stroke-width="0.6"/>' +
        '<text x="' + r(tx) + '" y="' + r(ty) + '" text-anchor="' + (vertical ? 'start' : 'middle') + '"' + (vertical ? ' transform="rotate(90 ' + r(tx) + ' ' + r(ty) + ')"' : '') +
        ' font-family="DM Mono, monospace" font-size="4.6" fill="' + C.accentDark + '" stroke="#FFFFFF" stroke-width="1.6" paint-order="stroke">' + t + '</text>';
    };
    if (side > 6 && gy < L) {
      var st = len(side, unit), roomy = side >= st.length * 2.8 + 5;
      /* A narrow gap can't hold its label across: it turns and runs down the gap, just under the line it measures. */
      out.push(roomy ? lab(0, gy, bx, gy, bx / 2, gy - 2.5, st) : lab(0, gy, bx, gy, bx / 2 - 1.6, gy + 2.5, st, true));
      out.push(roomy ? lab(bx + B.w, gy, W, gy, bx + B.w + side / 2, gy - 2.5, st) : lab(bx + B.w, gy, W, gy, bx + B.w + side / 2 - 1.6, gy + 2.5, st, true));
    }
    if (foot > 10) out.push(lab(W / 2 - 14, 4 + B.l, W / 2 - 14, L, W / 2 - 14, 4 + B.l + foot / 2 + 1.6, len(foot, unit)));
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
    var two = a.w >= 50, g = 3, pw = two ? (aw - 3 * g) / 2 : aw - 2 * g, ph = Math.min(10, al * 0.14), fy = top + ph + 7;
    var o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + r(w) + ' ' + r(h) + '" role="img" aria-label="' +
      esc(a.name + ' (' + a.w + ' by ' + a.l + ' in) and ' + b.name + ' (' + b.w + ' by ' + b.l + ' in) at the same scale') + '">'];
    o.push('<rect x="' + r(Math.min(ax, bx) - 2) + '" y="' + (top - 4) + '" width="' + r(Math.max(aw, bw) + 4) + '" height="3.5" rx="1" fill="' + C.head + '"/>');
    o.push('<rect x="' + r(ax + 1.5) + '" y="' + (top + 2) + '" width="' + r(aw) + '" height="' + r(al) + '" rx="2.5" fill="#2A2622" opacity="0.07"/>');
    o.push('<rect x="' + r(ax) + '" y="' + top + '" width="' + r(aw) + '" height="' + r(al) + '" rx="2.5" fill="' + C.sheet + '" stroke="' + C.edge + '" stroke-width="0.8"/>');
    o.push('<rect x="' + r(ax) + '" y="' + r(fy) + '" width="' + r(aw) + '" height="' + r(top + al - fy) + '" rx="2.5" fill="' + C.duvet + '"/>');
    o.push('<rect x="' + r(ax) + '" y="' + r(fy) + '" width="' + r(aw) + '" height="4" fill="' + C.fold + '"/>');
    o.push('<rect x="' + r(ax + g) + '" y="' + (top + 3) + '" width="' + r(pw) + '" height="' + r(ph) + '" rx="3" fill="#FFFFFF" stroke="' + C.edge + '" stroke-width="0.6"/>');
    if (two) o.push('<rect x="' + r(ax + 2 * g + pw) + '" y="' + (top + 3) + '" width="' + r(pw) + '" height="' + r(ph) + '" rx="3" fill="#FFFFFF" stroke="' + C.edge + '" stroke-width="0.6"/>');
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
    var S = scale || 1.2, hb = 6;
    var bw = b.w * S, bl = b.l * S, w = bw + 6, h = bl + hb + 4, x = 3, y = hb;
    var two = b.w >= 50, gap = 5, pw = two ? (bw - 3 * gap) / 2 : Math.max(10, bw - 2 * gap), ph = Math.min(18, bl * 0.16);
    var foldY = y + ph + 12, out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + r(w) + '" height="' + r(h) + '" viewBox="0 0 ' + r(w) + ' ' + r(h) + '" aria-hidden="true">');
    out.push('<rect x="' + r(x + 2) + '" y="' + r(y + 3) + '" width="' + r(bw) + '" height="' + r(bl) + '" rx="3" fill="#2A2622" opacity="0.08"/>');
    out.push('<rect x="' + r(x - 2) + '" y="0" width="' + r(bw + 4) + '" height="' + (hb + 1) + '" rx="1.5" fill="' + (selected ? C.accentDark : C.head) + '"/>');
    out.push('<rect x="' + r(x) + '" y="' + y + '" width="' + r(bw) + '" height="' + r(bl) + '" rx="3" fill="' + C.sheet + '" stroke="' + C.edge + '" stroke-width="1"/>');
    out.push('<rect x="' + r(x) + '" y="' + r(foldY) + '" width="' + r(bw) + '" height="' + r(y + bl - foldY) + '" rx="3" fill="' + (selected ? '#D7E5E0' : C.duvet) + '"/>');
    out.push('<rect x="' + r(x) + '" y="' + r(foldY) + '" width="' + r(bw) + '" height="' + r(Math.min(9, bl * 0.07)) + '" fill="' + C.fold + '" opacity="0.95"/>');
    out.push('<line x1="' + r(x) + '" y1="' + r(foldY + Math.min(9, bl * 0.07)) + '" x2="' + r(x + bw) + '" y2="' + r(foldY + Math.min(9, bl * 0.07)) + '" stroke="' + C.edge + '" stroke-width="0.6"/>');
    if (b.split) out.push('<line x1="' + r(x + bw / 2) + '" y1="' + y + '" x2="' + r(x + bw / 2) + '" y2="' + r(y + bl) + '" stroke="' + C.edge + '" stroke-width="0.8"/>');
    out.push('<rect x="' + r(x + gap) + '" y="' + r(y + 5) + '" width="' + r(pw) + '" height="' + r(ph) + '" rx="5" fill="#FFFFFF" stroke="' + C.edge + '" stroke-width="0.8"/>');
    if (two) out.push('<rect x="' + r(x + 2 * gap + pw) + '" y="' + r(y + 5) + '" width="' + r(pw) + '" height="' + r(ph) + '" rx="5" fill="#FFFFFF" stroke="' + C.edge + '" stroke-width="0.8"/>');
    out.push('</svg>');
    return out.join('');
  }

  var api = { room: room, pair: pair, single: single, fit: fit, len: len, feet: feet, parseFeet: parseFeet, VERDICT: VERDICT };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.BedDraw = api;
})(typeof window !== 'undefined' ? window : this);
