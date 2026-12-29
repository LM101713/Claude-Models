"""The "body" set: valve covers, block and pan sides, stand mounts, bellhousing, hoses.

    python3.13 v2/looks/body3.py                    # build everything (about a minute)
    python3.13 v2/looks/body3_check.py              # what v2/tools/check_looks.py does not look at (--slice, --neighbours)

Writes asm/ (engine frame), print/ (as it lies on the printer), reg/body.json (the 50) and reg_engine1/body.json (engine #1,
whose block, banks and pan are printed already: taller mounts, no new pan and banks). Pan 40C and bank 03L are the functional
parts of v2/skin/pan2.py and top2.py with cast shapes added on the outside: after a change there, just run this again.
Two ways to make a shape: exact lofts for machined and pressed parts, distance fields for castings (body3_tools.py).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import spec as S  # noqa: E402  (puts tools/, cad/ and the repo folder on the path)

import numpy as np  # noqa: E402
from shapely.geometry import Point, Polygon, box as rect  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import body3_tools as T  # noqa: E402
from skin.params import P  # noqa: E402

ASM, PRINT = os.path.join(HERE, "asm"), os.path.join(HERE, "print")
XA, XB = P.BLOCK_X_MIN, P.BLOCK_X_MAX          # bank A's head, front to rear, bank-local
TOP = P.DECK_DIST + P.HEAD_H                   # 124: top of the head
SEAT = TOP - 1.0                               # floor of the 1 mm recess the cover sits in


def bank(m, b):
    """Bank-local (x along the crank, y to the valley, z along the bore) -> engine. Bank B is bank A's mirror image,
    6.5 mm further forward, exactly like the heads."""
    m = m.rotate((-P.bank_angle_A, 0, 0))
    return m if b == "A" else m.mirror((0, 1, 0)).translate((P.BANK_OFFSET, 0, 0))


def crush(fit, z0, z1, x=0.0, y=0.0):
    """Cutter for a press fit (fits.py): bore with a lead-in at z1, less the crush ribs."""
    c = P.crush[fit]
    r, lead = c["bore"] / 2, P.CRUSH_LEAD
    cut = T.cyl(r, z0, z1 + 0.5, x, y) + T.cyl(r, z1 - lead, z1 + 0.05, x, y, r2=r + lead)
    ribs = [T.cyl(c["rib_r"], z0 - 1, z1 - lead, x + c["rib_centre_r"] * math.cos(a), y + c["rib_centre_r"] * math.sin(a), n=24)
            for a in 2 * np.pi * np.arange(c["n_ribs"]) / c["n_ribs"]]
    return cut - T.union(ribs)


# ---------------------------------------------------------------------------
# 1  valve cover 31S (31F with fins), silver rail 31G under it, oil cap 31C
# ---------------------------------------------------------------------------
# Heights are bank-local z. The rail drops into the head's recess and holds the 4 magnets; the cover is screwed onto it
# from above with real screws, so the two come off the engine together, by hand.
VC = dict(x=(-98.2, 91.7), y=(-30.2, 13.4),    # the body's side walls where they meet the flange
          z0=TOP + 3.3, band=3.4, seat=TOP + 8.3, wall_top=TOP + 10.5, z1=TOP + 29.0,
          run=(12.8, 7.2, 9.5), r=(9.0, 6.5), r_low=5.0, r_top=4.5, flare=1.8,        # run: outboard, valley, ends
          skin=2.4, roof=2.0, side=3.0, flange=2.9, boss=3.6, bolt_out=2.4)
COVER_FINS = False                              # True: the covers with lengthwise grooves and a V8 (31F) take the place of the plain ones (31S)
VC_BOLTS_OUT = np.linspace(-92.5, 86.0, 7)
VC_BOLTS_VAL = np.linspace(-92.5, 86.0, 5)
CAP_AT, PEG = (67.0, -6.0), (9.0, 6.0)         # oil cap: place, and the peg it is pushed onto (fit "boot_9", as today's cap)
MAGNETS = [(x, P.VC_MAGNET_Y) for x in (P.BANK_A_CYL_X[0], P.BANK_A_CYL_X[-1], P.bank_between_x[0], P.bank_between_x[-1])]


def _side(z, run, z0, zw, z1, r1, r2, flare):
    """How far a side wall stands in at height z: flare off the flange, upright foot, shoulder, rounded top edge."""
    th = math.atan2(run, z1 - zw)
    t1, t2 = r1 * math.tan(th / 2), r2 * math.tan((math.pi / 2 - th) / 2)
    za, zb = zw - t1, zw + t1 * math.cos(th)
    zc = z1 - t2 * math.cos(th)
    if z < z0 + flare:
        return -(flare - math.sqrt(max(0.0, flare ** 2 - (z0 + flare - z) ** 2)))
    if z <= za:
        return 0.0
    if z < zb:
        return r1 - math.sqrt(r1 ** 2 - (z - za) ** 2)
    if z <= zc:
        return (z - zw) * math.tan(th)
    return run + t2 - math.sqrt(max(0.0, r2 ** 2 - (z - (z1 - r2)) ** 2))


def _cover_body():
    v = VC
    z0, zw, z1 = v["z0"] + v["band"], v["wall_top"], v["z1"]
    (xa, xb), (ya, yb) = v["x"], v["y"]
    lev = set(np.round(z0 + v["flare"] * (1 - np.cos(np.radians(np.linspace(0, 90, 7)))), 3)) | {z0 + v["flare"] + 0.3}
    for run in v["run"]:
        th = math.atan2(run, z1 - zw)
        t1, t2 = v["r_low"] * math.tan(th / 2), v["r_top"] * math.tan((math.pi / 2 - th) / 2)
        za, zb, zc = zw - t1, zw + t1 * math.cos(th), z1 - t2 * math.cos(th)
        lev |= {za - 0.3, zb + 0.3, zc - 0.3} | set(np.linspace(za, zb, 6))
        a0 = math.asin((zc - (z1 - v["r_top"])) / v["r_top"])
        lev |= {z1 - v["r_top"] * (1 - math.sin(a)) for a in np.linspace(a0, math.pi / 2, 9)}
    lev = sorted(lev)
    lev = [lev[0]] + [b for a, b in zip(lev, lev[1:]) if b - a > 0.012]
    lev[-1] = z1

    def ring(z, extra=0.0):
        o, i, e = (_side(z, run, z0, zw, z1, v["r_low"], v["r_top"], v["flare"]) + extra for run in v["run"])
        k = max(0.0, min(1.0, e / v["run"][2]))
        r = v["r"][0] + (v["r"][1] - v["r"][0]) * k - min(0.0, e) - extra
        return T.rrect(xa + e, xb - e, ya + o, yb - i, r)
    return T.loft([(ring(lev[0]), z0 - 1.0)] + [(ring(z), z) for z in lev] + [(ring(z1, 0.5), z1)])


def _cover_inside():
    """Hollow, with a 45 degree gable under the roof: it prints standing on its flange without any support inside."""
    v = VC
    zw, zr = v["wall_top"], v["z1"] - v["roof"]
    (xa, xb), (ya, yb) = v["x"], v["y"]
    ro, rv, re = v["run"]
    th = [math.atan2(run, v["z1"] - zw) for run in v["run"]]
    side = lambda z, t: max(v["side"], (z - zw) * math.tan(t) + v["skin"] / math.cos(t))  # noqa: E731
    ym, half = (ya + ro + yb - rv) / 2, 3.5
    lo = lambda z: max(ya + side(z, th[0]), ym - half - (zr - z))  # noqa: E731
    hi = lambda z: min(yb - side(z, th[1]), ym + half + (zr - z))  # noqa: E731
    lev = sorted({v["z0"] - 1.0, zr} | set(np.linspace(zw - 4.0, zr, 24)))
    return T.loft([(T.rrect(xa + side(z, th[2]), xb - side(z, th[2]), lo(z), hi(z), 3.0), z) for z in lev])


def cover_bolts():
    (xa, xb), (ya, yb), o = VC["x"], VC["y"], VC["bolt_out"]
    return [(x, ya - o) for x in VC_BOLTS_OUT] + [(x, yb + o) for x in VC_BOLTS_VAL] + [(xa - o, -9.0), (xb + o, -9.0)]


def cover_outline(off=0.0):
    (xa, xb), (ya, yb), f = VC["x"], VC["y"], VC["flange"]
    s = unary_union([Polygon(T.rrect(xa - f, xb + f, ya - f, yb + f, VC["r"][0] + f, 16))] + [Point(q).buffer(VC["boss"], 24) for q in cover_bolts()])
    s = s.buffer(3.0, 24).buffer(-3.0, 24).simplify(0.004)
    if off:
        s = s.buffer(off, 24)
    return T.clean(s.exterior.coords)


def valve_cover(fins=False):
    v = VC
    z0, seat, z1 = v["z0"], v["seat"], v["z1"]
    m = _cover_body() + T.prism(cover_outline(), z0, z0 + v["band"], top=("round", 1.0), bottom=("chamfer", 0.4))
    m += T.union([T.prism(T.circle(v["boss"], x, y), z0 + 1, seat, top=("round", 0.5)) for x, y in cover_bolts()])
    m -= T.union([T.cyl(v["boss"] - 0.05, seat, seat + 30, x, y) for x, y in cover_bolts()])
    m -= _cover_inside()
    m -= T.union([T.cyl(P.hole["M3_CLEAR"] / 2, z0 - 1, seat + 1, x, y, n=32) for x, y in cover_bolts()])
    if fins:                                   # lengthwise grooves and a V8 field: one flat plane at the top, only cut in
        ym, x0, x1, xp = (v["y"][0] + v["run"][0] + v["y"][1] - v["run"][1]) / 2, -83.0, 49.0, -20.0
        g = [T.prism(T.rrect(x0, x1, ym + k * 3.7 - 0.85, ym + k * 3.7 + 0.85, 0.8), z1 - 1.3, z1 + 1) for k in range(-2, 3)]
        field = T.prism(T.rrect(xp - 22, xp + 22, ym - 8.6, ym + 8.6, 3.0), z1 - 0.9, z1 + 1)
        plate = T.prism(T.rrect(xp - 24, xp + 24, ym - 10.6, ym + 10.6, 3.0), z1 - 3, z1) ^ (m + T.box(-90, 60, ym - 9, ym + 9, z1 - 3, z1))
        m = m - T.union(g) + (plate ^ T.box(xp - 24, xp + 24, ym - 9.6, ym + 9.6, z1 - 1.5, z1 + 1)) - field
        from skin import bpyutil as U
        U.reset_scene()
        m += T.from_blender(U.text_mesh("v8", "V8", 14.0, 1.4)).translate((xp, ym, z1 - 0.7))
    x, y = CAP_AT
    m += T.prism(T.circle(12.4, x, y, 96), z1 - 2.5, z1 + 1.0, top=("round", 0.6))
    m += T.prism(T.circle(PEG[0] / 2, x, y, 64), z1, z1 + 1.0 + PEG[1], top=("chamfer", 0.6))
    return m


def oil_cap():
    r, h, z0 = 11.4, 9.2, VC["z1"] + 1.0
    n = 30
    a = np.linspace(0, 2 * np.pi, n * 12, endpoint=False)
    grip = r - 0.35 * (1 - np.clip(1.8 * np.cos(a * n), -1, 1))
    m = T.prism(np.c_[grip * np.cos(a), grip * np.sin(a)], 0.9, h - 0.3) + T.cyl(r - 1.2, 0, 2, n=128)
    m ^= T.turned([(0, 0), (r - 1.2, 0), (r - 1.2, 0.8), (r + 0.2, 2.2), (r + 0.2, h - 1.0), (r - 0.8, h), (0, h)], 128)
    m -= T.turned([(r - 2.6, h - 0.5), (r - 2.0, h - 0.5), (r - 2.0, h + 1), (r - 2.6, h + 1)], 128)      # one turned groove
    c = P.crush["boot_9"]
    ribs = T.union([T.cyl(c["rib_r"], P.CRUSH_LEAD, PEG[1] + 1, c["rib_centre_r"] * math.cos(t), c["rib_centre_r"] * math.sin(t), n=24) for t in np.radians([0, 120, 240])])
    m -= T.cyl(c["bore"] / 2, -1, PEG[1] + 0.4) - ribs
    m -= T.cyl(c["bore"] / 2 + 0.7, -0.01, 0.7, r2=c["bore"] / 2)
    return m.translate((*CAP_AT, z0))


def cover_rail():
    z0, z1, vc = TOP + 0.3, VC["z0"], P.VC
    x0, x1, y0, y1 = XA + vc["x_inset"], XB - vc["x_inset"], vc["y0"], vc["y1"]
    up = T.prism(cover_outline(-0.4), z0, z1, bottom=("chamfer", 0.5))
    low = T.prism(T.rrect(x0, x1, y0, y1, vc["r"]), SEAT, z0 + 0.5, bottom=("chamfer", 0.4))
    hole = Polygon(T.rrect(x0 + 8, x1 - 8, y0 + 8, y1 - 8, 4.0))
    hole = hole.difference(unary_union([rect(x - 5.5, -60, x + 5.5, 60) for x, _ in MAGNETS])).buffer(-2).buffer(2)
    m = up + low - T.slab(hole, SEAT - 1, z1 + 1)
    m -= T.union([crush("magnet_6", -SEAT - P.MAGNET["h"] - P.MAGNET_DEPTH_CLEAR, -SEAT, x, -y).rotate((180, 0, 0)) for x, y in MAGNETS])
    return m - T.union([T.cyl(S.C.M3_SELFTAP / 2, SEAT, z1 + 1, x, y, n=32) for x, y in cover_bolts()])


def cover_screws():
    return T.union([T.screw(8.0).translate((x, y, VC["seat"])) for x, y in cover_bolts()])


# ---------------------------------------------------------------------------
# 3  pan 40C: v2's pan 40B with cast ribs and a scalloped flange on the outside
# ---------------------------------------------------------------------------
LEDGE = P.CASE_FLOOR_Z                          # -32: top of the pan
# Flange bolts. The pan has to come straight down with the headers on, and those reach in to |y| 87.0 between x -96 and -62: no bolt
# there. The skirt is one part, turned end for end for the other side, so there is none at +80 either: only the rib, over the stand mount
PAN_X = [-101.0, -59.0, -36.0, -12.0, 12.0, 36.0, 59.0, 101.0]
RIB_X = sorted(PAN_X + [-80.0, 80.0])           # cast ribs of the pan, and the skirt's webs above them: 21 to 24 mm apart
EAR_Y, EAR_R = 84.9, 3.6                        # bolts stand just outside the old flange (83): the old part is not drilled. Ears end at |y| 88.5
RIB_LINE = [(-31.0, 81.7), (-42.5, 81.7), (-48.0, 82.9), (-57.0, 82.9), (-64.0, 80.9), (-72.0, 75.8), (-80.0, 71.4), (-88.0, 69.0), (-95.0, 67.2), (-99.5, 64.0), (-103.0, 60.0)]


def old_pan():
    """v2's functional pan and its bare outer shape, straight from its own builder, without its three plain level ribs
    (the new ones run up and down)."""
    sys.path.insert(0, os.path.join(S.V2, "skin"))
    import pan2 as PN
    from skin import bpyutil as U
    U.reset_scene()
    P.PAN["rib_z"] = []                        # only in this process
    pan = PN.oil_pan()
    PN.label(pan, "40C", (-40.0, 25.0, PN.ZS), (0, 0, -1), (0, 1, 0), 6.0)     # where 40B has its number, inside under the skin
    return T.from_blender(pan), T.from_blender(PN._outside()), PN


def ledge_plan(x_end, y0):
    """Outline of the flange edge with its ears, round the pan's corners; the black skirt above has the same one."""
    r, xe = P.PAN["r"] + 3.0, P.END_PLATE_OUTER_X + 3.0
    s = Polygon(T.rrect(-xe, xe, -83.0, 83.0, r, 16)).intersection(rect(-x_end, y0, x_end, 200))
    s = unary_union([s.buffer(-1.0).buffer(1.0, 12)] + [Point(x, EAR_Y).buffer(EAR_R, 24) for x in PAN_X])
    return s.buffer(3.0, 24).buffer(-3.0, 24).simplify(0.004)


