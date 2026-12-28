"""Spin the whole v2 engine in the computer: does anything hit, and how close does it come?

    python3.13 v2/tools/check_motion.py                 # v2, 15 deg steps
    python3.13 v2/tools/check_motion.py --step 5
    python3.13 v2/tools/check_motion.py --v1            # the same tool on engine #1's meshes (proves the tool)

Uses only the exported meshes and v2/pose.py, never the part scripts: it cannot inherit their
mistakes. Pairs that are joined on purpose are listed in JOINED. Writes v2/docs/MOTION_REPORT.md.
"""
import argparse
import glob
import multiprocessing as mp
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshlib as ML  # noqa: E402
import pose  # noqa: E402
import spec as S  # noqa: E402

C = S.C
REACH = 3.0
# kinds of parts that belong together (press fits, screws in their holes, a bearing on its pin ...)
JOINED = [{"rod", "rod"}, {"piston", "piston"}, {"crank", "crank"}]
_W = {}


def _v1():
    """Engine #1 from skin/core + skin/assembly (drawn at crank angle 0, crank 0.3 mm forward)."""
    core, asm = os.path.join(S.ROOT, "skin", "core"), os.path.join(S.ROOT, "skin", "assembly")
    inv = np.linalg.inv
    S_DX = np.eye(4)
    S_DX[0, 3] = C.CRANK_DX
    rods, pistons, crank, static = {}, {}, [], []
    for c in range(1, 9):
        rods[c] = [("rod", ML.moved(ML.solid(f"{core}/rod_{c}.stl"), inv(S_DX @ pose.rod(c, 0))))]
        rods[c].append(("bearing", ML.moved(ML.solid(f"{core}/bearing686_{c}.stl"), inv(S_DX @ pose.rod(c, 0)))))
        pistons[c] = [("piston", ML.moved(ML.solid(f"{core}/piston_{c}.stl"), inv(pose.piston(c, 0))))]
    for f in sorted(glob.glob(core + "/*.stl")):
        n = os.path.basename(f)[:-4]
        if n.startswith(("crankpin", "segment", "end_web", "main_shaft")):
            crank.append((n, ML.solid(f)))
        elif n.startswith(("valley_beam", "end_plate", "rail_")):
            static.append((n, ML.solid(f)))
    for n in ("crankcase", "bank_A", "bank_B", "head_A", "head_B", "pan"):
        static.append((n, ML.solid(f"{asm}/{n}.stl")))
    return rods, pistons, crank, static, S_DX


def _v2():
    rods, pistons, crank, static = {c: [] for c in range(1, 9)}, {c: [] for c in range(1, 9)}, [], []
    for p in ML.registry():
        k = p.get("kind")
        if k in ("rod", "piston"):
            s = ML.solid(ML.part_path(p))
            for c in range(1, 9):
                (rods if k == "rod" else pistons)[c].append((p["name"], s))
        elif k == "crank":
            crank.append((p["name"], ML.solid(ML.part_path(p))))
        elif k == "static":
            static.append((p["name"], ML.solid(ML.part_path(p))))
    return rods, pistons, crank, static, np.eye(4)


def _init(v1):
    _W["m"] = _v1() if v1 else _v2()


def _kind(n):
    return n.rstrip("0123456789").rstrip("_AB").rstrip("_") if n[-1:].isdigit() or n.endswith(("_A", "_B")) else n


