"""Click piston for engine #1 (D139): a new piston and a new small end of the rod. No wrist pin, no screws, no sleeve, no closed hole.

    python3.13 v2/easy_crank/click_piston.py            # build + fit checks
    python3.13 v2/easy_crank/click_piston.py --slice    # times, grams, 3MF files
    python3.13 v2/easy_crank/click_piston.py --spin     # turn all 8 inside engine #1

What the prints taught us: a 5.3 mm hole still pinched a 5.0 mm bushing (small round holes shrink and string), but the rod that
clicks onto the crank worked first time. So everything clicks now, from a side a finger can reach:
  - the rod's small end clicks onto a bar that is part of the piston (PLA rod on a PETG bar, like the crank)
  - the 2 bronze bushings click into two pockets that are OPEN AT THE SIDE; the rail then goes through them
The opening is sideways (along the crank) because the rail pushes the bushings outward and inward, never sideways.
"""
import math
import sys

import easy_crank as E
from easy_crank import C, HERE, box, cq, cyl_x, cyl_z, move, safe_clean
import rods_pistons as RP

RP_ = C.PISTON_DIA / 2
TOP, SKIRT = C.PISTON_PIN_TO_CROWN, -5.0
WALL, CROWN = 1.6, 2.0
GAP = 3.5                      # half the room between the two posts (engine #1: 3.5)
POST = 2.4
BAR_R, BAR_FLAT, BAR_ROOF = 4.0, 3.6, 3.5       # flats on the sides: the rod goes on along the bore
BORE_R, JAW, MOUTH = 4.15, 2.4, 6.8             # same squeeze as rod B on the crank: about 0.2 per side
Y = C.RAIL_OFFSET
LIP, POCKET, MID = 0.9, 4.6, 3.0                # up the lug: lip, bushing, middle, bushing, lip = 14
POCKET_R, POCKET_MOUTH = 2.75, 4.90             # bushing 5.0. On the builder's printers a 5.3 hole came out near 5.0: allow for 0.3
WAY = 4.2                                       # the 3 mm rail never touches plastic


def prism_x(pts, x0, x1):
    return cq.Workplane("YZ").workplane(offset=x0).polyline(pts).close().extrude(x1 - x0).val()


def open_slot(r, mouth, z0, z1, flare=0.0):
    """Round pocket at the lug axis with an opening towards +x."""
    m = mouth / 2
    s = cyl_z(r, z0, z1).fuse(box(0, 8, -m, m, z0, z1))
    if flare:
        xm = math.sqrt(max(r * r - m * m, 0)) + 0.7
        s = s.fuse(cq.Workplane("XY").workplane(offset=z0).polyline([(xm, -m), (xm + 4, -m - 4 * flare), (xm + 4, m + 4 * flare), (xm, m)]).close().extrude(z1 - z0).val())
    return s


def piston():
    p = cyl_z(RP_, SKIRT, TOP).cut(cyl_z(RP_ - WALL, SKIRT - 1, TOP - CROWN))
    inner = cyl_z(RP_ - 0.5, SKIRT, TOP)
    for s in (-1, 1):                                          # two posts from the crown, tied to the wall
        a, b = sorted((s * GAP, s * (GAP + POST)))
        post = box(a, b, -BAR_R - 0.6, BAR_R + 0.6, 0, TOP - 1).fuse(cyl_x(BAR_R + 0.6, a, b))
        a, b = sorted((s * GAP, s * RP_))
        p = p.fuse(post, box(a, b, -0.8, 0.8, -BAR_R, TOP - 1).intersect(inner))
    bar = cyl_x(BAR_R, -GAP - 0.1, GAP + 0.1)
    for s in (-1, 1):
        bar = bar.fuse(cq.Solid.makeCone(BAR_R + 0.5, BAR_R, 0.5, cq.Vector(s * GAP, 0, 0), cq.Vector(-s, 0, 0)))
    p = p.fuse(bar.intersect(box(-9, 9, -BAR_FLAT, BAR_FLAT, -9, BAR_ROOF)))
    # lug: engine #1's outline
    ro, b = C.LUG_OD / 2, C.LUG_BOTTOM
    lug = cyl_z(ro, b, TOP, 0, Y).fuse(box(-3.0, 3.0, RP_ - 1.0, Y, b, TOP))
    lug = lug.intersect(cyl_z(ro, b, TOP - 0.6, 0, Y).fuse(cq.Solid.makeCone(ro, ro - 0.6, 0.6, cq.Vector(0, Y, TOP - 0.6), cq.Vector(0, 0, 1)),
                                                           box(-3.0, 3.0, RP_ - 1.0, Y, b, TOP)))
    p = p.fuse(lug)
    cut = open_slot(WAY / 2, WAY, b - 1, TOP + 1)
    for z in pockets():
        cut = cut.fuse(open_slot(POCKET_R, POCKET_MOUTH, z, z + POCKET, 0.35))
    p = p.cut(move(cut, 0, Y, 0))
    keep = cq.Solid.makeCone(RP_, RP_ - 1.6, 1.6, cq.Vector(0, 0, TOP - 0.6), cq.Vector(0, 0, 1))
    rim = cyl_z(RP_ + 1.0, TOP - 0.6, TOP + 1.0).cut(keep).cut(box(-4.6, 4.6, RP_ - 1.5, 40, 0, 20))
    p = p.cut(rim)
    for zg in (TOP - 2.7, TOP - 4.5):                          # two ring grooves, only for the look
        ring = cyl_z(RP_ + 1, zg - 0.4, zg + 0.4).cut(cyl_z(RP_ - 0.45, zg - 0.5, zg + 0.5)).cut(box(-3.2, 3.2, 15, 40, 0, 20))
        p = p.cut(ring)
    return safe_clean(p)


