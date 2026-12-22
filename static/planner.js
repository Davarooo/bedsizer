/* bedsizer room planner: bed + furniture drawn to scale, with every walkway measured.
   UMD: the same draw() runs in Node at build time and in the browser. Units are inches. */
(function (root) {
  'use strict';

  var BEDS = {
    twin: { name: 'Twin', w: 38, l: 75 }, 'twin-xl': { name: 'Twin XL', w: 38, l: 80 },
    full: { name: 'Full', w: 54, l: 75 }, queen: { name: 'Queen', w: 60, l: 80 },
    king: { name: 'King', w: 76, l: 80 }, 'california-king': { name: 'Cal King', w: 72, l: 84 }
  };
  var FRAMES = { '0x0': [0, 0], '2x2': [2, 2], '4x4': [4, 4], '4x8': [4, 8] };
  var KINDS = {
    nightstand: { name: 'Nightstand', w: 20, d: 16 },
    dresser: { name: 'Dresser', w: 60, d: 18 },
    desk: { name: 'Desk', w: 48, d: 24 },
    wardrobe: { name: 'Wardrobe', w: 40, d: 24 },
    bench: { name: 'Bench', w: 48, d: 16 },
    chair: { name: 'Chair', w: 30, d: 30 },
    custom: { name: 'Piece', w: 30, d: 20 }
  };
  var COMFY = 24, TIGHT = 12, FOOT = 30;

  function bedRect(s) {
    var b = BEDS[s.bed] || BEDS.queen, f = FRAMES[s.frame] || [0, 0];
    var w = b.w + f[0], l = b.l + f[1] + 4; /* 4 in headboard */
    return { id: 'bed', kind: 'bed', name: b.name, x: (s.W - w) / 2, y: 0, w: w, h: l, mw: b.w, ml: b.l };
  }

  /* Default spots for each piece, against walls, away from the bed and the door. */
  function place(kind, s) {
    var B = bedRect(s), k = KINDS[kind];
    if (kind === 'dresser') return { x: Math.max(0, s.W / 2 - k.w / 2), y: s.L - k.d, w: k.w, h: k.d };
    if (kind === 'desk') return { x: s.W - k.d, y: Math.max(B.h + 6, s.L - k.w - 30), w: k.d, h: k.w };
    if (kind === 'wardrobe') return { x: 0, y: Math.min(s.L - k.w, B.h + 6), w: k.d, h: k.w };
    if (kind === 'bench') return { x: (s.W - k.w) / 2, y: B.h + 2, w: k.w, h: k.d };
    if (kind === 'chair') return { x: s.W - k.w - 30, y: s.L - k.d - 40, w: k.w, h: k.d };
    return { x: (s.W - k.w) / 2, y: s.L / 2, w: k.w, h: k.d };
  }

  /* First spot against a wall that overlaps nothing and keeps the door clear. */
  function freeSpot(s, w, d, prefer) {
    var taken = [bedRect(s), doorZone(s)].concat(s.items), cands = [];
    if (prefer) cands.push(prefer);
    for (var t = 0; t <= Math.max(s.W, s.L); t += 6) {
      cands.push({ x: t, y: s.L - d, w: w, h: d });       /* wall facing the bed */
      cands.push({ x: s.W - d, y: s.L - w - t, w: d, h: w }); /* right wall */
      cands.push({ x: 0, y: s.L - w - t, w: d, h: w });       /* left wall */
    }
    var door = taken[1], solid = [taken[0]].concat(s.items);
    function inRoom(c) { return c.x >= 0 && c.y >= 0 && c.x + c.w <= s.W && c.y + c.h <= s.L; }
    function roomy(c) { /* 24 in of walking room to every other piece */
      var g = { x: c.x - COMFY + 1, y: c.y - COMFY + 1, w: c.w + 2 * COMFY - 2, h: c.h + 2 * COMFY - 2 };
      return !intersects(c, door) && !solid.some(function (o) { return intersects(g, o); });
    }
    function free(c) { return !taken.some(function (o) { return intersects(c, o); }); }
    for (var i = 0; i < cands.length; i++) if (inRoom(cands[i]) && roomy(cands[i])) return cands[i];
    /* No roomy spot: take the free spot with the widest gap to its neighbours. */
    function room(c) {
      var m = COMFY;
      solid.forEach(function (o) {
        var dx = Math.max(o.x - (c.x + c.w), c.x - (o.x + o.w), 0), dy = Math.max(o.y - (c.y + c.h), c.y - (o.y + o.h), 0);
        m = Math.min(m, Math.max(dx, dy));
      });
      return m;
    }
    var best = null, bs = -1;
    cands.forEach(function (c) { if (inRoom(c) && free(c)) { var r = room(c); if (r > bs) { bs = r; best = c; } } });
    if (best) return best;
    var f = prefer || { x: 0, y: 0, w: w, h: d };
    return { x: clampN(f.x, 0, s.W - f.w), y: clampN(f.y, 0, s.L - f.h), w: f.w, h: f.h };
  }

  function defaults(W, L, bed) {
    var s = { W: W, L: L, bed: bed || 'queen', frame: '2x2', door: { wall: 'left', at: 1, w: 32 }, items: [] };
    add(s, 'nightstands'); add(s, 'dresser'); add(s, 'desk');
    return s;
  }

  var seq = 0;
  function add(s, kind, custom) {
    if (kind === 'nightstands') {
      var B = bedRect(s), n = KINDS.nightstand;
      s.items.push({ id: 'ns1', kind: 'nightstand', name: n.name, x: B.x - n.w - 1, y: 0, w: n.w, h: n.d });
      s.items.push({ id: 'ns2', kind: 'nightstand', name: n.name, x: B.x + B.w + 1, y: 0, w: n.w, h: n.d });
      return;
    }
    var k = KINDS[kind] || KINDS.custom, w = custom ? custom.w : k.w, d = custom ? custom.d : k.d;
    var pref = custom ? null : place(kind, s), p = freeSpot(s, w, d, pref);
    s.items.push({ id: kind + (++seq), kind: kind, name: (custom && custom.name) || k.name, x: p.x, y: p.y, w: p.w, h: p.h });
  }

  /* Room or bed changed: set every piece again in the first good spot, keeping its size. */
  function reflow(s) {
    var keep = s.items.filter(function (i) { return i.kind !== 'nightstand'; }), ns = s.items.some(function (i) { return i.kind === 'nightstand'; });
    s.items = [];
    if (ns) add(s, 'nightstands');
    keep.forEach(function (it) {
      var kd = KINDS[it.kind] || KINDS.custom, w = Math.max(it.w, it.h) === it.w ? it.w : it.h, d = w === it.w ? it.h : it.w;
      if (it.kind !== 'custom') { w = kd.w; d = kd.d; }
      var p = freeSpot(s, w, d, it.kind === 'custom' ? null : place(it.kind, s));
      s.items.push({ id: it.id, kind: it.kind, name: it.name, x: p.x, y: p.y, w: p.w, h: p.h });
    });
  }

  function has(s, kind) { return s.items.some(function (i) { return i.kind === kind; }); }
  function remove(s, kind) { s.items = s.items.filter(function (i) { return i.kind !== kind; }); }

  function doorZone(s) {
    var d = s.door, w = d.w;
    if (d.wall === 'left') { var y = clampN(d.at * s.L - w / 2 - 6, 0, s.L - w - 6); return { x: 0, y: y, w: w, h: w, hinge: [0, y], wall: 'left' }; }
    if (d.wall === 'right') { var y2 = clampN(d.at * s.L - w / 2 - 6, 0, s.L - w - 6); return { x: s.W - w, y: y2, w: w, h: w, hinge: [s.W, y2], wall: 'right' }; }
    if (d.wall === 'bottom') { var x = clampN(d.at * s.W - w / 2 - 6, 0, s.W - w - 6); return { x: x, y: s.L - w, w: w, h: w, hinge: [x, s.L], wall: 'bottom' }; }
    var x2 = clampN(d.at * s.W - w / 2, 0, s.W - w); return { x: x2, y: 0, w: w, h: w, hinge: [x2, 0], wall: 'top' };
  }
  function clampN(v, a, b) { return Math.max(a, Math.min(b, v)); }

  function overlap1(a0, a1, b0, b1) { return Math.min(a1, b1) - Math.max(a0, b0); }
  function intersects(a, b) {
    return overlap1(a.x, a.x + a.w, b.x, b.x + b.w) > 0.5 && overlap1(a.y, a.y + a.h, b.y, b.y + b.h) > 0.5;
  }

  /* Gap between two rectangles that face each other (their sides overlap by 6 in or more). */
  function facing(a, b) {
    var ox = overlap1(a.x, a.x + a.w, b.x, b.x + b.w), oy = overlap1(a.y, a.y + a.h, b.y, b.y + b.h);
    if (ox >= 6) {
      var g = b.y >= a.y + a.h ? b.y - (a.y + a.h) : a.y >= b.y + b.h ? a.y - (b.y + b.h) : null;
      if (g !== null) { var mx = Math.max(a.x, b.x) + ox / 2; return { gap: g, x1: mx, x2: mx, y1: Math.min(a.y + a.h, b.y + b.h), y2: Math.max(a.y, b.y) }; }
    }
    if (oy >= 6) {
      var g2 = b.x >= a.x + a.w ? b.x - (a.x + a.w) : a.x >= b.x + b.w ? a.x - (b.x + b.w) : null;
      if (g2 !== null) { var my = Math.max(a.y, b.y) + oy / 2; return { gap: g2, y1: my, y2: my, x1: Math.min(a.x + a.w, b.x + b.w), x2: Math.max(a.x, b.x) }; }
    }
    return null;
  }

  function analyze(s) {
    var B = bedRect(s), out = { problems: [], gaps: [], bed: B };
    var all = [B].concat(s.items);
    var walls = [
      { id: 'wl', name: 'the wall', x: -1000, y: -1000, w: 1000, h: s.L + 2000, wall: true },
      { id: 'wr', name: 'the wall', x: s.W, y: -1000, w: 1000, h: s.L + 2000, wall: true },
      { id: 'wb', name: 'the wall', x: -1000, y: s.L, w: s.W + 2000, h: 1000, wall: true }
    ];
    var bad = out.bad = {};
    all.forEach(function (a) {
      if (a.x < -0.5 || a.y < -0.5 || a.x + a.w > s.W + 0.5 || a.y + a.h > s.L + 0.5)
        { out.problems.push({ level: 'no', text: a.name + ' sticks out of the room' }); bad[a.id] = 1; }
    });
    for (var i = 0; i < all.length; i++) for (var j = i + 1; j < all.length; j++) {
      if (intersects(all[i], all[j])) { out.problems.push({ level: 'no', text: all[i].name + ' and ' + all[j].name.toLowerCase() + ' overlap' }); bad[all[i].id] = bad[all[j].id] = 1; }
    }
    var dz = doorZone(s);
    out.warnings = [];
    all.forEach(function (a) { if (intersects(a, dz)) out.warnings.push(a); });

    /* Bed sides and foot: the space you walk in. Nightstands don't count: they sit by the pillows. */
    var others = s.items.filter(function (i) { return i.kind !== 'nightstand'; }).concat(walls);
    function nearest(side) {
      var best = null;
      others.forEach(function (o) {
        var f = facing(B, o); if (!f) return;
        var ok = side === 'left' ? o.x + o.w <= B.x + 0.5 && f.y1 === f.y2
          : side === 'right' ? o.x >= B.x + B.w - 0.5 && f.y1 === f.y2
          : o.y >= B.y + B.h - 0.5 && f.x1 === f.x2;
        if (ok && (!best || f.gap < best.gap)) { best = f; best.to = o; }
      });
      return best;
    }
    ['left', 'right', 'foot'].forEach(function (side) {
      var g = nearest(side); if (!g) return;
      var need = side === 'foot' ? FOOT : COMFY;
      g.level = g.gap < TIGHT ? 'no' : g.gap < need ? 'tight' : 'good';
      var to = g.to.wall ? 'wall' : g.to.name.toLowerCase();
      g.label = side === 'foot' ? 'from the foot of the bed to the ' + to : 'between the bed and the ' + to;
      g.bedSide = side;
      out.gaps.push(g);
    });
    /* Walkways between furniture pieces. */
    var pieces = s.items.filter(function (i) { return i.kind !== 'nightstand'; });
    for (var a = 0; a < pieces.length; a++) {
      for (var b = a + 1; b < pieces.length; b++) {
        var f = facing(pieces[a], pieces[b]);
        if (f && f.gap > 0.5 && f.gap < COMFY) {
          f.level = f.gap < TIGHT ? 'no' : 'tight';
          f.label = 'from the ' + pieces[a].name.toLowerCase() + ' to the ' + pieces[b].name.toLowerCase();
          out.gaps.push(f);
        }
      }
      pieces.concat([B]).forEach(function (o) { if (o !== pieces[a] && o.kind === 'bed') { /* covered above */ } });
    }
    var lv = out.problems.length ? 'no' : out.gaps.some(function (g) { return g.level === 'no'; }) ? 'no'
      : out.gaps.some(function (g) { return g.level === 'tight'; }) || out.warnings.length ? 'tight' : 'good';
    out.level = lv;
    return out;
  }

  function len(i, unit) { return unit === 'cm' ? Math.round(i * 2.54) + ' cm' : Math.round(i) + ' in'; }
  function feet(f, unit) {
    if (unit === 'cm') return (f * 0.3048).toFixed(2) + ' m';
    var t = Math.round(f * 12), a = Math.floor(t / 12), b = t % 12; return b ? a + ' ft ' + b + ' in' : a + ' ft';
  }
  function esc(t) { return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }

  /* ---------- drawing ---------- */
  function draw(s, unit, id, k) {
    id = id || 'pl'; k = k || 1;
    var S = 4.5, M = 46, W = s.W, L = s.L, A = analyze(s), B = A.bed;
    var X = function (v) { return +(M + v * S).toFixed(1); }, P = function (v) { return +(v * S).toFixed(1); };
    var vw = Math.round(2 * M + W * S), vh = Math.round(2 * M + L * S), o = [];
    o.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + vw + ' ' + vh + '" role="img" aria-label="' +
      esc('Top view of a ' + feet(W / 12, unit) + ' by ' + feet(L / 12, unit) + ' bedroom with a ' + B.name + ' bed and ' + s.items.length + ' pieces of furniture, drawn to scale') + '">');
    o.push('<defs><pattern id="' + id + 'oak" width="67.5" height="324" patternUnits="userSpaceOnUse"><rect width="67.5" height="324" fill="#D8B88E"/>' +
      '<rect width="22.5" height="324" fill="#DDBE95"/><rect x="22.5" width="22.5" height="324" fill="#D2B185"/><rect x="45" width="22.5" height="324" fill="#DABB90"/>' +
      '<path d="M22.5 0V324M45 0V324M67.5 0V324M0 99H22.5M22.5 225H45M45 40H67.5M45 275H67.5" stroke="#B9966C" stroke-width="1.4"/>' +
      '<path d="M6 14c2 27-2 54 0 81M16 135c2 31-2 58 0 85M32 54c-2 36 2 63 0 99M39 243c2 22-2 45 0 63M56 117c2 31-2 58 0 90" stroke="#C9A77C" stroke-width="1" fill="none"/></pattern>' +
      '<pattern id="' + id + 'rug" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="#4F6B5F"/><path d="M0 6h12" stroke="#567366" stroke-width="1.2"/></pattern>' +
      '<pattern id="' + id + 'quilt" width="54" height="54" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0H54M0 0V54" stroke="#B9A383" stroke-width="1.1" opacity=".55"/></pattern>' +
      '<pattern id="' + id + 'tuft" width="31.5" height="19" patternUnits="userSpaceOnUse"><circle cx="15.75" cy="9.5" r="2.4" fill="#2F4A43" opacity=".7"/></pattern>' +
      '<radialGradient id="' + id + 'lamp"><stop offset="0" stop-color="#FFE2A0" stop-opacity=".85"/><stop offset="1" stop-color="#FFE2A0" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + id + 'shade" cx=".42" cy=".38" r=".7"><stop offset="0" stop-color="#FFF8E6"/><stop offset=".55" stop-color="#F3E2BE"/><stop offset="1" stop-color="#D6BE8E"/></radialGradient>' +
      '<linearGradient id="' + id + 'duv" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#DCCBB0"/><stop offset=".1" stop-color="#E8DAC4"/><stop offset=".9" stop-color="#E8DAC4"/><stop offset="1" stop-color="#DCCBB0"/></linearGradient>' +
      '<linearGradient id="' + id + 'foldg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFCF6"/><stop offset=".7" stop-color="#F3ECDF"/><stop offset="1" stop-color="#E0D3BE"/></linearGradient>' +
      '<linearGradient id="' + id + 'sheet" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#EFE8DC"/><stop offset=".08" stop-color="#FBF7F0"/><stop offset=".5" stop-color="#FFFDF9"/><stop offset=".92" stop-color="#FBF7F0"/><stop offset="1" stop-color="#EFE8DC"/></linearGradient>' +
      '<linearGradient id="' + id + 'wood" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9C7A5A"/><stop offset="1" stop-color="#7A5B42"/></linearGradient>' +
      '<linearGradient id="' + id + 'hbu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#809C92"/><stop offset="1" stop-color="#5A766C"/></linearGradient>' +
      '<linearGradient id="' + id + 'oakl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E2CDAA"/><stop offset="1" stop-color="#CDB28A"/></linearGradient>' +
      '<radialGradient id="' + id + 'pil" cx=".5" cy=".42" r=".62"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".5" stop-color="#FAF5EC"/><stop offset=".85" stop-color="#EDE3D3"/><stop offset="1" stop-color="#DFD2BE"/></radialGradient>' +
      '<filter id="' + id + 'sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="6" stdDeviation="6" flood-color="#3B2A1A" flood-opacity=".3"/></filter>' +
      '<clipPath id="' + id + 'c"><rect x="' + M + '" y="' + M + '" width="' + P(W) + '" height="' + P(L) + '"/></clipPath></defs>');
    o.push('<rect width="' + vw + '" height="' + vh + '" fill="#F3EDE3"/>');
    o.push('<g clip-path="url(#' + id + 'c)"><rect x="' + M + '" y="' + M + '" width="' + P(W) + '" height="' + P(L) + '" fill="url(#' + id + 'oak)"/>');
    var rw = Math.min(W - 16, B.w + 30), rh = Math.min(L - B.h * 0.55 - 8, B.h * 0.65 + 10);
    if (rh > 20) o.push('<rect x="' + X((W - rw) / 2) + '" y="' + X(B.h * 0.55) + '" width="' + P(rw) + '" height="' + P(rh) + '" rx="6" fill="url(#' + id + 'rug)" filter="url(#' + id + 'sh)"/>' +
      '<rect x="' + X((W - rw) / 2 + 2.2) + '" y="' + X(B.h * 0.55 + 2.2) + '" width="' + P(rw - 4.4) + '" height="' + P(rh - 4.4) + '" rx="3" fill="none" stroke="#E6D9C2" stroke-width="2.4"/>' +
      '<rect x="' + X((W - rw) / 2 + 4.2) + '" y="' + X(B.h * 0.55 + 4.2) + '" width="' + P(rw - 8.4) + '" height="' + P(rh - 8.4) + '" rx="2" fill="none" stroke="#E6D9C2" stroke-width="1.1" opacity=".6"/>');
    s.items.forEach(function (it) { if (it.kind === 'nightstand') o.push('<circle cx="' + X(it.x + it.w / 2) + '" cy="' + X(it.y + it.h / 2) + '" r="' + P(22) + '" fill="url(#' + id + 'lamp)"/>'); });
    o.push('</g>');

    /* bed */
    o.push('<g data-piece="bed"><g filter="url(#' + id + 'sh)"><rect x="' + X(B.x) + '" y="' + X(B.y) + '" width="' + P(B.w) + '" height="' + P(B.h) + '" rx="8" fill="url(#' + id + 'wood)"/></g>');
    o.push('<g filter="url(#' + id + 'sh)"><rect x="' + X(B.x - 1) + '" y="' + X(0) + '" width="' + P(B.w + 2) + '" height="' + P(4.6) + '" rx="' + P(1.6) + '" fill="url(#' + id + 'hbu)"/></g>' +
      '<rect x="' + X(B.x - 1) + '" y="' + X(0) + '" width="' + P(B.w + 2) + '" height="' + P(4.6) + '" rx="' + P(1.6) + '" fill="url(#' + id + 'tuft)"/>');
    var mx = B.x + (B.w - B.mw) / 2, my = 4 + (B.h - 4 - B.ml) / 2, fold = my + 25;
    o.push('<rect x="' + X(mx) + '" y="' + X(my) + '" width="' + P(B.mw) + '" height="' + P(B.ml) + '" rx="9" fill="url(#' + id + 'sheet)" stroke="#D9CCB6"/>');
    o.push('<g filter="url(#' + id + 'sh)"><rect x="' + X(mx - 0.8) + '" y="' + X(fold) + '" width="' + P(B.mw + 1.6) + '" height="' + P(B.ml - 24.2) + '" rx="10" fill="url(#' + id + 'duv)"/></g>');
    o.push('<rect x="' + X(mx - 0.8) + '" y="' + X(fold) + '" width="' + P(B.mw + 1.6) + '" height="' + P(B.ml - 24.2) + '" rx="10" fill="url(#' + id + 'quilt)"/>');
    o.push('<rect x="' + X(mx - 0.8) + '" y="' + X(fold) + '" width="' + P(B.mw + 1.6) + '" height="' + P(6) + '" rx="8" fill="url(#' + id + 'foldg)"/>');
    o.push('<rect x="' + X(mx) + '" y="' + X(my + B.ml - 11) + '" width="' + P(B.mw) + '" height="' + P(9) + '" fill="#C2603A" opacity=".85"/>');
    var two = B.mw >= 50, pw = two ? (B.mw - 12) / 2 : B.mw - 8;
    o.push('<g filter="url(#' + id + 'sh)"><rect x="' + X(mx + 4) + '" y="' + X(my + 4) + '" width="' + P(pw) + '" height="' + P(14) + '" rx="' + P(5) + '" fill="url(#' + id + 'pil)"/>' +
      (two ? '<rect x="' + X(mx + 8 + pw) + '" y="' + X(my + 4) + '" width="' + P(pw) + '" height="' + P(14) + '" rx="' + P(5) + '" fill="url(#' + id + 'pil)"/>' : '') + '</g>');
    o.push('</g>');

    /* furniture */
    s.items.forEach(function (it) {
      var x = X(it.x), y = X(it.y), w = P(it.w), h = P(it.h), cx = X(it.x + it.w / 2), cy = X(it.y + it.h / 2);
      o.push('<g data-piece="' + esc(it.id) + '" style="cursor:grab">');
      if (it.kind === 'chair') {
        o.push('<g filter="url(#' + id + 'sh)"><rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + P(8) + '" fill="#6E8F84"/></g><rect x="' + (x + P(5)) + '" y="' + (y + P(5)) + '" width="' + (w - P(10)) + '" height="' + (h - P(10)) + '" rx="' + P(6) + '" fill="#7FA392"/>');
      } else if (it.kind === 'desk') {
        o.push('<g filter="url(#' + id + 'sh)"><rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="4" fill="url(#' + id + 'oakl)"/></g>');
        var lw = Math.min(w, h) * 0.45, lx = w >= h ? x + w * 0.18 - lw / 2 : cx - lw / 2, ly = w >= h ? cy - lw * 0.35 : y + h * 0.18 - lw * 0.35;
        o.push('<rect x="' + lx + '" y="' + ly + '" width="' + lw + '" height="' + lw * 0.7 + '" rx="2" fill="#3A3633"/>');
      } else if (it.kind === 'nightstand') {
        o.push('<g filter="url(#' + id + 'sh)"><rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="5" fill="url(#' + id + 'wood)"/></g><circle cx="' + cx + '" cy="' + cy + '" r="' + P(5) + '" fill="url(#' + id + 'shade)"/>');
      } else {
        var fill = it.kind === 'wardrobe' ? '#8A6447' : it.kind === 'bench' ? '#B4886A' : it.kind === 'custom' ? '#9EB2AA' : 'url(#' + id + 'wood)';
        o.push('<g filter="url(#' + id + 'sh)"><rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="4" fill="' + fill + '"/></g>');
        if (it.kind === 'dresser' || it.kind === 'wardrobe') {
          var horiz = it.w >= it.h, n = it.kind === 'wardrobe' ? 2 : 3;
          for (var q = 1; q < n; q++) o.push(horiz ? '<path d="M' + (x + w * q / n) + ' ' + (y + 2) + 'V' + (y + h - 2) + '" stroke="#6E4E34" stroke-width="1.5"/>'
            : '<path d="M' + (x + 2) + ' ' + (y + h * q / n) + 'H' + (x + w - 2) + '" stroke="#6E4E34" stroke-width="1.5"/>');
        }
      }
      if (A.bad[it.id]) o.push('<rect x="' + (x - 2) + '" y="' + (y - 2) + '" width="' + (w + 4) + '" height="' + (h + 4) + '" rx="5" fill="rgba(163,48,31,.12)" stroke="#A3301F" stroke-width="2.5" stroke-dasharray="6 4"/>');
      var big = Math.max(it.w, it.h), vert = it.h > it.w * 1.3;
      if (big >= 30) o.push('<text x="' + cx + '" y="' + (cy + 4) + '" text-anchor="middle" font-family="Hanken Grotesk, sans-serif" font-size="' + Math.min(12 * k, P(Math.min(it.w, it.h)) * 0.42) + '" font-weight="700" fill="' + (it.kind === 'desk' || it.kind === 'custom' ? '#4A3B2A' : '#F6F1E9') + '"' +
        (vert ? ' transform="rotate(-90 ' + cx + ' ' + cy + ')"' : '') + ' pointer-events="none">' + esc(it.name) + '</text>');
      o.push('</g>');
    });

    /* walls, window, door */
    o.push('<rect x="' + (M - 6) + '" y="' + (M - 6) + '" width="' + (P(W) + 12) + '" height="' + (P(L) + 12) + '" fill="none" stroke="#2A2622" stroke-width="12"/>');
    if (s.window !== false) o.push('<rect x="' + X(W * 0.62) + '" y="' + (M - 9) + '" width="' + P(Math.min(40, W * 0.3)) + '" height="10" fill="#DDEBF0" stroke="#2A2622" stroke-width="2"/>');
    var d = doorZone(s), dw = P(s.door.w), arc;
    if (d.wall === 'left') {
      o.push('<rect x="' + (M - 12) + '" y="' + X(d.y) + '" width="12" height="' + dw + '" fill="#F3EDE3"/>');
      arc = 'M' + X(0) + ' ' + X(d.y) + ' L' + X(d.w) + ' ' + X(d.y) + ' A' + dw + ' ' + dw + ' 0 0 1 ' + X(0) + ' ' + X(d.y + d.w);
    } else if (d.wall === 'right') {
      o.push('<rect x="' + X(W) + '" y="' + X(d.y) + '" width="12" height="' + dw + '" fill="#F3EDE3"/>');
      arc = 'M' + X(W) + ' ' + X(d.y) + ' L' + X(W - d.w) + ' ' + X(d.y) + ' A' + dw + ' ' + dw + ' 0 0 0 ' + X(W) + ' ' + X(d.y + d.w);
    } else if (d.wall === 'bottom') {
      o.push('<rect x="' + X(d.x) + '" y="' + X(L) + '" width="' + dw + '" height="12" fill="#F3EDE3"/>');
      arc = 'M' + X(d.x) + ' ' + X(L) + ' L' + X(d.x) + ' ' + X(L - d.w) + ' A' + dw + ' ' + dw + ' 0 0 1 ' + X(d.x + d.w) + ' ' + X(L);
    } else {
      o.push('<rect x="' + X(d.x) + '" y="' + (M - 12) + '" width="' + dw + '" height="12" fill="#F3EDE3"/>');
      arc = 'M' + X(d.x) + ' ' + X(0) + ' L' + X(d.x) + ' ' + X(d.w) + ' A' + dw + ' ' + dw + ' 0 0 0 ' + X(d.x + d.w) + ' ' + X(0);
    }
    var hit = A.warnings.length;
    o.push('<path d="' + arc + '" fill="' + (hit ? 'rgba(154,91,0,.14)' : 'rgba(42,38,34,.04)') + '" stroke="' + (hit ? '#9A5B00' : '#8C8276') + '" stroke-width="1.5" stroke-dasharray="4 4"/>');

    /* measurements */
    var C = { good: ['#1E4D46', '#FFFFFF'], tight: ['#9A5B00', '#FFF6E3'], no: ['#A3301F', '#FCEDE8'] };
    function pill(x, y, t, lv) {
      var c = C[lv], w = (t.length * 7.4 + 16) * k, h = 24 * k;
      o.push('<g pointer-events="none"><rect x="' + (x - w / 2) + '" y="' + (y - h / 2) + '" width="' + w + '" height="' + h + '" rx="' + h / 2 + '" fill="' + c[1] + '" stroke="' + c[0] + '" stroke-width="1.3"/>' +
        '<text x="' + x + '" y="' + (y + 4.5 * k) + '" text-anchor="middle" font-family="DM Mono, monospace" font-size="' + 12.5 * k + '" fill="' + c[0] + '">' + t + '</text></g>');
    }
    A.gaps.forEach(function (g) {
      var c = C[g.level][0];
      o.push('<path d="M' + X(g.x1) + ' ' + X(g.y1) + ' L' + X(g.x2) + ' ' + X(g.y2) + '" stroke="' + c + '" stroke-width="2" stroke-dasharray="' + (g.level === 'good' ? '2 5' : '0') + '" stroke-linecap="round" pointer-events="none"/>');
      pill(X((g.x1 + g.x2) / 2), X((g.y1 + g.y2) / 2), len(g.gap, unit), g.level);
    });
    o.push('<text x="' + X(W / 2) + '" y="' + (M - 20) + '" text-anchor="middle" font-family="DM Mono, monospace" font-size="' + 13 * k + '" fill="#6B6258">' + feet(W / 12, unit) + '</text>');
    o.push('<text x="' + (M - 22) + '" y="' + X(L / 2) + '" text-anchor="middle" font-family="DM Mono, monospace" font-size="' + 13 * k + '" fill="#6B6258" transform="rotate(-90 ' + (M - 22) + ' ' + X(L / 2) + ')">' + feet(L / 12, unit) + '</text>');
    o.push('</svg>');
    return o.join('');
  }

  function verdict(s, unit) {
    var A = analyze(s), tight = A.gaps.filter(function (g) { return g.level !== 'good'; }).sort(function (a, b) { return a.gap - b.gap; });
    var head, line;
    if (A.problems.length) { head = "Doesn't fit as placed"; line = A.problems[0].text + '. Drag it somewhere else, turn it, or remove a piece.'; }
    else if (A.level === 'no') { head = 'Too tight to walk'; line = 'Only ' + len(tight[0].gap, unit) + ' ' + tight[0].label + '. People need about ' + len(TIGHT, unit) + ' just to squeeze past, so remove a piece or try a smaller bed.'; }
    else if (A.warnings.length && !tight.length) { head = 'Fits, but the door hits the ' + A.warnings[0].name.toLowerCase(); line = 'The door swing reaches the ' + A.warnings[0].name.toLowerCase() + '. Move the door to another wall, hang it to swing out, or slide the piece.'; }
    else if (A.level === 'tight') { head = tight.length === 1 ? 'Everything fits, one tight spot' : 'Everything fits, ' + tight.length + ' tight spots'; line = len(tight[0].gap, unit) + ' ' + tight[0].label + ', where ' + len(tight[0].bedSide === 'foot' ? FOOT : COMFY, unit) + ' is comfortable.'; }
    else { head = 'Everything fits'; line = 'Every walkway has at least ' + len(COMFY, unit) + ' to walk through.'; }
    return { level: A.problems.length ? 'no' : A.level, head: head, line: line, gaps: A.gaps };
  }

  var api = { reflow: reflow, BEDS: BEDS, KINDS: KINDS, defaults: defaults, add: add, remove: remove, has: has, analyze: analyze, draw: draw, verdict: verdict, bedRect: bedRect };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  root.BedPlanner = api;

  /* ---------- browser ---------- */
  function Planner(el) {
    var cfg = JSON.parse(el.getAttribute('data-planner'));
    var s = defaults(cfg.W, cfg.L, cfg.bed);
    try {
      var q = new URLSearchParams(location.search).get('plan');
      if (q) { var loaded = JSON.parse(decodeURIComponent(escape(atob(q)))); if (loaded && loaded.W && loaded.items) s = loaded; }
    } catch (e) { /* bad link: keep the default room */ }
    var box = el.querySelector('.planner-drawing'), vh = el.querySelector('[data-pv-head]'), vl = el.querySelector('[data-pv-line]'),
      list = el.querySelector('[data-pv-list]'), card = el.querySelector('.planner-verdict');
    function unit() { var b = document.querySelector('[data-unit][aria-pressed="true"]'); return b ? b.getAttribute('data-unit') : 'in'; }
    function parse(t) { return window.BedDraw && window.BedDraw.parseFeet ? window.BedDraw.parseFeet(t) : parseFloat(t); }

    function render() {
      var u = unit();
      box.innerHTML = draw(s, u, 'pl', box.clientWidth && box.clientWidth < 560 ? Math.min(2.2, 560 / box.clientWidth * 1.05) : 1);
      var v = verdict(s, u);
      card.setAttribute('data-level', v.level);
      vh.textContent = v.head; vl.textContent = v.line;
      list.innerHTML = v.gaps.map(function (g) {
        var ok = g.level === 'good';
        return '<li data-level="' + g.level + '"><span>' + esc(g.label.charAt(0).toUpperCase() + g.label.slice(1) + (g.bedSide && g.bedSide !== 'foot' ? ' (' + g.bedSide + ')' : '')) + '</span><b>' + len(g.gap, u) + (ok ? ' ✓' : ' !') + '</b></li>';
      }).join('');
      el.querySelectorAll('[data-pbed]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-pbed') === s.bed ? 'true' : 'false'); });
      el.querySelectorAll('[data-pkind]').forEach(function (b) {
        var k = b.getAttribute('data-pkind'); b.setAttribute('aria-pressed', has(s, k === 'nightstands' ? 'nightstand' : k) ? 'true' : 'false');
      });
      el.querySelectorAll('[data-pdim]').forEach(function (i) { if (document.activeElement !== i) i.value = feet(s[i.getAttribute('data-pdim')] / 12, u); });
      var fr = el.querySelector('[data-pframe]'); if (fr) fr.value = s.frame;
      var dw = el.querySelector('[data-pdoor]'); if (dw) dw.value = s.door.wall;
    }

    function rebed() {
      var B = bedRect(s);
      s.items.forEach(function (it) {
        if (it.id === 'ns1') { it.x = B.x - it.w - 1; it.y = 0; }
        if (it.id === 'ns2') { it.x = B.x + B.w + 1; it.y = 0; }
      });
    }

    el.addEventListener('click', function (e) {
      var t = e.target.closest('button'); if (!t || !el.contains(t)) return;
      if (t.hasAttribute('data-pbed')) { s.bed = t.getAttribute('data-pbed'); reflow(s); }
      else if (t.hasAttribute('data-pkind')) {
        var k = t.getAttribute('data-pkind'), real = k === 'nightstands' ? 'nightstand' : k;
        if (has(s, real)) remove(s, real); else add(s, k);
      } else if (t.hasAttribute('data-padd')) {
        var n = el.querySelector('[data-cname]').value || 'Piece', w = parse(el.querySelector('[data-cw]').value) * 12, d = parse(el.querySelector('[data-cd]').value) * 12;
        if (w > 4 && d > 4) add(s, 'custom', { name: n.slice(0, 18), w: Math.round(w), d: Math.round(d) });
      } else if (t.hasAttribute('data-pshare')) {
        var url = 'https://bedsizer.com/room-planner/?plan=' + btoa(unescape(encodeURIComponent(JSON.stringify(s))));
        var lab = t.querySelector('span');
        try { navigator.clipboard.writeText(url).then(function () { lab.textContent = 'Link copied'; t.classList.add('is-done'); setTimeout(function () { lab.textContent = 'Copy a link to this room'; t.classList.remove('is-done'); }, 2500); }); } catch (err) { /* ignore */ }
        try { history.replaceState(null, '', location.pathname + url.slice(url.indexOf('?'))); } catch (err) { /* ignore */ }
        return;
      } else if (t.hasAttribute('data-preset-room')) { s = defaults(s.W, s.L, s.bed); }
      else return;
      render();
    });
    el.addEventListener('change', function (e) {
      var t = e.target;
      if (t.matches('[data-pdim]')) { var v = parse(t.value); if (v) { s[t.getAttribute('data-pdim')] = Math.round(Math.min(30, Math.max(6, v)) * 12); reflow(s); } t.blur(); }
      else if (t.matches('[data-pframe]')) { s.frame = t.value; reflow(s); }
      else if (t.matches('[data-pdoor]')) { s.door.wall = t.value; reflow(s); }
      else return;
      render();
    });
    el.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.matches('[data-pdim]')) e.target.blur(); });
    document.addEventListener('click', function (e) { if (e.target.closest('[data-unit]')) setTimeout(render, 0); });

    /* drag to move, tap to turn */
    var drag = null;
    function toRoom(ev) {
      var svg = box.querySelector('svg'), pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
      var p = pt.matrixTransform(svg.getScreenCTM().inverse()); return { x: (p.x - 46) / 4.5, y: (p.y - 46) / 4.5 };
    }
    box.addEventListener('pointerdown', function (ev) {
      var g = ev.target.closest('[data-piece]'); if (!g) return;
      var id = g.getAttribute('data-piece'); if (id === 'bed') return;
      var it = s.items.filter(function (i) { return i.id === id; })[0]; if (!it) return;
      var p = toRoom(ev); drag = { it: it, dx: p.x - it.x, dy: p.y - it.y, moved: false, x0: ev.clientX, y0: ev.clientY };
      box.setPointerCapture(ev.pointerId); ev.preventDefault();
    });
    var raf = 0;
    box.addEventListener('pointermove', function (ev) {
      if (!drag) return;
      if (Math.abs(ev.clientX - drag.x0) + Math.abs(ev.clientY - drag.y0) > 4) drag.moved = true;
      if (!drag.moved) return;
      var p = toRoom(ev), it = drag.it;
      it.x = Math.round(Math.max(0, Math.min(s.W - it.w, p.x - drag.dx)));
      it.y = Math.round(Math.max(0, Math.min(s.L - it.h, p.y - drag.dy)));
      if (!raf) raf = requestAnimationFrame(function () { raf = 0; render(); });
    });
    box.addEventListener('pointerup', function () {
      if (drag && !drag.moved) {
        var it = drag.it, cx = it.x + it.w / 2, cy = it.y + it.h / 2, w = it.w; it.w = it.h; it.h = w;
        it.x = Math.round(Math.max(0, Math.min(s.W - it.w, cx - it.w / 2))); it.y = Math.round(Math.max(0, Math.min(s.L - it.h, cy - it.h / 2)));
        render();
      }
      drag = null;
    });
    el.classList.add('is-live');
    render();
  }
  if (typeof document !== 'undefined') {
    var go = function () { document.querySelectorAll('[data-planner]').forEach(function (el) { new Planner(el); }); };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
  }
})(typeof window !== 'undefined' ? window : this);
