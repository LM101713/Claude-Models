// Small helpers shared across the game.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = (PG.U = {});

  U.clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  U.lerp = (a, b, t) => a + (b - a) * t;
  U.rnd = (a = 0, b = 1) => a + Math.random() * (b - a);
  U.irnd = (a, b) => Math.floor(a + Math.random() * (b - a + 1));
  U.pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
  U.chance = (p) => Math.random() < p;
  U.sign = (v) => (v < 0 ? -1 : 1);
  U.gauss = () => {
    let u = 0, v = 0;
    while (!u) u = Math.random();
    while (!v) v = Math.random();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  };
  U.dist = (ax, ay, bx, by) => Math.hypot(ax - bx, ay - by);
  U.shuffle = (arr) => {
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  };
  U.weighted = (items, wf) => {
    let total = 0;
    const ws = items.map((it) => { const w = Math.max(0, wf(it)); total += w; return w; });
    if (total <= 0) return items[Math.floor(Math.random() * items.length)];
    let r = Math.random() * total;
    for (let i = 0; i < items.length; i++) { r -= ws[i]; if (r <= 0) return items[i]; }
    return items[items.length - 1];
  };
  U.sum = (arr, f = (x) => x) => arr.reduce((s, x) => s + f(x), 0);
  U.avg = (arr, f = (x) => x) => (arr.length ? U.sum(arr, f) / arr.length : 0);
  U.money = (m) => '$' + (Math.round(m * 100) / 100).toFixed(m >= 10 ? 1 : 2) + 'M';
  U.ordinal = (n) => n + (n % 100 >= 11 && n % 100 <= 13 ? 'TH' : ['TH', 'ST', 'ND', 'RD'][n % 10] || 'TH');
  U.clockStr = (s) => {
    s = Math.max(0, Math.ceil(s));
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
  };
  // Only plain printable ASCII in names: keeps saves compact and the pixel font complete.
  U.sanitize = (str, max = 16) => String(str || '').replace(/[^A-Za-z0-9 .'&-]/g, '').replace(/\s+/g, ' ').trim().slice(0, max);
  U.deepClone = (o) => JSON.parse(JSON.stringify(o));

  U.hexToRgb = (hex) => {
    const n = parseInt(hex.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  };
  U.rgbToHex = (r, g, b) => '#' + [r, g, b].map((v) => U.clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0')).join('');
  U.shade = (hex, amt) => {
    const [r, g, b] = U.hexToRgb(hex);
    if (amt < 0) return U.rgbToHex(r * (1 + amt), g * (1 + amt), b * (1 + amt));
    return U.rgbToHex(r + (255 - r) * amt, g + (255 - g) * amt, b + (255 - b) * amt);
  };
  U.colorDist = (a, b) => {
    const A = U.hexToRgb(a), B = U.hexToRgb(b);
    return Math.hypot(A[0] - B[0], A[1] - B[1], A[2] - B[2]);
  };
  U.luma = (hex) => { const [r, g, b] = U.hexToRgb(hex); return 0.299 * r + 0.587 * g + 0.114 * b; };

  // Minimal DOM builder: h('div', {class:'x', onclick: fn}, child, 'text', [more])
  U.h = function h(tag, props, ...children) {
    const el = document.createElement(tag);
    if (props) {
      for (const k in props) {
        const v = props[k];
        if (v === undefined || v === null || v === false) continue;
        if (k === 'class') el.className = v;
        else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
        else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
        else if (k === 'html') el.innerHTML = v;
        else el.setAttribute(k, v === true ? '' : v);
      }
    }
    const add = (c) => {
      if (c === null || c === undefined || c === false) return;
      if (Array.isArray(c)) c.forEach(add);
      else if (c instanceof Node) el.appendChild(c);
      else el.appendChild(document.createTextNode(String(c)));
    };
    children.forEach(add);
    return el;
  };
})();
