"""Alternative looks for Sidestep Easy. Same plug, slide, exit and bin position; only the outside changes.

python -m sidestep.looks build <work_dir>                 parts of every look, with size, weight and collision checks
python -m sidestep.looks shot  <work_dir> <out_dir> <look> [scale] [samples] [colour] [view]
"""
import math
import os
import sys

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh, triangulate

from .easy import E
from .params import P, SLOPE

L, Rt = P.can_l(), P.can_r()
XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)          # plan (x, z) extruded upward -> panel frame
S45 = math.sqrt(.5)


# ---------------------------------------------------------------- outlines
def outline(pts, seg=20):
    """Closed polygon (x, y, corner radius), counter-clockwise, with the corners rounded."""
    out, n = [], len(pts)
    for i in range(n):
        p0, p, p1 = (np.array(pts[(i + k) % n][:2], float) for k in (-1, 0, 1))
        r = pts[i][2]
        if r <= 0:
            out.append(p); continue
        a, b = (p0 - p) / np.linalg.norm(p0 - p), (p1 - p) / np.linalg.norm(p1 - p)
        half = math.acos(np.clip(a @ b, -1, 1)) / 2
        t = r / math.tan(half)
        c = p + (a + b) / np.linalg.norm(a + b) * r / math.sin(half)
        s, e = p + a * t - c, p + b * t - c
        w = math.pi - 2 * half
        for k in range(seg + 1):
            f = k / seg
            out.append(c + (math.sin((1 - f) * w) * s + math.sin(f * w) * e) / math.sin(w))
    return np.array(out)


def inset(o, d):
    """Move every edge inward by d. Keeps the vertex count, so outlines can be lofted."""
    a, b = o - np.roll(o, 1, 0), np.roll(o, -1, 0) - o
    na, nb = (np.stack([-v[:, 1], v[:, 0]], 1) / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None] for v in (a, b))
    m = na + nb
    return o + d * m * (2 / np.maximum((m ** 2).sum(1), .5))[:, None]


def loft(rings):
    """Solid through outlines [(points, height)], bottom to top."""
    n = len(rings[0][0])
    v = np.concatenate([np.column_stack([o, np.full(n, h)]) for o, h in rings])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    t = [np.array(x) for k in range(len(rings) - 1) for x in (np.column_stack([k * n + i, k * n + j, (k + 1) * n + j]), np.column_stack([k * n + i, (k + 1) * n + j, (k + 1) * n + i]))]
    lo = np.asarray(triangulate([rings[0][0]])); hi = np.asarray(triangulate([rings[-1][0]]))
    t += [lo[:, ::-1], hi + (len(rings) - 1) * n]
    m = Manifold(Mesh(v.astype(np.float32), np.concatenate(t).astype(np.uint32)))
    assert m.status().name == "NoError", m.status()
    return m


def ex(pts, z0, z1):
    return CrossSection([np.asarray(pts, float)]).extrude(z1 - z0).translate((0, 0, z0))


def bx(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def roll(o, base, r, n=9):
    """Rings for an edge that starts at 45 deg on the bed and rolls into the side; base = bed height, going up."""
    return [(inset(o, r * (1 - math.cos(a))), base + r * (S45 - math.sin(a))) for a in np.linspace(math.pi / 4, 0, n)]


def bevel(o, base, c):
    return [(inset(o, c), base), (o, base + c)]


# ---------------------------------------------------------------- hood
def hood(o, front, wall=E.hw, face=None, cuts=()):
    """o: outline whose lower right edge is the 45 deg slide. front(o, base): edge rings, as printed face down."""
    zf, face = P.hood_z, face or wall
    flip = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, zf]], float)   # build from the bed (front face) up, then turn over
    top = zf - E.hz0
    out = loft(front(o, 0) + [(o, top)])
    q = inset(o, wall)
    inn = loft([(p, h + face) for p, h in front(q, 0)] + [(q, top + 5)])
    h = (out - inn).transform(flip)
    for c in cuts:
        h = h - c
    r, w = P.hood_r, wall
    h = h - ex([(r - 3 * w, P.ramp0 - r + 3 * w), (r + 1, P.ramp0 - r - 1), (r + 1, E.exit_top), (r - 3 * w, E.exit_top)], -1, E.exit_z)
    t = w / S45
    slab = lambda a, b, z1: ex([(a, P.ramp0 - a - t), (b, P.ramp0 - b - t), (b, P.ramp0 - b), (a, P.ramp0 - a)], E.hz0, z1)
    # the lip can only start where the front edge has rolled out to nearly full size: find that depth
    rg = front(o, 0)
    ins, dep = [o[:, 1].max() - p[:, 1].max() for p, _ in rg], [h for _, h in rg]
    zc = min(E.exit_z, zf - np.interp(-.75 * w, [-v for v in ins], dep))
    lip = slab(r - 4.8, r + E.lip, E.exit_z)
    trim = ex([(r - 4.9, zc), (r + 35.1, zc - 40), (r + 35.1, 90), (r - 4.9, 90)], -300, 300)              # (x, z) profile
    lip = lip - trim.transform(XZ)
    return h + lip + PLUG()


