"""Solid modelling tools for body3.py. Everything is a manifold3d solid ("M"): booleans are exact and always give a
closed solid, and a whole rebuild takes a minute or two instead of an hour.

    lofts        loft(), rrect(), prism()      smooth machined or pressed shapes with true radii
    castings     Field + cast()                a distance field turned into a mesh: every corner where two shapes meet
                                               gets a fillet, as in a real sand casting
    hardware     screw(), washer(), nut()      real M3 parts, for pictures and checks
    in and out   load(), from_blender(), save()

Lengths in mm. Threads are drawn at their core size (2.6 mm), so a screw in its 2.65 pilot hole does not count as a hit.
"""
import math
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, FillRule, Manifold, Mesh, triangulate

SEG = 64            # segments of a full circle (screws less, big rounds more)


# ---------------------------------------------------------------------------
# outlines: N x 2 arrays, counter-clockwise
# ---------------------------------------------------------------------------
def rrect(x0, x1, y0, y1, r, n=12, hold=0.35):
    """Rounded rectangle. `hold` puts one more point just beside every corner arc: without it the smooth shading of the
    corner bleeds into the flat sides and big flat faces look wavy."""
    r = max(0.05, min(r, (x1 - x0) / 2 - 0.05, (y1 - y0) / 2 - 0.05))
    h = min(hold, 0.2 * r + 0.05)
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        a = np.radians(a0 + np.linspace(0, 90, n + 1))
        p = np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]
        t0, t1 = np.array([math.sin(a[0]), -math.cos(a[0])]), np.array([-math.sin(a[-1]), math.cos(a[-1])])
        out += [p[:1] + t0 * h, p, p[-1:] + t1 * h]
    return np.vstack(out)


def circle(r, x=0.0, y=0.0, n=SEG):
    a = 2 * np.pi * np.arange(n) / n
    return np.c_[x + r * np.cos(a), y + r * np.sin(a)]


def clean(p, dmin=0.02):
    """Drop points closer than dmin to the one before (shapely leaves them at joints)."""
    p = np.asarray(p, float)
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    keep = [0]
    for i in range(1, len(p)):
        if np.hypot(*(p[i] - p[keep[-1]])) > dmin:
            keep.append(i)
    if len(keep) > 1 and np.hypot(*(p[keep[-1]] - p[0])) < dmin:
        keep.pop()
    p = p[keep]
    x, y = p.T
    return p if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else p[::-1]


def inset(p, d):
    """The same outline moved inwards by d (outwards if negative), point for point, so the two can be lofted."""
    a, b = np.roll(p, 1, 0), np.roll(p, -1, 0)
    u, v = p - a, b - p
    u, v = u / np.linalg.norm(u, axis=1)[:, None], v / np.linalg.norm(v, axis=1)[:, None]
    n1, n2 = np.c_[-u[:, 1], u[:, 0]], np.c_[-v[:, 1], v[:, 0]]
    k = d / np.maximum(0.35, 1.0 + (n1 * n2).sum(1))
    return p + k[:, None] * (n1 + n2)


def resample(p, step):
    """Split long sides, so a big flat face has points close to its edges (clean shading) and lofts stay even."""
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        n = max(1, int(np.hypot(*(b - a)) / step))
        out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out)


# ---------------------------------------------------------------------------
# solids
# ---------------------------------------------------------------------------
def solid(v, f):
    m = Manifold(Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)))
    if "noerror" not in str(m.status()).replace(" ", "").lower():
        raise ValueError(f"not a closed solid: {m.status()}")
    return m if m.volume() > 0 else Manifold(Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)[:, ::-1]))


def loft(rings):
    """Closed solid through a stack of outlines [(outline N x 2, z), ...] from the bottom up."""
    n = len(rings[0][0])
    v = np.vstack([np.c_[p, np.full(n, float(z))] for p, z in rings])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    f = []
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        f += [np.c_[a + i, a + j, b + j], np.c_[a + i, b + j, b + i]]
    lo = np.asarray(triangulate([np.asarray(rings[0][0], float)]))[:, ::-1]
    hi = np.asarray(triangulate([np.asarray(rings[-1][0], float)])) + (len(rings) - 1) * n
    return solid(v, np.vstack(f + [lo, hi]))


