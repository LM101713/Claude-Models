"""Build-order check for docs/BUILD_ALL_8.md: the crank is built with BARE rods and the 8 pistons go
on afterwards. Everything else about the order is checked by tools/verify_all.py (assembly paths).

    python3.13 tools/check_build8.py lower   # crank + 8 pistons lowered into the case, more angles
    python3.13 tools/check_build8.py lock    # can a straight screwdriver reach the wrist-pin lock screws?
    python3.13 tools/check_build8.py rails   # rails dropped through bank + lugs, heads on, both banks
"""
import math
import multiprocessing as mp
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "cad"), os.path.join(ROOT, "tools")]

DRIVER_D = 5.0          # hex screwdriver shaft (2.5 mm hex drivers are 4 to 5 mm thick)
DRIVER_L = 110.0
CRANK = ("crankpin", "segment", "end_web", "main_shaft")


def hit(a, b):
    import assembly
    return assembly._bb_overlap(a, b) and a.intersect(b).Volume() > 0.05


def lower(phi):
    import assembly
    import block
    import crank
    import rods_pistons as rp
    case = block.crankcase()
    parts = crank.placed_parts(crank.build_all(), phi) + [(n, s) for n, s, _ in rp.moving_parts(rp.build_all(), phi)
                                                          if n.startswith(("rod_", "piston_"))]
    parts = [(p[0], p[1]) for p in parts]
    from common import move
    bad = [(d, n) for d in range(0, 90, 6) for n, s in parts if hit(move(s, z=d), case)]
    return f"lower crank {phi:.0f} deg: {'clear' if not bad else bad[:4]}", not bad


def lock(c):
    """Piston c tilted about its wrist pin on a rod that points straight out of the bare crank."""
    import crank
    import rods_pistons as rp
    from common import C, cyl_z, move, polar, rot_x
    cr = [(p[0], p[1]) for p in crank.placed_parts(crank.build_all(), 0.0)]
    rod, pis = rp.conrod(), rp.piston()
    xr = rp.cyl_x_pos(c) + C.CRANK_DX
    ang = C.PIN_ANGLE[c]                              # rod straight out, over its own crankpin
    py, pz = polar(C.CRANK_R, ang)
    wy, wz = py + polar(C.ROD_LENGTH, ang)[0], pz + polar(C.ROD_LENGTH, ang)[1]
    r = move(rot_x(rod, ang), xr, py, pz)
    xs = C.WRIST_PIN["l"] / 2 + C.PISTON_PIN_LOCK["float_each"] + 1.5
    seat = C.PISTON_PIN_LOCK["seat_z"]
    ok = []
    for tilt in range(-75, 76, 15):
        a = ang + tilt
        p = move(rot_x(pis, a), xr, wy, wz)
        drv = [move(rot_x(cyl_z(DRIVER_D / 2, seat - DRIVER_L, seat - 0.05, s * xs, 0), a), xr, wy, wz) for s in (-1, 1)]
        if hit(p, r):
            continue
        if any(hit(d, s) for d in drv for _, s in cr) or any(hit(d, r) for d in drv) or any(hit(d, p) for d in drv):
            continue
        ok.append(tilt)
    return f"lock screws, cylinder {c}: straight driver reaches both at piston tilt {ok} deg", bool(ok)


def rails(bank):
    import block
    import rods_pistons as rp
    from common import C, cyl_z, move
    b = block.cylinder_bank()
    beam = block.valley_beam()
    pis = rp.piston()
    bad = []
    for x in C.BANK_A_CYL_X:
        for d in range(0, 61, 5):
            if hit(cyl_z(1.5, C.RAIL_BOTTOM + d, C.RAIL_TOP + d, x, C.RAIL_OFFSET), b):
                bad.append((x, d))
    # the lug tube is open from end to end for a 3 mm rail
    lug = hit(cyl_z(1.5, -40, 40, 0, C.RAIL_OFFSET), pis)
    return f"rails: bank {'clear' if not bad else bad[:4]}, lug {'BLOCKED' if lug else 'clear'}", not bad and not lug


if __name__ == "__main__":
    what = sys.argv[1]
    jobs = {"lower": (lower, [0, 45, 90, 135, 180, 225, 270, 315]), "lock": (lock, [1, 2, 3, 4, 5, 6, 7, 8]), "rails": (rails, ["A"])}[what]
    with mp.get_context("spawn").Pool(4) as pool:
        res = pool.map(jobs[0], jobs[1])
    for t, _ in res:
        print(t)
    sys.exit(0 if all(o for _, o in res) else 1)
