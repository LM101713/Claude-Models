// A full game: kickoffs, downs, clocks, scoring, opponent drives and the
// overlay controls. The user's team always attacks to the right.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, R = PG.Render, I = PG.Input, S = PG.Sim, L = PG.League, P = PG.Players, E = PG.Engine;
  const h = U.h;
  const MID = 26.67;
  const PLAY_CLOCK = 25;
  const DIFF = {
    easy: { spd: 0.93, lag: 1.35, intMul: 0.6, tackle: 0.88 },
    normal: { spd: 0.985, lag: 1.0, intMul: 0.9, tackle: 1.0 },
    hard: { spd: 1.03, lag: 0.8, intMul: 1.15, tackle: 1.08 },
  };

  class Match {
    constructor(league, game, opts) {
      this.league = league; this.game = game; this.opts = opts || {};
      this.onEnd = this.opts.onEnd || (() => {});
      const playoff = league.phase === 'playoffs';
      this.g = S.newGame(league, game, { playoff });
      this.g.leagueRef = league;
      this.us = game.h === league.userTid ? 'H' : 'A';
      this.them = S.other(this.us);
      this.ut = league.teams[league.userTid];
      this.ct = league.teams[this.us === 'H' ? game.a : game.h];
      const home = league.teams[game.h], away = league.teams[game.a];
      this.userKit = PG.Sprites.kit(this.ut, this.us === 'A', this.ct);
      this.cpuKit = PG.Sprites.kit(this.ct, this.us === 'H', this.ut);
      R.setTeams(this.ut, this.ct, home, away);
      this.diff = DIFF[league.difficulty] || DIFF.normal;
      this.wind = { x: Math.round(U.gauss() * 6), y: Math.round(U.gauss() * 7) };
      this.t = 0; this.mode = 'intro'; this.modeT = 0;
      this.play = null; this.cine = null; this.banner = null; this.after = null;
      this.ballY = MID;
      this.playType = 'pass'; this.passPlay = E.randomPass(); this.runPlay = E.randomRun();
      this.playClock = PLAY_CLOCK; this.clockRunning = false;
      this.paused = false;
      this.firstPlays = 0;
      this.log = [];
      this.root = h('div', { class: 'match-ui' });
      this.buildUI();
      R.cam.x = 50;
      this.setBanner((playoff ? PG.Season.ROUND_NAMES[league.po.round] : 'WEEK ' + (league.week + 1)), this.ut.abbr + (this.us === 'H' ? ' VS ' : ' AT ') + this.ct.abbr, '#ffd23f', 2.4);
      this.next(() => this.coinToss(), 2.4);
      PG.Audio.music(false);
      PG.Audio.play('cheer', 0.8);
    }

    // ---------- helpers ----------
    lu(side) { return L.lineup(this.league, side === this.us ? this.ut : this.ct); }
    rec(p, k, v = 1) { S.add(this.g, p, k, v); }
    absX(ballOn, side) { return side === this.us ? ballOn : 100 - ballOn; }
    fieldSpot(x) {
      x = Math.round(x);
      if (x === 50) return '50';
      return x < 50 ? this.ut.abbr + ' ' + x : this.ct.abbr + ' ' + (100 - x);
    }
    setBanner(text, sub, color, dur) { this.banner = { text, sub, color: color || '#ffd23f', t: 0, dur: dur || 1.6 }; }
    next(fn, delay = 0) { this.after = { fn, t: delay }; this.mode = this.mode === 'intro' ? 'intro' : 'wait'; }
    refreshSides() {
      for (const k of ['H', 'A']) {
        const t = this.g.sides[k].t;
        this.g.sides[k].lu = L.lineup(this.league, t);
        this.g.sides[k].ur = L.unitRatings(this.league, t, this.g.sides[k].lu);
      }
    }
    injuryCheck(before) {
      if (this.g.injuries.length > before) {
        const inj = this.g.injuries[this.g.injuries.length - 1];
        if (inj.tid === this.ut.id) this.toast('INJURY: ' + inj.pos + ' ' + inj.name, '#e8504a');
        this.refreshSides();
      }
    }
    toast(text, color) { this.toastMsg = { text, color: color || '#f4f0e6', t: 0 }; }

    // ---------- flow ----------
    coinToss() {
      PG.Audio.play('coin');
      const recv = S.coinToss(this.g);
      this.setBanner('COIN TOSS', (recv === this.us ? this.ut.abbr : this.ct.abbr) + ' WILL RECEIVE', '#f4f0e6', 1.8);
      this.next(() => this.advance(), 1.8);
    }

    // Decide what happens next from the game state.
    advance() {
      const g = this.g;
      this.play = null; this.cine = null;
      if (g.over) return this.finish();
      if (g.needKick) {
        const k = g.needKick; g.needKick = null;
        if (k === this.us) return this.userKickoff();
        return this.startKickReturn();
      }
      if (g.poss === this.us) return this.startPresnap();
      return this.oppDriveStep();
    }

    afterEvent(ev, then) {
      if (!ev) return then();
      PG.Audio.play('horn');
      if (ev === 'q') { this.setBanner('END OF ' + U.ordinal(this.g.q - 1) + ' QUARTER', null, '#f4f0e6', 1.6); this.next(then, 1.6); }
      else if (ev === 'half') { this.setBanner('HALFTIME', this.ut.abbr + ' ' + this.g.score[this.us] + '  ' + this.ct.abbr + ' ' + this.g.score[this.them], '#ffd23f', 2.4); this.next(then, 2.4); }
      else if (ev === 'ot') { this.setBanner('OVERTIME!', 'NEXT SCORE WINS', '#ffd23f', 2.2); this.next(then, 2.2); }
      else if (ev === 'end') then();
      else then();
    }

    // ---------- user offense ----------
    newPlay() {
      const g = this.g;
      const los = g.ballOn;
      const twoPt = !!this.twoPt;
      const cfg = {
        kind: 'offense', los, ballY: this.ballY, fdX: twoPt ? 100 : los + g.toGo, down: g.down, toGo: g.toGo,
        userLu: this.lu(this.us), cpuLu: this.lu(this.them), userKit: this.userKit, cpuKit: this.cpuKit,
        playType: this.playType, play: this.playType === 'run' ? this.runPlay : this.passPlay,
        diff: this.diff, ocBonus: (this.ut.staff.OC ? this.ut.staff.OC.stars - 3 : 0),
        rec: (p, k, v) => this.rec(p, k, v), cpuAbbr: this.ct.abbr,
      };
      this.play = new E.Play(cfg);
    }
    startPresnap() {
      this.mode = 'presnap';
      this.playClock = PLAY_CLOCK;
      if (this.g.ballOn >= 100) this.g.ballOn = 99;
      this.passPlay = E.randomPass(this.passPlay);
      this.runPlay = E.randomRun();
      this.newPlay();
      this.updateUI();
    }
    setPlayType(t) {
      if (this.mode !== 'presnap') return;
      this.playType = t;
      this.newPlay();
      this.updateUI();
      PG.Audio.play('blip');
    }
    rerollPlay() {
      if (this.mode !== 'presnap') return;
      if (this.playType === 'run') this.runPlay = E.randomRun(); else this.passPlay = E.randomPass(this.passPlay);
      this.newPlay();
      this.updateUI();
      PG.Audio.play('blip');
    }
    snap() {
      if (this.mode !== 'presnap' || !this.play) return;
      this.mode = 'live';
      this.play.snap();
      this.firstPlays++;
      this.updateUI();
    }
    callTimeout(side) {
      const g = this.g;
      if (g.to[side] <= 0) return false;
      g.to[side]--;
      this.clockRunning = false;
      this.setBanner('TIMEOUT', side === this.us ? this.ut.abbr : this.ct.abbr, '#f4f0e6', 1.0);
      PG.Audio.play('whistle');
      this.updateUI();
      return true;
    }

    // Applies an engine play result to the game state.
    resolve(res) {
      const g = this.g, us = this.us;
      const los = this.play.cfg.los;
      const qb = this.play.qb;
      const before = g.injuries.length;
      const kind = res.kind;
      let stop = true, banner = null, after = 1.5;
      this.lastResult = res;
      const carrier = res.carrier;
      const yards = res.spot != null ? Math.round(res.spot - los) : 0;
      if (carrier && carrier.team === 'user' && ['tackle', 'oob', 'sack', 'safety'].includes(kind)) {
        if (U.chance(0.005)) S.injure(g, carrier.p);
      }
      if (this.twoPt) {
        this.twoPt = false;
        if (kind === 'td') {
          this.statYards(res, 100 - los, true);
          S.score(g, us, 2, '2PT CONVERSION');
          this.setBanner('TWO POINTS!', null, '#9bc53d', 1.6);
          PG.Audio.play('good');
          R.hype = 2;
        } else if (kind === 'deftd') {
          S.score(g, this.them, 2, 'DEFENSIVE 2PT RETURN');
          this.setBanner('RETURNED FOR TWO', null, '#e8504a', 1.6);
        } else {
          if (res.caught || res.handed || res.crossed) this.statYards(res, Math.max(-5, yards), false);
          this.setBanner('NO GOOD', 'TWO-POINT TRY FAILS', '#e8504a', 1.6);
          PG.Audio.play('nogood');
        }
        g.needKick = us;
        this.next(() => this.advance(), 1.8);
        return;
      }
      g.box.t[us].plays++;
      switch (kind) {
        case 'td': {
          this.statYards(res, 100 - los, true);
          S.score(g, us, 6, 'TD ' + (carrier ? P.short(carrier.p).toUpperCase() : ''));
          banner = ['TOUCHDOWN!', null, '#ffd23f'];
          PG.Audio.play('touchdown');
          R.hype = 3.5;
          after = 2.4;
          this.setBanner(...banner, after);
          if (g.over) { this.next(() => this.finish(), after); return; }
          this.next(() => this.patChoice(), after);
          return;
        }
        case 'tackle': case 'oob': case 'sack': case 'fumble_oob': {
          if (!res.recovered || res.caught || res.handed || res.crossed) this.statYards(res, yards, false);
          if (res.recovered) { /* offense recovered its own fumble: spot only */ }
          const gain = S.applyGain(g, yards);
          if (gain.td) { /* cannot happen here */ }
          if (gain.safety) { this.setBanner('SAFETY!', '2 POINTS ' + this.ct.abbr, '#e8504a', 2); PG.Audio.play('turnover'); this.next(() => this.afterPlayClock(true), 2); return; }
          if (gain.downs) { this.setBanner('TURNOVER ON DOWNS', null, '#e8504a', 1.8); PG.Audio.play('turnover'); this.next(() => this.afterPlayClock(true), 1.8); return; }
          stop = kind === 'oob' || kind === 'fumble_oob';
          if (gain.firstDown) { PG.Audio.play('firstdown'); banner = ['FIRST DOWN', yards + ' YD GAIN', '#9bc53d']; after = 1.2; }
          else if (kind === 'sack') banner = ['SACKED', 'LOSS OF ' + Math.abs(yards), '#e8504a'];
          else banner = [(yards > 0 ? 'GAIN OF ' + yards : yards < 0 ? 'LOSS OF ' + Math.abs(yards) : 'NO GAIN'), U.ordinal(g.down) + ' & ' + (g.toGo >= 100 - g.ballOn ? 'GOAL' : g.toGo), '#f4f0e6'];
          if (yards >= 20) R.hype = 1.5;
          this.ballY = U.clamp(carrier ? carrier.y : this.ballY, 23.58, 29.75);
          break;
        }
        case 'safety': {
          this.statYards(res, yards, false);
          S.score(g, this.them, 2, 'SAFETY');
          g.needKick = us; g.freeKick = true;
          this.setBanner('SAFETY!', '2 POINTS ' + this.ct.abbr, '#e8504a', 2);
          PG.Audio.play('turnover');
          this.next(() => this.afterPlayClock(true), 2);
          return;
        }
        case 'incomplete': {
          const gain = S.applyGain(g, 0);
          if (gain.downs) { this.setBanner('TURNOVER ON DOWNS', null, '#e8504a', 1.8); PG.Audio.play('turnover'); this.next(() => this.afterPlayClock(true), 1.8); return; }
          banner = ['INCOMPLETE', U.ordinal(g.down) + ' & ' + (g.toGo >= 100 - g.ballOn ? 'GOAL' : g.toGo), '#e8504a'];
          after = 1.1;
          break;
        }
        case 'def_tackle': case 'def_oob': case 'def_touchback': {
          g.box.t[us].to++;
          let cpuOn = kind === 'def_touchback' ? 20 : U.clamp(Math.round(100 - res.spot), 1, 99);
          S.setPoss(g, this.them, cpuOn);
          this.setBanner(res.caught === null && this.play.turnover && this.play.fumbleBy ? 'FUMBLE LOST' : 'TURNOVER', this.ct.abbr + ' BALL', '#e8504a', 1.8);
          this.next(() => this.afterPlayClock(true), 1.8);
          return;
        }
        case 'deftd': {
          g.box.t[us].to++;
          g.poss = this.them;
          S.score(g, this.them, 6, 'DEFENSIVE TD');
          this.setBanner('PICK SIX', this.ct.abbr + ' TOUCHDOWN', '#e8504a', 2.2);
          if (g.over) { this.next(() => this.finish(), 2.2); return; }
          this.next(() => { const pr = S.pat(g, this.them); this.setBanner(pr.desc, null, '#f4f0e6', 1.5); this.next(() => this.afterPlayClock(true), 1.5); }, 2.2);
          return;
        }
        default: break;
      }
      this.injuryCheck(before);
      if (banner) this.setBanner(banner[0], banner[1], banner[2], after);
      this.clockRunning = !stop && kind !== 'incomplete';
      this.next(() => this.afterPlayClock(false), after);
    }

    // Credits the right players with yards from a user play.
    statYards(res, yards, td) {
      const g = this.g, us = this.us;
      const c = res.carrier;
      if (!c) return;
      const qb = this.play.qb;
      if (res.caught) {
        this.rec(qb.p, 'py', yards); this.rec(c.p, 'recy', yards);
        g.box.t[us].py += yards;
        if (td) { this.rec(qb.p, 'ptd'); this.rec(c.p, 'rectd'); }
      } else if (res.handed || res.crossed) {
        this.rec(c.p, 'ra'); this.rec(c.p, 'ry', yards);
        g.box.t[us].ry += yards;
        if (td) this.rec(c.p, 'rtd');
      }
    }

    // Post-play clock handling: runoff, CPU timeouts, quarter ends.
    afterPlayClock(possessionChanged) {
      const g = this.g;
      if (!possessionChanged && this.clockRunning) {
        // CPU defense saves time late when trailing.
        if (g.q >= 4 && S.late(g) && g.score[this.them] < g.score[this.us] && g.to[this.them] > 0 && U.chance(0.7)) {
          this.callTimeout(this.them);
        } else S.useClock(g, 8);
      }
      const ev = S.endQuarterIfNeeded(g);
      this.afterEvent(ev, () => this.advance());
    }

    patChoice() {
      this.mode = 'pat';
      this.updateUI();
    }
    choosePAT(two) {
      if (this.mode !== 'pat') return;
      PG.Audio.play('select');
      if (two) {
        this.twoPt = true;
        const g = this.g;
        g.ballOn = 98; g.down = 1; g.toGo = 2;
        this.ballY = MID;
        this.mode = 'presnap';
        this.playClock = PLAY_CLOCK;
        this.passPlay = E.randomPass(this.passPlay);
        this.newPlay();
        this.updateUI();
      } else this.startFG(true);
    }

    startFG(isPAT) {
      const g = this.g;
      const los = isPAT ? 85 : g.ballOn;
      this.mode = 'fg';
      this.fgPAT = isPAT;
      this.play = new E.Play({
        kind: 'fg', los, ballY: isPAT ? MID : this.ballY, userLu: this.lu(this.us), cpuLu: this.lu(this.them),
        userKit: this.userKit, cpuKit: this.cpuKit, diff: this.diff, wind: this.wind, isPAT,
        stBonus: this.ut.staff.ST ? this.ut.staff.ST.stars - 3 : 0, rec: (p, k, v) => this.rec(p, k, v),
      });
      this.updateUI();
    }
    resolveFG(res) {
      const g = this.g;
      const good = res.kind === 'fg_good';
      if (this.fgPAT) {
        if (good) { S.score(g, this.us, 1, 'XP'); this.setBanner('EXTRA POINT GOOD', null, '#9bc53d', 1.5); PG.Audio.play('good'); }
        else { this.setBanner('NO GOOD', res.note || '', '#e8504a', 1.5); PG.Audio.play('nogood'); }
        g.needKick = this.us;
        this.next(() => this.advance(), 1.6);
        return;
      }
      if (good) {
        S.score(g, this.us, 3, (res.dist || '') + ' YD FG');
        this.setBanner('FIELD GOAL IS GOOD!', (res.dist || '') + ' YARDS' + (res.note ? ' - ' + res.note : ''), '#9bc53d', 2);
        PG.Audio.play('good');
        R.hype = 2;
        g.needKick = this.us;
      } else {
        this.setBanner('NO GOOD', res.note || 'MISSED', '#e8504a', 2);
        PG.Audio.play('nogood');
        const kickSpot = g.ballOn - 7;
        S.setPoss(g, this.them, kickSpot > 80 ? 20 : 100 - kickSpot);
      }
      S.useClock(g, 5);
      if (g.over) { this.next(() => this.finish(), 2); return; }
      this.next(() => this.afterPlayClock(true), 2);
    }

    userPunt() {
      if (this.mode !== 'presnap') return;
      const g = this.g;
      const lu = this.lu(this.us);
      const k = lu.K[0];
      const start = g.ballOn;
      const gross = Math.round(U.clamp(44 + (k.r.kpw - 75) * 0.22 + U.gauss() * 6, 25, 70));
      const land = start + gross;
      this.rec(k, 'pnt'); this.rec(k, 'pnty', Math.min(gross, 100 - start));
      let touchback = false, ret = 0, cpuOn;
      if (land >= 100) { touchback = true; cpuOn = 20; }
      else {
        ret = U.chance(0.4) ? 0 : Math.max(0, Math.round(U.gauss() * 5 + 6));
        cpuOn = U.clamp(100 - land + ret, 1, 99);
      }
      this.mode = 'cine';
      this.play = null;
      this.cine = PG.Cine.userPunt({ los: start, ballY: this.ballY, landX: Math.min(land, 108), touchback, retYds: ret, userLu: lu, cpuLu: this.lu(this.them), userKit: this.userKit, cpuKit: this.cpuKit });
      this.cineDone = () => {
        S.setPoss(g, this.them, cpuOn);
        S.useClock(g, 7);
        this.setBanner('PUNT ' + gross + ' YDS', touchback ? 'TOUCHBACK' : ret ? 'RETURNED ' + ret + ' YDS' : 'FAIR CATCH', '#f4f0e6', 1.4);
        this.next(() => this.afterPlayClock(true), 1.4);
      };
      this.updateUI();
    }

    // ---------- kickoffs ----------
    userKickoff() {
      const g = this.g;
      const before = g.box.scoring.length;
      const rec = S.kickoff(g, this.us);
      this.mode = 'cine';
      this.cine = PG.Cine.userKickoff({ rec, userLu: this.lu(this.us), cpuLu: this.lu(this.them), userKit: this.userKit, cpuKit: this.cpuKit });
      this.cineDone = () => {
        if (rec.td) {
          this.setBanner('KICK RETURN TD', this.ct.abbr, '#e8504a', 2);
          this.next(() => { if (g.over) return this.finish(); const pr = S.pat(g, this.them); this.setBanner(pr.desc, null, '#f4f0e6', 1.4); this.next(() => this.afterPlayClock(true), 1.4); }, 2);
          return;
        }
        this.setBanner(rec.touchback ? 'TOUCHBACK' : 'RETURN TO THE ' + this.fieldSpot(100 - g.ballOn), null, '#f4f0e6', 1.2);
        void before;
        this.next(() => this.afterPlayClock(true), 1.2);
      };
      this.updateUI();
    }
    startKickReturn() {
      const g = this.g;
      const lu = this.lu(this.them);
      const k = lu.K[0];
      const free = g.freeKick;
      g.freeKick = false;
      let land = U.rnd(-8, 5) - (k.r.kpw - 75) * 0.12;
      if (free) land = U.rnd(15, 28);
      const kick = { land, landY: MID + U.rnd(-9, 9), T: U.rnd(3.4, 4.0) };
      this.mode = 'kickret';
      this.play = new E.Play({ kind: 'kickret', kick, userLu: this.lu(this.us), cpuLu: lu, userKit: this.userKit, cpuKit: this.cpuKit, diff: this.diff, rec: (p, kk, v) => this.rec(p, kk, v), cpuAbbr: this.ct.abbr });
      this.updateUI();
    }
    resolveKickReturn(res) {
      const g = this.g, us = this.us;
      const c = res.carrier;
      g.poss = us;
      if (res.kind === 'deftd') {
        g.poss = this.them;
        S.score(g, this.them, 6, 'FUMBLE RETURN TD');
        this.setBanner('FUMBLE!', this.ct.abbr + ' TOUCHDOWN', '#e8504a', 2.2);
        if (g.over) { this.next(() => this.finish(), 2.2); return; }
        this.next(() => { const pr = S.pat(g, this.them); this.setBanner(pr.desc, null, '#f4f0e6', 1.4); this.next(() => this.afterPlayClock(true), 1.4); }, 2.2);
        return;
      }
      if (res.kind === 'def_tackle' || res.kind === 'def_oob' || res.kind === 'def_touchback') {
        S.setPoss(g, this.them, res.kind === 'def_touchback' ? 20 : 100 - res.spot);
        this.setBanner('FUMBLE LOST', this.ct.abbr + ' BALL', '#e8504a', 1.8);
        PG.Audio.play('turnover');
        this.next(() => this.afterPlayClock(true), 1.8);
        return;
      }
      if (res.kind === 'td') {
        if (c) { this.rec(c.p, 'kry', 100); this.rec(c.p, 'krtd'); }
        S.useClock(g, 10);
        S.score(g, us, 6, 'KICK RETURN TD');
        this.setBanner('TOUCHDOWN!', 'KICK RETURN', '#ffd23f', 2.4);
        PG.Audio.play('touchdown');
        R.hype = 3.5;
        if (g.over) { this.next(() => this.finish(), 2.4); return; }
        this.next(() => this.patChoice(), 2.4);
        return;
      }
      let spot = res.kind === 'touchback' ? 25 : Math.round(res.spot);
      spot = U.clamp(spot, 1, 99);
      if (c && res.kind !== 'touchback') this.rec(c.p, 'kry', Math.max(0, spot));
      S.setPoss(g, us, spot);
      this.ballY = U.clamp(c ? c.y : MID, 23.58, 29.75);
      if (res.kind === 'touchback') this.ballY = MID;
      S.useClock(g, res.kind === 'touchback' ? 0 : 6);
      this.setBanner(res.kind === 'touchback' ? 'TOUCHBACK' : 'BALL ON THE ' + this.fieldSpot(spot), null, '#f4f0e6', 1.2);
      this.next(() => this.afterPlayClock(true), 1.2);
    }

    // ---------- opponent drive ----------
    oppDriveStep() {
      const g = this.g;
      if (g.over) return this.finish();
      if (g.poss !== this.them || g.needKick) return this.advance();
      const before = g.injuries.length;
      const startBall = g.ballOn;
      const fdBefore = 100 - (g.ballOn + g.toGo);
      const rec = S.runPlay(g);
      this.injuryCheck(before);
      this.log.unshift(rec.desc);
      this.mode = 'oppdrive';
      this.oppRec = rec;
      this.cine = PG.Cine.oppPlay({ rec, ballY: this.oppBallY || MID, cpuLu: this.lu(this.them), userLu: this.lu(this.us), cpuKit: this.cpuKit, userKit: this.userKit, fdX: fdBefore });
      this.cine.speed = this.fastForward ? 2.2 : 1.15;
      this.oppBallY = U.clamp(MID + U.rnd(-3, 3), 23.58, 29.75);
      this.cineDone = () => this.afterOppPlay(rec, startBall);
      this.updateUI();
    }
    afterOppPlay(rec, startBall) {
      const g = this.g;
      let color = '#f4f0e6';
      if (rec.td && rec.tdSide === this.them) color = '#e8504a';
      if (rec.kind === 'int' || rec.fumble || (rec.change && rec.kind !== 'punt' && rec.kind !== 'fg')) color = '#9bc53d';
      let title = rec.td ? (rec.tdSide === this.them ? 'TOUCHDOWN ' + this.ct.abbr : 'TOUCHDOWN!') : rec.kind === 'int' ? 'INTERCEPTION!' : rec.fumble ? 'FUMBLE RECOVERED!' : rec.kind === 'fg' ? (rec.good ? 'FIELD GOAL ' + this.ct.abbr : 'FIELD GOAL MISSED') : rec.kind === 'sack' ? 'SACK!' : null;
      if (rec.downs) { title = 'STOPPED ON DOWNS!'; color = '#9bc53d'; }
      if (title) {
        if (rec.td && rec.tdSide === this.them) PG.Audio.play('groan');
        else if (color === '#9bc53d') { PG.Audio.play('cheer', 1.2); R.hype = 2; }
      }
      const dur = title ? 1.8 : 0.9;
      this.setBanner(title || '', rec.desc, color, dur);
      const cont = () => {
        if (g.over) return this.finish();
        // Scores during the drive.
        if (rec.td && rec.tdSide === this.them) {
          const pr = S.pat(g, this.them);
          this.setBanner(pr.desc, null, pr.good ? '#e8504a' : '#9bc53d', 1.3);
          this.next(() => this.endOppDrivePlay(), 1.3);
          return;
        }
        if (rec.td && rec.tdSide === this.us) {
          // Defensive / return touchdown by the user's team.
          R.hype = 3; PG.Audio.play('touchdown');
          this.next(() => this.patChoice(), 0.5);
          return;
        }
        this.endOppDrivePlay();
      };
      this.next(cont, this.fastForward ? dur * 0.6 : dur);
    }
    endOppDrivePlay() {
      const ev = S.endQuarterIfNeeded(this.g);
      this.afterEvent(ev, () => {
        const g = this.g;
        if (g.over) return this.finish();
        if (g.poss === this.them && !g.needKick) return this.oppDriveStep();
        if (g.poss === this.us && !g.needKick) this.ballY = MID;
        this.advance();
      });
    }
    skipDrive() {
      if (this.mode !== 'oppdrive' && !(this.mode === 'wait' && this.g.poss === this.them)) return;
      this.fastForward = true;
      if (this.cine) this.cine.speed = 2.2;
      PG.Audio.play('blip');
      this.updateUI();
    }

    // ---------- finish ----------
    finish() {
      if (this.mode === 'final') return;
      this.mode = 'final';
      this.play = null; this.cine = null;
      const g = this.g;
      const us = g.score[this.us], them = g.score[this.them];
      PG.Audio.play(us > them ? 'champion' : 'horn');
      R.hype = us > them ? 4 : 0;
      this.setBanner('FINAL', this.ut.abbr + ' ' + us + ' - ' + them + ' ' + this.ct.abbr + (g.q >= 5 ? ' (OT)' : ''), us > them ? '#9bc53d' : us < them ? '#e8504a' : '#f4f0e6', 999);
      this.updateUI();
    }
    complete() {
      if (this.completed) return;
      this.completed = true;
      const res = S.finalize(this.league, this.game, this.g);
      this.root.remove();
      this.onEnd(res, this.g);
    }
    simToEnd() {
      const g = this.g;
      this.paused = false;
      this.play = null; this.cine = null;
      this.twoPt = false;
      let guard = 0;
      if (this.mode === 'pat') g.needKick = this.us;
      while (!g.over && guard++ < 400) {
        if (g.needKick) {
          const k = g.needKick; g.needKick = null;
          const rec = S.kickoff(g, k);
          if (rec.td && !g.over) S.pat(g, S.other(k));
          if (S.endQuarterIfNeeded(g) === 'end') break;
          continue;
        }
        S.runDrive(g);
      }
      this.finish();
    }

    // ---------- per-frame ----------
    update(dt) {
      this.t += dt;
      if (this.banner) { this.banner.t += dt; if (this.banner.t > this.banner.dur) this.banner = null; }
      if (this.toastMsg) { this.toastMsg.t += dt; if (this.toastMsg.t > 2.5) this.toastMsg = null; }
      if (R.hype > 0) R.hype = Math.max(0, R.hype - dt);
      if (R.cam.shake > 0) R.cam.shake = Math.max(0, R.cam.shake - dt * 10);
      if (I.hit('Escape', 'KeyP') && this.mode !== 'final') { this.togglePause(); }
      if (this.paused) { I.clearTaps(); return; }
      if (this.after) {
        this.after.t -= dt;
        const skip = (I.hit('Space', 'Enter') || I.tap()) && this.mode === 'wait' && this.after.t < 0.9 && this.banner && this.banner.dur < 5;
        if (this.after.t <= 0 || skip) { const fn = this.after.fn; this.after = null; if (this.mode === 'wait' || this.mode === 'intro') this.mode = 'busy'; fn(); }
        if (this.play) this.play.update(dt);
        if (this.cine) this.cine.update(dt);
        I.clearTaps();
        return;
      }
      const g = this.g;
      switch (this.mode) {
        case 'presnap': {
          this.play.update(dt);
          this.playClock -= dt;
          if (this.clockRunning) {
            S.useClock(g, dt);
            if (g.quarterOver) {
              this.clockRunning = false;
              const ev = S.endQuarterIfNeeded(g);
              this.afterEvent(ev, () => (ev === 'q' ? this.startPresnap() : this.advance()));
              return;
            }
          }
          if (this.playClock <= 0) {
            const y = Math.min(5, Math.floor(g.ballOn / 2));
            g.ballOn -= y; g.toGo += y;
            this.clockRunning = false;
            this.setBanner('DELAY OF GAME', '5 YARD PENALTY', '#ffd23f', 1.4);
            PG.Audio.play('whistle');
            this.next(() => this.startPresnap(), 1.4);
            return;
          }
          if (I.hit('KeyR')) this.setPlayType(this.playType === 'run' ? 'pass' : 'run');
          if (I.hit('KeyN')) this.rerollPlay();
          if (I.hit('KeyT') && this.clockRunning) this.callTimeout(this.us);
          if (I.hit('KeyG') && this.canFG()) { this.startFG(false); return; }
          if (I.hit('KeyU') && g.down === 4 && !this.twoPt) { this.userPunt(); return; }
          const tap = I.tap();
          if (I.hit('Space', 'Enter') || tap) this.snap();
          break;
        }
        case 'live': {
          if (this.clockRunning !== 'live') S.useClock(g, dt);
          this.play.update(dt);
          if (this.play.phase === 'over') { this.mode = 'busy'; this.resolve(this.play.result); }
          break;
        }
        case 'kickret': {
          this.play.update(dt);
          if (this.play.phase === 'over') { this.mode = 'busy'; this.resolveKickReturn(this.play.result); }
          break;
        }
        case 'fg': {
          this.play.update(dt);
          if (this.play.phase === 'over') { this.mode = 'busy'; this.resolveFG(this.play.result); }
          break;
        }
        case 'cine': case 'oppdrive': {
          if (this.cine) {
            if (this.mode === 'oppdrive' && (I.tap() || I.hit('Space'))) this.cine.speed = Math.max(this.cine.speed, 2.2);
            this.cine.update(dt);
            if (this.cine.done) { const fn = this.cineDone; this.cineDone = null; this.mode = 'busy'; fn && fn(); }
          }
          break;
        }
        case 'pat': {
          if (I.hit('Digit1', 'KeyK')) this.choosePAT(false);
          else if (I.hit('Digit2')) this.choosePAT(true);
          break;
        }
        case 'final': {
          if (this.t - this.finalT > 1 && (I.hit('Space', 'Enter') || I.tap())) this.complete();
          break;
        }
        default: break;
      }
      if (this.mode === 'final' && !this.finalT) this.finalT = this.t;
      this.syncUI();
    }

    canFG() {
      const g = this.g;
      if (this.twoPt || g.poss !== this.us) return false;
      return 117 - g.ballOn <= S.fgRange(this.lu(this.us).K[0].r.kpw) + 6;
    }

    // ---------- drawing ----------
    render(ctx) {
      R.drawWorld(ctx, this.t);
      if (this.play) this.play.draw(ctx);
      else if (this.cine) this.cine.draw(ctx);
      const g = this.g;
      const hud = {
        left: this.ut, right: this.ct, leftScore: g.score[this.us], rightScore: g.score[this.them],
        leftTo: g.to[this.us], rightTo: g.to[this.them], poss: g.poss === this.us ? 'left' : 'right',
        qLabel: g.q <= 4 ? 'Q' + g.q : 'OT', clock: U.clockStr(g.clock),
      };
      if (this.mode !== 'intro' && !g.over && g.poss && (this.mode === 'presnap' || this.mode === 'live' || this.mode === 'oppdrive' || this.mode === 'wait')) {
        const goal = g.toGo >= 100 - g.ballOn;
        hud.down = this.twoPt ? '2-PT TRY' : U.ordinal(g.down) + ' & ' + (goal ? 'GOAL' : g.toGo);
        hud.spot = this.fieldSpot(this.absX(g.ballOn, g.poss));
      }
      if (this.mode === 'presnap') hud.playClock = this.playClock;
      if (this.mode === 'fg' && this.play) {
        const w = this.wind;
        const wm = Math.round(Math.hypot(w.x, w.y));
        hud.note = 'WIND ' + (wm ? (Math.abs(w.y) >= Math.abs(w.x) ? (w.y < 0 ? '\u2191' : '\u2193') : (w.x < 0 ? '\u2190' : '\u2192')) + ' ' + wm + ' MPH' : 'CALM');
      }
      R.hud(ctx, hud);
      // Floating play messages.
      if (this.play && this.play.msgs.length) {
        const m = this.play.msgs[this.play.msgs.length - 1];
        PG.Font.outline(ctx, m.text, R.W / 2, 30 - Math.min(4, m.t * 10), m.color || '#f4f0e6', '#0b0d1c', 2, 'center');
      }
      if (this.mode === 'presnap' && this.play) {
        const name = this.play.play.name + (this.playType === 'run' ? ' (RUN)' : '');
        R.tag(ctx, name, R.W / 2, 22, this.playType === 'run' ? '#ffd23f' : '#f4f0e6');
        if (this.firstPlays < 3) R.tag(ctx, I.useTouch() ? 'TAP THE FIELD TO SNAP' : 'CLICK THE FIELD OR PRESS SPACE TO SNAP', R.W / 2, 34, '#9bc53d');
      }
      if (this.mode === 'live' && this.play && this.play.canThrow() && !this.play.aim && this.firstPlays <= 3) {
        const mode = PG.Store.settings.aimMode;
        const keys = I.useTouch() ? '' : ' (OR KEYS 1-5)';
        R.tag(ctx, (mode === 'pull' ? 'TAP A RECEIVER TO THROW, OR DRAG BACK TO AIM' : 'TAP A RECEIVER, OR HOLD ON A SPOT AND RELEASE') + keys, R.W / 2, 22, '#9bc53d');
      }
      if (this.mode === 'live' && this.play && this.play.carrier && this.play.carrier === this.play.ctrl && this.play.carrier.team === 'user' && this.firstPlays <= 2 && this.play.tl - (this.play.catchT || 0) < 2.5) {
        R.tag(ctx, I.useTouch() ? 'JOYSTICK TO STEER - JUKE / DIVE BUTTONS' : 'W/S STEER - SHIFT SPRINT - SPACE JUKE - F DIVE', R.W / 2, 22, '#9bc53d');
      }
      if (this.mode === 'fg' && this.play && this.play.fgState === 'aim') {
        R.tag(ctx, (this.fgPAT ? 'EXTRA POINT' : this.play.fgDist + ' YD FIELD GOAL') + ' - DRAG BACK & RELEASE (OR HOLD SPACE)', R.W / 2, 22, '#ffd23f');
      }
      if (this.mode === 'kickret' && this.play && !this.play.carrier) R.tag(ctx, 'KICKOFF RETURN', R.W / 2, 22, '#f4f0e6');
      if (this.toastMsg) R.tag(ctx, this.toastMsg.text, R.W / 2, 252, this.toastMsg.color);
      if (this.banner && this.banner.text) R.banner(ctx, this.banner.text, this.banner.sub, this.banner.t, this.banner.color);
      else if (this.banner && this.banner.sub) R.tag(ctx, this.banner.sub, R.W / 2, 226, this.banner.color);
      if (this.mode === 'final' && this.t - (this.finalT || this.t) > 1) R.tag(ctx, I.useTouch() ? 'TAP TO CONTINUE' : 'CLICK OR PRESS SPACE TO CONTINUE', R.W / 2, 150, '#9bc53d');
    }

    // ---------- overlay UI ----------
    buildUI() {
      const btn = (label, fn, cls = '') => h('button', { class: 'mbtn ' + cls, onclick: (e) => { e.stopPropagation(); PG.Audio.unlock(); fn(); } }, label);
      this.ui = {};
      this.ui.pause = btn('II', () => this.togglePause(), 'mbtn-pause');
      this.ui.pre = h('div', { class: 'mbar' },
        this.ui.typeBtn = btn('PASS', () => this.setPlayType(this.playType === 'run' ? 'pass' : 'run')),
        btn('NEW PLAY', () => this.rerollPlay()),
        this.ui.fgBtn = btn('FIELD GOAL', () => { if (this.mode === 'presnap' && this.canFG()) this.startFG(false); }),
        this.ui.puntBtn = btn('PUNT', () => this.userPunt()),
        this.ui.toBtn = btn('TIMEOUT', () => { if (this.mode === 'presnap' && this.clockRunning) this.callTimeout(this.us); }),
        this.ui.snapBtn = btn('SNAP', () => this.snap(), 'mbtn-go'));
      this.ui.pat = h('div', { class: 'mpanel' }, h('div', { class: 'mtitle' }, 'POINT AFTER TOUCHDOWN'),
        h('div', { class: 'mrow' }, btn('KICK EXTRA POINT [1]', () => this.choosePAT(false), 'mbtn-go'), btn('GO FOR TWO [2]', () => this.choosePAT(true))));
      this.ui.opp = h('div', { class: 'mbar mbar-right' }, this.ui.ffBtn = btn('SKIP DRIVE \u25b6\u25b6', () => this.skipDrive()));
      this.ui.kneel = btn('KNEEL (TOUCHBACK)', () => { I.btnPressed.add('kneel'); }, 'mbtn-kneel');
      this.ui.final = h('div', { class: 'mbar' }, btn('CONTINUE', () => this.complete(), 'mbtn-go'));
      this.ui.touch = h('div', { class: 'touch-host' });
      I.buildTouchControls(this.ui.touch);
      this.ui.pauseMenu = h('div', { class: 'pause-menu' });
      this.root.append(this.ui.pause, this.ui.pre, this.ui.pat, this.ui.opp, this.ui.kneel, this.ui.final, this.ui.touch, this.ui.pauseMenu);
      this.updateUI();
    }
    show(el, on) { el.style.display = on ? '' : 'none'; }
    updateUI() {
      const m = this.mode, g = this.g;
      if (!this.ui) return;
      this.show(this.ui.pre, m === 'presnap');
      this.show(this.ui.pat, m === 'pat');
      this.show(this.ui.opp, (m === 'oppdrive' || (m === 'wait' && g.poss === this.them && !g.needKick)) && !this.fastForward);
      this.show(this.ui.final, m === 'final');
      this.show(this.ui.pauseMenu, this.paused);
      if (m === 'presnap') {
        this.ui.typeBtn.textContent = this.playType === 'run' ? 'RUN \u25b8 PASS' : 'PASS \u25b8 RUN';
        this.ui.typeBtn.classList.toggle('on', this.playType === 'run');
        this.show(this.ui.fgBtn, this.canFG());
        this.show(this.ui.puntBtn, g.down === 4 && !this.twoPt);
        this.ui.toBtn.textContent = 'TIMEOUT (' + g.to[this.us] + ')';
        this.ui.toBtn.disabled = !this.clockRunning || g.to[this.us] <= 0;
        this.show(this.ui.toBtn, !this.twoPt);
      }
      if (g.poss !== this.them) this.fastForward = false;
      this.syncUI();
    }
    syncUI() {
      if (!this.ui) return;
      const live = (this.mode === 'live' || this.mode === 'kickret') && this.play && !this.paused;
      this.show(this.ui.touch, live && I.useTouch());
      const kneel = this.mode === 'kickret' && this.play && this.play.krKneelWindow > 0;
      this.show(this.ui.kneel, !!kneel);
      if (this.mode === 'presnap' && this.ui.toBtn) this.ui.toBtn.disabled = !this.clockRunning || this.g.to[this.us] <= 0;
    }
    togglePause() {
      this.paused = !this.paused;
      PG.Audio.play('blip');
      const pm = this.ui.pauseMenu;
      pm.innerHTML = '';
      if (this.paused) {
        const s = PG.Store.settings;
        const btn = (label, fn) => h('button', { class: 'mbtn', onclick: (e) => { e.stopPropagation(); fn(); } }, label);
        const g = this.g;
        pm.append(
          h('div', { class: 'mtitle' }, 'PAUSED'),
          h('div', { class: 'msub' }, this.ut.abbr + ' ' + g.score[this.us] + ' - ' + g.score[this.them] + ' ' + this.ct.abbr + '   ' + (g.q <= 4 ? 'Q' + g.q : 'OT') + ' ' + U.clockStr(g.clock)),
          btn('RESUME', () => this.togglePause()),
          btn('SOUND: ' + (s.sound ? 'ON' : 'OFF'), () => { s.sound = !s.sound; PG.Store.saveSettings(); PG.Audio.applyVolume(); this.togglePause(); this.togglePause(); }),
          btn('AIM: ' + (s.aimMode === 'pull' ? 'DRAG BACK' : 'POINT'), () => { s.aimMode = s.aimMode === 'pull' ? 'point' : 'pull'; PG.Store.saveSettings(); this.togglePause(); this.togglePause(); }),
          btn('ROUTES: ' + (s.showRoutes ? 'SHOWN' : 'HIDDEN'), () => { s.showRoutes = !s.showRoutes; PG.Store.saveSettings(); this.togglePause(); this.togglePause(); }),
          btn('CONTROLS', () => PG.UI.controlsHelp()),
          btn('SIMULATE REST OF GAME', () => this.simToEnd()),
          h('div', { class: 'mlog' }, this.log.slice(0, 4).map((l) => h('div', null, l))),
        );
      }
      this.updateUI();
    }
  }

  PG.Match = Match;
})();
