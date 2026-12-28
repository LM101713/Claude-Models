"""Do the new looks parts (v2/looks/reg/*.json) fit the engine, and do they go on in order?

    python3.13 v2/tools/check_looks.py intake            # one set on the v2 engine (the other places stay empty)
    python3.13 v2/tools/check_looks.py intake --engine1  # the same set on engine #1
    python3.13 v2/tools/check_looks.py                   # all sets together (--engine1 too)

1. every new part against everything that stays and against the other new parts: overlap in mm3
2. gap between new parts and everything that turns, over a full turn of the crank
3. every new part is pulled 60 mm off along its `way`, past everything that went on before it
Meshes only. Bought screws and wires are checked against printed parts too (small overlaps of threads are normal:
give them a `press` allowance).
"""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshlib as ML  # noqa: E402
import pose  # noqa: E402
import spec as S  # noqa: E402

LOOKS = os.path.join(S.V2, "looks")
EPS, NEAR = 0.3, 1.2


def sets(only):
    out = []
    for f in sorted(glob.glob(os.path.join(LOOKS, "reg", "*.json"))):
        if only and os.path.basename(f)[:-5] not in only:
            continue
        out.append((os.path.basename(f)[:-5], json.load(open(f))))
    return out


def looks_path(p):
    return os.path.join(S.ROOT, p["file"]) if "/" in p["file"] else os.path.join(LOOKS, "asm", p["file"])


def base(engine1, gone):
    """(static parts, turning parts) of the engine without what the new sets replace."""
    keep = lambda n: not any(n.startswith(g) for g in gone)  # noqa: E731
    static, turn = {}, {}
    asm, core = os.path.join(S.ROOT, "skin", "assembly"), os.path.join(S.ROOT, "skin", "core")
    if engine1:
        for d in (asm, core):
            for f in sorted(os.listdir(d)):
                n = f[:-4]
                if f.endswith(".stl") and keep(n) and not n.startswith(("piston", "rod", "bush", "pin_", "bearing686", "crankpin", "segment", "end_web")):
                    (turn if n.startswith(("damper", "main_shaft")) else static)[n] = os.path.join(d, f)
    else:
        for p in ML.registry():
            if keep(p["name"]) and p.get("kind") in ("static", "crank"):
                (turn if p["kind"] == "crank" else static)[p["name"]] = ML.part_path(p)
        for f in sorted(os.listdir(asm)):                      # covers and headers v2 still borrows from engine #1
            n = f[:-4]
            if n.startswith(("valve_cover", "oil_cap", "header", "collector", "boot", "intake", "throttle", "front_cover", "accessory", "alternator", "damper", "bellhousing")) and keep(n):
                (turn if n.startswith("damper") else static)[n] = os.path.join(asm, f)
        for f in ("belt", "pulley_60T"):
            static[f] = os.path.join(core, f + ".stl")
    return {n: ML.solid(p) for n, p in static.items()}, {n: ML.solid(p) for n, p in turn.items()}


def allowed(a, b, press):
    """Allowance in mm3 between two parts (names begin with ...)."""
    best = EPS
    for x, y in ((a, b), (b, a)):
        for k, v in press.get(x, {}).items():
            if y.startswith(k):
                best = max(best, float(v))
    return best


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    e1 = "--engine1" in sys.argv
    ss = sets(only)
    if not ss:
        raise SystemExit("no looks sets registered")
    gone = [g for _, d in ss for g in d.get("replaces", [])]
    static, turn = base(e1, gone)
    parts = [dict(p, set=k) for k, d in ss for p in d["parts"] if p.get("file")]
    new = {p["name"]: ML.solid(looks_path(p)) for p in parts}
    press = {p["name"]: p.get("press", {}) for p in parts}
    turning = {p["name"] for p in parts if p.get("turns")}
    bad = 0
    print(f"{len(new)} new parts on {'engine #1' if e1 else 'v2'}: {len(static)} parts stay, {len(turn)} turn", flush=True)
    names = list(new)
    for i, a in enumerate(names):
        rest = list(static.items()) + ([] if a in turning else list(turn.items())) + [(b, new[b]) for b in names[i + 1:]]
        for b, t in rest:
            v = ML.overlap(new[a], t)
            if v > allowed(a, b, press):
                bad += 1
                print(f"  HIT  {a} x {b}: {v:.1f} mm3 (allowed {allowed(a, b, press):.1f})", flush=True)
    # a full turn: what turns (old and new) against new and old standing parts
    low = {}
    for phi in range(0, 360, 15):
        m = pose.crank(phi)
        movers = [(n, ML.moved(s, m)) for n, s in turn.items()] + [(n, ML.moved(new[n], m)) for n in turning]
        for n, s in movers:
            others = [(b, new[b]) for b in names if b not in turning] + (list(static.items()) if n in turning else [])
            for b, t in others:
                if allowed(n, b, press) > EPS or b.startswith(("bearing608", "pulley_60T", "spacer", "belt")):
                    continue
                g = ML.gap(s, t, NEAR)
                if g < NEAR and g < low.get((n, b), (9, 0))[0]:
                    low[(n, b)] = (g, phi)
    for (n, b), (g, phi) in sorted(low.items(), key=lambda kv: kv[1][0]):
        hit = g < S.MIN_GAP
        bad += hit
        print(f"  {'HIT ' if hit else 'near'} turning {n} to {b}: {g:.2f} mm at {phi} deg", flush=True)
    # goes on in order
    steps = {}
    for p in parts:
        if p.get("way"):
            steps.setdefault((p.get("order", 0), tuple(p["way"])), []).append(p["name"])
    done = {**static, **turn}
    for (order, way), group in sorted(steps.items()):
        w = np.asarray(way, float) / np.linalg.norm(way)
        for a in group:
            for b, t in done.items():
                b0 = ML.overlap(new[a], t)
                for d in np.r_[0.5, 1.0, np.arange(2, 61, 2.0)]:
                    s = new[a].translate(tuple(w * d))
                    if not ML.boxes_apart(s, t) and (s ^ t).volume() - b0 > 0.5:
                        bad += 1
                        print(f"  HIT  {a} cannot come off along {way}: touches {b} after {d:.1f} mm", flush=True)
                        break
        done.update({a: new[a] for a in group})
        print(f"  step {order}: {', '.join(group)}", flush=True)
    print("ALL CLEAR" if not bad else f"{bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
