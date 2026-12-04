"""Check of the ring-land option (config RING_LAND, decision D118) with the switch ON.

    python3.13 tools/check_ring_land.py

The option is off by default, so the normal pipeline never builds it. This script switches
it on for itself only (environment variable V8_RING_LAND=1), builds the crank in memory and
checks, without writing any part file:
  1. which loose M06 rings are left (3 of 8; 0 with --pocket) and that the BOM counts agree;
  2. every land fills exactly the space its ring had, and the kept rings are still free;
  3. a land touches only the 686's inner ring, at the same plane the ring did;
  4. nothing on a web face reaches into the path of a rod (a rod sweeps the whole face);
  5. the crank's end float still covers the print error of the 5 lands (layer rounding).
With no argument it runs twice: lands only (RING_LAND), then lands + pressed-in rings in the
bed faces (RING_POCKET, --pocket). Exit code 0 = all passed.
"""
import math
import os
import sys

os.environ["V8_RING_LAND"] = "1"
POCKET = "--pocket" in sys.argv
if POCKET:
    os.environ["V8_RING_POCKET"] = "1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "cad"))
import cadquery as cq  # noqa: E402

import config as C  # noqa: E402
import crank  # noqa: E402
from common import cyl_x, move, polar, rot_x  # noqa: E402

FIRST_LAYER = 0.2          # as sliced (tools/printcheck.py)
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"  [{'ok' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail else ""))


def vol(a, b):
    try:
        return a.intersect(b).Volume()
    except Exception:
        return float("nan")


def annulus(r_in, r_out, x0, x1, y, z):
    return cyl_x(r_out, x0, x1, y, z).cut(cyl_x(r_in, x0 - 1, x1 + 1, y, z))


def printed_top(z):
    """Height a slicer gives a flat top drawn at z (a layer is printed when its middle is inside)."""
    n = math.floor((z - FIRST_LAYER) / C.LAYER["crank"] + 0.5)
    return FIRST_LAYER + n * C.LAYER["crank"]


