// World rendering: perspective field (scanline-sliced texture), parallax crowd,
// ad boards, goal posts, ball, markers and the scoreboard HUD.
(function () {
  const PG = (window.PG = window.PG || {});
  const U = PG.U, F = PG.Font;

  const W = 480, H = 270;
  const FIELD_TOP = 70;      // screen row of the far sideline (y = 0)
  const PXY = 3.5;           // screen rows per yard of field depth
  const PXX = 10.5;          // screen px per yard along the field at the near side
  const PERSP = 0.83;        // horizontal scale at the far sideline
  const PXZ = 7;             // screen px per yard of height
  const FW = 53.33;          // field width in yards
  const TEX_X0 = -22, TEX_X1 = 122;
  const TEX_ROW0 = 46;       // first screen row covered by the field texture
  const STANDS_TOP = 17;

  const R = (PG.Render = {
    W, H, FIELD_TOP, PXY, PXX, PXZ, FW,
    cam: { x: 50, shake: 0 },
    tex: null, crowd: null, crowdCheer: null, hype: 0,

    persp(y) { return PERSP + (1 - PERSP) * (y / FW); },
    project(x, y, z = 0) {
      const s = R.persp(y);
      return [W / 2 + (x - R.cam.x) * PXX * s, FIELD_TOP + y * PXY - z * PXZ * s, s];
    },
    unproject(sx, sy) {
      const y = (sy - FIELD_TOP) / PXY;
      const s = R.persp(y);
      return [R.cam.x + (sx - W / 2) / (PXX * s), y];
    },
    clampCam(x) { return U.clamp(x, 6.5, 93.5); },

    // ---------- field texture ----------
    buildField(leftTeam, rightTeam, homeTeam) {
      const tw = Math.ceil((TEX_X1 - TEX_X0) * PXX), th = H - TEX_ROW0;
      const c = document.createElement('canvas');
      c.width = tw; c.height = th;
      const g = c.getContext('2d');
      const tx = (x) => Math.round((x - TEX_X0) * PXX);
      const ty = (y) => Math.round(FIELD_TOP + y * PXY - TEX_ROW0);
      // Surroundings.
      g.fillStyle = '#2a6532'; g.fillRect(0, 0, tw, th);
      // Ad boards along the far wall.
      const ads = [['PIXEL COLA', '#c8102e', '#f4f0e6'], ['TURBO TIRES', '#14224e', '#ffd23f'], ['8-BIT BURGERS', '#ffb81c', '#7a1f2b'],
        ['GRID GEAR', '#22252b', '#9bc53d'], ['MEGA MART', '#2f6fde', '#f4f0e6'], ['ZAP ENERGY', '#9b59d0', '#ffd23f'], ['LUCKY LANES', '#1d6b44', '#f4f0e6']];
      // The boards are drawn later as their own unscaled band (see drawWorld):
      // squeezing 1-pixel lettering through the perspective drops columns and
      // garbles the names, so the texture only gets the dark backing here.
      const adTop = 0, adH = ty(-4.1) - adTop;
      g.fillStyle = '#15182b'; g.fillRect(0, adTop, tw, adH);
      const widths = ads.map(([txt]) => F.width(txt) + 24);
      const band = document.createElement('canvas');
      band.width = U.sum(widths, (w) => w); band.height = adH;
      const bg2 = band.getContext('2d');
      bg2.fillStyle = '#15182b'; bg2.fillRect(0, 0, band.width, adH);
      let ax = 0;
      ads.forEach(([txt, bg, fg], i) => {
        const w = widths[i];
        bg2.fillStyle = bg; bg2.fillRect(ax + 1, 1, w - 2, adH - 2);
        F.draw(bg2, txt, ax + Math.floor((w - F.width(txt)) / 2), Math.max(1, Math.floor((adH - 7) / 2)), fg, 1);
        ax += w;
      });
      R.adBand = band;
      // Field stripes (5-yard mowing pattern) and end zones.
      const y0 = ty(0), y1 = ty(FW);
      for (let x = 0; x < 100; x += 5) {
        g.fillStyle = (x / 5) % 2 ? '#3b9445' : '#43a34c';
        g.fillRect(tx(x), y0, tx(x + 5) - tx(x), y1 - y0);
      }
      const endZone = (x0, team) => {
        g.fillStyle = U.shade(team.c1, U.luma(team.c1) > 190 ? -0.15 : -0.08);
        g.fillRect(tx(x0), y0, tx(x0 + 10) - tx(x0), y1 - y0);
        const name = (team.name || team.abbr).toUpperCase().replace(/[^A-Z0-9 ]/g, '');
        const letters = name.split('');
        const step = Math.min(10, Math.floor((y1 - y0 - 10) / letters.length));
        const start = Math.round((y0 + y1) / 2 - (letters.length * step) / 2);
        const col = U.luma(team.c1) > 150 ? U.shade(team.c2, -0.2) : team.c2 === team.c1 ? '#f4f0e6' : team.c2;
        g.save(); g.scale(2, 1);
        letters.forEach((ch, i) => F.draw(g, ch, (tx(x0 + 5)) / 2, start + i * step, col, 1, 'center', U.shade(team.c1, -0.45)));
        g.restore();
      };
      endZone(-10, leftTeam);
      endZone(100, rightTeam);
      // Lines.
      g.fillStyle = '#f4f2ea';
      g.fillRect(tx(-10), y0 - 2, tx(110) - tx(-10), 2);
      g.fillRect(tx(-10), y1, tx(110) - tx(-10), 2);
      for (const x of [-10, 110]) g.fillRect(tx(x) - 1, y0, 2, y1 - y0);
      for (let x = 0; x <= 100; x += 5) g.fillRect(tx(x) - 1, y0, x % 50 === 0 ? 3 : 2, y1 - y0);
      for (let x = 1; x < 100; x++) {
        if (x % 5 === 0) continue;
        for (const hy of [0.7, FW - 0.7]) g.fillRect(tx(x) - 1, ty(hy) - 1, 2, 2);
        for (const hy of [23.58, 29.75]) g.fillRect(tx(x) - 1, ty(hy) - 1, 2, 2);
      }
      // Two-point / PAT marks.
      for (const x of [2, 98]) g.fillRect(tx(x) - 1, ty(26.2), 2, 3);
      // Yard numbers: upright on the near side, upside down on the far side.
      const numCanvas = (txt) => {
        const nc = document.createElement('canvas');
        nc.width = F.width(txt) * 2 + 2; nc.height = 8;
        const ng = nc.getContext('2d');
        ng.save(); ng.scale(2, 1); F.draw(ng, txt, 0, 0, '#f4f2ea'); ng.restore();
        return nc;
      };
      for (let x = 10; x <= 90; x += 10) {
        const n = x <= 50 ? x : 100 - x;
        const s = String(n);
        const a = numCanvas(s[0]), b = numCanvas(s[1]);
        const yNear = ty(FW - 12) - 4;
        g.drawImage(a, tx(x) - a.width - 3, yNear);
        g.drawImage(b, tx(x) + 4, yNear);
        // Far side, rotated 180 degrees.
        const yFar = ty(12) - 3;
        for (const [cv, dx] of [[b, -b.width - 3], [a, 4]]) {
          g.save(); g.translate(tx(x) + dx + cv.width, yFar + cv.height); g.scale(-1, -1); g.drawImage(cv, 0, 0); g.restore();
        }
        // Direction arrows toward the nearer goal.
        if (x !== 50) {
          const dir = x < 50 ? -1 : 1;
          const axp = tx(x) + (dir < 0 ? -a.width - 7 : b.width + 7);
          for (let i = 0; i < 3; i++) g.fillRect(axp + (dir < 0 ? i : -i), yNear + 3 - i, 1, 1 + i * 2);
        }
      }
      // Midfield logo of the home team.
      const cx = tx(50), cy = ty(FW / 2);
      for (let dy = -10; dy <= 10; dy++) {
        const half = Math.round(Math.sqrt(1 - (dy / 10.5) ** 2) * 34);
        g.fillStyle = Math.abs(dy) >= 9 || half >= 33 ? homeTeam.c2 : homeTeam.c1;
        g.fillRect(cx - half, cy + dy, half * 2, 1);
        if (Math.abs(dy) < 9) { g.fillStyle = homeTeam.c2; g.fillRect(cx - half, cy + dy, 2, 1); g.fillRect(cx + half - 2, cy + dy, 2, 1); }
      }
      g.save(); g.scale(2, 1);
      F.draw(g, homeTeam.abbr, cx / 2, cy - 3, U.luma(homeTeam.c1) > 160 ? '#14182e' : '#f4f0e6', 1, 'center');
      g.restore();
      R.tex = c;
      R.texYOff = 0;
    },

    buildCrowd(home, away) {
      const cw = 1400, ch = 30;
      const mk = (cheer) => {
        const c = document.createElement('canvas');
        c.width = cw; c.height = ch;
        const g = c.getContext('2d');
        g.fillStyle = '#1b1f38'; g.fillRect(0, 0, cw, ch);
        // Roof line and light strip.
        g.fillStyle = '#0d0f1f'; g.fillRect(0, 0, cw, 3);
        for (let x = 6; x < cw; x += 40) { g.fillStyle = '#fff6c8'; g.fillRect(x, 1, 6, 1); }
        let seed = 7;
        const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
        const colors = [home.c1, home.c1, home.c2, home.c1, away.c1, away.c2, '#f4f0e6', '#a7a9ac', '#e8504a', '#4fc3f7'];
        for (let row = 0; row < 5; row++) {
          const yy = 4 + row * 5;
          g.fillStyle = row % 2 ? '#262b4a' : '#232842'; g.fillRect(0, yy + 3, cw, 2);
          for (let x = (row % 2) * 2; x < cw; x += 4) {
            if (x % 120 > 112) continue; // aisle
            if (rnd() < 0.08) continue; // empty seat
            const col = colors[Math.floor(rnd() * colors.length)];
            const skin = PG.Sprites.SKIN[Math.floor(rnd() * 5)];
            const up = cheer && rnd() < 0.6 ? 1 : 0;
            g.fillStyle = col; g.fillRect(x, yy + 2 - up, 3, 3);
            g.fillStyle = skin; g.fillRect(x + 1, yy - up, 1, 2);
            if (cheer && up) { g.fillRect(x, yy - 2, 1, 2); g.fillRect(x + 2, yy - 2, 1, 2); }
          }
        }
        return c;
      };
      R.crowd = mk(false);
      R.crowdCheer = mk(true);
    },

    setTeams(leftTeam, rightTeam, homeTeam, awayTeam) {
      R.buildField(leftTeam, rightTeam, homeTeam);
      R.buildCrowd(homeTeam, awayTeam);
    },

    // ---------- world ----------
    drawWorld(ctx, t) {
      ctx.imageSmoothingEnabled = false;
      const cx = R.cam.x + (R.cam.shake ? (Math.random() - 0.5) * R.cam.shake : 0);
      // Sky / stadium back.
      ctx.fillStyle = '#0e1124'; ctx.fillRect(0, 0, W, STANDS_TOP + 2);
      // Crowd with parallax.
      if (R.crowd) {
        const cheer = R.hype > 0 && Math.floor(t * 8) % 2 === 0;
        const img = cheer ? R.crowdCheer : R.crowd;
        const off = Math.floor(((cx * PXX * 0.78) % img.width + img.width) % img.width);
        ctx.drawImage(img, off, 0, Math.min(W, img.width - off), 30, 0, STANDS_TOP, Math.min(W, img.width - off), 30);
        if (img.width - off < W) ctx.drawImage(img, 0, 0, W - (img.width - off), 30, img.width - off, STANDS_TOP, W - (img.width - off), 30);
      }
      ctx.fillStyle = '#0b0d1c'; ctx.fillRect(0, TEX_ROW0 - 1, W, 1);
      // Field texture, one scanline at a time for the perspective.
      if (R.tex) {
        for (let r = TEX_ROW0; r < H; r++) {
          const y = (r - FIELD_TOP) / PXY;
          const s = R.persp(y);
          const half = W / 2 / (PXX * s);
          const sx = (cx - half - TEX_X0) * PXX;
          const sw = (2 * half) * PXX;
          ctx.drawImage(R.tex, sx, r - TEX_ROW0, sw, 1, 0, r, W, 1);
        }
      }
      // Ad boards: a 1:1 band that scrolls at the far wall's perspective speed.
      if (R.adBand) {
        const band = R.adBand, bw = band.width;
        const s = R.persp((TEX_ROW0 + band.height / 2 - FIELD_TOP) / PXY);
        const base = W / 2 - (cx - TEX_X0) * PXX * s;
        let x = Math.round(((base % bw) + bw) % bw) - bw;
        for (; x < W; x += bw) ctx.drawImage(band, x, TEX_ROW0);
      }
    },

    // Vertical line across the field at yard x (LOS / first-down markers).
    fieldLine(ctx, x, color, dashed) {
      ctx.fillStyle = color;
      for (let r = FIELD_TOP; r < FIELD_TOP + FW * PXY; r++) {
        if (dashed && Math.floor(r / 3) % 2) continue;
        const [sx] = R.project(x, (r - FIELD_TOP) / PXY);
        ctx.fillRect(Math.round(sx), r, 1, 1);
      }
    },

    shadow(ctx, x, y, w = 7, alpha = 0.35) {
      const [sx, sy] = R.project(x, y);
      ctx.fillStyle = 'rgba(0,0,0,' + alpha + ')';
      ctx.fillRect(Math.round(sx - w / 2), Math.round(sy) - 1, w, 2);
      ctx.fillRect(Math.round(sx - w / 2) + 1, Math.round(sy) - 2, w - 2, 1);
    },

    ball(ctx, x, y, z, spin) {
      const [gx, gy] = R.project(x, y, 0);
      ctx.fillStyle = 'rgba(0,0,0,0.35)';
      const sw = z > 6 ? 2 : 3;
      ctx.fillRect(Math.round(gx - sw / 2), Math.round(gy) - 1, sw, 1);
      const [sx, sy] = R.project(x, y, z);
      const X = Math.round(sx), Y = Math.round(sy);
      ctx.fillStyle = '#1a1210';
      ctx.fillRect(X - 3, Y - 2, 6, 4);
      ctx.fillStyle = '#8a4b22';
      if (spin % 2) { ctx.fillRect(X - 2, Y - 2, 4, 4); ctx.fillRect(X - 1, Y - 3, 2, 6); }
      else { ctx.fillRect(X - 2, Y - 1, 4, 2); ctx.fillRect(X - 1, Y - 2, 2, 4); ctx.fillRect(X - 3, Y - 1, 1, 2); ctx.fillRect(X + 2, Y - 1, 1, 2); }
      ctx.fillStyle = '#f4f0e6'; ctx.fillRect(X - 1, Y - 1, 2, 1);
    },

    // Goal posts at the back of an end zone (x = 110 or -10).
    goalPost(ctx, x, front) {
      const yc = FW / 2, half = 3.08, bar = 3.33, top = 11.5;
      const P = (yy, z) => R.project(x, yy, z).map(Math.round);
      const col = '#ffd23f', dark = '#b8901c';
      const seg = (a, b, c) => {
        const n = Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]));
        ctx.fillStyle = c;
        for (let i = 0; i <= n; i++) ctx.fillRect(Math.round(a[0] + (b[0] - a[0]) * i / (n || 1)), Math.round(a[1] + (b[1] - a[1]) * i / (n || 1)), 2, 1);
      };
      if (!front) {
        seg(P(yc + 1.2, 0), P(yc + 1.2, bar - 0.6), dark);
        seg(P(yc - half, bar), P(yc + half, bar), col);
        seg(P(yc - half, bar), P(yc - half, top), col);
      } else {
        seg(P(yc + half, bar), P(yc + half, top), col);
      }
    },

    // ---------- HUD ----------
    hud(ctx, h) {
      ctx.fillStyle = '#0b0d1c'; ctx.fillRect(0, 0, W, 17);
      ctx.fillStyle = '#2a3060'; ctx.fillRect(0, 17, W, 1);
      const team = (x, t, score, tos, poss) => {
        const light = U.luma(t.c1) > 150;
        ctx.fillStyle = t.c1; ctx.fillRect(x, 2, 26, 13);
        ctx.fillStyle = t.c2; ctx.fillRect(x, 13, 26, 2);
        F.draw(ctx, t.abbr, x + 13, 4, light ? '#14182e' : '#f4f0e6', 1, 'center');
        ctx.fillStyle = '#161a33'; ctx.fillRect(x + 27, 2, 21, 13);
        for (let i = 0; i < 3; i++) { ctx.fillStyle = i < tos ? '#ffd23f' : '#3a3f66'; ctx.fillRect(x + 31 + i * 5, 12, 3, 2); }
        if (poss) { ctx.fillStyle = '#ffd23f'; ctx.fillRect(x - 4, 6, 2, 5); ctx.fillRect(x - 5, 7, 4, 3); }
      };
      // Bigger score digits.
      team(8, h.left, '', h.leftTo, h.poss === 'left');
      team(66, h.right, '', h.rightTo, h.poss === 'right');
      F.draw(ctx, String(h.leftScore), 46, 3, '#f4f0e6', 1, 'center');
      F.draw(ctx, String(h.rightScore), 104, 3, '#f4f0e6', 1, 'center');
      // Clock.
      ctx.fillStyle = '#05060f'; ctx.fillRect(140, 2, 74, 13);
      F.draw(ctx, h.qLabel, 146, 5, '#9aa3d8');
      F.draw(ctx, h.clock, 208, 5, '#ffd23f', 1, 'right');
      // Down and distance / ball spot.
      if (h.down) {
        ctx.fillStyle = '#161a33'; ctx.fillRect(220, 2, 128, 13);
        F.draw(ctx, h.down, 226, 5, '#f4f0e6');
        F.draw(ctx, h.spot, 342, 5, '#9aa3d8', 1, 'right');
      }
      if (h.playClock != null) {
        ctx.fillStyle = '#05060f'; ctx.fillRect(354, 2, 26, 13);
        F.draw(ctx, ':' + String(Math.max(0, Math.ceil(h.playClock))).padStart(2, '0'), 367, 5, h.playClock <= 5 ? '#e8504a' : '#f4f0e6', 1, 'center');
      }
      if (h.note) F.draw(ctx, h.note, 470, 5, '#9bc53d', 1, 'right');
    },

    banner(ctx, text, sub, age, color = '#ffd23f') {
      const scale = text.length > 12 ? 2 : 3;
      const appear = Math.min(1, age / 0.18);
      const y = 96 - (1 - appear) * 30;
      ctx.fillStyle = 'rgba(8,10,24,' + (0.72 * appear) + ')';
      ctx.fillRect(0, y - 8, W, 7 * scale + (sub ? 22 : 16));
      ctx.fillStyle = color; ctx.fillRect(0, y - 8, W, 1); ctx.fillRect(0, y - 9 + 7 * scale + (sub ? 22 : 16), W, 1);
      F.outline(ctx, text, W / 2, y, color, '#0b0d1c', scale, 'center');
      if (sub) F.draw(ctx, sub, W / 2, y + 7 * scale + 5, '#f4f0e6', 1, 'center');
    },

    // Small framed text box (tips, play names).
    tag(ctx, text, x, y, fg = '#f4f0e6', bg = 'rgba(8,10,24,0.78)', align = 'center') {
      const w = F.width(text) + 6;
      const x0 = align === 'center' ? Math.round(x - w / 2) : align === 'right' ? Math.round(x - w) : Math.round(x);
      ctx.fillStyle = bg; ctx.fillRect(x0, Math.round(y), w, 11);
      F.draw(ctx, text, x0 + 3, Math.round(y) + 2, fg);
    },
  });
})();
