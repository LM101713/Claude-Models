"""Small modelling kit for the front set (front3.py): castings on a grid, exact machined cuts, print files.

A cast part is written as "how far is this point from the metal" on a grid (y, z = front view, x = towards the
front). Shapes added that way melt into each other with a fillet, exactly like a sand casting. Machined features
(screw seats, bores, flat faces) are cut afterwards with exact cylinders, so they stay crisp and to size.
Only numpy, shapely and manifold3d: no Blender needed.
"""
import math
import os
import sys

import numpy as np
import shapely
import trimesh
from manifold3d import CrossSection, FillRule, Manifold, Mesh64
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402  (puts tools/ and the repo folder on the path; engine #1's numbers, read only)
from skin.params import P  # noqa: E402

LOOKS = os.path.join(S.V2, "looks")
ASM, PRINT, REG = (os.path.join(LOOKS, d) for d in ("asm", "print", "reg"))
SEG = 96                                 # round machined features


# ---------------------------------------------------------------------------
# flat outlines (shapely), always (y, z)
# ---------------------------------------------------------------------------
def disc(y, z, r):
    return Point(y, z).buffer(r, quad_segs=32)


def hull(*g):
    return unary_union(g).convex_hull


def soft(g, r):
    """Round every corner of an outline, inside and outside corners alike."""
    return g.buffer(r, quad_segs=16).buffer(-2 * r, quad_segs=16).buffer(r, quad_segs=16)


def polar(c, r, deg):
    a = math.radians(deg)
    return c[0] + r * math.cos(a), c[1] + r * math.sin(a)


# ---------------------------------------------------------------------------
# castings
# ---------------------------------------------------------------------------
def smin(a, b, k):
    """Join two bodies with a fillet of about k / 2."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


class Cast:
    """A body on a grid. Negative = metal."""

    def __init__(self, x, y, z, h):
        self.h = h
        self.x = np.arange(x[0], x[1] + h, h, dtype=np.float32)
        self.y = np.arange(y[0], y[1] + h, h, dtype=np.float32)
        self.z = np.arange(z[0], z[1] + h, h, dtype=np.float32)
        self.Y, self.Z = np.meshgrid(self.y, self.z, indexing="ij")
        self.X = self.x[:, None, None]
        self.F = np.full((len(self.x), len(self.y), len(self.z)), 50.0, np.float32)

    def flat(self, g):
        """Signed distance to a flat outline, for every grid column."""
        d = shapely.distance(g.boundary, shapely.points(self.Y.ravel(), self.Z.ravel()))
        inside = shapely.contains_xy(g, self.Y.ravel(), self.Z.ravel())
        return np.where(inside, -d, d).reshape(self.Y.shape).astype(np.float32)

    def block(self, d2, top, r=1.5, draft=0.05, x0=None):
        """Outline pulled up to x = top (a number or one per column): edge radius r, draft like a real pattern.
        The outline is true to size at x0 (default: at the back)."""
        x0 = self.x[0] if x0 is None else x0
        a = d2 + draft * (self.X - x0) + r
        b = self.X - top + r
        return np.minimum(np.maximum(a, b), 0.0) + np.hypot(np.maximum(a, 0.0), np.maximum(b, 0.0)) - r

    def add(self, d, k=3.0):
        self.F = smin(self.F, d, k)

    def cut(self, d, k=1.5):
        self.F = smax(self.F, -d, k)

    def post(self, y, z, r, top, edge=1.0, k=3.0, draft=0.03):
        self.add(self.block(np.hypot(self.Y - y, self.Z - z) - r, top, edge, draft), k)

    def rib(self, p, q, w, top, k=3.0, r=0.9, draft=0.12):
        """Web from p to q; top may be (x at p, x at q): it falls off along the rib."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        v = q - p
        t = np.clip(((self.Y - p[0]) * v[0] + (self.Z - p[1]) * v[1]) / (v @ v), 0, 1)
        d2 = np.hypot(self.Y - p[0] - t * v[0], self.Z - p[1] - t * v[1]) - w / 2
        tp = top if np.isscalar(top) else top[0] + t * (top[1] - top[0])
        self.add(self.block(d2, tp, r, draft, tp), k)           # w is the width at the crest

    def stub(self, p, n, r, ln, k=4.0, r1=None):
        """Round stub (or cone) from point p along n (x, y, z)."""
        n = np.asarray(n, float) / np.linalg.norm(n)
        ax = (self.X - p[0]) * n[0] + (self.Y - p[1]) * n[1] + (self.Z - p[2]) * n[2]
        rr = np.sqrt(np.maximum((self.X - p[0]) ** 2 + (self.Y - p[1]) ** 2 + (self.Z - p[2]) ** 2 - ax ** 2, 0.0))
        rad = r if r1 is None else r + (r1 - r) * np.clip(ax / ln, 0, 1)
        e = 0.8
        a, b = rr - rad + e, np.maximum(ax - ln, -ax) + e
        self.add(np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - e, k)

    def no_undercut(self):
        """Fill everything below the topmost metal of a column: prints back face down without outside supports."""
        self.F = np.minimum.accumulate(self.F[::-1], axis=0)[::-1]

    def solid(self, tol=0.012):
        for a in range(3):                      # close the body at the edge of the grid (the back is cut flat later)
            for i in (0, -1):
                self.F[tuple(i if b == a else slice(None) for b in range(3))] = self.h
        return tidy(tetra(self.F, self.x, self.y, self.z), tol)


def tetra(F, x, y, z):
    """Surface of a grid body, always a closed solid (every cube is split into the same 6 tetrahedra)."""
    F = np.where(np.abs(F) < 2e-3, np.float32(2e-3), F)
    nx, ny, nz = F.shape
    In = F < 0
    c = [In[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    n = sum(a.astype(np.uint8) for a in c)
    I, J, K = np.nonzero((n > 0) & (n < 8))
    base = (I.astype(np.int64) * ny + J) * nz + K
    step = np.array([ny * nz, nz, 1], np.int64)
    f, tris = F.ravel(), []
    for p in ((0, 1, 2), (1, 2, 0), (2, 0, 1), (0, 2, 1), (2, 1, 0), (1, 0, 2)):
        v = [base, base + step[p[0]], base + step[p[0]] + step[p[1]], base + step.sum()]
        if p in ((0, 2, 1), (2, 1, 0), (1, 0, 2)):
            v[2], v[3] = v[3], v[2]                 # keep every tetrahedron right-handed
        V = np.stack(v, 1)
        m = (f[V] < 0) @ np.array([1, 2, 4, 8])
        for code in range(1, 15):
            W = V[m == code]
            if not len(W):
                continue
            ins = [i for i in range(4) if code >> i & 1]
            out = [i for i in range(4) if not code >> i & 1]

            def even(o):
                s = sum(1 for a in range(4) for b in range(a + 1, 4) if o[a] > o[b])
                return s % 2 == 0
            e = lambda a, b: np.stack([W[:, a], W[:, b]], 1)  # noqa: E731
            if len(ins) in (1, 3):
                a, r = (ins[0], out) if len(ins) == 1 else (out[0], ins)
                o = [a] + r
                if not even(o):
                    o[2], o[3] = o[3], o[2]
                t = [e(o[0], o[1]), e(o[0], o[2]), e(o[0], o[3])]
                tris.append(np.stack(t if len(ins) == 1 else t[::-1], 1))
            else:
                o = ins + out
                if not even(o):
                    o[2], o[3] = o[3], o[2]
                q = [e(o[0], o[2]), e(o[0], o[3]), e(o[1], o[3]), e(o[1], o[2])]
                tris += [np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]
    T = np.concatenate(tris)                          # (n, 3 corners, 2 grid points)
    lo, hi = T.min(2), T.max(2)
    key, inv = np.unique(lo * F.size + hi, return_inverse=True)
    lo, hi = key // F.size, key % F.size
    t = (f[lo] / (f[lo] - f[hi]))[:, None]

    def pos(i):
        return np.stack([x[i // (ny * nz)], y[(i // nz) % ny], z[i % nz]], 1).astype(np.float64)
    return pos(lo) * (1 - t) + pos(hi) * t, inv.reshape(-1, 3)


def tidy(vf, tol):
    m = Manifold(Mesh64(vert_properties=np.ascontiguousarray(vf[0]), tri_verts=np.ascontiguousarray(vf[1].astype(np.uint64))))
    if "noerror" not in str(m.status()).replace(" ", "").lower():
        raise ValueError(f"casting is not closed: {m.status()}")
    return m.simplify(tol)


# ---------------------------------------------------------------------------
# exact solids (manifold3d), axis along X unless said otherwise
# ---------------------------------------------------------------------------
_ZX = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)      # local (u, v, w) -> x = w, y = u, z = v


def rod(r, x0, x1, y=0.0, z=0.0, r2=None, seg=SEG):
    return Manifold.cylinder(x1 - x0, r, r if r2 is None else r2, seg).transform(_ZX).translate((x0, y, z))


def rod_dir(r, p, n, ln, seg=SEG, r2=None):
    """Cylinder from point p along direction n."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    a = np.cross(n, (0, 0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0, 0))
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    M = np.stack([a, b, n, np.asarray(p, float)], 1)
    return Manifold.cylinder(ln, r, r if r2 is None else r2, seg).transform(M)


def slab(g, x0, x1):
    """Flat outline (with holes) pulled along X."""
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    rings = []
    for p in polys:
        p = shapely.geometry.polygon.orient(p)
        rings += [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(i.coords)[:-1] for i in p.interiors]
    return Manifold.extrude(CrossSection(rings, FillRule.NonZero), x1 - x0).transform(_ZX).translate((x0, 0, 0))


def turned(profile, y=0.0, z=0.0, seg=180):
    """Lathe part: profile [(x, r), ...] going round the outline of the half section."""
    pts = np.array([(r, x) for x, r in profile], float)
    if Polygon(pts).exterior.is_ccw is False:
        pts = pts[::-1]
    return Manifold.revolve(CrossSection([pts], FillRule.NonZero), seg).transform(_ZX).translate((0, y, z))


def hexbar(af, x0, x1, y=0.0, z=0.0, turn=0.0, corner=0.0):
    """Hexagon along X; corner > 0 cuts the corners round like a real nut (chamfer height at the front)."""
    r = af / math.sqrt(3)
    h = slab(Polygon([(y + r * math.cos(math.radians(60 * i + turn)), z + r * math.sin(math.radians(60 * i + turn))) for i in range(6)]), x0, x1)
    if corner:
        h = h ^ turned([(x0 - 1, 0), (x0 - 1, r + 1), (x1 - corner, r + 0.05), (x1, af / 2 - 0.1), (x1, 0)], y, z)
    return h


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def around(s, n, y, z, start=0.0):
    """n copies turned about the X axis through (y, z)."""
    return union([s.translate((0, -y, -z)).rotate((start + 360.0 * i / n, 0, 0)).translate((0, y, z)) for i in range(n)])


def union(parts):
    return Manifold.batch_boolean(list(parts), OP.Add)


from manifold3d import OpType as OP  # noqa: E402


def crush_bore(fit, x0, x1, y, z, entry):
    """Pocket with crush ribs, the project's own numbers (fits.py): returns (cut this, then add these ribs)."""
    c, lead = P.crush[fit], P.CRUSH_LEAD
    r = c["bore"] / 2
    cut = [rod(r, x0, x1, y, z, seg=128)]
    if entry == "lo":
        cut.append(rod(r + lead, x0 - 0.02, x0 + lead, y, z, r2=r, seg=128))
        a, b = x0 + lead + 0.05, x1 + 0.3
    else:
        cut.append(rod(r, x1 - lead, x1 + 0.02, y, z, r2=r + lead, seg=128))
        a, b = x0 - 0.3, x1 - lead - 0.05
    ribs = [rod(c["rib_r"], a, b, *polar((y, z), c["rib_centre_r"], 360.0 * i / c["n_ribs"]), seg=24) for i in range(c["n_ribs"])]
    return union(cut), union(ribs)


# ---------------------------------------------------------------------------
# bought hardware (threads are not drawn: the shank is the size of the thread's core)
# ---------------------------------------------------------------------------
def cap_screw(d, ln, x_seat, y, z, turn=0.0):
    """Socket head cap screw, head on the front side of x_seat."""
    dk, k, s, core = {2.5: (4.5, 2.5, 2.0, 2.0), 3: (5.5, 3.0, 2.5, 2.4), 6: (10.0, 6.0, 5.0, 5.9)}[d]
    c = 0.09 * dk / 2 + 0.08
    head = turned([(x_seat, 0), (x_seat, dk / 2 - 0.1), (x_seat + 0.15, dk / 2), (x_seat + k - c, dk / 2), (x_seat + k, dk / 2 - c), (x_seat + k, 0)], y, z, 64)
    head -= hexbar(s, x_seat + k * 0.45, x_seat + k + 1, y, z, turn)
    head -= rod(s * 0.62, x_seat + k - 0.35, x_seat + k + 0.01, y, z, r2=s * 0.68, seg=48)
    return head + rod(core / 2, x_seat - ln, x_seat + 0.2, y, z, seg=32)


# ---------------------------------------------------------------------------
# files
# ---------------------------------------------------------------------------
def to_trimesh(m):
    me = m.to_mesh64()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts).astype(np.int64), process=False)


def clean(m, tol=1e-3):
    """STL is 32 bit: round first, then merge what falls together, so slicers never see an open edge."""
    me = m.simplify(tol).to_mesh64()
    v = np.asarray(me.vert_properties)[:, :3].astype(np.float32).astype(np.float64)
    w = Mesh64(vert_properties=np.ascontiguousarray(v), tri_verts=np.ascontiguousarray(np.asarray(me.tri_verts).astype(np.uint64)))
    w.merge()
    out = Manifold(w)
    if "noerror" not in str(out.status()).replace(" ", "").lower():
        raise ValueError(f"not a clean solid: {out.status()}")
    return out


def pieces(m):
    return sorted((p for p in m.decompose()), key=lambda p: -p.volume())


def save(m, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    to_trimesh(m).export(path)


def lay_down(m, face="back"):
    """Print position. back: the engine's rear side on the bed; front: the front side on the bed."""
    m = m.rotate((0, -90, 0)) if face == "back" else m.rotate((0, 90, 0))      # +X goes up / down
    b = m.bounding_box()
    return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


# ---------------------------------------------------------------------------
# belt path
# ---------------------------------------------------------------------------
def belt_run(p, q):
    """Straight run of belt from pulley p to pulley q; pulley = (y, z, r, turn): turn +1 clockwise seen from the front, -1 the other way."""
    (y1, z1, r1, s1), (y2, z2, r2, s2) = p, q
    dy, dz = y2 - y1, z2 - z1
    a = math.atan2(dz, dy) - math.asin((s1 * r1 - s2 * r2) / math.hypot(dy, dz))
    u = (math.cos(a), math.sin(a))
    n = (-u[1], u[0])
    return (y1 + s1 * r1 * n[0], z1 + s1 * r1 * n[1]), (y2 + s2 * r2 * n[0], z2 + s2 * r2 * n[1]), u


def belt_path(pulleys, seg=48):
    """(length, wrap per pulley in degrees, points, pull direction per pulley in units of the belt tension)."""
    N = len(pulleys)
    run = [belt_run(pulleys[i], pulleys[(i + 1) % N]) for i in range(N)]
    ln, wraps, pts, pull = 0.0, [], [], []
    for i, (y, z, r, s) in enumerate(pulleys):
        a, b = run[i - 1], run[i]
        w = ((math.atan2(a[2][1], a[2][0]) - math.atan2(b[2][1], b[2][0])) * s) % (2 * math.pi)
        ln += w * r + math.dist(b[0], b[1])
        a0 = math.atan2(a[1][1] - z, a[1][0] - y)
        pts += [(y + r * math.cos(a0 - s * w * k / seg), z + r * math.sin(a0 - s * w * k / seg)) for k in range(seg + 1)]
        wraps.append(math.degrees(w))
        pull.append((b[2][0] - a[2][0], b[2][1] - a[2][1]))
    return ln, wraps, pts, pull


__all__ = [n for n in dir() if not n.startswith("__")]
