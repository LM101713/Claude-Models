"""SIDESTEP EASY: two parts, no hooks. The hood pushes into the purge outlet, the bin stands on the desk.

python -m sidestep.easy build <work_dir> [release_dir]
python -m sidestep.easy check <work_dir>
python -m sidestep.easy shot  <work_dir> <out_dir> <installed|pull|parts|vents> [scale] [samples]
"""
import json
import math
import os
import sys

import cadquery as cq

from .panel import KEEPOUT, V
from .params import P, SLOPE, mark_polys
from .parts import S45, box, hood_solid, poly, prism_yz


class E:
    desk = V["pan_b"] - 21.0    # PHOTO, +/- 6: the bin tolerates it, see `check`
    z0, z1 = 3.4, 74.0          # the bin backs up against the printer's base lip (2.5 mm proud)
    wall, floor = 2.8, 2.8
    R, Rb = 13.0, 6.0
    rim0 = -46.0                # rim height at the hood side; falls at SLOPE like the hood
    notch_b = -146.0            # bottom of the inlet notch
    notch_z = 37.5
    back_x = 11.0               # back corner cut away so the bin pulls straight out past the lip of the slide
    lip = 8.0                   # slide reaches this far into the bin
    exit_top = -48.0
    # plug
    fit = 0.6                   # clearance per side
    bump = 1.2                  # spring bumps stand this proud, so they press 0.6 mm into the fit
    plug_t, plug_in = 1.8, 10.0
    hz0 = 0.3


def plug_x(): return V["outlet_w"] / 2 - V["outlet_rim"] - E.fit
def plug_y(): return V["outlet_h"] / 2 - V["outlet_rim"] - E.fit


def plug(z1):
    """Tube that lines the outlet, open at the bottom. It rises straight off the front plate, so it needs no support."""
    x, y, t = plug_x(), plug_y(), E.plug_t
    r = V["outlet_r"] - V["outlet_rim"]
    o = box(-x, x, -y, y, -E.plug_in, z1).edges("|Z").edges(">Y").fillet(r)
    o = o.faces("<Z").edges().chamfer(0.8)
    b = o.cut(box(-x + t, x - t, -y - 5, y - t, -50, 80).edges("|Z").edges(">Y").fillet(r - t))
    # the foot follows the chute floor, which climbs away from the outlet
    b = b.cut(prism_yz([(0.0, -y - 1), (0.0, -y + 1.5), (-30, -y + 1.5 + 30 * 1.35), (-30, -y - 1)], -60, 60))
    # one spring finger per side: two slits and a rounded bump
    for s in (-1, 1):
        for yy in (-11, 11):
            b = b.cut(box(*sorted((s * (x - t - 1), s * (x + 1))), yy - .6, yy + .6, -40, 18))
        zc, d = -6.0, E.bump
        pts = [(s * (x - 0.4), zc - d - 2), (s * x, zc - d - 1.6), (s * (x + d), zc - .5), (s * (x + d), zc + .5), (s * x, zc + d + 1.6), (s * (x - .4), zc + d + 2)]
        b = b.union(cq.Workplane("XZ").workplane(offset=-8).polyline(pts).close().extrude(16))
    return b


def hood():
    w = P.wall
    env = hood_solid(0.4, -60, P.hood_z - 0.4, P.hood_R - .4, P.hood_edge - .4)
    h = hood_solid(0, E.hz0, P.hood_z, P.hood_R, P.hood_edge).cut(hood_solid(w, -1, P.hood_z - w, P.hood_R - w, P.hood_edge - w))
    # exit into the bin, open to the back so nothing bridges
    r = P.hood_r
    h = h.cut(poly([(r - 2 * w, P.ramp0 - r + 2 * w), (r + 1, P.ramp0 - r - 1), (r + 1, E.exit_top), (r - 2 * w, E.exit_top)], -1, P.outlet_z))
    # slide, carried on past the wall as a lip; its front edge leaves the wall at 45 deg
    t = w / S45
    ramp = lambda a, b, z1: poly([(a, P.ramp0 - a), (b, P.ramp0 - b), (b, P.ramp0 - b - t), (a, P.ramp0 - a - t)], E.hz0, z1)
    h = h.union(ramp(P.hood_l + w / 2, r, P.hood_z - w / 2).intersect(env))
    lip = ramp(r - 1, r + E.lip, P.outlet_z)
    lip = lip.cut(cq.Workplane("XZ").workplane(offset=300).polyline([(r, P.outlet_z), (r + 40, P.outlet_z - 40), (r + 40, 90), (r, 90)]).close().extrude(-600))
    h = h.union(lip)
    # the plug's bottom ends run into the slide or stop in open air above it
    pl = plug(P.hood_z - w / 2)
    return h.union(pl)


