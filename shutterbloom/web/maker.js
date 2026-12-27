// The reel maker: one drawing -> 40-odd cels on a golden spiral -> a mesh for the stage and an STL.
"use strict";

const SHAPES = { // drawn in a 100 x 100 box, y down, flying up
  bird: "M50 14C54 14 57 18 57 25L58 34C72 26 88 30 97 44C84 42 72 46 62 58L58 68L68 88L50 80L32 88L42 68L38 58C28 46 16 42 3 44C12 30 28 26 42 34L43 25C43 18 46 14 50 14Z",
  fish: "M50 6C68 20 74 40 66 56C62 66 58 72 57 76L76 94C66 92 58 92 50 88C42 92 34 92 24 94L43 76C42 72 38 66 34 56C26 40 32 20 50 6Z",
  heart: "M50 90C20 66 6 50 6 32C6 18 17 8 30 8C39 8 46 13 50 21C54 13 61 8 70 8C83 8 94 18 94 32C94 50 80 66 50 90Z",
  star: "M50 4L63 36L97 38L71 60L80 94L50 75L20 94L29 60L3 38L37 36Z",
  rocket: "M50 2C64 14 70 32 68 54L84 72L82 90L64 80L58 80L50 98L42 80L36 80L18 90L16 72L32 54C30 32 36 14 50 2Z",
  ghost: "M50 6C74 6 84 24 84 46L86 92L72 80L61 94L50 81L39 94L28 80L14 92L16 46C16 24 26 6 50 6Z",
};
const MOVES = { // cel k -> [scale x, scale y, turn in degrees]
  flap: ["Flap", k => { const c = .5 + .5 * Math.cos(k / 9 * TAU); return [.5 + .5 * c, 1.08 - .08 * c, 0]; }],
  wiggle: ["Wiggle", k => [1, 1, 24 * Math.sin(k / 10 * TAU)]],
  tumble: ["Tumble", k => [1, 1, k * 15]],
  pulse: ["Pulse", k => { const s = .84 + .20 * Math.sin(k / 10 * TAU); return [s, s, 0]; }],
  glide: ["Just glide", () => [1, 1, 0]],
};
const COUNTS = { few: ["Few, big", 34], some: ["Some", 46], many: ["Many, small", 62] };