def pockets():
    b = C.LUG_BOTTOM + LIP
    return b, b + POCKET + MID


def rod():
    t, L = E.ROD_T, C.ROD_LENGTH
    r = E.rod()                                                 # big end B stays exactly as tested
    ro = BORE_R + JAW
    r = r.fuse(cyl_x(ro, -t / 2, t / 2, 0, L), cyl_x(C.ROD_SMALL_END_OD / 2 - 0.5, -t / 2, t / 2, 0, L))
    r = r.cut(cyl_x(BORE_R, -t, t, 0, L))
    m = MOUTH / 2
    z = math.sqrt(BORE_R ** 2 - m * m)
    r = r.cut(prism_x([(-m, L), (m, L), (m, L + z + 0.5), (m + 4, L + z + 7.5), (-m - 4, L + z + 7.5), (-m, L + z + 0.5)], -t, t))
    for s in (-1, 1):
        r = r.cut(cq.Solid.makeCone(BORE_R + 0.7, BORE_R, 0.7, cq.Vector(s * (t / 2 + 0.001), 0, L), cq.Vector(-s, 0, 0)))
    return safe_clean(r)


def shrunk(by):
    """The lug as a printer that makes everything `by` tighter (per side) would leave it: how hard is the bushing then?"""
    r, m = POCKET_R - by, POCKET_MOUTH / 2 - by
    return 2 * r - 5.0, 2.5 - m


def checks(p, r):
    V = lambda a, b: a.intersect(b).Volume()
    ok = True
    for by in (0.0, 0.1, 0.15, 0.2):
        room, click = shrunk(by)
        print(f"  printed {by:.2f} tighter per side: {room:+.2f} mm of room round the bushing, click {click:.2f} mm per side")
    ok &= shrunk(0.15)[0] > 0.1 and shrunk(0.15)[1] < 0.25
    bu = RP.bushing()
    for z in pockets():
        seat = V(move(bu, 0, Y, z + (POCKET - 4.0) / 2), p)
        way = [round(V(move(bu, dx, Y, z + 0.2), p), 2) for dx in (1.0, 2.0, 3.0, 5.0, 8.0)]
        print(f"  bushing at z {z:.1f}: seated {seat:.3f} mm3, on its way in from the side {way}")
        ok &= seat < 0.01 and way[-1] == 0
    print(f"  rail {V(cyl_z(1.5, -30, 30, 0, Y), p):.3f} mm3")
    ok &= V(cyl_z(1.5, -30, 30, 0, Y), p) < 0.001
    seated = move(r, 0, 0, -C.ROD_LENGTH)
    from common import rot_x
    for a in (-14, 0, 14):
        v = V(rot_x(seated, a), p)
        print(f"  rod at {a} deg: {v:.3f} mm3")
        ok &= v < 0.01
    print("  rod pushed on along the bore:", [(d, round(V(move(seated, 0, 0, -d), p), 2)) for d in (1, 2, 3, 4, 6, 9)], "(only the click may touch)")
    ok &= V(move(seated, 0, 0, -9), p) == 0
    return ok


