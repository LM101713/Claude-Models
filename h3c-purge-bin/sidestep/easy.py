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
    hw = 1.6                    # hood wall
    z0, z1 = 3.4, 74.0          # the bin backs up against the printer's base lip (2.5 mm proud)
    wall, floor = 1.6, 2.0
    bead, bead_h = 1.4, 3.0     # the rim is thicker, so it is stiff and soft to hold
    R, Rb = 13.0, 6.0
    rim0 = -46.0                # rim height at the hood side; falls at SLOPE like the hood
    notch_b = -146.0            # bottom of the inlet notch
    notch_z = 43.0
    exit_z = 40.4               # the exit is open right up to the inside of the front face: no ledge to catch on
    back_x = 11.0               # back corner cut away so the bin pulls straight out past the lip of the slide
    lip = 8.0                   # slide reaches this far into the bin
    exit_top = -48.0
    # plug: a slim rigid tube plus four long spring fingers that lean outward
    px = 20.4                   # half width of the rigid part: enters any opening wider than 41 mm
    reach = 23.6                # half width across the relaxed springs: still presses in a 46.5 mm opening
    top, foot = 54.0, -54.0     # rigid part is 108 mm tall
    plug_t, plug_in = 1.8, 10.0
    root, tip = 32.0, -5.0      # spring from z = root to its widest point
    fingers = ((-24.4, 10.4), (11.6, 46.4))
    slit = 1.2
    hz0 = 0.3


def plug(z1):
    """Tube that lines the outlet, open at the bottom. It rises straight off the front plate, so it needs no support."""
    x, t, r = E.px, E.plug_t, 8.0
    b = box(-x, x, E.foot, E.top, -E.plug_in, z1).edges("|Z").edges(">Y").fillet(r)
    b = b.cut(box(-x + t, x - t, E.foot - 5, E.top - t, -50, 80).edges("|Z").edges(">Y").fillet(r - t))
    # The chute floor starts right behind the lip and climbs. The feet stop short of it, for any slope up to 70 deg.
    b = b.cut(prism_yz([(-1.2, E.foot - 1), (-1.2, E.foot), (-11.2, E.foot + 27.5), (-40, E.foot + 27.5), (-40, E.foot - 1)], -60, 60))
    # feet are rounded like the lower corners of the outlet, and cradle the hood there
    for s in (-1, 1):
        b = b.cut(poly([(s * (x + 1), E.foot - 1), (s * (x + 1), E.foot + 3), (s * (x - 1.2), E.foot - 1)], -40, 0.2))
    d = E.reach - x
    for s in (-1, 1):
        for y0, y1 in E.fingers:
            b = b.cut(box(*sorted((s * (x - t - 1), s * (x + 1))), y0 - E.slit, y1 + E.slit, -40, E.root))
            pts = [(s * x, E.root + 1), (s * x, E.root), (s * (x + d), E.tip), (s * (x + .3), -E.plug_in), (s * (x - 1.2), -E.plug_in), (s * (x + d - t), E.tip), (s * (x - t), E.root), (s * (x - t), E.root + 1)]
            b = b.union(cq.Workplane("XZ").workplane(offset=-y1).polyline(pts).close().extrude(y1 - y0))
    return b


def hood():
    w = E.hw
    env = hood_solid(0.4, -60, P.hood_z - 0.4, P.hood_R - .4, P.hood_edge - .4)
    h = hood_solid(0, E.hz0, P.hood_z, P.hood_R, P.hood_edge).cut(hood_solid(w, -1, P.hood_z - w, P.hood_R - w, P.hood_edge - w))
    # exit into the bin, open to the back so nothing bridges
    r = P.hood_r
    h = h.cut(poly([(r - 2 * w, P.ramp0 - r + 2 * w), (r + 1, P.ramp0 - r - 1), (r + 1, E.exit_top), (r - 2 * w, E.exit_top)], -1, E.exit_z))
    # slide, carried on past the wall as a lip; its front edge leaves the wall at 45 deg
    t = w / S45
    ramp = lambda a, b, z1: poly([(a, P.ramp0 - a), (b, P.ramp0 - b), (b, P.ramp0 - b - t), (a, P.ramp0 - a - t)], E.hz0, z1)
    h = h.union(ramp(P.hood_l + w / 2, r, P.hood_z - w / 2).intersect(env))
    lip = ramp(r - 1, r + E.lip, E.exit_z)
    lip = lip.cut(cq.Workplane("XZ").workplane(offset=300).polyline([(r - 3, E.exit_z + 1), (r + 37, E.exit_z - 39), (r + 37, 90), (r - 3, 90)]).close().extrude(-600))
    return h.union(lip).union(plug(P.hood_z - w / 2))