_plug = []


def PLUG():
    if not _plug:
        import cadquery as cq
        from .easy import plug
        f = os.path.join(os.environ.get("SIDESTEP_CACHE", "/tmp"), "plug.stl")
        cq.exporters.export(plug(P.hood_z - E.hw / 2), f, tolerance=0.03, angularTolerance=0.08)
        _plug.append(load(f))
    return _plug[0]


def load(f):
    t = trimesh.load(f); t.merge_vertices(digits_vertex=4)
    assert t.is_watertight, f
    return Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def chute(x0, top, r_top, r_low, r_right=None):
    """Hood outline that follows the slide, so there is no dead space under it."""
    t, r = E.hw / S45, P.hood_r
    return outline([(x0, P.ramp0 - x0 - t, r_low), (r, P.ramp0 - r - t, 0), (r, top, r_top if r_right is None else r_right), (x0, top, r_top)])


# ---------------------------------------------------------------- bin
def plan(R, Rb=6.0, x0=L, x1=Rt, z1=E.z1):
    return outline([(x0, E.z0, Rb), (x1, E.z0, Rb), (x1, z1, R), (x0, z1, R)], 28)


def notch():
    o = outline([(L - 6, E.notch_b, 0), (L + E.back_x, E.notch_b, 6), (L + E.back_x, 120, 0), (L - 6, 120, 0)])
    return ex(o, -5, E.notch_z)


def bin_(o, rim0=E.rim0, slope=SLOPE, foot=lambda o, b: roll(o, b, 5), wall=E.wall, inner=None, bead=E.bead, low=None):
    """Straight walls; the top 40 mm carry the bead and are sheared, which leaves vertical walls unchanged."""
    q = inset(o, wall) if inner is None else inner
    d, f = E.desk, E.desk + E.floor
    if low is None:
        out = loft(foot(o, d) + [(o, -20)])
        inn = loft([(p, h) for p, h in roll(q, f, 4)] + [(q, 0)])
    else:                                                      # low = (outline at the foot, height where it has become o)
        out = loft(foot(low[0], d) + [(o, low[1]), (o, -20)])
        inn = loft([(inset(low[0], wall + 2), f), (inset(low[0], wall), f + 2), (q, low[1]), (q, 0)])
    sh = np.array([[1, 0, 0, 0], [-slope, 1, 0, rim0 + slope * L], [0, 0, 1, 0]], float)
    r = 1.0
    cap = loft([(o, -40), (o, -r)] + [(inset(o, r * (1 - math.cos(a))), -r + r * math.sin(a)) for a in np.linspace(.3, 1.4, 5)]).transform(XZ).transform(sh)
    b2 = bead + wall if inner is None else bead
    s = inset(o, b2) if inner is None else inset(q, bead)
    hole = loft([(q, -45), (q, -E.bead_h - bead * 1.3), (s, -E.bead_h), (s, 5)]).transform(XZ).transform(sh)
    keep = bx(L - 50, Rt + 50, -500, -30, -50, 150).transform(sh)
    return ((out.transform(XZ) ^ keep) + cap) - (inn.transform(XZ) ^ keep) - hole - notch()


# ---------------------------------------------------------------- the looks
def pill():
    return hood(chute(P.hood_l, 74, 37.5, 24), lambda o, b: roll(o, b, 20)), bin_(plan(35), rim0=-52, slope=0, foot=lambda o, b: roll(o, b, 9))


def fluted(o, pitch, depth, seg=10):
    """Soft vertical flutes, evenly spaced along an outline. Smooth on purpose: the nozzle brakes at every sharp
    groove corner, and V grooves took 2.5 times as long to print."""
    ln = np.linalg.norm(np.roll(o, -1, 0) - o, axis=1)
    s = np.concatenate([[0], np.cumsum(ln)]); tot = s[-1]
    n = round(tot / pitch); c = np.vstack([o, o[:1]])
    at = lambda u: np.stack([np.interp(u % tot, s, c[:, k]) for k in (0, 1)], 1)
    u = np.arange(n * seg) / (n * seg) * tot
    d = at(u + .3) - at(u - .3)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    return at(u) + nrm * (depth / 2 * (1 - np.cos(2 * np.pi * u * n / tot)))[:, None]


