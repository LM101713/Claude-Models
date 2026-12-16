// Procedural pixel-art players: a tiny skeletal pose system drawn pixel by
// pixel, with a dark outline pass. Frames are cached per kit/skin/pose.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U;

  const SW = 22, SH = 24, OX = 11, OY = 21; // sprite canvas size and feet anchor
  const SKIN = ['#f3c89b', '#e0ac69', '#c68642', '#8d5524', '#5c3a1e'];
  const OUTLINE = [16, 14, 26];

  // Joint sets (facing right, origin at the feet, y up is negative).
  // Keys: hp hip, nk neck, hd head, kf/ff front knee/foot, kb/fb back knee/foot,
  // ef/hf front elbow/hand, eb/hb back elbow/hand.
  const BASE = { hp: [0, -7], nk: [0, -12], hd: [0, -15], kf: [1, -4], ff: [1, 0], kb: [-1, -4], fb: [-1, 0], ef: [2, -10], hf: [2, -8], eb: [-2, -10], hb: [-2, -8] };
  const P = (o) => Object.assign({}, BASE, o);
  const POSES = {
    stand: [P({})],
    run: [
      P({ nk: [1, -12], hd: [1.5, -15], kf: [3, -5], ff: [5, -1], kb: [-2, -4], fb: [-4, -1], ef: [0, -10], hf: [-2, -9], eb: [2, -10], hb: [4, -11] }),
      P({ nk: [1, -12], hd: [1.5, -15], kf: [2, -4], ff: [2, 0], kb: [-1, -5], fb: [-4, -4], ef: [1, -10], hf: [0, -8], eb: [1, -10], hb: [2, -9] }),
      P({ nk: [1, -12], hd: [1.5, -15], kf: [-2, -4], ff: [-4, -1], kb: [3, -5], fb: [5, -1], ef: [2, -10], hf: [4, -11], eb: [0, -10], hb: [-2, -9] }),
      P({ nk: [1, -12], hd: [1.5, -15], kf: [-1, -5], ff: [-4, -4], kb: [2, -4], fb: [2, 0], ef: [1, -10], hf: [2, -9], eb: [1, -10], hb: [0, -8] }),
    ],
    carry: [
      P({ nk: [1, -12], hd: [1.5, -15], kf: [3, -5], ff: [5, -1], kb: [-2, -4], fb: [-4, -1], ef: [2, -9], hf: [3, -10], eb: [2, -10], hb: [4, -11] }),
      P({ nk: [1, -12], hd: [1.5, -15], kf: [2, -4], ff: [2, 0], kb: [-1, -5], fb: [-4, -4], ef: [2, -9], hf: [3, -10], eb: [1, -10], hb: [2, -9] }),
      P({ nk: [1, -12], hd: [1.5, -15], kf: [-2, -4], ff: [-4, -1], kb: [3, -5], fb: [5, -1], ef: [2, -9], hf: [3, -10], eb: [0, -10], hb: [-2, -9] }),
      P({ nk: [1, -12], hd: [1.5, -15], kf: [-1, -5], ff: [-4, -4], kb: [2, -4], fb: [2, 0], ef: [2, -9], hf: [3, -10], eb: [1, -10], hb: [0, -8] }),
    ],
    stance: [P({ hp: [-1, -6], nk: [2, -9], hd: [3.5, -11], kf: [1, -3], ff: [2, 0], kb: [-3, -3], fb: [-3, 0], ef: [3, -6], hf: [4, -1], eb: [1, -7], hb: [2, -5] })],
    crouch: [P({ hp: [0, -6], nk: [1, -11], hd: [1.5, -14], kf: [2, -3], ff: [2, 0], kb: [-2, -3], fb: [-2, 0], ef: [2, -9], hf: [3, -8], eb: [-1, -9], hb: [1, -8] })],
    block: [
      P({ hp: [0, -6], nk: [1.5, -11], hd: [2.5, -13.5], kf: [2, -3], ff: [3, 0], kb: [-2, -3], fb: [-3, 0], ef: [3, -10], hf: [5, -10], eb: [2, -9], hb: [4, -9] }),
      P({ hp: [0, -6], nk: [1.5, -11], hd: [2.5, -13.5], kf: [1, -3], ff: [2, 0], kb: [-2, -3], fb: [-2, 0], ef: [3, -10], hf: [5, -11], eb: [2, -9], hb: [4, -10] }),
    ],
    throw: [
      P({ nk: [-0.5, -12], hd: [-0.5, -15], kf: [2, -4], ff: [3, 0], kb: [-2, -4], fb: [-3, 0], ef: [-2, -13], hf: [-4, -14], eb: [2, -10], hb: [4, -11] }),
      P({ nk: [1, -12], hd: [1.5, -15], kf: [2, -4], ff: [3, 0], kb: [-1, -4], fb: [-3, -1], ef: [3, -12], hf: [5, -13], eb: [-1, -10], hb: [-2, -8] }),
    ],
    catch: [P({ nk: [0, -12], hd: [0.5, -15], ef: [2, -15], hf: [3, -18], eb: [1, -15], hb: [2, -18], kf: [1, -4], ff: [2, -1], kb: [-1, -4], fb: [-2, -1] })],
    dive: [P({ hp: [-2, -4], nk: [4, -5], hd: [7, -6], kf: [-5, -4], ff: [-8, -3], kb: [-5, -3], fb: [-8, -2], ef: [7, -6], hf: [10, -6], eb: [6, -5], hb: [9, -5] })],
    down: [P({ hp: [-2, -2], nk: [3, -2], hd: [6, -2.5], kf: [-5, -2], ff: [-8, -1], kb: [-5, -1], fb: [-8, -1], ef: [4, -3], hf: [6, -4], eb: [2, -1], hb: [4, -1] })],
    kick: [
      P({ nk: [-1, -12], hd: [-0.5, -15], kf: [-2, -4], ff: [-4, -2], kb: [0, -4], fb: [0, 0], ef: [1, -10], hf: [3, -11], eb: [-3, -10], hb: [-5, -10] }),
      P({ nk: [-1, -12], hd: [-1, -15], kf: [4, -8], ff: [7, -11], kb: [-1, -4], fb: [-1, 0], ef: [-2, -11], hf: [-4, -12], eb: [3, -10], hb: [5, -9] }),
    ],
    celebrate: [
      P({ hp: [0, -8], nk: [0, -13], hd: [0, -16], kf: [1, -5], ff: [2, -2], kb: [-1, -5], fb: [-2, -2], ef: [2, -16], hf: [3, -19], eb: [-2, -16], hb: [-3, -19] }),
      P({ ef: [2, -15], hf: [4, -17], eb: [-2, -15], hb: [-4, -17] }),
    ],
    hold: [P({ hp: [0, -4], nk: [1, -8], hd: [1.5, -11], kf: [2, -2], ff: [3, 0], kb: [-2, -1], fb: [-3, 0], ef: [3, -6], hf: [4, -3], eb: [1, -6], hb: [3, -3] })],
  };

  function rgb(hex) { return U.hexToRgb(hex); }

  // Plot helpers on an RGBA buffer.
  function makeBuf() { return new Uint8ClampedArray(SW * SH * 4); }
  function put(buf, x, y, c) {
    x = Math.round(x) + OX; y = Math.round(y) + OY;
    if (x < 0 || y < 0 || x >= SW || y >= SH) return;
    const i = (y * SW + x) * 4;
    buf[i] = c[0]; buf[i + 1] = c[1]; buf[i + 2] = c[2]; buf[i + 3] = 255;
  }
  function line(buf, a, b, c, w = 1) {
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) * 1.5));
    for (let i = 0; i <= n; i++) {
      const x = a[0] + (b[0] - a[0]) * (i / n), y = a[1] + (b[1] - a[1]) * (i / n);
      put(buf, x, y, c);
      if (w > 1) { put(buf, x + 1, y, c); }
      if (w > 2) { put(buf, x - 1, y, c); }
    }
  }
  function lerpPt(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }

  function drawFigure(buf, j, kit, skin) {
    const S = rgb(skin), Sd = rgb(U.shade(skin, -0.22));
    const J = rgb(kit.jersey), Jd = rgb(U.shade(kit.jersey, -0.25)), T = rgb(kit.trim);
    const Pn = rgb(kit.pants), Pd = rgb(U.shade(kit.pants, -0.25));
    const So = rgb(kit.socks), Sod = rgb(U.shade(kit.socks, -0.3));
    const Sh = [24, 22, 28], Hm = rgb(kit.helmet), Hs = rgb(kit.stripe), M = [205, 208, 214];
    // Back leg (darker), back arm.
    const thighB = lerpPt(j.hp, j.kb, 0.95);
    line(buf, [j.hp[0] - 0.5, j.hp[1]], thighB, Pd, 2);
    line(buf, j.kb, j.fb, Sod, 2);
    line(buf, [j.fb[0], j.fb[1]], [j.fb[0] + 1.5, j.fb[1]], Sh, 2);
    line(buf, [j.nk[0] - 1, j.nk[1] + 1], j.eb, Jd, 2);
    line(buf, j.eb, j.hb, Sd, 1);
    // Torso: thick line from hip to neck with shoulder pads.
    const steps = 8;
    for (let i = 0; i <= steps; i++) {
      const p = lerpPt(j.hp, j.nk, i / steps);
      const w = i >= steps - 2 ? 3 : 2;
      for (let dx = -w; dx <= w - (i >= steps - 2 ? 0 : 1); dx++) put(buf, p[0] + dx, p[1], i >= steps - 1 ? J : J);
    }
    // Shoulder trim + number stripe.
    put(buf, j.nk[0] - 3, j.nk[1] + 1, T); put(buf, j.nk[0] + 3, j.nk[1] + 1, T);
    const mid = lerpPt(j.hp, j.nk, 0.55);
    put(buf, mid[0], mid[1], T); put(buf, mid[0], mid[1] + 1, T); put(buf, mid[0] + 1, mid[1], T);
    // Pants block at the hips.
    for (let dx = -2; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) put(buf, j.hp[0] + dx, j.hp[1] + dy, Pn);
    // Front leg.
    line(buf, [j.hp[0] + 0.5, j.hp[1]], lerpPt(j.hp, j.kf, 0.95), Pn, 2);
    put(buf, j.hp[0] - 2, j.hp[1], T); // pants stripe
    line(buf, j.kf, j.ff, So, 2);
    line(buf, [j.ff[0], j.ff[1]], [j.ff[0] + 1.5, j.ff[1]], Sh, 2);
    // Helmet: 5x4 rounded block, stripe on top, facemask in front.
    const hx = j.hd[0], hy = j.hd[1];
    for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 1; dy++) {
      if ((dy === -2) && (dx === -2 || dx === 2)) continue;
      put(buf, hx + dx, hy + dy, Hm);
    }
    put(buf, hx - 1, hy - 2, Hs); put(buf, hx, hy - 2, Hs); put(buf, hx + 1, hy - 2, Hs);
    put(buf, hx + 1, hy, S); put(buf, hx + 2, hy, S); put(buf, hx + 1, hy + 1, Sd);
    put(buf, hx + 3, hy, M); put(buf, hx + 3, hy + 1, M); put(buf, hx + 2, hy + 1, M);
    // Front arm over the body.
    line(buf, [j.nk[0] + 1, j.nk[1] + 1], j.ef, J, 2);
    line(buf, j.ef, j.hf, S, 1);
    put(buf, j.hf[0], j.hf[1], S);
  }

  function outline(buf) {
    const out = new Uint8ClampedArray(buf);
    for (let y = 0; y < SH; y++) for (let x = 0; x < SW; x++) {
      const i = (y * SW + x) * 4;
      if (buf[i + 3]) continue;
      const n = (xx, yy) => xx >= 0 && yy >= 0 && xx < SW && yy < SH && buf[(yy * SW + xx) * 4 + 3];
      if (n(x - 1, y) || n(x + 1, y) || n(x, y - 1) || n(x, y + 1)) {
        out[i] = OUTLINE[0]; out[i + 1] = OUTLINE[1]; out[i + 2] = OUTLINE[2]; out[i + 3] = 255;
      }
    }
    return out;
  }

  const cache = new Map();

  function frame(kit, skinIdx, pose, f, dir) {
    const key = kit.key + '|' + skinIdx + '|' + pose + '|' + f + '|' + dir;
    let c = cache.get(key);
    if (c) return c;
    const set = POSES[pose] || POSES.stand;
    const j = set[f % set.length];
    const buf = makeBuf();
    drawFigure(buf, j, kit, SKIN[skinIdx % SKIN.length]);
    const data = outline(buf);
    c = document.createElement('canvas');
    c.width = SW; c.height = SH;
    const g = c.getContext('2d');
    const img = g.createImageData(SW, SH);
    if (dir < 0) {
      for (let y = 0; y < SH; y++) for (let x = 0; x < SW; x++) {
        const si = (y * SW + x) * 4, di = (y * SW + (SW - 1 - x)) * 4;
        img.data[di] = data[si]; img.data[di + 1] = data[si + 1]; img.data[di + 2] = data[si + 2]; img.data[di + 3] = data[si + 3];
      }
    } else img.data.set(data);
    g.putImageData(img, 0, 0);
    cache.set(key, c);
    return c;
  }

  // Team kit. Away teams wear white when the colours would clash.
  function kit(team, away, opp) {
    let jersey = team.c1, trim = team.c2, pants = U.luma(team.c2) > 200 ? team.c2 : '#e8e4da';
    let helmet = team.c1 === '#f4f0e6' ? team.c2 : team.c1;
    if (away) {
      const clash = opp && U.colorDist(team.c1, opp.c1) < 140;
      if (clash || U.luma(team.c1) < 40) { jersey = '#f4f0e6'; trim = team.c1; pants = team.c1; }
      // Same-looking helmets are the hardest thing to read on the field, so a
      // clashing away side wears its second color up top when that helps.
      const oppHelmet = opp ? (opp.c1 === '#f4f0e6' ? opp.c2 : opp.c1) : null;
      if (oppHelmet && U.colorDist(helmet, oppHelmet) < 140 && U.colorDist(team.c2, oppHelmet) >= 140 && U.luma(team.c2) < 235) {
        helmet = team.c2; trim = team.c2;
      }
    }
    if (U.luma(jersey) > 225 && !away) trim = team.c2;
    return {
      key: [team.c1, team.c2, jersey, helmet, away ? 1 : 0].join(''),
      helmet,
      stripe: team.c2,
      jersey, trim, pants,
      socks: jersey === '#f4f0e6' ? team.c1 : team.c2 === '#f4f0e6' ? '#e8e4da' : team.c1,
    };
  }

  PG.Sprites = {
    SW, SH, OX, OY, POSES, SKIN,
    frame, kit,
    poseFrames(pose) { return (POSES[pose] || POSES.stand).length; },
    // Draws a player with feet at (x, y) on the given context.
    draw(ctx, kitObj, skinIdx, pose, f, dir, x, y) {
      ctx.drawImage(frame(kitObj, skinIdx, pose, f, dir < 0 ? -1 : 1), Math.round(x) - OX, Math.round(y) - OY);
    },
    clear() { cache.clear(); },
  };
})();