def _pan_flange():
    """Machined edge: looks like two plates with a dark joint between them."""
    r, xe = P.PAN["r"], P.END_PLATE_OUTER_X
    band = ledge_plan(118.1, 60.0).difference(Polygon(T.rrect(1.3 - xe, xe - 1.3, -78.7, 78.7, r - 1.3, 16)))              # 1.3 mm deep in the wall
    p = T.clean(max(getattr(band, "geoms", [band]), key=lambda g: g.area).exterior.coords)
    rings = [(T.inset(p, i), z) for i, z in ((0.9, -38.0), (0.45, -37.85), (0.12, -37.5), (0.0, -37.1), (0.0, -35.5), (0.6, -35.1), (0.6, -34.9), (0.0, -34.5), (0.0, -32.4), (0.35, -32.0))]
    return T.loft(rings) - T.union([T.cyl(P.hole["M3_CLEAR"] / 2, -40, -30, x, EAR_Y, n=32) for x in PAN_X])


def _pan_ribs():
    """Cast ribs on the +Y side, rooted 1.2 mm deep in the wall."""
    from scipy.interpolate import PchipInterpolator
    from shapely import contains_xy, distance, points
    f = T.Field((-113, 113), (54, 88), (-104.5, -35.5), 0.5)
    prof = Polygon([(40, -32), (83, -32), (83, -38), (80, -38), (80, -60), (64, -76), (64, -96), (58, -102), (40, -102)])      # today's section
    Y, Z = np.meshgrid(f.y[0, :, 0], f.z[0, 0, :], indexing="ij")
    d = distance(prof.boundary, points(Y, Z)).astype(np.float32)
    d[contains_xy(prof, Y, Z)] *= -1
    sec = d[None, :, :]
    line = PchipInterpolator([p[0] for p in RIB_LINE][::-1], [p[1] for p in RIB_LINE][::-1])
    yl = line(np.clip(f.z, -103, -31)).astype(np.float32)
    out = sec
    for x, hw, dy in [(x, 2.9, 0.0) for x in RIB_X]:                          # wide apart: easy to paint, and every extra rib costs about 5 minutes of printing
        lim = yl + dy
        w = np.abs(f.x - x) - hw - 0.12 * np.clip(lim - f.y, 0, 14)
        rib = T.fmax(w, (f.y - lim) * 0.85, min(1.1, hw * 0.7))
        if any(abs(x - xb) < 19.5 for xb in P.STAND["bracket_x"]):         # clear of the stand mounts
            rib = T.fmax(rib, -74.0 - f.z, 1.0)
        out = T.fmin(out, rib, 1.5)
    out = np.maximum(out, np.abs(f.x) - 109.5)                             # stop before the pan's round corners
    out = np.maximum(out, -(sec + 1.2))
    # y 57: stays out of the seat of the floor panel
    return T.cast(out, f).trim_by_plane((0, 0, 1), -102.0).trim_by_plane((0, 0, -1), 37.0).trim_by_plane((0, 1, 0), 57.0)