def main():
    assert C.RING_LAND and crank.RING_LAND and C.RING_POCKET == POCKET
    print("Ring-land option" + (" + ring pockets" if POCKET else "") + ", switched on for this check only")
    parts = crank.build_all()
    placed = dict(crank.placed_parts(parts))
    pieces = {n: s for n, s in placed.items() if n.startswith(("segment_", "end_web_"))}
    body = None
    for s in pieces.values():
        body = s if body is None else body.fuse(s)

    # 1. rings left
    rings = sorted(n for n in placed if n.startswith("crankpin_ring_"))
    check("rings left", rings == [f"crankpin_ring_{k}b" for k in (1, 2, 3)], ", ".join(rings)
          + (" (pressed into the segments)" if POCKET else " (loose)"))
    if POCKET:
        check("ring counts for the parts list", C.RING_COUNT == 0 and C.RING_PRESSED_COUNT == len(rings),
              f"loose {C.RING_COUNT}, pressed {C.RING_PRESSED_COUNT}")
    else:
        check("ring count for the parts list", C.RING_COUNT == len(rings) == C.N_THROWS - 1, str(C.RING_COUNT))

    ring_a, ring_b = parts["rings"]
    sl, bw = C.PIN_SHOULDER_L, C.BEARING_686["w"]
    for k in range(C.N_THROWS):
        ang = C.THROW_PIN_A[k]
        x0 = C.THROW_X[k] + C.CRANK_DX
        y, z = polar(C.CRANK_R, ang)
        for tag, ring in (("a", ring_a), ("b", ring_b)):
            name = f"ring {k + 1}{tag}"
            r = move(rot_x(ring, ang), x0)
            inside = vol(r, body) / r.Volume()
            if crank.ring_at(k, tag) and POCKET:
                pr = move(rot_x(parts["ring_b_pressed"], ang), x0)
                proud = vol(pr, r) / r.Volume()
                grip = vol(pr, body)
                check(f"{name} pressed in: stands exactly where the loose ring was", abs(proud - 1.0) < 0.001,
                      f"{proud * 100:.1f} % of the loose ring's space")
                check(f"{name} pressed in: only the 3 ribs touch it", 0.001 < grip < 1.0, f"{grip:.3f} mm3 of rib squeeze")
            elif crank.ring_at(k, tag):
                check(f"{name} kept and free", inside < 0.001, f"{inside * 100:.1f} % inside a crank piece")
            else:
                # 2. the land fills the ring's space (its bore is a slip fit, a little wider than the steel ring's)
                check(f"{name} replaced by a land", inside > 0.80, f"{inside * 100:.0f} % of the ring's space filled")
        # 3. only the inner ring is touched: nothing between the inner-ring shoulder and the rod big end's rim
        for sign, tag in ((+1, "a"), (-1, "b")):
            xb0, xb1 = sorted((x0 + sign * (C.ROD_X_OFFSET - bw / 2), x0 + sign * (C.ROD_X_OFFSET + bw / 2)))
            outer = annulus(C.BEARING_686_INNER_SHOULDER / 2 + 0.01, C.ROD_BIG_END_OD / 2, xb0, xb1, y, z)
            check(f"throw {k + 1}{tag}: bearing outer ring and rod eye clear", vol(outer, body) < 1e-6)
            # 4. the rod's whole sweep (a disc as thick as the rod, out past the counterweights)
            sweep = annulus(C.BEARING_686_INNER_SHOULDER / 2 + 0.01, C.CRANK_R + C.WEB_CW_R + 2.0, xb0, xb1, y, z)
            check(f"throw {k + 1}{tag}: rod sweep clear of the web face", vol(sweep, body) < 1e-6)
            if not crank.ring_at(k, tag):
                inner = annulus(C.PIN_DIA / 2 + 0.3, C.BEARING_686_INNER_SHOULDER / 2, xb0, xb1, y, z)
                touch = vol(move(inner, sign * 0.02), body)
                check(f"throw {k + 1}{tag}: land meets the inner ring", vol(inner, body) < 1e-6 and touch > 1e-4,
                      f"overlap when pushed 0.02 mm: {touch:.3f} mm3")

    # 5. end float against layer rounding of the land tips. What sets the crank's length is
    #    where each tip ends above the bed, so that is what is compared with the drawing.
    tops = {"end web (x2)": (C.END_WEB_T, 2), "segment (x3)": (C.SEGMENT_LEN, C.N_THROWS - 1)}
    total, n_lands, errs = 0.0, 0, []
    for name, (h, n) in tops.items():
        tip = printed_top(h + sl)
        err = tip - (h + sl)
        errs.append(err)
        total += n * err
        n_lands += n
        print(f"      {name}: land tip drawn {h + sl:.2f} mm above the bed, prints at {tip:.2f} ({err:+.2f})")
    check("every land tip within the allowance", all(abs(e) <= C.RING_LAND_STACK_TOL + 1e-9 for e in errs),
          f"allowance +/-{C.RING_LAND_STACK_TOL} mm each")
    worst = n_lands * C.RING_LAND_STACK_TOL
    if POCKET:
        # pocket floor = a ceiling on the printer: the printed cavity holds every layer whose middle is below it
        L1, Lh, d = FIRST_LAYER, C.LAYER["crank"], C.RING_POCKET_DEPTH
        tops_ = [L1 + i * Lh for i in range(40)]
        floor = max(t for t in tops_ if (t - (Lh if t > L1 else L1) / 2) < d)
        err = d - floor           # + = pocket shallower = ring stands further out = crank longer
        total += (C.N_THROWS - 1) * err
        worst += (C.N_THROWS - 1) * C.RING_POCKET_TOL
        print(f"      segment pocket (x3): floor drawn {d:.2f} mm above the bed, prints at {floor:.2f} ({err:+.2f})")
        check("every pocket floor within its allowance", abs(err) <= C.RING_POCKET_TOL, f"+/-{C.RING_POCKET_TOL} mm")
    check("end float covers the worst case", worst < C.AXIAL_FLOAT,
          f"expected crank length change {total:+.2f} mm; worst case +{worst:.2f} mm leaves "
          f"{C.AXIAL_FLOAT - worst:.2f} of the {C.AXIAL_FLOAT} mm float")
    check("config self-check", not C.self_check(verbose=False))

    bad = results.count(False)
    print(f"RING LAND CHECK: {'PASS' if not bad else 'FAIL'} ({len(results) - bad} of {len(results)})")
    return 1 if bad else 0


if __name__ == "__main__":
    code = main()
    if len(sys.argv) == 1:            # no argument: also check the pocket version, in a fresh process
        import subprocess
        print()
        code |= subprocess.call([sys.executable, os.path.abspath(__file__), "--pocket"])
    sys.exit(code)