def fit_test():
    """The plug alone on a small frame: the quick print that tells you whether the hood will hold."""
    x, z = E.px + 3, E.root + 3
    frame = box(-x, x, E.foot, E.top + 3, z - 1.6, z).cut(box(-E.px + 4, E.px - 4, E.foot + 7, E.top - 5, 0, 60))
    return plug(z - 0.4).union(frame)


def rim(x): return E.rim0 - SLOPE * (x - P.can_l())


def shell(off, y0, y1, R, Rb):
    b = box(P.can_l() + off, P.can_r() - off, y0, y1, E.z0 + off, E.z1 - off)
    return b.edges("|Y").edges(">Z").fillet(R).edges("|Y").edges("<Z").fillet(Rb)


def bin_(logo=False):
    l, r, w = P.can_l(), P.can_r(), E.wall
    k = 5.0 * (1 - S45)
    over = lambda dy: poly([(l - 40, rim(l - 40) + dy), (r + 40, rim(r + 40) + dy), (r + 40, 200), (l - 40, 200)], -50, 150)
    under = lambda dy: poly([(l - 40, rim(l - 40) + dy), (r + 40, rim(r + 40) + dy), (r + 40, -500), (l - 40, -500)], -50, 150)
    o = shell(0, E.desk - k, 0, E.R, E.Rb).faces("<Y").edges().fillet(5.0).cut(box(-400, 400, -500, E.desk, -50, 150))
    c = o.cut(shell(w, E.desk + E.floor, 10, E.R - w, E.Rb - w).faces("<Y").edges().fillet(3.0))
    # rim bead on the inside: its underside leaves the wall at 45 deg, in thin steps
    n = 7
    for i in range(n):
        e = E.bead * (i + 1) / n
        ring = shell(w * .5, -200, 0, E.R - w * .5, E.Rb - w * .5).cut(shell(w + e, -210, 10, E.R - w - e, E.Rb - w - e))
        lo = -E.bead_h - E.bead * 1.25 * (n - i) / n
        c = c.union(ring.cut(under(lo)).cut(over(0.5)))
    c = c.cut(over(0))
    c = c.faces(cq.selectors.DirectionMinMaxSelector(cq.Vector(SLOPE, 1, 0), True)).edges().fillet(1.2)
    c = c.cut(box(l - 1, l + E.back_x, E.notch_b, 100, -5, E.notch_z).edges("|Z").edges("<Y").edges(">X").fillet(6))
    # shallow grip lines on both sides
    for i in range(6):
        for x, s in ((l, -1), (r, 1)):
            c = c.cut(cq.Workplane("XZ").workplane(offset=165).center(x + s * 0.6, 26 + i * 4.8).circle(1.1).extrude(92))
    if logo:
        for p in mark_polys(P.logo_h, (l + r) / 2, P.logo_y):
            c = c.cut(poly(p, E.z1 - 0.6, E.z1 + 5))
    return c