def _pan_corners():
    """The 45 degree shoulder stops short of the pan's round corners and leaves a flat step there: carried round all four."""
    r, xe, a, b = P.PAN["r"], P.END_PLATE_OUTER_X - 0.04, P.PAN["w"] / 2 + 0.04, P.PAN["w_sump"] / 2 + 0.04
    c = T.loft([(T.rrect(-xe, xe, -b, b, r, 16), -60.0 - (a - b)), (T.rrect(-xe, xe, -a, a, r, 16), -60.0), (T.rrect(-xe, xe, -a, a, r, 16), -58.8)])
    # rooted in the side wall (its inside is at 60.5) and in the front and rear walls (insides at 114.25 and -114.75)
    zone = [T.box(*sorted((s * x, s * 130)), *sorted((t * y, t * 90)), -90, -30) for s in (-1, 1) for t in (-1, 1) for x, y in ((108.6, 62.0), (115.0, 55.0))]
    return c ^ T.union(zone)


CORNER_LINE = [(-31.0, 10.6), (-57.0, 11.0), (-92.0, 10.7), (-96.0, 9.4), (-99.5, 6.0), (-103.0, 2.0)]      # crest of the corner ribs: z, distance from the corner's axis
POCKETS = [[(45.0, -41.0), (55.0, -41.0), (55.0, -92.0), (45.0, -92.0)], [(59.6, -41.0), (72.0, -41.0), (72.0, -57.2), (59.6, -69.6)]]      # |y|, z
POCKET_DEEP = 1.6                               # of the 4 mm thick front wall


def _pan_corner_rib():
    """One rib down the corner at +x, +y. Nothing in front of the pan's front face: the front cover lies on that."""
    from scipy.interpolate import PchipInterpolator
    f = T.Field((103.5, 120.0), (52, 86), (-104.5, -35.5), 0.42)
    r, xc = P.PAN["r"], P.END_PLATE_OUTER_X - P.PAN["r"]
    yc = np.interp(-f.z, [60.0, 76.0], [P.PAN["w"] / 2 - r, P.PAN["w_sump"] / 2 - r]).astype(np.float32)
    dx, dy = f.x - xc, f.y - yc
    wall = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - r + np.maximum(0, -96.0 - f.z)             # distance to today's corner
    line = PchipInterpolator([p[0] for p in CORNER_LINE][::-1], [p[1] for p in CORNER_LINE][::-1])
    a, t = (dx + dy) / math.sqrt(2) - line(np.clip(f.z, -103, -31)).astype(np.float32), np.abs(dx - dy) / math.sqrt(2)
    rib = T.fmax(t - 2.5 - 0.12 * np.clip(-a, 0, 10), a * 0.9, 1.1)
    d = np.maximum(T.fmin(wall, rib, 1.5), -(wall + 1.2))
    d = np.maximum(np.maximum(d, -np.minimum(dx, dy) - 1.0), f.x - (P.END_PLATE_OUTER_X - 0.06))
    return T.cast(d, f).trim_by_plane((0, 0, 1), -102.0).trim_by_plane((0, 0, -1), 37.0)


def _pan_pockets():
    """Shallow cast pockets in the front wall beside the front cover (|y| 45 and more), so the ribs seem to run on round the
    corner. Sides with draft, soft edges; the end that is a ceiling on the printer slopes at 45 degrees."""
    xf, out = P.END_PLATE_OUTER_X, []
    for pts in POCKETS:
        p = Polygon(pts).buffer(-2.6).buffer(2.6, 12)
        p = T.resample(T.clean(p.exterior.coords), 1.5)
        k = np.clip((-60.0 - p[:, 1]) / 30.0, 0, 1) ** 2 if pts[2][1] == pts[3][1] else 0.0 * p[:, 1]      # only a level lower end needs the slope
        ring = lambda o, slope: np.c_[T.inset(p, -o)[:, 0], T.inset(p, -o)[:, 1] - slope * k]  # noqa: E731,B023
        d = POCKET_DEEP
        rings = [(ring(-0.7, 0.0), xf - d), (ring(-0.25, 0.1), xf - d + 0.12), (ring(0.0, 0.4), xf - d + 0.45), (ring(0.25, 1.1), xf - 0.45), (ring(0.5, 1.5), xf - 0.12), (ring(0.9, 1.9), xf + 0.25)]
        c = T.loft(rings).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
        out += [c, c.mirror((0, 1, 0))]
    return T.union(out)


def pan3():
    """(new pan, old pan, old outer shape)"""
    old, hull, PN = old_pan()
    side = _pan_ribs() + _pan_flange()
    c = _pan_corner_rib()
    c = c + c.mirror((0, 1, 0))
    both = side + side.rotate((0, 0, 180)) + _pan_corners() + c + c.mirror((1, 0, 0))
    cut = []                                                               # what must stay open: air slots, mount inserts
    for s in (-1, 1):
        for i in range(PN.VENT_N):
            x = (i - (PN.VENT_N - 1) / 2) * PN.VENT_PITCH
            w = PN.VENT_W / 2 + 0.1                                        # a little wider: only the old part's own faces form the slot
            cut.append(T.box(x - w, x + w, *sorted((s * (PN.VENT_Y[0] - 0.1), s * (PN.VENT_Y[1] + 0.1))), -84.0, -48.0))
        for xb in P.STAND["bracket_x"]:
            for dx in (-8.0, 8.0):
                cut.append(T.frame(T.cyl(P.insert_hole / 2 + 0.6, 0, 14.0, n=128), (xb + dx, s * 57.5, P.STAND["bracket_tab_z"]), (0, s, 0)))
    cut += [T.cyl(3.3, -43.0, -38.0, x, t * EAR_Y) for x in PAN_X for t in (-1, 1)]      # level seats for the screw heads under the flange
    return old + (both - T.union(cut)) - _pan_pockets(), old, hull


def pan_screws():
    """Up through the ears into the skirt, heads hanging under the flange."""
    return T.union([T.screw(12.0).rotate((180, 0, 0)).translate((x, s * EAR_Y, LEDGE - 6.0)) for x in PAN_X for s in (-1, 1)])


# ---------------------------------------------------------------------------
# 2  skirt 40S: a black casting on the pan's wide ledge, in front of the block's plain side wall
# ---------------------------------------------------------------------------
SK = dict(y0=55.2, x=108.5, foot=4.0, wall=(64.2, 61.8), rail=66.5, top=0.0, seat=69.6, bolt_z=-5.8, boss=4.1, col=-23.4)
SKIRT_BOLTS = RIB_X[1:-1]                       # the row facing outwards, one on every web but the last
PLUGS = [-47.5, 0.0, 47.5]                      # core plugs: x
PLUG = dict(z=-18.6, r=6.9, floor=61.0, t=3.6)