def edge(kind, size, n=5):
    """Profile of an edge as [(inset, height below the face), ...] from the side wall to the face."""
    if not size:
        return [(0.0, 0.0)]
    if kind == "chamfer":
        return [(0.0, size), (size, 0.0)]
    a = np.radians(np.linspace(0, 90, n + 1))
    return [(size * (1 - math.cos(t)), size * (1 - math.sin(t))) for t in a]


def prism(p, z0, z1, top=("round", 0.0), bottom=("round", 0.0), n=5):
    """Outline p from z0 to z1, its top and bottom edges rounded or chamfered."""
    p = np.asarray(p, float)
    lo = [(inset(p, i) if i else p, z0 + h) for i, h in reversed(edge(*bottom, n))]
    hi = [(inset(p, i) if i else p, z1 - h) for i, h in edge(*top, n)]
    return loft(lo + hi)


def slab(shape, z0, z1):
    """Shapely polygon (holes and all) between two heights, square edges."""
    polys = []
    for g in getattr(shape, "geoms", [shape]):
        polys += [np.array(g.exterior.coords)[:-1]] + [np.array(r.coords)[:-1] for r in g.interiors]
    return CrossSection(polys, FillRule.EvenOdd).extrude(z1 - z0).translate((0, 0, z0))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, r2=None, n=SEG):
    return Manifold.cylinder(z1 - z0, r, r if r2 is None else r2, n).translate((x, y, z0))


def turned(profile, n=SEG):
    """Solid of revolution about Z; profile [(r, z), ...] counter-clockwise (up the outside, back down the inside)."""
    return Manifold.revolve(CrossSection([np.array(profile, float)], FillRule.NonZero), n)


def along(m, axis):
    """Turn a part built along +Z so that it points along +x, -x, +y or -y."""
    return {"+x": m.rotate((0, 90, 0)), "-x": m.rotate((0, -90, 0)), "+y": m.rotate((-90, 0, 0)), "-y": m.rotate((90, 0, 0)),
            "-z": m.rotate((180, 0, 0)), "+z": m}[axis]


def frame(m, o, ez, ex=(1.0, 0.0, 0.0)):
    """Move a part built round the origin along +Z to the point o with its axis along ez."""
    ez = np.asarray(ez, float) / np.linalg.norm(ez)
    ex = np.asarray(ex, float) - np.dot(ex, ez) * ez
    if np.linalg.norm(ex) < 1e-6:
        ex = np.cross(ez, (0.0, 1.0, 0.0))
    ex /= np.linalg.norm(ex)
    return m.transform(np.c_[ex, np.cross(ez, ex), ez, np.asarray(o, float)])


def union(parts):
    parts = [p for p in parts if p is not None and not p.is_empty()]
    return parts[0] if len(parts) == 1 else Manifold.batch_boolean(parts, _op("Add"))


def _op(name):
    from manifold3d import OpType
    return getattr(OpType, name)


# ---------------------------------------------------------------------------
# castings: signed distance fields (negative inside) on a grid, then marching cubes
# ---------------------------------------------------------------------------
class Field:
    """Grid of points; f.x, f.y, f.z broadcast against each other."""

    def __init__(self, x, y, z, h):
        # 0.137 of a cell off round numbers: no cut plane ever lies exactly on the grid (that gives slivers)
        ax = [np.arange(a - 0.137 * h, b + h, h, dtype=np.float64).astype(np.float32) for a, b in (x, y, z)]
        self.h, self.o, self.n = h, [a[0] for a in ax], [len(a) for a in ax]
        self.x, self.y, self.z = ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :]


def fmin(a, b, r=0.0):
    """Union; r = fillet radius where the two meet."""
    if not r:
        return np.minimum(a, b)
    return np.maximum(r, np.minimum(a, b)) - np.hypot(np.maximum(r - a, 0), np.maximum(r - b, 0))


def fmax(a, b, r=0.0):
    """Common part; r = radius on the edge."""
    if not r:
        return np.maximum(a, b)
    return np.minimum(-r, np.maximum(a, b)) + np.hypot(np.maximum(r + a, 0), np.maximum(r + b, 0))


