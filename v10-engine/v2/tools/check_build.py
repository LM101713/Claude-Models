"""Can the v2 engine really be put together (and taken apart) the way DESIGN.md section 2 says?

    python3.13 v2/tools/check_build.py            # every step
    python3.13 v2/tools/check_build.py crank caps # some steps

Works only on the exported meshes: each part is pulled out again along the way it goes in, past
everything that is already there; screwdrivers are straight steel bars. Hands, wires and wobbly
starts are not modelled. Steps: crank, plates, rails, pistons, caps, heads, pan, tray, panel.
Writes v2/docs/BUILD_REPORT.md when every step runs.
"""
import math
import os
import sys
import time

import numpy as np
from manifold3d import Manifold, OpType

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshlib as ML  # noqa: E402
import pose  # noqa: E402
import spec as S  # noqa: E402

C = S.C
TOL = 0.5                     # mm3 more overlap than in the finished engine = a hit (crush ribs overlap by design)
DRIVER_L = 120.0
LINES = []


def say(ok, text):
    LINES.append((ok, text))
    print(f"  {'ok  ' if ok else 'HIT '} {text}", flush=True)


def load():
    g = {"rod": [], "piston": [], "crank": [], "static": {}}
    for p in ML.registry():
        if p.get("kind") in ("rod", "piston", "crank"):
            g[p["kind"]].append((p["name"], ML.solid(ML.part_path(p))))
        elif p.get("kind") == "static":
            g["static"][p["name"]] = ML.solid(ML.part_path(p))
    return g


def one(parts):
    """All parts as one solid (much faster to test than one by one)."""
    return Manifold.batch_boolean([s for _, s in parts], OpType.Add) if len(parts) > 1 else parts[0][1]


def slide(moving, fixed, way, dist, step=2.0, tol=TOL):
    """Pull `moving` [(name, solid)] out along `way`: worst overlap per pair on top of what is there at the end."""
    way = np.asarray(way, float) / np.linalg.norm(way)
    if len(moving) > 1:                       # quick look with everything joined; names only when something hits
        whole = [("all", one(moving))]
        bad = {m for _, m in _slide(whole, fixed, way, dist, step, tol)}
        return _slide(moving, [f for f in fixed if f[0] in bad], way, dist, step, tol / 5) if bad else {}
    return _slide(moving, fixed, way, dist, step, tol)


def _slide(moving, fixed, way, dist, step, tol):
    hits = {}
    for n, s in moving:
        for m, t in fixed:
            base = ML.overlap(s, t)
            for d in np.r_[0.5, np.arange(step, dist + 0.1, step)]:
                w = s.translate(tuple(way * d))
                if ML.boxes_apart(w, t):
                    continue
                v = (w ^ t).volume() - base
                if v > tol and v > hits.get((n, m), (0, 0))[0]:
                    hits[(n, m)] = (round(v, 1), round(float(d), 1))
    return hits


def short(h):
    return "clear" if not h else ", ".join(f"{a} x {b} {v[0]} mm3 at {v[1]} mm" for (a, b), v in list(h.items())[:4])


def rod_parts(g, c, phi, names=None, skip=()):
    m = pose.rod(c, phi)
    return [(f"{n}_{c}", ML.moved(s, m)) for n, s in g["rod"] if (names is None or n in names) and n not in skip]


def piston_parts(g, c, phi):
    m = pose.piston(c, phi)
    return [(f"{n}_{c}", ML.moved(s, m)) for n, s in g["piston"]]


def crank_parts(g, phi, bearings=True):
    out = [(n, ML.moved(s, pose.crank(phi))) for n, s in g["crank"]]
    if bearings:
        for c in range(1, 9):
            out += rod_parts(g, c, phi, names=("bearing686",))
    return out


def statics(g, *names):
    return [(n, s) for n, s in g["static"].items() if n.startswith(names)]


CAP = ("rod_cap", "rod_screw_L", "rod_screw_R")
UPPER_SKIP = CAP + ("bearing686",)