def skirt():
    """+Y side; the other side is the same part turned round. Stands on its foot in the print."""
    q = SK
    f = T.Field((-116, 116), (53, 91), (-33, 3), 0.42)
    plan = T.flat(f, ledge_plan(114.0, q["y0"]))
    d = T.fmax(plan, f.z - (LEDGE + q["foot"]), 1.0)
    end = np.abs(f.x) - q["x"]
    yw = q["wall"][1] + (q["wall"][0] - q["wall"][1]) * (-4.0 - f.z) / 24.0
    wall = T.fmax(T.fmax(f.y - yw, end, 3.0), f.z - q["top"], 1.2)
    under = ((f.y - q["rail"]) - (f.z + 4.4)) / math.sqrt(2)               # 45 degree underside: nothing hangs in the print
    rail = T.fmax(T.fmax(T.fmax(f.y - q["rail"], f.z - q["top"], 1.3), under, 1.0), end, 2.5)
    d = T.fmin(T.fmin(d, wall, 2.5), rail, 1.6)
    n = math.hypot(17.0, 25.5)
    slope = ((f.y - 66.5) * 25.5 + (f.z + 1.5) * 17.0) / n
    for x in RIB_X:
        web = T.fmax(np.abs(f.x - x) - 1.5 - 0.05 * np.clip(-slope, 0, 20), slope, 0.9)
        d = T.fmin(d, web, 2.0)
    for x in PAN_X:
        col = T.fmax(np.hypot(f.x - x, f.y - EAR_Y) - EAR_R, f.z - q["col"], 1.3)
        d = T.fmin(d, col, 1.4)
    for x in SKIRT_BOLTS:
        dz = f.z - q["bolt_z"]
        round_ = np.hypot(f.x - x, dz)
        drop = np.where(dz < 0, (np.abs(f.x - x) + np.abs(dz)) / math.sqrt(2), round_)
        d = T.fmin(d, T.fmax(drop - q["boss"], f.y - q["seat"], 0.6), 1.4)
    for x in PLUGS:
        ring = T.fmax(np.hypot(f.x - x, f.z - PLUG["z"]) - PLUG["r"] - 1.8, f.y - (yw + 1.1), 0.7)
        d = T.fmin(d, ring, 1.2)
    d = np.maximum(np.maximum(d, q["y0"] - f.y), plan)                     # nothing sticks out past the foot, not even a fillet
    m = T.cast(d, f).trim_by_plane((0, 0, 1), LEDGE).trim_by_plane((0, 1, 0), q["y0"])
    out = lambda r, y0, y1, x, z, n=48: T.frame(T.cyl(r, 0, y1 - y0, n=n), (x, y0, z), (0, 1, 0))  # noqa: E731
    m -= T.union([out(3.3, q["seat"], 90, x, q["bolt_z"]) + out(S.C.M3_SELFTAP_LYING / 2, q["seat"] - 8.6, 90, x, q["bolt_z"], 32) for x in SKIRT_BOLTS])
    m -= T.union([out(PLUG["r"] + 0.25, PLUG["floor"], 90, x, PLUG["z"], 96) for x in PLUGS])
    return m - T.union([T.cyl(S.C.M3_SELFTAP / 2, LEDGE - 1, LEDGE + 6.6, x, EAR_Y, n=32) + T.cyl(1.9, LEDGE - 1, LEDGE + 0.6, x, EAR_Y, r2=1.2, n=32) for x in PAN_X])


def skirt_screws():
    return T.union([T.frame(T.screw(8.0), (x, s * SK["seat"], SK["bolt_z"]), (0, s, 0)) for x in SKIRT_BOLTS for s in (-1, 1)])


def core_plug():
    """Pressed steel cup as on every cast block: rim, step, flat floor. Glued into its pocket."""
    r, t = PLUG["r"], PLUG["t"]
    return T.turned([(0, 0), (r - 0.4, 0), (r, 0.4), (r, t - 0.5), (r - 0.45, t), (r - 1.0, t - 0.1), (r - 2.3, t - 1.5), (0, t - 1.7)], 96)


def at_plug(x, s):
    return T.frame(core_plug(), (x, s * PLUG["floor"], PLUG["z"]), (0, s, 0))


# ---------------------------------------------------------------------------
# 4  stand mounts 47E (the 50) and 47F (engine #1, 16 mm taller): one part, four times
# ---------------------------------------------------------------------------
MOUNT = dict(foot=((-20.0, 20.0), (70.0, 114.5), 5.0), pad=((-15.0, 15.0), 64.2, 5.0, -77.5), shelf=-97.0,
             base=((-17.0, 17.0), (70.5, 92.5)), web=3.0)


def mount(z_plate):
    """+Y side, centred on x = 0. Foot on the plate, pad on the pan's wall, box pedestal and one gusset between the bolts."""
    q = MOUNT
    (fx0, fx1), (fy0, fy1), ft = q["foot"]
    (px0, px1), yw, pt, zt = q["pad"]
    (bx0, bx1), (by0, by1) = q["base"]
    zf, zs = z_plate + ft, q["shelf"]
    foot = T.prism(T.rrect(fx0, fx1, fy0, fy1, 3.0), z_plate, zf, top=("round", 1.0), bottom=("chamfer", 0.4))
    # pedestal: straight outer face from the shelf to the foot, inner face upright beside the pan, then sloping out
    lev = []
    R = 1.8
    for a in np.radians(np.linspace(0, 90, 6)):
        e = R * (1 - math.sin(a))
        lev.append((T.rrect(bx0 - e, bx1 + e, by0 - e, by1 + e, 2.5 + e), zf + R * (1 - math.cos(a))))
    zk = -103.0
    yo = lambda z: by1 + (80.5 - by1) * (z - zf) / (zs - zf)  # noqa: E731
    hw = lambda z: bx1 + (15.0 - bx1) * (z - zf) / (zs - zf)  # noqa: E731
    lev = [(T.rrect(bx0 - R, bx1 + R, by0 - R, by1 + R, 2.5 + R), zf - 1.5)] + lev
    lev += [(T.rrect(-hw(z), hw(z), y, yo(z), 2.5), z) for z, y in ((zk, yw), (zs - 1.0, yw))]
    for a in np.radians(np.linspace(0, 90, 6)[1:]):
        e = 1.0 - math.cos(a)
        lev.append((T.rrect(-hw(zs) + e, hw(zs) - e, yw, yo(zs) - e, 2.5 - 0.6 * e), zs - 1.0 + math.sin(a)))
    ped = T.loft(lev)
    pad = T.prism(T.rrect(px0, px1, -zt, 104.0, 4.0), yw, yw + pt, top=("round", 1.0))     # drawn flat, stood up below
    pad = pad.transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], float))
    pad = pad.trim_by_plane((0, 0, 1), -103.5)
    # gusset: one straight edge from the top of the pad to the end of the foot
    w = q["web"]
    pts = np.array([(yw + 1.0, zt - 1.5), (yw + pt - 0.4, zt - 1.5), (110.5, zf + 0.6), (110.5, zf - 1.0), (yw + 1.0, zf - 1.0)])
    web = T.prism(T.clean(pts), -w, w, top=("round", 1.2), bottom=("round", 1.2)).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    web -= T.box(-9, 9, -200, yw, -300, 0)
    m = foot + ped + pad + (web - T.box(-9, 9, 0, 70.4, z_plate - 5, zk))
    for dx in (-8.0, 8.0):
        m -= T.frame(T.cyl(P.hole["M3_CLEAR"] / 2, -1, 60, n=32), (dx, yw, P.STAND["bracket_tab_z"]), (0, 1, 0))
        m -= T.frame(T.cyl(3.9, 0, 60), (dx, yw + pt, P.STAND["bracket_tab_z"]), (0, 1, 0))
        m -= T.cyl(P.hole["M3_CLEAR"] / 2, z_plate - 1, zf + 1, dx, P.STAND["foot_y"], n=32)
        m -= T.cyl(4.0, zf, zf + 12, dx, P.STAND["foot_y"])
    return m


def mount_places():
    return [(x, s) for x in P.STAND["bracket_x"] for s in (-1, 1)]


def at_mount(m, x, s):
    return (m if s > 0 else m.mirror((0, 1, 0))).translate((x, 0, 0))


