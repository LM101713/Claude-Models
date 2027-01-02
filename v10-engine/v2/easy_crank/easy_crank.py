"""Easy crank for engine #1 (D134): the whole crank is ONE print and the rods click onto it. No pins, rings, 686 bearings.

    python3.13 v2/easy_crank/easy_crank.py           # build the parts (asm/ engine frame, print/ on the bed)
    python3.13 v2/easy_crank/easy_crank.py --check   # spin it inside engine #1's meshes, find mid-air starts, lower it into the case
    python3.13 v2/easy_crank/easy_crank.py --slice   # print times, grams, 3MF files in PRINT_THIS_FIRST

Fits engine #1 as printed: same throws, rods 62 mm, same pistons, bushings, shafts, end plates. The 50 keep v2's crank.
It prints lying, as it stands at crank angle 0 (all four throws are then 9.2 mm above or below the axis): every web and
body stands on the bed with 45 degree sides, every throw is a 13 mm bridge with a flat, so nothing needs supports.
The flats also make the rods easy to click on: push them along the flats.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in ("asm", "print"):
    os.makedirs(os.path.join(HERE, _d), exist_ok=True)
sys.path.insert(0, os.path.dirname(HERE))
import spec as S  # noqa: E402

import cadquery as cq  # noqa: E402
import crank as K  # noqa: E402
from common import box, crush_x, crush_z, cyl_x, cyl_z, move, polar, rot_x, rot_z, safe_clean  # noqa: E402

C = S.C
R = C.CRANK_R
BED = 17.0            # flats of the crank this far below and above its axis (both: keeps it balanced)
THROW_R = 6.0         # throws 12 mm across (the pins were 6)
FLAT_LOW, FLAT_TOP = 5.3, 5.6      # flats on each throw: the low one hides the sag of the bridge
FILLET = 0.6
ROD_T = 5.6           # two rods + three gaps of 0.6 in the 13 mm between the webs
ROD_BORE_R = 6.15
ROD_WALL = 3.2
MOUTH = 10.3          # the opening of the rod; width of the throw 10.9 across the flats, 12 anywhere else
MOUTHS = {"A": 10.6, "B": 10.3, "C": 10.0}        # the three test rods
PILOT = 2.70          # M3 cuts its own thread, hole printed lying (fits.M3_SELFTAP_LYING)
PILOT_L = 8.0


def disc(x0, x1):
    d = cyl_x(C.WEB_CW_R, x0, x1)
    return d.intersect(box(x0 - 1, x1 + 1, -40, 40, -BED, BED))


def octagon(x0, x1):
    r = BED / math.cos(math.pi / 8)
    pts = [(r * math.sin(a), r * math.cos(a)) for a in [math.pi / 8 + i * math.pi / 4 for i in range(8)]]
    return cq.Workplane("YZ").workplane(offset=x0).polyline(pts).close().extrude(x1 - x0).val()


def throw(k):
    x, (y, z) = C.THROW_X[k], polar(R, C.THROW_ANGLE[k])
    h = C.THROW_INNER / 2
    p = cyl_x(THROW_R, x - h - 0.01, x + h + 0.01, y, z)
    for s in (-1, 1):                                    # 45 degree collar into each web
        p = p.fuse(cq.Solid.makeCone(THROW_R + FILLET, THROW_R, FILLET, cq.Vector(x + s * h, y, z), cq.Vector(-s, 0, 0)))
    return p.intersect(box(x - 20, x + 20, -60, 60, z - FLAT_LOW, z + FLAT_TOP))


def shaft_seat(front):
    """Cutters for one end, in the end web's own frame, then placed exactly like crank.placed_parts does."""
    t = C.END_WEB_T
    cuts = [cyl_x(C.hole(C.SHAFT_SPIGOT_D, "spigot") / 2, t - C.SHAFT_SPIGOT_L - 0.5, t + 1)]
    for a in C.SHAFT_FLANGE_BOLT_ANGLES:
        y, z = polar(C.SHAFT_FLANGE_PCD / 2, a)
        cuts.append(cyl_x(PILOT / 2, t - PILOT_L, t + 1, y, z))
    if not front:
        cuts.append(rot_x(crush_z(C.MAGNET["d"], C.WEB_CW_R - C.MAGNET["h"] - C.MAGNET_DEPTH_CLEAR, C.WEB_CW_R + 0.5,
                                  t / 2, 0, "magnet_6", entry="hi"), C.HALL_MAGNET_WEB_ANGLE))
    out = []
    for c in cuts:
        if front:
            out.append(move(rot_x(c, C.THROW_PIN_A[0]), C.WEB_FACE_X))
        else:
            out.append(move(rot_x(rot_z(c, 180), C.THROW_PIN_B[-1]), -C.WEB_FACE_X))
    return out


