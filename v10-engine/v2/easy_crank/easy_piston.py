"""Easy piston for engine #1 (D138): nothing is pressed. Bushings DROP into the lug from the crown side, the wrist pin
SLIDES in. python3.13 v2/easy_crank/easy_piston.py [--slice]

Why the old one was tight: 8 small ribs gripped the bushing, the first printed layers narrowed the hole's mouth, one of the
two bushings had to go in where no finger reaches, and squeezing a bushing also makes its own hole smaller, so the rail drags.
Now: one plain hole with a lip at the bottom. Bronze, plastic sleeve, bronze go in from the top; three tiny bumps keep them
from falling out on the table. In the engine the lip and the cylinder head (1 mm above the crown) hold them.
Everything else (outside, lock screws, wrist pin place) is engine #1's piston.
"""
import math
import sys

import easy_crank as E
from easy_crank import C, HERE, box, cq, cyl_x, cyl_z, move, safe_clean
import rods_pistons as RP

BORE = 5.30                   # bushing is 5.00
RAIL_WAY = 3.9                # through the lip and the sleeve: the 3 mm rail never touches plastic
LIP = 1.0
MOUTH_CH = 0.8                # chamfer at the crown: the first layers spread
BUMP_D, BUMP_H = 4.90, 0.6
SLEEVE = dict(od=4.8, id=RAIL_WAY - 0.1, l=3.4)
PIN_D = 3.35                  # wrist pin 3.00, hole printed lying
ROD_BUSH = 5.25               # rod end: the bushing slides in, the piston's bosses keep it there


def lug_cut():
    """Everything that is hollow in the lug, axis at the origin, piston z."""
    t, b = C.LUG_TOP, C.LUG_BOTTOM
    r = BORE / 2
    cut = cyl_z(r, b + LIP, t + 0.01)
    cut = cut.fuse(cq.Solid.makeCone(r, r + MOUTH_CH, MOUTH_CH, cq.Vector(0, 0, t - MOUTH_CH), cq.Vector(0, 0, 1)))
    cut = cut.fuse(cyl_z(r + MOUTH_CH, t, t + 1.0)).fuse(cyl_z(RAIL_WAY / 2, b - 1.0, t))
    z1 = t - MOUTH_CH - 0.05
    zm = z1 - BUMP_H / 2
    rb = 0.5
    for i in range(3):                            # bumps: half balls, no edge to catch on
        a = math.radians(90 + 120 * i)
        d = BUMP_D / 2 + rb
        cut = cut.cut(cq.Workplane("XY").sphere(rb).val().translate(cq.Vector(d * math.cos(a), d * math.sin(a), zm)))
    return cut


def piston():
    # engine #1's piston with the lug and the wrist-pin holes filled, then cut again
    p = RP.piston()
    p = p.fuse(cyl_z(C.LUG_OD / 2 - 1.2, C.LUG_BOTTOM, C.LUG_TOP, 0, C.RAIL_OFFSET))
    rp = C.PISTON_DIA / 2
    x_in = C.ROD_BODY_W / 2 + C.PISTON_BOSS_GAP
    for s in (-1, 1):
        lo, hi = sorted((s * x_in, s * (rp + 0.5)))
        p = p.cut(cyl_x(PIN_D / 2, lo, hi))
        p = p.cut(box(lo, hi, -0.8, 0.8, -PIN_D / 2 - 0.3, 0))     # its roof on the printer (skirt side) may sag here
    return safe_clean(p.cut(move(lug_cut(), 0, C.RAIL_OFFSET, 0)))


def sleeve():
    return cyl_z(SLEEVE["od"] / 2, 0, SLEEVE["l"]).cut(cyl_z(SLEEVE["id"] / 2, -1, SLEEVE["l"] + 1))