def mount_hardware(z_plate):
    """(screws into the pan with washers, studs from below with washers and nuts)"""
    yw, pt, zf = MOUNT["pad"][1], MOUNT["pad"][2], z_plate + MOUNT["foot"][2]
    a, b, z = [], [], P.STAND["bracket_tab_z"]
    for dx in (-8.0, 8.0):
        a += [T.frame(T.screw(10.0).translate((0, 0, 0.5)) + T.washer(), (dx, yw + pt, z), (0, 1, 0))]
        c = T.washer().translate((0, 0, 0)) + T.nut().translate((0, 0, 0.5)) + T.stud(4.0).translate((0, 0, 1.6))
        b += [c.translate((dx, P.STAND["foot_y"], zf)), T.screw(14.0).rotate((180, 0, 0)).translate((dx, P.STAND["foot_y"], z_plate - P.SCREW_FLOOR))]
    return T.union(a), T.union(b)


# ---------------------------------------------------------------------------
# 5  bellhousing in two castings (ring 42R, ribbed cover 42P) and a turning hub 42H on the rear shaft end
# ---------------------------------------------------------------------------
# Plan coordinates: u to the right seen from behind (engine -y), v = z, w = distance behind the face it stands on.
# The inside is exactly engine #1's bell (the board drawer's door and pull tab live in there), 19 mm deep.
BELL = dict(depth=P.BELL["depth"] - P.BELL["wall"], plate=3.0, rim=5.0, seat=5.8, collar=7.6, open_r=23.0, ear_seat=8.0)
HUB = dict(r=21.2, w0=3.0, w1=20.2, w2=24.2, bolt_r=15.6)
_A = [72, 108, 38, 142, 8, 172]                  # none at the very top: the distributor stands there


def rear(m):
    return m.transform(np.array([[0, 0, -1, -P.END_PLATE_OUTER_X], [-1, 0, 0, 0], [0, 1, 0, 0]], float))


def bell_outline(off):
    """tools/skin/parts/pan._bell_outline: round top, straight legs, `off` mm further in."""
    b = P.BELL
    r, hw, zb = b["r_top"] - off, b["half_w_bot"] - off, b["z_bot"] + off
    t = math.atan2(zb, hw) + math.acos(r / math.hypot(hw, zb))
    a = np.linspace(t, math.pi - t, 65)
    return Polygon(np.vstack([[(hw, zb)], np.c_[r * np.cos(a), r * np.sin(a)], [(-hw, zb)]]))


def _leg(v, off):
    """Point on the right-hand leg of the bell's outline at height v, `off` mm outside it."""
    c = bell_outline(-off).exterior
    q = c.intersection(rect(0, v - 0.01, 90, v + 0.01))
    return (q.bounds[2], v)


def bell_bolts():
    """13 screws that hold the ribbed cover on the ring."""
    pts = [(43.9 * math.cos(math.radians(a)), 43.9 * math.sin(math.radians(a))) for a in _A]
    for v in (-28.0, -59.0):
        u = _leg(v, 0.1)[0]
        pts += [(u, v), (-u, v)]
    return pts + [(59.0, -90.9), (-59.0, -90.9), (0.0, -91.8)]             # 1.2 mm of wall or more between every hole and the inside


def bell_ears():
    """8 cosmetic flange screws between them."""
    # their heads look at you from the side; the screws end inside the flange
    pts = [(46.2 * math.cos(math.radians(a)), 46.2 * math.sin(math.radians(a))) for a in (55, 125, 23, 157)]
    for v in (-43.5, -74.0):
        u = _leg(v, 2.2)[0]
        pts += [(u, v), (-u, v)]
    return pts


def bell_ring():
    q = BELL
    f = T.Field((-71, 71), (-101, 53), (-1.5, 21.0), 0.5)
    d = T.flat(f, bell_outline(0.0).buffer(-6.0).buffer(6.0, 24))
    lip = T.fmax(d - 4.0, f.y - 46.3, 2.0)                                 # flat at the top: 1.7 mm of air to the distributor's foot
    m = T.fmin(T.fmax(d, f.z - 25.0), T.fmax(lip, f.z - 4.5, 1.1), 2.2)
    for u, v in bell_bolts():
        m = T.fmin(m, np.hypot(f.x - u, f.y - v) - 4.0, 1.6)
    for u, v in bell_ears():
        m = T.fmin(m, T.fmax(np.hypot(f.x - u, f.y - v) - 3.8, f.z - q["ear_seat"], 0.7), 1.6)
    m = T.cast(m, f).trim_by_plane((0, 0, 1), 0.0).trim_by_plane((0, 0, -1), -q["depth"])
    inner = bell_outline(P.BELL["wall"])
    m -= T.slab(inner, -1, 25)
    # three posts with the magnets, tied to the wall by a rib (they used to hang from the back wall)
    r = P.COVER_PILLAR_R
    ribs = [rect(-1.4, 27, 1.4, 42.5), rect(27, -19.4, 48, -16.6), rect(-48, -19.4, -27, -16.6)]
    posts = unary_union([Point(-y, z).buffer(r, 32) for y, z in P.COVER_MAGNETS] + ribs).buffer(1.2).buffer(-1.2)
    m += T.slab(posts.intersection(bell_outline(1.0)), 0, q["depth"])
    dp = P.MAGNET["h"] + P.MAGNET_DEPTH_CLEAR
    m -= T.union([crush("magnet_6_thin", -dp, 0.0, -y, -z).rotate((180, 0, 0)) for y, z in P.COVER_MAGNETS])
    m -= T.union([T.cyl(3.2, q["ear_seat"], 40, u, v) + T.cyl(S.C.M3_SELFTAP / 2, -1, 12, u, v, n=32) for u, v in bell_ears()])
    return m - T.union([T.cyl(S.C.M3_SELFTAP / 2, q["depth"] - 7.0, 30, u, v, n=32) for u, v in bell_bolts()])


def bell_cover():
    q = BELL
    w0 = q["depth"]
    f = T.Field((-71, 71), (-101, 53), (w0 - 1.5, w0 + 9.5), 0.45)
    plan = unary_union([bell_outline(0.0).buffer(-6.0).buffer(6.0, 24)] + [Point(b).buffer(4.3, 24) for b in bell_bolts()]).buffer(2.5).buffer(-2.5)
    d, w = T.flat(f, plan), f.z - w0
    m = T.fmin(T.fmax(d, w - q["plate"], 1.0), T.fmax(np.maximum(d, -(d + 3.6)), w - q["rim"], 0.9), 1.8)
    R = np.hypot(f.x, f.y)
    m = T.fmin(m, T.fmax(np.abs(R - 25.4) - 2.4, w - q["collar"], 1.0), 2.4)
    for u, v in bell_bolts():
        n = math.hypot(u, v)
        rib = T.strip(f, (u * 25 / n, v * 25 / n), (u, v), 1.3) - 0.10 * np.clip(6.2 - w, 0, 4)
        m = T.fmin(m, T.fmax(rib, w - 6.4, 0.9), 1.8)
        m = T.fmin(m, T.fmax(np.hypot(f.x - u, f.y - v) - 4.2, w - q["seat"], 0.6), 1.4)
    arc = T.fmax(np.maximum(np.abs(R - 49.0) - 1.3 - 0.10 * np.clip(5.0 - w, 0, 3), f.y + 14.0), w - 5.2, 0.9)       # the round bell inside the square legs (one arc only: with two it looked like a spider web)
    m = T.fmin(m, T.fmax(arc, d + 1.0), 1.6)
    m = T.cast(m, f).trim_by_plane((0, 0, 1), w0)
    m -= T.cyl(q["open_r"], w0 - 2, w0 + 20, n=128) + T.cyl(q["open_r"] + 1.0, w0 + q["collar"] - 1.0, w0 + q["collar"] + 0.2, r2=q["open_r"] + 2.2, n=128)
    return m - T.union([T.cyl(P.hole["M3_CLEAR"] / 2, w0 - 1, w0 + 20, u, v, n=32) + T.cyl(3.25, w0 + q["seat"], w0 + 20, u, v) for u, v in bell_bolts()])


def bell_screws():
    a = [T.screw(10.0).translate((u, v, BELL["depth"] + BELL["seat"])) for u, v in bell_bolts()]
    return T.union(a), T.union([T.screw(8.0).translate((u, v, BELL["ear_seat"])) for u, v in bell_ears()])


