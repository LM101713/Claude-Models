// On-field play engine: one live play at a time (scrimmage play, kick return or
// field goal). The user's team always moves left-to-right (+x).
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, R = PG.Render, I = PG.Input, Spr = PG.Sprites, Pl = PG.Players;
  const G = 10.7;          // gravity, yards/s^2
  const FW = 53.33, MID = FW / 2;
  const HZ = 60;

  // Waypoints are [yards past the line of scrimmage, yards toward the middle of the field].
  const ROUTES = {
    go: { pts: [[3, 0], [36, -1.5]], end: 'run' },
    fade: { pts: [[3, 0], [32, -4]], end: 'run' },
    slant: { pts: [[2.5, 0], [13, 8]], end: 'run' },
    out: { pts: [[7, 0], [7.5, -13]], end: 'run' },
    in: { pts: [[9, 0], [10, 16]], end: 'run' },
    post: { pts: [[10, 0], [32, 10]], end: 'run' },
    corner: { pts: [[10, 0], [26, -11]], end: 'run' },
    curl: { pts: [[11, 0], [9, 1]], end: 'sit' },
    hitch: { pts: [[6, 0], [5, 0]], end: 'sit' },
    comeback: { pts: [[15, 0], [12.5, -3]], end: 'sit' },
    drag: { pts: [[2, 0], [4, 24]], end: 'run' },
    seam: { pts: [[28, 0.5]], end: 'run' },
    dig: { pts: [[13, 0], [13.5, 14]], end: 'run' },
    flat: { pts: [[0, -4], [3, -13]], end: 'sit' },
    wheel: { pts: [[-1, -6], [5, -10], [34, -10]], end: 'run' },
    checkdown: { pts: [[2, 3]], end: 'sit' },
    arrow: { pts: [[4, -9]], end: 'sit' },
  };
  const FORMS = {
    SPREAD: (L, by) => ({ WR1: [L - 0.8, 5], WR2: [L - 0.8, 48.3], WR3: [L - 1.6, by - 9], TE: [L - 0.8, by + 3.9], RB: [L - 5.2, by + 1.8] }),
    TRIPS: (L, by) => ({ WR1: [L - 0.8, 48.3], WR2: [L - 0.8, 5], WR3: [L - 1.6, Math.min(13, by - 7)], TE: [L - 1.6, by - 5.5], RB: [L - 5.2, by + 1.8] }),
    PRO: (L, by) => ({ WR1: [L - 0.8, 6], WR2: [L - 0.8, 47.3], WR3: [L - 1.6, by + 11], TE: [L - 0.8, by - 3.9], RB: [L - 6.5, by] }),
  };
  const PASS_PLAYS = [
    { name: 'SLANT FLOOD', form: 'SPREAD', r: { WR1: 'slant', WR2: 'go', WR3: 'out', TE: 'seam', RB: 'flat' } },
    { name: 'FOUR VERTS', form: 'SPREAD', r: { WR1: 'go', WR2: 'go', WR3: 'seam', TE: 'seam', RB: 'checkdown' } },
    { name: 'MESH', form: 'SPREAD', r: { WR1: 'post', WR2: 'curl', WR3: 'drag', TE: 'drag', RB: 'wheel' } },
    { name: 'HITCH SEAM', form: 'SPREAD', r: { WR1: 'hitch', WR2: 'hitch', WR3: 'seam', TE: 'out', RB: 'checkdown' } },
    { name: 'SMASH', form: 'TRIPS', r: { WR1: 'hitch', WR2: 'corner', WR3: 'hitch', TE: 'in', RB: 'flat' } },
    { name: 'DEEP CROSS', form: 'TRIPS', r: { WR1: 'dig', WR2: 'post', WR3: 'drag', TE: 'corner', RB: 'checkdown' } },
    { name: 'CORNER POST', form: 'TRIPS', r: { WR1: 'post', WR2: 'corner', WR3: 'slant', TE: 'go', RB: 'arrow' } },
    { name: 'CURL FLAT', form: 'PRO', r: { WR1: 'curl', WR2: 'curl', WR3: 'out', TE: 'flat', RB: 'wheel' } },
    { name: 'POST WHEEL', form: 'PRO', r: { WR1: 'post', WR2: 'comeback', WR3: 'in', TE: 'seam', RB: 'wheel' } },
    { name: 'DIG OUT', form: 'PRO', r: { WR1: 'dig', WR2: 'out', WR3: 'fade', TE: 'curl', RB: 'flat' } },
  ];
  const RUN_PLAYS = [
    { name: 'HB DIVE', form: 'PRO', gap: 1.4 },
    { name: 'HB OFF TACKLE', form: 'PRO', gap: 4.5 },
    { name: 'HB SWEEP', form: 'SPREAD', gap: 9 },
  ];
  const ELIG = ['WR1', 'WR2', 'WR3', 'TE', 'RB'];

  class Ent {
    constructor(p, team, role, kit, x, y) {
      this.p = p; this.team = team; this.role = role; this.kit = kit;
      this.x = x; this.y = y; this.vx = 0; this.vy = 0; this.dvx = 0; this.dvy = 0;
      this.dir = team === 'user' ? 1 : -1;
      this.job = 'idle'; this.anim = 0; this.pose = null; this.poseT = 0;
      this.down = false; this.stun = 0; this.eng = null; this.engBy = []; this.shed = 0; this.shedNeed = 3; this.beat = 0; this.beatBy = null;
      this.tackleCD = 0; this.jukeT = 0; this.jukeCD = 0; this.diveT = 0; this.dz = 0; this.stumble = 0; this.stamina = 1;
      this.hist = []; this.lag = 0.2; this.react = 0;
      const ff = Pl.formFactor(p);
      this.maxSpd = (4.6 + p.r.spd * 0.05) * ff;
      this.acc = 10 + p.r.agi * 0.08;
      this.skin = p.skin || 0;
    }
    r(k) { return this.p.r[k]; }
    speed() { return Math.hypot(this.vx, this.vy); }
  }

  class Play {
    constructor(cfg) {
      this.cfg = cfg;
      this.kind = cfg.kind;
      this.ents = [];
      this.t = 0; this.tl = 0;
      this.phase = 'pre';
      this.deadT = 0;
      this.result = null;
      this.msgs = [];
      this.ball = { state: 'held', holder: null, x: 0, y: 0, z: 1, vx: 0, vy: 0, vz: 0, spin: 0, attempted: new Set(), tipped: false, T: 0, t: 0 };
      this.ctrl = null; this.carrier = null;
      this.aim = null; this.ptrArmed = false;
      this.passThrown = false; this.crossed = false; this.handed = false; this.caught = null;
      this.d = cfg.diff || { spd: 1, lag: 1, intMul: 1, tackle: 1 };
      this.rec = cfg.rec || (() => {});
      this.events = [];
      this.camTarget = 50;
      if (this.kind === 'offense') this.setupOffense();
      else if (this.kind === 'kickret') this.setupKickReturn();
      else if (this.kind === 'fg') this.setupFieldGoal();
      R.cam.x = R.clampCam(this.camTarget);
    }

    add(p, team, role, x, y) {
      const kit = team === 'user' ? this.cfg.userKit : this.cfg.cpuKit;
      const e = new Ent(p, team, role, kit, x, U.clamp(y, 1.2, FW - 1.2));
      if (team === 'cpu') e.maxSpd *= this.d.spd;
      this.ents.push(e);
      return e;
    }
    say(text, color) { this.msgs.push({ text, color, t: 0 }); }

    // ================= SETUP =================
    setupOffense() {
      const c = this.cfg, L = c.los, by = c.ballY;
      const ulu = c.userLu, clu = c.cpuLu;
      const play = c.play;
      this.play = play;
      this.isRun = c.playType === 'run';
      const form = FORMS[play.form](L, by);
      const qbX = this.isRun ? L - 4 : L - 5;
      this.qb = this.add(ulu.QB[0], 'user', 'QB', qbX, by);
      this.qb.job = 'qb';
      this.ol = [-2.6, -1.3, 0, 1.3, 2.6].map((dy, i) => {
        const e = this.add(ulu.OL[i], 'user', 'OL', L - 0.7, by + dy);
        e.job = this.isRun ? 'rblock' : 'pblock'; e.home = [L - 2.2, by + dy * 1.15];
        return e;
      });
      this.center = this.ol[2];
      this.recv = {};
      const ocBoost = 1 + (c.ocBonus || 0) * 0.012;
      const pids = { WR1: ulu.WR[0], WR2: ulu.WR[1], WR3: ulu.WR[2], TE: ulu.TE[0], RB: ulu.RB[0] };
      for (const k of ELIG) {
        const [x, y] = form[k];
        const e = this.add(pids[k], 'user', k === 'TE' ? 'TE' : k === 'RB' ? 'RB' : 'WR', x, y);
        e.key = k; e.label = ELIG.indexOf(k) + 1;
        e.maxSpd *= ocBoost;
        this.recv[k] = e;
        if (this.isRun) {
          e.job = k === 'RB' ? 'rbrun' : (k === 'TE' ? 'rblock' : 'stalk');
        } else {
          const rname = play.r[k];
          e.route = rname;
          const inSign = k === 'RB' ? (U.chance(0.5) ? 1 : -1) * -1 : (y < by ? 1 : -1);
          e.inSign = inSign;
          e.pts = ROUTES[rname].pts.map(([dx, dyIn]) => [Math.min(108, L + dx), U.clamp(y + dyIn * inSign, 1.6, FW - 1.6)]);
          e.routeEnd = ROUTES[rname].end;
          e.wp = 0;
          e.job = 'route';
          if (k === 'RB' && U.chance(0.3) && rname === 'checkdown') e.job = 'pblock';
        }
      }
      if (this.isRun) {
        this.center.lvl2 = true;
        this.recv.TE.lvl2 = true;
        const gapSide = U.chance(0.5) ? -1 : 1;
        this.runGap = { y: U.clamp(by + gapSide * play.gap, 3, FW - 3), side: gapSide };
        const rb = this.recv.RB;
        rb.x = L - 5.4; rb.y = by;
      }
      // Defense: 4 DL, 3 LB, 2 CB, 2 S.
      this.dl = [[-1.4, 'DL'], [1.4, 'DL'], [-4.3, 'DL'], [4.3, 'DL']].map(([dy], i) => {
        const e = this.add(clu.DL[i], 'cpu', 'DL', L + 1.1, by + dy);
        e.job = 'rush'; e.shedNeed = U.rnd(2.3, 3.6);
        return e;
      });
      this.lb = [-4.5, 0, 4.5].map((dy, i) => { const e = this.add(clu.LB[i], 'cpu', 'LB', L + 5, by + dy); e.zoneY = by + dy * 1.6; return e; });
      const wrs = [this.recv.WR1, this.recv.WR2, this.recv.WR3];
      const top = wrs.slice().sort((a, b) => a.y - b.y)[0], bot = wrs.slice().sort((a, b) => b.y - a.y)[0];
      const slot = wrs.find((w) => w !== top && w !== bot);
      this.cb = [top, bot].map((w, i) => {
        const e = this.add(clu.CB[i], 'cpu', 'CB', w.x + U.rnd(4.5, 7), w.y + (w.y < by ? 1 : -1));
        e.job = 'man'; e.target = w; return e;
      });
      this.s = [-9, 9].map((dy, i) => { const e = this.add(clu.S[i], 'cpu', 'S', L + U.rnd(11, 14), by + dy); e.half = i === 0 ? [0, MID] : [MID, FW]; return e; });
      for (const e of [...this.dl, ...this.lb, ...this.cb, ...this.s]) {
        const cov = e.r('cov') * 0.6 + e.r('awr') * 0.4;
        e.lag = (0.1 + (100 - cov) / 100 * 0.5) * this.d.lag;
      }
      // Coverage call.
      const r = Math.random();
      const third = this.cfg.down === 3 && this.cfg.toGo >= 7;
      this.coverage = r < (third ? 0.4 : 0.5) ? 'man_free' : r < 0.75 ? 'man_two' : 'blitz';
      const [sStrong, sFree] = slot.y < by ? [this.s[0], this.s[1]] : [this.s[1], this.s[0]];
      const [lbA, lbB, lbC] = this.lb;
      const te = this.recv.TE, rb = this.recv.RB;
      if (this.coverage === 'man_free') {
        sStrong.job = 'man'; sStrong.target = slot;
        sFree.job = 'deep'; sFree.half = [0, FW];
        lbB.job = 'man'; lbB.target = te;
        lbA.job = 'man'; lbA.target = rb;
        lbC.job = 'hook';
      } else if (this.coverage === 'man_two') {
        this.s.forEach((e) => { e.job = 'deep'; });
        lbA.job = 'man'; lbA.target = slot;
        lbB.job = 'man'; lbB.target = te;
        lbC.job = 'man'; lbC.target = rb;
      } else {
        sStrong.job = 'man'; sStrong.target = slot;
        sFree.job = 'man'; sFree.target = te;
        lbB.job = 'man'; lbB.target = rb;
        lbA.job = 'rush'; lbA.shedNeed = 1.2; lbC.job = 'rush'; lbC.shedNeed = 1.2;
        lbA.blitz = lbC.blitz = true;
      }
      for (const e of this.ents) if (e.team === 'cpu' && e.job === 'man' && e.target && e.target.job === 'pblock') e.job = 'spy';
      if (this.isRun) {
        const pairs = [[this.ol[1], this.dl[0]], [this.ol[3], this.dl[1]], [this.ol[0], this.dl[2]], [this.ol[4], this.dl[3]]];
        for (const [o, d] of pairs) o.assign = d;
        this.center.assign = this.lb[1];
        this.recv.TE.assign = this.recv.TE.y < by ? this.lb[0] : this.lb[2];
      }
      if (this.isRun) for (const e of this.ents) if (e.team === 'cpu' && e.job !== 'rush') e.runRead = (e.role === 'LB' ? 0.42 : 0.3) + e.lag;
      this.ball.holder = this.center;
      this.ball.x = this.center.x + 0.4; this.ball.y = this.center.y; this.ball.z = 0.3;
      this.camTarget = L + 9;
    }

    setupKickReturn() {
      const c = this.cfg, ulu = c.userLu, clu = c.cpuLu;
      const kick = c.kick; // {land, landY, T}
      const cand = [ulu.RB[0], ...ulu.WR].filter(Boolean).sort((a, b) => b.r.spd - a.r.spd);
      const retP = cand[0];
      this.returner = this.add(retP, 'user', 'KR', 3, MID);
      this.returner.job = 'kr_field';
      const used = new Set([retP.id]);
      const pool = [...ulu.WR, ...ulu.TE, ...ulu.RB, ...ulu.OL, ...ulu.QB].filter((p) => p && !used.has(p.id));
      const blockerPos = [[52, 8], [52, 18], [52, 27], [52, 36], [52, 46], [38, 14], [38, 27], [38, 40], [22, 21], [22, 32]];
      blockerPos.forEach(([x, y], i) => { const p = pool[i] || ulu.OL[i % 5]; const e = this.add(p, 'user', 'KB', x, y); e.job = 'kr_block'; e.home = [x, y]; });
      const kicker = this.add(clu.K[0], 'cpu', 'K', 67.5, MID - 1);
      kicker.job = 'kicker';
      this.kicker = kicker;
      const cov = [...clu.LB, ...clu.CB, ...clu.S, ...clu.WR.slice(0, 1), ...clu.DL.slice(0, 2)].slice(0, 10);
      cov.forEach((p, i) => {
        const y = 4 + i * 5 + (i >= 5 ? 1 : 0);
        const e = this.add(p, 'cpu', 'KC', 65.5, y);
        e.job = 'kc_wait'; e.lane = y;
        e.lag = 0.2;
      });
      this.ball.holder = null;
      this.ball.state = 'tee';
      this.ball.x = 65; this.ball.y = MID; this.ball.z = 0.3;
      this.kick = kick;
      this.camTarget = 50;
      this.phase = 'live';
    }

    setupFieldGoal() {
      const c = this.cfg, ulu = c.userLu, clu = c.cpuLu;
      const L = c.los, by = c.ballY;
      this.holdX = L - 7;
      [-2.6, -1.3, 0, 1.3, 2.6, -3.9, 3.9].forEach((dy, i) => {
        const p = i < 5 ? ulu.OL[i] : ulu.TE[0] || ulu.OL[0];
        const e = this.add(p, 'user', 'OL', L - 0.7, by + dy);
        e.job = 'fgblock';
        if (i === 2) this.center = e;
      });
      this.holder = this.add(ulu.QB[1] || ulu.QB[0], 'user', 'H', this.holdX, by);
      this.holder.job = 'holder';
      this.kicker = this.add(ulu.K[0], 'user', 'K', this.holdX - 2.8, by - 1.6);
      this.kicker.job = 'fgkicker';
      [-1.4, 1.4, -4.1, 4.1].forEach((dy, i) => { const e = this.add(clu.DL[i], 'cpu', 'DL', L + 1.1, by + dy); e.job = 'rush'; e.shedNeed = 9; });
      [-6.5, 6.5].forEach((dy, i) => { const e = this.add(clu.LB[i], 'cpu', 'LB', L + 1.8, by + dy); e.job = 'rush'; e.shedNeed = 9; });
      this.ball.holder = this.center;
      this.ball.x = this.center.x + 0.4; this.ball.y = by; this.ball.z = 0.3;
      this.fgDist = Math.round(110 - this.holdX);
      this.wind = c.wind || { x: 0, y: 0 };
      this.fgState = 'aim';
      this.camTarget = this.holdX + 20;
      this.phase = 'live';
      this.kickPower = 0; this.kickAngle = 0; this.kickCharge = 0; this.kickChargeDir = 1;
      this.ptrArmed = !I.ptr.down;
    }

    // ================= SNAP =================
    snap() {
      if (this.phase !== 'pre') return;
      I.clearTaps(); // the tap that snapped the ball must not count as a throw or juke
      this.phase = 'live';
      this.tl = 0;
      const b = this.ball;
      b.state = 'snap'; b.holder = null;
      b.sx = b.x; b.sy = b.y; b.t = 0; b.T = this.isRun ? 0.22 : 0.32;
      this.ptrArmed = !I.ptr.down;
      PG.Audio.play('hut');
      for (const e of this.ents) if (e.team === 'cpu' && e.job === 'rush') e.react = U.rnd(0.05, 0.25);
    }

    // ================= MAIN UPDATE =================
    update(dt) {
      this.t += dt;
      for (const m of this.msgs) m.t += dt;
      this.msgs = this.msgs.filter((m) => m.t < 1.6);
      if (this.phase === 'pre') { this.animate(dt); this.updateCamera(dt); return; }
      if (this.phase === 'over') { this.animate(dt); return; }
      this.tl += dt;
      for (const e of this.ents) {
        e.hist.unshift({ x: e.x, y: e.y, vx: e.vx, vy: e.vy });
        if (e.hist.length > 50) e.hist.pop();
        if (e.stun > 0) e.stun -= dt;
        if (e.tackleCD > 0) e.tackleCD -= dt;
        if (e.beat > 0) e.beat -= dt;
        if (e.jukeT > 0) e.jukeT -= dt;
        if (e.jukeCD > 0) e.jukeCD -= dt;
        if (e.stumble > 0) e.stumble -= dt;
        if (e.poseT > 0) { e.poseT -= dt; if (e.poseT <= 0) e.pose = null; }
      }
      if (this.krKneelWindow > 0) this.krKneelWindow -= dt;
      if (this.phase === 'live') {
        this.checkHandoff();
        if (this.kind === 'fg') this.updateFG(dt);
        else this.control(dt);
      }
      for (const e of this.ents) this.think(e, dt);
      this.blocks(dt);
      this.physics(dt);
      this.updateBall(dt);
      if (this.phase === 'live' && this.kind !== 'fg') { this.tackles(); this.bounds(); }
      if (this.phase === 'dead') { this.deadT -= dt; if (this.deadT <= 0) this.phase = 'over'; }
      this.animate(dt);
      this.updateCamera(dt);
    }

    updateCamera(dt) {
      const b = this.ball;
      let tx = this.camTarget;
      if (this.phase !== 'pre') {
        if (this.kind === 'fg') tx = b.state === 'air' ? b.x + 6 : this.holdX + 20;
        else if (b.state === 'air') tx = U.lerp(b.x, b.tx, 0.5) + 2;
        else if (this.carrier) tx = this.carrier.x + (this.carrier.team === 'user' ? 9 : -9) * (this.kind === 'kickret' && this.ball.state !== 'held' ? 0 : 1);
        else if (b.state === 'tee') tx = 55;
        else if (this.kind === 'kickret') tx = b.x;
        else tx = b.x + 8;
      }
      R.cam.x = R.clampCam(U.lerp(R.cam.x, tx, Math.min(1, dt * (b.state === 'air' ? 3.5 : 5))));
    }

    checkHandoff() {
      if (this.kind !== 'offense' || !this.isRun || this.handed || this.ball.holder !== this.qb) return;
      const rb = this.recv.RB;
      if (this.qb.down) return;
      if ((U.dist(this.qb.x, this.qb.y, rb.x, rb.y) < 1.25 && this.tl > 0.3) || this.tl > 1.3) {
        this.handed = true;
        this.ball.holder = rb;
        this.carrier = rb; this.ctrl = rb;
        rb.stamina = 1;
        rb.x = Math.max(rb.x, this.qb.x - 0.3);
        this.qb.pose = 'hold'; this.qb.poseT = 0.3;
        this.toPursuit();
      }
    }

    // ================= USER CONTROL =================
    control(dt) {
      const b = this.ball;
      const qb = this.qb;
      // Pre-throw QB in the pocket.
      if (this.kind === 'offense' && !this.isRun && !this.passThrown && b.holder === qb && !this.crossed && !qb.down) {
        this.ctrl = qb;
        const mv = I.move();
        const autoDrop = !mv.any && this.tl < 0.7;
        if (autoDrop) this.seek(qb, this.cfg.los - 7, this.cfg.ballY, 0.6);
        else { qb.dvx = mv.x * qb.maxSpd * 0.8; qb.dvy = mv.y * qb.maxSpd * 0.8; }
        if (qb.x > this.cfg.los + 0.25) {
          this.crossed = true; this.carrier = qb; this.ctrl = qb; this.aim = null;
          this.say('QB SCRAMBLE');
          this.toPursuit();
        } else {
          this.updateAim();
          // A quick tap or click on (or near) a receiver throws him a lead pass.
          const tap = I.tap();
          if (tap && this.canThrow()) {
            const r = this.receiverAt(tap.x, tap.y);
            if (r) { const [lx, ly] = this.leadPoint(r); const a = this.clampThrow(lx, ly); this.throwTo(a.x, a.y); }
          }
        }
        return;
      }
      if (this.kind === 'offense' && this.isRun && !this.handed) return; // AI handoff in progress
      if (this.kind === 'kickret' && !this.carrier) return;
      const c = this.ctrl;
      if (!c || c.down) return;
      if (this.carrier === c) this.controlCarrier(c, dt);
      else this.controlChaser(c, dt);
    }

    controlCarrier(c, dt) {
      if (c.diveT > 0) return;
      const mv = I.move();
      let fwd = 0.88;
      if (mv.x < -0.3) fwd = mv.x * 0.55;
      const pt = I.ptr;
      let vy = mv.y;
      if (pt.down && !mv.any) {
        const [, py] = R.unproject(pt.x, pt.y);
        vy = U.clamp((py - c.y) / 2.5, -1, 1);
        const [px] = R.unproject(pt.x, pt.y);
        if (px < c.x - 3) fwd = -0.4;
      }
      const sprint = (I.down('ShiftLeft', 'ShiftRight') || I.btn.sprint || mv.x > 0.4) && c.stamina > 0.05;
      if (sprint) c.stamina = Math.max(0, c.stamina - dt * 0.38); else c.stamina = Math.min(1, c.stamina + dt * 0.16);
      let spd = c.maxSpd * (sprint ? 1.0 : 0.9) * (c.stumble > 0 ? 0.55 : 1) * 0.97;
      if (this.kind === 'kickret' && this.krKneelWindow > 0 && !mv.any && !pt.down && this.tl - this.catchT < 0.35) spd *= 0.2;
      let dx = fwd, dy = vy * 0.9;
      const m = Math.hypot(dx, dy);
      if (m > 1) { dx /= m; dy /= m; }
      c.dvx = dx * spd; c.dvy = dy * spd;
      if (c.jukeT > 0) { c.dvy = c.jukeDir * (5 + c.r('agi') * 0.04); c.dvx *= 0.7; }
      const tap = I.tap();
      if ((I.hit('Space', 'KeyJ') || I.buttonHit('juke') || tap) && c.jukeCD <= 0) this.juke(c, mv.y);
      if (I.hit('KeyF', 'KeyE', 'KeyX') || I.buttonHit('dive') || I.hit('MouseRight')) this.dive(c);
      if (this.kind === 'kickret' && this.krKneelWindow > 0 && (I.hit('KeyK') || I.buttonHit('kneel'))) {
        this.krKneelWindow = 0;
        this.end('touchback', { spot: 25 });
        this.say('TOUCHBACK');
      }
    }

    controlChaser(c, dt) {
      const mv = I.move();
      const tgt = this.carrier;
      if (mv.any) { c.dvx = mv.x * c.maxSpd; c.dvy = mv.y * c.maxSpd; }
      else if (I.ptr.down) {
        const [px, py] = R.unproject(I.ptr.x, I.ptr.y);
        this.seek(c, px, py, 1);
      } else if (tgt) this.pursue(c, tgt, 0.85);
      if ((I.hit('KeyF', 'KeyE', 'KeyX', 'Space') || I.buttonHit('dive')) && tgt && U.dist(c.x, c.y, tgt.x, tgt.y) < 2.6) this.dive(c, tgt);
    }

    juke(c, mvy) {
      let dir = Math.sign(mvy);
      if (!dir) {
        const near = this.nearestOpp(c);
        dir = near ? (near.y < c.y ? 1 : -1) : (U.chance(0.5) ? 1 : -1);
      }
      if ((c.y < 3 && dir < 0) || (c.y > FW - 3 && dir > 0)) dir = -dir;
      c.jukeDir = dir; c.jukeT = 0.28; c.jukeCD = 0.8;
      c.pose = 'crouch'; c.poseT = 0.2;
      PG.Audio.play('juke');
    }

    dive(c, target) {
      if (c.diveT > 0 || c.down) return;
      c.diveT = 0.5; c.pose = 'dive'; c.poseT = 0.5;
      const dir = target ? Math.sign(target.x - c.x) || 1 : (c.team === 'user' ? 1 : -1);
      const tx = target ? target.x - c.x : dir, ty = target ? target.y - c.y : 0;
      const m = Math.hypot(tx, ty) || 1;
      const sp = Math.max(c.speed(), c.maxSpd) * 1.05;
      c.vx = tx / m * sp; c.vy = ty / m * sp * 0.6;
      c.dvx = c.vx; c.dvy = c.vy;
      c.dir = Math.sign(c.vx) || c.dir;
      PG.Audio.play('dive');
    }

    // Receiver under a screen point (logical px): the sprite box, generously padded for fingers.
    receiverAt(px, py) {
      let best = null, bd = 1e9;
      for (const k of ELIG) {
        const e = this.recv[k];
        if (e.down || e.job === 'pblock') continue;
        const [sx, sy] = R.project(e.x, e.y);
        const dx = px - sx, dy = py - (sy - 11);
        if (Math.abs(dx) > 16 || dy < -24 || dy > 16) continue;
        const d = dx * dx + dy * dy;
        if (d < bd) { bd = d; best = e; }
      }
      return best;
    }

    // ---- aiming & throwing ----
    canThrow() {
      return this.kind === 'offense' && !this.isRun && !this.passThrown && this.ball.holder === this.qb && !this.crossed && !this.qb.down && this.tl > 0.3;
    }
    updateAim() {
      const p = I.ptr;
      if (!p.down) this.ptrArmed = true;
      if (!this.canThrow()) { this.aim = null; return; }
      const mode = PG.Store.settings.aimMode;
      if (p.down && this.ptrArmed && (p.moved || mode === 'point')) {
        let tx, ty;
        if (mode === 'pull') {
          const dx = (p.sx - p.x) / R.PXX * 4.4, dy = (p.sy - p.y) / R.PXY * 1.5;
          tx = this.qb.x + dx; ty = this.qb.y + dy;
        } else {
          [tx, ty] = R.unproject(p.x, p.y);
        }
        this.aim = this.clampThrow(tx, ty);
      }
      if (p.justUp && this.aim && this.ptrArmed) {
        const len = Math.hypot(p.upX - p.sx, p.upY - p.sy);
        if (mode === 'point' || len > 10) this.throwTo(this.aim.x, this.aim.y);
        this.aim = null;
      } else if (!p.down) this.aim = null;
      // Keyboard throws: 1-5 lead the labelled receiver.
      for (const k of ELIG) {
        const e = this.recv[k];
        if (I.hit('Digit' + e.label, 'Numpad' + e.label)) {
          const [lx, ly] = this.leadPoint(e);
          const a = this.clampThrow(lx, ly);
          this.throwTo(a.x, a.y);
          break;
        }
      }
    }
    maxThrow() { return 40 + this.qb.r('arm') * 0.3; }
    clampThrow(tx, ty) {
      const qb = this.qb;
      let dx = tx - qb.x, dy = ty - qb.y;
      const d = Math.hypot(dx, dy), mx = this.maxThrow();
      if (d > mx) { dx *= mx / d; dy *= mx / d; }
      return { x: qb.x + dx, y: U.clamp(qb.y + dy, -2, FW + 2), d: Math.min(d, mx) };
    }
    throwSpeed() { return 14 + this.qb.r('arm') * 0.13; }
    flightTime(d) { return 0.22 + d / this.throwSpeed() + d * d * 0.00035; }
    leadPoint(e) {
      const qb = this.qb;
      let px = e.x, py = e.y;
      for (let i = 0; i < 4; i++) {
        const T = this.flightTime(Math.hypot(px - qb.x, py - qb.y));
        px = e.x + e.vx * T; py = e.y + e.vy * T;
      }
      return [px, U.clamp(py, 1, FW - 1)];
    }
    pressure() {
      let n = 0;
      for (const e of this.ents) if (e.team === 'cpu' && !e.down && !e.eng && e.engBy.length === 0 && U.dist(e.x, e.y, this.qb.x, this.qb.y) < 2.8) n++;
      return n;
    }
    throwError(d) {
      const acc = this.qb.r('acc') * Pl.formFactor(this.qb.p);
      let sigma = (0.3 + d * 0.042) * (0.35 + (100 - acc) / 100 * 1.7);
      if (this.pressure()) sigma *= 1.6;
      if (this.qb.speed() > 3) sigma *= 1.25;
      return sigma;
    }
    throwTo(tx, ty) {
      const qb = this.qb, b = this.ball;
      const d = Math.hypot(tx - qb.x, ty - qb.y);
      const sigma = this.throwError(d);
      tx += U.gauss() * sigma; ty += U.gauss() * sigma * 0.8;
      const d2 = Math.hypot(tx - qb.x, ty - qb.y);
      const T = this.flightTime(d2);
      const z0 = 2.0, zEnd = 1.4;
      b.state = 'air'; b.holder = null;
      b.x = qb.x + 0.3; b.y = qb.y; b.z = z0;
      b.vx = (tx - b.x) / T; b.vy = (ty - b.y) / T; b.vz = (zEnd - z0 + 0.5 * G * T * T) / T;
      b.tx = tx; b.ty = ty; b.T = T; b.t = 0; b.attempted = new Set(); b.tipped = false; b.near = new Map();
      this.passThrown = true; this.aim = null; this.ctrl = null;
      qb.pose = 'throw'; qb.poseF = 1; qb.poseT = 0.35;
      this.rec(qb.p, 'pa');
      PG.Audio.play('throw');
      this.onThrow(tx, ty, T);
    }
    onThrow(tx, ty, T) {
      // Receivers: the one who can get there first tracks the ball.
      let best = null, bt = 1e9;
      for (const k of ELIG) {
        const e = this.recv[k];
        if (e.down || e.job === 'pblock') continue;
        const t = U.dist(e.x, e.y, tx, ty) / e.maxSpd;
        if (t < bt) { bt = t; best = e; }
      }
      if (best && bt < T + 0.9) { best.job = 'track'; this.target = best; }
      for (const e of this.ents) {
        if (e.team !== 'cpu' || e.down || e.eng || e.engBy.length) continue;
        const reach = U.dist(e.x, e.y, tx, ty) / e.maxSpd;
        e.hawkDelay = e.lag * 1.4 + 0.12;
        if (reach + e.hawkDelay < T + 0.1) e.hawk = true;
        else if (e.job !== 'rush' && reach < T + 2.2) e.rally = true;
      }
    }

    // ================= FIELD GOAL =================
    updateFG(dt) {
      const p = I.ptr;
      if (this.fgState === 'aim') {
        if (!p.down) this.ptrArmed = true;
        let aimed = false;
        if (p.down && this.ptrArmed && p.moved) {
          const dx = p.sx - p.x, dy = p.sy - p.y;
          this.kickAngle = U.clamp(Math.atan2(dy / R.PXY * 0.35, Math.max(4, dx) / R.PXX), -0.38, 0.38);
          this.kickPower = U.clamp(Math.hypot(dx, dy * 0.6) / 120, 0.12, 1);
          aimed = true;
          this.fgAiming = true;
        }
        if (p.justUp && this.fgAiming && this.ptrArmed) { this.fgAiming = false; if (Math.hypot(p.upX - p.sx, p.upY - p.sy) > 10) this.startKick(); return; }
        if (!p.down) this.fgAiming = false;
        // Keyboard: up/down aim, hold space to charge, release to kick.
        if (I.down('ArrowUp', 'KeyW')) { this.kickAngle = U.clamp(this.kickAngle - dt * 0.35, -0.38, 0.38); this.fgKeyAim = true; }
        if (I.down('ArrowDown', 'KeyS')) { this.kickAngle = U.clamp(this.kickAngle + dt * 0.35, -0.38, 0.38); this.fgKeyAim = true; }
        if (I.down('Space', 'Enter')) {
          this.kickCharge += this.kickChargeDir * dt * 0.9;
          if (this.kickCharge >= 1) { this.kickCharge = 1; this.kickChargeDir = -1; }
          if (this.kickCharge <= 0.05) { this.kickCharge = 0.05; this.kickChargeDir = 1; }
          this.kickPower = this.kickCharge; this.charging = true; this.fgKeyAim = true;
        } else if (this.charging) { this.charging = false; this.startKick(); }
        this.fgShowAim = aimed || this.fgKeyAim;
      } else if (this.fgState === 'snap') {
        this.fgT += dt;
        if (this.fgT > 0.75) this.launchKick();
      }
    }
    startKick() {
      this.fgState = 'snap'; this.fgT = 0;
      const b = this.ball;
      b.state = 'snap'; b.holder = null; b.sx = b.x; b.sy = b.y; b.t = 0; b.T = 0.32;
      this.fgSnapTo = this.holder;
      PG.Audio.play('hut');
      for (const e of this.ents) if (e.team === 'cpu') e.react = 0.05;
    }
    kickV0() { return 20 + 7.6 * (this.kicker.r('kpw') * Pl.formFactor(this.kicker.p)) / 99; }
    launchKick() {
      const k = this.kicker, b = this.ball;
      this.fgState = 'flight';
      const kac = k.r('kac') + (this.cfg.stBonus || 0) * 3;
      const err = U.gauss() * ((100 - kac) / 100 * 0.05 + Math.max(0, this.kickPower - 0.78) * 0.09);
      const ang = this.kickAngle + err;
      const v0 = this.kickV0() * (0.5 + 0.5 * this.kickPower);
      const lift = 0.66; // ~38 degrees
      b.state = 'air'; b.kicked = true; b.holder = null;
      b.x = this.holdX + 0.3; b.y = this.cfg.ballY; b.z = 0.3;
      b.vx = v0 * Math.cos(lift) * Math.cos(ang); b.vy = v0 * Math.cos(lift) * Math.sin(ang); b.vz = v0 * Math.sin(lift);
      b.t = 0; b.tx = 110; b.ty = MID; b.T = 3;
      k.pose = 'kick'; k.poseF = 1; k.poseT = 0.5;
      PG.Audio.play('kick');
      this.rec(k.p, this.cfg.isPAT ? 'xpa' : 'fga');
    }
    // Ballistic preview of the kick for drawing (first part only).
    kickPreview() {
      const v0 = this.kickV0() * (0.5 + 0.5 * this.kickPower), lift = 0.66, ang = this.kickAngle;
      const vx = v0 * Math.cos(lift) * Math.cos(ang), vy = v0 * Math.cos(lift) * Math.sin(ang), vz = v0 * Math.sin(lift);
      const pts = [];
      const tEnd = (2 * vz / G) * 0.38;
      for (let i = 1; i <= 12; i++) {
        const t = tEnd * i / 12;
        pts.push([this.holdX + vx * t, this.cfg.ballY + vy * t, 0.3 + vz * t - 0.5 * G * t * t]);
      }
      return pts;
    }

    // ================= AI =================
    seek(e, tx, ty, frac = 1, arrive = 0.8) {
      const dx = tx - e.x, dy = ty - e.y;
      const d = Math.hypot(dx, dy);
      if (d < 0.05) { e.dvx = 0; e.dvy = 0; return d; }
      let sp = e.maxSpd * frac;
      if (arrive > 0 && d < arrive * 2) sp *= Math.max(0.15, d / (arrive * 2));
      e.dvx = dx / d * sp; e.dvy = dy / d * sp;
      return d;
    }
    pursue(e, t, aw) {
      let px = t.x, py = t.y;
      const k = aw != null ? aw : 0.55 + e.r('awr') / 220;
      for (let i = 0; i < 3; i++) {
        const tt = Math.min(1.1, U.dist(e.x, e.y, px, py) / e.maxSpd);
        px = t.x + t.vx * tt * k; py = t.y + t.vy * tt * k;
      }
      this.seek(e, px, py, 1, 0);
    }
    nearestOpp(e, filter) {
      let best = null, bd = 1e9;
      for (const o of this.ents) {
        if (o.team === e.team || o.down) continue;
        if (filter && !filter(o)) continue;
        const d = U.dist(o.x, o.y, e.x, e.y);
        if (d < bd) { bd = d; best = o; }
      }
      return best;
    }
    toPursuit() {
      for (const e of this.ents) {
        if (e === this.carrier) continue;
        if (e.team !== this.carrier.team) {
          e.job = 'pursue'; e.hawk = false; e.rally = false;
          // Defenders take good angles and close a little faster than the carrier.
          if (e.team === 'cpu' && !e.boosted && (this.caught || this.kind === 'kickret')) { e.boosted = true; e.maxSpd *= this.caught ? 1.09 : 1.045; }
        }
        else e.job = 'lead';
      }
    }

    think(e, dt) {
      if (e.down) { e.dvx = 0; e.dvy = 0; return; }
      if (e === this.ctrl && this.phase === 'live') return;
      if (e.diveT > 0) return;
      if (e.stun > 0) { e.dvx = 0; e.dvy = 0; return; }
      if (this.phase !== 'live') { e.dvx *= 0.9; e.dvy *= 0.9; if (this.phase === 'dead' && e.team === this.celebrateTeam && e.celebrate) { e.pose = 'celebrate'; e.poseT = 0.3; } return; }
      if (e.react > 0) { e.react -= dt; e.dvx = 0; e.dvy = 0; return; }
      if (e === this.carrier) { this.aiCarrier(e); return; }
      const L = this.cfg.los, b = this.ball;
      if (this.isRun && e.team === 'cpu' && e.runRead > 0 && e.job !== 'rush') {
        e.runRead -= dt;
        e.dvx = Math.max(0, e.dvx * 0.85); e.dvy *= 0.85;
        return;
      }
      // Loose ball: everyone near goes for it.
      if (b.state === 'loose') { this.seek(e, b.x, b.y, 1, 0); return; }
      switch (e.job) {
        case 'qb': {
          if (this.isRun && !this.handed) {
            const rb = this.recv.RB;
            if (this.tl > 0.15) this.seek(e, rb.x + 0.3, rb.y, 0.7, 0);
            else { e.dvx = 0; e.dvy = 0; }
          } else { e.dvx *= 0.8; e.dvy *= 0.8; }
          break;
        }
        case 'pblock': {
          if (e.eng) break;
          const threat = this.passThreat(e);
          if (threat) {
            const qb = this.qb;
            const dx = qb.x - threat.x, dy = qb.y - threat.y, d = Math.hypot(dx, dy) || 1;
            this.seek(e, threat.x + dx / d * 0.9, threat.y + dy / d * 0.9, 0.9, 0.3);
          } else if (e.home) this.seek(e, e.home[0], e.home[1], 0.5);
          break;
        }
        case 'rblock': case 'stalk': case 'lead': case 'kr_block': {
          if (e.eng) break;
          if (e.job === 'kr_block' && !this.carrier) {
            const back = this.kick ? Math.max(this.kick.land + 14, 18) : 20;
            this.seek(e, Math.min(e.home[0], back + (e.home[0] - 22) * 0.35), e.home[1] * 0.7 + MID * 0.3, 0.75);
            break;
          }
          const ref = this.carrier || this.recv && this.recv.RB || this.qb;
          const a = e.assign;
          const t = a && !a.down && !a.engBy.length && this.tl < 1.6 ? a : this.blockTarget(e, ref);
          if (t) this.seek(e, t.x - (ref && ref.team === 'user' ? 0.5 : -0.5), t.y, 1, 0);
          else if (ref) this.seek(e, ref.x + (ref.team === 'user' ? 4 : -4), ref.y + (e.y < ref.y ? -3 : 3), 0.8);
          break;
        }
        case 'route': this.runRoute(e); break;
        case 'open': this.getOpen(e); break;
        case 'track': {
          if (b.state !== 'air') { e.job = 'open'; break; }
          const rem = Math.max(0.05, b.T - b.t);
          const d = U.dist(e.x, e.y, b.tx, b.ty);
          const sp = Math.min(e.maxSpd, d / rem + 1.5);
          this.seek(e, b.tx, b.ty, sp / e.maxSpd, 0.3);
          break;
        }
        case 'rbrun': {
          if (this.handed) break;
          const gy = this.runGap.y;
          const mx = L - 4.2;
          if (e.x < mx - 0.3) this.seek(e, mx, U.lerp(this.cfg.ballY, gy, 0.35), 0.95, 0);
          else this.seek(e, L, gy, 0.95, 0);
          break;
        }
        case 'rush': this.aiRush(e); break;
        case 'man': this.aiMan(e, dt); break;
        case 'deep': this.aiDeep(e); break;
        case 'hook': this.aiHook(e); break;
        case 'spy': {
          const qb = this.qb;
          this.seek(e, L + 4, qb.y, 0.7);
          if (this.crossed || this.carrier) e.job = 'pursue';
          break;
        }
        case 'pursue': {
          const t = this.carrier || (b.state === 'air' ? null : this.qb);
          if (t) this.pursue(e, t);
          break;
        }
        case 'kicker': {
          if (b.state === 'tee') {
            if (this.t > 0.5) this.seek(e, b.x - 0.2, b.y, 0.5, 0);
            if (this.t > 1.0) this.kickoffLaunch();
          } else if (this.carrier) this.pursue(e, this.carrier, 0.5);
          else this.seek(e, 40, MID, 0.6);
          break;
        }
        case 'kc_wait': if (b.state !== 'tee') { e.job = 'kc_run'; e.react = U.rnd(0, 0.15); } break;
        case 'kc_run': {
          if (this.carrier) { e.job = 'pursue'; break; }
          const land = this.kick;
          this.seek(e, land.land + 14 + Math.abs(e.lane - land.landY) * 0.3, U.lerp(e.lane, land.landY, 0.45), 1, 0);
          break;
        }
        case 'kr_field': {
          if (b.state === 'air') {
            const rem = Math.max(0.05, b.T - b.t);
            const d = this.seek(e, b.tx, b.ty, 1, 0.2);
            if (d / rem < e.maxSpd * 0.5) { e.dvx *= 0.5; e.dvy *= 0.5; }
          } else if (b.state === 'ground') this.seek(e, b.x, b.y, 1, 0);
          break;
        }
        case 'fgblock': case 'holder': case 'fgkicker': {
          e.dvx = 0; e.dvy = 0;
          if (e.job === 'fgkicker' && this.fgState === 'snap' && this.fgT > 0.35) this.seek(e, this.holdX - 0.5, this.cfg.ballY - 0.4, 0.35, 0);
          break;
        }
        case 'chase': if (this.carrier) this.pursue(e, this.carrier); break;
        default: e.dvx *= 0.85; e.dvy *= 0.85;
      }
      if (b.state === 'air' && e.team === 'cpu' && (e.hawk || e.rally) && !e.eng) this.aiHawk(e, dt);
    }

    runRoute(e) {
      if (this.handed || this.crossed) { e.job = 'lead'; return; }
      const p = e.pts[e.wp];
      if (!p) { e.job = e.routeEnd === 'sit' ? 'open' : 'open'; return; }
      const d = U.dist(e.x, e.y, p[0], p[1]);
      // Cut sharpness depends on agility.
      const slow = d < 1.2 && e.wp < e.pts.length - 1 ? 0.65 + e.r('agi') / 400 : 1;
      this.seek(e, p[0], p[1], slow, 0);
      if (d < 0.7) {
        e.wp++;
        if (e.wp >= e.pts.length) {
          if (e.routeEnd === 'run') {
            const a = e.pts[e.pts.length - 2] || [e.x - 1, e.y];
            const dx = p[0] - a[0], dy = p[1] - a[1], m = Math.hypot(dx, dy) || 1;
            e.pts.push([Math.min(108, p[0] + dx / m * 25), U.clamp(p[1] + dy / m * 25, 2, FW - 2)]);
            e.routeEnd = 'open';
          } else e.job = 'open';
        }
      }
    }
    getOpen(e) {
      // Settle and drift away from the nearest defender; mirror a scrambling QB.
      const near = this.nearestOpp(e);
      let tx = e.x, ty = e.y;
      if (near && U.dist(near.x, near.y, e.x, e.y) < 3.5) ty += (e.y < near.y ? -1 : 1) * 2.5;
      if (this.qb && this.qb.speed() > 2.5) ty += Math.sign(this.qb.vy) * 2;
      tx = Math.min(tx, 108);
      this.seek(e, tx, U.clamp(ty, 2, FW - 2), 0.45, 0.6);
    }
    passThreat(e) {
      let best = null, bd = 1e9;
      for (const o of this.ents) {
        if (o.team !== 'cpu' || o.down || o.job !== 'rush') continue;
        if (o.engBy.length >= 2 || (o.beat > 0 && o.beatBy === e)) continue;
        const d = U.dist(o.x, o.y, e.x, e.y) + (o.engBy.length ? 3 : 0);
        if (d < bd && d < 8) { bd = d; best = o; }
      }
      return best;
    }
    blockTarget(e, ref) {
      if (!ref) return null;
      let best = null, bd = 1e9;
      const lvl2 = e.lvl2 && this.ents.some((o) => o.team !== e.team && !o.down && !o.engBy.length && (o.role === 'LB' || o.role === 'S') && U.dist(o.x, o.y, ref.x, ref.y) < 14);
      for (const o of this.ents) {
        if (o.team === e.team || o.down || o.engBy.length >= 1 || o === this.carrier) continue;
        if (lvl2 && o.role !== 'LB' && o.role !== 'S') continue;
        if (o.beat > 0 && o.beatBy === e) continue;
        const dRef = U.dist(o.x, o.y, ref.x, ref.y);
        if (dRef > 14) continue;
        const d = U.dist(o.x, o.y, e.x, e.y) + dRef * 0.5;
        if (d < bd) { bd = d; best = o; }
      }
      return best;
    }
    aiRush(e) {
      if (e.eng || e.engBy.length) return;
      const tgt = this.carrier || (this.isRun && !this.handed ? this.recv.RB : this.qb) || this.holder;
      if (!tgt) return;
      if (this.isRun && e.runRead > 0) { e.runRead -= 1 / HZ; }
      // Edge rushers loop outside first.
      const edge = Math.abs(e.y - this.cfg.ballY) > 3.5 && !this.carrier && this.tl < 1.4;
      const ty = edge ? tgt.y + Math.sign(e.y - tgt.y) * 2.2 : tgt.y;
      if (this.carrier) this.pursue(e, tgt); else this.seek(e, tgt.x, ty, 1, 0);
    }
    aiMan(e, dt) {
      const r = e.target;
      if (!r || this.handed || this.carrier) { e.job = 'pursue'; return; }
      if (this.ball.state === 'air' && e.hawk) return;
      const lagN = Math.min(r.hist.length - 1, Math.round(e.lag * HZ));
      const h = r.hist[Math.max(0, lagN)] || r;
      const L = this.cfg.los;
      const depth = h.x - L;
      const cushion = this.tl < 0.9 ? 2.2 : depth > 10 ? 2.0 : 0.7;
      const tx = Math.max(L + 1.5, h.x + h.vx * 0.3 + cushion);
      const ty = h.y + h.vy * 0.3 + (h.y < MID ? 0.4 : -0.4);
      this.seek(e, tx, ty, 1, 0.15);
    }
    aiDeep(e) {
      if (this.handed || this.carrier) { e.job = 'pursue'; return; }
      const L = this.cfg.los;
      let deepest = null;
      for (const k of ELIG) {
        const r = this.recv[k];
        if (r.y < e.half[0] - 3 || r.y > e.half[1] + 3) continue;
        if (!deepest || r.x > deepest.x) deepest = r;
      }
      const cy = (e.half[0] + e.half[1]) / 2;
      const tx = Math.max(L + 13, deepest ? deepest.x + 7 : L + 13);
      const ty = deepest && deepest.x > L + 8 ? U.lerp(cy, deepest.y, 0.65) : cy;
      this.seek(e, tx, ty, 1, 0.3);
    }
    aiHook(e) {
      if (this.handed || this.carrier) { e.job = 'pursue'; return; }
      const L = this.cfg.los;
      const zx = L + 6, zy = e.zoneY;
      let thr = null, td = 7;
      for (const k of ELIG) {
        const r = this.recv[k];
        const d = U.dist(r.x, r.y, zx, zy);
        if (d < td) { td = d; thr = r; }
      }
      if (thr) this.seek(e, U.lerp(this.qb.x, thr.x, 0.75), U.lerp(this.qb.y, thr.y, 0.75), 0.9, 0.4);
      else this.seek(e, zx, U.lerp(zy, this.qb.y, 0.3), 0.6, 0.6);
    }
    aiHawk(e, dt) {
      const b = this.ball;
      if (b.state !== 'air' || b.kicked) return;
      if (e.hawkDelay > 0) { e.hawkDelay -= dt || 1 / HZ; return; }
      if (e.rally) { this.seek(e, b.tx + 1.5, b.ty + (e.y > b.ty ? 0.8 : -0.8), 1, 0); return; }
      const rem = Math.max(0.05, b.T - b.t);
      const d = U.dist(e.x, e.y, b.tx, b.ty);
      if (d / e.maxSpd < rem + 0.12) this.seek(e, b.tx, b.ty, 1, 0.2);
      else if (e.target) this.seek(e, e.target.x + 0.5, e.target.y, 1, 0);
    }
    // CPU ball carrier (interception / fumble return) runs for the user's goal line.
    aiCarrier(e) {
      const goal = e.team === 'cpu' ? -5 : 115;
      let ax = Math.sign(goal - e.x), ay = 0;
      for (const o of this.ents) {
        if (o.team === e.team || o.down) continue;
        const dx = e.x - o.x, dy = e.y - o.y, d = Math.hypot(dx, dy);
        if (d < 6 && d > 0.01) { ay += dy / d * (6 - d) / 6 * 1.4; ax += dx / d * (6 - d) / 12; }
      }
      if (e.y < 4) ay += 0.6; if (e.y > FW - 4) ay -= 0.6;
      const m = Math.hypot(ax, ay) || 1;
      e.dvx = ax / m * e.maxSpd * 0.97; e.dvy = ay / m * e.maxSpd * 0.97;
    }

    // ================= BLOCKING =================
    engage(b, d, need) {
      b.eng = d; d.engBy.push(b);
      if (!d.engBy.length || d.engBy.length === 1) { d.shed = 0; d.shedNeed = need != null ? need : d.shedNeed; }
    }
    disengage(d) {
      for (const b of d.engBy) { b.eng = null; b.beat = 0.8; b.beatBy = d; }
      d.engBy = [];
    }
    blocks(dt) {
      // New engagements.
      for (const b of this.ents) {
        if (b.down || b.eng || b === this.carrier || b === this.ctrl || b.beat > 0) continue;
        const blockerJobs = ['pblock', 'rblock', 'stalk', 'lead', 'kr_block', 'fgblock'];
        if (!blockerJobs.includes(b.job)) continue;
        if (b.job === 'kr_block' && !this.carrier) continue;
        for (const d of this.ents) {
          if (d.team === b.team || d.down || d === this.carrier || d.engBy.length >= 2 || d.stun > 0) continue;
          if (!['rush', 'pursue', 'kc_run', 'chase', 'man', 'deep', 'hook', 'spy'].includes(d.job)) continue;
          if (d.beat > 0 && d.beatBy === b) continue;
          if (b.lvl2 && this.tl < 1.4 && d.role !== 'LB' && d.role !== 'S' && d.role !== 'CB') continue;
          const runBlock = b.job === 'rblock' || b.job === 'stalk' || b.job === 'lead';
          if (runBlock && d.engBy.length) continue;
          if (runBlock && b.assign && b.assign !== d && !b.assign.down && !b.assign.engBy.length && this.tl < 1.0) continue;
          if (U.dist(b.x, b.y, d.x, d.y) < 0.95) {
            const run = this.handed || this.carrier;
            const need = b.job === 'pblock' || b.job === 'fgblock' ? d.shedNeed : run ? U.rnd(1.1, 2.3) : U.rnd(1.0, 1.8);
            this.engage(b, d, need);
            break;
          }
        }
      }
      // Resolve engagements.
      for (const d of this.ents) {
        if (!d.engBy.length) continue;
        d.engBy = d.engBy.filter((b) => b.eng === d && !b.down && U.dist(b.x, b.y, d.x, d.y) < 1.7);
        if (!d.engBy.length) continue;
        const passRush = d.job === 'rush' && !this.carrier && !(this.kind === 'offense' && this.isRun);
        const dp = passRush ? d.r('rsh') * 0.6 + d.r('str') * 0.4 : d.r('str') * 0.5 + d.r('tkl') * 0.5;
        let bp = 0;
        d.engBy.forEach((b, i) => { bp += (b.r('blk') * 0.65 + b.r('str') * 0.35) * (i === 0 ? 1 : 0.55); });
        const ratio = dp / Math.max(20, bp);
        const rate = ratio * ratio * U.rnd(0.6, 1.4);
        d.shed += dt * rate;
        // Pair movement: a pass rush slowly collapses the pocket; in the run
        // game the stronger player drives the other one.
        const tgt = this.carrier || this.qb;
        const push = (dp - bp * 0.9) / 100;
        let mx = 0, my = 0;
        if (tgt) { const dx = tgt.x - d.x, dy = tgt.y - d.y, m = Math.hypot(dx, dy) || 1; mx = dx / m; my = dy / m; }
        const sp = passRush ? 0.7 + push * 3 : U.clamp(push * 5, -1.6, 1.6);
        d.dvx = mx * sp; d.dvy = my * sp;
        const c = this.carrier;
        if (this.kind === 'offense' && this.isRun && d.team === 'cpu' && (!c || c.x < this.cfg.los + 2)) {
          const away = Math.sign(d.y - (c ? c.y : this.runGap.y)) || 1;
          d.dvx = U.clamp(-push * 4, -1.4, 1.4);
          d.dvy = away * 0.9;
        }
        for (const b of d.engBy) { b.dvx = d.dvx; b.dvy = d.dvy; b.dir = Math.sign(d.x - b.x) || b.dir; }
        if (d.shed >= d.shedNeed) {
          this.disengage(d);
          d.shed = 0;
          d.shedNeed = passRush ? U.rnd(1.6, 2.6) : U.rnd(0.8, 1.6);
          d.stun = 0.05;
        }
      }
    }

    // ================= PHYSICS =================
    physics(dt) {
      for (const e of this.ents) {
        if (e.down) { e.vx *= 0.85; e.vy *= 0.85; }
        else if (e.diveT > 0) {
          e.diveT -= dt;
          e.dz = Math.sin((1 - e.diveT / 0.5) * Math.PI) * 0.8;
          e.vx *= 0.985; e.vy *= 0.985;
          if (e.diveT <= 0) {
            e.dz = 0;
            if (e === this.carrier && this.phase === 'live') { this.downCarrier(e, null); }
            else { e.down = true; e.stun = 0.9; e.downT = 0.8; }
          }
        } else {
          const ax = e.dvx - e.vx, ay = e.dvy - e.vy;
          const a = Math.hypot(ax, ay), lim = e.acc * dt * (e.eng ? 0.6 : 1);
          if (a > lim) { e.vx += ax / a * lim; e.vy += ay / a * lim; } else { e.vx = e.dvx; e.vy = e.dvy; }
          const sp = Math.hypot(e.vx, e.vy), cap = e.maxSpd * (e.diveT > 0 ? 1.2 : 1.02) + (e.jukeT > 0 ? 3 : 0);
          if (sp > cap) { e.vx *= cap / sp; e.vy *= cap / sp; }
        }
        e.x += e.vx * dt; e.y += e.vy * dt;
        if (e !== this.carrier) e.y = U.clamp(e.y, -2.5, FW + 2.5);
        if (e.down && e.downT > 0) { e.downT -= dt; if (e.downT <= 0 && this.phase === 'live' && e !== this.carrier && e.stun <= 0) { e.down = false; } }
      }
      // Separation (no overlap), except blocking pairs and the carrier vs. tacklers.
      const ents = this.ents;
      for (let i = 0; i < ents.length; i++) {
        const a = ents[i];
        if (a.down) continue;
        for (let j = i + 1; j < ents.length; j++) {
          const b = ents[j];
          if (b.down || a.eng === b || b.eng === a) continue;
          const carrierClash = (a === this.carrier || b === this.carrier) && a.team !== b.team;
          if (carrierClash) continue;
          const dx = b.x - a.x, dy = b.y - a.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < 0.5 && d2 > 1e-6) {
            const d = Math.sqrt(d2), push = (0.707 - d) / 2;
            const nx = dx / d, ny = dy / d;
            const wa = a === this.carrier || a === this.ctrl ? 0.25 : 1, wb = b === this.carrier || b === this.ctrl ? 0.25 : 1;
            a.x -= nx * push * wa; a.y -= ny * push * wa;
            b.x += nx * push * wb; b.y += ny * push * wb;
          }
        }
      }
    }

    // ================= BALL =================
    updateBall(dt) {
      const b = this.ball;
      if (b.state === 'held' && b.holder) {
        const h = b.holder;
        b.x = h.x + h.dir * 0.25; b.y = h.y + 0.05; b.z = h.down ? 0.3 : 1.1;
        return;
      }
      if (b.state === 'snap') {
        b.t += dt;
        const to = this.kind === 'fg' ? this.holder : this.isRun ? this.qb : this.qb;
        const k = Math.min(1, b.t / b.T);
        b.x = U.lerp(b.sx, to.x + 0.3, k); b.y = U.lerp(b.sy, to.y, k); b.z = 0.4 + Math.sin(k * Math.PI) * 0.6;
        if (k >= 1) {
          b.state = 'held'; b.holder = to;
          if (this.kind === 'fg') { to.pose = 'hold'; to.poseT = 5; }
        }
        return;
      }
      if (b.state === 'air') {
        b.t += dt;
        b.x += b.vx * dt; b.y += b.vy * dt;
        b.vz -= G * dt; b.z += b.vz * dt;
        b.spin += dt * 14;
        if (b.kicked) {
          if (this.kind === 'fg') {
            b.vx += (this.wind.x || 0) * 0.04 * dt; b.vy += (this.wind.y || 0) * 0.06 * dt;
            this.checkFGCross(b);
          } else if (this.kind === 'kickret') this.checkKickoffCatch(b);
          if (b.z <= 0 && b.state === 'air') {
            if (this.kind === 'fg') { if (!this.fgDone) this.fgResult(false, 'SHORT'); b.state = 'dead'; }
            else { b.state = 'ground'; b.z = 0; b.vx *= 0.3; b.vy *= 0.3; this.groundT = 0; }
          }
          return;
        }
        this.checkCatch(b);
        if (b.state === 'air' && b.z <= 0) {
          b.z = 0; b.state = 'dead';
          if (this.phase === 'live') { this.end('incomplete'); this.say('INCOMPLETE', '#e8504a'); PG.Audio.play('incomplete'); }
        }
        return;
      }
      if (b.state === 'ground') {
        this.groundT += dt;
        b.x += b.vx * dt; b.y += b.vy * dt; b.vx *= 0.97; b.vy *= 0.97;
        b.z = Math.abs(Math.sin(this.groundT * 9)) * 0.4 * Math.max(0, 1 - this.groundT);
        if (b.x < -10 && this.phase === 'live') { this.end('touchback', { spot: 25 }); this.say('TOUCHBACK'); return; }
        const r = this.returner;
        if (r && U.dist(r.x, r.y, b.x, b.y) < 0.9) this.krGotBall();
        return;
      }
      if (b.state === 'loose') {
        this.looseT += dt;
        b.x += b.vx * dt; b.y += b.vy * dt; b.vx *= 0.96; b.vy *= 0.96;
        b.z = Math.abs(Math.sin(this.looseT * 10)) * 0.5 * Math.max(0, 1 - this.looseT * 0.7);
        if (b.y < 0 || b.y > FW) {
          // Out of bounds: last possession keeps it.
          this.end('fumble_oob', { spot: b.x });
          return;
        }
        if (this.looseT < 0.25) return;
        let best = null, bd = 0.9;
        for (const e of this.ents) {
          if (e.down || e.diveT > 0) continue;
          const d = U.dist(e.x, e.y, b.x, b.y);
          if (d < bd) { bd = d; best = e; }
        }
        if (best && U.chance(0.25)) this.recover(best);
      }
    }

    checkCatch(b) {
      if (b.z > 3.1 || b.z < 0.15 || this.phase !== 'live') return;
      const cands = [];
      const early = b.t < 0.35;
      for (const e of this.ents) {
        if (e.down || b.attempted.has(e) || e.eng) continue;
        if (e.team === 'user' && !(e.key && ELIG.includes(e.key))) continue;
        if (e.team === 'user' && e.job === 'pblock') continue;
        // Near the line only a lineman's raised hands in front of the QB can get to the ball.
        if (early && (e.team === 'user' || b.z > 2.35 || e.x < b.sx + 0.3)) continue;
        const reach = early ? 0.45 : 0.85 + (e.r('hnd') > 80 ? 0.2 : 0) + (e.diveT > 0 ? 0.5 : 0);
        const d = U.dist(e.x, e.y, b.x, b.y);
        // Wait for the ball's closest approach before playing it.
        const prev = b.near ? b.near.get(e) : undefined;
        if (!b.near) b.near = new Map();
        b.near.set(e, d);
        if (d <= reach && (d < 0.35 || (prev !== undefined && d >= prev) || b.z < 0.5)) cands.push([e, d, reach]);
      }
      cands.sort((a, c) => a[1] - c[1]);
      for (const [e, d, reach] of cands) {
        b.attempted.add(e);
        const near = d / reach;
        if (e.team === 'user') {
          let p = 0.62 + e.r('hnd') * 0.0042;
          const def = this.nearestOpp(e);
          const dd = def ? U.dist(def.x, def.y, e.x, e.y) : 9;
          if (dd < 1.3) p -= 0.28 * (1 - dd / 1.3);
          p -= near * 0.1;
          if (b.tipped) p -= 0.2;
          if (b.z > 2.6) p -= 0.12;
          if (U.chance(U.clamp(p, 0.12, 0.97))) { this.catchBy(e); return; }
          this.deflect(b, 'DROPPED');
          return;
        } else {
          const rcv = this.target;
          const contested = rcv && !rcv.down && U.dist(rcv.x, rcv.y, b.x, b.y) < 1.15;
          let pInt = (0.03 + e.r('cov') * 0.0011 + e.r('hnd') * 0.0011) * (1 - near * 0.6) * this.d.intMul;
          if (contested) pInt *= 0.45;
          if (b.tipped) pInt *= 1.5;
          if (early) pInt *= 0.25;
          let pBreak = (0.11 + e.r('cov') * 0.0016) * (1 - near * 0.5);
          if (early) pBreak = 0.05 + e.r('rsh') * 0.0006;
          const r = Math.random();
          if (r < pInt) { this.intercept(e); return; }
          if (r < pInt + pBreak) { this.deflect(b, early ? 'BATTED DOWN' : 'BROKEN UP', e); return; }
        }
      }
    }
    deflect(b, label, by) {
      b.tipped = true;
      b.vx = b.vx * 0.25 + U.rnd(-2, 2); b.vy = b.vy * 0.25 + U.rnd(-2, 2); b.vz = U.rnd(0.5, 3.5);
      if (by) { by.pose = 'catch'; by.poseT = 0.3; }
      this.say(label, '#e8504a');
    }
    catchBy(e) {
      const b = this.ball;
      if (e.y < 0 || e.y > FW || e.x > 110) {
        b.state = 'dead'; this.end('incomplete'); this.say('OUT OF BOUNDS', '#e8504a'); PG.Audio.play('incomplete');
        return;
      }
      b.state = 'held'; b.holder = e;
      this.caught = e; this.carrier = e; this.ctrl = e;
      this.rec(this.qb.p, 'pc'); this.rec(e.p, 'rec');
      e.pose = 'catch'; e.poseT = 0.22;
      e.vx *= 0.6; e.vy *= 0.6;
      e.stamina = 1;
      this.catchT = this.tl;
      PG.Audio.play('catch');
      this.toPursuit();
      if (e.x >= 100) { this.touchdown(e); }
    }
    intercept(e) {
      const b = this.ball;
      b.state = 'held'; b.holder = e;
      this.carrier = e;
      this.turnover = true;
      this.rec(this.qb.p, 'pint'); this.rec(e.p, 'int');
      e.pose = 'catch'; e.poseT = 0.25;
      this.say('INTERCEPTED!', '#e8504a');
      PG.Audio.play('turnover');
      this.toPursuit();
      for (const o of this.ents) if (o.team === 'user') o.job = 'chase';
      // User takes control of the nearest teammate to make the tackle.
      let best = null, bd = 1e9;
      for (const o of this.ents) if (o.team === 'user' && !o.down) { const d = U.dist(o.x, o.y, e.x, e.y); if (d < bd) { bd = d; best = o; } }
      this.ctrl = best;
      this.intSpot = e.x;
    }
    recover(e) {
      const b = this.ball;
      b.state = 'held'; b.holder = e; b.z = 1;
      if (e.team === 'user') {
        this.say(this.fumbleBy && this.fumbleBy.team === 'user' ? 'RECOVERED!' : 'TAKEAWAY!', '#9bc53d');
        // Offense keeps it: dead at the recovery spot.
        this.end('tackle', { spot: e.x, recovered: true });
      } else {
        this.carrier = e; this.turnover = true;
        this.say('FUMBLE LOST!', '#e8504a');
        PG.Audio.play('turnover');
        for (const o of this.ents) if (o.team === 'user') o.job = 'chase'; else if (o !== e) o.job = 'lead';
        let best = null, bd = 1e9;
        for (const o of this.ents) if (o.team === 'user' && !o.down) { const d = U.dist(o.x, o.y, e.x, e.y); if (d < bd) { bd = d; best = o; } }
        this.ctrl = best;
      }
    }

    // ---- kickoff ----
    kickoffLaunch() {
      const b = this.ball, k = this.kick;
      b.state = 'air'; b.kicked = true;
      b.x = 65; b.y = MID; b.z = 0.3;
      const T = k.T;
      b.vx = (k.land - b.x) / T; b.vy = (k.landY - b.y) / T;
      b.vz = (0 - 0.3 + 0.5 * G * T * T) / T;
      b.tx = k.land; b.ty = k.landY; b.T = T; b.t = 0;
      this.kicker.pose = 'kick'; this.kicker.poseF = 1; this.kicker.poseT = 0.4;
      PG.Audio.play('kick');
    }
    checkKickoffCatch(b) {
      const r = this.returner;
      if (b.z < 2.2 && U.dist(r.x, r.y, b.x, b.y) < 1.4) {
        if (b.x < -10) { this.end('touchback', { spot: 25 }); this.say('TOUCHBACK'); b.state = 'dead'; return; }
        this.krGotBall();
      }
      if (b.x < -11 && b.z < 1 && this.phase === 'live') { b.state = 'dead'; this.end('touchback', { spot: 25 }); this.say('TOUCHBACK'); }
    }
    krGotBall() {
      const b = this.ball, r = this.returner;
      b.state = 'held'; b.holder = r; b.kicked = false;
      this.carrier = r; this.ctrl = r;
      r.pose = 'catch'; r.poseT = 0.2;
      this.catchT = this.tl;
      PG.Audio.play('catch');
      if (r.x < 0) { this.krKneelWindow = 1.6; this.say('K / KNEEL = TOUCHBACK'); }
      this.toPursuit();
    }

    // ---- field goal ----
    checkFGCross(b) {
      if (this.fgDone || b.x < 110) return;
      // Interpolate back to the plane of the posts.
      const over = (b.x - 110) / (b.vx || 1);
      const y = b.y - b.vy * over, z = b.z - b.vz * over;
      const half = 3.08, dy = Math.abs(y - MID);
      if (z >= 3.33 && Math.abs(dy - half) < 0.22 && z < 12) {
        // Hit an upright.
        const inside = dy < half && U.chance(0.45);
        b.vx = -b.vx * 0.3; b.vy = (y > MID ? -1 : 1) * Math.abs(b.vy) * 0.5;
        this.fgResult(inside, inside ? 'DOINK... AND IN!' : 'DOINK! OFF THE UPRIGHT');
        return;
      }
      if (z >= 3.0 && z < 3.6 && dy < half) {
        const good = U.chance(0.5);
        if (!good) { b.vx = -b.vx * 0.3; b.vz = Math.abs(b.vz) * 0.3; }
        this.fgResult(good, good ? 'OFF THE CROSSBAR... GOOD!' : 'OFF THE CROSSBAR!');
        return;
      }
      if (z >= 3.33 && dy < half) this.fgResult(true);
      else this.fgResult(false, z < 3.33 ? 'SHORT' : (y < MID ? 'WIDE LEFT' : 'WIDE RIGHT'));
    }
    fgResult(good, note) {
      if (this.fgDone) return;
      this.fgDone = true;
      this.fgGood = good;
      this.fgNote = note || '';
      if (good) this.rec(this.kicker.p, this.cfg.isPAT ? 'xpm' : 'fgm');
      this.end(good ? 'fg_good' : 'fg_miss', { note: this.fgNote, dist: this.fgDist });
      this.deadT = 1.6;
    }

    // ================= TACKLING =================
    tackles() {
      const c = this.carrier;
      if (!c || c.down || this.phase !== 'live') return;
      if (this.ball.holder !== c) return;
      for (const d of this.ents) {
        if (d.team === c.team || d.down || d.stun > 0 || d.tackleCD > 0) continue;
        if (d.engBy.length || d.eng) continue;
        const reach = d.diveT > 0 ? 1.1 : 0.78;
        const dist = U.dist(d.x, d.y, c.x, c.y);
        if (dist > reach) continue;
        d.tackleCD = 0.45;
        let p = 0.62 + (d.r('tkl') - c.r('str')) * 0.0065;
        if (d.diveT > 0) p += 0.12;
        let gang = 0;
        for (const o of this.ents) if (o !== d && o.team === d.team && !o.down && U.dist(o.x, o.y, c.x, c.y) < 1.6) gang++;
        p += gang * 0.14;
        if (c === this.qb && !this.passThrown && !this.crossed && this.kind === 'offense') p += 0.2;
        if (c.role === 'RB') p -= 0.09 + Math.max(0, c.r('agi') - 70) * 0.003;
        if (c.jukeT > 0) p -= 0.3 + c.r('agi') * 0.003;
        if (c.diveT > 0) p += 0.3;
        if (d.team === 'user') p = 0.64 + (d.r('tkl') - c.r('str')) * 0.004 + gang * 0.15 + (d.diveT > 0 ? 0.2 : 0);
        p *= d.team === 'cpu' ? this.d.tackle : 1;
        if (U.chance(U.clamp(p, 0.12, 0.96))) { this.downCarrier(c, d); return; }
        // Missed tackle.
        d.stun = 0.7; d.down = true; d.downT = 0.6; d.pose = 'dive'; d.poseT = 0.4;
        c.stumble = 0.22;
        if (c.team === 'user') this.say(U.pick(['BROKEN TACKLE!', 'SHAKE!', 'MISSED HIM!']), '#9bc53d');
        PG.Audio.play('juke');
      }
    }
    downCarrier(c, tackler) {
      const sack = c === this.qb && !this.passThrown && !this.crossed && this.kind === 'offense' && !this.isRun;
      c.down = true; c.dvx = 0; c.dvy = 0;
      const spot = c.x;
      if (tackler) {
        tackler.down = true; tackler.downT = 2; tackler.pose = 'dive'; tackler.poseT = 0.3;
        this.rec(tackler.p, 'tkl');
        if (sack) this.rec(tackler.p, 'sk');
        PG.Audio.play(sack ? 'sack' : 'tackle');
        R.cam.shake = 2.5;
        // Fumble?
        const fumP = 0.009 + (sack ? 0.05 : 0) + Math.max(0, tackler.r('str') - c.r('str')) * 0.0003 - (c.r('hnd') - 60) * 0.0001;
        if (c.team === 'user' && this.kind !== 'kickret' && U.chance(fumP)) { this.fumble(c); return; }
      }
      this.tackler = tackler;
      this.end(sack ? 'sack' : 'tackle', { spot, tackler });
    }
    fumble(c) {
      const b = this.ball;
      b.state = 'loose'; b.holder = null; this.looseT = 0; this.fumbleBy = c;
      b.x = c.x; b.y = c.y; b.z = 0.8;
      const a = Math.random() * Math.PI * 2;
      b.vx = Math.cos(a) * U.rnd(2, 5); b.vy = Math.sin(a) * U.rnd(2, 5);
      this.carrier = null; this.ctrl = null;
      this.rec(c.p, 'fum');
      this.say('FUMBLE!', '#ffd23f');
      for (const e of this.ents) { e.job = 'scramble'; e.eng = null; e.engBy = []; }
    }

    bounds() {
      const c = this.carrier;
      if (!c || c.down || this.ball.holder !== c) return;
      if (c.y < 0 || c.y > FW) {
        if (this.kind === 'kickret' && c.x < 0) { this.end('touchback', { spot: 25 }); return; }
        this.end(c.team === 'user' ? 'oob' : 'def_oob', { spot: c.x });
        this.say('OUT OF BOUNDS');
        return;
      }
      if (c.team === 'user' && c.x >= 100) { this.touchdown(c); return; }
      if (c.team === 'cpu' && c.x <= 0) { this.end('deftd', { spot: 0 }); this.say('TOUCHDOWN ' + this.cfg.cpuAbbr, '#e8504a'); PG.Audio.play('turnover'); return; }
      if (c.team === 'user' && this.kind === 'kickret' && c.x < -10) { this.end('touchback', { spot: 25 }); }
    }
    touchdown(c) {
      this.end('td', { spot: 100 });
      c.pose = 'celebrate'; c.poseT = 2.5;
      this.celebrateTeam = 'user';
      for (const e of this.ents) if (e.team === 'user' && U.dist(e.x, e.y, c.x, c.y) < 12) e.celebrate = true;
      this.deadT = 1.4;
    }

    end(kind, info = {}) {
      if (this.phase !== 'live') return;
      this.phase = 'dead';
      this.deadT = 1.05;
      const c = this.carrier;
      this.result = Object.assign({ kind, carrier: c, turnover: !!this.turnover, caught: this.caught, passThrown: this.passThrown, crossed: this.crossed, isRun: this.isRun, handed: this.handed }, info);
      if (kind === 'tackle' || kind === 'sack') {
        if (c && c.team === 'cpu') this.result.kind = kind = 'def_tackle';
      }
      if ((kind === 'tackle' || kind === 'sack' || kind === 'oob') && this.kind === 'offense' && info.spot != null && info.spot <= 0) this.result.kind = 'safety';
      if (kind === 'tackle' && this.kind === 'kickret' && info.spot < 0) this.result = Object.assign(this.result, { kind: 'touchback', spot: 25 });
      if (kind === 'def_tackle' && info.spot >= 100) this.result.kind = 'def_touchback';
      PG.Audio.play('whistle');
    }

    // ================= ANIMATION / DRAW =================
    animate(dt) {
      const pre = this.phase === 'pre';
      for (const e of this.ents) {
        const sp = e.speed();
        e.anim += sp * dt * 1.15;
        if (Math.abs(e.vx) > 0.35) e.dir = Math.sign(e.vx);
        else if (pre) e.dir = e.team === 'user' ? 1 : -1;
        if (e.eng || e.engBy.length) e.dir = e.eng ? Math.sign(e.eng.x - e.x) || e.dir : e.dir;
      }
    }
    poseOf(e) {
      if (e.down) return ['down', 0];
      if (e.diveT > 0) return ['dive', 0];
      if (e.pose) return [e.pose, e.poseF || (e.pose === 'celebrate' ? Math.floor(this.t * 6) % 2 : 0)];
      if (e.eng || e.engBy.length) return ['block', Math.floor(this.t * 5) % 2];
      const sp = e.speed();
      if (sp > 0.6) return [this.ball.holder === e ? 'carry' : 'run', Math.floor(e.anim) % 4];
      if (this.phase === 'pre') {
        if (e.role === 'OL' || e.role === 'DL' || (e.role === 'TE' && Math.abs(e.x - this.cfg.los) < 1.2)) return ['stance', 0];
        if (e.role === 'QB' || e.role === 'H') return ['stand', 0];
        return ['crouch', 0];
      }
      if (this.kind === 'fg' && e.job === 'holder') return ['hold', 0];
      return ['stand', 0];
    }

    draw(ctx) {
      const b = this.ball;
      const L = this.cfg.los;
      if (this.kind === 'offense') {
        R.fieldLine(ctx, L, '#5ec8ff');
        if (this.cfg.fdX < 100) R.fieldLine(ctx, this.cfg.fdX, '#ffd23f');
      } else if (this.kind === 'fg') {
        R.fieldLine(ctx, L, '#5ec8ff');
      }
      R.goalPost(ctx, 110, false); R.goalPost(ctx, -10, false);
      // Route preview before the snap.
      if (this.phase === 'pre' && this.kind === 'offense' && PG.Store.settings.showRoutes) {
        for (const k of ELIG) {
          const e = this.recv[k];
          if (!e.pts && !(this.isRun && k === 'RB')) continue;
          const pts = this.isRun ? [[L - 4.2, U.lerp(this.cfg.ballY, this.runGap.y, 0.35)], [L + 4, this.runGap.y]] : e.pts;
          const col = this.isRun ? '#ffd23f' : 'rgba(255,255,255,0.75)';
          let prev = [e.x, e.y];
          for (const p of pts) { this.dotLine(ctx, prev, p, col); prev = p; }
          const [ex, ey] = R.project(prev[0], prev[1]);
          ctx.fillStyle = col; ctx.fillRect(Math.round(ex) - 1, Math.round(ey) - 1, 3, 3);
        }
      }
      // Sprites in depth order, ball merged in.
      const list = this.ents.slice().sort((a, c) => a.y - c.y);
      let ballDrawn = false;
      const drawBall = () => { if (b.state !== 'held' || !b.holder) { R.ball(ctx, b.x, b.y, b.z, Math.floor(b.spin)); } ballDrawn = true; };
      for (const e of list) R.shadow(ctx, e.x, e.y, 8);
      for (const e of list) {
        if (!ballDrawn && b.y < e.y) drawBall();
        const [pose, f] = this.poseOf(e);
        const [sx, sy] = R.project(e.x, e.y, e.dz || 0);
        Spr.draw(ctx, e.kit, e.skin, pose, f, e.dir, sx, sy);
        if (b.state === 'held' && b.holder === e && pose !== 'down') {
          const [bx, by] = R.project(e.x + e.dir * 0.22, e.y + 0.02, (e.dz || 0) + (pose === 'hold' ? 0.3 : 1.05));
          ctx.fillStyle = '#1a1210'; ctx.fillRect(Math.round(bx) - 2, Math.round(by) - 1, 4, 3);
          ctx.fillStyle = '#8a4b22'; ctx.fillRect(Math.round(bx) - 1, Math.round(by) - 1, 2, 2);
        }
        if (e === this.ctrl && this.phase !== 'over') {
          ctx.fillStyle = '#ffd23f';
          const yy = Math.round(sy) - 25 + (Math.floor(this.t * 4) % 2);
          ctx.fillRect(Math.round(sx) - 2, yy, 5, 1); ctx.fillRect(Math.round(sx) - 1, yy + 1, 3, 1); ctx.fillRect(Math.round(sx), yy + 2, 1, 1);
          if (this.carrier === e && e.team === 'user' && e.stamina < 0.98) {
            ctx.fillStyle = '#0b0d1c'; ctx.fillRect(Math.round(sx) - 6, Math.round(sy) + 3, 12, 2);
            ctx.fillStyle = e.stamina > 0.3 ? '#9bc53d' : '#e8504a'; ctx.fillRect(Math.round(sx) - 6, Math.round(sy) + 3, Math.round(12 * e.stamina), 2);
          }
        }
        if (e.label && (this.phase === 'pre' || this.canThrow()) && !this.isRun) {
          const tagC = e === this.target ? '#ffd23f' : '#f4f0e6';
          ctx.fillStyle = 'rgba(8,10,24,0.8)'; ctx.fillRect(Math.round(sx) - 3, Math.round(sy) - 30, 7, 9);
          PG.Font.draw(ctx, String(e.label), Math.round(sx) + 1, Math.round(sy) - 29, tagC, 1, 'center');
        }
      }
      if (!ballDrawn) drawBall();
      R.goalPost(ctx, 110, true); R.goalPost(ctx, -10, true);
      // Aim arc.
      if (this.aim && this.canThrow()) this.drawAim(ctx);
      if (this.kind === 'fg' && this.fgState === 'aim' && (this.fgShowAim || this.fgAiming)) this.drawKickAim(ctx);
    }
    dotLine(ctx, a, c, col) {
      const n = Math.max(2, Math.round(U.dist(a[0], a[1], c[0], c[1]) * 1.2));
      ctx.fillStyle = col;
      for (let i = 0; i <= n; i += 2) {
        const [x, y] = R.project(U.lerp(a[0], c[0], i / n), U.lerp(a[1], c[1], i / n));
        ctx.fillRect(Math.round(x), Math.round(y), 1, 1);
      }
    }
    drawAim(ctx) {
      const qb = this.qb, a = this.aim;
      const T = this.flightTime(a.d);
      const z0 = 2, zEnd = 1.4, vz = (zEnd - z0 + 0.5 * G * T * T) / T;
      const n = 18;
      // Ground track first (faint shadow), then the outlined flight arc on top.
      ctx.fillStyle = 'rgba(0,0,0,0.28)';
      for (let i = 2; i <= n; i += 2) {
        const [gx, gy] = R.project(U.lerp(qb.x, a.x, i / n), U.lerp(qb.y, a.y, i / n), 0);
        ctx.fillRect(Math.round(gx) - 1, Math.round(gy), 2, 1);
      }
      for (let i = 1; i <= n; i++) {
        const t = T * i / n;
        const x = U.lerp(qb.x, a.x, i / n), y = U.lerp(qb.y, a.y, i / n), z = z0 + vz * t - 0.5 * G * t * t;
        const [sx, sy] = R.project(x, y, z);
        const px = Math.round(sx) - 1, py = Math.round(sy) - 1;
        ctx.fillStyle = 'rgba(10,12,28,0.7)';
        ctx.fillRect(px - 1, py - 1, 4, 4);
        ctx.fillStyle = i % 2 ? '#ffffff' : '#ffd23f';
        ctx.fillRect(px, py, 2, 2);
      }
      const err = this.throwError(a.d);
      const [cx, cy] = R.project(a.x, a.y);
      const rx = Math.max(3, Math.round(err * R.PXX * 0.9)), ry = Math.max(2, Math.round(err * R.PXY * 0.9));
      ctx.fillStyle = this.pressure() ? '#e8504a' : '#ffd23f';
      for (let k = 0; k < 16; k++) {
        const ang = k / 16 * Math.PI * 2;
        ctx.fillRect(Math.round(cx + Math.cos(ang) * rx), Math.round(cy + Math.sin(ang) * ry), 1, 1);
      }
      ctx.fillRect(Math.round(cx) - 1, Math.round(cy), 3, 1); ctx.fillRect(Math.round(cx), Math.round(cy) - 1, 1, 3);
    }
    drawKickAim(ctx) {
      const pts = this.kickPreview();
      pts.forEach(([x, y, z], i) => {
        const [sx, sy] = R.project(x, y, z);
        ctx.fillStyle = i % 2 ? '#ffffff' : '#ffd23f';
        ctx.fillRect(Math.round(sx) - 1, Math.round(sy) - 1, 2, 2);
      });
      // Power meter.
      const x0 = 190, y0 = 236;
      ctx.fillStyle = 'rgba(8,10,24,0.85)'; ctx.fillRect(x0 - 2, y0 - 2, 104, 10);
      ctx.fillStyle = '#3a3f66'; ctx.fillRect(x0, y0, 100, 6);
      const pw = Math.round(this.kickPower * 100);
      ctx.fillStyle = this.kickPower > 0.85 ? '#e8504a' : this.kickPower > 0.6 ? '#ffd23f' : '#9bc53d';
      ctx.fillRect(x0, y0, pw, 6);
      PG.Font.draw(ctx, 'POWER', x0 - 6, y0 - 1, '#f4f0e6', 1, 'right');
    }
  }

  PG.Engine = {
    Play, Ent, ROUTES, FORMS, PASS_PLAYS, RUN_PLAYS, ELIG, G,
    randomPass(exclude) {
      const list = PASS_PLAYS.filter((p) => p !== exclude);
      return U.pick(list);
    },
    randomRun() { return U.pick(RUN_PLAYS); },
  };
})();
