// Team headquarters (the hub between games), the postgame report and the
// championship celebration.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, h = U.h, UI = PG.UI, L = PG.League, P = PG.Players, Se = PG.Season, F = PG.Font, R = PG.Render;

  function teamLine(lg, tid) {
    const t = lg.teams[tid];
    return h('div', { class: 'row' }, UI.chip(t), h('span', { class: 'ellip grow' }, (t.city + ' ' + t.name).toUpperCase()), h('span', { class: 'dim' }, L.recStr(t.rec)));
  }

  function blockedByRoster(lg) {
    const prob = Se.userRosterProblem(lg);
    if (prob) { UI.alert('ROSTER PROBLEM', prob + '. GO TO THE ROSTER SCREEN TO FIX IT.'); return true; }
    return false;
  }

  UI.register('hq', () => {
    const lg = PG.App.league;
    if (lg.phase === 'offseason') { setTimeout(() => UI.go('offseason'), 0); return h('div'); }
    PG.App.menuBackdrop(lg);
    const t = L.user(lg);
    UI.cur.back = () => UI.go('settings', 'hq');
    const game = L.userGame(lg);
    const ovr = L.teamOvr(lg, t);

    // Next game card.
    let next;
    if (game) {
      const home = game.h === lg.userTid;
      const opp = lg.teams[home ? game.a : game.h];
      const oppOvr = L.teamOvr(lg, opp);
      const isPO = lg.phase === 'playoffs';
      next = h('div', { class: 'panel col' },
        h('h3', null, 'NEXT GAME \u2022 ' + Se.weekLabel(lg) + (isPO && game.round === 3 ? ' \u2605' : '')),
        h('div', { class: 'next-game' },
          UI.chip(t), h('span', { class: 'vs' }, game.neutral ? 'VS' : home ? 'VS' : 'AT'), UI.chip(opp),
          h('span', { class: 'col grow' }, h('span', { class: 'ellip' }, (opp.city + ' ' + opp.name).toUpperCase()),
            h('span', { class: 'dim' }, L.recStr(opp.rec) + ' \u2022 OVR ' + oppOvr.ovr + (isPO ? ' \u2022 #' + Se.seedOf(lg, opp.id) + ' SEED' : '')))),
        h('div', { class: 'dim' }, game.neutral ? 'NEUTRAL SITE' : home ? 'HOME GAME' : 'AWAY GAME'),
        h('div', { class: 'row' },
          UI.btn('\u25b6 PLAY GAME', () => { if (!blockedByRoster(lg)) PG.App.startMatch(game); }, 'btn-go btn-big grow'),
          UI.btn('SIM', () => {
            if (blockedByRoster(lg)) return;
            UI.confirm('SIMULATE THIS GAME INSTEAD OF PLAYING IT?', () => { const s = PG.App.simUserGame(game); UI.go('postgame', s); }, 'SIMULATE');
          }, '', { title: 'Simulate this game' })));
    } else {
      const label = lg.phase === 'playoffs' ? (Se.userAlive(lg) ? 'WAITING' : 'YOUR SEASON IS OVER') : 'BYE WEEK';
      next = h('div', { class: 'panel col' }, h('h3', null, Se.weekLabel(lg)), h('div', null, label),
        h('div', { class: 'dim' }, lg.phase === 'playoffs' ? 'THE PLAYOFFS CONTINUE WITHOUT YOU.' : ''),
        h('div', { class: 'row' },
          UI.btn('SIM ' + (lg.phase === 'playoffs' ? 'ROUND' : 'WEEK'), () => { const s = PG.App.applyWeek(null, null); UI.go('postgame', s); }, 'btn-go grow'),
          lg.phase === 'playoffs' ? UI.btn('SIM TO OFFSEASON', () => {
            let guard = 0;
            while (lg.phase === 'playoffs' && guard++ < 6) PG.App.applyWeek(null, null);
            UI.go('offseason');
          }) : null));
    }

    const inj = L.roster(lg, t).filter((p) => p.inj > 0);
    const prob = Se.userRosterProblem(lg);
    const summary = h('div', { class: 'panel col' },
      h('h3', null, (t.city + ' ' + t.name).toUpperCase()),
      h('div', { class: 'row' }, 'TEAM OVR ', h('span', { class: UI.ovrCls(ovr.ovr) }, String(ovr.ovr)), h('span', { class: 'dim' }, ' OFF ' + ovr.off + ' \u2022 DEF ' + ovr.def)),
      h('div', null, 'RECORD ' + L.recStr(t.rec) + ' \u2022 PF ' + t.rec.pf + ' PA ' + t.rec.pa),
      h('div', null, 'ROSTER ' + t.roster.length + '/' + P.ROSTER_MAX + ' \u2022 CAP SPACE ', h('span', { class: L.capSpace(lg, t) < 0 ? 'red' : 'green' }, UI.money(L.capSpace(lg, t)))),
      h('div', { class: inj.length ? 'red' : 'dim' }, inj.length ? inj.length + ' INJURED: ' + inj.slice(0, 3).map((p) => p.pos + ' ' + p.ln.toUpperCase()).join(', ') + (inj.length > 3 ? '...' : '') : 'NO INJURIES'),
      h('div', { class: 'dim' }, 'COACH ' + lg.coach.toUpperCase() + ' \u2022 SEASON ' + lg.seasonNum + ' \u2022 TITLES ' + (lg.userTitles || 0)),
      prob ? h('div', { class: 'red' }, '! ' + prob) : null);

    const nav = h('div', { class: 'nav-grid' },
      UI.btn('ROSTER', () => UI.go('roster')),
      UI.btn('FREE AGENTS', () => UI.go('fa')),
      UI.btn('COACHING STAFF', () => UI.go('staff')),
      UI.btn('SCHEDULE', () => UI.go('schedule')),
      UI.btn('STANDINGS', () => UI.go('standings')),
      UI.btn('STATS', () => UI.go('stats')),
      UI.btn('LEAGUE HISTORY', () => UI.go('history')),
      UI.btn('SAVE GAME', () => PG.App.save()),
      UI.btn('MENU / SETTINGS', () => UI.go('settings', 'hq')));

    const news = h('div', { class: 'panel col grow', style: { minHeight: 0 } }, h('h3', null, 'TEAM NEWS'),
      h('div', { class: 'scroll news grow' }, lg.news.slice(0, 30).map((n) => h('div', null, n))));

    return UI.screen(
      UI.topbar('HEADQUARTERS', { back: false, right: [] }),
      h('div', { class: 'body' },
        h('div', { class: 'hq-left' }, next, summary),
        h('div', { class: 'hq-right' }, nav, news)));
  });

  // ---------- postgame ----------
  function boxScore(lg, s) {
    const g = s.game, res = s.res;
    const H = lg.teams[g.h], A = lg.teams[g.a];
    const qs = res.box.qs;
    const nq = res.ot ? 5 : 4;
    const qRow = (t, k, total) => h('tr', { class: t.id === lg.userTid ? 'me' : '' }, h('td', null, UI.chip(t)),
      ...qs[k].slice(0, nq).map((v) => h('td', { class: 'r' }, String(v))), h('td', { class: 'r gold' }, String(total)));
    const quarters = h('table', { class: 'tbl' },
      h('tr', null, h('th', null, ''), ...['1', '2', '3', '4', 'OT'].slice(0, nq).map((q) => h('th', { class: 'r' }, q)), h('th', { class: 'r' }, 'T')),
      qRow(A, 'A', res.as), qRow(H, 'H', res.hs));
    const tb = res.box.t;
    const top = (sec) => Math.floor(sec / 60) + ':' + String(Math.round(sec % 60)).padStart(2, '0');
    const stat = (label, f) => h('tr', null, h('td', { class: 'dim' }, label), h('td', { class: 'r' }, f(tb.A)), h('td', { class: 'r' }, f(tb.H)));
    const team = h('table', { class: 'tbl' },
      h('tr', null, h('th', null, ''), h('th', { class: 'r' }, A.abbr), h('th', { class: 'r' }, H.abbr)),
      stat('FIRST DOWNS', (b) => String(b.fd)), stat('PASS YARDS', (b) => String(b.py)), stat('RUSH YARDS', (b) => String(b.ry)),
      stat('TOTAL YARDS', (b) => String(b.py + b.ry)), stat('TURNOVERS', (b) => String(b.to)), stat('SACKED', (b) => String(b.sk || 0)),
      stat('POSSESSION', (b) => top(b.top)));
    // User team's leaders.
    const lines = Object.entries(res.box.p).map(([pid, l]) => [lg.players[pid], l]).filter(([p, l]) => p && l.tid === lg.userTid);
    const best = (f) => lines.filter(([, l]) => f(l) > 0).sort((a, b) => f(b[1]) - f(a[1]))[0];
    const leaders = [];
    const pass = best((l) => l.pa || 0);
    if (pass) leaders.push(['PASSING', pass[0], (pass[1].pc || 0) + '/' + pass[1].pa + ', ' + (pass[1].py || 0) + ' YDS, ' + (pass[1].ptd || 0) + ' TD, ' + (pass[1].pint || 0) + ' INT']);
    const rush = best((l) => l.ry || 0);
    if (rush) leaders.push(['RUSHING', rush[0], (rush[1].ra || 0) + ' CAR, ' + rush[1].ry + ' YDS, ' + (rush[1].rtd || 0) + ' TD']);
    const recv = best((l) => l.recy || 0);
    if (recv) leaders.push(['RECEIVING', recv[0], (recv[1].rec || 0) + ' REC, ' + recv[1].recy + ' YDS, ' + (recv[1].rectd || 0) + ' TD']);
    const def = best((l) => (l.tkl || 0) + (l.sk || 0) * 3 + (l.int || 0) * 4);
    if (def) leaders.push(['DEFENSE', def[0], (def[1].tkl || 0) + ' TKL, ' + (def[1].sk || 0) + ' SK, ' + (def[1].int || 0) + ' INT']);
    const kick = best((l) => (l.fga || 0) + (l.xpa || 0));
    if (kick) leaders.push(['KICKING', kick[0], (kick[1].fgm || 0) + '/' + (kick[1].fga || 0) + ' FG, ' + (kick[1].xpm || 0) + '/' + (kick[1].xpa || 0) + ' XP']);
    const lead = h('table', { class: 'tbl' }, leaders.map(([k, p, txt]) => h('tr', { class: 'click', onclick: () => UI.playerCard(p) }, h('td', { class: 'dim' }, k), h('td', null, P.short(p).toUpperCase()), h('td', { class: 'dim' }, txt))));
    const scoring = h('table', { class: 'tbl' }, res.box.scoring.map((sc) => {
      const t = lg.teams[sc.side === 'H' ? g.h : g.a];
      return h('tr', null, h('td', { class: 'dim' }, sc.q <= 4 ? 'Q' + sc.q : 'OT'), h('td', null, UI.chip(t)), h('td', { class: 'ellip', style: { maxWidth: '150px' } }, sc.desc), h('td', { class: 'r' }, sc.a + '-' + sc.h));
    }));
    return { quarters, team, lead, scoring };
  }

  UI.register('postgame', (s) => {
    const lg = PG.App.league;
    const go = () => {
      if (s.champion) UI.go('champion');
      else if (lg.phase === 'offseason') UI.go('offseason');
      else UI.go('hq');
    };
    UI.cur.back = go;
    const other = (s.weekGames || []).filter((g) => g !== s.game && g.played);
    const scores = h('div', { class: 'panel col scroll', style: { width: '150px' } }, h('h3', null, s.label + ' SCORES'),
      other.map((g) => {
        const H = lg.teams[g.h], A = lg.teams[g.a];
        const aw = g.as > g.hs, hw = g.hs > g.as;
        return h('div', { class: 'bgame' },
          h('div', { class: aw ? 'w' : '' }, h('span', null, A.abbr + ' ' + A.name.toUpperCase().slice(0, 10)), h('span', null, String(g.as))),
          h('div', { class: hw ? 'w' : '' }, h('span', null, H.abbr + ' ' + H.name.toUpperCase().slice(0, 10)), h('span', null, String(g.hs) + (g.ot ? ' OT' : ''))));
      }));
    let main;
    if (s.game && s.res) {
      const g = s.game;
      const home = g.h === lg.userTid;
      const us = home ? s.res.hs : s.res.as, them = home ? s.res.as : s.res.hs;
      const opp = lg.teams[home ? g.a : g.h];
      const verdict = us > them ? 'VICTORY!' : us < them ? 'DEFEAT' : 'TIE GAME';
      const bx = boxScore(lg, s);
      main = h('div', { class: 'col grow', style: { minWidth: 0 } },
        h('div', { class: 'panel row', style: { gap: '8px' } },
          h('span', { class: 'big ' + (us > them ? 'green' : us < them ? 'red' : 'gold') }, verdict),
          UI.chip(L.user(lg)), h('span', { class: 'big' }, us + ' - ' + them), UI.chip(opp),
          h('span', { class: 'dim grow right' }, (s.played ? 'PLAYED' : 'SIMULATED') + (s.res.ot ? ' \u2022 OVERTIME' : ''))),
        h('div', { class: 'row', style: { alignItems: 'stretch', gap: '4px', minHeight: 0, flex: 1 } },
          h('div', { class: 'panel col scroll', style: { width: '150px' } }, h('h3', null, 'BOX SCORE'), bx.quarters, h('div', { class: 'sp' }), bx.team),
          h('div', { class: 'panel col scroll grow' }, h('h3', null, 'YOUR LEADERS'), bx.lead, h('div', { class: 'sp' }), h('h3', null, 'SCORING'), bx.scoring)));
    } else {
      main = h('div', { class: 'panel col grow' }, h('h3', null, s.label + ' COMPLETE'),
        h('div', null, lg.phase === 'offseason' ? 'THE SEASON IS OVER.' : 'THE LEAGUE PLAYED ' + other.length + ' GAMES.'),
        h('div', { class: 'dim' }, lg.news[0] || ''));
    }
    const inj = (s.res && s.res.injuries || []).filter((i) => i.tid === lg.userTid);
    return UI.screen(
      UI.topbar(s.label + ' RESULTS', { back: false }),
      h('div', { class: 'body' }, main, scores),
      h('div', { class: 'foot' },
        h('span', { class: 'grow ' + (inj.length ? 'red' : 'dim') }, inj.length ? 'INJURED: ' + inj.map((i) => i.pos + ' ' + i.name.toUpperCase() + ' (' + i.weeks + ' WK)').join(', ') : 'GAME SAVED'),
        UI.btn('CONTINUE \u25b6', go, 'btn-go')));
  });

  // ---------- championship ----------
  UI.register('champion', () => {
    const lg = PG.App.league;
    const t = L.user(lg);
    PG.Audio.play('champion');
    const conf = [];
    for (let i = 0; i < 90; i++) conf.push({ x: Math.random() * R.W, y: -Math.random() * R.H, v: 20 + Math.random() * 40, c: U.pick([t.c1, t.c2, '#ffd23f', '#f4f0e6']), w: Math.random() * 6 });
    R.hype = 999;
    UI.cur.update = (dt) => { for (const c of conf) { c.y += c.v * dt; c.x += Math.sin(c.y * 0.05 + c.w) * 0.4; if (c.y > R.H) { c.y = -4; c.x = Math.random() * R.W; } } };
    UI.cur.draw = (ctx, time) => {
      ctx.fillStyle = 'rgba(8,10,24,0.6)'; ctx.fillRect(0, 0, R.W, R.H);
      // Trophy: an original pixel cup.
      const cx = R.W / 2, cy = 70 + Math.round(Math.sin(time * 2) * 2);
      const gold = '#ffd23f', dark = '#b8931a';
      ctx.fillStyle = dark; ctx.fillRect(cx - 18, cy - 26, 36, 4);
      ctx.fillStyle = gold; ctx.fillRect(cx - 16, cy - 22, 32, 18); ctx.fillRect(cx - 12, cy - 4, 24, 6); ctx.fillRect(cx - 4, cy + 2, 8, 10);
      ctx.fillStyle = dark; ctx.fillRect(cx - 24, cy - 20, 6, 3); ctx.fillRect(cx - 24, cy - 20, 3, 10); ctx.fillRect(cx - 24, cy - 11, 8, 3);
      ctx.fillRect(cx + 18, cy - 20, 6, 3); ctx.fillRect(cx + 21, cy - 20, 3, 10); ctx.fillRect(cx + 16, cy - 11, 8, 3);
      ctx.fillStyle = '#fff3b0'; ctx.fillRect(cx - 12, cy - 20, 3, 12);
      ctx.fillStyle = t.c1; ctx.fillRect(cx - 14, cy + 12, 28, 8); ctx.fillStyle = t.c2; ctx.fillRect(cx - 14, cy + 18, 28, 2);
      F.draw(ctx, t.abbr, cx, cy + 13, U.luma(t.c1) > 150 ? '#14182e' : '#f4f0e6', 1, 'center');
      for (const c of conf) { ctx.fillStyle = c.c; ctx.fillRect(Math.round(c.x), Math.round(c.y), 2, 3); }
      F.outline(ctx, (t.city + ' ' + t.name).toUpperCase(), R.W / 2, 108, '#f4f0e6', '#0b0d1c', 2, 'center');
      F.outline(ctx, PG.Data.FINAL_NAME + ' CHAMPIONS', R.W / 2, 128, '#ffd23f', '#0b0d1c', 2, 'center');
      F.draw(ctx, lg.year + ' SEASON \u2022 ' + L.recStr(t.rec) + ' \u2022 TITLE #' + lg.userTitles, R.W / 2, 150, '#9aa3d8', 1, 'center');
    };
    const go = () => { R.hype = 0; UI.go('offseason'); };
    UI.cur.back = go;
    return h('div', { class: 'screen clear' }, h('div', { style: { position: 'absolute', bottom: '20px', left: 0, right: 0, display: 'flex', justifyContent: 'center' } }, UI.btn('CONTINUE TO THE OFFSEASON \u25b6', go, 'btn-go btn-big')));
  });
})();
