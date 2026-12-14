"""Geometry helpers on manifold3d: exact, watertight solids and 4x4 transforms."""

import math

import numpy as np
from manifold3d import CrossSection, Manifold, OpType

from .params import SEG

EMPTY = Manifold()


# ---------------------------------------------------------------- transforms (4x4, degrees)
def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = [x, y, z]
    return m


def Rx(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    m = np.eye(4)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    return m


def Ry(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def Rz(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    m = np.eye(4)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m


def Raxis(axis, a, about=(0, 0, 0)):
    k = np.asarray(axis, float)
    k = k / np.linalg.norm(k)
    th = math.radians(a)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
    m = np.eye(4)
    m[:3, :3] = R
    p = np.asarray(about, float)
    return T(*p) @ m @ T(*(-p))


MIRROR_Y = np.diag([1.0, -1.0, 1.0, 1.0])


def about(M, p):
    return T(*p) @ M @ T(*(-np.asarray(p, float)))


def P(M, p):
    """Transform a point."""
    v = M @ np.array([p[0], p[1], p[2], 1.0])
    return v[:3]


def V(M, v):
    """Transform a direction (rotation part only)."""
    return M[:3, :3] @ np.asarray(v, float)


def xf(m, M):
    return m.transform(np.asarray(M, float)[:3, :])


def frame(origin, x_axis, z_axis):
    """4x4 from a local frame (origin, x, z) to world; y = z cross x."""
    x = np.asarray(x_axis, float)
    x /= np.linalg.norm(x)
    z = np.asarray(z_axis, float)
    z = z - x * np.dot(x, z)
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, origin
    return m


def rot_to(d):
    """4x4 rotation taking +Z onto unit vector d."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    z = np.array([0.0, 0.0, 1.0])
    c = float(np.dot(z, d))
    if c > 1 - 1e-12:
        return np.eye(4)
    if c < -1 + 1e-12:
        return Rx(180)
    ax = np.cross(z, d)
    return Raxis(ax, math.degrees(math.acos(c)))


# ---------------------------------------------------------------- solids
def union(parts):
    parts = [p for p in parts if p is not None and not p.is_empty()]
    if not parts:
        return Manifold()
    if len(parts) == 1:
        return parts[0]
    return Manifold.batch_boolean(parts, OpType.Add)


def diff(a, cutters):
    cutters = [c for c in cutters if c is not None and not c.is_empty()]
    if not cutters:
        return a
    return a - union(cutters)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(p0, p1, r, seg=SEG, r1=None):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    h = float(np.linalg.norm(d))
    m = Manifold.cylinder(h, r, r if r1 is None else r1, seg)
    return xf(m, T(*p0) @ rot_to(d))


def cylx(x0, x1, y, z, r, seg=SEG):
    return cyl((x0, y, z), (x1, y, z), r, seg)


def cyly(y0, y1, x, z, r, seg=SEG):
    return cyl((x, y0, z), (x, y1, z), r, seg)


def cylz(z0, z1, x, y, r, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate([x, y, z0])


def hexprism(p0, p1, af, spin=0.0, ref=None):
    """Hexagonal prism (across flats af) along p0->p1. `ref`: a direction a corner points to
    (projected on the cross-section plane) so a nut and its pocket line up in any frame."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    h = float(np.linalg.norm(d))
    if ref is not None:
        rl = rot_to(d)[:3, :3].T @ np.asarray(ref, float)
        spin += math.degrees(math.atan2(rl[1], rl[0]))
    rc = af / math.sqrt(3.0)
    pts = [(rc * math.cos(math.radians(60 * i + spin)), rc * math.sin(math.radians(60 * i + spin))) for i in range(6)]
    m = CrossSection([np.array(pts)]).extrude(h)
    return xf(m, T(*p0) @ rot_to(d))


def sphere(c, r, seg=48):
    return Manifold.sphere(r, seg).translate(list(c))


def ring(p0, p1, r_in, r_out, seg=SEG):
    return cyl(p0, p1, r_out, seg) - cyl(np.asarray(p0) - 0.01 * _u(p1, p0), np.asarray(p1) + 0.01 * _u(p1, p0), r_in, seg)


def _u(p1, p0):
    d = np.asarray(p1, float) - np.asarray(p0, float)
    return d / np.linalg.norm(d)


# ---------------------------------------------------------------- 2D
def poly(pts):
    a = np.asarray(pts, float)
    s = 0.0
    for i in range(len(a)):
        x0, y0 = a[i]
        x1, y1 = a[(i + 1) % len(a)]
        s += x0 * y1 - x1 * y0
    if s < 0:
        a = a[::-1]
    return CrossSection([a])


def circ(cx, cy, r, seg=SEG):
    return CrossSection.circle(r, seg).translate([cx, cy])


def rect(x0, x1, y0, y1):
    return CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])


def rrect(x0, x1, y0, y1, r):
    r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
    return rect(x0 + r, x1 - r, y0 + r, y1 - r).offset(r, _round(), 2.0, SEG)


def _round():
    from manifold3d import JoinType

    return JoinType.Round


def hull2(*cs):
    return CrossSection.batch_hull(list(cs))


def stadium(p0, p1, r):
    return hull2(circ(p0[0], p0[1], r), circ(p1[0], p1[1], r))


def ext(cs, z0, z1):
    return cs.extrude(z1 - z0).translate([0, 0, z0])


def ext_frame(cs, M, t0, t1):
    """Extrude a 2D section along local z of frame M from t0 to t1."""
    return xf(cs.extrude(t1 - t0).translate([0, 0, t0]), M)


def chamfer_box(x0, x1, y0, y1, z0, z1, c_top=0.0, c_bot=0.0, axis="y"):
    """Box with 45-degree chamfers on the edges running along `axis` (top and/or bottom)."""
    if axis == "y":
        pts = [(x0 + c_bot, z0), (x1 - c_bot, z0), (x1, z0 + c_bot), (x1, z1 - c_top), (x1 - c_top, z1),
               (x0 + c_top, z1), (x0, z1 - c_top), (x0, z0 + c_bot)]
        cs = poly(_dedupe(pts))
        m = cs.extrude(y1 - y0)  # along local z
        return xf(m, T(0, y0, 0) @ _xz_to_xy())
    pts = [(y0 + c_bot, z0), (y1 - c_bot, z0), (y1, z0 + c_bot), (y1, z1 - c_top), (y1 - c_top, z1),
           (y0 + c_top, z1), (y0, z1 - c_top), (y0, z0 + c_bot)]
    cs = poly(_dedupe(pts))
    m = cs.extrude(x1 - x0)
    return xf(m, T(x0, 0, 0) @ _yz_to_xy())


def _xz_to_xy():
    # local (u, v, w) -> world (x=u, y=w, z=v): profile in XZ, extruded along +y
    m = np.eye(4)
    m[:3, :3] = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    return m


def _yz_to_xy():
    # local (u, v, w) -> world (x=w, y=u, z=v): profile in YZ, extruded along +x
    m = np.eye(4)
    m[:3, :3] = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)
    return m


