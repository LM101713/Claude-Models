// Team management: roster and depth chart, free agents, coaching staff.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, h = U.h, UI = PG.UI, L = PG.League, P = PG.Players, Se = PG.Season;

  const POS_TABS = [['ALL', 'ALL'], ...P.POSITIONS.map((p) => [p, p])];

  // Offer a contract: years buttons and the asking price.
  function contractOffer(title, p, ask, onYears, years = [1, 2, 3, 4]) {
    const lg = PG.App.league, t = L.user(lg);
    const body = h('div', { class: 'col' },
      h('div', null, P.name(p).toUpperCase() + ' (' + p.pos + ', ' + p.ovr + ' OVR, AGE ' + p.age + ')'),
      h('div', null, 'ASKING ', h('span', { class: 'gold' }, UI.money(ask) + ' PER YEAR')),
      h('div', { class: 'dim' }, 'YOUR CAP SPACE: ' + UI.money(L.capSpace(lg, t)) + '. CHOOSE THE CONTRACT LENGTH.'),
      p.age >= 31 ? h('div', { class: 'dim' }, 'VETERANS ONLY ACCEPT SHORT DEALS.') : null);
    const allowed = years.filter((y) => p.age < 31 || y <= 2);
    UI.modal(title, body, [['CANCEL', null], ...allowed.map((y) => [y + (y === 1 ? ' YEAR' : ' YEARS'), () => onYears(y), 'btn-go'])]);
  }

  function playerRow(lg, p, opts = {}) {
    const t = L.user(lg);
    const tags = [];
    if (opts.starter) tags.push(h('span', { class: 'tag st' }, 'ST'));
    if (p.inj > 0) tags.push(h('span', { class: 'tag inj' }, 'INJ ' + p.inj));
    if (p.yrs <= 0 && p.tid >= 0 && lg.phase === 'offseason') tags.push(h('span', { class: 'tag exp' }, 'EXP'));
    return h('tr', { class: 'click' + (opts.sel ? ' sel' : ''), onclick: opts.onclick },
      h('td', { class: 'dim' }, p.pos), h('td', { class: 'dim r' }, '#' + (p.num || '--')),
      h('td', { class: 'ellip', style: { maxWidth: '100px' } }, P.short(p).toUpperCase()), h('td', null, tags),
      h('td', { class: 'r ' + UI.ovrCls(p.ovr) }, String(p.ovr)), h('td', null, UI.stars(P.stars(p.ovr))),
      h('td', { class: 'r dim' }, String(p.age)),
      h('td', null, UI.bar(p.cond)), h('td', null, UI.bar(p.mor)),
      h('td', { class: 'r' }, UI.money(p.sal)), h('td', { class: 'r dim' }, p.yrs + 'Y'),
      opts.extra || null);
  }

  // ---------- roster / depth chart ----------
  UI.register('roster', (arg) => {
    const lg = PG.App.league, t = L.user(lg);
    const st = UI.rosterState || (UI.rosterState = { pos: 'ALL' });
    UI.cur.back = () => UI.go('hq');
    L.syncDepth(lg, t);
    const starters = L.starterIds(lg, t);
    const list = [];
    const positions = st.pos === 'ALL' ? P.POSITIONS : [st.pos];
    for (const pos of positions) {
      const ids = t.depth[pos];
      list.push(h('tr', { class: 'grp' }, h('td', { colspan: 12 }, P.POS_NAMES[pos] + ' (' + ids.length + ') \u2022 ' + P.STARTERS[pos] + ' START')));
      ids.forEach((id, i) => {
        const p = lg.players[id];
        list.push(playerRow(lg, p, { starter: starters.has(id), onclick: () => card(p, i, ids) }));
      });
    }
    const move = (p, ids, i, j) => {
      if (j < 0 || j >= ids.length) return;
      ids.splice(i, 1); ids.splice(j, 0, p.id);
      PG.Audio.play('blip');
      UI.refresh();
    };
    const card = (p, i, ids) => {
      const acts = [];
      if (i > 0) acts.push(['\u25b2 DEPTH', () => { move(p, ids, i, i - 1); return true; }]);
      if (i < ids.length - 1) acts.push(['\u25bc DEPTH', () => { move(p, ids, i, i + 1); return true; }]);
      if (i >= P.STARTERS[p.pos]) acts.push(['MAKE STARTER', () => move(p, ids, i, 0), 'btn-go']);
      if (p.yrs <= 1 && lg.phase !== 'offseason') {
        acts.push(['EXTEND', () => {
          const ask = P.askingSalary(p, lg);
          if (p.mor < 25) { UI.alert('EXTENSION', P.name(p).toUpperCase() + ' IS UNHAPPY AND WANTS TO TEST FREE AGENCY.'); return; }
          contractOffer('CONTRACT EXTENSION', p, ask, (y) => {
            if (ask - p.sal > L.capSpace(lg, t) + 1e-6) { UI.alert('EXTENSION', 'NOT ENOUGH CAP SPACE.'); return; }
            p.sal = ask; p.yrs = y + p.yrs; p.mor = U.clamp(p.mor + 5, 0, 100);
            UI.toast(P.short(p).toUpperCase() + ' EXTENDED (' + p.yrs + ' YRS)');
            PG.App.save(true); UI.refresh();
          }, [1, 2, 3, 4]);
        }]);
      }
      acts.push(['RELEASE', () => {
        const why = Se.canRelease(lg, t, p);
        if (why) { UI.alert('RELEASE', why + '.'); return; }
        const dead = lg.phase === 'offseason' ? 0 : Math.round(p.sal * 50) / 100;
        UI.confirm('RELEASE ' + P.name(p).toUpperCase() + '?' + (dead ? ' YOU WILL TAKE ' + UI.money(dead) + ' IN DEAD CAP THIS SEASON.' : ''), () => {
          Se.release(lg, t, p);
          p.mor = U.clamp(p.mor - 10, 0, 100);
          UI.toast(P.short(p).toUpperCase() + ' RELEASED');
          PG.App.save(true); UI.refresh();
        }, 'RELEASE');
      }, 'btn-warn']);
      UI.playerCard(p, acts, { note: i < P.STARTERS[p.pos] ? 'STARTER (DEPTH ' + (i + 1) + ')' : 'BACKUP (DEPTH ' + (i + 1) + ')' });
    };
    const head = h('tr', null, ['POS', '#', 'NAME', '', 'OVR', '', 'AGE', 'COND', 'MORALE', 'SALARY', 'YRS'].map((x, i) => h('th', { class: [1, 4, 6, 9, 10].includes(i) ? 'r' : '' }, x)));
    const prob = Se.userRosterProblem(lg);
    return UI.screen(
      UI.topbar('ROSTER & DEPTH CHART'),
      UI.tabs(POS_TABS, st.pos, (k) => { st.pos = k; UI.refresh(); }),
      h('div', { class: 'body' }, h('div', { class: 'panel scroll grow' }, h('table', { class: 'tbl' }, head, list))),
      h('div', { class: 'foot' },
        h('span', { class: 'grow ' + (prob ? 'red' : 'dim') }, prob || 'CLICK A PLAYER TO SET THE DEPTH CHART, EXTEND OR RELEASE. ' + t.roster.length + '/' + P.ROSTER_MAX + ' PLAYERS, PAYROLL ' + UI.money(L.payroll(lg, t)) + ' OF ' + UI.money(L.CAP) + (t.dead ? ' (DEAD CAP ' + UI.money(t.dead) + ')' : '')),
        UI.btn('AUTO DEPTH', () => { L.autoDepth(lg, t); UI.toast('DEPTH CHART SORTED BY RATING'); UI.refresh(); })));
  });

  // ---------- free agents ----------
  UI.register('fa', (arg) => {
    const lg = PG.App.league, t = L.user(lg);
    const st = UI.faState || (UI.faState = { pos: 'ALL' });
    const backTo = arg && arg.from === 'offseason' ? 'offseason' : 'hq';
    UI.cur.back = () => UI.go(backTo);
    const pool = lg.fa.map((id) => lg.players[id]).filter((p) => p && (st.pos === 'ALL' || p.pos === st.pos))
      .sort((a, b) => P.value(b) - P.value(a));
    const sign = (p) => {
      const ask = P.askingSalary(p, lg);
      const why = Se.canSign(lg, t, p, ask);
      if (why) { UI.alert('CANNOT SIGN', why + '.'); return; }
      contractOffer('SIGN FREE AGENT', p, ask, (y) => {
        const w = Se.canSign(lg, t, p, ask);
        if (w) { UI.alert('CANNOT SIGN', w + '.'); return; }
        Se.sign(lg, t, p, ask, y);
        Se.news(lg, 'SIGNED ' + p.pos + ' ' + P.name(p).toUpperCase() + ' (' + y + ' YR, ' + UI.money(ask) + ')');
        PG.Audio.play('coin');
        UI.toast('SIGNED ' + P.short(p).toUpperCase());
        PG.App.save(true);
        UI.refresh();
      });
    };
    const have = (pos) => L.roster(lg, t).filter((p) => p.pos === pos).length;
    const rows = pool.slice(0, 120).map((p) => {
      const ask = P.askingSalary(p, lg);
      const r = playerRow(lg, Object.assign({}, p, { sal: ask }), { onclick: () => UI.playerCard(p, [['SIGN', () => { sign(p); }, 'btn-go']]) });
      r.lastChild.textContent = p.yrs + 'Y';
      r.appendChild(h('td', null, UI.btn('SIGN', () => sign(p), 'btn-go')));
      return r;
    });
    const head = h('tr', null, ['POS', '#', 'NAME', '', 'OVR', '', 'AGE', 'COND', 'MORALE', 'ASKING', '', ''].map((x, i) => h('th', { class: [1, 4, 6, 9].includes(i) ? 'r' : '' }, x)));
    const needs = P.POSITIONS.filter((pos) => have(pos) < P.STARTERS[pos] + (pos === 'K' ? 0 : 1)).join(' ');
    return UI.screen(
      UI.topbar('FREE AGENTS', { onBack: UI.cur.back }),
      UI.tabs(POS_TABS, st.pos, (k) => { st.pos = k; UI.refresh(); }),
      h('div', { class: 'body' }, h('div', { class: 'panel scroll grow' }, rows.length ? h('table', { class: 'tbl' }, head, rows) : h('div', { class: 'dim' }, 'NO FREE AGENTS AT THIS POSITION.'))),
      h('div', { class: 'foot' }, h('span', { class: 'grow dim' }, 'ROSTER ' + t.roster.length + '/' + P.ROSTER_MAX + ' \u2022 CAP SPACE ' + UI.money(L.capSpace(lg, t)) + (needs ? ' \u2022 THIN AT: ' + needs : ''))));
  });

  // ---------- coaching staff ----------
  UI.register('staff', () => {
    const lg = PG.App.league, t = L.user(lg);
    UI.cur.back = () => UI.go('hq');
    const spent = L.staffPayroll(t);
    const rows = [];
    for (const role of L.STAFF_ROLES) {
      const c = t.staff[role];
      rows.push(h('tr', { class: 'grp' }, h('td', { colspan: 5 }, L.STAFF_NAMES[role])));
      rows.push(h('tr', { class: 'me' }, h('td', null, (c.fn + ' ' + c.ln).toUpperCase()), h('td', null, UI.stars(c.stars)), h('td', { class: 'r dim' }, 'AGE ' + c.age), h('td', { class: 'r' }, UI.money(c.sal)), h('td', { class: 'dim' }, 'CURRENT')));
      for (const cand of lg.coachPool.filter((x) => x.role === role)) {
        const cost = spent - c.sal + cand.sal;
        const ok = cost <= L.STAFF_BUDGET + 1e-6;
        rows.push(h('tr', null, h('td', { class: 'dim' }, (cand.fn + ' ' + cand.ln).toUpperCase()), h('td', null, UI.stars(cand.stars)), h('td', { class: 'r dim' }, 'AGE ' + cand.age), h('td', { class: 'r' }, UI.money(cand.sal)),
          h('td', null, UI.btn('HIRE', () => {
            UI.confirm('HIRE ' + (cand.fn + ' ' + cand.ln).toUpperCase() + ' AS ' + L.STAFF_NAMES[role] + '? ' + (c.fn + ' ' + c.ln).toUpperCase() + ' WILL BE LET GO.', () => {
              t.staff[role] = cand;
              lg.coachPool = lg.coachPool.filter((x) => x !== cand);
              lg.coachPool.push(Object.assign({}, c, { stars: Math.max(1, c.stars) }));
              Se.news(lg, 'HIRED ' + L.STAFF_NAMES[role] + ' ' + (cand.fn + ' ' + cand.ln).toUpperCase());
              PG.App.save(true);
              UI.refresh();
            }, 'HIRE');
          }, ok ? 'btn-go' : '', { disabled: !ok }))));
      }
      rows.push(h('tr', null, h('td', { colspan: 5, class: 'dim', style: { whiteSpace: 'normal' } }, L.STAFF_DESC[role])));
    }
    return UI.screen(
      UI.topbar('COACHING STAFF'),
      h('div', { class: 'body' }, h('div', { class: 'panel scroll grow' }, h('table', { class: 'tbl' }, rows))),
      h('div', { class: 'foot' }, h('span', { class: 'grow dim' }, 'STAFF BUDGET ' + UI.money(spent) + ' OF ' + UI.money(L.STAFF_BUDGET) + ' (SEPARATE FROM THE PLAYER CAP). NEW CANDIDATES APPEAR EACH SEASON.')));
  });
})();