PARTS = {"hood": hood, "bin": bin_, "bin_with_mark": lambda: bin_(True), "fit_test": fit_test}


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
    h, b = load("hood"), load("bin")
    g = printer.build()
    pan = g["panel"] + g["louvre"] + g["screws"] + g["chute"] + g["lip"] + g["bracket"]
    R = {"hood_vs_bin_mm3": hit(h, b), "bin_vs_printer_mm3": hit(b, pan)}
    R["bin_pull_out_mm3"] = max(hit(b.translate((0, 0, z)), h) for z in np.linspace(0, 90, 91))
    # desk level or printer feet off by this much: the bin must still clear the hood and still catch the slide
    ok = [dy for dy in range(-30, 31) if hit(b.translate((0, dy, 0)), h) < .01 and max(hit(b.translate((0, dy, z)), h) for z in (4, 12, 24, 40)) < .01]
    R["bin_height_tolerance_mm"] = [min(ok), max(ok)]
    # rigid part of the plug: drop the four springs, then push it in against the panel, for the likely span of openings
    core = h
    for sx in (-1, 1):
        for y0, y1 in E.fingers:
            core = core - Manifold.cube((8, y1 - y0 + .2, 50)).translate((E.px - 3 if sx > 0 else -E.px - 5, y0 - .1, -12))
    base = g["panel"] + g["louvre"] + g["screws"] + g["lip"] + g["bracket"]
    fits = []
    for rm in (1.4, 1.8, 2.2, 2.6, 3.0, 3.4):                      # liner rim, i.e. clear width 48 - 2 x rim
        for tan in (0.8, 1.28, 2.0, 2.7):                         # slope of the chute floor
            cw, ch = V["outlet_w"] - 2 * rm, V["outlet_h"] - 2 * rm
            block = printer.ex(printer.rr(-30, 30, -66, 66, 3), -40, -1.25) - printer.ex(printer.rr(-cw / 2, cw / 2, -ch / 2, ch / 2, max(V["outlet_r"] - rm, 3)), -60, 1)
            block = block + (printer.ex(printer.rr(-23.9, 23.9, -58.9, 58.9, 7.9), -1.3, 0) - printer.ex(printer.rr(-cw / 2, cw / 2, -ch / 2, ch / 2, max(V["outlet_r"] - rm, 3)), -60, 1))
            fl = printer.pg([(-ch / 2, -1.3), (-ch / 2 + 38 * tan, -39.3), (-ch / 2 - 1, -39.3), (-ch / 2 - 1, -1.3)]).extrude(60).transform(np.array([[0, 0, 1, -30], [1, 0, 0, 0], [0, 1, 0, 0]], float))
            q = base + block + fl
            fits.append((cw, tan, max(hit(core.translate((0, 0, z)), q) for z in np.linspace(0, 13, 14))))
    R["hood_push_in_mm3"] = {f"clear {cw:.1f} mm": max(v for c_, _, v in fits if c_ == cw) for cw in sorted({f[0] for f in fits})}
    L, t, wid = E.root - E.tip, E.plug_t, sum(y1 - y0 for y0, y1 in E.fingers) * 2
    kN = 2500 * wid * t ** 3 / (4 * L ** 3)                       # PLA/PETG bending across layers, all four springs, N/mm
    R["spring"] = {f"clear {cw:.1f} mm": {"press_mm": E.reach - cw / 2, "grip_N": 0.3 * kN * (E.reach - cw / 2), "strain_pct": 150 * t * (E.reach - cw / 2) / L ** 2} for cw in sorted({f[0] for f in fits})}
    vol = h.volume() * 1.24e-3
    R["force_that_could_tip_it_out_N"] = vol * 9.81e-3 * 22 / 57  # weight acting 22 mm out, resisted at spring height above the feet
    s = shadow([h, b])
    R["keepout"] = {n: [round(100 * s.intersection(q).area / q.area, 2), round(s.distance(q), 1)] for n, (l, r, bo, to) in KEEPOUT.items() for q in [sbox(l, bo, r, to)]}
    R["depth_mm"] = max(h.bounding_box()[5], b.bounding_box()[5])
    w = E.wall
    cav = printer.footprint(P.can_w - 2 * w, E.z0 + w, E.z1 - w, E.R - w, E.desk + E.floor, E.notch_b)
    R["capacity_l"] = cav.volume() / 1e6
    R["passage_mm"] = [E.exit_z, round((E.exit_top - P.ramp0 + P.hood_r) * S45, 1)]
    for n, m, up in (("hood", h, (0, 0, -1)), ("bin", b, (0, 1, 0)), ("fit_test", load("fit_test"), (0, 0, -1))):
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
        add("hood")
    if name == "installed":
        add("bin"); K.studio()
        S.camera((-520, 120, 1330), (40, -130, 20), lens=78, fstop=9, focus=(40, -120, 50)); w, h, ev = 1600, 1600, .85
    elif name == "pull":
        add("bin", (0, 0, 120)); K.studio()
        S.camera((-640, 270, 1150), (50, -150, 60), lens=74, fstop=10, focus=(50, -130, 90)); w, h, ev = 1600, 1600, .85
    elif name == "vents":
        add("bin"); K.studio(front=260)
        S.camera((80, -130, 2400), (80, -130, 0), ortho=580); w, h, ev = 1920, 1440, .8
    else:
        add("hood", (-70, -60, 0)); add("bin", (50, 0, 0))
        K.studio("D9DADB", fill=.3, key=560, rim=360, side=330, top=420, sheen=420, floor=E.desk)
        c = S.camera((560, 260, -1080), (30, -160, 25), lens=80); K.frame(c, obs.values(), 1600, 1400, .1); w, h, ev = 1600, 1400, 1.2
        S.area("back key", (700, 500, -900), (30, -150, 0), 600, 700)
    S.render(f"{out}/{name}.png", int(w * scale), int(h * scale), samples, exposure=ev)


if __name__ == "__main__":
    c, *a = sys.argv[1:]
    dict(build=build, check=check, shot=lambda d, o, n, s=1, k=48: shot(d, o, n, float(s), int(k)))[c](*a)