def step_crank(g):
    """Crank with its bearings, no rods, lifted straight into the open floor of the block."""
    fixed = statics(g, "block", "bank_")
    for phi in (0, 45, 90, 135):
        h = slide(crank_parts(g, phi), fixed, (0, 0, -1), 110, 3)
        say(not h, f"crank into the block from below, crank at {phi} deg: {short(h)}")


def step_plates(g):
    fixed = statics(g, "block", "bank_") + crank_parts(g, 0)
    for side, way in (("front", (1, 0, 0)), ("rear", (-1, 0, 0))):
        mov = statics(g, f"end_plate_{side}")
        fx = [f for f in fixed if not f[0].startswith(("main_shaft",))] + [f for f in fixed if f[0] == f"main_shaft_{side}"]
        h = slide(mov, fx, way, 60)
        say(not h, f"{side} end plate onto its shaft: {short(h)}")


def _tdc(c):
    return C.tdc_angles(c)[0] % 360.0


def step_pistons(g):
    """Piston + rod (no cap) down its bore from the deck, over its rail, crank turned so that rod stands straight (TDC)."""
    base = statics(g, "block", "bank_", "end_plate", "rail_")
    for c in range(1, 9):
        phi = _tdc(c)
        psi = math.radians(C.bank_angle(C.cyl_bank(c)))
        mov = piston_parts(g, c, phi) + rod_parts(g, c, phi, skip=UPPER_SKIP)
        others = [p for k in range(1, 9) if k != c and C.cyl_bank(k) == C.cyl_bank(c) for p in piston_parts(g, k, phi) + rod_parts(g, k, phi, skip=("bearing686",))]
        h = slide(mov, base + crank_parts(g, phi) + others, (0, math.sin(psi), math.cos(psi)), 130, 4)
        say(not h, f"piston and rod {c} in from the deck (crank {phi:.0f} deg): {short(h)}")


def access_angles(g, c, step=6.0, shaft=S.DRIVER_M25):
    """Crank angles where both cap screws of rod c take a straight driver through the open floor."""
    base = statics(g, "block", "end_plate", "bank_")
    ok = []
    mate = c + 1 if c % 2 else c - 1
    zh = S.ROD_CAP_SEAT - S.M25["head_h"]
    for phi in np.arange(0, 360, step):
        m = pose.rod(c, phi)
        bars = [ML.moved(Manifold.cylinder(DRIVER_L, shaft / 2, shaft / 2, 24).translate((0, y, zh - DRIVER_L - 0.05)), m) for y in (-S.ROD_BOLT_Y, S.ROD_BOLT_Y)]
        fx = base + crank_parts(g, phi) + rod_parts(g, mate, phi, skip=("bearing686",))
        if all(ML.overlap(b, s) < 0.01 for b in bars for _, s in fx):
            ok.append(float(phi))
    return ok


def runs(a, step):
    """[0, 6, 12, 300] -> '300..12' style text for angles that wrap round."""
    if not a:
        return "none"
    a = sorted(a)
    gaps = [(a[(i + 1) % len(a)] - a[i]) % 360 for i in range(len(a))]
    if max(gaps) <= step + 0.1:
        return "all"
    i = int(np.argmax(gaps))
    return f"{a[(i + 1) % len(a)]:.0f}..{a[i]:.0f}"