def crank():
    """Engine frame without CRANK_DX, crank angle 0. +X = front."""
    h, w, e = C.THROW_INNER / 2, C.WEB_T, C.END_WEB_OUTER_X
    p = disc(C.WEB_FACE_X, e).fuse(disc(-e, -C.WEB_FACE_X))
    for k in range(C.N_THROWS - 1):
        a, b = C.THROW_X[k + 1] + h, C.THROW_X[k] - h
        p = p.fuse(disc(a, a + w), disc(b - w, b), octagon(a + w - 0.01, b - w + 0.01))
    for k in range(C.N_THROWS):
        p = p.fuse(throw(k))
    for c in shaft_seat(True) + shaft_seat(False):
        p = p.cut(c)
    lab = (cq.Workplane("XY").workplane(offset=BED - 0.6).center((C.WEB_FACE_X + e) / 2, 0).transformed(rotate=(0, 0, 90))
           .text("FRONT", 6.0, 1.0, halign="center", valign="center", kind="bold").val())
    return safe_clean(p.cut(lab))


def rod(mouth=MOUTH, mark=None):
    t, L = ROD_T, C.ROD_LENGTH
    ro, rs = ROD_BORE_R + ROD_WALL, C.ROD_SMALL_END_OD / 2
    wb, ws = C.ROD_SHANK_W_BIG / 2, C.ROD_SHANK_W_SMALL / 2
    r = cyl_x(ro, -t / 2, t / 2).fuse(cyl_x(rs, -t / 2, t / 2, 0, L))
    r = r.fuse(cq.Workplane("YZ").workplane(offset=-t / 2).polyline([(-wb, 0), (wb, 0), (ws, L), (-ws, L)]).close().extrude(t).val())
    r = r.cut(cyl_x(ROD_BORE_R, -t, t))
    m = mouth / 2
    zt = -math.sqrt(ROD_BORE_R ** 2 - m * m)
    r = r.cut(cq.Workplane("YZ").workplane(offset=-t).polyline(
        [(-m, 0), (m, 0), (m, zt - 0.6), (m + 5, zt - 9), (-m - 5, zt - 9), (-m, zt - 0.6)]).close().extrude(2 * t).val())
    for s in (-1, 1):                                    # room for the collar of the throw
        r = r.cut(cq.Solid.makeCone(ROD_BORE_R + 0.5, ROD_BORE_R, 0.5, cq.Vector(s * (t / 2 + 0.001), 0, 0), cq.Vector(-s, 0, 0)))
    r = r.cut(crush_x(C.BUSHING["od"], -t / 2 - 0.01, t / 2 + 0.01, 0, L, "bushing_5", entry="both"))
    if mark:
        r = r.cut(cq.Workplane("YZ").workplane(offset=t / 2 - 0.6).center(0, 30).text(mark, 6, 1, halign="center", valign="center", kind="bold").val())
    return safe_clean(r)


def test_crank():
    """The real rear throw with 12 mm of web on each side, cut out of the crank."""
    x = C.THROW_X[1]
    return safe_clean(crank().intersect(box(x - 14.5, x + 14.5, -40, 40, -40, 40)))


def lay_crank(s):
    return move(s, 0, 0, BED)


def lay_rod(s):
    s = s.rotate((0, 0, 0), (0, 1, 0), -90)
    return move(s, 0, 0, -s.BoundingBox().zmin)


PRINT = {                       # name: (layer, walls, infill, material)
    "easy_crank": (0.16, 5, 25, "PETG"),
    "test_crank": (0.16, 5, 25, "PETG"),
    "easy_rod": (0.16, 4, 40, "PLA"),
    "test_rod_A": (0.16, 4, 40, "PLA"), "test_rod_B": (0.16, 4, 40, "PLA"), "test_rod_C": (0.16, 4, 40, "PLA"),
}


def build():
    ck, rd = crank(), rod()
    shapes = {"easy_crank": lay_crank(ck), "test_crank": lay_crank(test_crank()), "easy_rod": lay_rod(rd)}
    for m, w in MOUTHS.items():
        shapes[f"test_rod_{m}"] = lay_rod(rod(w, m))
    for n, s in shapes.items():
        assert s.isValid() and len(s.Solids()) == 1, n
        cq.exporters.export(cq.Workplane(s), f"{HERE}/print/{n}.stl", tolerance=0.02, angularTolerance=0.1)
        b = s.BoundingBox()
        print(f"{n:12s} {b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f}  {s.Volume() / 1000:.1f} cm3")
    for n, s in (("crank", move(ck, C.CRANK_DX)), ("rod", rd)):
        cq.exporters.export(cq.Workplane(s), f"{HERE}/asm/{n}.stl", tolerance=0.02, angularTolerance=0.1)


if __name__ == "__main__":
    if "--check" in sys.argv:
        import easy_crank_check
        sys.exit(easy_crank_check.main())
    if "--slice" in sys.argv:
        import easy_crank_check
        sys.exit(easy_crank_check.slices())
    build()