def flat(f, poly):
    """Signed distance to a plan outline (shapely) over the grid's x, y."""
    from shapely import contains_xy, distance, points, prepare
    prepare(poly)
    X, Y = np.meshgrid(f.x[:, 0, 0], f.y[0, :, 0], indexing="ij")
    d = distance(poly.boundary, points(X, Y)).astype(np.float32)
    d[contains_xy(poly, X, Y)] *= -1
    return d[:, :, None]


def strip(f, a, b, w):
    """Distance in plan to a straight wall from a to b, half width w."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((f.x - a[0]) * dx + (f.y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(f.x - a[0] - t * dx, f.y - a[1] - t * dy) - w


def carry45(d, size):
    """For things on a wall that prints standing: grid z = height off the wall, grid y points DOWN in the print.
    Every overhang gets a 45 degree slope under it, so nothing needs supports."""
    d = np.array(d, np.float32)
    for _ in range(int(size)):
        np.minimum(d[:, 1:, :-1], d[:, :-1, 1:], out=d[:, 1:, :-1])
    return d


def cast(d, field, tol=0.012):
    """Mesh of d = 0, thinned out to `tol` mm. Closed at the edge of the grid (cut it off a little further in)."""
    import vtk
    from vtk.util import numpy_support as ns
    d = np.array(np.broadcast_to(d, field.n), np.float32)
    for k in range(3):
        for end in (0, -1):
            i = [slice(None)] * 3
            i[k] = end
            d[tuple(i)] = np.maximum(d[tuple(i)], field.h / 2)
    img = vtk.vtkImageData()
    img.SetDimensions(*field.n)
    img.SetSpacing(field.h, field.h, field.h)
    img.SetOrigin(*field.o)
    arr = ns.numpy_to_vtk(np.ascontiguousarray(d.transpose(2, 1, 0)).ravel(), deep=True)
    img.GetPointData().SetScalars(arr)
    mc = vtk.vtkFlyingEdges3D()
    mc.SetInputData(img)
    mc.SetValue(0, 0.0)
    mc.ComputeNormalsOff()
    mc.Update()
    out = mc.GetOutput()
    v = ns.vtk_to_numpy(out.GetPoints().GetData()).astype(float)
    f = ns.vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    return solid(v, f).simplify(tol)


# ---------------------------------------------------------------------------
# real hardware (origin on the bearing face, head towards +Z)
# ---------------------------------------------------------------------------
M3 = dict(core=2.6, head_d=5.5, head_h=3.0, key=2.5, washer=(7.0, 3.2, 0.5), nut=(5.5, 2.4))


def screw(length, n=40):
    """M3 socket head cap screw, stainless."""
    s = M3
    r, h, c = s["head_d"] / 2, s["head_h"], 0.28
    head = turned([(0, 0), (r - 0.12, 0), (r, 0.12), (r, h - c), (r - c, h), (0, h)], n)
    k = s["key"] / 2 / math.cos(math.pi / 6)
    head -= cyl(k, h - 1.6, h + 1, n=6) + cyl(k - 0.05, h - 0.25, h + 0.1, r2=k + 0.35, n=24)
    return head + turned([(0, -length), (s["core"] / 2 - 0.35, -length), (s["core"] / 2, -length + 0.35), (s["core"] / 2, 0.05), (0, 0.05)], 24)


def washer(od=None, t=None, n=40):
    """Seated on z = 0."""
    d, i, h = M3["washer"]
    d, h = od or d, t or h
    return turned([(i / 2, 0), (d / 2 - 0.1, 0), (d / 2, 0.1), (d / 2, h - 0.1), (d / 2 - 0.1, h), (i / 2, h)], n)


def nut(af=None, h=None):
    """Hexagon nut with the chamfer real ones have, thread drawn as a plain 3.2 hole."""
    a, t = M3["nut"]
    a, t = af or a, h or t
    e = a / 2 / math.cos(math.pi / 6)
    body = cyl(e, 0, t, n=6)
    body ^= turned([(0, 0), (a / 2 + 0.05, 0), (e + 0.02, (e - a / 2) * 0.6), (e + 0.02, t - (e - a / 2) * 0.6), (a / 2 + 0.05, t), (0, t)], 48)
    return body - cyl(1.6, -1, t + 1, n=32)


def stud(length):
    """The bare threaded end of an M3 screw: real 0.5 mm pitch as rings (nobody can tell in a picture)."""
    p = [(0, 0)]
    for i in range(int(length / 0.5) - 1):
        p += [(1.48, 0.5 * i + 0.1), (1.25, 0.5 * i + 0.35)]
    z = p[-1][1]
    return turned(p + [(1.1, max(z + 0.1, length)), (0, max(z + 0.1, length))], 32)


def braid(points, r, strands=14, pitch=30.0, relief=0.17, step=0.4, n=84):
    """Braided hose along a smooth curve through `points`: two sets of strands winding opposite ways."""
    from scipy.interpolate import CubicSpline
    p = np.asarray(points, float)
    t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(p, axis=0), axis=1)))]     # centripetal: no loops
    c = CubicSpline(t, p)(np.linspace(0, t[-1], 1200))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    m = max(8, int(s[-1] / step))
    c = np.c_[[np.interp(np.linspace(0, s[-1], m), s, c[:, k]) for k in range(3)]].T
    tan = np.gradient(c, axis=0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    e = np.cross(tan[0], (0.3, 0.5, 0.8))
    e /= np.linalg.norm(e)
    a = 2 * np.pi * np.arange(n) / n
    rings = []
    for i in range(m):
        e = e - e.dot(tan[i]) * tan[i]                                    # carried along without twist
        e /= np.linalg.norm(e)
        w = 2 * np.pi * i * step / pitch
        k = strands / 2
        rr = r - relief + relief * np.maximum(np.cos(k * (a + w)) * np.sign(np.cos(k * (a - w))), np.cos(k * (a - w)) * -np.sign(np.cos(k * (a + w))))
        rings.append(c[i] + rr[:, None] * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * np.cross(tan[i], e)))
    v = np.vstack(rings + [c[:1], c[-1:]])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    f = []
    for q in range(m - 1):
        f += [np.c_[q * n + i, q * n + j, (q + 1) * n + j], np.c_[q * n + i, (q + 1) * n + j, (q + 1) * n + i]]
    f += [np.c_[np.full(n, m * n), j, i], np.c_[np.full(n, m * n + 1), (m - 1) * n + i, (m - 1) * n + j]]
    return solid(v, np.vstack(f))


# ---------------------------------------------------------------------------
# in and out
# ---------------------------------------------------------------------------
def load(path):
    m = trimesh.load(path, force="mesh")
    m.merge_vertices()
    return solid(m.vertices, m.faces)


def from_blender(obj):
    """A Blender object from the project's own builders (tools/skin, v2/skin) as a solid."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    v = np.array([p.co[:] for p in bm.verts])
    f = np.array([[p.index for p in q.verts] for q in bm.faces])
    bm.free()
    return solid(v, f)


