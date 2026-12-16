// Unified input: keyboard, mouse and touch (field drag + virtual joystick/buttons).
(function () {
  const PG = (window.PG = window.PG || {});

  const I = (PG.Input = {
    keys: new Set(),
    pressed: new Set(),
    released: new Set(),
    ptr: { down: false, x: 0, y: 0, sx: 0, sy: 0, t0: 0, moved: false, touch: false, id: null, justDown: false, justUp: false, upX: 0, upY: 0, rightDown: false, maxDist: 0 },
    joy: { active: false, dx: 0, dy: 0 },
    btn: { juke: false, dive: false, sprint: false },
    btnPressed: new Set(),
    taps: [],
    touchSeen: false,
    canvas: null,

    init(canvas) {
      I.canvas = canvas;
      window.addEventListener('keydown', (e) => {
        if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT' || e.target.tagName === 'TEXTAREA')) return;
        if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault();
        if (!I.keys.has(e.code)) I.pressed.add(e.code);
        I.keys.add(e.code);
        if (PG.Audio) PG.Audio.unlock();
      });
      window.addEventListener('keyup', (e) => { I.keys.delete(e.code); I.released.add(e.code); });
      window.addEventListener('blur', () => { I.keys.clear(); I.ptr.down = false; });
      const toLogical = (e) => {
        if (PG.App && PG.App.toLogical && PG.App.scale) return PG.App.toLogical(e.clientX, e.clientY);
        const r = canvas.getBoundingClientRect();
        return [(e.clientX - r.left) / r.width * PG.Render.W, (e.clientY - r.top) / r.height * PG.Render.H];
      };
      canvas.addEventListener('contextmenu', (e) => e.preventDefault());
      canvas.addEventListener('pointerdown', (e) => {
        if (PG.Audio) PG.Audio.unlock();
        if (e.pointerType === 'touch') I.touchSeen = true;
        if (I.ptr.down && e.pointerId !== I.ptr.id) return;
        const [x, y] = toLogical(e);
        if (e.button === 2) { I.ptr.rightDown = true; I.pressed.add('MouseRight'); return; }
        Object.assign(I.ptr, { down: true, x, y, sx: x, sy: y, t0: performance.now(), moved: false, touch: e.pointerType === 'touch', id: e.pointerId, justDown: true, maxDist: 0 });
        try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
        e.preventDefault();
      });
      canvas.addEventListener('pointermove', (e) => {
        if (!I.ptr.down || e.pointerId !== I.ptr.id) { const [x, y] = toLogical(e); if (!I.ptr.down) { I.ptr.x = x; I.ptr.y = y; } return; }
        const [x, y] = toLogical(e);
        I.ptr.x = x; I.ptr.y = y;
        const d = Math.hypot(x - I.ptr.sx, y - I.ptr.sy);
        I.ptr.maxDist = Math.max(I.ptr.maxDist, d);
        if (d > 4) I.ptr.moved = true;
      });
      const up = (e) => {
        if (e.button === 2) { I.ptr.rightDown = false; return; }
        if (!I.ptr.down || e.pointerId !== I.ptr.id) return;
        const [x, y] = toLogical(e);
        I.ptr.down = false; I.ptr.justUp = true; I.ptr.upX = x; I.ptr.upY = y;
        const dt = performance.now() - I.ptr.t0;
        if (I.ptr.maxDist < 6 && dt < 350) I.taps.push({ x, y });
      };
      canvas.addEventListener('pointerup', up);
      canvas.addEventListener('pointercancel', up);
      window.addEventListener('touchstart', () => { I.touchSeen = true; }, { passive: true });
    },

    down(...codes) { return codes.some((c) => I.keys.has(c)); },
    hit(...codes) { return codes.some((c) => I.pressed.has(c)); },
    tap() { return I.taps.shift() || null; },
    clearTaps() { I.taps.length = 0; },
    buttonHit(name) { return I.btnPressed.has(name); },

    // Movement vector from keys or the virtual joystick (-1..1).
    move() {
      let x = 0, y = 0;
      if (I.down('ArrowLeft', 'KeyA')) x -= 1;
      if (I.down('ArrowRight', 'KeyD')) x += 1;
      if (I.down('ArrowUp', 'KeyW')) y -= 1;
      if (I.down('ArrowDown', 'KeyS')) y += 1;
      if (I.joy.active) { x = I.joy.dx; y = I.joy.dy; }
      const m = Math.hypot(x, y);
      if (m > 1) { x /= m; y /= m; }
      return { x, y, any: m > 0.15 };
    },

    endFrame() {
      I.pressed.clear(); I.released.clear(); I.btnPressed.clear();
      I.ptr.justDown = false; I.ptr.justUp = false;
      if (I.taps.length > 4) I.taps.splice(0, I.taps.length - 4);
    },

    useTouch() {
      const s = PG.Store.settings.touch;
      return s === 'on' || (s === 'auto' && (I.touchSeen || ('ontouchstart' in window && navigator.maxTouchPoints > 0)));
    },

    // Builds the on-screen joystick and buttons inside `host` (UI layer, logical px).
    buildTouchControls(host) {
      const h = PG.U.h;
      const knob = h('div', { class: 'joy-knob' });
      const base = h('div', { class: 'joy-base' }, knob);
      const joyArea = h('div', { class: 'joy-area' }, base);
      let jid = null, cx = 0, cy = 0;
      const scale = () => (PG.App ? PG.App.scale : 1);
      joyArea.addEventListener('pointerdown', (e) => {
        e.stopPropagation(); e.preventDefault();
        jid = e.pointerId; I.touchSeen = true;
        const r = base.getBoundingClientRect();
        cx = r.left + r.width / 2; cy = r.top + r.height / 2;
        try { joyArea.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
        I.joy.active = true; move(e);
      });
      const move = (e) => {
        if (e.pointerId !== jid) return;
        const R = 18 * scale();
        let [dx, dy] = PG.App && PG.App.toLocalDelta ? PG.App.toLocalDelta(e.clientX - cx, e.clientY - cy) : [e.clientX - cx, e.clientY - cy];
        dx /= R; dy /= R;
        const m = Math.hypot(dx, dy);
        if (m > 1) { dx /= m; dy /= m; }
        I.joy.dx = dx; I.joy.dy = dy;
        knob.style.transform = 'translate(' + dx * 14 + 'px,' + dy * 14 + 'px)';
      };
      joyArea.addEventListener('pointermove', move);
      const end = (e) => {
        if (e.pointerId !== jid) return;
        jid = null; I.joy.active = false; I.joy.dx = 0; I.joy.dy = 0; knob.style.transform = '';
      };
      joyArea.addEventListener('pointerup', end);
      joyArea.addEventListener('pointercancel', end);
      const mkBtn = (name, label) => {
        const b = h('button', { class: 'tbtn tbtn-' + name }, label);
        b.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); I.btn[name] = true; I.btnPressed.add(name); I.touchSeen = true; if (PG.Audio) PG.Audio.unlock(); });
        const off = (e) => { e.stopPropagation(); I.btn[name] = false; };
        b.addEventListener('pointerup', off); b.addEventListener('pointercancel', off); b.addEventListener('pointerleave', off);
        return b;
      };
      const wrap = h('div', { class: 'touch-controls' }, joyArea,
        h('div', { class: 'tbtns' }, mkBtn('sprint', 'SPRINT'), mkBtn('juke', 'JUKE'), mkBtn('dive', 'DIVE')));
      host.appendChild(wrap);
      return wrap;
    },
  });
})();