def build():
    p, r = piston(), rod()
    b, o = p.BoundingBox(), RP.piston().BoundingBox()
    assert p.isValid() and len(p.Solids()) == 1 and r.isValid() and len(r.Solids()) == 1
    assert b.zmax <= o.zmax + 0.01 and b.ymax <= o.ymax + 0.01 and b.zmin >= o.zmin - 0.01
    print(f"piston {p.Volume() / 1000:.2f} cm3 (engine #1: {RP.piston().Volume() / 1000:.2f}), rod {r.Volume() / 1000:.2f}")
    assert checks(p, r), "fit"
    pp = RP.print_piston(p)
    for n, s in (("click_piston", move(pp, 0, 0, -pp.BoundingBox().zmin)), ("click_rod", E.lay_rod(r))):
        cq.exporters.export(cq.Workplane(s), f"{HERE}/print/{n}.stl", tolerance=0.01, angularTolerance=0.1)
    for n, s in (("click_piston", p), ("click_rod", r)):
        cq.exporters.export(cq.Workplane(s), f"{HERE}/asm/{n}.stl", tolerance=0.02, angularTolerance=0.1)


def plates():
    import concurrent.futures as cf
    sys.path.insert(0, HERE + "/../tools")
    import plates2 as P2
    import spec as S
    import trimesh
    from det3mf import write_3mf
    P = {"click_piston": dict(path=f"{HERE}/print/click_piston.stl", layer=0.2, walls=3, infill=10, brim=0, mat="PETG"),
         "click_rod": dict(path=f"{HERE}/print/click_rod.stl", layer=0.16, walls=4, infill=40, brim=0, mat="PLA")}
    with cf.ThreadPoolExecutor(2) as ex:
        T = dict(zip(P, ex.map(P2.slice_one, P.values())))
    for n, name, cols, dx, dy, file in ((1, "click_piston", 1, 0, 0, "CLICK_3_test_1_piston_PETG_LAYER_0.20mm.3mf"),
                                        (1, "click_rod", 1, 0, 0, "CLICK_3_test_1_rod_PLA_LAYER_0.16mm.3mf"),
                                        (8, "click_piston", 4, 56, 64, "CLICK_3a_8_pistons_PETG_LAYER_0.20mm.3mf"),
                                        (8, "click_rod", 2, 84, 24, "CLICK_3b_8_rods_PLA_LAYER_0.16mm.3mf")):
        sc = trimesh.Scene()
        for i in range(n):
            m = trimesh.load(f"{HERE}/print/{name}.stl")
            assert m.is_watertight, name
            m.apply_translation([(i % cols) * dx - m.bounds[0][0], (i // cols) * dy - m.bounds[0][1], -m.bounds[0][2]])
            sc.add_geometry(m, node_name=f"{name}_{i}", geom_name=f"{name}_{i}")
        write_3mf(sc, f"{S.ROOT}/PRINT_THIS_FIRST/{file}")
        print(file, [round(float(v)) for v in sc.extents], "%.2f h %.0f g" % (n * T[name][0], n * T[name][1]))


def spin():
    import easy_crank_check as Q
    import meshlib as ML
    old = Q._parts

    def parts():
        rods, pistons, crank, static, dx = old()
        r, p = ML.solid(f"{HERE}/asm/click_rod.stl"), ML.solid(f"{HERE}/asm/click_piston.stl")
        return {c: [("rod", r)] for c in rods}, {c: [("piston", p)] for c in pistons}, crank, static, dx
    Q._W["m"] = Q.M._W["m"] = parts()
    hits, near = [], {}
    for a in range(0, 360, 30):
        h, n = Q.M._at((float(a), 0.05, True))
        hits += h
        for k, v in n.items():
            if k not in near or v[0] < near[k][0]:
                near[k] = v
    print("turning, 12 angles:", "NO COLLISIONS" if not hits else sorted({h[1:] for h in hits})[:8])
    for k, v in sorted(near.items(), key=lambda kv: kv[1][0])[:8]:
        print(f"  {k[0]} / {k[1]}: {v[0]:.2f} mm at {v[1]:.0f} deg")
    low = sum((Q._lower((0.0, d)) for d in range(0, 90, 10)), [])
    print("lowering into the case:", "CLEAR" if not low else low[:5])
    for n in ("click_piston", "click_rod"):
        print(Q._air(n))


if __name__ == "__main__":
    plates() if "--slice" in sys.argv else spin() if "--spin" in sys.argv else build()
