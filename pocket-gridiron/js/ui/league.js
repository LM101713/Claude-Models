// League screens: schedule, standings and playoff bracket, stats, history and records.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, h = U.h, UI = PG.UI, L = PG.League, P = PG.Players, Se = PG.Season, D = PG.Data;

  const nameOf = (t) => (t.city + ' ' + t.name).toUpperCase();

  // ---------- schedule ----------
  UI.register('schedule', () => {
    const lg = PG.App.league, ut = lg.userTid;
    const st = UI.schedState || (UI.schedState = { week: null });
    UI.cur.back = () => UI.go('hq');
    const rows = lg.schedule.map((wk, i) => {
      const g = wk.find((x) => x.h === ut || x.a === ut);
      if (!g) return h('tr', null, h('td', { class: 'dim' }, 'WK ' + (i + 1)), h('td', { colspan: 4, class: 'dim' }, 'BYE'));
      const home = g.h === ut;
      const opp = lg.teams[home ? g.a : g.h];
      let res = h('td', { class: 'dim' }, i === lg.week && lg.phase === 'regular' ? 'NEXT' : '');
      if (g.played) {
        const us = home ? g.hs : g.as, them = home ? g.as : g.hs;
        res = h('td', { class: us > them ? 'green' : us < them ? 'red' : 'gold' }, (us > them ? 'W ' : us < them ? 'L ' : 'T ') + us + '-' + them + (g.ot ? ' OT' : ''));
      }
      return h('tr', { class: 'click' + (st.week === i ? ' sel' : '') + (i === lg.week && lg.phase === 'regular' ? ' me' : ''), onclick: () => { st.week = i; UI.refresh(); } },
        h('td', { class: 'dim' }, 'WK ' + (i + 1)), h('td', { class: 'dim' }, home ? 'VS' : 'AT'), h('td', null, UI.chip(opp)),
        h('td', { class: 'ellip', style: { maxWidth: '110px' } }, nameOf(opp)), h('td', { class: 'dim' }, L.recStr(opp.rec)), res);
    });
    // Playoff games of the user.
    if (lg.po) {
      for (const g of lg.po.games.filter((x) => x.h === ut || x.a === ut)) {
        const home = g.h === ut, opp = lg.teams[home ? g.a : g.h];
        const us = home ? g.hs : g.as, them = home ? g.as : g.hs;
        rows.push(h('tr', { class: 'me' }, h('td', { class: 'gold' }, Se.ROUND_NAMES[g.round].slice(0, 10)), h('td', { class: 'dim' }, g.neutral ? 'VS' : home ? 'VS' : 'AT'), h('td', null, UI.chip(opp)), h('td', null, nameOf(opp)), h('td', null, ''),
          g.played ? h('td', { class: us > them ? 'green' : 'red' }, (us > them ? 'W ' : 'L ') + us + '-' + them + (g.ot ? ' OT' : '')) : h('td', { class: 'dim' }, 'NEXT')));
      }
    }
    const w = st.week != null ? st.week : Math.min(lg.week, lg.schedule.length - 1);
    const wk = lg.schedule[w] || [];
    const games = h('div', { class: 'col' }, wk.map((g) => {
      const H = lg.teams[g.h], A = lg.teams[g.a];
      const me = g.h === ut || g.a === ut;
      return h('div', { class: 'bgame' + (me ? ' me' : '') },
        h('div', { class: g.played && g.as > g.hs ? 'w' : '' }, h('span', null, A.abbr + ' ' + L.recStr(A.rec)), h('span', null, g.played ? String(g.as) : '')),
        h('div', { class: g.played && g.hs > g.as ? 'w' : '' }, h('span', null, '@' + H.abbr + ' ' + L.recStr(H.rec)), h('span', null, g.played ? g.hs + (g.ot ? ' OT' : '') : '')));
    }));
    return UI.screen(
      UI.topbar('SCHEDULE'),
      h('div', { class: 'body' },
        h('div', { class: 'panel scroll grow' }, h('table', { class: 'tbl' }, rows)),
        h('div', { class: 'panel scroll', style: { width: '130px' } }, h('h3', null, 'WEEK ' + (w + 1) + ' AROUND THE LEAGUE'), games)));
  });

  // ---------- standings / playoffs ----------
  function divTable(lg, conf, div) {
    const teams = L.division(lg, conf, div);
    const seeds = lg.phase === 'regular' ? null : lg.po && lg.po.seeds[conf];
    return h('div', { class: 'panel' }, h('h3', null, D.CONFS[conf] + ' ' + D.DIVS[div]),
      h('table', { class: 'tbl' },
        h('tr', null, ['', 'TEAM', 'W', 'L', 'T', 'PCT', 'PF', 'PA', 'DIV', 'STRK'].map((x, i) => h('th', { class: i >= 2 ? 'r' : '' }, x))),
        teams.map((t) => {
          const r = t.rec;
          const sd = seeds ? seeds.indexOf(t.id) + 1 : 0;
          return h('tr', { class: t.id === lg.userTid ? 'me' : '' },
            h('td', null, UI.chip(t)), h('td', { class: 'ellip', style: { maxWidth: '78px' } }, t.name.toUpperCase() + (sd ? ' (' + sd + ')' : '')),
            h('td', { class: 'r' }, String(r.w)), h('td', { class: 'r' }, String(r.l)), h('td', { class: 'r' }, String(r.t)),
            h('td', { class: 'r' }, L.winPct(r).toFixed(3).replace(/^0/, '')), h('td', { class: 'r' }, String(r.pf)), h('td', { class: 'r' }, String(r.pa)),
            h('td', { class: 'r dim' }, r.dw + '-' + r.dl + (r.dt ? '-' + r.dt : '')), h('td', { class: 'r dim' }, r.strk > 0 ? 'W' + r.strk : r.strk < 0 ? 'L' + -r.strk : '-'));
        })));
  }

  function seedList(lg, conf) {
    const seeds = L.confSeeds(lg, conf);
    return h('div', { class: 'panel' }, h('h3', null, D.CONFS[conf] + (lg.phase === 'regular' ? ' PLAYOFF PICTURE' : ' SEEDS')),
      h('table', { class: 'tbl' }, seeds.map((t, i) => h('tr', { class: t.id === lg.userTid ? 'me' : '' },
        h('td', { class: 'gold' }, '#' + (i + 1)), h('td', null, UI.chip(t)), h('td', null, t.name.toUpperCase()), h('td', { class: 'r' }, L.recStr(t.rec)),
        h('td', { class: 'dim' }, i < 4 ? 'DIV' : 'WC')))));
  }

  function bracket(lg) {
    const po = lg.po;
    if (!po) return h('div', { class: 'panel dim' }, 'THE PLAYOFF BRACKET IS SET AFTER WEEK 17. THE TOP 7 TEAMS IN EACH CONFERENCE QUALIFY (4 DIVISION WINNERS + 3 WILD CARDS); THE #1 SEED GETS A BYE.');
    const box = (g) => {
      const H = lg.teams[g.h], A = lg.teams[g.a];
      const line = (t, sc, k) => h('div', { class: (g.played && g.w === t.id ? 'w ' : '') + (t.id === lg.userTid ? 'me' : '') },
        h('span', null, (g.round < 3 ? '#' + Se.seedOf(lg, t.id) + ' ' : '') + t.abbr), h('span', null, g.played ? String(sc) : ''));
      return h('div', { class: 'bgame' }, line(A, g.as), line(H, g.hs));
    };
    const rounds = [0, 1, 2, 3].map((r) => h('div', { class: 'round' }, h('div', { class: 'rtitle' }, Se.ROUND_NAMES[r].replace('CONFERENCE ', 'CONF. ')),
      po.games.filter((g) => g.round === r).sort((a, b) => a.conf - b.conf).map(box),
      po.games.some((g) => g.round === r) ? null : h('div', { class: 'dim center' }, 'TBD')));
    const champ = po.champion != null ? h('div', { class: 'gold center' }, '\u2605 ' + nameOf(lg.teams[po.champion]) + ' WIN THE ' + D.FINAL_NAME + ' \u2605') : null;
    return h('div', { class: 'panel col' }, h('h3', null, 'PLAYOFF BRACKET (SUMMIT GAMES LISTED FIRST)'), h('div', { class: 'bracket' }, rounds), champ);
  }

  UI.register('standings', () => {
    const lg = PG.App.league;
    const st = UI.standState || (UI.standState = { tab: lg.phase === 'playoffs' ? 'po' : String(L.user(lg).conf) });
    UI.cur.back = () => UI.go('hq');
    let content;
    if (st.tab === 'po') content = h('div', { class: 'col grow' }, bracket(lg), h('div', { class: 'row', style: { alignItems: 'flex-start' } }, h('div', { class: 'grow' }, seedList(lg, 0)), h('div', { class: 'grow' }, seedList(lg, 1))));
    else {
      const c = Number(st.tab);
      content = h('div', { class: 'col grow' },
        h('div', { class: 'row', style: { alignItems: 'flex-start' } }, h('div', { class: 'grow' }, divTable(lg, c, 0)), h('div', { class: 'grow' }, divTable(lg, c, 1))),
        h('div', { class: 'row', style: { alignItems: 'flex-start' } }, h('div', { class: 'grow' }, divTable(lg, c, 2)), h('div', { class: 'grow' }, divTable(lg, c, 3))),
        seedList(lg, c));
    }
    return UI.screen(
      UI.topbar('STANDINGS'),
      UI.tabs([['0', D.CONFS[0] + ' CONF.'], ['1', D.CONFS[1] + ' CONF.'], ['po', 'PLAYOFFS']], st.tab, (k) => { st.tab = k; UI.refresh(); }),
      h('div', { class: 'body' }, h('div', { class: 'scroll grow' }, content)));
  });

  // ---------- stats ----------
  const LEADERS = [
    ['PASSING YARDS', 'py', (s) => (s.pc || 0) + '/' + (s.pa || 0) + ' ' + (s.ptd || 0) + ' TD'],
    ['PASSING TD', 'ptd', (s) => (s.py || 0) + ' YDS'],
    ['RUSHING YARDS', 'ry', (s) => (s.ra || 0) + ' CAR ' + (s.rtd || 0) + ' TD'],
    ['RECEIVING YARDS', 'recy', (s) => (s.rec || 0) + ' REC ' + (s.rectd || 0) + ' TD'],
    ['RECEPTIONS', 'rec', (s) => (s.recy || 0) + ' YDS'],
    ['TOTAL TD', null, (s) => ''],
    ['TACKLES', 'tkl', (s) => (s.sk || 0) + ' SK'],
    ['SACKS', 'sk', (s) => (s.tkl || 0) + ' TKL'],
    ['INTERCEPTIONS', 'int', (s) => (s.tkl || 0) + ' TKL'],
    ['FIELD GOALS', 'fgm', (s) => (s.fgm || 0) + '/' + (s.fga || 0)],
  ];
  const tds = (s) => (s.rtd || 0) + (s.rectd || 0) + (s.krtd || 0);

  UI.register('stats', () => {
    const lg = PG.App.league, t = L.user(lg);
    const st = UI.statsState || (UI.statsState = { tab: 'lead' });
    UI.cur.back = () => UI.go('hq');
    const all = Object.values(lg.players).filter((p) => p.tid >= 0);
    let content;
    if (st.tab === 'lead') {
      const boxes = LEADERS.map(([label, key, sub]) => {
        const val = (p) => (key ? p.st[key] || 0 : tds(p.st));
        const top = all.filter((p) => val(p) > 0).sort((a, b) => val(b) - val(a)).slice(0, 5);
        return h('div', { class: 'panel', style: { width: '152px' } }, h('h3', null, label),
          top.length ? h('table', { class: 'tbl' }, top.map((p, i) => h('tr', { class: 'click' + (p.tid === lg.userTid ? ' me' : ''), onclick: () => UI.playerCard(p) },
            h('td', { class: 'dim' }, String(i + 1)), h('td', { class: 'ellip', style: { maxWidth: '62px' } }, P.short(p).toUpperCase()), h('td', { class: 'dim' }, lg.teams[p.tid].abbr), h('td', { class: 'r gold' }, String(val(p))))))
            : h('div', { class: 'dim' }, 'NO STATS YET'));
      });
      content = h('div', { class: 'row', style: { flexWrap: 'wrap', alignItems: 'flex-start' } }, boxes);
    } else if (st.tab === 'team') {
      const ros = L.roster(lg, t);
      const tbl = (title, cols, filter, sortKey) => {
        const list = ros.filter(filter).sort((a, b) => (b.st[sortKey] || 0) - (a.st[sortKey] || 0));
        if (!list.length) return null;
        return h('div', { class: 'panel' }, h('h3', null, title), h('table', { class: 'tbl' },
          h('tr', null, h('th', null, 'NAME'), cols.map(([l]) => h('th', { class: 'r' }, l))),
          list.map((p) => h('tr', { class: 'click', onclick: () => UI.playerCard(p) }, h('td', null, p.pos + ' ' + P.short(p).toUpperCase()), cols.map(([, f]) => h('td', { class: 'r' }, String(f(p.st))))))));
      };
      const z = (k) => (s) => s[k] || 0;
      content = h('div', { class: 'col' },
        tbl('PASSING', [['CMP', z('pc')], ['ATT', z('pa')], ['PCT', (s) => (s.pa ? Math.round(s.pc / s.pa * 100) : 0) + '%'], ['YDS', z('py')], ['TD', z('ptd')], ['INT', z('pint')]], (p) => p.st.pa, 'py'),
        tbl('RUSHING', [['CAR', z('ra')], ['YDS', z('ry')], ['AVG', (s) => (s.ra ? (s.ry / s.ra).toFixed(1) : '0.0')], ['TD', z('rtd')], ['FUM', z('fum')]], (p) => p.st.ra, 'ry'),
        tbl('RECEIVING', [['REC', z('rec')], ['TGT', z('tgt')], ['YDS', z('recy')], ['AVG', (s) => (s.rec ? (s.recy / s.rec).toFixed(1) : '0.0')], ['TD', z('rectd')]], (p) => p.st.rec || p.st.tgt, 'recy'),
        tbl('DEFENSE', [['TKL', z('tkl')], ['SK', z('sk')], ['INT', z('int')]], (p) => p.st.tkl || p.st.sk || p.st.int, 'tkl'),
        tbl('KICKING', [['FGM', z('fgm')], ['FGA', z('fga')], ['XPM', z('xpm')], ['XPA', z('xpa')], ['PUNTS', z('pnt')], ['P AVG', (s) => (s.pnt ? Math.round(s.pnty / s.pnt) : 0)]], (p) => p.st.fga || p.st.xpa || p.st.pnt, 'fgm'),
        tbl('RETURNS', [['KR YDS', z('kry')], ['KR TD', z('krtd')]], (p) => p.st.kry, 'kry')) ;
      if (!content.children.length) content = h('div', { class: 'panel dim' }, 'NO GAMES PLAYED YET THIS SEASON.');
    } else {
      const teams = lg.teams.slice().sort((a, b) => (b.ts.pts || 0) / Math.max(1, b.ts.g || 0) - (a.ts.pts || 0) / Math.max(1, a.ts.g || 0));
      const pg = (t, k) => (t.ts.g ? ((t.ts[k] || 0) / t.ts.g).toFixed(1) : '-');
      content = h('div', { class: 'panel' }, h('table', { class: 'tbl' },
        h('tr', null, ['', 'TEAM', 'REC', 'PTS/G', 'OPP/G', 'PASS/G', 'RUSH/G', '1ST/G', 'TO', 'OVR'].map((x, i) => h('th', { class: i >= 2 ? 'r' : '' }, x))),
        teams.map((x) => h('tr', { class: x.id === lg.userTid ? 'me' : '' }, h('td', null, UI.chip(x)), h('td', null, x.name.toUpperCase()), h('td', { class: 'r' }, L.recStr(x.rec)),
          h('td', { class: 'r' }, pg(x, 'pts')), h('td', { class: 'r' }, pg(x, 'ptsA')), h('td', { class: 'r' }, pg(x, 'py')), h('td', { class: 'r' }, pg(x, 'ry')), h('td', { class: 'r' }, pg(x, 'fd')),
          h('td', { class: 'r' }, String(x.ts.to || 0)), h('td', { class: 'r' }, String(L.teamOvr(lg, x).ovr))))));
    }
    return UI.screen(
      UI.topbar('STATS'),
      UI.tabs([['lead', 'LEAGUE LEADERS'], ['team', 'MY PLAYERS'], ['teams', 'TEAM RANKINGS']], st.tab, (k) => { st.tab = k; UI.refresh(); }),
      h('div', { class: 'body' }, h('div', { class: 'scroll grow' }, content)));
  });

  // ---------- history / records ----------
  UI.register('history', () => {
    const lg = PG.App.league, t = L.user(lg);
    const st = UI.histState || (UI.histState = { tab: 'champs' });
    UI.cur.back = () => UI.go('hq');
    let content;
    if (st.tab === 'champs') {
      content = lg.history.length
        ? h('table', { class: 'tbl' }, h('tr', null, ['YEAR', 'CHAMPION', 'RUNNER-UP', 'MVP', 'YOUR TEAM'].map((x) => h('th', null, x))),
          lg.history.map((e) => h('tr', { class: e.champ === lg.userTid ? 'me' : '' }, h('td', null, String(e.year)), h('td', null, e.champName.toUpperCase()), h('td', { class: 'dim' }, e.ruName.toUpperCase()),
            h('td', null, e.mvp ? e.mvp.name.toUpperCase() + ' (' + e.mvp.abbr + ')' : '-'), h('td', { class: 'dim' }, e.userRec + ' ' + e.userResult))))
        : h('div', { class: 'dim' }, 'NO COMPLETED SEASONS YET. WIN THE ' + D.FINAL_NAME + ' TO PUT YOUR NAME HERE!');
    } else if (st.tab === 'awards') {
      content = lg.history.length
        ? h('table', { class: 'tbl' }, h('tr', null, ['YEAR', 'MVP', 'OFF. PLAYER', 'DEF. PLAYER', 'ROOKIE'].map((x) => h('th', null, x))),
          lg.history.map((e) => h('tr', null, h('td', null, String(e.year)), ...['mvp', 'opoy', 'dpoy', 'roy'].map((k) => h('td', { class: e[k] && e[k].abbr === t.abbr ? 'gold' : '' }, e[k] ? e[k].pos + ' ' + e[k].name.toUpperCase().split(' ').slice(-1)[0] + ' ' + e[k].abbr : '-')))))
        : h('div', { class: 'dim' }, 'AWARDS ARE HANDED OUT AT THE END OF EACH SEASON.');
    } else if (st.tab === 'records') {
      const rec = (title, map, labels) => h('div', { class: 'panel grow' }, h('h3', null, title), h('table', { class: 'tbl' },
        Object.keys(labels).map((k) => { const r = map[k]; return h('tr', null, h('td', { class: 'dim' }, labels[k]), h('td', { class: 'r gold' }, r ? String(r.v) : '-'), h('td', null, r ? r.name.toUpperCase() : ''), h('td', { class: 'dim' }, r ? r.abbr + ' ' + r.year : '')); })));
      content = h('div', { class: 'row', style: { alignItems: 'flex-start' } },
        rec('SINGLE GAME', lg.records.game, Object.assign({}, Se.REC_GAME, { pts: 'TEAM POINTS' })),
        rec('SINGLE SEASON', lg.records.season, Se.REC_SEASON));
    } else {
      content = h('table', { class: 'tbl' }, h('tr', null, ['YEAR', 'RECORD', 'PF', 'PA', 'RESULT'].map((x) => h('th', null, x))),
        t.hist.map((x) => h('tr', null, h('td', null, String(x.y)), h('td', null, x.rec), h('td', null, String(x.pf)), h('td', null, String(x.pa)), h('td', { class: x.res === 'CHAMPION' ? 'gold' : '' }, x.res || '-'))),
        h('tr', { class: 'me' }, h('td', null, String(lg.year)), h('td', null, L.recStr(t.rec)), h('td', null, String(t.rec.pf)), h('td', null, String(t.rec.pa)), h('td', null, 'IN PROGRESS')));
    }
    return UI.screen(
      UI.topbar('LEAGUE HISTORY'),
      UI.tabs([['champs', 'CHAMPIONS'], ['awards', 'AWARDS'], ['records', 'RECORDS'], ['team', 'MY TEAM BY YEAR']], st.tab, (k) => { st.tab = k; UI.refresh(); }),
      h('div', { class: 'body' }, h('div', { class: 'panel scroll grow' }, content)));
  });
})();