def fit_test():
    """The plug alone on a small frame: the quick print that tells you whether the hood will hold."""
    x, y = plug_x() + 4, plug_y() + 4
    b = plug(18.4).cut(box(-99, 99, -99, 99, 18, 99))
    base = box(-x, x, -y, y, 16, 18).cut(box(-x + 6, x - 6, -y + 6, y - 6, 0, 40))
    return b.union(base)


def rim(x): return E.rim0 - SLOPE * (x - P.can_l())


def shell(off, y0, y1, R, Rb):
    b = box(P.can_l() + off, P.can_r() - off, y0, y1, E.z0 + off, E.z1 - off)
    return b.edges("|Y").edges(">Z").fillet(R).edges("|Y").edges("<Z").fillet(Rb)


def bin_(logo=True):
    l, r, w = P.can_l(), P.can_r(), E.wall
    k = 5.0 * (1 - S45)
    o = shell(0, E.desk - k, 0, E.R, E.Rb).faces("<Y").edges().fillet(5.0).cut(box(-400, 400, -500, E.desk, -50, 150))
    c = o.cut(shell(w, E.desk + E.floor, 10, E.R - w, E.Rb - w).faces("<Y").edges().fillet(3.0))
    c = c.cut(poly([(l - 40, rim(l - 40)), (r + 40, rim(r + 40)), (r + 40, 200), (l - 40, 200)], -50, 150))
    # soft rim: both edges rounded
    n = cq.Vector(SLOPE, 1, 0)
    c = c.faces(cq.selectors.DirectionMinMaxSelector(n, True)).edges().fillet(1.2)
    c = c.cut(box(l - 1, l + E.back_x, E.notch_b, 100, -5, E.notch_z).edges("|Z").edges("<Y").edges(">X").fillet(6))
    for i in range(6):
        for x in (l, r):
            c = c.cut(cq.Workplane("XZ").workplane(offset=165).center(x, 26 + i * 4.8).circle(1.0).extrude(92))
    if logo:
        for p in mark_polys(P.logo_h, (l + r) / 2, P.logo_y):
            c = c.cut(poly(p, E.z1 - P.logo_depth, E.z1 + 5))
    return c


PARTS = {"easy_hood": hood, "easy_bin": bin_, "easy_bin_plain": lambda: bin_(False), "easy_fit_test": fit_test}
NAMES = ("easy_hood", "easy_bin")


def one(a):
    n, work, rel = a
    s = PARTS[n]()
    v = s.val() if s.solids().size() != 1 else s.solids().val()
    assert s.solids().size() == 1 and v.isValid(), (n, s.solids().size())
    kw = dict(tolerance=0.03, angularTolerance=0.08)
    cq.exporters.export(s, f"{work}/{n}.stl", **kw)
    o = s.rotate((0, 0, 0), (1, 0, 0), 90 if "bin" in n else 180)
    b = o.val().BoundingBox()
    if rel:
        cq.exporters.export(s, f"{rel}/{n}.step")
        cq.exporters.export(o.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin)), f"{rel}/{n}.stl", **kw)
    return f"{n:15s} {v.Volume() / 1000:6.1f} cm3, bed {b.xlen:.0f} x {b.ylen:.0f}, height {b.zlen:.1f} mm"