def slat():
    pitch, dep = 8.0, 1.0
    g = fluted(plan(15), pitch, dep)                           # the wall follows the flutes: three plain loops per layer
    b = bin_(g, rim0=-50, slope=0, foot=lambda o, b: bevel(o, b, .8), wall=1.3, inner=inset(g, 1.3), bead=.9)
    cuts = []
    x = P.hood_r - pitch * .65
    while x > P.hood_l + 5:                                    # 45 deg V on the bed side: closes itself, nothing bridges
        cuts.append(ex([(x - dep - .3, P.hood_z + .3), (x, P.hood_z - dep), (x + dep + .3, P.hood_z + .3)], -200, 120).transform(XZ)); x -= pitch
    return hood(chute(P.hood_l, 72, 15, 12, 6), lambda o, b: roll(o, b, 5), face=2.0, cuts=cuts), b


def facet():
    t, r, l = E.hw / S45, P.hood_r, P.hood_l
    c = 24
    o = np.array([(l, P.ramp0 - l - t), (r, P.ramp0 - r - t), (r, 74 - c), (r - c, 74), (l + c, 74), (l, 74 - c)], float)
    h = hood(o, lambda o, b: bevel(o, b, 11))
    oct_ = lambda k, j: np.array([(L + j, E.z0), (Rt - j, E.z0), (Rt, E.z0 + j), (Rt, E.z1 - k), (Rt - k, E.z1), (L + k, E.z1), (L, E.z1 - k), (L, E.z0 + j)], float)
    # the corner facets widen from the foot up, then run straight to the rim
    return h, bin_(oct_(29, 4), rim0=-46, slope=.5, foot=lambda o, b: bevel(o, b, 3), low=(oct_(5, 4), -134))


def window():
    b = bin_(plan(16), rim0=-50, slope=0)
    w, pitch, xm = 5.0, 9.6, (L + Rt) / 2
    for i in range(-2, 3):                                     # two bands of tall slots, cut off at 45 deg like the chute
        x = xm + i * pitch
        for hi in (-172, -224):
            y1 = hi - (x - xm); y0 = y1 - 46
            b = b - ex([(x - w / 2, y0 + w), (x + w / 2, y0), (x + w / 2, y1 - w), (x - w / 2, y1)], 50, 90)
    return hood(chute(P.hood_l, 74, 16, 14, 12), lambda o, b: roll(o, b, 12)), b


def wheelie():
    c = 2.6                                                    # rim collar stands proud by this much
    top, bot = plan(11, 5, L + c, Rt - c, E.z1 - c), plan(9, 5, L + 9, Rt - 9, E.z1 - 9)
    d, f, w, y1 = E.desk, E.desk + E.floor, E.wall, -52
    mix = lambda y: (y - d) / (y1 - d)
    at = lambda y: bot + (top - bot) * mix(y)
    body = loft([(inset(at(d), 1.2), d), (at(d + 1.2), d + 1.2), (top, y1)])
    col = plan(12, 5)
    body = body.transform(XZ) + loft([(inset(col, c), y1 - 12 - c), (col, y1 - 12), (col, y1 - 1), (inset(col, 1), y1)]).transform(XZ)
    cav = loft([(inset(at(f), w + 1.5), f), (inset(at(f + 1.5), w), f + 1.5), (inset(top, w), y1 + .01), (inset(top, w), y1 + 5)]).transform(XZ)
    zf = lambda y: E.z1 - 9 + (9 - c) * mix(y)                 # front face at height y
    tilt = math.degrees(math.atan((9 - c) / (y1 - d)))
    on = lambda m, y: m.rotate((tilt, 0, 0)).translate(((L + Rt) / 2, y, zf(y)))
    for x in (-19, 19):                                        # two raised ribs, like the real thing
        body = body + on(loft([(outline([(x - 4, -82, 3.9), (x + 4, -82, 3.9), (x + 4, 82, 3.9), (x - 4, 82, 3.9)]), -1), (outline([(x - 4, -82, 3.9), (x + 4, -82, 3.9), (x + 4, 82, 3.9), (x - 4, 82, 3.9)]), .4), (outline([(x - 2.8, -80.8, 2.7), (x + 2.8, -80.8, 2.7), (x + 2.8, 80.8, 2.7), (x - 2.8, 80.8, 2.7)]), 1.6)]), -172)
    ring = lambda a, b: CrossSection.circle(a, 64) - CrossSection.circle(b, 48)
    icon = ring(11, 9) + ring(4, 2) + CrossSection.square((1.8, 6), True).translate((0, 6.5)) + CrossSection.square((1.8, 6), True).translate((0, 6.5)).rotate(120) + CrossSection.square((1.8, 6), True).translate((0, 6.5)).rotate(240)
    body = body + on(icon.extrude(1.8).translate((0, 0, -1)), -128)                                                          # a spool
    R, sink = 15.0, 4.4
    for x0, x1 in ((L + .6, L + 12), (Rt - 12, Rt - .6)):      # wheels, flattened where they meet the bed
        wh = Manifold.cylinder(x1 - x0, R, R, 64) - (ring(R - 3, 5).extrude(1.2) if x0 < 60 else ring(R - 3, 5).extrude(1.2).translate((0, 0, x1 - x0 - 1.2)))
        wh = wh.rotate((0, 90, 0)).translate((x0, d + R - sink, E.z1 - R - 3))
        body = body + (wh - bx(0, 200, d - 50, d, 0, 100))
    h = hood(chute(P.hood_l, 74, 15, 12, 10), lambda o, b: roll(o, b, 9))
    band = chute(P.hood_l, 74, 15, 12, 10)
    return h, body - cav - notch()


