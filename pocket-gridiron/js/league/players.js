// Player model: attributes, overall ratings, contracts, development.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U;

  const ATTRS = ['spd', 'str', 'agi', 'hnd', 'arm', 'acc', 'blk', 'tkl', 'cov', 'rsh', 'kpw', 'kac', 'awr'];
  const ATTR_NAMES = {
    spd: 'SPEED', str: 'STRENGTH', agi: 'AGILITY', hnd: 'HANDS', arm: 'ARM POWER', acc: 'ACCURACY',
    blk: 'BLOCKING', tkl: 'TACKLING', cov: 'COVERAGE', rsh: 'PASS RUSH', kpw: 'KICK POWER', kac: 'KICK ACCURACY', awr: 'AWARENESS',
  };
  const POSITIONS = ['QB', 'RB', 'WR', 'TE', 'OL', 'K', 'DL', 'LB', 'CB', 'S'];
  const OFFENSE = ['QB', 'RB', 'WR', 'TE', 'OL', 'K'];
  const DEFENSE = ['DL', 'LB', 'CB', 'S'];
  const POS_NAMES = {
    QB: 'QUARTERBACK', RB: 'RUNNING BACK', WR: 'WIDE RECEIVER', TE: 'TIGHT END', OL: 'OFFENSIVE LINE',
    K: 'KICKER', DL: 'DEFENSIVE LINE', LB: 'LINEBACKER', CB: 'CORNERBACK', S: 'SAFETY',
  };
  // Starters needed per position, and the roster size a team aims for.
  const STARTERS = { QB: 1, RB: 1, WR: 3, TE: 1, OL: 5, K: 1, DL: 4, LB: 3, CB: 2, S: 2 };
  const ROSTER_TARGET = { QB: 2, RB: 2, WR: 5, TE: 2, OL: 7, K: 1, DL: 6, LB: 4, CB: 4, S: 3 };
  const ROSTER_MAX = 40;
  const ROSTER_MIN = 30;

  const PROFILE = {
    QB: { spd: 55, str: 55, agi: 58, hnd: 45, arm: 75, acc: 75, blk: 20, tkl: 20, cov: 15, rsh: 15, kpw: 20, kac: 15, awr: 70 },
    RB: { spd: 82, str: 68, agi: 80, hnd: 62, arm: 25, acc: 20, blk: 45, tkl: 30, cov: 20, rsh: 20, kpw: 15, kac: 10, awr: 62 },
    WR: { spd: 85, str: 50, agi: 80, hnd: 78, arm: 25, acc: 20, blk: 35, tkl: 20, cov: 30, rsh: 15, kpw: 15, kac: 10, awr: 62 },
    TE: { spd: 68, str: 72, agi: 62, hnd: 70, arm: 20, acc: 15, blk: 68, tkl: 30, cov: 20, rsh: 20, kpw: 10, kac: 10, awr: 62 },
    OL: { spd: 45, str: 80, agi: 45, hnd: 30, arm: 15, acc: 10, blk: 78, tkl: 30, cov: 10, rsh: 30, kpw: 10, kac: 10, awr: 62 },
    K: { spd: 45, str: 40, agi: 45, hnd: 40, arm: 30, acc: 20, blk: 10, tkl: 20, cov: 10, rsh: 10, kpw: 78, kac: 76, awr: 60 },
    DL: { spd: 62, str: 80, agi: 58, hnd: 30, arm: 10, acc: 10, blk: 40, tkl: 70, cov: 20, rsh: 76, kpw: 10, kac: 10, awr: 60 },
    LB: { spd: 72, str: 70, agi: 66, hnd: 45, arm: 10, acc: 10, blk: 35, tkl: 76, cov: 62, rsh: 60, kpw: 10, kac: 10, awr: 66 },
    CB: { spd: 86, str: 50, agi: 82, hnd: 58, arm: 10, acc: 10, blk: 25, tkl: 58, cov: 78, rsh: 25, kpw: 10, kac: 10, awr: 62 },
    S: { spd: 80, str: 62, agi: 72, hnd: 55, arm: 10, acc: 10, blk: 30, tkl: 70, cov: 72, rsh: 35, kpw: 10, kac: 10, awr: 66 },
  };
  const WEIGHTS = {
    QB: { arm: 0.3, acc: 0.4, awr: 0.2, spd: 0.05, agi: 0.05 },
    RB: { spd: 0.3, agi: 0.25, str: 0.2, hnd: 0.1, awr: 0.15 },
    WR: { spd: 0.35, hnd: 0.35, agi: 0.2, awr: 0.1 },
    TE: { hnd: 0.3, blk: 0.3, str: 0.15, spd: 0.15, awr: 0.1 },
    OL: { blk: 0.55, str: 0.35, awr: 0.1 },
    K: { kpw: 0.5, kac: 0.5 },
    DL: { rsh: 0.45, str: 0.3, tkl: 0.15, spd: 0.1 },
    LB: { tkl: 0.35, cov: 0.2, spd: 0.2, rsh: 0.1, awr: 0.15 },
    CB: { cov: 0.45, spd: 0.35, agi: 0.1, hnd: 0.1 },
    S: { cov: 0.35, tkl: 0.25, spd: 0.25, awr: 0.15 },
  };
  const SAL_MULT = { QB: 1.35, RB: 0.7, WR: 1.0, TE: 0.75, OL: 0.8, K: 0.3, DL: 1.0, LB: 0.8, CB: 0.95, S: 0.75 };
  const NUM_RANGES = {
    QB: [[1, 19]], RB: [[20, 49]], WR: [[10, 19], [80, 89]], TE: [[80, 89], [40, 49]], OL: [[60, 79]],
    K: [[1, 19]], DL: [[90, 99], [50, 79]], LB: [[40, 59]], CB: [[20, 39]], S: [[20, 49]],
  };

  function calcOvr(r, pos) {
    const w = WEIGHTS[pos];
    let s = 0;
    for (const k in w) s += r[k] * w[k];
    return Math.round(U.clamp(s, 20, 99));
  }

  function stars(ovr) {
    return ovr >= 85 ? 5 : ovr >= 76 ? 4 : ovr >= 66 ? 3 : ovr >= 56 ? 2 : 1;
  }

  // Tune the weighted attributes so the overall lands near `target`.
  function fitRatings(r, pos, target) {
    const w = WEIGHTS[pos];
    for (let i = 0; i < 6; i++) {
      const diff = target - calcOvr(r, pos);
      if (Math.abs(diff) < 1) break;
      for (const k in w) r[k] = U.clamp(Math.round(r[k] + diff * (0.7 + Math.random() * 0.6)), 20, 99);
    }
    return r;
  }

  function genRatings(pos, target) {
    const prof = PROFILE[pos], w = WEIGHTS[pos];
    const r = {};
    for (const a of ATTRS) {
      if (w[a]) r[a] = U.clamp(Math.round(target + (prof[a] - 70) * 0.55 + U.gauss() * 6), 20, 99);
      else r[a] = U.clamp(Math.round(prof[a] * U.rnd(0.65, 1.0) + U.gauss() * 6), 15, 85);
    }
    return fitRatings(r, pos, target);
  }

  function salaryFor(ovr, age, pos) {
    const q = Math.max(0, (ovr - 48) / 47);
    let s = 0.75 + Math.pow(q, 2.6) * 34 * SAL_MULT[pos];
    if (age >= 31) s *= 1 - (age - 30) * 0.07;
    if (age <= 23) s *= 0.9;
    return Math.round(U.clamp(s, 0.75, 45) * 100) / 100;
  }

  function potFor(ovr, age) {
    const room = age <= 22 ? U.rnd(6, 22) : age <= 24 ? U.rnd(3, 16) : age <= 26 ? U.rnd(1, 9) : age <= 28 ? U.rnd(0, 4) : 0;
    return Math.round(U.clamp(ovr + room, ovr, 99));
  }

  function pickNumber(pos, used) {
    const ranges = NUM_RANGES[pos];
    for (let tries = 0; tries < 60; tries++) {
      const [a, b] = U.pick(ranges);
      const n = U.irnd(a, b);
      if (!used || !used.has(n)) return n;
    }
    for (let n = 1; n < 100; n++) if (!used.has(n)) return n;
    return 0;
  }

  const P = (PG.Players = {
    ATTRS, ATTR_NAMES, POSITIONS, OFFENSE, DEFENSE, POS_NAMES, STARTERS, ROSTER_TARGET, ROSTER_MAX, ROSTER_MIN, WEIGHTS,
    calcOvr, stars, salaryFor, pickNumber,

    create(league, pos, target, opts = {}) {
      const D = PG.Data;
      const age = opts.age != null ? opts.age : U.clamp(Math.round(26 + U.gauss() * 3.2), 21, 36);
      const r = genRatings(pos, target);
      const ovr = calcOvr(r, pos);
      const p = {
        id: league.nextPid++,
        fn: U.pick(D.FIRST), ln: U.pick(D.LAST),
        pos, age, num: 0, r, ovr,
        pot: opts.pot != null ? opts.pot : potFor(ovr, age),
        sal: 0, yrs: 0,
        mor: U.irnd(55, 85), cond: 100, inj: 0, injType: '',
        tid: opts.tid != null ? opts.tid : -1,
        skin: U.irnd(0, 4),
        exp: Math.max(0, age - 22 - U.irnd(0, 1)),
        draft: null,
        st: {}, car: {},
      };
      if (pos === 'K') { p.age = U.clamp(p.age + U.irnd(0, 4), 22, 40); }
      p.pot = Math.max(p.pot, p.ovr);
      p.sal = salaryFor(p.ovr, p.age, pos);
      p.yrs = U.irnd(1, 4);
      return p;
    },

    // Draft prospects carry hidden true ratings; scouting reveals a range.
    createProspect(league, pos) {
      const D = PG.Data;
      const age = U.irnd(21, 23);
      const tier = Math.random();
      const target = tier < 0.04 ? U.irnd(70, 78) : tier < 0.2 ? U.irnd(62, 70) : tier < 0.55 ? U.irnd(54, 63) : U.irnd(44, 56);
      const p = P.create(league, pos, target, { age, tid: -2 });
      p.pot = Math.round(U.clamp(p.ovr + U.rnd(4, 30) * (tier < 0.2 ? 1.1 : 0.9), p.ovr + 2, 99));
      p.exp = 0;
      p.col = U.pick(D.COLLEGES);
      p.noise = Math.round(U.gauss() * 6); // scouting error, revealed fully once drafted
      p.sal = 0; p.yrs = 0;
      return p;
    },

    name(p) { return p.fn + ' ' + p.ln; },
    short(p) { return p.fn[0] + '. ' + p.ln; },

    // Value used for AI decisions: current ability plus a bit of youth upside.
    value(p) {
      const upside = Math.max(0, p.pot - p.ovr) * (p.age <= 24 ? 0.5 : p.age <= 27 ? 0.25 : 0);
      const agePen = p.age >= 31 ? (p.age - 30) * 2.2 : 0;
      return p.ovr + upside - agePen;
    },

    // Effective rating multiplier from condition and morale (used by sim and engine).
    formFactor(p) {
      return (0.86 + 0.14 * (p.cond / 100)) * (0.96 + 0.06 * (p.mor / 100));
    },

    askingSalary(p, league) {
      let s = salaryFor(p.ovr, p.age, p.pos);
      if (p.mor < 40) s *= 1.15;
      if (p.mor > 80) s *= 0.95;
      return Math.round(s * 100) / 100;
    },

    // Yearly development. staffBonus: -2..+2 from coaches.
    progress(p, staffBonus = 0, starter = false) {
      const a = p.age;
      let d;
      if (a <= 22) d = U.rnd(2, 7);
      else if (a <= 24) d = U.rnd(1, 5.5);
      else if (a <= 26) d = U.rnd(-0.5, 3.5);
      else if (a <= 29) d = U.rnd(-1.5, 1.5);
      else if (a <= 31) d = U.rnd(-3.5, 0.5);
      else if (a <= 33) d = U.rnd(-5, -1);
      else d = U.rnd(-7, -2);
      if (d > 0) {
        d += staffBonus * 0.6 + (starter ? 0.8 : 0);
        const room = p.pot - p.ovr;
        if (room <= 0) d = U.rnd(-0.5, 0.8); else d = Math.min(d, room + 1);
      } else d += staffBonus * 0.3;
      const before = p.ovr;
      const w = WEIGHTS[p.pos];
      for (const k of ATTRS) {
        let delta = w[k] ? d * U.rnd(0.6, 1.4) : U.rnd(-1, 1);
        if (k === 'spd' && a >= 29) delta -= U.rnd(0.5, 2.5);
        p.r[k] = U.clamp(Math.round(p.r[k] + delta), 15, 99);
      }
      p.ovr = calcOvr(p.r, p.pos);
      if (p.ovr > p.pot) p.pot = p.ovr;
      return p.ovr - before;
    },

    // A sensible probability that a player retires this offseason.
    retireChance(p) {
      const lim = p.pos === 'K' ? 37 : p.pos === 'QB' ? 35 : 32;
      if (p.age < lim - 1) return p.ovr < 50 && p.age >= 29 ? 0.25 : 0;
      let c = (p.age - lim + 2) * 0.16;
      if (p.ovr >= 80) c *= 0.5;
      if (p.ovr < 60) c += 0.25;
      if (p.age >= lim + 6) c = 1;
      return U.clamp(c, 0, 1);
    },

    addStat(p, key, v, line) {
      if (line) line[key] = (line[key] || 0) + v;
    },
  });
})();