def rear_hub():
    """Turns with the crank. Same D bore as the damper in front (fits.py "dpin_shaft"), closed at the shaft's end, so it
    can only go on as far as it should. Prints face down; the bore is a standing hole."""
    q, c = HUB, P.crush["dpin_shaft"]
    n = 52
    a = np.linspace(0, 2 * np.pi, n * 10, endpoint=False)
    g = q["r"] - 0.65 * (1 - np.clip(1.9 * np.cos(a * n), -1, 1))
    disc = T.prism(np.c_[g * np.cos(a), g * np.sin(a)], q["w1"], q["w2"])
    disc ^= T.turned([(0, q["w1"]), (q["r"] - 1.2, q["w1"]), (q["r"] + 0.1, q["w1"] + 1.3), (q["r"] + 0.1, q["w2"] - 0.8), (q["r"] - 0.8, q["w2"]), (0, q["w2"])], 128)
    m = disc + T.cyl(8.5, q["w0"], q["w1"] + 1, n=96) + T.cyl(8.5, q["w1"] - 3.0, q["w1"] + 0.01, r2=11.5, n=96)
    m -= T.cyl(5.0, q["w2"] - 1.4, 40) + T.turned([(9.4, q["w2"] - 0.9), (10.6, q["w2"] - 0.9), (10.6, 40), (9.4, 40)], 128)
    we = -P.END_PLATE_OUTER_X + 136.45                                     # the shaft ends here
    flat_ = P.SHAFT_D / 2 - P.SHAFT_FLAT_DEPTH + 0.05 + P.HOLE_COMP / 2
    r = c["bore"] / 2
    bore = T.cyl(r, -1, we, n=128) + T.cyl(r + 0.8, q["w0"] - 0.01, q["w0"] + 0.8, r2=r, n=128)
    bore -= T.union([T.cyl(c["rib_r"], we - 9.0, we + 1, c["rib_centre_r"] * math.sin(t), c["rib_centre_r"] * math.cos(t), n=24) for t in np.radians([125, 235])])
    bore -= T.box(-9, 9, flat_, 9, -5, 40)
    m -= bore.rotate((0, 0, -135.0))                                       # flat towards engine (-y, -z) at crank angle 0, as on the shaft
    return m - T.union([T.cyl(S.C.M3_SELFTAP / 2, 10, 40, q["bolt_r"] * math.cos(t), q["bolt_r"] * math.sin(t), n=32) for t in np.radians(np.arange(0, 360, 60))])


def hub_screws():
    q = HUB
    return T.union([T.screw(6.0).translate((q["bolt_r"] * math.cos(t), q["bolt_r"] * math.sin(t), q["w2"])) for t in np.radians(np.arange(0, 360, 60))])


# ---------------------------------------------------------------------------
# 2  bank 03L: the closed bank of the 50 (03C) with cast shapes on its outboard wall and its two ends
# ---------------------------------------------------------------------------
X_RIB = list(P.bank_between_x) + [XB - 4.8, XA + 4.8]
OUT_BOLTS = [(x, 66.0) for x in P.bank_between_x[:2]] + [(XB - 4.8, 66.0)]
EYE_SEAT = 6.0 - 1.85                                                      # screw seat in a hose eye above the eye's foot (HOSE: eye_t - sink)
END_BOLTS = [(-27.0, 79.0), (31.0, 79.0), (-27.0, 50.0)]                  # y', z' on the local -x end (front of bank B, rear of bank A)
HOSE_END, HOSE_SIDE = (22.0, 60.0), (P.bank_between_x[2], 60.0)           # where the hose's two eyes are screwed on
HOSE_LIFT = (1.3, 6.2)                                                    # height of their two bosses above the old faces


def on_face(m, face):
    """Plan (a, b = z', height h) -> bank-local. Faces: out (a = x), +x (a = y'), -x (a = -y')."""
    t = {"out": [[1, 0, 0, 0], [0, 0, -1, P.BLOCK_Y_OUT], [0, 1, 0, 0]], "+x": [[0, 0, 1, XB], [1, 0, 0, 0], [0, 1, 0, 0]], "-x": [[0, 0, -1, XA], [-1, 0, 0, 0], [0, 1, 0, 0]]}[face]
    return m.transform(np.array(t, float))


def old_bank():
    """The functional bank of the 50 (03C), straight from its own builder."""
    sys.path.insert(0, os.path.join(S.V2, "skin"))
    import top2 as TP
    from skin import bpyutil as U, engrave as EN
    U.reset_scene()
    bk = TP.bank()
    EN.engrave(bk, "03L", ((-61.0, 31.5, P.FACE_DIST), (0, 0, -1), (-1, 0, 0), 3.5))      # on the foot, hidden by the block
    return T.from_blender(bk)


def _bank_side():
    f = T.Field((XA - 1.5, XB + 1.5), (38.5, 89.5), (-2.0, 8.5), 0.42)
    d = f.z + 1.0
    for x in P.BANK_A_CYL_X:                                              # water jacket: it follows the cylinders
        barrel = np.hypot(f.x - x, f.z + 25.5) - 30.0
        d = T.fmin(d, T.fmax(barrel, np.maximum(47.0 - f.y, f.y - 80.5), 3.5), 2.0)
    for x in X_RIB:
        d = T.fmin(d, T.fmax(np.maximum(np.abs(f.x - x) - 2.2 - 0.12 * np.clip(3 - f.z, 0, 4), np.maximum(42.5 - f.y, f.y - 84.0)), f.z - 2.8, 0.9), 1.6)
    for x, b in OUT_BOLTS:
        d = T.fmin(d, T.fmax(np.hypot(f.x - x, f.y - b) - 4.2, f.z - 3.0, 0.6), 1.6)
    x, b = HOSE_SIDE
    d = T.fmin(d, T.fmax(np.hypot(f.x - x, f.y - b) - 5.4, f.z - HOSE_LIFT[1], 0.6), 1.6)
    d = np.maximum(T.carry45(d, 6.5 / f.h), f.z + f.y - 87.7)              # 45 degrees under everything, nothing at the bed face
    d = np.maximum(d, T.flat(f, rect(XA + 3.1, 40.7, XB - 3.1, 87.3)))      # only on the flat of the face: round corners, deck and foot untouched
    return T.cast(d, f).trim_by_plane((0, 0, 1), -0.6)


def _bank_end(eye):
    f = T.Field((-39.5, 39.5), (38.5, 89.5), (-2.0, 6.0), 0.42)
    y0, y1 = (P.BLOCK_Y_OUT, P.BLOCK_Y_VALLEY)
    s = -1.0 if eye else 1.0                                               # the -x face is drawn mirrored
    a0, a1 = sorted((s * y0, s * y1))
    # the corner in the valley stays bare: the distributor's foot stands there
    plan = Polygon(T.rrect(a0 + 3.6, a1 - 3.6, 41.4, 86.2, 4.0)).intersection(Polygon([(-s * 60, 24 - 60), (s * 80, 24 + 80), (-s * 60, 24 + 80)]))
    edge = T.flat(f, plan.buffer(-4).buffer(4, 24))
    d = f.z + 1.0
    d = T.fmin(d, T.fmax(np.maximum(edge, -(edge + 3.0)), f.z - 2.0, 0.8), 1.4)
    for a, b in ((-27.0, 79.0), (2.0, 84.0), (31.0, 79.0)):                # from the main bearing up to the head bolts
        d = T.fmin(d, T.fmax(np.maximum(T.strip(f, (2.0 * s, 38.0), (a * s, b), 1.4) - 0.12 * np.clip(2 - f.z, 0, 3), edge), f.z - 2.0, 0.8), 1.4)
    for a, b in END_BOLTS:
        d = T.fmin(d, T.fmax(np.hypot(f.x - a * s, f.y - b) - 4.2, f.z - 3.0, 0.6), 1.5)
    if eye:
        d = T.fmin(d, T.fmax(np.hypot(f.x - HOSE_END[0] * s, f.y - HOSE_END[1]) - 5.4, f.z - HOSE_LIFT[0], 0.5), 1.4)
    d = np.maximum(T.carry45(d, 4.0 / f.h), f.z + f.y - 87.7)
    d = np.maximum(d, T.flat(f, rect(a0 + 3.1, 40.7, a1 - 3.1, 87.3)))
    return T.cast(d, f).trim_by_plane((0, 0, 1), -0.6)


def bank_pilots():
    """Screw holes for the cosmetic bolts and the hose eyes: (a, b, face, seat height, screw length)."""
    out = [(x, b, "out", 3.0, 6.0) for x, b in OUT_BOLTS] + [(-a, b, "-x", 3.0, 6.0) for a, b in END_BOLTS]
    return out + [(*HOSE_SIDE, "out", HOSE_LIFT[1] + EYE_SEAT, 10.0), (-HOSE_END[0], HOSE_END[1], "-x", HOSE_LIFT[0] + EYE_SEAT, 8.0)]


def _drill(grow=0.0):
    r = S.C.M3_SELFTAP_LYING / 2 + grow
    return T.union([on_face(T.cyl(r, seat - ln - 0.5 - grow, 12, a, b, n=32), face) for a, b, face, seat, ln in bank_pilots()])


