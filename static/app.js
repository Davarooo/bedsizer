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
    document.querySelectorAll('[data-unit]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-unit') === unit ? 'true' : 'false');
    });
    tools.forEach(function (t) { t.render(); });
  }

  function Tool(root) {
    var cfg = JSON.parse(root.getAttribute('data-tool'));
    var s = {
      bed: cfg.bed, ghost: cfg.ghost || 'none', w: cfg.roomW, l: cfg.roomL,
      nightstands: cfg.nightstands !== false, person: cfg.person !== false
    };
    var drawing = root.querySelector('.tool-drawing');
    var verdict = root.querySelector('.tool-verdict');
    var line = root.querySelector('.tool-line');
    var id = root.id || 'tool';

    function clamp(v) { return Math.min(20, Math.max(6, Math.round(v * 2) / 2)); }

    this.render = function () {
      var B = byId[s.bed], G = s.ghost !== 'none' ? byId[s.ghost] : null;
      drawing.innerHTML = D.room({ id: id, roomW: s.w, roomL: s.l, bed: B, ghost: G,
        nightstands: s.nightstands, person: s.person, unit: unit });
      var f = D.fit(B, s.w, s.l);
      verdict.textContent = D.VERDICT[f.level];
      verdict.setAttribute('data-level', f.level);
      var art = /^[AEIOU]/i.test(B.name) ? 'An ' : 'A ';
      var msg = f.level === 'no' ? art + B.name + ' is bigger than this room.'
        : art + B.name + ' leaves ' + D.len(f.side, unit) + ' on each side and ' + D.len(f.foot, unit) + ' at the foot.';
      if (s.nightstands && f.level !== 'no' && f.side < 22) msg += ' No room for nightstands.';
      line.textContent = msg;
      root.querySelectorAll('[data-bed]').forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-bed') === s.bed ? 'true' : 'false');
      });
      root.querySelectorAll('[data-value="w"]').forEach(function (e) { e.textContent = D.feet(s.w, unit); });
      root.querySelectorAll('[data-value="l"]').forEach(function (e) { e.textContent = D.feet(s.l, unit); });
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
      } else return;
      self.render();
    });
    root.addEventListener('change', function (e) {
      if (e.target.matches('select[data-ghost]')) { s.ghost = e.target.value; self.render(); }
    });
    root.classList.add('is-live');
    this.state = s;
  }

  var tools = [];
  document.querySelectorAll('[data-tool]').forEach(function (el) { tools.push(new Tool(el)); });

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

  applyUnits();
})();