def _at(args):
    phi, tol, measure = args
    rods, pistons, crank, static, dx = _W["m"]
    hits, near = [], {}
    mov = []                                                  # (group, name, solid)
    for n, s in crank:
        mov.append((("crank", 0), n, ML.moved(s, pose.crank(phi))))
    for c in range(1, 9):
        for n, s in rods[c]:
            mov.append((("rod", c), n, ML.moved(s, dx @ pose.rod(c, phi))))
        for n, s in pistons[c]:
            mov.append((("piston", c), n, ML.moved(s, pose.piston(c, phi))))
    pairs = []
    for i, (g1, n1, a) in enumerate(mov):
        for g2, n2, b in mov[i + 1:]:
            if g1 != g2:
                pairs.append((g1, n1, a, g2, n2, b))
        for n2, b in static:
            pairs.append((g1, n1, a, ("static", 0), n2, b))
    for g1, n1, a, g2, n2, b in pairs:
        if ML.boxes_apart(a, b, REACH if measure else 0.0):
            continue
        if _joined(g1, n1, g2, n2):
            continue
        v = ML.overlap(a, b)
        w1 = n1 + (f"_{g1[1]}" if g1[1] else "")
        w2 = n2 + (f"_{g2[1]}" if g2[1] else "")
        if v > tol:
            hits.append((phi, w1, w2, round(v, 2)))
        elif measure:
            d = a.min_gap(b, REACH)
            if d < REACH:
                key = tuple(sorted((_kind(n1), _kind(n2))))
                if key not in near or d < near[key][0]:
                    near[key] = (d, phi, w1, w2)
    return hits, near


def _joined(g1, n1, g2, n2):
    """Designed contacts between different groups."""
    a, b = sorted(((g1, n1), (g2, n2)), key=lambda t: t[0][0])
    kinds = {a[0][0], b[0][0]}
    names = (n1, n2)
    if kinds == {"crank", "rod"}:                       # the bearing sits on its crankpin between land, spacer and collar
        return any(n.startswith("bearing") for n in names) or any("pin" in n for n in names)
    if kinds == {"piston", "rod"} and g1[1] == g2[1]:   # small end on its wrist pin
        return any(n.startswith(("bush", "wrist", "wpin")) for n in names)
    if "static" in kinds:
        if any(n.startswith("lug_bush") for n in names) and any(n.startswith("rail") for n in names):
            return True
        if any(n.startswith(("main_shaft", "crank_shaft")) for n in names) and any(n.startswith(("end_plate", "bearing608", "spacer", "pulley", "damper")) for n in names):
            return True
    return False


def run(step=15.0, v1=False, tol=0.05, procs=2, measure=True):
    t = time.time()
    phis = np.arange(0.0, 360.0, step)
    with mp.get_context("spawn").Pool(procs, initializer=_init, initargs=(v1,)) as pool:
        res = pool.map(_at, [(float(p), tol, measure) for p in phis], chunksize=1)
    hits = [h for r in res for h in r[0]]
    near = {}
    for r in res:
        for k, v in r[1].items():
            if k not in near or v[0] < near[k][0]:
                near[k] = v
    return hits, near, time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=15.0)
    ap.add_argument("--v1", action="store_true")
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    hits, near, dt = run(a.step, a.v1, procs=a.procs)
    seen = {}
    for phi, n1, n2, v in hits:
        k = (n1, n2)
        if k not in seen or v > seen[k][1]:
            seen[k] = (phi, v)
    L = [f"# Motion check ({'engine #1' if a.v1 else 'v2'})", "",
         f"Made by `v2/tools/check_motion.py`, {len(np.arange(0, 360, a.step))} crank angles, {dt:.0f} s. Meshes only.", "",
         f"**{'NO COLLISIONS' if not hits else str(len(seen)) + ' PAIRS HIT'}**", ""]
    for (n1, n2), (phi, v) in sorted(seen.items(), key=lambda kv: -kv[1][1])[:40]:
        L.append(f"* HIT {n1} x {n2}: {v} mm3 at {phi:.0f} deg")
    L += ["", "| Parts | Smallest gap (mm) | At | Where |", "|---|---|---|---|"]
    for k, (d, phi, n1, n2) in sorted(near.items(), key=lambda kv: kv[1][0]):
        L.append(f"| {k[0]} / {k[1]} | {d:.2f}{' **LOW**' if d < S.MIN_GAP else ''} | {phi:.0f} deg | {n1} vs {n2} |")
    txt = "\n".join(L)
    print(txt)
    if not a.v1:
        with open(os.path.join(S.V2, "docs", "MOTION_REPORT.md"), "w") as f:
            f.write(txt + "\n")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