def current():
    d = os.environ["SIDESTEP_CURRENT"]
    return load(f"{d}/hood.stl"), load(f"{d}/bin.stl")


LOOKS = {"current": current, "pill": pill, "slat": slat, "facet": facet, "window": window, "wheelie": wheelie}


def save(m, f):
    q = m.to_mesh()
    trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False).export(f)


def build(d, *names):
    from shapely.geometry import box as sbox
    from . import printer
    from .checks import hit, shadow
    from .panel import KEEPOUT
    os.makedirs(d, exist_ok=True)
    g = printer.build(); pan = g["panel"] + g["louvre"] + g["screws"] + g["lip"] + g["bracket"]
    for n in names or LOOKS:
        h, b = LOOKS[n]()
        for k, m in (("hood", h), ("bin", b)):
            save(m, f"{d}/{n}_{k}.stl")
            up = m.rotate((180, 0, 0)) if k == "hood" else m.rotate((90, 0, 0))
            bb = up.bounding_box(); save(up.translate((0, 0, -bb[2])), f"{d}/{n}_{k}_print.stl")
        s = shadow([h, b])
        cover = max(s.intersection(sbox(l, bo, r, to)).area for l, r, bo, to in KEEPOUT.values())
        near = min(s.distance(sbox(l, bo, r, to)) for l, r, bo, to in KEEPOUT.values())
        pull = max(hit(b.translate((0, 0, z)), h) for z in np.linspace(0, 90, 31))
        print(f"{n:8s} hood {h.volume() * 1.24e-3:5.0f} g, bin {b.volume() * 1.24e-3:5.0f} g solid | pieces {len(h.decompose())}/{len(b.decompose())} | touch {hit(h, b):.2f}, pull-out {pull:.2f}, printer {hit(b, pan):.2f} mm3 | vents etc. covered {cover:.1f} mm2, nearest {near:.1f} mm")


def shot(d, out, n, scale=1.0, samples=48, col="C9CACB", view="side"):
    from . import gallery as G, scene as S, shots as K
    S.reset(); S.materials(); S.product_materials(False); G.colours(col, col)
    S.build_printer(cord=True)
    for k in ("hood", "bin"):
        o = S.add_stl(k, f"{d}/{n}_{k}.stl", S.MAT["hood" if k == "hood" else "canister"]); o.matrix_world = S.M.copy()
    if n == "window":
        for i, y in enumerate((-190, -215, -240, -265, -290)):
            G.purge(y, 110, seed=5 + i, R=26)
    elif view == "top":
        G.purge(-150, 90, R=36 if n == "pill" else 26)
    K.studio("7E838A", fill=.25)
    if view == "side":
        S.camera((-520, 250, 1150), (34, -122, 20), lens=84, fstop=11, focus=(40, -110, 60))
    elif view == "right":
        S.camera((620, 230, 1080), (50, -125, 20), lens=84, fstop=11, focus=(60, -110, 60))
    else:
        S.camera((330, 760, 520), (44, -78, 34), lens=108, fstop=16, focus=(60, -80, 40))
    S.render(f"{out}/{n}_{view}_{col}.png", int(1600 * scale), int(1440 * scale), samples, exposure=.85)


if __name__ == "__main__":
    c, *a = sys.argv[1:]
    if c == "build":
        build(*a)
    else:
        shot(a[0], a[1], a[2], float(a[3]) if len(a) > 3 else 1.0, int(a[4]) if len(a) > 4 else 48, *a[5:])
