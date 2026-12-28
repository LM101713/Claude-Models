"""
SpikeRoll V2 concept study: geometry (numpy only).

Every roller is one closed surface r(theta, s): a bottom recess, a rim, the textured side, a rim
and a thumb dish, joined into a single shell, so each mesh is watertight by construction.

Textures live on a diamond lattice. In lattice coordinates (p, q) every spike is a unit square,
and the height is zero on the square's edge. Splitting a square 2 x 2 gives four spikes of half the
size whose outer edges are still at zero height, so textures of different size meet without a
seam, a step or a ring.
"""
import numpy as np

PI = np.pi


def smoothstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def frac(x):
    return x - np.round(x)


def spike(fp, fq, n, eps):
    """Unit pyramid on a unit square: 1 at the centre, 0 on the edge.
    n: ridge softness (p-norm; high = crisp). eps: tip rounding (0 = needle)."""
    a, b = 2 * np.abs(fp), 2 * np.abs(fq)
    m = np.maximum(a, b)
    d = m * ((a / np.maximum(m, 1e-9)) ** n + (b / np.maximum(m, 1e-9)) ** n) ** (1 / n)
    d = np.where(m > 1e-9, d, 0)
    d = d + (m - d) * m ** 3          # keep the edge of the cell exactly at zero
    return (np.sqrt(1 + eps ** 2) - np.sqrt(d ** 2 + eps ** 2)) / (np.sqrt(1 + eps ** 2) - eps)


#           ridge n, tip eps
STYLE = {0: (10, 0.10),   # deep
         1: (2.8, 0.80),  # soft
         2: (10, 0.30)}   # micro


def textured(p, q, level):
    """0-1 height of the subdivided lattice: level 0 = whole cell, 1 = 2x2, 2 = 4x4."""
    h = np.zeros_like(p)
    for k in (0, 1, 2):
        s = 2 ** k
        off = 0.0 if k == 0 else 0.5
        t = spike(frac(p * s + off), frac(q * s + off), *STYLE[k])
        h = np.where(level == k, t, h)
    return h


# ------------------------------------------------------------------ side surfaces: r(theta, z)

class V1:
    """Stand-in for V1, reconstructed from the photo: 12 straight rows of about 20 square
    pyramids. Dimensions are estimates (length and diameter scaled to its published 21 g)."""
    name, L, nt = "V1 (reconstructed)", 80.0, 960
    N, rows, rb, h = 20, 12, 14.6, 2.8
    rim = 0.4
    zones = None

    def side(self, th, z):
        p, q = self.N * th / (2 * PI), z / self.L * self.rows - 0.5
        return self.rb + self.h * spike(frac(p), frac(q), 40, 0.05), None


class Cascade:
    """A. Waisted body. Textures run end to end; each spike splits into four at a zone change."""
    name, L, nt = "Cascade", 76.0, 1024
    N = 8                                         # columns: 8 deep, 16 soft, 32 micro
    H = (4.0, 2.4, 1.15)                          # spike height: deep, soft, micro
    rim, rim_r = 1.8, (15.1, 17.7)
    R_end, R_waist = 18.5, 15.0                   # radius over the spike tips
    cells = 10.0                                  # half-rows of the coarse lattice end to end
    split = (0.375, 0.665)

    def envelope(self, z):
        t = 2 * z / self.L - 1
        return self.R_waist + (self.R_end - self.R_waist) * (1 - np.cos(PI * np.abs(t))) / 2

    def height(self, z):                          # graded, so every tip lands on the envelope
        f, (s1, s2) = z / self.L, self.split
        return self.H[0] + (self.H[1] - self.H[0]) * smoothstep(f, s1 - .14, s1 + .02) + \
            (self.H[2] - self.H[1]) * smoothstep(f, s2 - .05, s2 + .07)

    def base(self, z):
        return self.envelope(z) - self.height(z)

    def vmap(self, z):                            # conformal: diamonds keep their shape
        zz = np.linspace(0, self.L, 4001)
        c = np.concatenate([[0], np.cumsum(np.diff(zz) / ((self.base(zz[1:]) + self.base(zz[:-1])) / 2 + 1.2))])
        return np.interp(z, zz, c / c[-1])

    def side(self, th, z):
        v = self.vmap(z) * self.cells
        x = self.N * th / PI
        p, q = (x + v) / 2, (x - v) / 2
        vc = np.round(p) - np.round(q)            # v of this cell's centre
        zc = np.interp(vc / self.cells, self.vmap(np.linspace(0, self.L, 801)), np.linspace(0, 1, 801))
        lev = np.where(zc < self.split[0], 0, np.where(zc < self.split[1], 1, 2))
        return self.base(z) + self.height(z) * textured(p, q, lev), lev