def ring_card(n=10):
    """The sleeves on a card, snapped off by hand: loose ones did not stick and got dragged into the pistons (2026-12-30)."""
    ro, pitch, w, gap, h = SLEEVE["od"] / 2, 9.0, 12.0, 0.8, 0.36
    ln = pitch * (n // 2)
    card = box(0, ln, -w / 2, w / 2, 0, 0.68)
    for i in range(n // 2):
        for sg in (-1, 1):
            x, y = pitch * (i + 0.5), sg * (w / 2 + gap + ro)
            card = card.fuse(move(sleeve(), x, y, 0))
            for dx in (-1.1, 1.1):                                   # two thin legs, two layers high
                a, b = sorted((sg * (w / 2 - 0.5), sg * (w / 2 + gap + 0.45)))
                card = card.fuse(box(x + dx - 0.4, x + dx + 0.4, a, b, 0, h))
    return safe_clean(card)


def rod():
    r = E.rod()
    L, t = C.ROD_LENGTH, E.ROD_T
    r = r.cut(cyl_x(ROD_BUSH / 2, -t, t, 0, L))
    for s in (-1, 1):
        r = r.cut(cq.Solid.makeCone(ROD_BUSH / 2 + 0.6, ROD_BUSH / 2, 0.6, cq.Vector(s * (t / 2 + 0.001), 0, L), cq.Vector(-s, 0, 0)))
    return safe_clean(r)


def checks(p):
    """Real parts in the real holes: bushings, sleeve, rail, wrist pin."""
    y, b = C.RAIL_OFFSET, C.LUG_BOTTOM
    bu = RP.bushing()
    z = b + LIP
    stack = [("bushing 1", bu, z), ("sleeve", sleeve(), z + 4.0), ("bushing 2", bu, z + 4.0 + SLEEVE["l"])]
    top = z + 8.0 + SLEEVE["l"]
    ok = True
    for n, s, zz in stack:
        v = move(s, 0, y, zz).intersect(p).Volume()
        ok &= v < 0.01
        print(f"  {n}: in at z {zz:.1f}, touches plastic {v:.3f} mm3")
    rail = cyl_z(1.5, -30, 30, 0, y)
    pin = RP.wrist_pin()
    print(f"  rail {rail.intersect(p).Volume():.3f} mm3, wrist pin {pin.intersect(p).Volume():.3f} mm3 (0 = free)")
    # the bump must be ABOVE the seated bushing and must really catch it on the way out
    out = move(bu, 0, y, top - 4.0 + 0.8).intersect(p).Volume()
    print(f"  stack ends at z {top:.1f}, bumps begin at {C.LUG_TOP - MOUTH_CH - 0.05 - BUMP_H:.2f}; bushing lifted 0.8 mm meets {out:.4f} mm3 of bump")
    return ok and rail.intersect(p).Volume() < 0.01 and pin.intersect(p).Volume() < 0.01


def build():
    p, s, r = piston(), sleeve(), rod()
    old = RP.piston()
    assert p.isValid() and len(p.Solids()) == 1
    bo, bn = old.BoundingBox(), p.BoundingBox()
    assert all(abs(getattr(bo, k) - getattr(bn, k)) < 0.01 for k in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax"))
    grown = p.cut(old).Volume()
    print(f"piston {p.Volume() / 1000:.2f} cm3 (old {old.Volume() / 1000:.2f}); plastic added {grown:.1f} mm3, all inside the old outline")
    assert checks(p)
    pp = RP.print_piston(p)
    pp = move(pp, 0, 0, -pp.BoundingBox().zmin)
    for n, sh in (("easy_piston", pp), ("sleeve", s), ("ring_card", ring_card()), ("easy_rod_slip", E.lay_rod(r))):
        assert sh.isValid() and len(sh.Solids()) == 1, n
        cq.exporters.export(cq.Workplane(sh), f"{HERE}/print/{n}.stl", tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(cq.Workplane(p), f"{HERE}/asm/piston.stl", tolerance=0.02, angularTolerance=0.1)


def plates():
    import concurrent.futures as cf
    import sys as _s
    _s.path.insert(0, HERE + "/../tools")
    import plates2 as P2
    import trimesh
    from det3mf import write_3mf
    import spec as S
    P = {n: dict(path=f"{HERE}/print/{n}.stl", layer=0.16, walls=4, infill=25, brim=0, mat="PLA") for n in ("easy_piston", "ring_card")}
    with cf.ThreadPoolExecutor(2) as ex:
        T = dict(zip(P, ex.map(P2.slice_one, P.values())))
    for n, name, file in ((4, "easy_piston", "EASY_5_4_pistons_PLA_LAYER_0.16mm.3mf"), (1, "ring_card", "EASY_6_ring_card_PLA_LAYER_0.16mm.3mf")):
        sc = trimesh.Scene()
        for i in range(n):
            m = trimesh.load(f"{HERE}/print/{name}.stl")
            assert m.is_watertight, name
            m.apply_translation([(i % 2) * 56 - m.bounds[0][0], (i // 2) * 64 - m.bounds[0][1], -m.bounds[0][2]])
            sc.add_geometry(m, node_name=f"{name}_{i}", geom_name=f"{name}_{i}")
        write_3mf(sc, f"{S.ROOT}/PRINT_THIS_FIRST/{file}")
        print(file, [round(float(v), 1) for v in sc.extents], "%.2f h %.1f g" % (n * T[name][0], n * T[name][1]))


if __name__ == "__main__":
    plates() if "--slice" in sys.argv else build()