const Maker = {
  R0: 12.4, R1: 30.4, Z0: 2.8, Z1: 3.8, PX: 13,

  // outline of whatever `paint(ctx)` fills, as smooth closed rings in the canvas' pixels
  trace(paint, w, h, blur) {
    const c = this.cv || (this.cv = document.createElement("canvas")); c.width = w; c.height = h;
    const x = c.getContext("2d", { willReadFrequently: true }); x.fillStyle = "#000"; paint(x);
    const d = x.getImageData(0, 0, w, h).data; let a = new Float32Array(w * h), b = new Float32Array(w * h);
    for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3] / 255;
    const r = Math.max(1, Math.round(blur)), n = 2 * r + 1; // three box blurs: drops slivers a nozzle can't draw
    for (let pass = 0; pass < 2; pass++) {
      for (let y = 0; y < h; y++) { let s = 0; for (let i = -r; i <= r; i++) s += a[y * w + Math.min(w - 1, Math.max(0, i))]; for (let i = 0; i < w; i++) { b[y * w + i] = s / n; s += a[y * w + Math.min(w - 1, i + r + 1)] - a[y * w + Math.max(0, i - r)]; } }
      for (let i = 0; i < w; i++) { let s = 0; for (let y = -r; y <= r; y++) s += b[Math.min(h - 1, Math.max(0, y)) * w + i]; for (let y = 0; y < h; y++) { a[y * w + i] = s / n; s += b[Math.min(h - 1, y + r + 1) * w + i] - b[Math.max(0, y - r) * w + i]; } }
    }
    for (let i = 0; i < w; i++) a[i] = a[(h - 1) * w + i] = 0; for (let y = 0; y < h; y++) a[y * w] = a[y * w + w - 1] = 0;
    // marching squares, inside on the left; edges are joined through a map of start points
    const next = new Map(), T = .5, K = (e, v) => e * 4 + v, pt = new Map();
    const hor = (i, y) => { const k = K(y * w + i, 0), p = a[y * w + i], q = a[y * w + i + 1]; pt.set(k, [i + (T - p) / (q - p), y]); return k; };
    const ver = (i, y) => { const k = K(y * w + i, 1), p = a[y * w + i], q = a[(y + 1) * w + i]; pt.set(k, [i, y + (T - p) / (q - p)]); return k; };
    for (let y = 0; y < h - 1; y++) for (let i = 0; i < w - 1; i++) {
      const A = a[y * w + i] > T, B = a[y * w + i + 1] > T, C = a[(y + 1) * w + i + 1] > T, D = a[(y + 1) * w + i] > T, m = A | B << 1 | C << 2 | D << 3;
      if (!m || m === 15) continue;
      const t = () => hor(i, y), r_ = () => ver(i + 1, y), b_ = () => hor(i, y + 1), l = () => ver(i, y), go = (p, q) => next.set(p, q);
      switch (m) {
        case 1: go(t(), l()); break; case 2: go(r_(), t()); break; case 3: go(r_(), l()); break; case 4: go(b_(), r_()); break;
        case 5: go(t(), l()); go(b_(), r_()); break; case 6: go(b_(), t()); break; case 7: go(b_(), l()); break; case 8: go(l(), b_()); break;
        case 9: go(t(), b_()); break; case 10: go(r_(), t()); go(l(), b_()); break; case 11: go(r_(), b_()); break; case 12: go(l(), r_()); break;
        case 13: go(t(), r_()); break; case 14: go(l(), t()); break;
      }
    }
    const rings = [];
    while (next.size) { const s = next.keys().next().value, ring = []; let k = s; while (next.has(k)) { ring.push(pt.get(k)); const q = next.get(k); next.delete(k); k = q; } if (ring.length > 7) rings.push(ring); }
    return rings;
  },
  thin(r, e) { // Ramer-Douglas-Peucker on a closed ring
    let far = 0, fd = 0; r.forEach((p, i) => { const d = Math.hypot(p[0] - r[0][0], p[1] - r[0][1]); if (d > fd) { fd = d; far = i; } });
    const run = (a, b) => { let m = -1, md = e; const [ax, ay] = r[a], [bx, by] = r[b % r.length], L = Math.hypot(bx - ax, by - ay) || 1; for (let i = a + 1; i < b; i++) { const d = Math.abs((bx - ax) * (r[i][1] - ay) - (by - ay) * (r[i][0] - ax)) / L; if (d > md) { md = d; m = i; } } return m < 0 ? [r[a]] : [...run(a, m), ...run(m, b)]; };
    return [...run(0, far), ...run(far, r.length)];
  },
  area(r) { let s = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) s += r[j][0] * r[i][1] - r[i][0] * r[j][1]; return s / 2; },

  // art: {paths: [Path2D], w, h}, already centred on 0,0 with its longest side = 1
  cels(art, move, count) {
    const N = COUNTS[count][1], g = Math.log(this.R1 / this.R0) / (N - 1), near = .95 * Math.sqrt(TAU * g), f = MOVES[move][1];
    const spinW = move === "tumble" ? Math.hypot(art.w, art.h) * .8 : 0, w = Math.max(art.w, spinW), h = Math.max(art.h, spinW);
    const size = Math.min(near * .92 / Math.sqrt(w * h), near * 1.32 / Math.max(w, h)), out = [];
    for (let k = 0; k < N; k++) {
      const r = this.R0 * Math.exp(g * k), S = size * r, [sx, sy, turn] = f(k), box = Math.ceil((S * 1.5 + 1.6) * this.PX), a = k * GOLD * RAD;
      const rings = this.trace(x => { x.translate(box / 2, box / 2); x.rotate(turn * RAD); x.scale(S * sx * this.PX, S * sy * this.PX); art.paths.forEach(p => x.fill(p)); }, box, box, .2 * this.PX);
      const flat = rings.map(q => this.thin(q, .25).map(([x, y]) => { // pad up (-y) becomes outwards (+r); the flip of y reverses the ring
        const u = r - (y - box / 2) / this.PX, v = -(x - box / 2) / this.PX; return [u * Math.cos(a) - v * Math.sin(a), u * Math.sin(a) + v * Math.cos(a)];
      }).reverse()).filter(q => q.length > 2 && Math.abs(this.area(q)) > .35);
      const solid = flat.filter(q => this.area(q) > 0), holes = flat.filter(q => this.area(q) < 0);
      const inside = (p, q) => { let c = false; for (let i = 0, j = q.length - 1; i < q.length; j = i++) if ((q[i][1] > p[1]) !== (q[j][1] > p[1]) && p[0] < (q[j][0] - q[i][0]) * (p[1] - q[i][1]) / (q[j][1] - q[i][1]) + q[i][0]) c = !c; return c; };
      solid.forEach(s => out.push([s, ...holes.filter(o => inside(o[0], s))]));
    }
    return out;
  },
  prisms(cels) { // closed solids: [[ [x,y,z] x3 ]...]
    const T = [], { Z0: a, Z1: b } = this;
    for (const rings of cels) {
      const flat = [], holes = []; rings.forEach((r, i) => { if (i) holes.push(flat.length / 2); r.forEach(p => flat.push(p[0], p[1])); });
      const ix = earcut(flat, holes), P = (i, z) => [flat[2 * i], flat[2 * i + 1], z];
      for (let i = 0; i < ix.length; i += 3) {
        let [p, q, r] = [ix[i], ix[i + 1], ix[i + 2]]; const [A, B, C] = [P(p, b), P(q, b), P(r, b)];
        if ((B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) < 0) [q, r] = [r, q];
        T.push([P(p, b), P(q, b), P(r, b)], [P(p, a), P(r, a), P(q, a)]);
      }
      rings.forEach(r => r.forEach((p, i) => { const q = r[(i + 1) % r.length]; T.push([[...p, a], [...q, a], [...q, b]], [[...p, a], [...q, b], [...p, b]]); }));
    }
    return T;
  },
  view(tris) { // flat-shaded mesh for the stage
    const n = tris.length, pos = new Int16Array(n * 9), nrm = new Int8Array(n * 9), idx = new Uint32Array(n * 3), q = .002;
    tris.forEach((t, i) => { const N = norm(cross(sub(t[1], t[0]), sub(t[2], t[0]))); for (let c = 0; c < 3; c++) for (let d = 0; d < 3; d++) { pos[i * 9 + c * 3 + d] = Math.round(t[c][d] / q); nrm[i * 9 + c * 3 + d] = Math.round((N[d] || 0) * 127); } });
    for (let i = 0; i < idx.length; i++) idx[i] = i;
    // vertices are padded to nothing: 3 x int16 and 3 x int8 streams
    return { q, pos, nrm, idx, wide: true };
  },
  solid(d) { // print/*.json -> triangles
    const p = new Int32Array(bytes(d.mesh.pos)), i = new Uint32Array(bytes(d.mesh.idx)), q = d.mesh.q, V = k => [p[k * 3] * q, p[k * 3 + 1] * q, p[k * 3 + 2] * q], T = [];
    for (let k = 0; k < i.length; k += 3) T.push([V(i[k]), V(i[k + 1]), V(i[k + 2])]);
    return T;
  },
  stl(tris) {
    const b = new ArrayBuffer(84 + tris.length * 50), v = new DataView(b); "Odd Layer SB-05 SHUTTERBLOOM".split("").forEach((c, i) => v.setUint8(i, c.charCodeAt(0)));
    v.setUint32(80, tris.length, true); let o = 84;
    for (const t of tris) { const n = norm(cross(sub(t[1], t[0]), sub(t[2], t[0]))); for (const p of [n, ...t]) for (const x of p) { v.setFloat32(o, x || 0, true); o += 4; } o += 2; }
    return b;
  },
};