def bank3():
    old = old_bank()
    new = on_face(_bank_side(), "out") + on_face(_bank_end(False), "+x") + on_face(_bank_end(True), "-x")
    flat_ = [on_face(T.cyl(3.4, seat, 12, a, b), face) for a, b, face, seat, ln in bank_pilots()[:-2]]         # level seats under heads and eyes
    flat_ += [on_face(T.cyl(5.9, seat - EYE_SEAT, 12, a, b), face) for a, b, face, seat, ln in bank_pilots()[-2:]]
    o, ax, _ = _hose_places()[0]                                           # room for the fitting and the hose across the ribs of the end face
    flat_ += [T.frame(T.cyl(5.3, -34.0, 13.4), o, ax)]
    o, ax, _ = _hose_places()[1]
    flat_ += [T.frame(T.cyl(5.2, -12.0, 13.4), o, ax), hose(0.6)]
    return old + (new - T.union(flat_)) - _drill(), old


def bank_screws():
    return T.union([on_face(T.screw(ln).translate((a, b, seat)), face) for a, b, face, seat, ln in bank_pilots()[:len(OUT_BOLTS) + len(END_BOLTS)]])


def bank_turned(m, b):
    """Both banks are the same part: bank B is bank A turned round (cad/block.to_bank)."""
    return m.rotate((-P.bank_angle_A, 0, 0)) if b == "A" else m.rotate((0, 0, 180)).rotate((-P.bank_angle_B, 0, 0))


# ---------------------------------------------------------------------------
# 6  hose: 6 mm braided sleeve over soft tube, an eye with a hexagon at each end, one real M3 through each eye
# ---------------------------------------------------------------------------
# Sizes are set by the 10 mm in front of bank B: the thickest thing (ferrule, screw head) ends 1.5 mm behind x 118.25, where the front set begins
HOSE = dict(r=2.75, socket=7.5, eye=17.2, eye_t=6.0, sink=1.85, ferrule=4.15)


def hose_eye():
    """Fitting along +Z: hose goes in at z = 0, eye centre at z = 17.2, its screw along +Y."""
    q = HOSE
    f, h, t = q["ferrule"], q["r"] + 0.2, q["eye_t"] / 2
    m = T.turned([(0, 0), (f - 0.4, 0), (f, 0.5), (f, 7.6), (f - 0.4, 8.0), (3.3, 8.2), (3.3, 13.4), (0, 13.4)], 64)
    hexa = T.cyl(4.0 / math.cos(math.pi / 6), 8.8, 12.6, n=6) ^ T.turned([(0, 8.8), (4.0, 8.8), (4.62, 9.3), (4.62, 12.1), (4.0, 12.6), (0, 12.6)], 64)
    eye = T.frame(T.prism(T.circle(5.4, n=64), -t, t, top=("round", 0.7), bottom=("round", 0.7)), (0, 0, q["eye"]), (0, 1, 0))
    m = m + hexa + eye
    m -= T.cyl(h, -1, q["socket"], n=48) + T.cyl(h, q["socket"] - 0.01, q["socket"] + 2.2, r2=0.8, n=48)      # pointed roof: nothing to bridge
    hole = T.cyl(P.hole["M3_CLEAR"] / 2, -9, 9, n=32) + T.cyl(3.0, t - q["sink"], 9)
    return m - T.frame(hole, (0, 0, q["eye"]), (0, 1, 0))


def _hose_places():
    """(origin, axis, screw direction) of both fittings, bank-local."""
    q = HOSE
    a, b = HOSE_END
    p1 = np.array([XA - HOSE_LIFT[0] - q["eye_t"] / 2, a, b])
    p2 = np.array([HOSE_SIDE[0], P.BLOCK_Y_OUT - HOSE_LIFT[1] - q["eye_t"] / 2, HOSE_SIDE[1]])
    return [(p1 + np.array([0, -q["eye"], 0]), (0, 1, 0), (-1, 0, 0)), (p2 + np.array([-q["eye"], 0, 0]), (1, 0, 0), (0, -1, 0))]


def hose_spacers():
    """Engine #1 only: its banks are printed and have no bosses, so two small rings are glued on and take the eyes' place."""
    side = HOSE_LIFT[1] - 1.55                                             # stands on the plain rib there, 1.55 proud at this height
    out = [T.cyl(5.4, 0, h) - T.cyl(S.C.M3_SELFTAP / 2, -1, h + 1, n=32) for h in (HOSE_LIFT[0], side)]
    return [out[0] - T.box(3.7, 9, -9, 9, -1, 9), out[1] - T.box(-9, -3.7, -9, 9, -1, 9)]        # flat on the side of the hexagon


def hose_fittings():
    out = []
    for o, ax, n in _hose_places():
        out.append(T.frame(hose_eye(), o, ax, np.cross(n, ax)))            # local +Y = the screw's direction outwards
    return out


def hose_screws(front=8.0, side=10.0):
    out = []
    for (o, ax, n), ln in zip(_hose_places(), (front, side)):
        c = o + np.asarray(ax) * HOSE["eye"] + np.asarray(n) * (HOSE["eye_t"] / 2 - HOSE["sink"])
        out.append(T.frame(T.screw(ln), c, n))
    return T.union(out)


def hose(grow=None):
    """Straight in both sockets, one easy bend round the corner of the bank. grow: a plain tube that much thicker."""
    from skin import bpyutil as U
    (o1, a1, _), (o2, a2, _) = _hose_places()
    a1, a2, t = np.array(a1, float), np.array(a2, float), HOSE["socket"] - 0.4
    corner = np.array([o1[0], o2[1], (o1[2] + o2[2]) / 2 - 1.5])
    pts, _ = U.rounded_path([o1 + a1 * t, o1 - a1 * 3.0, corner, o2 - a2 * 3.0, o2 + a2 * t], [60.0, 15.0, 60.0], n=10)
    return T.braid(pts, HOSE["r"]) if grow is None else T.braid(pts, HOSE["r"] + grow, relief=0.0, step=1.5, n=32)


# ---------------------------------------------------------------------------
# everything together: files, registry
# ---------------------------------------------------------------------------
SCREW_PRICE, NUT_PRICE, WASHER_PRICE = 0.03, 0.02, 0.01                    # dollars, stainless, bags of 100 or more
E1 = os.path.join(HERE, "reg_engine1", "body.json")                        # the same set for engine #1 (its printed block, banks and pan stay)
FACE_DOWN = lambda m: m.rotate((180, 0, 0))  # noqa: E731


def one(m, limit=2.0):
    """The part without crumbs: booleans of castings can leave a grain of a few hundredths of a mm3."""
    b = sorted(m.decompose(), key=lambda q: -abs(q.volume()))
    crumbs = sum(abs(q.volume()) for q in b[1:])
    if crumbs > limit:
        raise ValueError(f"{len(b)} bodies, {crumbs:.1f} mm3 loose")
    return b[0]


def printed():
    """Every printed part once: name -> (solid, how it lies on the printer, settings)."""
    ln = lambda q: dict(material="ASA", layer=0.2, walls=3, infill=15, brim=0, supports="none", **q)  # noqa: E731
    pan, bnk = pan3()[0], bank3()[0]
    cov, fin = one(valve_cover()), one(valve_cover(True))
    flip = lambda m: m.mirror((0, 1, 0)).rotate((0, 0, 180))  # noqa: E731   (left hand part)
    return {
        "31S_valve_cover": (cov, None, ln(dict(qty=int(not COVER_FINS), note="flange down; top layers 0.12 (adaptive) for the rounded edge"))),
        "31SB_valve_cover": (flip(cov), None, ln(dict(qty=int(not COVER_FINS), note="mirror image for bank B"))),
        "31F_valve_cover_fins": (fin, None, ln(dict(qty=int(COVER_FINS), note="option: fins and V8, flange down"))),
        "31FB_valve_cover_fins": (flip(fin), None, ln(dict(qty=int(COVER_FINS), note="option, mirror image for bank B"))),
        "31G_cover_rail": (one(cover_rail()), FACE_DOWN, ln(dict(qty=2, note="magnet pockets up"))),
        "31C_oil_cap": (one(oil_cap()), None, ln(dict(qty=2, note="top up; top surface pattern: concentric (looks turned)"))),
        "40C_oil_pan": (one(pan), FACE_DOWN, {**ln(dict(qty=1, note="skin down, as 40B")), "walls": 4, "brim": 8}),
        "40S_block_skirt": (one(skirt()), None, ln(dict(qty=2, note="foot down; both sides are the same part"))),
        "40P_core_plug": (one(core_plug()), None, ln(dict(qty=6, note="flat side down"))),
        "47E_stand_mount": (one(mount(S.STAND_Z_TOP)), None, {**ln(dict(qty=4, note="foot down")), "walls": 4, "infill": 25}),
        "47F_stand_mount_engine1": (one(mount(-148.0)), None, {**ln(dict(qty=0, note="engine #1: 16 mm taller, foot down")), "walls": 4, "infill": 25}),
        "42R_bell_ring": (one(bell_ring()), None, ln(dict(qty=1, note="flange down"))),
        "42P_bell_cover": (one(bell_cover()), None, ln(dict(qty=1, note="flat inner face down, ribs up"))),
        "42H_rear_hub": (one(rear_hub()), FACE_DOWN, {**ln(dict(qty=1, note="visible face down on the textured plate")), "walls": 4, "infill": 25}),
        "03L_cylinder_bank": (one(bnk), FACE_DOWN, {**ln(dict(qty=2, note="deck down, as 03C")), "walls": 4, "brim": 8}),
        "50S1_hose_spacer_engine1": (hose_spacers()[0], None, ln(dict(qty=0, note="engine #1 only, 2 pieces, glued"))),
        "50S2_hose_spacer_engine1": (hose_spacers()[1], None, ln(dict(qty=0, note="engine #1 only, 2 pieces, glued"))),
        "50E_hose_end": (one(hose_eye()), None, {**ln(dict(qty=4, note="standing on the open end")), "brim": 3}),
    }