def step_caps(g):
    base = statics(g, "block", "end_plate", "bank_", "rail_")
    for c in range(1, 9):
        a = access_angles(g, c)
        say(len(a) >= 4, f"rod {c}: straight {S.DRIVER_M25} mm driver reaches both cap screws at crank {runs(a, 6)} deg ({len(a) * 6} deg of room)")
        if not a:
            continue
        # the middle of the biggest window: bring the cap in along the rod
        phi = a[len(a) // 2] if max(np.diff(a), default=0) < 7 else a[0]
        m = pose.rod(c, phi)
        mate = c + 1 if c % 2 else c - 1
        cap = rod_parts(g, c, phi, names=CAP)
        fx = base + crank_parts(g, phi) + rod_parts(g, mate, phi, skip=("bearing686",)) + rod_parts(g, c, phi, skip=UPPER_SKIP)
        h = slide(cap, fx, m[:3, :3] @ np.array([0, 0, -1.0]), 60)
        say(not h, f"rod {c}: cap comes on from below at crank {phi:.0f} deg: {short(h)}")


def step_rails(g):
    for b in "AB":
        psi = math.radians(C.bank_angle(b))
        cyl = [c for c in range(1, 9) if C.cyl_bank(c) == b]
        fixed = statics(g, "block", f"bank_{b}")                      # before the pistons: they slide down over the rails
        mov = [(f"rail_{c}", g["static"][f"rail_{c}"]) for c in cyl]
        h = slide(mov, fixed, (0, math.sin(psi), math.cos(psi)), 70, 3)
        say(not h, f"rails of bank {b} dropped in from the deck: {short(h)}")


def step_heads(g):
    for b in "AB":
        psi = math.radians(C.bank_angle(b))
        h = slide(statics(g, f"head_{b}"), statics(g, "block", "bank_", "rail_") + [p for c in range(1, 9) for p in piston_parts(g, c, 0.0)],
                  (0, math.sin(psi), math.cos(psi)), 40)
        say(not h, f"head {b} onto its rails: {short(h)}")


def step_pan(g):
    pan = [(n, s) for n, s in g["static"].items() if n in ("pan", "motor", "pulley_20T", "hall_sensor", "hall_holder")]
    for phi in (0, 45, 100, 200, 290):
        fixed = statics(g, "block", "end_plate") + crank_parts(g, phi) + [p for c in range(1, 9) for p in rod_parts(g, c, phi, skip=("bearing686",))]
        h = slide(pan, fixed, (0, 0, -1), 90, 3)
        say(not h, f"pan (hall sensor and motor in it) from below, crank at {phi} deg: {short(h)}")


def step_tray(g):
    tray = [(n, s) for n, s in g["static"].items() if n.startswith(("board_tray", "elec_board"))]
    bell = ML.solid(os.path.join(S.ROOT, "skin", "assembly", "bellhousing.stl"))
    h = slide([("bellhousing", bell)], [(n, s) for n, s in g["static"].items() if not n.startswith("stand")], (-1, 0, 0), 60)
    say(not h, f"bellhousing pulls off with everything on: {short(h)}")
    extra = [(n, ML.solid(os.path.join(S.ROOT, "skin", "assembly", n + ".stl"))) for n in ("collector_A", "collector_B")]
    fixed = [(n, s) for n, s in g["static"].items() if not n.startswith(("board_tray", "elec_board"))] + extra
    h = slide(tray, fixed, (-1, 0, 0), 130, 3)
    say(bool(tray) and not h, f"board tray slides out behind the bellhousing: {short(h) if tray else 'no tray registered'}")


def step_panel(g):
    pan = [(n, s) for n, s in g["static"].items() if n.startswith("pan_panel")]
    fixed = [(n, s) for n, s in g["static"].items() if not n.startswith(("pan_panel", "board_tray", "elec_board"))]
    h = slide(pan, fixed, (0, 0, -1), 60)
    say(bool(pan) and not h, f"floor panel drops out through the stand plate: {short(h) if pan else 'no panel registered'}")


STEPS = dict(crank=step_crank, plates=step_plates, rails=step_rails, pistons=step_pistons, caps=step_caps, heads=step_heads,
             pan=step_pan, tray=step_tray, panel=step_panel)


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or list(STEPS)
    t = time.time()
    g = load()
    for k in want:
        print(k.upper(), flush=True)
        try:
            STEPS[k](g)
        except KeyError as e:
            say(False, f"{k}: part {e} is not registered yet")
    bad = [x for ok, x in LINES if not ok]
    print("ALL CLEAR" if not bad else f"{len(bad)} of {len(LINES)} checks blocked", f"({time.time() - t:.0f} s)")
    if want == list(STEPS):
        with open(os.path.join(S.V2, "docs", "BUILD_REPORT.md"), "w") as f:
            f.write("# Build check (v2)\n\nMade by `v2/tools/check_build.py`. Meshes only: straight moves, straight screwdrivers.\n\n"
                    f"**{'ALL CLEAR' if not bad else str(len(bad)) + ' BLOCKED'}**\n\n" + "\n".join(f"* {'ok' if ok else '**BLOCKED**'}: {x}" for ok, x in LINES) + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
