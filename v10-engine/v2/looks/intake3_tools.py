"""Shape helpers for intake3.py.

Cast parts are drawn as a distance field on a grid (a number per point: how far to the skin, minus = inside).
Joining two fields with r_union() gives a real, round casting fillet everywhere, which edge bevels cannot do where
eight curved runners meet a box. Machined faces, holes and screws are then cut exactly with manifold3d.
Lengths in mm. Bank frame = (x, y', z') as in tools/skin/parts/heads.py: y' = out of the head's valley face,
z' = along the bores.
"""
import math

import numpy as np
import trimesh
import vtk
from manifold3d import CrossSection, JoinType, Manifold, Mesh
from vtk.util import numpy_support as VN

SEG = 96
R2 = math.sqrt(0.5)


# ---------------------------------------------------------------------------
# distance fields
# ---------------------------------------------------------------------------
class Grid:
    """Points of a box, step h. x, y, z broadcast against each other."""

    def __init__(self, lo, hi, h):
        self.h, self.lo = h, np.asarray(lo, float) + 0.0137        # odd start: no face lies exactly on grid points
        self.n = np.ceil((np.asarray(hi, float) - self.lo) / h).astype(int) + 1
        ax = [(self.lo[i] + h * np.arange(self.n[i])).astype(np.float32) for i in range(3)]
        self.x, self.y, self.z = ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :]

    def solid(self, F, tol=0.008):
        """Skin of the field (F = 0) as a closed solid. tol: flat areas are thinned out to big triangles."""
        F = np.array(np.broadcast_to(F, tuple(self.n)), dtype=np.float32)
        for a in range(3):                                          # always closed at the border of the box
            ix = [slice(None)] * 3
            for k in (0, -1):
                ix[a] = k
                F[tuple(ix)] = np.maximum(F[tuple(ix)], self.h)
        img = vtk.vtkImageData()
        img.SetDimensions(*[int(v) for v in self.n])
        img.SetSpacing(self.h, self.h, self.h)
        img.SetOrigin(*self.lo)
        img.GetPointData().SetScalars(VN.numpy_to_vtk(F.ravel(order="F"), deep=True))
        fe = vtk.vtkFlyingEdges3D()
        fe.SetInputData(img)
        fe.SetValue(0, 0.0)
        fe.ComputeNormalsOff()
        fe.ComputeGradientsOff()
        fe.ComputeScalarsOff()
        fe.Update()
        pd = fe.GetOutput()
        v = VN.vtk_to_numpy(pd.GetPoints().GetData()).astype(np.float32)
        t = VN.vtk_to_numpy(pd.GetPolys().GetConnectivityArray()).reshape(-1, 3).astype(np.uint32)
        m = Manifold(Mesh(v, t))
        if m.volume() < 0:
            m = Manifold(Mesh(v, t[:, ::-1]))
        assert "noerror" in str(m.status()).replace(" ", "").lower(), m.status()
        return m.simplify(tol)


def r_union(a, b, r):
    """Join with a round fillet of radius r."""
    u, v = np.maximum(r - a, 0), np.maximum(r - b, 0)
    return np.maximum(r, np.minimum(a, b)) - np.sqrt(u * u + v * v)


def r_inter(a, b, r):
    """Common part with the edge rounded to radius r."""
    u, v = np.maximum(r + a, 0), np.maximum(r + b, 0)
    return np.minimum(-r, np.maximum(a, b)) + np.sqrt(u * u + v * v)


def rrect(px, py, hx, hy, r):
    """Rounded rectangle, half sizes hx, hy, centred on 0."""
    qx, qy = np.abs(px) - (hx - r), np.abs(py) - (hy - r)
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r


def disc(px, py, r):
    return np.sqrt(px * px + py * py) - r


def nearest(x, xs):
    """Signed distance to the nearest of several x positions."""
    d = [x - v for v in xs]
    out = d[0]
    for k in d[1:]:
        out = np.where(np.abs(k) < np.abs(out), k, out)
    return out


# ---------------------------------------------------------------------------
# exact solids
# ---------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, r2=None, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r if r2 is None else r2, seg).translate((x, y, z0))


def turned(pts, seg=SEG):
    """Lathe part: (radius, z) points of the half section, axis = Z."""
    return Manifold.revolve(CrossSection([np.asarray(pts, float)]), seg)


def rrect_cs(w, h, r, n=48):
    return CrossSection.square((w - 2 * r, h - 2 * r), True).offset(r, JoinType.Round, 2.0, n)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def hexagon(af, z0, z1, turn=0.0):
    return Manifold.cylinder(z1 - z0, af / math.sqrt(3), -1, 6).rotate((0, 0, turn)).translate((0, 0, z0))