def build():
    pr = printed()
    for no, (m, turn, how) in pr.items():
        n, v = T.save(T.lay(m, turn), os.path.join(PRINT, no + ".stl"))
        print(f"print/{no:26s} {n:7d} triangles {v:7.1f} cm3", flush=True)
    part = lambda no: pr[no][0]  # noqa: E731
    regs = {"50": [], "1": []}

    def add(name, m, mat, no, title, on=("50", "1"), way=None, order=20, price=None, **kw):
        n, v = T.save(m, os.path.join(ASM, name + ".stl"))
        how = pr[no][2] if no in pr else {}
        e = dict(name=name.replace("_e1", ""), file=name + ".stl", mat=mat, partno=no.split("_")[0], title=title, print=no + ".stl" if no in pr else None, order=order, **how, **kw)
        if no in pr:
            e["qty"] = 1
        if price is not None:
            e["price"] = round(price, 2)
        if way:
            e["way"] = way
        for k in on:
            regs[k].append(e)
    m3 = lambda n: n * SCREW_PRICE  # noqa: E731
    # 1 valve covers
    for b in "AB":
        w, B = (0.0, -1.0 if b == "A" else 1.0, 1.0), "" if b == "A" else "B"
        add(f"cover_rail_{b}", bank(part("31G_cover_rail"), b), "machined", "31G_cover_rail", "cover rail", way=w)
        no = f"31F{B}_valve_cover_fins" if COVER_FINS else f"31S{B}_valve_cover"
        add(f"valve_cover_{b}", bank(part("31F_valve_cover_fins" if COVER_FINS else "31S_valve_cover"), b), "black_satin", no, "valve cover", way=w)
        add(f"oil_cap_{b}", bank(part("31C_oil_cap"), b), "black_satin", "31C_oil_cap", "oil cap", way=w, press={"valve_cover": 12.0})
        add(f"cover_bolts_{b}", bank(cover_screws(), b), "steel", "H", "14 x M3 x 8", way=w, price=m3(14))
        T.save(bank(part("31F_valve_cover_fins"), b), os.path.join(ASM, f"option_fins_{b}.stl"))                # for the picture only
    # 3 pan and 2 skirts on its ledge
    add("pan", part("40C_oil_pan"), "cast_silver", "40C_oil_pan", "oil pan with cast ribs", on=("50",), press={"motor": 10.0})      # the motor sits flat on its bulkhead, as in 40B
    regs["50"].append(dict(name="pan_panel", file="v2/parts/asm/pan_panel.stl", mat="black_satin", partno="41B", title="floor panel, unchanged", print=None))
    for b in "AB":
        sk = part("40S_block_skirt") if b == "B" else part("40S_block_skirt").rotate((0, 0, 180))
        add(f"skirt_{b}", sk, "black_cast", "40S_block_skirt", "block skirt")
    for i, x in enumerate(PLUGS):
        for t in (-1, 1):
            add(f"core_plug_{'A' if t < 0 else 'B'}{i + 1}", at_plug(x, t), "machined", "40P_core_plug", "core plug")
    add("skirt_bolts", skirt_screws(), "steel", "H", "16 x M3 x 8", price=m3(16))
    add("pan_bolts", pan_screws(), "steel", "H", "16 x M3 x 12, from below through the pan's flange into the skirts", on=("50",), price=m3(16))
    # 4 mounts
    for z, tail, no, on in ((S.STAND_Z_TOP, "", "47E_stand_mount", ("50",)), (-148.0, "_e1", "47F_stand_mount_engine1", ("1",))):
        for x, t in mount_places():
            add(f"mount_{'L' if t > 0 else 'R'}{x:+.0f}{tail}", at_mount(part(no), x, t), "black_satin", no, "stand mount", on=on)
        h1, h2 = mount_hardware(z)
        add("mount_screws" + tail, T.union([at_mount(h1, x, t) for x, t in mount_places()]), "steel", "H", "8 x M3 x 10 with washers, into the pan's inserts", on=on, price=8 * (SCREW_PRICE + WASHER_PRICE))
        add("mount_studs" + tail, T.union([at_mount(h2, x, t) for x, t in mount_places()]), "steel", "H", "8 x M3 x 14 from below, washer and nut", on=on, price=8 * (SCREW_PRICE + WASHER_PRICE + NUT_PRICE))
    # 5 bellhousing
    a, c = bell_screws()
    back = (-1, 0, 0)
    add("rear_hub", rear(part("42H_rear_hub")), "black_satin", "42H_rear_hub", "turning hub on the rear shaft end", way=back, order=30, turns=True, press={"main_shaft_rear": 8.0})
    add("hub_screws", rear(hub_screws()), "steel", "H", "6 x M3 x 6", way=back, order=30, turns=True, price=m3(6))
    add("bell_ring", rear(part("42R_bell_ring")), "cast_silver", "42R_bell_ring", "bellhousing ring", way=back, order=31)
    add("bell_cover", rear(part("42P_bell_cover")), "cast_silver", "42P_bell_cover", "ribbed bellhousing cover", way=back, order=31)
    add("bell_bolts", rear(a), "steel", "H", "13 x M3 x 10", way=back, order=31, price=m3(13))
    add("bell_flange_bolts", rear(c), "steel", "H", "8 x M3 x 8", way=back, order=31, price=m3(8))
    # 2 banks, 6 hoses
    for b in "AB":
        add(f"bank_{b}", bank_turned(part("03L_cylinder_bank"), b), "black_cast", "03L_cylinder_bank", "cylinder bank, cast outside", on=("50",))
        add(f"bank_bolts_{b}", bank_turned(bank_screws(), b), "steel", "H", "6 x M3 x 6", on=("50",), price=m3(6))
        add(f"hose_{b}", bank_turned(hose(), b), "braid", "H", "braided hose, 6 mm sleeve over 4 mm soft tube, 100 mm", price=0.25)
        for k, f in enumerate(hose_fittings()):
            add(f"hose_end_{b}{k + 1}", bank_turned(f, b), "machined", "50E_hose_end", "hose end")
        r1, r2 = on_face(hose_spacers()[0].translate((-HOSE_END[0], HOSE_END[1], 0)), "-x"), on_face(hose_spacers()[1].translate((*HOSE_SIDE, 1.55)), "out")
        add(f"hose_spacer_{b}1", bank_turned(r1, b), "black_cast", "50S1_hose_spacer_engine1", "hose spacer, glued", on=("1",))
        add(f"hose_spacer_{b}2", bank_turned(r2, b), "black_cast", "50S2_hose_spacer_engine1", "hose spacer, glued", on=("1",), press={"bank_": 5.0})
        add(f"hose_screws_{b}", bank_turned(hose_screws(), b), "steel", "H", "M3 x 8 in front, M3 x 10 at the side", on=("50",), price=m3(2))
        add(f"hose_screws_{b}_e1", bank_turned(hose_screws(5.0, 8.0), b), "steel", "H", "M3 x 5 (this eye is glued) and M3 x 8", on=("1",), price=m3(2))
    gone = ["valve_cover", "oil_cap", "bracket", "bellhousing"]
    for path, k, g in ((os.path.join(HERE, "reg", "body.json"), "50", gone + ["pan", "bank_"]), (E1, "1", gone)):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(dict(replaces=g, parts=regs[k]), f, indent=1)
        print(f"{os.path.relpath(path, HERE)}: {len(regs[k])} entries, ${sum(e.get('price', 0) for e in regs[k]):.2f} of bought bits")


if __name__ == "__main__":
    build()
