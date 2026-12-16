// Offseason flow: season summary and awards -> re-sign players -> draft ->
// free agency -> start the next season.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, h = U.h, UI = PG.UI, L = PG.League, P = PG.Players, Se = PG.Season, D = PG.Data;

  const STEPS = [['summary', 'SEASON REVIEW'], ['resign', 'RE-SIGN PLAYERS'], ['draft', 'ROOKIE DRAFT'], ['fa', 'FREE AGENCY']];

  function stepBar(lg) {
    const i = STEPS.findIndex(([k]) => k === lg.offStep);
    return h('div', { class: 'tabs' }, STEPS.map(([k, label], j) => h('button', { class: j === i ? 'on' : '', disabled: j !== i ? true : null }, (j + 1) + '. ' + label)));
  }

  function nextStep(lg) {
    Se.nextOffStep(lg);
    PG.App.save(true);
    PG.Audio.play('select');
    UI.go('offseason');
  }

  UI.register('offseason', () => {
    const lg = PG.App.league;
    if (lg.phase !== 'offseason') { setTimeout(() => UI.go('hq'), 0); return h('div'); }
    PG.App.menuBackdrop(lg);
    const t = L.user(lg);
    UI.cur.back = () => UI.go('settings', 'hq');
    const step = lg.offStep;
    let body, foot;

    if (step === 'summary') {
      const e = lg.history[0];
      const aw = (label, a) => h('tr', null, h('td', { class: 'dim' }, label), h('td', { class: a && a.abbr === t.abbr ? 'gold' : '' }, a ? a.pos + ' ' + a.name.toUpperCase() + ' (' + a.abbr + ')' : '-'));
      const rep = lg.offReport || { retired: [], dev: [] };
      const dev = rep.dev.filter((d) => d.to !== d.from);
      const up = dev.filter((d) => d.to > d.from).slice(0, 8), down = dev.filter((d) => d.to < d.from).slice(-6).reverse();
      body = h('div', { class: 'body' },
        h('div', { class: 'col', style: { width: '210px' } },
          h('div', { class: 'panel col' }, h('h3', null, e.year + ' SEASON'),
            h('div', { class: 'row' }, h('span', { class: 'gold' }, '\u2605 CHAMPION'), UI.chip(lg.teams[e.champ]), h('span', { class: 'ellip' }, e.champName.toUpperCase())),
            h('div', { class: 'row dim' }, 'RUNNER-UP ', UI.chip(lg.teams[e.ru]), e.ruName.toUpperCase()),
            h('div', null, 'YOUR SEASON: ', h('span', { class: e.userResult === 'CHAMPION' ? 'gold' : '' }, e.userRec + ' \u2022 ' + e.userResult))),
          h('div', { class: 'panel' }, h('h3', null, 'LEAGUE AWARDS'), h('table', { class: 'tbl' }, aw('MVP', e.mvp), aw('OFF. PLAYER', e.opoy), aw('DEF. PLAYER', e.dpoy), aw('ROOKIE', e.roy)))),
        h('div', { class: 'panel col scroll grow' },
          h('h3', null, 'PLAYER DEVELOPMENT (YOUR TEAM)'),
          h('table', { class: 'tbl' }, up.map((d) => h('tr', null, h('td', { class: 'dim' }, d.pos), h('td', null, d.name.toUpperCase()), h('td', { class: 'dim' }, 'AGE ' + d.age), h('td', { class: 'r' }, d.from + ' \u2192 ' + d.to), h('td', { class: 'green r' }, '+' + (d.to - d.from)))),
            down.map((d) => h('tr', null, h('td', { class: 'dim' }, d.pos), h('td', null, d.name.toUpperCase()), h('td', { class: 'dim' }, 'AGE ' + d.age), h('td', { class: 'r' }, d.from + ' \u2192 ' + d.to), h('td', { class: 'red r' }, String(d.to - d.from))))),
          rep.retired.length ? h('h3', { style: { marginTop: '4px' } }, 'RETIRED') : null,
          rep.retired.map((r) => h('div', { class: 'dim' }, r.pos + ' ' + r.name.toUpperCase() + ' (AGE ' + r.age + ', ' + r.ovr + ' OVR)'))));
      foot = UI.btn('CONTINUE TO RE-SIGNING \u25b6', () => nextStep(lg), 'btn-go');
    } else if (step === 'resign') {
      const exp = Se.expiring(lg, t).sort((a, b) => b.ovr - a.ovr);
      const rows = exp.map((p) => {
        const ask = P.askingSalary(p, lg);
        return h('tr', null, h('td', { class: 'dim' }, p.pos), h('td', { class: 'click', onclick: () => UI.playerCard(p) }, P.name(p).toUpperCase()), h('td', { class: 'dim' }, 'AGE ' + p.age),
          h('td', { class: 'r ' + UI.ovrCls(p.ovr) }, String(p.ovr)), h('td', null, UI.stars(P.stars(p.pot))), h('td', null, UI.bar(p.mor)), h('td', { class: 'r gold' }, UI.money(ask)),
          h('td', null, ...[1, 2, 3, 4].filter((y) => p.age < 31 || y <= 2).map((y) => UI.btn(y + 'Y', () => {
            const why = Se.resign(lg, p, y);
            if (why) { UI.alert('RE-SIGN', P.name(p).toUpperCase() + ': ' + why + '.'); return; }
            UI.toast('RE-SIGNED ' + P.short(p).toUpperCase() + ' (' + y + ' YR)');
            PG.App.save(true);
            UI.refresh();
          }, 'btn-go'))));
      });
      body = h('div', { class: 'body' }, h('div', { class: 'panel col scroll grow' },
        h('h3', null, 'EXPIRING CONTRACTS (' + exp.length + ')'),
        exp.length ? h('table', { class: 'tbl' }, h('tr', null, ['POS', 'NAME', 'AGE', 'OVR', 'POT', 'MORALE', 'ASKING', 'OFFER YEARS'].map((x, i) => h('th', { class: i === 3 || i === 6 ? 'r' : '' }, x))), rows)
          : h('div', { class: 'dim' }, 'NO CONTRACTS ARE EXPIRING. YOUR ROSTER IS LOCKED UP.'),
        h('div', { class: 'dim' }, 'UNSIGNED PLAYERS BECOME FREE AGENTS WHEN YOU CONTINUE. UNHAPPY PLAYERS (LOW MORALE) REFUSE TO RE-SIGN.')));
      foot = UI.btn('CONTINUE TO THE DRAFT \u25b6', () => {
        if (exp.length) UI.confirm(exp.length + ' UNSIGNED PLAYER' + (exp.length > 1 ? 'S' : '') + ' WILL LEAVE. CONTINUE?', () => nextStep(lg), 'CONTINUE');
        else nextStep(lg);
      }, 'btn-go');
    } else if (step === 'draft') {
      const d = lg.draft;
      const st = UI.draftState || (UI.draftState = { pos: 'ALL' });
      const onClock = Se.draftOnClock(lg);
      const mine = onClock === lg.userTid;
      const done = onClock == null;
      const avail = d.prospects.map((id) => lg.players[id]).filter((p) => p && p.tid === -2 && (st.pos === 'ALL' || p.pos === st.pos))
        .map((p) => [p, Se.scouted(lg, p)]).sort((a, b) => b[1].est - a[1].est);
      const pick = (p) => {
        if (!mine) return;
        Se.draftPlayer(lg, lg.userTid, p);
        PG.Audio.play('cheer');
        UI.toast('YOU DRAFTED ' + p.pos + ' ' + P.short(p).toUpperCase());
        Se.simDraftToUser(lg);
        PG.App.save(true);
        UI.refresh();
      };
      const rows = avail.slice(0, 80).map(([p, s]) => h('tr', { class: 'click', onclick: () => UI.playerCard(p, mine ? [['DRAFT', () => pick(p), 'btn-go']] : []) },
        h('td', { class: 'dim' }, p.pos), h('td', null, P.short(p).toUpperCase()), h('td', { class: 'dim' }, String(p.age)), h('td', { class: 'dim ellip', style: { maxWidth: '80px' } }, (p.col || '').toUpperCase()),
        h('td', { class: 'r gold' }, s.lo + '-' + s.hi), h('td', { class: 'c' }, s.pot), h('td', null, mine ? UI.btn('DRAFT', () => pick(p), 'btn-go') : '')));
      const recent = d.picks.slice(-12).reverse().map((pk) => {
        const p = lg.players[pk.pid], tm = lg.teams[pk.tid];
        return h('div', { class: pk.tid === lg.userTid ? 'gold' : '' }, '#' + pk.n + ' ' + tm.abbr + ' ' + (p ? p.pos + ' ' + P.short(p).toUpperCase() : ''));
      });
      const myPicks = d.order.map((tid, i) => [tid, i]).filter(([tid, i]) => tid === lg.userTid && i >= d.pick).map(([, i]) => 'R' + (Math.floor(i / 32) + 1) + ' #' + (i + 1));
      const sc = t.staff.SC;
      body = h('div', { class: 'body' },
        h('div', { class: 'col grow', style: { minWidth: 0 } },
          UI.tabs([['ALL', 'ALL'], ...P.POSITIONS.map((x) => [x, x])], st.pos, (k) => { st.pos = k; UI.refresh(); }),
          h('div', { class: 'panel scroll grow' }, h('table', { class: 'tbl' },
            h('tr', null, ['POS', 'NAME', 'AGE', 'COLLEGE', 'SCOUTED OVR', 'POT', ''].map((x, i) => h('th', { class: i === 4 ? 'r' : i === 5 ? 'c' : '' }, x))), rows))),
        h('div', { class: 'col', style: { width: '130px' } },
          h('div', { class: 'panel col' }, h('h3', null, done ? 'DRAFT COMPLETE' : 'ON THE CLOCK'),
            done ? h('div', { class: 'dim' }, 'ALL ' + d.order.length + ' PICKS ARE IN.') : h('div', { class: 'row' }, UI.chip(lg.teams[onClock]), h('span', null, 'PICK #' + (d.pick + 1) + ' (R' + (Math.floor(d.pick / 32) + 1) + ')')),
            h('div', { class: 'dim' }, 'YOUR PICKS: ' + (myPicks.join(', ') || 'NONE LEFT')),
            h('div', { class: 'dim' }, 'SCOUT: ' + (sc ? sc.stars : 1) + '\u2605 (BETTER SCOUTS = TIGHTER RANGES)'),
            !done && !mine ? UI.btn('SIM TO MY PICK', () => { Se.simDraftToUser(lg); PG.App.save(true); UI.refresh(); }, 'btn-go') : null,
            !done ? UI.btn('AUTO-DRAFT REST', () => UI.confirm('LET YOUR SCOUTS MAKE THE REST OF YOUR PICKS?', () => { Se.simDraftToUser(lg, true); PG.App.save(true); UI.refresh(); }, 'AUTO-DRAFT')) : null),
          h('div', { class: 'panel col scroll grow' }, h('h3', null, 'RECENT PICKS'), recent)));
      if (mine) setTimeout(() => UI.toast("YOU'RE ON THE CLOCK!"), 50);
      foot = UI.btn('CONTINUE TO FREE AGENCY \u25b6', () => {
        if (!done) UI.confirm('FINISH THE DRAFT? YOUR REMAINING PICKS WILL BE MADE AUTOMATICALLY.', () => nextStep(lg), 'FINISH');
        else nextStep(lg);
      }, 'btn-go');
    } else {
      // Free agency: sign players, then start the next season.
      const ros = L.roster(lg, t);
      const thin = P.POSITIONS.filter((pos) => ros.filter((p) => p.pos === pos).length < P.STARTERS[pos] + (pos === 'K' ? 0 : 1));
      const prob = Se.userRosterProblem(lg);
      body = h('div', { class: 'body' }, h('div', { class: 'panel col grow' },
        h('h3', null, 'FREE AGENCY IS OPEN'),
        h('div', null, 'ROSTER ' + t.roster.length + '/' + P.ROSTER_MAX + ' \u2022 PAYROLL ' + UI.money(L.payroll(lg, t)) + ' \u2022 CAP SPACE ', h('span', { class: L.capSpace(lg, t) < 0 ? 'red' : 'green' }, UI.money(L.capSpace(lg, t)))),
        h('div', { class: thin.length ? 'gold' : 'dim' }, thin.length ? 'THIN AT: ' + thin.join(', ') + '. EMPTY SPOTS ARE FILLED WITH UNDRAFTED ROOKIES IF YOU START THE SEASON.' : 'EVERY POSITION HAS DEPTH.'),
        prob ? h('div', { class: 'red' }, '! ' + prob) : null,
        h('div', { class: 'row', style: { marginTop: '4px' } },
          UI.btn('BROWSE FREE AGENTS', () => UI.go('fa', { from: 'offseason' }), 'btn-go'),
          UI.btn('ROSTER', () => UI.go('roster')),
          UI.btn('COACHING STAFF', () => UI.go('staff')),
          UI.btn('STATS & HISTORY', () => UI.go('history'))),
        h('div', { class: 'dim', style: { marginTop: '4px' } }, 'CPU TEAMS KEEP SIGNING PLAYERS WHEN THE SEASON STARTS. THE BEST FREE AGENTS GO FIRST.'),
        h('div', { class: 'col scroll grow', style: { marginTop: '4px' } }, h('h3', null, 'NEWS'), lg.news.slice(0, 12).map((n) => h('div', { class: 'dim' }, n)))));
      foot = UI.btn('START ' + (lg.year + 1) + ' SEASON \u25b6', () => {
        const pr = Se.userRosterProblem(lg);
        if (pr) { UI.alert('ROSTER PROBLEM', pr + '.'); return; }
        UI.confirm('START THE ' + (lg.year + 1) + ' SEASON?', () => {
          Se.startNewSeason(lg);
          UI.draftState = null;
          PG.App.bgKey = null;
          PG.App.save(true);
          PG.Audio.play('cheer');
          UI.go('hq');
          UI.toast('WELCOME TO THE ' + lg.year + ' SEASON!');
        }, 'START');
      }, 'btn-go btn-big');
    }
    return UI.screen(
      UI.topbar('OFFSEASON ' + lg.year, { back: false, right: [UI.btn('MENU', () => UI.go('settings', 'hq'))] }),
      stepBar(lg), body,
      h('div', { class: 'foot' }, h('span', { class: 'grow dim' }, 'SEASON ' + lg.seasonNum + ' \u2022 TITLES ' + (lg.userTitles || 0)), foot));
  });
})();
