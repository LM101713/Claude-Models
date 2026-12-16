// Scripted animations for simulated plays: the opponent's drives, punts,
// kickoffs and CPU field goals. Actors follow timed path segments.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, R = PG.Render, Spr = PG.Sprites;
  const G = 10.7, FW = 53.33, MID = FW / 2;

  class Actor {
    constructor(p, kit, x, y, dir) {
      this.p = p; this.kit = kit; this.x = x; this.y = y; this.dir = dir; this.skin = p.skin || 0;
      this.segs = []; this.anim = 0; this.vx = 0; this.vy = 0; this.pose = null; this.poseF = 0;
      this.downAt = null; this.poseAt = []; this.stance = false;
    }
  }

  class Cine {
    constructor(o) {
      this.o = o; this.t = 0; this.actors = []; this.events = [];
      this.ball = { x: 50, y: MID, z: 0.4, holder: null, flight: null, spin: 0, visible: true };
      this.dur = 2.5; this.done = false; this.speed = 1;
      this.camX = 50; this.camFollow = null;
      this.lines = null;
    }
    actor(p, kit, x, y, dir) { const a = new Actor(p, kit, x, U.clamp(y, 1.5, FW - 1.5), dir); this.actors.push(a); return a; }
    // Move actor to (x, y) between t0 and t1 (start point resolved when the segment begins).
    move(a, t0, t1, x, y) { a.segs.push({ t0, t1, x, y, sx: null, sy: null }); return t1; }
    at(t, fn) { this.events.push({ t, fn, done: false }); }
    down(a, t) { a.downAt = t; }
    pose(a, t, pose, dur = 0.4, f = 0) { a.poseAt.push({ t, pose, dur, f }); }
    give(t, a) { this.at(t, () => { this.ball.holder = a; this.ball.flight = null; }); }
    throwBall(t, from, tx, ty, T, z0 = 2, z1 = 1.2) {
      this.at(t, () => {
        const b = this.ball;
        b.holder = null;
        b.flight = { x0: from.x, y0: from.y, z0, tx, ty, T, t: 0, vz: (z1 - z0 + 0.5 * G * T * T) / T };
        PG.Audio.play('throw');
      });
    }
    kickBall(t, x0, y0, tx, ty, T, z1 = 0) {
      this.at(t, () => {
        const b = this.ball;
        b.holder = null;
        b.flight = { x0, y0, z0: 0.3, tx, ty, T, t: 0, vz: (z1 - 0.3 + 0.5 * G * T * T) / T };
        PG.Audio.play('kick');
      });
    }

    update(dt) {
      const t0 = this.t;
      this.t += dt * this.speed;
      const t = this.t;
      for (const ev of this.events) if (!ev.done && ev.t <= t) { ev.done = true; ev.fn(); }
      for (const a of this.actors) {
        const px = a.x, py = a.y;
        let moving = false;
        for (const s of a.segs) {
          if (t < s.t0) continue;
          if (s.sx === null) { s.sx = a.x; s.sy = a.y; }
          const k = Math.min(1, (t - s.t0) / Math.max(0.01, s.t1 - s.t0));
          if (t <= s.t1 + 0.02) { a.x = U.lerp(s.sx, s.x, k); a.y = U.lerp(s.sy, s.y, k); moving = k < 1; }
        }
        const ddt = Math.max(1e-4, t - t0);
        a.vx = (a.x - px) / ddt; a.vy = (a.y - py) / ddt;
        if (moving && Math.abs(a.vx) > 0.4) a.dir = Math.sign(a.vx);
        a.anim += Math.hypot(a.vx, a.vy) * dt * this.speed * 1.15;
      }
      const b = this.ball;
      if (b.holder) { b.x = b.holder.x + b.holder.dir * 0.25; b.y = b.holder.y; b.z = 1.1; }
      else if (b.flight) {
        const f = b.flight;
        f.t += dt * this.speed;
        const k = f.t / f.T;
        b.x = U.lerp(f.x0, f.tx, k); b.y = U.lerp(f.y0, f.ty, k);
        b.z = Math.max(0, f.z0 + f.vz * f.t - 0.5 * G * f.t * f.t);
        b.spin += dt * 14;
        if (f.t >= f.T && b.z <= 0.05) { b.flight = null; }
      }
      const follow = this.camFollow ? this.camFollow() : b.x;
      R.cam.x = R.clampCam(U.lerp(R.cam.x, follow, Math.min(1, dt * 4)));
      if (this.t >= this.dur) this.done = true;
    }

    poseOf(a) {
      const t = this.t;
      if (a.downAt !== null && t >= a.downAt) return ['down', 0];
      for (const p of a.poseAt) if (t >= p.t && t < p.t + p.dur) return [p.pose, p.pose === 'celebrate' ? Math.floor(t * 6) % 2 : p.f];
      if (a.downAt !== null && t >= a.downAt - 0.25) return ['dive', 0];
      const sp = Math.hypot(a.vx, a.vy);
      if (sp > 0.6) return [this.ball.holder === a ? 'carry' : 'run', Math.floor(a.anim) % 4];
      if (a.block && t > 0.2) return ['block', Math.floor(t * 5) % 2];
      if (a.stance && t < 0.25) return ['stance', 0];
      return ['stand', 0];
    }

    draw(ctx) {
      if (this.lines) {
        R.fieldLine(ctx, this.lines.los, '#5ec8ff');
        if (this.lines.fd != null && this.lines.fd > 0 && this.lines.fd < 100) R.fieldLine(ctx, this.lines.fd, '#ffd23f');
      }
      R.goalPost(ctx, 110, false); R.goalPost(ctx, -10, false);
      const list = this.actors.slice().sort((a, c) => a.y - c.y);
      for (const a of list) R.shadow(ctx, a.x, a.y, 8);
      const b = this.ball;
      let drawn = false;
      const drawBall = () => { drawn = true; if (!b.holder && b.visible) R.ball(ctx, b.x, b.y, b.z, Math.floor(b.spin)); };
      for (const a of list) {
        if (!drawn && b.y < a.y) drawBall();
        const [pose, f] = this.poseOf(a);
        const [sx, sy] = R.project(a.x, a.y);
        Spr.draw(ctx, a.kit, a.skin, pose, f, a.dir, sx, sy);
        if (b.holder === a && pose !== 'down') {
          const [bx, by] = R.project(a.x + a.dir * 0.22, a.y + 0.02, 1.05);
          ctx.fillStyle = '#1a1210'; ctx.fillRect(Math.round(bx) - 2, Math.round(by) - 1, 4, 3);
          ctx.fillStyle = '#8a4b22'; ctx.fillRect(Math.round(bx) - 1, Math.round(by) - 1, 2, 2);
        }
      }
      if (!drawn) drawBall();
      R.goalPost(ctx, 110, true); R.goalPost(ctx, -10, true);
      if (this.flag && this.t > this.flag) {
        const [fx, fy] = R.project(this.flagX, this.flagY, Math.max(0, 3 - (this.t - this.flag) * 6));
        ctx.fillStyle = '#ffd23f'; ctx.fillRect(Math.round(fx), Math.round(fy) - 2, 3, 2);
      }
    }
  }

  // Lines up an offense going in `dir` (+1 right / -1 left) at LOS x with the ball at y.
  function lineUp(c, lu, kit, L, by, dir) {
    const off = {};
    off.ol = [-2.6, -1.3, 0, 1.3, 2.6].map((dy, i) => { const a = c.actor(lu.OL[i], kit, L - dir * 0.7, by + dy, dir); a.stance = true; return a; });
    off.qb = c.actor(lu.QB[0], kit, L - dir * 5, by, dir);
    off.rb = c.actor(lu.RB[0], kit, L - dir * 5.3, by - dir * 1.8, dir);
    off.wr = [c.actor(lu.WR[0], kit, L - dir * 0.8, 5, dir), c.actor(lu.WR[1], kit, L - dir * 0.8, 48.3, dir), c.actor(lu.WR[2], kit, L - dir * 1.6, by + 9, dir)];
    off.te = c.actor(lu.TE[0], kit, L - dir * 0.8, by - 3.9, dir); off.te.stance = true;
    off.elig = [...off.wr, off.te, off.rb];
    return off;
  }
  function defense(c, lu, kit, L, by, dir, offWr) {
    const d = {};
    d.dl = [-1.4, 1.4, -4.3, 4.3].map((dy, i) => { const a = c.actor(lu.DL[i], kit, L + dir * 1.1, by + dy, -dir); a.stance = true; return a; });
    d.lb = [-4.5, 0, 4.5].map((dy, i) => c.actor(lu.LB[i], kit, L + dir * 5, by + dy, -dir));
    d.cb = [c.actor(lu.CB[0], kit, offWr[0].x + dir * 6, offWr[0].y + 1, -dir), c.actor(lu.CB[1], kit, offWr[1].x + dir * 6, offWr[1].y - 1, -dir)];
    d.s = [-9, 9].map((dy, i) => c.actor(lu.S[i], kit, L + dir * 12, by + dy, -dir));
    d.all = [...d.dl, ...d.lb, ...d.cb, ...d.s];
    return d;
  }
  // Generic movement for everyone not scripted: linemen engage, receivers run, DBs shadow.
  function ambient(c, off, def, L, dir, T, skip) {
    off.ol.forEach((a, i) => { if (skip.has(a)) return; a.block = true; c.move(a, 0.15, T * 0.6, L - dir * 0.2, a.y); });
    def.dl.forEach((a) => { if (skip.has(a)) return; a.block = true; c.move(a, 0.15, T * 0.6, L + dir * 0.2, a.y); });
    off.elig.forEach((a, i) => {
      if (skip.has(a) || a === off.rb) return;
      const depth = U.rnd(7, 16);
      c.move(a, 0.2, 0.2 + depth / 8, L + dir * depth, a.y + (i === 2 ? -4 : U.rnd(-3, 3)));
    });
    def.cb.concat(def.s).forEach((a, i) => {
      if (skip.has(a)) return;
      const m = i < 2 ? off.wr[i] : null;
      if (m) c.move(a, 0.3, 0.3 + 12 / 8, L + dir * 14, m.y + 1);
      else c.move(a, 0.3, 1.6, a.x + dir * 3, a.y);
    });
  }
  function nearest(list, x, y, skip) {
    let best = null, bd = 1e9;
    for (const a of list) { if (skip && skip.has(a)) continue; const d = U.dist(a.x, a.y, x, y); if (d < bd) { bd = d; best = a; } }
    return best;
  }

  const C = (PG.Cine = {
    Cine,

    // A simulated scrimmage play by the CPU offense (moving left, -x).
    oppPlay(o) {
      const rec = o.rec;
      const c = new Cine(o);
      const dir = -1;
      const L = 100 - rec.start;
      const by = o.ballY;
      const off = lineUp(c, o.cpuLu, o.cpuKit, L, by, dir);
      const def = defense(c, o.userLu, o.userKit, L, by, dir, off.wr);
      const endX = rec.td || rec.tdSide === rec.side ? -3 : 100 - (rec.end != null ? rec.end : rec.start);
      c.lines = { los: L, fd: o.fdX };
      c.camFollow = () => c.ball.x - 6;
      R.cam.x = R.clampCam(L - 6);
      c.ball.holder = off.ol[2];
      const snapT = 0.2;
      c.give(snapT, off.qb);
      c.at(snapT - 0.05, () => PG.Audio.play('hut'));
      const skip = new Set([off.qb]);
      const kind = rec.kind;
      if (kind === 'run' || kind === 'kneel') {
        if (kind === 'kneel') {
          c.move(off.qb, 0.2, 0.4, L + 1, by);
          c.down(off.qb, 0.6);
          ambient(c, off, def, L, dir, 1.2, skip);
          c.dur = 1.4;
          return c;
        }
        const carrier = rec.scramble ? off.qb : off.rb;
        skip.add(carrier);
        const ty = U.clamp(by + U.rnd(-7, 7), 3, FW - 3);
        let t = 0.45;
        if (!rec.scramble) {
          c.move(off.qb, snapT, 0.45, L + 3.6, by - 0.6);
          c.move(off.rb, snapT, 0.45, L + 3.2, by - 0.4);
          c.give(0.47, off.rb);
        } else {
          c.move(off.qb, snapT, 0.8, L + 6.5, by);
          t = 1.1;
        }
        const yards = Math.abs(endX - L);
        const runT = Math.max(0.7, yards * 0.11 + 0.35);
        c.move(carrier, t, t + 0.35, L + dir * 0.5, U.lerp(by, ty, 0.3));
        c.move(carrier, t + 0.35, t + 0.35 + runT, endX, ty);
        const endT = t + 0.35 + runT;
        if (rec.td || rec.tdSide === rec.side) { c.pose(carrier, endT, 'celebrate', 2); c.dur = endT + 1.2; }
        else {
          const tk = nearest(def.lb.concat(def.s, def.cb), endX, ty);
          skip.add(tk);
          c.move(tk, 0.35, endT, endX + dir * 0.6, ty + 0.3);
          c.down(carrier, endT); c.down(tk, endT);
          c.at(endT, () => PG.Audio.play('tackle'));
          c.dur = endT + 0.8;
        }
        ambient(c, off, def, L, dir, endT, skip);
        return c;
      }
      if (kind === 'sack') {
        c.move(off.qb, snapT, 0.9, L + 7, by);
        const sk = def.dl[U.irnd(0, 3)];
        skip.add(sk);
        c.move(sk, 0.4, 1.3, L + 7 - dir * 0.5 + 0, by + 0.3);
        c.down(off.qb, 1.3); c.down(sk, 1.3);
        c.at(1.3, () => PG.Audio.play('sack'));
        ambient(c, off, def, L, dir, 1.3, skip);
        c.dur = 2.1;
        return c;
      }
      if (kind === 'pass' || kind === 'incomplete' || kind === 'int') {
        const target = U.pick(off.elig.slice(0, 4));
        skip.add(target);
        c.move(off.qb, snapT, 0.8, L + 7, by);
        const air = Math.max(2, rec.air != null ? rec.air : U.irnd(5, 15));
        const cx = Math.max(-8, L + dir * air), cy = U.clamp(target.y + U.rnd(-6, 6), 3, FW - 3);
        const throwT = 1.0;
        const T = 0.3 + U.dist(L + 7, by, cx, cy) / 22;
        const arrive = throwT + T;
        c.move(target, 0.25, arrive, cx, cy);
        c.throwBall(throwT, off.qb, cx, cy, T);
        c.pose(off.qb, throwT - 0.15, 'throw', 0.15, 0);
        c.pose(off.qb, throwT, 'throw', 0.25, 1);
        const cover = nearest(def.cb.concat(def.s, def.lb), cx, cy);
        skip.add(cover);
        if (kind === 'pass') {
          c.give(arrive, target);
          c.pose(target, arrive - 0.1, 'catch', 0.2);
          c.at(arrive, () => PG.Audio.play('catch'));
          const yac = Math.abs(endX - cx);
          const runT = Math.max(0.3, yac * 0.11 + 0.2);
          const ey = U.clamp(cy + U.rnd(-3, 3), 2, FW - 2);
          c.move(target, arrive, arrive + runT, endX, ey);
          const endT = arrive + runT;
          if (rec.td || rec.tdSide === rec.side) { c.pose(target, endT, 'celebrate', 2); c.move(cover, 0.3, endT, endX + 3, ey + 1); c.dur = endT + 1.2; }
          else if (rec.oob) { c.move(cover, 0.3, endT, endX + 1, ey); c.dur = endT + 0.7; }
          else {
            c.move(cover, 0.3, endT, endX - dir * 0.6, ey);
            c.down(target, endT); c.down(cover, endT);
            c.at(endT, () => PG.Audio.play('tackle'));
            c.dur = endT + 0.8;
          }
          ambient(c, off, def, L, dir, endT, skip);
          return c;
        }
        if (kind === 'incomplete') {
          c.move(cover, 0.3, arrive, cx - dir * 0.5, cy + 0.5);
          c.pose(cover, arrive - 0.1, 'catch', 0.3);
          c.at(arrive, () => PG.Audio.play('incomplete'));
          ambient(c, off, def, L, dir, arrive, skip);
          c.dur = arrive + 0.8;
          return c;
        }
        // Interception.
        c.move(cover, 0.3, arrive, cx, cy + 0.4);
        c.give(arrive, cover);
        c.pose(cover, arrive - 0.1, 'catch', 0.25);
        c.at(arrive, () => PG.Audio.play('turnover'));
        if (rec.td) {
          c.move(cover, arrive, arrive + 3, 106, cy);
          c.pose(cover, arrive + 3, 'celebrate', 2);
          c.dur = arrive + 4;
        } else {
          const retX = Math.min(cx + U.rnd(4, 14), 105);
          c.move(cover, arrive, arrive + 1, retX, cy + 2);
          c.move(target, arrive, arrive + 1, retX - 0.6, cy + 2);
          c.down(cover, arrive + 1); c.down(target, arrive + 1);
          c.dur = arrive + 1.7;
        }
        ambient(c, off, def, L, dir, arrive, skip);
        return c;
      }
      if (kind === 'punt') {
        off.qb.x = L + 14; off.qb.y = by; // punter stands in for the QB slot
        const punter = c.actor(o.cpuLu.K[0], o.cpuKit, L + 14, by, dir);
        c.actors = c.actors.filter((a) => a !== off.qb);
        c.ball.holder = off.ol[2];
        c.give(0.3, punter);
        c.pose(punter, 0.6, 'kick', 0.15, 0); c.pose(punter, 0.75, 'kick', 0.35, 1);
        const landX = Math.max(-6, 100 - Math.min(100, rec.start + (rec.gross || 40)));
        const ret = c.actor(o.userLu.WR[2] || o.userLu.RB[0], o.userKit, landX - 2, by + U.rnd(-6, 6), 1);
        c.kickBall(0.8, L + 13, by, landX, ret.y, 3.4, 1);
        c.at(4.2, () => { c.ball.holder = ret; c.ball.flight = null; });
        const endX = 100 - (100 - (rec.change ? 0 : 0)) ;
        void endX;
        c.camFollow = () => (c.ball.flight ? c.ball.x : ret.x);
        ambient(c, off, def, L, dir, 1.5, new Set([punter]));
        c.dur = 5;
        return c;
      }
      if (kind === 'fg') {
        const holder = off.qb, kicker = c.actor(o.cpuLu.K[0], o.cpuKit, L + 9.5, by + 1.5, dir);
        holder.x = L + 7;
        c.give(0.3, holder);
        c.move(kicker, 0.5, 0.85, L + 7.4, by + 0.3);
        c.pose(kicker, 0.85, 'kick', 0.4, 1);
        const good = rec.good;
        c.kickBall(0.9, L + 7, by, -10, good ? MID + U.rnd(-2, 2) : MID + (U.chance(0.5) ? -1 : 1) * U.rnd(4, 6), 2.2, good ? 7 : 4);
        c.camFollow = () => c.ball.x - 4;
        ambient(c, off, def, L, dir, 1.2, new Set([holder, kicker]));
        c.dur = 3.6;
        return c;
      }
      // Penalty or anything else: line up, throw a flag.
      c.flag = 0.35; c.flagX = L; c.flagY = by + 3;
      c.dur = 1.6;
      return c;
    },

    // The user's team kicks off (to the right); CPU returns the ball.
    userKickoff(o) {
      const c = new Cine(o);
      const k = c.actor(o.userLu.K[0], o.userKit, 33, MID - 1, 1);
      const cov = [...o.userLu.LB, ...o.userLu.CB, ...o.userLu.S, o.userLu.WR[0], ...o.userLu.DL.slice(0, 2)].slice(0, 10);
      const covA = cov.map((p, i) => c.actor(p, o.userKit, 34.5, 4 + i * 5, 1));
      const ret = c.actor(o.cpuLu.WR[2] || o.cpuLu.RB[0], o.cpuKit, 103, MID, -1);
      const blk = [...o.cpuLu.OL, ...o.cpuLu.TE, ...o.cpuLu.LB].slice(0, 6).map((p, i) => c.actor(p, o.cpuKit, 55 + (i % 2) * 8, 8 + i * 7, -1));
      const rec = o.rec;
      R.cam.x = R.clampCam(45);
      c.camFollow = () => (c.ball.flight ? c.ball.x : c.ball.holder ? c.ball.holder.x : c.ball.x);
      c.ball.x = 35; c.ball.y = MID; c.ball.z = 0.3;
      c.move(k, 0.2, 0.7, 34.8, MID);
      c.pose(k, 0.7, 'kick', 0.4, 1);
      const land = rec.touchback ? 108 : U.rnd(96, 104);
      c.kickBall(0.75, 35, MID, land, MID + U.rnd(-4, 4), 3.6, rec.touchback ? 0 : 1);
      covA.forEach((a, i) => c.move(a, 0.8, 4.3, U.lerp(70, 88, Math.random()), U.lerp(a.y, MID, 0.4)));
      blk.forEach((a, i) => c.move(a, 0.8, 3.6, a.x + 12, U.lerp(a.y, MID, 0.3)));
      if (rec.touchback) {
        c.move(ret, 0.5, 4.2, 104, MID);
        c.pose(ret, 4.4, 'stand', 1);
        c.dur = 5.2;
      } else {
        c.move(ret, 0.5, 4.3, land, c.events[c.events.length - 1] ? MID : MID);
        c.at(4.35, () => { c.ball.holder = ret; c.ball.flight = null; PG.Audio.play('catch'); });
        const endX = rec.td ? -3 : 100 - (rec.ret || 25);
        const ry = MID + U.rnd(-8, 8);
        const runT = Math.max(0.8, Math.abs(endX - land) * 0.1);
        c.move(ret, 4.4, 4.4 + runT, endX, ry);
        if (rec.td) { c.pose(ret, 4.4 + runT, 'celebrate', 2); c.dur = 4.4 + runT + 1.2; }
        else {
          const tk = nearest(covA, endX, ry);
          c.move(tk, 4.3, 4.4 + runT, endX - 0.6, ry);
          c.down(ret, 4.4 + runT); c.down(tk, 4.4 + runT);
          c.at(4.4 + runT, () => PG.Audio.play('tackle'));
          c.dur = 4.4 + runT + 0.8;
        }
      }
      return c;
    },

    // The user's punt (moves right).
    userPunt(o) {
      const c = new Cine(o);
      const L = o.los, by = o.ballY;
      const off = lineUp(c, o.userLu, o.userKit, L, by, 1);
      c.actors = c.actors.filter((a) => a !== off.qb);
      const punter = c.actor(o.userLu.K[0], o.userKit, L - 14, by, 1);
      const def = defense(c, o.cpuLu, o.cpuKit, L, by, 1, off.wr);
      c.lines = { los: L };
      c.ball.holder = off.ol[2];
      c.give(0.3, punter);
      c.at(0.25, () => PG.Audio.play('hut'));
      c.pose(punter, 0.6, 'kick', 0.15, 0); c.pose(punter, 0.75, 'kick', 0.4, 1);
      const land = Math.min(108, o.landX);
      const ret = c.actor(o.cpuLu.WR[2] || o.cpuLu.RB[0], o.cpuKit, land + 1, by + U.rnd(-5, 5), -1);
      c.kickBall(0.8, L - 13, by, land, ret.y, 3.5, o.touchback ? 0 : 1);
      ambient(c, off, def, L, 1, 1.5, new Set([punter]));
      off.wr.slice(0, 2).forEach((a) => c.move(a, 0.4, 4, land - 4, U.lerp(a.y, ret.y, 0.7)));
      if (!o.touchback) {
        c.at(4.3, () => { c.ball.holder = ret; c.ball.flight = null; });
        if (o.retYds > 0) {
          c.move(ret, 4.35, 4.35 + o.retYds * 0.1 + 0.3, land - o.retYds, ret.y + U.rnd(-3, 3));
          c.down(ret, 4.65 + o.retYds * 0.1);
          c.dur = 5.3 + o.retYds * 0.1;
        } else { c.pose(ret, 4.3, 'catch', 0.8); c.dur = 5.2; }
      } else c.dur = 4.8;
      c.camFollow = () => (c.ball.flight ? c.ball.x : c.ball.holder ? c.ball.holder.x : c.ball.x);
      R.cam.x = R.clampCam(L);
      return c;
    },
  });
})();