def tidy(m):
    """The solid as a trimesh that is still closed when every point is rounded to 32 bit, as STL does. Where two
    surfaces meet in a point (separate corners at one place) the corners are moved apart by half a thousandth of a mm."""
    q = m.simplify(2e-4).to_mesh()
    v, f = np.asarray(q.vert_properties)[:, :3].astype(np.float64), np.asarray(q.tri_verts)
    for k in range(12):
        t = trimesh.Trimesh(v.astype(np.float32), f, process=False)
        _, inv, cnt = np.unique(v.astype(np.float32), axis=0, return_inverse=True, return_counts=True)
        twin = cnt[inv.ravel()] > 1
        if not twin.any():
            break
        n = np.asarray(t.vertex_normals)
        rnd = np.random.default_rng(k).random((int(twin.sum()), 1))
        v[twin] -= n[twin] * (0.0004 + 0.0006 * rnd)
    r = t.copy()
    r.merge_vertices()
    if not (r.is_watertight and r.is_winding_consistent):
        raise ValueError("cannot be written as a closed STL")
    return t


def to_trimesh(m):
    q = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
    t.merge_vertices(digits_vertex=5)
    return t


def save(m, path):
    """Write an STL and read it back: closed? Returns (triangles, cm3)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tidy(m).export(path)
    r = trimesh.load(path)
    if not r.is_watertight:
        raise ValueError(f"{os.path.basename(path)}: open edges in the STL")
    return len(r.faces), r.volume / 1000.0


def lay(m, turn=None):
    """Turn a part for the printer and put it on z = 0, centred."""
    if turn is not None:
        m = turn(m)
    b = m.bounding_box()
    return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def bodies(m):
    return len(m.decompose())
