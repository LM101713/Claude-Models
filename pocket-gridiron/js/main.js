// App shell: scaling, the fixed-step game loop, saving and switching between
// menus and matches.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, R = PG.Render, I = PG.Input;
  const STEP = 1 / 60;

  const App = (PG.App = {
    scale: 2,
    canvas: null, ctx: null, ui: null,
    league: null, slot: 0,
    match: null,
    bg: 'title', // title | field
    t: 0,
    last: 0, acc: 0,

    init() {
      PG.Store.loadSettings();
      App.canvas = document.getElementById('game');
      App.ctx = App.canvas.getContext('2d');
      App.ctx.imageSmoothingEnabled = false;
      App.ui = document.getElementById('ui');
      I.init(App.canvas);
      window.addEventListener('resize', App.resize);
      window.addEventListener('orientationchange', () => setTimeout(App.resize, 200));
      App.resize();
      // Any first interaction unlocks audio (browsers require a gesture).
      const unlock = () => { PG.Audio.unlock(); if (!App.match) PG.Audio.music(true); };
      window.addEventListener('pointerdown', unlock, { once: true });
      window.addEventListener('keydown', unlock, { once: true });
      document.addEventListener('visibilitychange', () => {
        if (document.hidden && App.match && !App.match.paused && App.match.mode !== 'final') App.match.togglePause();
      });
      App.menuBackdrop(null);
      PG.UI.init();
      PG.UI.go('title');
      requestAnimationFrame(App.frame);
    },

    resize() {
      // Fit inside the safe area so a notch or home bar never covers the HUD.
      const cs = getComputedStyle(document.documentElement);
      const inset = (n) => parseFloat(cs.getPropertyValue(n)) || 0;
      let sl = inset('--sal'), sr = inset('--sar'), st = inset('--sat'), sb = inset('--sab');
      const vw = window.innerWidth, vh = window.innerHeight;
      // A phone held upright (or an app that will not rotate) gets the whole
      // game turned sideways to fill the screen: turn the phone to play.
      const touchDevice = navigator.maxTouchPoints > 0 || (window.matchMedia && matchMedia('(pointer: coarse)').matches);
      App.rot = touchDevice && vh > vw * 1.1;
      let aw = vw, ah = vh;
      const app = document.getElementById('app');
      if (App.rot) {
        aw = vh; ah = vw;
        [sl, sr, st, sb] = [st, sb, sr, sl];
        Object.assign(app.style, { right: 'auto', bottom: 'auto', width: aw + 'px', height: ah + 'px', transformOrigin: '0 0', transform: 'translate(' + vw + 'px,0) rotate(90deg)' });
      } else {
        Object.assign(app.style, { right: '', bottom: '', width: '', height: '', transformOrigin: '', transform: '' });
      }
      App.vw = vw;
      const w = Math.max(100, aw - sl - sr), h = Math.max(60, ah - st - sb);
      let s = Math.min(w / R.W, h / R.H);
      if (s >= 2) s = Math.floor(s * 4) / 4; // keep pixels even on big screens
      App.scale = s;
      const cw = Math.round(R.W * s), ch = Math.round(R.H * s);
      const left = Math.round(sl + (w - cw) / 2), top = Math.round(st + (h - ch) / 2);
      App.cLeft = left; App.cTop = top;
      Object.assign(App.canvas.style, { width: cw + 'px', height: ch + 'px', left: left + 'px', top: top + 'px' });
      Object.assign(App.ui.style, { left: left + 'px', top: top + 'px' });
      document.documentElement.style.setProperty('--s', s);
    },

    // Screen (client) point to logical 480x270 canvas pixels, honoring the sideways mode.
    toLogical(clientX, clientY) {
      const lx = App.rot ? clientY : clientX;
      const ly = App.rot ? App.vw - clientX : clientY;
      return [(lx - App.cLeft) / App.scale, (ly - App.cTop) / App.scale];
    },
    // A screen-space drag vector in the game's own axes.
    toLocalDelta(dx, dy) { return App.rot ? [dy, -dx] : [dx, dy]; },

    frame(now) {
      requestAnimationFrame(App.frame);
      if (!App.last) App.last = now;
      let dt = (now - App.last) / 1000;
      App.last = now;
      if (dt > 0.25) dt = 0.25;
      const speed = App.match ? PG.Store.settings.gameSpeed || 1 : 1;
      App.acc += dt * speed;
      let steps = 0;
      while (App.acc >= STEP && steps < 8) {
        App.update(STEP);
        I.endFrame();
        App.acc -= STEP;
        steps++;
      }
      if (steps >= 8) App.acc = 0;
      App.render();
    },

    update(dt) {
      App.t += dt;
      if (App.match) { App.match.update(dt); return; }
      if (PG.UI.update) PG.UI.update(dt);
    },

    render() {
      const ctx = App.ctx;
      ctx.imageSmoothingEnabled = false;
      if (App.match) { App.match.render(ctx); return; }
      // Menu backdrop: a slowly panning stadium.
      R.cam.x = 50 + Math.sin(App.t * 0.07) * 40;
      R.cam.shake = 0;
      R.drawWorld(ctx, App.t);
      if (PG.UI.drawCanvas) PG.UI.drawCanvas(ctx, App.t);
    },

    // Sets the stadium used behind the menus.
    menuBackdrop(league) {
      let a, b;
      if (league) {
        a = league.teams[league.userTid];
        const g = PG.League.userGame(league);
        b = g ? league.teams[g.h === league.userTid ? g.a : g.h] : league.teams[(league.userTid + 5) % league.teams.length];
      } else {
        const T = PG.Data.TEAMS;
        const mk = (d, i) => ({ id: i, city: d[0], name: d[1], abbr: d[2], c1: d[3], c2: d[4] });
        a = mk(T[3], 3); b = mk(T[20], 20);
      }
      const key = a.abbr + a.c1 + a.c2 + '|' + b.abbr;
      if (App.bgKey === key) return;
      App.bgKey = key;
      R.setTeams(a, b, a, b);
    },

    // ---------- league persistence ----------
    save(quiet) {
      if (!App.league) return false;
      const ok = PG.Store.saveLeague(App.slot, App.league);
      if (!ok) PG.UI.toast('SAVE FAILED: BROWSER STORAGE IS FULL', 'red');
      else if (!quiet) PG.UI.toast('GAME SAVED');
      return ok;
    },
    load(slot) {
      const lg = PG.Store.loadLeague(slot);
      if (!lg) return false;
      App.league = lg; App.slot = slot;
      App.menuBackdrop(lg);
      return true;
    },
    newLeague(slot, opts) {
      App.league = PG.League.create(opts);
      App.slot = slot;
      App.bgKey = null;
      App.menuBackdrop(App.league);
      App.save(true);
    },

    // ---------- matches ----------
    startMatch(game) {
      const league = App.league;
      I.clearTaps();
      PG.UI.clear();
      const m = new PG.Match(league, game, {
        onEnd: (res, g) => {
          App.match = null;
          App.bgKey = null;
          const summary = App.applyWeek(game, res);
          summary.played = true;
          PG.UI.go('postgame', summary);
          PG.Audio.music(true);
        },
      });
      App.match = m;
      App.ui.appendChild(m.root);
    },
    simUserGame(game) {
      const res = PG.Sim.simGame(App.league, game, { playoff: App.league.phase === 'playoffs' });
      return App.applyWeek(game, res);
    },
    // Applies the user's game, sims the rest of the week and saves.
    applyWeek(game, res) {
      const league = App.league;
      const label = PG.Season.weekLabel(league);
      const phase = league.phase;
      const round = league.po ? league.po.round : null;
      const weekGames = phase === 'regular' ? league.schedule[league.week] : league.po.games.filter((g) => g.round === round);
      if (game) PG.Season.applyResult(league, game, res);
      PG.Season.finishWeek(league);
      const champion = phase === 'playoffs' && round === 3 && league.history[0] && league.history[0].champ === league.userTid && league.history[0].year === league.year;
      App.bgKey = null;
      App.menuBackdrop(league);
      App.save(true);
      return { game, res, label, weekGames, champion, phase };
    },
  });

  window.addEventListener('load', () => {
    // When hosted as a claude.ai artifact, a new version reloads the page; with
    // browser storage blocked, hand the in-memory saves across that reload.
    const hot = window.claude && window.claude.hot;
    const start = (data) => {
      if (data && data.pg && !PG.Store.persistent) PG.Store.restoreMem(data.pg);
      App.init();
      if (hot && hot.snapshot) hot.snapshot(() => (PG.Store.persistent ? {} : { pg: PG.Store.dumpMem() }));
    };
    if (hot && hot.ready) hot.ready(start); else start(hot && hot.data ? hot.data : {});
  });
})();