def plate(w, h, r, z0, z1, c=0.6, bottom=0.0):
    """Rounded plate with a chamfered top (and bottom) edge."""
    a = [slab(rrect_cs(w, h, r), z0 + bottom, z1 - c), slab(rrect_cs(w - 2 * c, h - 2 * c, max(0.3, r - c)), z0 + bottom, z1)]
    if bottom:
        a.append(slab(rrect_cs(w - 2 * bottom, h - 2 * bottom, max(0.3, r - bottom)), z0, z1 - c))
    return Manifold.batch_hull(a)


def screw(d=3.0, l=8.0, head_d=5.5, head_h=3.0, key=2.5):
    """Socket head cap screw: under the head = z 0, head up."""
    h = turned([(0, 0), (head_d / 2, 0), (head_d / 2, head_h - 0.35), (head_d / 2 - 0.35, head_h), (0, head_h)], 40)
    h -= hexagon(key, head_h - 0.55 * head_h, head_h + 1)
    return h + turned([(0, 0.01), (0, -l), (d / 2 - 0.3, -l), (d / 2 - 0.02, -l + 0.4), (d / 2 - 0.02, 0.01)], 32)


def tube(pts, r, seg=28, braid=False):
    """Round bar along a smooth line of points (hoses). braid: the weave of a real sleeve, for the pictures."""
    seg = 64 if braid else seg
    P = np.asarray(pts, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    up = np.array([1.0, 0.0, 0.0]) if abs(T[0][0]) < 0.8 else np.array([0.0, 0.0, 1.0])
    V, F = [], []
    e1 = np.cross(T[0], up)
    S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for p, t, s in zip(P, T, S):
        e1 = e1 - t * np.dot(e1, t)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(t, e1)
        a = 2 * np.pi * np.arange(seg) / seg
        w = np.maximum(np.cos(8 * a + 8 / r * s), np.cos(8 * a - 8 / r * s)) if braid else 0 * a + 1
        q = r - 0.16 * (1 - w)
        V.append(p + (q * np.cos(a))[:, None] * e1 + (q * np.sin(a))[:, None] * e2)
    n = len(P)
    V = np.vstack(V + [P[:1], P[-1:]])
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            F += [(a, b, b + seg), (a, b + seg, a + seg)]
    for j in range(seg):
        k = (j + 1) % seg
        F += [(n * seg, k, j), (n * seg + 1, (n - 1) * seg + j, (n - 1) * seg + k)]
    m = Manifold(Mesh(V.astype(np.float32), np.asarray(F, np.uint32)))
    return m if m.volume() > 0 else Manifold(Mesh(V.astype(np.float32), np.asarray(F, np.uint32)[:, ::-1]))


def spline(knots, n=60):
    """Smooth line through points."""
    from scipy.interpolate import CubicSpline
    K = np.asarray(knots, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]
    return CubicSpline(s, K)(np.linspace(0, s[-1], n))


# ---------------------------------------------------------------------------
# places
# ---------------------------------------------------------------------------
def frame(origin, ex, ey, ez):
    """3 x 4 matrix: local axes -> engine directions."""
    return np.column_stack([ex, ey, ez, origin]).astype(float)


def on_bank(m, side):
    """Bank frame (x, y', z') -> engine. Bank A = -Y side; bank B is the mirror picture (x given in engine x already)."""
    s = -1.0 if side == "A" else 1.0
    return m.transform(np.array([[1, 0, 0, 0], [0, -s * R2, s * R2, 0], [0, R2, R2, 0]], float))


def join(parts):
    from manifold3d import OpType
    return Manifold.batch_boolean(list(parts), OpType.Add)


def save(m, path):
    """One closed STL. Slivers thinner than the file's rounding are what opens a mesh, so it is cleaned a little more until the
    file, read the way a slicer reads it, is closed."""
    for tol in (0.002, 0.004, 0.008, 0.015):
        out = m.simplify(tol).to_mesh64()
        mm = Mesh(np.asarray(out.vert_properties)[:, :3].astype(np.float32), np.asarray(out.tri_verts).astype(np.uint32))
        mm.merge()
        again = Manifold(mm)
        if "noerror" not in str(again.status()).replace(" ", "").lower():
            continue
        o = again.simplify(tol).to_mesh()
        t = trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts), process=True)
        if t.is_watertight:
            t.export(path)
            return again
    raise ValueError(f"{path}: no closed mesh")
