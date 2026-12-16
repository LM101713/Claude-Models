// Play-by-play football simulator. Used for CPU-vs-CPU games, simulated user
// games, and the opponent's drives during a user-played game. It shares the
// game-state object and rules helpers (downs, scoring, clock) with the match.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, P = PG.Players, L = PG.League;
  const other = (s) => (s === 'H' ? 'A' : 'H');

  const S = (PG.Sim = {
    other,

    newGame(league, game, opts = {}) {
      const H = league.teams[game.h], A = league.teams[game.a];
      const sides = { H: S.side(league, H), A: S.side(league, A) };
      const userGame = H.id === league.userTid || A.id === league.userTid;
      const diffAdj = { easy: -6, normal: 0, hard: 4 }[league.difficulty] || 0;
      if (userGame) for (const k of ['H', 'A']) if (sides[k].t.id !== league.userTid) sides[k].adj += diffAdj;
      if (!game.neutral) sides.H.adj += 1.2;
      return {
        sides, qLen: league.qLen, q: 1, clock: league.qLen, poss: 'H', ballOn: 25, down: 1, toGo: 10,
        score: { H: 0, A: 0 }, to: { H: 3, A: 3 }, over: false, playoff: !!opts.playoff,
        box: { p: {}, t: { H: S.blankTeamBox(), A: S.blankTeamBox() }, scoring: [], qs: { H: [0, 0, 0, 0, 0], A: [0, 0, 0, 0, 0] } },
        injuries: [], firstRecv: null, needKick: null, freeKick: false, quarterOver: false,
        hid: H.id, aid: A.id,
      };
    },

    side(league, t) {
      const lu = L.lineup(league, t);
      return { t, lu, ur: L.unitRatings(league, t, lu), adj: 0 };
    },

    blankTeamBox() { return { fd: 0, py: 0, ry: 0, to: 0, plays: 0, pen: 0, sk: 0, top: 0 }; },

    line(g, p) {
      if (!p || p.temp) return {};
      return g.box.p[p.id] || (g.box.p[p.id] = { tid: p.tid });
    },
    add(g, p, key, v = 1) { if (!p || p.temp) return; const l = S.line(g, p); l[key] = (l[key] || 0) + v; },

    late(g) { return (g.q === 2 || g.q >= 4) && g.clock <= Math.min(120, g.qLen * 0.4); },
    tag(g, side) { return g.sides[side].t.abbr; },

    // ---------- clock ----------
    useClock(g, secs) {
      g.clock -= secs;
      if (g.poss) g.box.t[g.poss].top += secs;
      if (g.clock <= 0) { g.clock = 0; g.quarterOver = true; }
    },
    endQuarterIfNeeded(g) {
      if (!g.quarterOver || g.over) return null;
      g.quarterOver = false;
      if (g.q === 1 || g.q === 3) { g.q++; g.clock = g.qLen; return 'q'; }
      if (g.q === 2) {
        g.q = 3; g.clock = g.qLen; g.to = { H: 3, A: 3 };
        g.needKick = g.firstRecv; g.freeKick = false;
        return 'half';
      }
      // End of the 4th quarter or an overtime period.
      if (g.score.H === g.score.A && (g.q === 4 || g.playoff)) {
        g.q++; g.clock = Math.min(g.qLen, 600); g.to = { H: 2, A: 2 };
        const recv = U.chance(0.5) ? 'H' : 'A';
        g.needKick = other(recv); g.freeKick = false;
        return 'ot';
      }
      g.over = true;
      return 'end';
    },

    // ---------- scoring ----------
    score(g, side, pts, desc) {
      g.score[side] += pts;
      g.box.qs[side][Math.min(g.q, 5) - 1] += pts;
      g.box.scoring.push({ q: g.q, clock: g.clock, side, pts, desc, h: g.score.H, a: g.score.A });
      if (g.q >= 5 && g.score.H !== g.score.A) g.over = true; // sudden death
    },

    setPoss(g, side, ballOn) {
      g.poss = side; g.ballOn = U.clamp(Math.round(ballOn), 1, 99); g.down = 1; g.toGo = Math.min(10, 100 - g.ballOn);
    },

    // Applies a gain for the offense: first downs, touchdowns, safeties, turnover on downs.
    applyGain(g, yards) {
      const off = g.poss, def = other(off);
      const out = { td: false, safety: false, firstDown: false, downs: false };
      const spot = g.ballOn + yards;
      if (spot >= 100) {
        out.td = true;
        return out;
      }
      if (spot <= 0) {
        out.safety = true;
        S.score(g, def, 2, 'SAFETY');
        g.needKick = off; g.freeKick = true;
        return out;
      }
      g.ballOn = spot;
      if (yards >= g.toGo) {
        out.firstDown = true;
        g.down = 1; g.toGo = Math.min(10, 100 - g.ballOn);
        g.box.t[off].fd++;
      } else {
        g.down++; g.toGo -= yards;
        if (g.down > 4) {
          out.downs = true;
          S.setPoss(g, def, 100 - g.ballOn);
        }
      }
      return out;
    },

    // ---------- personnel picks ----------
    pickTarget(side, deep) {
      const lu = side.lu;
      const items = [
        [lu.WR[0], deep ? 0.32 : 0.26], [lu.WR[1], deep ? 0.25 : 0.2], [lu.WR[2], 0.14],
        [lu.TE[0], deep ? 0.12 : 0.18], [lu.RB[0], deep ? 0.03 : 0.14],
      ].filter((x) => x[0] && !x[0].gameInj);
      return U.weighted(items, (x) => x[1] * Math.pow(x[0].ovr / 70, 2))[0] || lu.WR[0];
    },
    pickRusher(side) {
      const lu = side.lu;
      const rb = lu.RB[0];
      if (rb && !rb.gameInj && U.chance(0.88)) return rb;
      return U.chance(0.5) ? lu.QB[0] : (lu.WR[0] || rb);
    },
    pickDef(side, kind) {
      const lu = side.lu;
      const W = {
        run: { DL: 0.3, LB: 0.45, S: 0.15, CB: 0.1 },
        short: { DL: 0.05, LB: 0.35, S: 0.25, CB: 0.35 },
        deep: { DL: 0, LB: 0.05, S: 0.5, CB: 0.45 },
        sack: { DL: 0.8, LB: 0.18, S: 0.02, CB: 0 },
        int: { DL: 0.02, LB: 0.12, S: 0.36, CB: 0.5 },
      }[kind];
      const key = kind === 'sack' ? 'rsh' : kind === 'int' ? 'cov' : 'tkl';
      const pool = [];
      for (const pos in W) for (const p of lu[pos] || []) if (!p.gameInj) pool.push([p, W[pos] / (lu[pos].length || 1) * (p.r[key] / 70)]);
      return (U.weighted(pool, (x) => x[1])[0]) || lu.LB[0];
    },

    maybeInjure(g, p, rate = 0.006) {
      if (!p || p.temp || p.gameInj || !U.chance(rate)) return null;
      return S.injure(g, p);
    },
    injure(g, p) {
      const D = PG.Data;
      const inj = U.weighted(D.INJURIES, (x) => [30, 22, 14, 10, 8, 7, 5, 4, 3, 2, 1.5][D.INJURIES.indexOf(x)]);
      const t = g.sides[g.sides.H.t.id === p.tid ? 'H' : 'A'].t;
      const tr = t.staff && t.staff.TR ? t.staff.TR.stars : 3;
      let weeks = U.irnd(inj[1], inj[2]);
      weeks = Math.max(1, Math.round(weeks * (1 - (tr - 3) * 0.12)));
      p.gameInj = true;
      const rec = { pid: p.id, tid: p.tid, weeks, type: inj[0], name: P.short(p), pos: p.pos };
      g.injuries.push(rec);
      return rec;
    },

    // ---------- special teams ----------
    kickoff(g, kickSide) {
      const recv = other(kickSide);
      const ks = g.sides[kickSide], rs = g.sides[recv];
      const free = g.freeKick;
      g.freeKick = false;
      const rec = { kind: 'kickoff', side: kickSide, q: g.q };
      const tb = free ? 0 : U.clamp(0.42 + (ks.ur.kpw - 70) * 0.012, 0.15, 0.8);
      g.poss = recv;
      if (U.chance(tb)) {
        S.setPoss(g, recv, 25);
        rec.desc = ks.ur.kick.ln.toUpperCase() + ' KICKOFF: TOUCHBACK';
        rec.touchback = true;
      } else {
        const returner = rs.lu.WR[2] || rs.lu.RB[0];
        let spot = Math.round(25 + U.gauss() * 7 + (rs.ur.st - ks.ur.st) * 1.5 + (free ? 12 : 0));
        if (U.chance(0.006 + rs.ur.st * 0.002)) spot = 100;
        if (spot >= 100) {
          rec.desc = 'KICKOFF RETURNED ALL THE WAY BY ' + P.short(returner).toUpperCase() + '! TOUCHDOWN!';
          S.add(g, returner, 'kry', 100);
          S.add(g, returner, 'krtd');
          rec.td = true;
          S.useClock(g, 12);
          S.score(g, recv, 6, 'KICK RETURN TD ' + P.short(returner).toUpperCase());
          rec.ret = 100;
          return rec;
        }
        spot = U.clamp(spot, 6, 60);
        S.add(g, returner, 'kry', spot);
        S.setPoss(g, recv, spot);
        rec.desc = 'KICKOFF RETURNED BY ' + P.short(returner).toUpperCase() + ' TO THE ' + S.yardStr(spot);
        rec.ret = spot;
        S.useClock(g, U.irnd(5, 7));
      }
      return rec;
    },

    yardStr(ballOn) {
      if (ballOn === 50) return '50';
      return ballOn < 50 ? 'OWN ' + ballOn : 'OPP ' + (100 - ballOn);
    },

    fgChance(dist, kpw, kac) {
      const maxD = 38 + kpw * 0.24;
      let p = 0.99 - Math.pow(Math.max(0, dist - 25), 1.5) * 0.003 * (1.7 - kac / 100);
      if (dist > maxD) p *= Math.max(0, 0.35 - (dist - maxD) * 0.08);
      return U.clamp(p, 0.01, 0.995);
    },
    fgRange(kpw) { return Math.round(38 + kpw * 0.24); },

    pat(g, side, forceTwo) {
      const sd = g.sides[side];
      const diff = g.score[side] - g.score[other(side)];
      const goTwo = forceTwo != null ? forceTwo : (g.q >= 4 && S.late(g) && [-2, -5, -10, 1, 5].includes(diff));
      const rec = { kind: 'pat', side, q: g.q };
      if (goTwo) {
        const ok = U.chance(U.clamp(0.46 + (sd.ur.pass + sd.adj - g.sides[other(side)].ur.cover) * 0.006, 0.3, 0.62));
        rec.two = true; rec.good = ok;
        rec.desc = ok ? 'TWO-POINT CONVERSION IS GOOD' : 'TWO-POINT ATTEMPT FAILS';
        if (ok) S.score(g, side, 2, '2PT CONVERSION');
      } else {
        const k = sd.ur.kick;
        const ok = U.chance(S.fgChance(33, sd.ur.kpw, sd.ur.kac) - 0.02);
        S.add(g, k, 'xpa'); if (ok) S.add(g, k, 'xpm');
        rec.good = ok;
        rec.desc = ok ? 'EXTRA POINT IS GOOD' : 'EXTRA POINT IS NO GOOD';
        if (ok) S.score(g, side, 1, 'XP ' + P.short(k).toUpperCase());
      }
      g.needKick = side; g.freeKick = false;
      return rec;
    },

    // ---------- play calling ----------
    decide(g) {
      const off = g.poss, sd = g.sides[off];
      const diff = g.score[off] - g.score[other(off)];
      const late = S.late(g);
      const fgDist = 117 - g.ballOn;
      const maxFG = S.fgRange(sd.ur.kpw);
      const final = g.q >= 4;
      if (final && diff > 0 && g.clock <= 38 * (5 - g.down) && g.to[other(off)] === 0) return 'kneel';
      if (final && diff > 0 && g.clock <= 40 && g.down < 4) return 'kneel';
      const lastPlay = (g.q === 2 || g.q >= 4) && g.clock <= 8;
      if (lastPlay && fgDist <= maxFG + 3 && (g.q === 2 || (diff <= 0 && diff >= -3))) return 'fg';
      if (g.down === 4) {
        const desperate = final && late && diff < 0;
        if (g.q >= 5 && fgDist <= maxFG) return 'fg';
        if (desperate && (diff < -3 || fgDist > maxFG)) return U.chance(0.75) ? 'pass' : 'run';
        if (fgDist <= maxFG) {
          if (g.toGo <= 1 && g.ballOn >= 60 && g.ballOn < 95 && U.chance(0.25)) return U.chance(0.5) ? 'run' : 'pass';
          return 'fg';
        }
        if (g.toGo <= 2 && g.ballOn >= 45 && U.chance(0.45)) return U.chance(0.6) ? 'run' : 'pass';
        if (g.ballOn >= 60 && g.toGo <= 4 && U.chance(0.4)) return 'pass';
        return 'punt';
      }
      let passP = 0.56;
      if (g.down === 3) passP = g.toGo >= 7 ? 0.87 : g.toGo <= 2 ? 0.35 : 0.66;
      else if (g.down === 2 && g.toGo >= 8) passP = 0.68;
      else if (g.down === 1 && g.toGo <= 3 && g.ballOn >= 97) passP = 0.35;
      if (late && diff < 0) passP = Math.max(passP, 0.82);
      if (final && late && diff > 0) passP = 0.2;
      return U.chance(passP) ? 'pass' : 'run';
    },

    runoff(g, off) {
      const diff = g.score[off] - g.score[other(off)];
      if (S.late(g) && (diff < 0 || g.q === 2)) return U.irnd(3, 6);
      if (g.q >= 4 && S.late(g) && diff > 0) return U.irnd(22, 30);
      return U.irnd(12, 17);
    },

    // The defense calls a timeout late when it trails, to save clock.
    maybeDefTimeout(g, def) {
      const diff = g.score[def] - g.score[other(def)];
      if (g.q >= 4 && S.late(g) && diff < 0 && g.to[def] > 0) { g.to[def]--; return true; }
      return false;
    },

    // ---------- one scrimmage play ----------
    runPlay(g) {
      const off = g.poss, def = other(off);
      const O = g.sides[off], Dd = g.sides[def];
      const start = g.ballOn;
      const call = S.decide(g);
      const rec = { side: off, kind: call, start, down: g.down, toGo: g.toGo, q: g.q, clockStart: g.clock, yards: 0 };
      const tb = g.box.t[off];
      const qb = O.lu.QB[0];
      const oR = { pass: O.ur.pass + O.adj, run: O.ur.run + O.adj, pb: O.ur.pb + O.adj };
      const dR = { cover: Dd.ur.cover + Dd.adj, rush: Dd.ur.rush + Dd.adj, runD: Dd.ur.runD + Dd.adj };
      let stop = false, clock = U.irnd(4, 7), gained = 0;
      let turnover = false;

      if (call === 'kneel') {
        rec.desc = P.short(qb).toUpperCase() + ' TAKES A KNEE';
        gained = -1;
        S.add(g, qb, 'ra'); S.add(g, qb, 'ry', -1);
        clock = 2;
        const res = S.applyGain(g, gained);
        Object.assign(rec, res, { yards: gained, end: g.ballOn });
        S.useClock(g, clock + (g.to[def] > 0 && S.maybeDefTimeout(g, def) ? 0 : 38));
        rec.clock = g.clock;
        return rec;
      }

      if (call === 'punt') {
        const k = O.ur.kick;
        const gross = Math.round(U.clamp(44 + (O.ur.kpw - 75) * 0.22 + U.gauss() * 6, 25, 70));
        const land = start + gross;
        S.add(g, k, 'pnt'); S.add(g, k, 'pnty', Math.min(gross, 100 - start));
        if (land >= 100) {
          S.setPoss(g, def, 20);
          rec.desc = P.short(k).toUpperCase() + ' PUNTS ' + (100 - start) + ' YDS: TOUCHBACK';
        } else {
          let ret = U.chance(0.38) ? 0 : Math.max(0, Math.round(U.gauss() * 5 + 7 + (Dd.ur.st - O.ur.st)));
          if (U.chance(0.004)) ret = land; // punt return touchdown
          const recvSpot = 100 - land + ret;
          if (recvSpot >= 100) {
            rec.desc = 'PUNT RETURNED FOR A TOUCHDOWN!';
            g.poss = def;
            S.useClock(g, 12);
            S.score(g, def, 6, 'PUNT RETURN TD');
            rec.td = true; rec.tdSide = def;
            rec.clock = g.clock;
            return rec;
          }
          S.setPoss(g, def, recvSpot);
          rec.desc = P.short(k).toUpperCase() + ' PUNTS ' + gross + ' YDS' + (ret ? ', RETURNED ' + ret : ', FAIR CATCH');
        }
        rec.change = true; rec.gross = gross;
        S.useClock(g, U.irnd(6, 9));
        rec.clock = g.clock;
        return rec;
      }

      if (call === 'fg') {
        const k = O.ur.kick;
        const dist = 117 - start;
        const ok = U.chance(S.fgChance(dist, O.ur.kpw, O.ur.kac + O.ur.st * 2));
        S.add(g, k, 'fga'); if (ok) S.add(g, k, 'fgm');
        rec.dist = dist; rec.good = ok;
        S.useClock(g, U.irnd(4, 6));
        if (ok) {
          rec.desc = dist + ' YD FIELD GOAL IS GOOD';
          S.score(g, off, 3, dist + ' YD FG ' + P.short(k).toUpperCase());
          g.needKick = off; g.freeKick = false;
        } else {
          rec.desc = dist + ' YD FIELD GOAL IS NO GOOD';
          const spot = start - 7;
          S.setPoss(g, def, spot > 80 ? 20 : 100 - spot);
          rec.change = true;
        }
        rec.clock = g.clock;
        return rec;
      }

      // Penalties (pre-snap or during the play).
      if (U.chance(0.065)) {
        const r = Math.random();
        if (r < 0.3) {
          const y = Math.min(5, start - 1); g.ballOn -= y; g.toGo += y;
          rec.desc = 'FALSE START, ' + S.tag(g, off) + ': 5 YD PENALTY'; rec.kind = 'penalty'; rec.yards = -y;
          clock = 0;
        } else if (r < 0.6) {
          const y = Math.min(10, Math.floor(start / 2)); g.ballOn -= y; g.toGo += y;
          rec.desc = 'HOLDING, ' + S.tag(g, off) + ': 10 YD PENALTY'; rec.kind = 'penalty'; rec.yards = -y;
          clock = 5;
        } else if (r < 0.8) {
          const y = Math.min(5, 99 - start); g.ballOn += y; g.toGo -= y;
          if (g.toGo <= 0) { g.down = 1; g.toGo = Math.min(10, 100 - g.ballOn); }
          rec.desc = 'OFFSIDE, ' + S.tag(g, def) + ': 5 YD PENALTY'; rec.kind = 'penalty'; rec.yards = y;
          clock = 0;
        } else {
          const y = Math.min(U.irnd(8, 30), 99 - start); g.ballOn += y;
          g.down = 1; g.toGo = Math.min(10, 100 - g.ballOn);
          rec.desc = 'PASS INTERFERENCE, ' + S.tag(g, def) + ': ' + y + ' YDS, AUTOMATIC FIRST DOWN'; rec.kind = 'penalty'; rec.yards = y;
          clock = 5;
        }
        g.box.t[off].pen++;
        S.useClock(g, clock);
        rec.end = g.ballOn; rec.clock = g.clock;
        return rec;
      }

      tb.plays++;
      if (call === 'pass') {
        const sackP = U.clamp(0.065 + (dR.rush - oR.pb) * 0.0022, 0.025, 0.14);
        const r = Math.random();
        if (r < sackP) {
          const sacker = S.pickDef(Dd, 'sack');
          gained = -Math.min(U.irnd(2, 9), start - 1 > 0 ? start + 1 : 1);
          S.add(g, sacker, 'sk'); S.add(g, sacker, 'tkl');
          g.box.t[def].sk++;
          rec.kind = 'sack'; rec.def = sacker.id; rec.carrier = qb.id;
          if (U.chance(0.08)) {
            const lost = U.chance(0.55);
            rec.desc = P.short(qb).toUpperCase() + ' SACKED AND FUMBLES! ' + (lost ? 'RECOVERED BY ' + S.tag(g, def) : S.tag(g, off) + ' RECOVERS');
            if (lost) {
              turnover = true; tb.to++;
              S.add(g, qb, 'fum');
              const spot = Math.max(1, start + gained);
              S.setPoss(g, def, 100 - spot);
              rec.change = true; rec.fumble = true; rec.yards = gained; rec.end = spot;
              S.useClock(g, clock);
              S.maybeInjure(g, qb, 0.03);
              rec.clock = g.clock;
              return rec;
            }
          } else rec.desc = P.short(qb).toUpperCase() + ' SACKED BY ' + P.short(sacker).toUpperCase() + ' FOR ' + gained;
          S.maybeInjure(g, qb, 0.02);
        } else if (r < sackP + 0.045) {
          gained = Math.round(U.clamp(U.gauss() * 4 + 5 + (qb.r.spd - 60) * 0.06, -2, 40));
          gained = Math.min(gained, 100 - start);
          S.add(g, qb, 'ra'); S.add(g, qb, 'ry', gained);
          tb.ry += gained;
          rec.kind = 'run'; rec.carrier = qb.id; rec.scramble = true;
          rec.desc = P.short(qb).toUpperCase() + ' SCRAMBLES FOR ' + gained + ' YDS';
          if (U.chance(0.25)) stop = S.late(g);
        } else {
          const roll = Math.random();
          const passBias = g.toGo >= 12 ? 0.12 : 0;
          const depth = roll < 0.55 - passBias ? 'short' : roll < 0.86 - passBias / 2 ? 'mid' : 'deep';
          const target = S.pickTarget(O, depth === 'deep');
          let air = depth === 'short' ? U.irnd(-1, 8) : depth === 'mid' ? U.irnd(9, 18) : U.irnd(19, 45);
          air = Math.min(air, 100 - start + 9);
          let comp = 0.61 + (oR.pass - dR.cover) * 0.0075 + (depth === 'short' ? 0.08 : depth === 'mid' ? -0.08 : -0.27);
          comp *= 0.85 + 0.15 * (target.r.hnd / 80);
          comp = U.clamp(comp, 0.15, 0.9);
          const intP = U.clamp(0.027 + (dR.cover - oR.pass) * 0.0009, 0.01, 0.055) * (depth === 'deep' ? 1.8 : depth === 'mid' ? 1.1 : 0.6);
          S.add(g, qb, 'pa'); S.add(g, target, 'tgt');
          rec.passer = qb.id; rec.target = target.id; rec.air = air; rec.depth = depth;
          const r2 = Math.random();
          if (r2 < intP) {
            const picker = S.pickDef(Dd, 'int');
            S.add(g, qb, 'pint'); S.add(g, picker, 'int');
            turnover = true; tb.to++;
            const catchSpot = start + air;
            let ret = Math.max(0, Math.round(U.gauss() * 9 + 8));
            rec.kind = 'int'; rec.def = picker.id; rec.change = true;
            if (catchSpot >= 100 && ret < 5) {
              S.setPoss(g, def, 20);
              rec.desc = 'INTERCEPTED IN THE END ZONE BY ' + P.short(picker).toUpperCase() + ': TOUCHBACK';
            } else if (U.chance(0.035) || 100 - catchSpot + ret >= 100) {
              rec.desc = 'INTERCEPTED BY ' + P.short(picker).toUpperCase() + ' AND RETURNED FOR A TOUCHDOWN!';
              g.poss = def;
              S.useClock(g, clock + 3);
              S.score(g, def, 6, 'INT RETURN TD ' + P.short(picker).toUpperCase());
              rec.td = true; rec.tdSide = def; rec.end = 0;
              rec.clock = g.clock;
              return rec;
            } else {
              const spot = U.clamp(100 - catchSpot + ret, 1, 99);
              S.setPoss(g, def, spot);
              rec.desc = 'INTERCEPTED BY ' + P.short(picker).toUpperCase() + ', RETURNED ' + ret + ' YDS';
            }
            rec.yards = 0; rec.end = Math.min(99, catchSpot);
            S.useClock(g, clock);
            rec.clock = g.clock;
            return rec;
          } else if (r2 < intP + comp) {
            let yac = depth === 'short' ? Math.max(0, U.gauss() * 3.5 + 3.5) : depth === 'mid' ? Math.max(0, U.gauss() * 3 + 2.5) : Math.max(0, U.gauss() * 4 + 2);
            yac += (target.r.spd - 75) * 0.05;
            if (U.chance(0.045 + (oR.pass - dR.cover) * 0.001)) yac += U.irnd(10, 45);
            gained = Math.round(Math.max(air, air + yac));
            gained = Math.min(gained, 100 - start);
            S.add(g, qb, 'pc'); S.add(g, qb, 'py', gained);
            S.add(g, target, 'rec'); S.add(g, target, 'recy', gained);
            tb.py += gained;
            rec.kind = 'pass'; rec.carrier = target.id;
            const tk = S.pickDef(Dd, depth === 'deep' ? 'deep' : 'short');
            if (start + gained < 100) { S.add(g, tk, 'tkl'); rec.def = tk.id; }
            rec.desc = P.short(qb).toUpperCase() + ' PASS TO ' + P.short(target).toUpperCase() + ' FOR ' + gained + ' YDS';
            if (U.chance(0.18)) { stop = true; rec.oob = true; rec.desc += ' (OUT OF BOUNDS)'; }
            S.maybeInjure(g, target, 0.004);
            if (U.chance(0.006) && start + gained < 100) {
              turnover = true; tb.to++;
              S.add(g, target, 'fum');
              const spot = start + gained;
              rec.desc += ', FUMBLE! RECOVERED BY ' + S.tag(g, def);
              S.setPoss(g, def, 100 - spot);
              rec.change = true; rec.fumble = true; rec.yards = gained; rec.end = spot;
              S.useClock(g, clock);
              rec.clock = g.clock;
              return rec;
            }
          } else {
            rec.kind = 'incomplete';
            rec.desc = 'PASS INCOMPLETE, INTENDED FOR ' + P.short(target).toUpperCase();
            stop = true;
            gained = 0;
          }
        }
      } else {
        const rb = S.pickRusher(O);
        let y = 4.1 + (oR.run - dR.runD) * 0.07 + U.gauss() * 3.1;
        if (U.chance(0.1)) y -= U.irnd(1, 4);
        if (U.chance(0.04 + (oR.run - dR.runD) * 0.0012)) y += U.irnd(8, 50);
        y += (rb.r.spd - 75) * 0.03;
        gained = Math.round(U.clamp(y, -5, 100 - start));
        S.add(g, rb, 'ra'); S.add(g, rb, 'ry', gained);
        tb.ry += gained;
        rec.kind = 'run'; rec.carrier = rb.id;
        const tk = S.pickDef(Dd, 'run');
        if (start + gained < 100) { S.add(g, tk, 'tkl'); rec.def = tk.id; }
        rec.desc = P.short(rb).toUpperCase() + ' RUN FOR ' + gained + ' YDS';
        if (U.chance(0.12)) { stop = S.late(g); rec.oob = true; }
        S.maybeInjure(g, rb, 0.006);
        S.maybeInjure(g, tk, 0.002);
        if (U.chance(0.011) && start + gained < 100) {
          const lost = U.chance(0.55);
          if (lost) {
            turnover = true; tb.to++;
            S.add(g, rb, 'fum');
            const spot = Math.max(1, start + gained);
            rec.desc += ', FUMBLE! RECOVERED BY ' + S.tag(g, def);
            S.setPoss(g, def, 100 - spot);
            rec.change = true; rec.fumble = true; rec.yards = gained; rec.end = spot;
            S.useClock(g, clock);
            rec.clock = g.clock;
            return rec;
          }
        }
      }

      rec.yards = gained;
      const res = S.applyGain(g, gained);
      Object.assign(rec, res);
      rec.end = Math.min(100, Math.max(0, start + gained));
      if (res.td) {
        if (rec.kind === 'pass') S.add(g, qb, 'ptd');
        const who = Object.values(O.lu).flat().find((p) => p.id === rec.carrier);
        if (who) S.add(g, who, rec.kind === 'pass' ? 'rectd' : 'rtd');
        rec.desc += ', TOUCHDOWN!';
        S.useClock(g, clock);
        S.score(g, off, 6, (rec.kind === 'pass' ? 'TD PASS TO ' : 'TD RUN BY ') + (who ? P.short(who).toUpperCase() : ''));
        rec.tdSide = off;
        rec.clock = g.clock;
        return rec;
      }
      if (res.safety) { rec.desc += ', SAFETY!'; stop = true; }
      if (res.firstDown) rec.desc += ', FIRST DOWN';
      if (res.downs) { rec.desc += ', TURNOVER ON DOWNS'; rec.change = true; stop = true; }
      let used = clock;
      if (!stop && !turnover && !res.downs) {
        if (S.maybeDefTimeout(g, def)) rec.timeout = def;
        else used += S.runoff(g, off);
      }
      S.useClock(g, used);
      rec.clock = g.clock;
      return rec;
    },

    // Runs plays until the possession changes, a score happens, or the half/game ends.
    runDrive(g, maxPlays = 40) {
      const plays = [];
      const startPoss = g.poss;
      for (let i = 0; i < maxPlays && !g.over; i++) {
        const rec = S.runPlay(g);
        plays.push(rec);
        if (rec.td && rec.tdSide === startPoss && !g.over) plays.push(S.pat(g, startPoss));
        else if (rec.td) { g.needKick = rec.tdSide; g.freeKick = false; if (!g.over && rec.tdSide !== startPoss) plays.push(S.pat(g, rec.tdSide)); }
        const ev = S.endQuarterIfNeeded(g);
        if (ev) rec.event = ev;
        if (g.over || g.poss !== startPoss || g.needKick || ev === 'half' || ev === 'ot') break;
      }
      return plays;
    },

    coinToss(g) {
      g.firstRecv = U.chance(0.5) ? 'H' : 'A';
      g.needKick = other(g.firstRecv);
      return g.firstRecv;
    },

    // Fully simulates a game. Returns the result used by Season.applyResult.
    simGame(league, game, opts = {}) {
      const g = S.newGame(league, game, opts);
      g.leagueRef = league;
      S.coinToss(g);
      let guard = 0;
      while (!g.over && guard++ < 400) {
        if (g.needKick) {
          const k = g.needKick; g.needKick = null;
          const rec = S.kickoff(g, k);
          if (rec.td) { g.needKick = null; if (!g.over) S.pat(g, other(k)); }
          const ev = S.endQuarterIfNeeded(g);
          if (ev === 'end') break;
          continue;
        }
        S.runDrive(g);
      }
      return S.finalize(league, game, g);
    },

    finalize(league, game, g) {
      for (const k of ['H', 'A']) {
        for (const pos in g.sides[k].lu) for (const p of g.sides[k].lu[pos]) { if (!p.temp) S.line(g, p).gp = 1; delete p.gameInj; }
      }
      return { hs: g.score.H, as: g.score.A, box: g.box, injuries: g.injuries, ot: g.q >= 5 };
    },
  });
})();
