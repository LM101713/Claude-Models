// Menu framework: screen router, shared widgets (top bar, modals, toasts,
// player cards) and small formatting helpers.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, h = U.h;

  const UI = (PG.UI = {
    screens: {},
    cur: null,
    el: null,
    root: null,

    init() {
      UI.root = PG.App.ui;
      window.addEventListener('keydown', (e) => {
        if (PG.App.match) return;
        if (e.target && e.target.tagName === 'INPUT') return;
        if (e.code === 'Escape') {
          const m = UI.root.querySelector('.modal-wrap');
          if (m) { m.remove(); return; }
          if (UI.cur && UI.cur.back) { PG.Audio.play('back'); UI.cur.back(); }
        }
      });
    },

    register(name, fn) { UI.screens[name] = fn; },

    // Shows a screen. The screen function returns an element and may set
    // `UI.cur.back` (Escape handler) and `UI.cur.draw` (canvas overlay).
    go(name, arg, keepScroll) {
      const scrolls = keepScroll && UI.el ? [...UI.el.querySelectorAll('.scroll')].map((s) => s.scrollTop) : null;
      UI.clear();
      UI.cur = { name, arg };
      const el = UI.screens[name](arg);
      UI.el = el;
      UI.root.appendChild(el);
      if (scrolls) [...el.querySelectorAll('.scroll')].forEach((s, i) => { if (scrolls[i] != null) s.scrollTop = scrolls[i]; });
      PG.Input.clearTaps();
    },
    refresh() { if (UI.cur) UI.go(UI.cur.name, UI.cur.arg, true); },
    clear() {
      if (UI.el) UI.el.remove();
      UI.el = null;
      UI.root.querySelectorAll('.modal-wrap, .toast').forEach((m) => m.remove());
    },

    update(dt) { if (UI.cur && UI.cur.update) UI.cur.update(dt); },
    drawCanvas(ctx, t) { if (UI.cur && UI.cur.draw) UI.cur.draw(ctx, t); },

    // ---------- widgets ----------
    btn(label, fn, cls = '', opts = {}) {
      return h('button', Object.assign({
        class: cls, title: opts.title,
        onclick: (e) => { e.stopPropagation(); PG.Audio.unlock(); PG.Audio.play(opts.sound || 'select'); fn(e); },
      }, opts.disabled ? { disabled: true } : {}), label);
    },

    chip(t, text) {
      const light = U.luma(t.c1) > 150;
      return h('span', { class: 'chip' + (light ? ' light' : ''), style: { '--tc1': t.c1, '--tc2': t.c2, background: t.c1, borderBottomColor: t.c2 } }, text || t.abbr);
    },

    stars(n, max = 5) {
      const s = h('span', { class: 'stars' });
      for (let i = 0; i < max; i++) s.appendChild(h('span', { class: i < n ? '' : 'off' }, '\u2605'));
      return s;
    },

    bar(v) {
      const cls = v < 50 ? 'lo' : v < 75 ? 'mid' : '';
      return h('span', { class: 'bar ' + cls }, h('i', { style: { width: Math.round(U.clamp(v, 0, 100)) + '%' } }));
    },

    ovrCls(v) { return v >= 80 ? 'green' : v >= 68 ? 'gold' : v >= 56 ? '' : 'red'; },
    money(v) { return '$' + (Math.round(v * 100) / 100).toFixed(2) + 'M'; },

    toast(msg, cls = '') {
      UI.root.querySelectorAll('.toast').forEach((x) => x.remove());
      const el = h('div', { class: 'toast ' + cls }, msg);
      UI.root.appendChild(el);
      setTimeout(() => el.remove(), 2200);
    },

    // A modal dialog. buttons: [[label, fn, cls]]; fn returning false keeps it open.
    modal(title, content, buttons = [['OK', null]]) {
      const wrap = h('div', { class: 'modal-wrap', onclick: (e) => { if (e.target === wrap) close(); } });
      const close = () => wrap.remove();
      const box = h('div', { class: 'modal' },
        title ? h('h2', null, title) : null,
        h('div', { class: 'scroll', style: { maxHeight: '200px' } }, content),
        h('div', { class: 'row', style: { justifyContent: 'flex-end', marginTop: '2px' } },
          buttons.map(([label, fn, cls]) => UI.btn(label, () => { if (!fn || fn() !== false) close(); }, cls || ''))));
      wrap.appendChild(box);
      UI.root.appendChild(wrap);
      return close;
    },
    confirm(text, onYes, yesLabel = 'YES') {
      return UI.modal('CONFIRM', h('div', null, text), [['CANCEL', null], [yesLabel, onYes, 'btn-go']]);
    },
    alert(title, text) { return UI.modal(title, h('div', null, text), [['OK', null, 'btn-go']]); },

    // Standard header: back button, title, team chip and record.
    topbar(title, opts = {}) {
      const lg = PG.App.league;
      const kids = [];
      if (opts.back !== false) kids.push(UI.btn('\u25c0 ' + (opts.backLabel || 'BACK'), opts.onBack || (() => UI.go('hq')), '', { sound: 'back' }));
      kids.push(h('span', { class: 'title grow ellip' }, title));
      if (lg && opts.team !== false) {
        const t = PG.League.user(lg);
        kids.push(h('span', { class: 'dim' }, PG.Season.weekLabel(lg) + ' ' + lg.year));
        kids.push(UI.chip(t));
        kids.push(h('span', null, PG.League.recStr(t.rec)));
        kids.push(h('span', { class: 'dim' }, 'CAP ' + UI.money(PG.League.capSpace(lg, t))));
      }
      if (opts.right) kids.push(...[].concat(opts.right));
      return h('div', { class: 'topbar' }, kids);
    },

    tabs(list, active, onPick) {
      return h('div', { class: 'tabs' }, list.map(([key, label]) => UI.btn(label, () => onPick(key), key === active ? 'on' : '', { sound: 'blip' })));
    },

    screen(...kids) { return h('div', { class: 'screen' }, kids); },

    // Player portrait (sprite) as a small canvas.
    portrait(p, team, pose = 'stand') {
      const c = document.createElement('canvas');
      c.width = 22; c.height = 24;
      const ctx = c.getContext('2d');
      const kit = PG.Sprites.kit(team || { c1: '#6a6f99', c2: '#f4f0e6' }, false, null);
      PG.Sprites.draw(ctx, kit, p.skin || 0, pose, 0, 1, PG.Sprites.OX, PG.Sprites.OY);
      return c;
    },

    contractStr(p) {
      if (p.tid === -2) return 'DRAFT PROSPECT';
      return UI.money(p.sal) + ' \u2022 ' + p.yrs + (p.yrs === 1 ? ' YR' : ' YRS');
    },

    statLine(p, st) {
      const s = st || p.st;
      const parts = [];
      if (s.pa) parts.push(s.pc + '/' + s.pa + ' ' + s.py + ' YDS ' + (s.ptd || 0) + ' TD ' + (s.pint || 0) + ' INT');
      if (s.ra) parts.push(s.ra + ' RUSH ' + (s.ry || 0) + ' YDS ' + (s.rtd || 0) + ' TD');
      if (s.rec) parts.push(s.rec + ' REC ' + (s.recy || 0) + ' YDS ' + (s.rectd || 0) + ' TD');
      if (s.tkl || s.sk || s.int) parts.push((s.tkl || 0) + ' TKL ' + (s.sk || 0) + ' SK ' + (s.int || 0) + ' INT');
      if (s.fga || s.xpa) parts.push((s.fgm || 0) + '/' + (s.fga || 0) + ' FG ' + (s.xpm || 0) + '/' + (s.xpa || 0) + ' XP');
      if (s.pnt) parts.push(s.pnt + ' PUNTS ' + Math.round((s.pnty || 0) / s.pnt) + ' AVG');
      if (s.kry) parts.push((s.kry || 0) + ' KR YDS' + (s.krtd ? ' ' + s.krtd + ' TD' : ''));
      return parts.length ? parts.join(' | ') : 'NO STATS';
    },

    // Player detail modal. actions: [[label, fn, cls]]
    playerCard(p, actions = [], opts = {}) {
      const lg = PG.App.league;
      const P = PG.Players;
      const team = lg && lg.teams[p.tid];
      const port = UI.portrait(p, team);
      const scout = p.tid === -2 ? PG.Season.scouted(lg, p) : null;
      const attrs = h('div', { class: 'attrs' }, P.ATTRS.filter((k) => P.WEIGHTS[p.pos][k] || ['spd', 'awr'].includes(k)).map((k) =>
        h('div', { class: 'a' }, h('span', { class: 'dim' }, P.ATTR_NAMES[k]), h('span', { class: scout ? 'dim' : UI.ovrCls(p.r[k]) }, scout ? '??' : String(p.r[k])))));
      const info = h('div', { class: 'col grow' },
        h('div', { class: 'row' }, h('span', { class: 'gold big' }, P.name(p)), team ? UI.chip(team) : h('span', { class: 'dim' }, p.tid === -1 ? 'FREE AGENT' : p.col || '')),
        h('div', null, '#' + (p.num || '--') + ' ' + P.POS_NAMES[p.pos] + ' \u2022 AGE ' + p.age + ' \u2022 ' + (p.exp ? p.exp + ' YRS EXP' : 'ROOKIE')),
        scout
          ? h('div', null, 'SCOUTED OVR ', h('span', { class: 'gold' }, scout.lo + '-' + scout.hi), '  POTENTIAL ', h('span', { class: 'gold' }, scout.pot))
          : h('div', { class: 'row' }, 'OVR ', h('span', { class: UI.ovrCls(p.ovr) }, String(p.ovr)), UI.stars(P.stars(p.ovr)), h('span', { class: 'dim' }, ' POT ' + P.stars(p.pot) + '\u2605')),
        scout ? null : h('div', { class: 'row' }, 'CONDITION ', UI.bar(p.cond), ' MORALE ', UI.bar(p.mor)),
        p.inj > 0 ? h('div', { class: 'red' }, 'INJURED: ' + (p.injType || 'INJURY') + ' (' + p.inj + ' WK' + (p.inj > 1 ? 'S' : '') + ')') : null,
        h('div', null, 'CONTRACT ', h('span', { class: 'gold' }, scout ? '-' : UI.contractStr(p))),
        p.draft ? h('div', { class: 'dim' }, 'DRAFTED ' + p.draft.y + ' R' + p.draft.r + ' #' + p.draft.p + ' BY ' + p.draft.t) : null);
      const body = h('div', { class: 'col' },
        h('div', { class: 'pcard' }, port, info),
        h('div', { class: 'sp' }), attrs, h('div', { class: 'sp' }),
        scout ? h('div', { class: 'dim' }, 'COLLEGE: ' + (p.col || '-')) : h('div', null, h('span', { class: 'dim' }, 'SEASON: '), UI.statLine(p, p.st)),
        scout ? null : h('div', null, h('span', { class: 'dim' }, 'CAREER: '), UI.statLine(p, p.car)),
        opts.note ? h('div', { class: 'gold' }, opts.note) : null);
      return UI.modal(null, body, [...actions, ['CLOSE', null]]);
    },

    controlsHelp() {
      const rows = [
        ['SNAP', 'CLICK / TAP THE FIELD, SPACE OR ENTER'],
        ['PASS', 'TAP OR CLICK A RECEIVER TO THROW HIM A LEADING PASS. TO PLACE IT YOURSELF, DRAG BACK AND RELEASE (SLINGSHOT): THE DOTTED ARC SHOWS WHERE IT LANDS. KEYS 1-5 THROW TO THE NUMBERED RECEIVERS'],
        ['RUN', 'ARROWS / WASD OR THE JOYSTICK. SHIFT OR SPRINT BUTTON TO SPRINT'],
        ['JUKE', 'SPACE / J, TAP THE FIELD OR JUKE BUTTON'],
        ['DIVE', 'F / E / X, RIGHT CLICK OR DIVE BUTTON'],
        ['SCRAMBLE', 'MOVE THE QB PAST THE LINE TO RUN IT'],
        ['PLAYS', 'R TOGGLES PASS / RUN, N SHOWS A NEW PLAY'],
        ['FIELD GOAL', 'G IN RANGE. DRAG BACK & RELEASE, OR HOLD SPACE AND RELEASE (UP/DOWN TO AIM)'],
        ['PUNT', 'U ON 4TH DOWN'],
        ['TIMEOUT', 'T WHILE THE CLOCK IS RUNNING'],
        ['KICK RETURN', 'RUN IT BACK OR PRESS K / KNEEL IN THE END ZONE'],
        ['DEFENSE', 'OPPONENT DRIVES PLAY OUT AUTOMATICALLY. TAP TO FAST FORWARD'],
        ['PAUSE', 'ESC OR P'],
      ];
      return UI.modal('HOW TO PLAY', h('table', { class: 'tbl' }, rows.map(([k, v]) => h('tr', null, h('td', { class: 'gold', style: { verticalAlign: 'top' } }, k), h('td', { style: { whiteSpace: 'normal' } }, v)))), [['GOT IT', null, 'btn-go']]);
    },

    settingsBody(onChange) {
      const s = PG.Store.settings;
      const save = () => { PG.Store.saveSettings(); PG.Audio.applyVolume(); if (onChange) onChange(); };
      const toggle = (label, key, vals, names) => {
        const i = vals.indexOf(s[key]);
        return h('tr', null, h('td', { class: 'dim' }, label), h('td', null, UI.btn(names[i < 0 ? 0 : i], () => { s[key] = vals[(i + 1) % vals.length]; save(); if (key === 'music') PG.Audio.music(s.music); UI.refreshSettings && UI.refreshSettings(); }, 'btn-wide')));
      };
      const vol = h('input', { type: 'range', min: 0, max: 100, value: Math.round(s.volume * 100), oninput: (e) => { s.volume = e.target.value / 100; save(); } });
      return h('table', { class: 'tbl' },
        toggle('SOUND EFFECTS', 'sound', [true, false], ['ON', 'OFF']),
        toggle('MUSIC', 'music', [true, false], ['ON', 'OFF']),
        h('tr', null, h('td', { class: 'dim' }, 'VOLUME'), h('td', null, vol)),
        toggle('PASS AIMING', 'aimMode', ['pull', 'point'], ['DRAG BACK (SLINGSHOT)', 'POINT AT TARGET']),
        toggle('SHOW ROUTES', 'showRoutes', [true, false], ['SHOWN BEFORE SNAP', 'HIDDEN']),
        toggle('TOUCH CONTROLS', 'touch', ['auto', 'on', 'off'], ['AUTO', 'ALWAYS ON', 'OFF']),
        toggle('GAME SPEED', 'gameSpeed', [1, 1.25, 0.85], ['NORMAL', 'FAST', 'SLOW']));
    },
  });
})();