class Swirl:
    """B. Straight body, constant tip diameter. Three textures wind around it as bands."""
    name, L, nt = "Swirl", 76.0, 1008
    N, b, R = 9, 7.6, 18.0
    H = (3.8, 2.4, 1.1)
    rim, rim_r = 1.8, (15.4, 16.2)

    def side(self, th, z):
        x, v = self.N * th / PI, z / self.b
        p, q = (x + v) / 2, (x - v) / 2
        cell = np.mod(np.round(p), self.N)
        lev = (cell // 3).astype(int)
        s = np.mod(p + 0.5, self.N) * 4 / 3       # 0-4 deep, 4-8 soft, 8-12 micro
        hs = np.interp(s, [0, 1.0, 3.0, 4.0, 7.0, 8.0, 9.0, 12],
                       [1.6, 3.6, 3.8, 2.6, 2.4, 1.25, 1.1, 1.1])
        return self.R - hs + hs * textured(p, q, lev), lev


class TriFace:
    """C. Constant-width rounded triangle: the gap between two palms never changes, but each
    120 degree face carries one texture."""
    name, L, nt = "Tri-Face", 76.0, 1008
    N, W, c = 9, 36.0, 1.55
    H = (3.8, 2.4, 1.1)
    rim, rim_r = 1.8, None

    def section(self, n=7200):
        f = np.linspace(0, 2 * PI, n + 1)
        h, dh = self.W / 2 - self.c * np.cos(3 * f), 3 * self.c * np.sin(3 * f)
        x, y = h * np.cos(f) - dh * np.sin(f), h * np.sin(f) + dh * np.cos(f)
        th = np.unwrap(np.arctan2(y, x))
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        return th, np.hypot(x, y), s / s[-1]

    def side(self, th, z):
        T, Rr, S = self.section()
        t = np.mod(th, 2 * PI)
        R, u = np.interp(t, T, Rr), np.interp(t, T, S)
        x, v = 2 * self.N * u, z / (PI * self.W / (2 * self.N))
        p, q = (x + v) / 2, (x - v) / 2
        xc = np.mod((np.round(p) + np.round(q)) / 2 / self.N + 1 / 6, 1)
        lev = np.minimum((np.floor(xc * 3 + 1e-6)).astype(int), 2)
        w = np.mod(u + 1 / 6, 1)
        hs = np.interp(w, [0, .07, .27, .34, .60, .665, .74, 1], [1.5, 3.7, 3.8, 2.5, 2.4, 1.25, 1.1, 1.1])
        return R - hs + hs * textured(p, q, lev), lev


MODELS = {"v1": V1, "cascade": Cascade, "swirl": Swirl, "triface": TriFace}


# ------------------------------------------------------------------ mesh

def build(key, res=1.0, N=None):
    """Return verts (n,3), tris (m,3), per-vertex zone level."""
    m = MODELS[key]()
    if N:
        m.N = N
    nt = int(m.nt * res)
    dz = 0.125 / res
    L, rim = m.L, m.rim
    th = np.arange(nt) / nt * 2 * PI
    zs = np.linspace(0, L, int(round(L / dz)) + 1)
    TH, Z = np.meshgrid(th, zs)
    R, lev = m.side(TH, Z)
    lev = np.zeros(R.shape, int) if lev is None else lev
    # rims: the texture is trimmed by a rounded shoulder at each end, 45 deg or steeper at the bed
    if key != "v1":
        if m.rim_r is None:
            sec = m.section(); g = np.interp(np.mod(TH, 2 * PI), sec[0], sec[1]); sb, st = g - 2.4, g - 1.7
        else:
            sb, st = m.rim_r
        e = L - Z
        # bottom: 0.6 mm chamfer at the bed, then spikes grow out of the rim at 42 deg
        lim = np.where(Z < rim, sb - .6 + np.minimum(Z, .6), sb + (Z - rim) * .9)
        R = np.where(Z < rim, lim, np.minimum(R, lim))
        # top: 45 deg lead-in under the rim, rounded shoulder, spikes trimmed above
        k = np.clip(e / rim, 0, 1)
        lim = np.where(e < rim, st - 1.5 * (1 - np.sqrt(1 - (1 - k) ** 2)), st + (e - rim) * 1.2)
        R = np.where(e < rim, lim, np.minimum(np.maximum(R, st - (e - rim)), lim))
    rows = [np.stack([R * np.cos(TH), R * np.sin(TH), Z], -1)]
    rb, rt = R[0], R[-1]

    def cap(r_edge, z_edge, prof, flip):
        out = []
        for r, z in prof:
            rr = np.minimum(r, r_edge - 0.2)
            out.append(np.stack([rr * np.cos(th), rr * np.sin(th), np.full(nt, z)], -1))
        return out

    # thumb dish on top (spherical), 45 degree finger cone underneath
    dish_r, dish_d = 10.5, 2.6
    top = [(dish_r + 1.2, L)] + [(dish_r * np.cos(a), L - dish_d * np.sin(a) ** 1.0) for a in np.linspace(0, PI / 2, 26)[1:-1]]
    cone_r, cone_d = 7.0, 6.5
    bot = [(cone_r + .6, 0.0)] + [(cone_r * (1 - t), cone_d * t) for t in np.linspace(0, .96, 24)]
    if key == "v1":
        bot = [(r, 0.0) for r in np.linspace(12, .6, 6)]; cone_d = 0
    T = np.stack(cap(rt, L, top, False)); B = np.stack(cap(rb, 0, bot, True))
    grid = np.concatenate([B[::-1], rows[0], T])
    lv = np.concatenate([np.full((len(B), nt), 9), lev, np.full((len(T), nt), 9)])
    nr = len(grid)
    V = np.concatenate([grid.reshape(-1, 3), [[0, 0, cone_d], [0, 0, L - dish_d]]])
    i = np.arange(nr - 1)[:, None] * nt + np.arange(nt)[None]
    j = np.arange(nr - 1)[:, None] * nt + (np.arange(nt)[None] + 1) % nt
    a, b, c, d = i, j, j + nt, i + nt
    # pick each quad's diagonal along the crease: the one that keeps the ridge (convex) or valley
    rad = np.hypot(V[:, 0], V[:, 1])
    midr = np.zeros(a.shape)
    zf = V[:, 2]
    k0, k1 = len(B), len(B) + len(zs) - 1
    THm, Zm = np.meshgrid(th + PI / nt, (zs[1:] + zs[:-1]) / 2)
    midr[k0:k1] = m.side(THm, Zm)[0]
    ac, bd = np.abs(rad[a] + rad[c] - 2 * midr), np.abs(rad[b] + rad[d] - 2 * midr)
    use = ac <= bd
    t1 = np.where(use[..., None], np.stack([a, b, c], -1), np.stack([a, b, d], -1)).reshape(-1, 3)
    t2 = np.where(use[..., None], np.stack([a, c, d], -1), np.stack([b, c, d], -1)).reshape(-1, 3)
    first, last = np.arange(nt), (nr - 1) * nt + np.arange(nt)
    pb, pt = len(V) - 2, len(V) - 1
    fb = np.stack([np.full(nt, pb), np.roll(first, -1), first], -1)
    ft = np.stack([np.full(nt, pt), last, np.roll(last, -1)], -1)
    F = np.concatenate([t1, t2, fb, ft])
    return V, F, np.concatenate([lv.reshape(-1), [9, 9]])


def save_stl(path, V, F):
    t = V[F].astype("<f4")
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    d = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    d["n"], d["v"] = n, t
    with open(path, "wb") as f:
        f.write(b"SpikeRoll V2 concept".ljust(80)); f.write(np.uint32(len(F)).tobytes()); f.write(d.tobytes())


def spike_table(key="cascade"):
    """Nearest tip-to-tip distance, tip radius and density per zone (Cascade), from the lattice."""
    m = MODELS[key](); out = []
    for k, f in ((0, .17), (1, .52), (2, .85)):
        z = f * m.L; r = float(m.envelope(z)); s = 2 ** k
        a = PI * r / (m.N * s)
        b = 1 / ((m.vmap(z + .05) - m.vmap(z - .05)) / .1 * m.cells) / s
        h, (n, e) = float(m.height(z)), STYLE[k]
        side = a * b / np.hypot(a, b); C = np.sqrt(1 + e * e) - e
        out.append(dict(zone=("deep", "soft", "micro")[k], columns=m.N * s, height=round(h, 2),
                        tip_spacing=round(float(np.hypot(a, b)), 1), tip_radius=round(float(side ** 2 * e * C / h), 2),
                        tips_per_cm2=round(float(100 / (2 * a * b)), 1), base_width=round(float(2 * side), 1)))
    return out