def build(work, rel=None):
    from concurrent.futures import ProcessPoolExecutor
    for d in filter(None, (work, rel)):
        os.makedirs(d, exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        print(*ex.map(one, [(n, work, rel) for n in PARTS]), sep="\n")


def check(d):
    import numpy as np
    import trimesh
    from manifold3d import Manifold, Mesh
    from shapely.geometry import box as sbox
    from . import printer
    from .checks import hit, overhang, shadow

    def load(n):
        t = trimesh.load(f"{d}/{n}.stl")
        t.merge_vertices(digits_vertex=4)
        assert t.is_watertight, n
        return Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    h, b = load("easy_hood"), load("easy_bin")
    g = printer.build()
    pan = g["panel"] + g["louvre"] + g["screws"] + g["chute"] + g["lip"] + g["bracket"]
    R = {"hood_vs_bin_mm3": hit(h, b), "bin_vs_printer_mm3": hit(b, pan)}
    R["bin_pull_out_mm3"] = max(hit(b.translate((0, 0, z)), h) for z in np.linspace(0, 90, 91))
    # desk level or printer feet off by this much: the bin must still clear the hood and still catch the slide
    ok = [dy for dy in range(-30, 31) if hit(b.translate((0, dy, 0)), h) < .01 and max(hit(b.translate((0, dy, z)), h) for z in (4, 12, 24, 40)) < .01]
    R["bin_height_tolerance_mm"] = [min(ok), max(ok)]
    # the spring bumps are meant to press; everything else must be clear
    x = plug_x() + 0.02
    core = h - Manifold.cube((9, 18, 12)).translate((x, -9, -11)) - Manifold.cube((9, 18, 12)).translate((-x - 9, -9, -11))
    R["hood_push_in_without_bumps_mm3"] = max(hit(core.translate((0, 0, z)), pan) for z in np.linspace(0, 14, 29))
    R["bump_press_mm"] = E.bump - E.fit
    L, t = 18 + 6.0, E.plug_t
    R["finger_strain_pct"] = 150 * t * R["bump_press_mm"] / L ** 2
    f = 2500 * 20.8 * t ** 3 * R["bump_press_mm"] / (4 * L ** 3)
    vol = h.volume() * 1.24e-3
    cz = h.to_mesh().vert_properties[:, 2]
    R["finger_force_N_each"] = f
    R["pull_out_grip_N"] = 2 * 0.3 * f
    R["tip_out_force_N"] = vol * 9.81e-3 * 22 / 57        # weight acting 22 mm out, resisted at finger height above the foot
    s = shadow([h, b])
    R["keepout"] = {n: [round(100 * s.intersection(q).area / q.area, 2), round(s.distance(q), 1)] for n, (l, r, bo, to) in KEEPOUT.items() for q in [sbox(l, bo, r, to)]}
    R["depth_mm"] = max(h.bounding_box()[5], b.bounding_box()[5])
    w = E.wall
    cav = printer.footprint(P.can_w - 2 * w, E.z0 + w, E.z1 - w, E.R - w, E.desk + E.floor, E.notch_b)
    R["capacity_l"] = cav.volume() / 1e6
    R["passage_mm"] = [P.outlet_z, round((E.exit_top - P.ramp0 + P.hood_r) * S45, 1)]
    for n, m, up in (("hood", h, (0, 0, -1)), ("bin", b, (0, 1, 0)), ("fit_test", load("easy_fit_test"), (0, 0, -1))):
        a, wd = overhang(m, up)
        R["print_" + n] = {"solid_g_pla": m.volume() * 1.24e-3, "unsupported_mm2": a, "widest_mm": wd}
    print(json.dumps(json.loads(json.dumps(R, default=float), parse_float=lambda v: round(float(v), 2)), indent=1))


def shot(d, out, name, scale=1.0, samples=48):
    from . import scene as S, shots as K
    S.reset(); S.materials(); S.product_materials(False)
    obs = {}

    def add(n, off=(0, 0, 0)):
        o = S.add_stl(n, f"{d}/{n}.stl", S.MAT["hood" if "hood" in n else "canister"])
        o.matrix_world = S.Matrix.Translation(S.wp(*off)) @ S.M
        obs[n] = o
    if name != "parts":
        S.build_printer(cord=True)
        add("easy_hood")
    if name == "installed":
        add("easy_bin"); K.studio()
        S.camera((-520, 120, 1330), (40, -130, 20), lens=78, fstop=9, focus=(40, -120, 50)); w, h, ev = 1600, 1600, .85
    elif name == "pull":
        add("easy_bin", (0, 0, 120)); K.studio()
        S.camera((-640, 270, 1150), (50, -150, 60), lens=74, fstop=10, focus=(50, -130, 90)); w, h, ev = 1600, 1600, .85
    elif name == "vents":
        add("easy_bin"); K.studio(front=260)
        S.camera((80, -130, 2400), (80, -130, 0), ortho=580); w, h, ev = 1920, 1440, .8
    else:
        add("easy_hood", (-70, -60, 0)); add("easy_bin", (50, 0, 0))
        K.studio("D9DADB", fill=.3, key=560, rim=360, side=330, top=420, sheen=420, floor=E.desk)
        c = S.camera((560, 260, -1080), (30, -160, 25), lens=80); K.frame(c, obs.values(), 1600, 1400, .1); w, h, ev = 1600, 1400, 1.2
        S.area("back key", (700, 500, -900), (30, -150, 0), 600, 700)
    S.render(f"{out}/{name}.png", int(w * scale), int(h * scale), samples, exposure=ev)


if __name__ == "__main__":
    c, *a = sys.argv[1:]
    dict(build=build, check=check, shot=lambda d, o, n, s=1, k=48: shot(d, o, n, float(s), int(k)))[c](*a)
