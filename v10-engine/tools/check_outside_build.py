"""Can the outside parts go on in the order of docs/ASSEMBLY.md stages E and F?

    python3.13 tools/check_outside_build.py          # the documented order (about half a minute)
    python3.13 tools/check_outside_build.py --old    # the order before D128, for comparison

Each part is slid back out along the way it goes on, past every part already there, using the
meshes from tools/pipeline_v8.py (skin/assembly, skin/core). tools/verify_all.py does the same for the
crank, beam, banks and heads. Straight-line moves only: screws, wires and hands are not modelled.

The last line is a service job (D129): with the finished engine standing on its stand, the floor panel with the
board on it (and its 6 screws still hanging in it) goes down and comes out at the back.
"""
import math
import os
import sys

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "cad"), os.path.join(ROOT, "tools")]
S = math.sqrt(0.5)
TOL = 1.0          # mm3 more overlap than in the finished engine = a hit (crush ribs overlap by design)


def load():
    out = {}
    for d in ("core", "assembly"):
        p = os.path.join(ROOT, "skin", d)
        for f in sorted(os.listdir(p)):
            if f.endswith(".stl"):
                m = trimesh.load(os.path.join(p, f))
                out[f[:-4]] = Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    return out


def service_board_out(L):
    """Floor panel + board + 6 screws hanging 8 mm out of it: down to the stand plate, then out at the back."""
    import json
    import config as C
    with open(os.path.join(ROOT, "skin", "params.json")) as f:
        P = json.load(f)
    tray = L["pan_panel"] + L["elec_board"]
    zb = C.PAN["z_bot"]
    for x, y in P["derived"]["pan_panel_screws"]:
        tray += Manifold.cylinder(8.0, 2.75, 2.75, 24).translate((x, y, zb - 8.0))
    env = {k: v for k, v in L.items() if k not in ("pan_panel", "elec_board")}
    base = {k: (tray ^ v).volume() for k, v in env.items()}
    drop = (zb - 8.0) - C.STAND["z_top"] - 0.05
    path = [(0, 0, -s) for s in np.arange(1, drop, 2)] + [(0, 0, -drop)] + [(-s, 0, -drop) for s in range(3, 260, 3)]
    for p in path:
        hit = [k for k, v in env.items() if (tray.translate(tuple(map(float, p))) ^ v).volume() - base[k] > TOL]
        if hit:
            print(f"  HIT  board out at the back, engine standing: at {tuple(round(float(v), 1) for v in p)} touches {hit}")
            return 1
    print(f"  ok   board out at the back, engine standing (down {drop:.1f} mm, then back)")
    return 0


def steps(old=False):
    import exterior_v8
    t3 = exterior_v8.primary_geometry()["t3"]
    t3 = {"A": (t3.x, t3.y, t3.z), "B": (t3.x, -t3.y, t3.z)}
    out_, up = {"A": (0, -S, -S), "B": (0, S, -S)}, {"A": (0, -S, S), "B": (0, S, S)}
    head = [(f"flange plate {b}", [f"header_plate_{b}"], out_[b], 40) for b in "AB"]
    pipes = [(f"header pipe {b}{i}", [f"header_{b}{i}"], out_[b], 40) for b in "AB" for i in (1, 2, 3, 4)]
    cols = [(f"collector {b}", [f"collector_{b}"], t3[b], 40) for b in "AB"]
    boots = [(f"plug boots {b}", [f"boot_{b}{i}" for i in (1, 2, 3, 4)], out_[b], 30) for b in "AB"]
    covers = [(f"valve cover {b}", [f"valve_cover_{b}", f"oil_cap_{b}"], up[b], 60) for b in "AB"]
    intake = [("intake base", ["intake_base"], (0, 0, 1), 60), ("intake lid + throttle body", ["intake_lid", "throttle"], (0, 0, 1), 60)]
    pan = [("pan with motor and its pulley", ["pan", "motor", "pulley_20T"], (0, 0, -1), 90)]
    drive = [("spacer, 60T pulley + belt", ["spacer_M04", "pulley_60T"], (1, 0, 0), 60)]
    front = [("front cover", ["front_cover"], (1, 0, 0), 60), ("accessory module + alternator", ["accessory", "alternator"], (1, 0, 0), 60),
             ("damper", ["damper"], (1, 0, 0), 60)]
    bell = [("bellhousing", ["bellhousing"], (-1, 0, 0), 60)]
    stand = [("brackets + stand plate + plinth", ["bracket_L+70", "bracket_L-70", "bracket_R+70", "bracket_R-70", "stand_plate", "plinth"], (0, 0, -1), 90)]
    panel = [("floor panel with the board", ["pan_panel", "elec_board"], (0, 0, -1), 60)]
    if old:
        return head + pipes + cols + boots + covers + intake + front + bell + pan + drive + stand + panel
    return pan + drive + panel + front + bell + stand + head + pipes + cols + boots + covers + intake if "--stand-first" in sys.argv else \
        pan + drive + panel + front + bell + head + pipes + cols + stand + boots + covers + intake


def main(old):
    L = load()
    outside = {n for _, ns, _, _ in steps(old) for n in ns} | {"belt", "edition_plate"}
    on = [n for n in L if n not in outside]                       # the finished engine after ASSEMBLY stage D
    bad = 0
    for label, names, d, far in steps(old):
        hits = {}
        for n in names:
            for o in on:
                a, b = L[n], L[o]
                base = (a ^ b).volume()
                for s in list(range(1, 16)) + list(range(16, far + 1, 4)):
                    m = a.translate((d[0] * s, d[1] * s, d[2] * s))
                    A, B = m.bounding_box(), b.bounding_box()
                    if any(A[i] > B[i + 3] or B[i] > A[i + 3] for i in range(3)):
                        continue
                    v = (m ^ b).volume() - base
                    if v > TOL and v > hits.get((n, o), (0, 0))[0]:
                        hits[(n, o)] = (round(v, 1), s)
        on += names
        if label.startswith("spacer"):
            on.append("belt")
        bad += bool(hits)
        print(f"  {'HIT ' if hits else 'ok  '} {label}" + ("" if not hits else f": {dict(list(hits.items())[:4])}"), flush=True)
    if not old:
        bad += service_board_out(L)
    print("ALL CLEAR" if not bad else f"{bad} steps blocked")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main("--old" in sys.argv))