def profile_xz(pts, y0, y1):
    """Polygon in the XZ plane, extruded from y0 to y1."""
    m = poly(pts).extrude(y1 - y0)
    return xf(m, T(0, y0, 0) @ _xz_to_xy())


def profile_yz(pts, x0, x1):
    m = poly(pts).extrude(x1 - x0)
    return xf(m, T(x0, 0, 0) @ _yz_to_xy())


def _dedupe(pts, eps=1e-9):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < eps and abs(out[0][1] - out[-1][1]) < eps:
        out.pop()
    return out


def bbox(m):
    b = m.bounding_box()
    return np.array(b[:3]), np.array(b[3:])


def mesh_arrays(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    t = np.asarray(mesh.tri_verts).astype(np.int64)
    return v, t


def hull(ms):
    """Convex hull of several solids."""
    return Manifold.batch_hull([m for m in ms if m is not None and not m.is_empty()])


def face_down(n):
    """Rotation (4x4) that turns the outward face normal n (design frame) to -Z (onto the bed)."""
    R = rot_to(-np.asarray(n, float))
    out = np.eye(4)
    out[:3, :3] = R[:3, :3].T
    return out


def kp_cyl(M, p0, kd, s0, s1, r, seg=SEG):
    """Cylinder along unit direction kd from p0 + s0*kd to p0 + s1*kd, in frame M."""
    p0, kd = np.asarray(p0, float), np.asarray(kd, float)
    return xf(cyl(p0 + kd * s0, p0 + kd * s1, r, seg), M)
