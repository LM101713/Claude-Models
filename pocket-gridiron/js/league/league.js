// League creation, rosters, depth charts, lineups, schedule and standings.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, P = PG.Players;

  const CAP = 220; // $M salary cap
  const STAFF_BUDGET = 24; // $M for coaching staff
  const STAFF_ROLES = ['OC', 'DC', 'ST', 'TR', 'SC'];
  const STAFF_NAMES = {
    OC: 'OFFENSIVE COORDINATOR', DC: 'DEFENSIVE COORDINATOR', ST: 'SPECIAL TEAMS COACH',
    TR: 'HEAD TRAINER', SC: 'HEAD SCOUT',
  };
  const STAFF_DESC = {
    OC: 'BOOSTS OFFENSE IN SIMS, OFFENSIVE PLAYER GROWTH AND RECEIVER ROUTE SPEED IN PLAY',
    DC: 'BOOSTS YOUR SIMULATED DEFENSE AND DEFENSIVE PLAYER GROWTH',
    ST: 'IMPROVES KICKER ACCURACY, KICK COVERAGE AND RETURNS',
    TR: 'SHORTER INJURIES, FASTER CONDITION RECOVERY',
    SC: 'MORE ACCURATE DRAFT PROSPECT RATINGS',
  };

  const L = (PG.League = {
    CAP, STAFF_BUDGET, STAFF_ROLES, STAFF_NAMES, STAFF_DESC,

    create(opts) {
      const D = PG.Data;
      const league = {
        version: 1,
        year: opts.year || 2027,
        seasonNum: 1,
        phase: 'regular', // regular | playoffs | offseason
        offStep: null, // summary | resign | draft | fa
        week: 0,
        userTid: opts.userTid,
        difficulty: opts.difficulty || 'normal',
        qLen: opts.qLen || 300,
        coach: U.sanitize(opts.coach || 'Coach', 18) || 'Coach',
        nextPid: 1,
        nextCid: 1,
        teams: [],
        players: {},
        fa: [],
        schedule: [],
        po: null,
        draft: null,
        history: [],
        records: { season: {}, game: {} },
        news: [],
        userTitles: 0,
        coachPool: [],
      };
      D.TEAMS.forEach((def, i) => {
        const t = {
          id: i, city: def[0], name: def[1], abbr: def[2], c1: def[3], c2: def[4],
          conf: Math.floor(i / 16), div: Math.floor((i % 16) / 4),
          roster: [], depth: {}, staff: {},
          rec: L.blankRec(), ts: {}, hist: [],
        };
        league.teams.push(t);
      });
      if (opts.custom) {
        const t = league.teams[opts.userTid];
        Object.assign(t, opts.custom);
      }
      // Rosters: each team gets a strength tier so the league has good and bad teams.
      league.teams.forEach((t) => {
        let tier = U.rnd(62, 76);
        if (t.id === opts.userTid) tier = opts.difficulty === 'easy' ? 71 : opts.difficulty === 'hard' ? 63 : 67;
        L.fillRoster(league, t, tier, true);
        STAFF_ROLES.forEach((role) => { t.staff[role] = L.createCoach(league, role, U.irnd(1, 4)); });
        L.fitCap(league, t);
        L.autoDepth(league, t);
      });
      for (let i = 0; i < 70; i++) {
        const pos = U.weighted(P.POSITIONS, (p) => P.ROSTER_TARGET[p]);
        const pl = P.create(league, pos, U.irnd(48, 66));
        pl.yrs = 1;
        L.addPlayer(league, pl);
        league.fa.push(pl.id);
      }
      L.refreshCoachPool(league);
      league.schedule = L.makeSchedule(league);
      league.news.unshift('WELCOME, COACH ' + league.coach.toUpperCase() + '. THE ' + league.year + ' SEASON BEGINS!');
      return league;
    },

    blankRec() { return { w: 0, l: 0, t: 0, pf: 0, pa: 0, dw: 0, dl: 0, dt: 0, cw: 0, cl: 0, ct: 0, strk: 0 }; },

    addPlayer(league, p) { league.players[p.id] = p; return p; },
    pl(league, id) { return league.players[id]; },
    team(league, tid) { return league.teams[tid]; },
    user(league) { return league.teams[league.userTid]; },
    teamName(t) { return t.city + ' ' + t.name; },
    roster(league, t) { return t.roster.map((id) => league.players[id]).filter(Boolean); },

    fillRoster(league, t, tier, initial) {
      const used = new Set(L.roster(league, t).map((p) => p.num));
      for (const pos of P.POSITIONS) {
        const have = L.roster(league, t).filter((p) => p.pos === pos).length;
        for (let i = have; i < P.ROSTER_TARGET[pos]; i++) {
          const starter = i < P.STARTERS[pos];
          const target = Math.round(U.clamp(tier + (starter ? 4 : -8) + U.gauss() * 6 - (pos === 'K' ? 2 : 0), 40, 92));
          const p = P.create(league, pos, target, { tid: t.id });
          p.num = P.pickNumber(pos, used); used.add(p.num);
          if (initial) p.yrs = U.irnd(1, 4);
          L.addPlayer(league, p);
          t.roster.push(p.id);
        }
      }
    },

    payroll(league, t) { return U.sum(L.roster(league, t), (p) => p.sal) + (t.dead || 0); },
    capSpace(league, t) { return CAP - L.payroll(league, t); },
    staffPayroll(t) { return U.sum(STAFF_ROLES, (r) => (t.staff[r] ? t.staff[r].sal : 0)); },

    fitCap(league, t) {
      const pay = L.payroll(league, t);
      if (pay > CAP * 0.94) {
        const f = (CAP * 0.9) / pay;
        L.roster(league, t).forEach((p) => { p.sal = Math.max(0.75, Math.round(p.sal * f * 100) / 100); });
      }
    },

    // Depth chart: ordered player ids per position. Injured players sink to the bottom.
    autoDepth(league, t) {
      const ros = L.roster(league, t);
      t.depth = {};
      for (const pos of P.POSITIONS) {
        t.depth[pos] = ros.filter((p) => p.pos === pos)
          .sort((a, b) => (a.inj > 0) - (b.inj > 0) || b.ovr * P.formFactor(b) - a.ovr * P.formFactor(a))
          .map((p) => p.id);
      }
    },

    // Keep depth chart consistent with the roster without reordering the user's choices.
    syncDepth(league, t) {
      const ros = L.roster(league, t);
      const ids = new Set(t.roster);
      for (const pos of P.POSITIONS) {
        const cur = (t.depth[pos] || []).filter((id) => ids.has(id) && league.players[id].pos === pos);
        ros.filter((p) => p.pos === pos && !cur.includes(p.id)).sort((a, b) => b.ovr - a.ovr).forEach((p) => cur.push(p.id));
        t.depth[pos] = cur;
      }
    },

    // Who actually plays: healthy players by depth order, with sensible fallbacks.
    lineup(league, t) {
      L.syncDepth(league, t);
      const FALLBACK = {
        QB: ['RB', 'WR'], RB: ['WR', 'TE'], WR: ['TE', 'RB', 'CB'], TE: ['WR', 'OL'], OL: ['DL', 'TE'],
        K: ['QB', 'WR'], DL: ['LB', 'OL'], LB: ['DL', 'S'], CB: ['S', 'WR'], S: ['CB', 'LB'],
      };
      const used = new Set();
      const out = {};
      const healthy = (id) => { const p = league.players[id]; return p && p.inj <= 0 && !p.gameInj && !used.has(id); };
      const order = ['QB', 'K', 'RB', 'WR', 'TE', 'OL', 'DL', 'LB', 'CB', 'S'];
      for (const pos of order) {
        out[pos] = [];
        for (const id of t.depth[pos]) {
          if (out[pos].length >= P.STARTERS[pos]) break;
          if (healthy(id)) { out[pos].push(league.players[id]); used.add(id); }
        }
      }
      for (const pos of order) {
        for (const fb of FALLBACK[pos]) {
          if (out[pos].length >= P.STARTERS[pos]) break;
          for (const id of t.depth[fb]) {
            if (out[pos].length >= P.STARTERS[pos]) break;
            if (healthy(id)) { out[pos].push(league.players[id]); used.add(id); }
          }
        }
        while (out[pos].length < P.STARTERS[pos]) {
          // Emergency fill-in so a game can always be played.
          const temp = P.create({ nextPid: -999 }, pos, 42);
          temp.id = -1 - out[pos].length; temp.fn = 'Practice'; temp.ln = 'Squad'; temp.tid = t.id; temp.temp = true;
          out[pos].push(temp);
        }
      }
      return out;
    },

    starterIds(league, t) {
      const lu = L.lineup(league, t);
      const s = new Set();
      for (const pos in lu) lu[pos].forEach((p) => s.add(p.id));
      return s;
    },

    // Unit ratings used by the simulator (0-100 scale).
    unitRatings(league, t, lu) {
      lu = lu || L.lineup(league, t);
      const f = (p, k) => p.r[k] * P.formFactor(p);
      const avg = (arr, fn) => U.avg(arr, fn);
      const qb = lu.QB[0];
      const recv = [...lu.WR, ...lu.TE];
      const ol = lu.OL;
      const staff = t.staff || {};
      const st = (role) => (staff[role] ? staff[role].stars - 3 : 0);
      const pass = 0.42 * (qb.ovr * P.formFactor(qb)) + 0.33 * avg(recv, (p) => p.ovr * P.formFactor(p)) + 0.25 * avg(ol, (p) => f(p, 'blk'));
      const run = 0.45 * lu.RB[0].ovr * P.formFactor(lu.RB[0]) + 0.4 * avg(ol, (p) => (f(p, 'blk') + f(p, 'str')) / 2) + 0.15 * lu.TE[0].ovr;
      const pb = avg(ol, (p) => f(p, 'blk') * 0.7 + f(p, 'str') * 0.3);
      const cover = 0.6 * avg([...lu.CB, ...lu.S], (p) => f(p, 'cov') * 0.75 + f(p, 'spd') * 0.25) + 0.4 * avg(lu.LB, (p) => f(p, 'cov'));
      const rush = avg(lu.DL, (p) => f(p, 'rsh') * 0.7 + f(p, 'str') * 0.3);
      const runD = 0.55 * avg(lu.DL, (p) => (f(p, 'str') + f(p, 'tkl')) / 2) + 0.45 * avg(lu.LB, (p) => f(p, 'tkl'));
      const moraleAdj = (avg(L.roster(league, t), (p) => p.mor) - 60) * 0.04;
      return {
        pass: pass + st('OC') * 1.6 + moraleAdj,
        run: run + st('OC') * 1.2 + moraleAdj,
        pb: pb + moraleAdj,
        cover: cover + st('DC') * 1.6 + moraleAdj,
        rush: rush + st('DC') * 1.0 + moraleAdj,
        runD: runD + st('DC') * 1.2 + moraleAdj,
        kick: lu.K[0], kpw: lu.K[0].r.kpw, kac: lu.K[0].r.kac + st('ST') * 3,
        st: st('ST'),
      };
    },

    teamOvr(league, t) {
      const lu = L.lineup(league, t);
      const off = U.avg([...lu.QB, ...lu.QB, ...lu.RB, ...lu.WR, ...lu.TE, ...lu.OL], (p) => p.ovr);
      const def = U.avg([...lu.DL, ...lu.LB, ...lu.CB, ...lu.S], (p) => p.ovr);
      return { off: Math.round(off), def: Math.round(def), ovr: Math.round(off * 0.52 + def * 0.48) };
    },

    // ---- Coaching staff ----
    createCoach(league, role, starsN) {
      const D = PG.Data;
      starsN = U.clamp(starsN, 1, 5);
      return {
        id: league.nextCid++, role, fn: U.pick(D.COACH_FIRST), ln: U.pick(D.LAST),
        stars: starsN, age: U.irnd(34, 66),
        sal: Math.round((0.8 + starsN * starsN * 0.38 + U.rnd(-0.3, 0.3)) * 100) / 100,
      };
    },
    refreshCoachPool(league) {
      league.coachPool = [];
      for (const role of STAFF_ROLES) {
        for (let i = 0; i < 4; i++) league.coachPool.push(L.createCoach(league, role, U.weighted([1, 2, 3, 4, 5], (s) => [3, 5, 5, 3, 1.3][s - 1])));
      }
    },

    // ---- Schedule: 6 division games + 11 cross-division games = 17 weeks ----
    makeSchedule(league) {
      const weeks = [];
      const divTeams = (D) => [0, 1, 2, 3].map((k) => D * 4 + k);
      const RR = [[[0, 1], [2, 3]], [[0, 2], [1, 3]], [[0, 3], [1, 2]]];
      for (let pass = 0; pass < 2; pass++) {
        for (const round of RR) {
          const games = [];
          for (let D = 0; D < 8; D++) {
            const ts = divTeams(D);
            for (const [a, b] of round) {
              const home = pass === 0 ? ts[a] : ts[b], away = pass === 0 ? ts[b] : ts[a];
              games.push({ h: home, a: away });
            }
          }
          weeks.push(games);
        }
      }
      // Division-level round robin (circle method) over 8 divisions.
      const rounds = [];
      const units = [0, 1, 2, 3, 4, 5, 6, 7];
      for (let r = 0; r < 7; r++) {
        const pairs = [];
        for (let i = 0; i < 4; i++) pairs.push([units[i], units[7 - i]]);
        rounds.push(pairs);
        units.splice(1, 0, units.pop());
      }
      const s = league.seasonNum || 1;
      const pickR = [(s * 3) % 7, (s * 3 + 1) % 7, (s * 3 + 2) % 7];
      pickR.forEach((ri, idx) => {
        const shifts = idx === 2 ? U.shuffle([0, 1, 2, 3]).slice(0, 3) : [0, 1, 2, 3];
        for (const k of shifts) {
          const games = [];
          for (const [A, B] of rounds[ri]) {
            const ta = divTeams(A), tb = divTeams(B);
            for (let i = 0; i < 4; i++) {
              const x = ta[i], y = tb[(i + k) % 4];
              const homeA = (i + k + ri + s) % 2 === 0;
              games.push(homeA ? { h: x, a: y } : { h: y, a: x });
            }
          }
          weeks.push(games);
        }
      });
      U.shuffle(weeks);
      return weeks.map((games, w) => games.map((g, i) => ({ id: w * 100 + i, h: g.h, a: g.a, played: false, hs: 0, as: 0 })));
    },

    userGame(league) {
      if (league.phase === 'regular') {
        const wk = league.schedule[league.week];
        return wk ? wk.find((g) => g.h === league.userTid || g.a === league.userTid) || null : null;
      }
      if (league.phase === 'playoffs' && league.po) {
        return league.po.games.find((g) => g.round === league.po.round && !g.played && (g.h === league.userTid || g.a === league.userTid)) || null;
      }
      return null;
    },

    // ---- Standings ----
    winPct(r) { const g = r.w + r.l + r.t; return g ? (r.w + r.t * 0.5) / g : 0; },
    sortTeams(teams) {
      return teams.slice().sort((a, b) => L.winPct(b.rec) - L.winPct(a.rec)
        || L.winPct({ w: b.rec.dw, l: b.rec.dl, t: b.rec.dt }) - L.winPct({ w: a.rec.dw, l: a.rec.dl, t: a.rec.dt })
        || (b.rec.pf - b.rec.pa) - (a.rec.pf - a.rec.pa) || b.rec.pf - a.rec.pf || a.id - b.id);
    },
    division(league, conf, div) { return L.sortTeams(league.teams.filter((t) => t.conf === conf && t.div === div)); },
    confSeeds(league, conf) {
      const winners = [0, 1, 2, 3].map((d) => L.division(league, conf, d)[0]);
      const sortedW = L.sortTeams(winners);
      const rest = L.sortTeams(league.teams.filter((t) => t.conf === conf && !winners.includes(t)));
      return [...sortedW, ...rest.slice(0, 3)];
    },
    recStr(r) { return r.w + '-' + r.l + (r.t ? '-' + r.t : ''); },
  });
})();
