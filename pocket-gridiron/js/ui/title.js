// Title screen, save slots, new-game setup (team pick and customization) and settings.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, h = U.h, UI = PG.UI, F = PG.Font, R = PG.Render;

  // ---------- title ----------
  UI.register('title', () => {
    PG.App.menuBackdrop(null);
    const last = PG.Store.lastSlot();
    const meta = PG.Store.slotMeta();
    const anySave = Object.keys(meta).length > 0;
    UI.cur.draw = (ctx, t) => {
      ctx.fillStyle = 'rgba(8,10,24,0.55)';
      ctx.fillRect(0, 0, R.W, R.H);
      const bob = Math.round(Math.sin(t * 2) * 2);
      F.outline(ctx, 'POCKET', R.W / 2, 22 + bob, '#f4f0e6', '#0b0d1c', 5, 'center');
      F.outline(ctx, 'GRIDIRON', R.W / 2, 62 + bob, '#ffd23f', '#0b0d1c', 6, 'center');
      // A spinning ball arcing across the logo.
      const k = (t * 0.45) % 1;
      const bx = 60 + k * 360, by = 112 - Math.sin(k * Math.PI) * 18;
      ctx.save();
      ctx.translate(bx, by);
      ctx.rotate(t * 6);
      ctx.fillStyle = '#0b0d1c'; ctx.fillRect(-5, -3, 10, 6); ctx.fillRect(-4, -4, 8, 8);
      ctx.fillStyle = '#8a4b26'; ctx.fillRect(-4, -2, 8, 4); ctx.fillRect(-3, -3, 6, 6);
      ctx.fillStyle = '#f4f0e6'; ctx.fillRect(-2, -1, 4, 1); ctx.fillRect(-1, -2, 1, 3); ctx.fillRect(1, -2, 1, 3);
      ctx.restore();
      F.draw(ctx, 'AN ORIGINAL RETRO FOOTBALL GAME', R.W / 2, 118, '#9aa3d8', 1, 'center');
    };
    const menu = h('div', { class: 'title-menu' },
      last != null ? UI.btn('CONTINUE \u25b6 ' + meta[last].abbr + ' ' + meta[last].year, () => { if (PG.App.load(last)) UI.go('hq'); else UI.alert('ERROR', 'THAT SAVE COULD NOT BE LOADED.'); }, 'btn-go') : null,
      UI.btn('NEW GAME', () => UI.go('slots', 'new'), last == null ? 'btn-go' : ''),
      anySave ? UI.btn('LOAD GAME', () => UI.go('slots', 'load')) : null,
      UI.btn('SETTINGS', () => UI.go('settings', 'title')),
      UI.btn('HOW TO PLAY', () => UI.controlsHelp()));
    return h('div', { class: 'screen clear' }, menu, h('div', { class: 'title-foot' + (PG.Store.persistent ? '' : ' red') },
      PG.Store.persistent ? 'SAVES ARE STORED IN THIS BROWSER \u2022 V1.1' : 'THIS BROWSER BLOCKS SAVING: PROGRESS LASTS UNTIL YOU CLOSE THE PAGE'));
  });

  // ---------- save slots ----------
  UI.register('slots', (mode) => {
    UI.cur.back = () => UI.go('title');
    const meta = PG.Store.slotMeta();
    const rows = [];
    for (let s = 0; s < PG.Store.SLOTS; s++) {
      const m = meta[s];
      const info = m
        ? h('div', { class: 'col grow' },
          h('div', { class: 'row' }, UI.chip({ c1: m.c1, c2: m.c2 }, m.abbr), h('span', { class: 'gold' }, m.team)),
          h('div', { class: 'dim' }, m.year + ' \u2022 ' + (m.phase === 'regular' ? 'WEEK ' + (m.week + 1) : m.phase.toUpperCase()) + ' \u2022 ' + m.rec + ' \u2022 ' + m.titles + ' TITLE' + (m.titles === 1 ? '' : 'S')),
          h('div', { class: 'dim' }, 'SAVED ' + new Date(m.savedAt).toLocaleString().toUpperCase()))
        : h('div', { class: 'grow dim' }, 'EMPTY SLOT');
      const pick = () => {
        if (mode === 'load') {
          if (!m) return;
          if (PG.App.load(s)) UI.go('hq'); else UI.alert('ERROR', 'THAT SAVE COULD NOT BE LOADED.');
        } else if (m) UI.confirm('OVERWRITE THE SAVE IN SLOT ' + (s + 1) + '?', () => UI.go('newgame', { slot: s }), 'OVERWRITE');
        else UI.go('newgame', { slot: s });
      };
      rows.push(h('div', { class: 'panel row', style: { gap: '6px' } },
        h('span', { class: 'big gold' }, String(s + 1)), info,
        UI.btn(mode === 'load' ? 'LOAD' : 'START HERE', pick, 'btn-go', { disabled: mode === 'load' && !m }),
        m ? UI.btn('DELETE', () => UI.confirm('DELETE THE SAVE IN SLOT ' + (s + 1) + '? THIS CANNOT BE UNDONE.', () => { PG.Store.deleteSlot(s); UI.refresh(); }, 'DELETE'), 'btn-warn') : null));
    }
    return UI.screen(
      UI.topbar(mode === 'load' ? 'LOAD GAME' : 'NEW GAME: CHOOSE A SAVE SLOT', { team: false, onBack: () => UI.go('title') }),
      h('div', { class: 'body col', style: { justifyContent: 'center', padding: '10px 40px' } }, rows));
  });

  // ---------- new game ----------
  UI.register('newgame', (arg) => {
    const D = PG.Data;
    const st = UI.newState || (UI.newState = {
      team: 0, coach: (U.pick(PG.Data.COACH_FIRST) + ' ' + U.pick(PG.Data.LAST)).toUpperCase(), difficulty: 'normal', qLen: 300, customize: false,
      city: '', name: '', abbr: '', c1: null, c2: null,
    });
    UI.cur.back = () => { UI.newState = null; UI.go('slots', 'new'); };
    const def = D.TEAMS[st.team];
    const pickTeam = (i) => {
      st.team = i;
      const d = D.TEAMS[i];
      st.city = d[0]; st.name = d[1]; st.abbr = d[2]; st.c1 = d[3]; st.c2 = d[4];
      UI.refresh();
    };
    if (!st.city) { st.city = def[0]; st.name = def[1]; st.abbr = def[2]; st.c1 = def[3]; st.c2 = def[4]; }
    const preview = { c1: st.c1, c2: st.c2, abbr: st.abbr || '???' };

    const grid = h('div', { class: 'team-grid' }, D.TEAMS.map((d, i) => {
      const t = { c1: d[3], c2: d[4] };
      return h('button', { class: 'team-btn' + (i === st.team ? ' on' : ''), onclick: () => { PG.Audio.play('blip'); pickTeam(i); } }, UI.chip(t, d[2]), h('span', { class: 'ellip' }, d[0]));
    }));
    const conf = D.CONFS[Math.floor(st.team / 16)], div = D.DIVS[Math.floor((st.team % 16) / 4)];

    const input = (key, max, w) => h('input', {
      type: 'text', value: st[key], maxlength: max, style: { width: w },
      oninput: (e) => { st[key] = e.target.value; },
      onchange: () => UI.refresh(),
    });
    const swatches = (key) => h('div', { class: 'swatches' }, D.PALETTE.map((c) => h('button', {
      class: 'swatch' + (st[key] === c ? ' on' : ''), style: { background: c },
      onclick: () => { st[key] = c; PG.Audio.play('blip'); UI.refresh(); },
    })));
    const opt = (label, key, vals, names) => h('div', { class: 'row' }, h('span', { class: 'dim', style: { width: '50px' } }, label),
      vals.map((v, i) => UI.btn(names[i], () => { st[key] = v; UI.refresh(); }, st[key] === v ? 'on' : '', { sound: 'blip' })));

    const side = h('div', { class: 'panel col', style: { width: '214px' } },
      h('div', { class: 'row' }, UI.chip(preview, preview.abbr), h('span', { class: 'gold' }, (st.city + ' ' + st.name).toUpperCase())),
      h('div', { class: 'dim' }, conf + ' CONFERENCE \u2022 ' + div + ' DIVISION'),
      h('div', { class: 'row' }, h('span', { class: 'dim', style: { width: '62px' } }, 'CITY'), input('city', 14, '120px')),
      h('div', { class: 'row' }, h('span', { class: 'dim', style: { width: '62px' } }, 'NICKNAME'), input('name', 14, '120px')),
      h('div', { class: 'row' }, h('span', { class: 'dim', style: { width: '62px' } }, 'ABBREV.'), input('abbr', 3, '34px')),
      h('div', { class: 'dim' }, 'PRIMARY COLOR'), swatches('c1'),
      h('div', { class: 'dim' }, 'SECONDARY COLOR'), swatches('c2'),
      h('div', { class: 'row' }, h('span', { class: 'dim', style: { width: '62px' } }, 'COACH NAME'), input('coach', 16, '120px')),
      opt('DIFFICULTY', 'difficulty', ['easy', 'normal', 'hard'], ['EASY', 'NORMAL', 'HARD']),
      opt('QUARTERS', 'qLen', [180, 240, 300, 360], ['3 MIN', '4', '5', '6']));

    const start = () => {
      const city = U.sanitize(st.city, 14).trim(), name = U.sanitize(st.name, 14).trim();
      const abbr = U.sanitize(st.abbr, 3).replace(/[^A-Za-z]/g, '').toUpperCase();
      if (!city || !name) return UI.alert('TEAM NAME', 'ENTER A CITY AND A NICKNAME.');
      if (abbr.length < 2) return UI.alert('ABBREVIATION', 'USE 2-3 LETTERS FOR THE ABBREVIATION.');
      const clash = D.TEAMS.findIndex((d, i) => i !== st.team && d[2] === abbr);
      if (clash >= 0) return UI.alert('ABBREVIATION', abbr + ' IS ALREADY USED BY ' + D.TEAMS[clash][0].toUpperCase() + '.');
      if (st.c1 === st.c2) return UI.alert('COLORS', 'PICK TWO DIFFERENT COLORS.');
      const custom = { city, name, abbr, c1: st.c1, c2: st.c2 };
      PG.App.newLeague(arg.slot, { userTid: st.team, difficulty: st.difficulty, qLen: st.qLen, coach: U.sanitize(st.coach, 16) || 'COACH', custom });
      UI.newState = null;
      PG.Audio.play('cheer');
      UI.go('hq');
      const t = PG.League.user(PG.App.league);
      UI.modal('WELCOME, COACH ' + PG.App.league.coach.toUpperCase(), h('div', { class: 'col' },
        h('div', null, 'YOU ARE THE NEW HEAD COACH OF THE ' + (t.city + ' ' + t.name).toUpperCase() + '.'),
        h('div', null, 'PLAY 17 GAMES, REACH THE PLAYOFFS AND WIN THE ' + PG.Data.FINAL_NAME + '.'),
        h('div', { class: 'dim' }, 'MANAGE YOUR ROSTER, SIGN FREE AGENTS, HIRE COACHES AND DRAFT ROOKIES BETWEEN GAMES. THE GAME SAVES AUTOMATICALLY AFTER EVERY WEEK.')),
      [['HOW TO PLAY', () => { UI.controlsHelp(); }], ["LET'S GO", null, 'btn-go']]);
    };

    return UI.screen(
      UI.topbar('NEW GAME: PICK YOUR TEAM', { team: false, onBack: UI.cur.back }),
      h('div', { class: 'body' }, h('div', { class: 'panel scroll grow' }, grid), side),
      h('div', { class: 'foot' }, h('span', { class: 'dim grow' }, 'EVERY TEAM STARTS AS A REBUILDING CLUB. EASY GIVES YOU A STRONGER ROSTER.'), UI.btn('START CAREER \u25b6', start, 'btn-go')));
  });

  // ---------- settings ----------
  UI.register('settings', (from) => {
    const back = () => UI.go(from === 'hq' ? 'hq' : 'title');
    UI.cur.back = back;
    UI.refreshSettings = () => UI.refresh();
    return UI.screen(
      UI.topbar('SETTINGS', { team: false, onBack: back }),
      h('div', { class: 'body', style: { justifyContent: 'center' } },
        h('div', { class: 'panel col', style: { width: '300px' } }, UI.settingsBody(),
          h('div', { class: 'row' }, UI.btn('HOW TO PLAY', () => UI.controlsHelp()), h('span', { class: 'grow' }),
            from === 'hq' ? UI.btn('SAVE & QUIT TO TITLE', () => { PG.App.save(true); PG.App.league = null; UI.go('title'); }, 'btn-warn') : null))));
  });
})();
