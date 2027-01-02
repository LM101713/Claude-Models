"""The one-piece click-on crank with the shape of a real cross-plane V8 crank (D141). Same throws, ends and rods as easy_crank.py.

    python3.13 v2/easy_crank/real_crank.py           # asm/real_crank.stl (engine frame), print/real_crank.stl (on the bed, with its feet)
    CRANK=real_crank python3.13 v2/easy_crank/build_check.py

What is different from the easy crank: no flats on the webs. Each web is a pear round the rod journal that opens into a round
counterweight, every edge is rounded, round main journals with a raised thrust ring, balance holes in the counterweights.
It lies on the bed as before. Snap-off feet, 0.25 mm below the webs, are part of the file: slicer supports stay off,
so nothing touches the 4 rod journals.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from manifold3d import CrossSection, Manifold, Mesh, OpType  # noqa: E402
from shapely.affinity import rotate  # noqa: E402
from shapely.geometry import LineString, Point, Polygon, box as rect  # noqa: E402
from shapely.geometry.polygon import orient  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import easy_crank as E  # noqa: E402

C = E.C
R = C.CRANK_R
CW_R, CW_HALF = C.WEB_CW_R, 68.0        # counterweight: radius, half its angle
NOSE_R, HUB_R, END_HUB_R = 10.0, 13.0, 14.6
ROUND = 1.4                             # rounded edge of the webs
MAIN_R, RING_R, RING_T = 11.0, 12.6, 0.9
FLAT = 0.5                              # bed contact of each counterweight
BED = CW_R - FLAT
FOOT_GAP, FOOT_IN = 0.25, 1.2           # gap under the web, foot this much narrower on each side


def solid(shape, tol=0.02):
    v, f = shape.tessellate(tol, 0.1)
    m = trimesh.Trimesh(np.array([p.toTuple() for p in v]), np.array(f), process=True)
    return Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def rings(g):
    g = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return [np.array(r.coords)[:-1] for p in map(orient, g) for r in [p.exterior, *p.interiors]]


def slab(poly, x0, x1):
    """Shape in (y, z), stretched along x."""
    m = CrossSection(rings(poly)).extrude(x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def rod_x(r, x0, x1, r2=None):
    m = Manifold.cylinder(x1 - x0, r, r if r2 is None else r2, 128)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def web_shape(angle, hub):
    """angle: where the rod journal is, from +z toward +y (as common.polar)."""
    body = unary_union([Point(0, R).buffer(NOSE_R, 32), Point(0, 0).buffer(hub, 32)]).convex_hull
    a = np.radians(np.linspace(180 - CW_HALF, 180 + CW_HALF, 60))
    cw = Polygon([(0, 2.0)] + [(CW_R * math.sin(t), CW_R * math.cos(t)) for t in a])
    p = unary_union([body, cw]).buffer(-2.5, 16).buffer(2.5, 16)                     # soft corners
    p = p.buffer(5, 16).buffer(-5, 16).intersection(Point(0, 0).buffer(CW_R, 64))    # soft necks
    return rotate(p.simplify(0.02), -angle, origin=(0, 0))


def web(angle, x0, x1, hub=HUB_R):
    """Web with rounded edges, built from thin slices (steps of about 0.1 mm, finer than the printer)."""
    p, n = web_shape(angle, hub), 14
    out = [slab(p, x0 + ROUND, x1 - ROUND)]
    t = np.linspace(0, 1, n + 1) ** 1.5 * ROUND
    for a, b in zip(t[:-1], t[1:]):
        q = (a + b) / 2
        s = p.buffer(-(ROUND - math.sqrt(ROUND ** 2 - (ROUND - q) ** 2)), 16).simplify(0.01)
        out += [slab(s, x0 + a, x0 + b), slab(s, x1 - b, x1 - a)]
    return Manifold.batch_boolean(out, OpType.Add)


def radial(r, depth, x, angle):
    """Cutter: blind hole into the rim at an angle from +z toward +y."""
    d = (Manifold.cylinder(depth + 1, r, r, 48) + Manifold.cylinder(1, 0.3, 0.3, 48).translate((0, 0, -r * 0.5))).hull()
    return d.translate((x, 0, CW_R - depth)).rotate((-angle, 0, 0))


def webs():
    """(journal angle, x0, x1, hub radius) of the 8 webs, rear to front inside each throw."""
    h, w = C.THROW_INNER / 2, C.WEB_T
    out = []
    for k, (x, a) in enumerate(zip(C.THROW_X, C.THROW_ANGLE)):
        out.append((a, x - h - w if k < 3 else -C.END_WEB_OUTER_X, x - h, HUB_R if k < 3 else END_HUB_R))
        out.append((a, x + h, x + h + w if k else C.END_WEB_OUTER_X, HUB_R if k else END_HUB_R))
    return out


def crank():
    h, w = C.THROW_INNER / 2, C.WEB_T
    W = webs()
    add = [web(*q) for q in W] + [solid(E.throw(k)) for k in range(4)]
    for k in range(3):                                                                # the 3 main journals between the throws
        a, b = C.THROW_X[k + 1] + h + w, C.THROW_X[k] - h - w
        add += [rod_x(MAIN_R, a - 0.5, b + 0.5), rod_x(RING_R, a - 0.5, a + RING_T), rod_x(RING_R, b - RING_T, b + 0.5)]
        add += [rod_x(MAIN_R + 1.0, a + RING_T, a + RING_T + 1.0, MAIN_R), rod_x(MAIN_R, b - RING_T - 1.0, b - RING_T, MAIN_R + 1.0)]
    m = Manifold.batch_boolean(add, OpType.Add)
    cut = [solid(c) for c in E.shaft_seat(True) + E.shaft_seat(False)]
    for k in range(3):                                                                # oil holes in the mains
        x = (C.THROW_X[k] + C.THROW_X[k + 1]) / 2
        for a in (0.0, 120.0, 240.0):
            cut.append((Manifold.cylinder(4, 1.1, 1.1, 32) + Manifold.cylinder(0.9, 1.1, 2.0, 32).translate((0, 0, 2.5))
                        + Manifold.cylinder(2, 2.0, 2.0, 32).translate((0, 0, 3.4))).translate((x, 0, MAIN_R - 3.0)).rotate((-a, 0, 0)))
    for i, off in ((0, (-16, 16)), (1, (-30, -8)), (3, (22,)), (4, (-22,)), (6, (10, 32)), (7, (-20, 20))):      # balance holes, uneven like drilled ones
        a, x0, x1, _ = W[i]
        if i == 6:
            continue                                                                  # the web with the magnet pocket has its hole already
        cut += [radial(2.75, 3.2, (x0 + x1) / 2, a + 180 + o) for o in off]
    lab = E.cq.Workplane("YZ").workplane(offset=C.END_WEB_OUTER_X - 0.6).transformed(rotate=(0, 0, -45))
    lab = lab.center(0, -19.3).text("FRONT", 5.2, 1.2, halign="center", valign="center", kind="bold").val()
    cut.append(solid(lab))
    m = m - Manifold.batch_boolean(cut, OpType.Add)
    return m ^ slab(rect(-60, -BED, 60, 60), -200, 200)


def foot_shape(angle, hub):
    """Everything under the web that hangs flatter than about 50 degrees, down to the bed."""
    p = web_shape(angle, hub)
    lo, hi = p.bounds[0], p.bounds[2]
    ys = np.arange(lo + 0.02, hi, 0.25)
    z = np.array([p.intersection(LineString([(y, -60), (y, 60)])).bounds[1] for y in ys])
    s = np.abs(np.gradient(z, ys))
    ok = (s < 1.0) & (z > -BED + 0.02)
    out = [rect(y - 0.13, -BED, y + 0.13, q) for y, q, k in zip(ys, z, ok) if k]
    g = unary_union(out).difference(p.buffer(FOOT_GAP)).buffer(-0.35).buffer(0.35)
    g = [q for q in ([g] if g.geom_type == "Polygon" else g.geoms) if q.area > 2.0]
    # a wider sole, so a tall foot does not tip
    return [unary_union([q, rect(q.bounds[0] - 1.0, -BED, q.bounds[2] + 1.0, -BED + 0.6).difference(p.buffer(0.6))]) for q in g]


def feet():
    out = []
    for a, x0, x1, hub in webs():
        out += [slab(q, x0 + FOOT_IN, x1 - FOOT_IN) for q in foot_shape(a, hub)]
    return out


def save(m, path):
    for tol in (0.003, 0.006, 0.01, 0.02, 0.03):                                      # a hair of simplification closes the slivers
        g = m.simplify(tol).to_mesh()
        t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)
        t.merge_vertices(digits_vertex=4)
        t.update_faces(t.nondegenerate_faces())
        t.export(path)
        t = trimesh.load(path, force="mesh")
        if t.is_watertight:
            return t
    raise ValueError(path)


if __name__ == "__main__":
    ck = crank()
    body = sorted(ck.decompose(), key=lambda q: -q.volume())
    assert sum(abs(q.volume()) for q in body[1:]) < 0.5, [q.volume() for q in body]
    ck = body[0]
    save(ck.translate((C.CRANK_DX, 0, 0)), f"{HERE}/asm/real_crank.stl")
    f = feet()
    touch = sum((q ^ ck).volume() for q in f)
    assert touch < 1e-3, touch
    pr = [ck] + f
    t = trimesh.util.concatenate([save(q.translate((0, 0, BED)), f"{HERE}/print/real_crank.stl") for q in pr])
    t.export(f"{HERE}/print/real_crank.stl")
    print(f"crank {ck.volume() / 1000:.1f} cm3, {len(f)} feet {sum(q.volume() for q in f) / 1000:.1f} cm3, size {t.extents.round(1)}")
