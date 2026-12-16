// Season flow: game results, weekly upkeep, playoffs, awards, records and the offseason.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, P = PG.Players, L = PG.League;

  const STAT_KEYS = ['gp', 'pa', 'pc', 'py', 'ptd', 'pint', 'ra', 'ry', 'rtd', 'rec', 'recy', 'rectd', 'tgt', 'tkl', 'sk', 'int',
    'fgm', 'fga', 'xpm', 'xpa', 'pnt', 'pnty', 'kry', 'krtd', 'fum'];
  const REC_GAME = { py: 'PASS YDS', ptd: 'PASS TD', ry: 'RUSH YDS', recy: 'REC YDS', rectd: 'REC TD', sk: 'SACKS', int: 'INTERCEPTIONS' };
  const REC_SEASON = { py: 'PASS YDS', ptd: 'PASS TD', ry: 'RUSH YDS', rtd: 'RUSH TD', recy: 'REC YDS', rec: 'RECEPTIONS', rectd: 'REC TD', sk: 'SACKS', int: 'INTERCEPTIONS', fgm: 'FIELD GOALS' };
  const ROUND_NAMES = ['WILD CARD', 'DIVISIONAL', 'CONFERENCE FINAL', PG.Data.FINAL_NAME];

  const Se = (PG.Season = {
    STAT_KEYS, REC_GAME, REC_SEASON, ROUND_NAMES,

    news(league, msg) {
      league.news.unshift(msg);
      if (league.news.length > 40) league.news.length = 40;
    },

    weekLabel(league) {
      if (league.phase === 'regular') return 'WEEK ' + (league.week + 1);
      if (league.phase === 'playoffs') return ROUND_NAMES[league.po.round];
      return 'OFFSEASON';
    },

    // ---------- results ----------
    applyResult(league, game, res) {
      game.played = true; game.hs = res.hs; game.as = res.as; game.ot = res.ot;
      const H = league.teams[game.h], A = league.teams[game.a];
      const isPO = league.phase === 'playoffs';
      if (!isPO) {
        const upd = (t, o, pf, pa) => {
          const r = t.rec;
          r.pf += pf; r.pa += pa;
          const sameDiv = t.conf === o.conf && t.div === o.div, sameConf = t.conf === o.conf;
          if (pf > pa) { r.w++; if (sameDiv) r.dw++; if (sameConf) r.cw++; r.strk = r.strk > 0 ? r.strk + 1 : 1; }
          else if (pf < pa) { r.l++; if (sameDiv) r.dl++; if (sameConf) r.cl++; r.strk = r.strk < 0 ? r.strk - 1 : -1; }
          else { r.t++; if (sameDiv) r.dt++; if (sameConf) r.ct++; r.strk = 0; }
        };
        upd(H, A, res.hs, res.as);
        upd(A, H, res.as, res.hs);
      }
      // Team stats.
      for (const [t, k, pf, pa] of [[H, 'H', res.hs, res.as], [A, 'A', res.as, res.hs]]) {
        const ts = t.ts;
        const b = res.box.t[k];
        for (const key in b) ts[key] = (ts[key] || 0) + b[key];
        ts.pts = (ts.pts || 0) + pf; ts.ptsA = (ts.ptsA || 0) + pa; ts.g = (ts.g || 0) + 1;
      }
      // Player stats, condition and records.
      for (const pid in res.box.p) {
        const p = league.players[pid];
        if (!p) continue;
        const line = res.box.p[pid];
        for (const k in line) {
          if (k === 'tid') continue;
          p.st[k] = (p.st[k] || 0) + line[k];
          p.car[k] = (p.car[k] || 0) + line[k];
        }
        if (line.gp) p.cond = U.clamp(p.cond - U.irnd(6, 13) - (['RB', 'WR', 'DL', 'CB'].includes(p.pos) ? 3 : 0), 35, 100);
        for (const k in REC_GAME) {
          if (line[k] && (!league.records.game[k] || line[k] > league.records.game[k].v)) {
            league.records.game[k] = { v: line[k], name: P.name(p), abbr: league.teams[p.tid] ? league.teams[p.tid].abbr : '', year: league.year };
          }
        }
      }
      for (const [t, pts] of [[H, res.hs], [A, res.as]]) {
        if (!league.records.game.pts || pts > league.records.game.pts.v) league.records.game.pts = { v: pts, name: L.teamName(t), abbr: t.abbr, year: league.year };
      }
      // Morale.
      for (const [t, won, lost] of [[H, res.hs > res.as, res.hs < res.as], [A, res.as > res.hs, res.as < res.hs]]) {
        const starters = L.starterIds(league, t);
        for (const p of L.roster(league, t)) {
          let d = won ? 2 : lost ? -2 : 0;
          if (starters.has(p.id)) d += 0.7;
          else if (p.ovr >= 72 && p.inj <= 0) d -= 1.2;
          p.mor = U.clamp(Math.round((p.mor + d) * 10) / 10, 0, 100);
        }
      }
      // Injuries.
      for (const inj of res.injuries) {
        const p = league.players[inj.pid];
        if (!p) continue;
        p.inj = Math.max(p.inj, inj.weeks + 1);
        p.injType = inj.type;
        if (p.tid === league.userTid) Se.news(league, 'INJURY: ' + p.pos + ' ' + P.name(p).toUpperCase() + ' (' + inj.type + ') OUT ' + inj.weeks + ' WK' + (inj.weeks > 1 ? 'S' : ''));
      }
      if (game.h === league.userTid || game.a === league.userTid) {
        const userHome = game.h === league.userTid;
        const us = userHome ? res.hs : res.as, them = userHome ? res.as : res.hs;
        const opp = league.teams[userHome ? game.a : game.h];
        Se.news(league, Se.weekLabel(league) + ': ' + (us > them ? 'WIN' : us < them ? 'LOSS' : 'TIE') + ' ' + us + '-' + them + (userHome ? ' VS ' : ' AT ') + opp.abbr + (res.ot ? ' (OT)' : ''));
      }
      if (isPO) Se.playoffGameDone(league, game);
    },

    simGameAndApply(league, game) {
      const res = PG.Sim.simGame(league, game, { playoff: league.phase === 'playoffs' });
      Se.applyResult(league, game, res);
      return res;
    },

    // Called after the user's game (or when the user has no game this week).
    finishWeek(league) {
      if (league.phase === 'regular') {
        for (const g of league.schedule[league.week]) if (!g.played) Se.simGameAndApply(league, g);
        Se.weeklyUpkeep(league);
        league.week++;
        if (league.week >= league.schedule.length) Se.startPlayoffs(league);
      } else if (league.phase === 'playoffs') {
        for (const g of league.po.games) if (g.round === league.po.round && !g.played) Se.simGameAndApply(league, g);
        Se.weeklyUpkeep(league);
        Se.advancePlayoffs(league);
      }
    },

    weeklyUpkeep(league) {
      for (const t of league.teams) {
        const tr = t.staff.TR ? t.staff.TR.stars : 3;
        for (const p of L.roster(league, t)) {
          if (p.inj > 0) { p.inj--; if (p.inj === 0) p.injType = ''; }
          p.cond = U.clamp(p.cond + 13 + (tr - 3) * 3, 0, 100);
        }
        if (t.id !== league.userTid) { Se.aiPatchRoster(league, t); L.autoDepth(league, t); }
        else L.syncDepth(league, t);
      }
      for (const id of league.fa) { const p = league.players[id]; if (p && p.inj > 0) { p.inj--; if (!p.inj) p.injType = ''; } }
    },

    // CPU teams sign a free agent when injuries leave a position short.
    aiPatchRoster(league, t) {
      const ros = L.roster(league, t);
      for (const pos of P.POSITIONS) {
        const healthy = ros.filter((p) => p.pos === pos && p.inj <= 0).length;
        if (healthy >= P.STARTERS[pos] || ros.length >= P.ROSTER_MAX) continue;
        const cand = league.fa.map((id) => league.players[id]).filter((p) => p && p.pos === pos && p.inj <= 0 && p.sal <= L.capSpace(league, t))
          .sort((a, b) => P.value(b) - P.value(a))[0];
        if (cand) Se.sign(league, t, cand, cand.sal, 1);
      }
    },

    // ---------- roster moves ----------
    sign(league, t, p, sal, yrs) {
      league.fa = league.fa.filter((id) => id !== p.id);
      p.tid = t.id; p.sal = Math.round(sal * 100) / 100; p.yrs = yrs;
      const used = new Set(L.roster(league, t).map((x) => x.num));
      if (!p.num || used.has(p.num)) p.num = P.pickNumber(p.pos, used);
      p.mor = Math.max(p.mor, 65);
      t.roster.push(p.id);
      L.syncDepth(league, t);
      if (t.id !== league.userTid && p.ovr >= 70) Se.news(league, t.abbr + ' SIGN ' + p.pos + ' ' + P.name(p).toUpperCase());
    },
    release(league, t, p) {
      t.roster = t.roster.filter((id) => id !== p.id);
      if (league.phase !== 'offseason') t.dead = (t.dead || 0) + Math.round(p.sal * 0.5 * 100) / 100;
      p.tid = -1;
      p.yrs = 1;
      p.sal = P.askingSalary(p, league);
      league.fa.push(p.id);
      L.syncDepth(league, t);
    },
    canRelease(league, t, p) {
      const n = L.roster(league, t).filter((x) => x.pos === p.pos).length;
      if (n <= P.STARTERS[p.pos]) return 'YOU NEED AT LEAST ' + P.STARTERS[p.pos] + ' ' + p.pos + (P.STARTERS[p.pos] > 1 ? 'S' : '');
      if (t.roster.length <= P.ROSTER_MIN) return 'ROSTER MINIMUM IS ' + P.ROSTER_MIN + ' PLAYERS';
      return null;
    },
    canSign(league, t, p, sal) {
      if (t.roster.length >= P.ROSTER_MAX) return 'ROSTER IS FULL (' + P.ROSTER_MAX + ')';
      if (sal > L.capSpace(league, t) + 1e-6) return 'NOT ENOUGH CAP SPACE';
      return null;
    },

    // ---------- playoffs ----------
    startPlayoffs(league) {
      league.phase = 'playoffs';
      const seeds = { 0: L.confSeeds(league, 0).map((t) => t.id), 1: L.confSeeds(league, 1).map((t) => t.id) };
      league.po = { round: 0, seeds, games: [], champion: null, runnerUp: null };
      for (const c of [0, 1]) {
        const s = seeds[c];
        for (const [hi, lo] of [[1, 6], [2, 5], [3, 4]]) Se.addPOGame(league, c, s[hi], s[lo], 0);
      }
      const ut = league.userTid;
      const inPO = seeds[0].includes(ut) || seeds[1].includes(ut);
      Se.news(league, inPO ? 'YOU MADE THE PLAYOFFS AS THE #' + (seeds[league.teams[ut].conf].indexOf(ut) + 1) + ' SEED!' : 'THE SEASON IS OVER: YOU MISSED THE PLAYOFFS.');
    },
    seedOf(league, tid) {
      const t = league.teams[tid];
      return league.po.seeds[t.conf].indexOf(tid) + 1;
    },
    addPOGame(league, conf, h, a, round, neutral = false) {
      league.po.games.push({ id: 9000 + league.po.games.length, h, a, round, conf, played: false, hs: 0, as: 0, neutral });
    },
    playoffGameDone(league, game) {
      const win = game.hs > game.as ? game.h : game.a;
      const lose = win === game.h ? game.a : game.h;
      game.w = win; game.l = lose;
      if (game.round === 3) { league.po.champion = win; league.po.runnerUp = lose; }
      if (win === league.userTid || lose === league.userTid) {
        Se.news(league, (win === league.userTid ? 'ADVANCED PAST ' : 'ELIMINATED BY ') + league.teams[win === league.userTid ? lose : win].abbr + ' IN THE ' + ROUND_NAMES[game.round]);
      }
    },
    advancePlayoffs(league) {
      const po = league.po;
      const cur = po.games.filter((g) => g.round === po.round);
      if (cur.some((g) => !g.played)) return;
      if (po.round === 3) { Se.startOffseason(league); return; }
      const winners = (c) => cur.filter((g) => g.conf === c).map((g) => g.w);
      const bySeed = (c, ids) => ids.slice().sort((a, b) => po.seeds[c].indexOf(a) - po.seeds[c].indexOf(b));
      po.round++;
      if (po.round === 1) {
        for (const c of [0, 1]) {
          const ids = bySeed(c, [po.seeds[c][0], ...winners(c)]);
          Se.addPOGame(league, c, ids[0], ids[3], 1);
          Se.addPOGame(league, c, ids[1], ids[2], 1);
        }
      } else if (po.round === 2) {
        for (const c of [0, 1]) { const ids = bySeed(c, winners(c)); Se.addPOGame(league, c, ids[0], ids[1], 2); }
      } else if (po.round === 3) {
        const a = winners(0)[0], b = winners(1)[0];
        const ta = league.teams[a], tb = league.teams[b];
        const aHome = L.winPct(ta.rec) >= L.winPct(tb.rec);
        Se.addPOGame(league, -1, aHome ? a : b, aHome ? b : a, 3, true);
      }
    },
    userAlive(league) {
      if (league.phase !== 'playoffs') return false;
      const ut = league.userTid;
      const po = league.po;
      if (!po.seeds[0].includes(ut) && !po.seeds[1].includes(ut)) return false;
      return !po.games.some((g) => g.played && g.l === ut);
    },

    // ---------- offseason ----------
    awardScore(p, kind) {
      const s = p.st;
      const off = (s.py || 0) / 25 + (s.ptd || 0) * 4 - (s.pint || 0) * 3 + (s.ry || 0) / 10 + (s.rtd || 0) * 6 + (s.recy || 0) / 10 + (s.rectd || 0) * 6;
      const def = (s.tkl || 0) * 1 + (s.sk || 0) * 5 + (s.int || 0) * 7;
      if (kind === 'off') return off;
      if (kind === 'def') return def;
      return Math.max(off, def * 1.1);
    },

    startOffseason(league) {
      league.phase = 'offseason';
      league.offStep = 'summary';
      const all = Object.values(league.players).filter((p) => p.tid >= 0);
      const best = (list, f) => list.slice().sort((a, b) => f(b) - f(a))[0];
      const teamWin = (p) => L.winPct(league.teams[p.tid].rec);
      const aw = (p) => p && { pid: p.id, name: P.name(p), pos: p.pos, abbr: league.teams[p.tid].abbr };
      const mvp = best(all, (p) => Se.awardScore(p, 'off') * (0.6 + teamWin(p)) * (p.pos === 'QB' ? 1.15 : 1));
      const opoy = best(all.filter((p) => p !== mvp), (p) => Se.awardScore(p, 'off'));
      const dpoy = best(all, (p) => Se.awardScore(p, 'def'));
      const roy = best(all.filter((p) => p.exp === 0), (p) => Se.awardScore(p, 'any'));
      const champ = league.po.champion, ru = league.po.runnerUp;
      const ut = league.userTid, uteam = league.teams[ut];
      let result = 'MISSED PLAYOFFS';
      const lostGame = league.po.games.find((g) => g.l === ut);
      if (champ === ut) result = 'CHAMPION';
      else if (lostGame) result = 'LOST ' + ROUND_NAMES[lostGame.round];
      if (champ === ut) league.userTitles = (league.userTitles || 0) + 1;
      const entry = {
        year: league.year, champ, champName: L.teamName(league.teams[champ]), ru, ruName: L.teamName(league.teams[ru]),
        userRec: L.recStr(uteam.rec), userResult: result, userTeam: uteam.abbr,
        mvp: aw(mvp), opoy: aw(opoy), dpoy: aw(dpoy), roy: aw(roy),
      };
      league.history.unshift(entry);
      for (const t of league.teams) t.hist.unshift({ y: league.year, rec: L.recStr(t.rec), pf: t.rec.pf, pa: t.rec.pa, res: t.id === champ ? 'CHAMPION' : (league.po.games.find((g) => g.l === t.id) ? 'PLAYOFFS' : '') });
      // Season records.
      for (const p of all) {
        for (const k in REC_SEASON) {
          const v = p.st[k] || 0;
          if (v && (!league.records.season[k] || v > league.records.season[k].v)) {
            league.records.season[k] = { v, name: P.name(p), abbr: league.teams[p.tid].abbr, year: league.year };
          }
        }
      }
      Se.news(league, entry.champName.toUpperCase() + ' WIN THE ' + PG.Data.FINAL_NAME + '!');
      // Retirements, aging, development.
      const report = { retired: [], dev: [] };
      const userStarters = L.starterIds(league, uteam);
      for (const p of Object.values(league.players)) {
        if (p.tid === -2) continue;
        if (U.chance(P.retireChance(p))) {
          if (p.tid === ut) report.retired.push({ name: P.name(p), pos: p.pos, age: p.age, ovr: p.ovr });
          Se.removePlayer(league, p);
          continue;
        }
        p.age++;
        const t = league.teams[p.tid];
        let bonus = 0;
        if (t) {
          const unitCoach = P.OFFENSE.includes(p.pos) ? t.staff.OC : t.staff.DC;
          bonus = unitCoach ? unitCoach.stars - 3 : 0;
        }
        const before = p.ovr;
        P.progress(p, bonus, (p.st.gp || 0) >= 8);
        p.exp++;
        if (p.tid === ut) report.dev.push({ pid: p.id, name: P.name(p), pos: p.pos, age: p.age, from: before, to: p.ovr });
        if (p.yrs > 0) p.yrs--;
      }
      report.dev.sort((a, b) => (b.to - b.from) - (a.to - a.from));
      league.offReport = report;
      for (const t of league.teams) L.syncDepth(league, t);
      Se.makeDraftClass(league);
    },

    removePlayer(league, p) {
      const t = league.teams[p.tid];
      if (t) { t.roster = t.roster.filter((id) => id !== p.id); }
      league.fa = league.fa.filter((id) => id !== p.id);
      delete league.players[p.id];
    },

    expiring(league, t) { return L.roster(league, t).filter((p) => p.yrs <= 0); },

    // Move from summary -> resign -> draft -> fa.
    nextOffStep(league) {
      const s = league.offStep;
      if (s === 'summary') {
        league.offStep = 'resign';
      } else if (s === 'resign') {
        // CPU teams decide on their expiring players; the user's unsigned ones leave.
        for (const t of league.teams) {
          for (const p of Se.expiring(league, t)) {
            if (t.id === league.userTid) { Se.toFreeAgency(league, t, p); continue; }
            const need = L.roster(league, t).filter((x) => x.pos === p.pos).length <= P.ROSTER_TARGET[p.pos];
            const ask = P.askingSalary(p, league);
            const keep = (P.value(p) >= 66 || (need && P.value(p) >= 58)) && p.age <= 33 && ask <= L.capSpace(league, t) + p.sal && U.chance(0.8);
            if (keep) { p.sal = ask; p.yrs = U.irnd(1, p.age <= 28 ? 5 : 2); }
            else Se.toFreeAgency(league, t, p);
          }
        }
        league.offStep = 'draft';
        Se.makeDraftOrder(league);
      } else if (s === 'draft') {
        Se.finishDraft(league);
        league.offStep = 'fa';
        Se.aiFreeAgency(league, 0.5);
      }
    },

    toFreeAgency(league, t, p) {
      t.roster = t.roster.filter((id) => id !== p.id);
      p.tid = -1; p.yrs = 1; p.sal = P.askingSalary(p, league);
      league.fa.push(p.id);
      L.syncDepth(league, t);
    },

    resign(league, p, yrs) {
      const t = league.teams[league.userTid];
      if (p.mor < 25) return 'WANTS TO TEST FREE AGENCY';
      const ask = P.askingSalary(p, league);
      if (ask - p.sal > L.capSpace(league, t) + 1e-6) return 'NOT ENOUGH CAP SPACE';
      p.sal = ask; p.yrs = yrs;
      p.mor = U.clamp(p.mor + 5, 0, 100);
      return null;
    },

    // ---------- draft ----------
    makeDraftClass(league) {
      const ids = [];
      for (let i = 0; i < 130; i++) {
        const pos = U.weighted(P.POSITIONS, (p) => P.ROSTER_TARGET[p]);
        const p = P.createProspect(league, pos);
        L.addPlayer(league, p);
        ids.push(p.id);
      }
      league.draft = { year: league.year + 1, prospects: ids, order: [], pick: 0, picks: [] };
    },
    makeDraftOrder(league) {
      const po = league.po;
      const rank = (t) => {
        const g = po.games.filter((x) => x.l === t.id)[0];
        const poLevel = t.id === po.champion ? 6 : g ? 2 + g.round : 0;
        return poLevel * 10 + L.winPct(t.rec) * 5 + (t.rec.pf - t.rec.pa) / 1000;
      };
      const order = league.teams.slice().sort((a, b) => rank(a) - rank(b)).map((t) => t.id);
      league.draft.order = [...order, ...order, ...order];
      league.draft.pick = 0;
    },
    // What the user sees of a prospect, depending on their scout.
    scouted(league, p) {
      const sc = league.teams[league.userTid].staff.SC;
      const stars = sc ? sc.stars : 1;
      const err = 1 + (5 - stars) * 2.5;
      const est = Math.round(p.ovr + p.noise * (5 - stars) / 4);
      const pest = Math.round(p.pot + p.noise * (5 - stars) / 3);
      const grade = (v) => (v >= 88 ? 'A+' : v >= 82 ? 'A' : v >= 76 ? 'B+' : v >= 70 ? 'B' : v >= 64 ? 'C+' : v >= 58 ? 'C' : 'D');
      return { lo: Math.max(30, Math.round(est - err)), hi: Math.min(99, Math.round(est + err)), est, pot: grade(pest) };
    },
    draftOnClock(league) {
      const d = league.draft;
      return d && d.pick < d.order.length ? d.order[d.pick] : null;
    },
    aiDraftPick(league, tid) {
      const t = league.teams[tid];
      const ros = L.roster(league, t);
      const avail = league.draft.prospects.map((id) => league.players[id]).filter((p) => p && p.tid === -2);
      const best = avail.map((p) => {
        const have = ros.filter((x) => x.pos === p.pos).length;
        const need = have < P.ROSTER_TARGET[p.pos] ? 1.12 : have > P.ROSTER_TARGET[p.pos] ? 0.88 : 1;
        const kpen = p.pos === 'K' && have >= 1 ? 0.6 : 1;
        return [p, (p.ovr + p.noise * 0.5 + (p.pot - p.ovr) * 0.55) * need * kpen + U.rnd(-2, 2)];
      }).sort((a, b) => b[1] - a[1])[0];
      return best ? best[0] : null;
    },
    draftPlayer(league, tid, p) {
      const d = league.draft;
      const t = league.teams[tid];
      const n = d.pick;
      const round = Math.floor(n / 32) + 1, inRound = n % 32;
      p.tid = tid;
      p.sal = round === 1 ? Math.round((1 + (31 - inRound) / 31 * 6) * 100) / 100 : round === 2 ? 1.0 : 0.8;
      p.yrs = round === 1 ? 4 : 3;
      p.draft = { y: d.year, r: round, p: n + 1, t: t.abbr };
      p.exp = 0;
      p.mor = 75;
      const used = new Set(L.roster(league, t).map((x) => x.num));
      p.num = P.pickNumber(p.pos, used);
      t.roster.push(p.id);
      d.picks.push({ tid, pid: p.id, n: n + 1, r: round });
      d.pick++;
      L.syncDepth(league, t);
      if (tid === league.userTid) Se.news(league, 'DRAFTED ' + p.pos + ' ' + P.name(p).toUpperCase() + ' (ROUND ' + round + ', PICK ' + (n + 1) + ')');
    },
    // Simulate picks until it is the user's turn (or the draft ends).
    simDraftToUser(league, all = false) {
      const d = league.draft;
      while (d.pick < d.order.length) {
        const tid = d.order[d.pick];
        if (tid === league.userTid && !all) return;
        const p = tid === league.userTid ? Se.bestForUser(league) : Se.aiDraftPick(league, tid);
        if (!p) { d.pick = d.order.length; break; }
        Se.draftPlayer(league, tid, p);
      }
    },
    bestForUser(league) { return Se.aiDraftPick(league, league.userTid); },
    finishDraft(league) {
      Se.simDraftToUser(league, true);
      for (const id of league.draft.prospects) {
        const p = league.players[id];
        if (p && p.tid === -2) {
          p.tid = -1; p.yrs = 1; p.sal = 0.75; delete p.noise;
          league.fa.push(p.id);
        }
      }
      for (const id of league.draft.prospects) { const p = league.players[id]; if (p) delete p.noise; }
    },

    // ---------- free agency ----------
    aiFreeAgency(league, share = 1) {
      for (const t of U.shuffle(league.teams.slice())) {
        if (t.id === league.userTid) continue;
        let guard = 0;
        while (guard++ < 12) {
          const ros = L.roster(league, t);
          if (ros.length >= P.ROSTER_MAX - 2) break;
          const needs = P.POSITIONS.filter((pos) => ros.filter((p) => p.pos === pos).length < P.ROSTER_TARGET[pos]);
          if (!needs.length) break;
          if (share < 1 && Math.random() > share) break;
          const pos = U.pick(needs);
          const space = L.capSpace(league, t);
          const cand = league.fa.map((id) => league.players[id]).filter((p) => p && p.pos === pos && p.sal <= space)
            .sort((a, b) => P.value(b) - P.value(a))[0];
          if (!cand) break;
          Se.sign(league, t, cand, cand.sal, U.irnd(1, cand.age <= 28 ? 4 : 2));
        }
      }
    },

    // ---------- new season ----------
    startNewSeason(league) {
      Se.aiFreeAgency(league, 1);
      for (const t of league.teams) {
        // Fill any remaining holes with undrafted rookies, trim to the max.
        if (t.id !== league.userTid) {
          L.fillRoster(league, t, 52, false);
          const ros = L.roster(league, t);
          while (t.roster.length > P.ROSTER_MAX) {
            const cut = ros.filter((p) => t.roster.includes(p.id) && L.roster(league, t).filter((x) => x.pos === p.pos).length > P.ROSTER_TARGET[p.pos])
              .sort((a, b) => P.value(a) - P.value(b))[0];
            if (!cut) break;
            Se.toFreeAgency(league, t, cut);
          }
          L.autoDepth(league, t);
          // Occasionally replace weak staff.
          for (const role of L.STAFF_ROLES) if (t.staff[role].stars <= 2 && U.chance(0.3)) t.staff[role] = L.createCoach(league, role, U.irnd(2, 4));
        } else {
          L.fillRoster(league, t, 50, false); // only fills positions below the target count
          L.syncDepth(league, t);
        }
        t.rec = L.blankRec(); t.ts = {}; t.dead = 0;
      }
      for (const p of Object.values(league.players)) {
        p.st = {};
        p.cond = 100;
        p.mor = U.clamp(Math.round(p.mor * 0.6 + 70 * 0.4), 0, 100);
      }
      // Keep the free-agent pool a manageable size.
      const fa = league.fa.map((id) => league.players[id]).filter(Boolean).sort((a, b) => P.value(b) - P.value(a));
      fa.slice(90).forEach((p) => Se.removePlayer(league, p));
      league.fa = fa.slice(0, 90).map((p) => p.id);
      for (let i = league.fa.length; i < 60; i++) {
        const pos = U.weighted(P.POSITIONS, (x) => P.ROSTER_TARGET[x]);
        const p = P.create(league, pos, U.irnd(46, 62));
        p.yrs = 1; L.addPlayer(league, p); league.fa.push(p.id);
      }
      league.year++;
      league.seasonNum++;
      league.phase = 'regular';
      league.offStep = null;
      league.week = 0;
      league.po = null;
      league.draft = null;
      league.offReport = null;
      L.refreshCoachPool(league);
      league.schedule = L.makeSchedule(league);
      Se.news(league, 'THE ' + league.year + ' SEASON IS UNDER WAY!');
    },

    userRosterProblem(league) {
      const t = L.user(league);
      if (t.roster.length > P.ROSTER_MAX) return 'CUT YOUR ROSTER TO ' + P.ROSTER_MAX + ' PLAYERS (NOW ' + t.roster.length + ')';
      if (L.payroll(league, t) > L.CAP + 1e-6) return 'GET UNDER THE SALARY CAP';
      return null;
    },
  });
})();
