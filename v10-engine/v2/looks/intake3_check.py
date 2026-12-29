"""Print and access checks for the intake set (after intake3.py).

    python3.13 v2/looks/intake3_check.py                    # needle lanes + every printed part: overhangs, islands, slicer
    python3.13 v2/looks/intake3_check.py manifold --nogcode # one part, without the slicer

overhang  = face area leaning out more than 47 deg from upright (45 deg faces pass), not on the bed
island    = something that starts printing in mid-air
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "tools")]
import meshlib as ML  # noqa: E402
import spec as S  # noqa: E402
from intake3_tools import cyl, on_bank  # noqa: E402

C = S.C
PROFILE = os.path.join(S.ROOT, "tools", "slicer", "h2s_like.ini")


def parts():
    return json.load(open(os.path.join(HERE, "reg", "intake.json")))["parts"]


def lanes():
    """Oil needle: 6 mm wide, along the bores, from the head's top up, at every cylinder. The set must not touch it."""
    bad, near = 0, {}
    ps = [(p["name"], ML.solid(os.path.join(HERE, "asm", p["file"]))) for p in parts()]
    top = C.DECK_DIST + C.HEAD_H
    for s, xs in (("A", C.BANK_A_CYL_X), ("B", C.BANK_B_CYL_X)):
        for x in xs:
            lane = on_bank(cyl(3.0, top + 0.01, top + 120, x, C.RAIL_OFFSET), s)
            for n, m in ps:
                if ML.overlap(m, lane) > 0:
                    bad += 1
                    print(f"  HIT  {n} is in the needle lane of bank {s}, x {x}")
                near[n] = min(near.get(n, 9), ML.gap(m, lane, 6.0))
    print(f"needle lanes (8, 6 mm wide): {'FREE' if not bad else 'BLOCKED'}; nearest to a lane's edge: "
          + ", ".join(f"{n} {g:.1f} mm" for n, g in sorted(near.items(), key=lambda t: t[1])[:3]))
    return bad


def overhangs(m, limit=47.0):
    n, a = m.face_normals, m.area_faces
    bed = m.triangles[:, :, 2].max(1) < 0.05
    down = (n[:, 2] < -math.sin(math.radians(limit))) & ~bed
    out = []
    if down.any():
        for g in m.submesh([np.nonzero(down)[0]], append=True).split(only_watertight=False):
            if g.area > 2.0:
                worst = math.degrees(math.asin(min(1, -g.face_normals[:, 2].min())))
                out.append((round(float(g.area), 1), [round(float(v), 1) for v in g.extents], [round(float(v), 1) for v in g.bounds.mean(0)], round(worst)))
    return sorted(out, key=lambda t: -t[0]), float(a[down].sum())


def islands(m, h):
    """Every layer against the one below."""
    s = Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    prev, out, wide = None, [], []
    for z in np.r_[0.1, np.arange(0.2 + h / 2, m.bounds[1][2], h)]:
        rings = [Polygon(r).buffer(0) for r in s.slice(float(z)).to_polygons() if len(r) > 2]
        # outer rings and holes: even-odd by area
        cur = Polygon()
        for r in sorted(rings, key=lambda g: -g.area):
            cur = cur.symmetric_difference(r)
        polys = [g for g in getattr(cur, "geoms", [cur]) if g.area > 0]
        if prev is not None:
            for g in polys:
                if g.area > 0.5 and g.intersection(prev).area < 0.02 * g.area:
                    c = g.representative_point()
                    out.append((round(float(z), 1), round(g.area, 1), (round(c.x), round(c.y))))
            new = cur.difference(prev.buffer(h * 1.15)).buffer(-1.0)
            if new.area > 0.5:
                n2 = new.buffer(1.0)
                b = n2.bounds
                wide.append((round(float(z), 1), round(n2.area, 1), (round(b[2] - b[0], 1), round(b[3] - b[1], 1)), (round((b[0] + b[2]) / 2), round((b[1] + b[3]) / 2))))
        prev = unary_union(polys)
    return out, wide


def gcode(path, p):
    dens = {"ASA": 1.07, "PETG": 1.27}[p["material"]]
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "o.gcode")
        cmd = ["prusa-slicer", "--export-gcode", "--load", PROFILE, "--layer-height", str(p["layer"]), "--first-layer-height", "0.2", "--perimeters", str(p["walls"]),
               "--fill-density", f"{p['infill']}%", "--fill-pattern", "rectilinear" if p["infill"] >= 100 else p.get("pattern", "gyroid"), "--top-solid-layers", "5", "--bottom-solid-layers", "4",
               "--filament-density", str(dens), "--max-volumetric-speed", "18", "--brim-width", str(p["brim"]), "--brim-separation", "0.1",
               "--infill-every-layers", "2" if p["layer"] >= 0.2 else "1", "--center", "160,160", "--output", out, path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        log = r.stdout + r.stderr
        g = open(out, errors="ignore").read()[-20000:] if os.path.exists(out) else ""
    t = re.search(r"estimated printing time \(normal mode\) = ([^\n]+)", g)
    w = re.search(r"total filament used \[g\] = ([\d.]+)", g)
    h = sum(int(v) * {"d": 24, "h": 1, "m": 1 / 60, "s": 1 / 3600}[u] for v, u in re.findall(r"(\d+)([dhms])", t.group(1))) if t else 0.0
    k = re.search(r"Detected print stability issues:\s*\n\s*\n[^\n]*\n([^\n]+)", log)
    warn = k.group(1).strip() if k else " | ".join(x.strip() for x in log.splitlines() if "error" in x.lower() or "outside" in x)
    return h, float(w.group(1)) if w else 0.0, warn


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    bad = lanes() if not only else 0
    tot_h = tot_g = 0
    for p in parts():
        if not p["print"] or (only and p["name"] not in only):
            continue
        path = os.path.join(HERE, "print", p["print"])
        m = trimesh.load(path, force="mesh")
        ov, _ = overhangs(m)
        isl, wide = islands(m, p["layer"])
        e = m.extents
        line = f"{p['print']:28s} x{p['qty']}  {e[0]:5.1f} x {e[1]:5.1f} x {e[2]:5.1f} mm  closed {m.is_watertight}  bodies {m.body_count}"
        if "--nogcode" not in sys.argv:
            h, g, warn = gcode(path, p)
            tot_h, tot_g = tot_h + h * p["qty"], tot_g + g * p["qty"]
            line += f"  {h:.2f} h  {g:.1f} g each" + (f"  slicer: {warn}" if warn else "")
        print(line, flush=True)
        for o in ov[:7]:
            print(f"      overhang {o[0]} mm2, size {o[1]}, at {o[2]}, worst {o[3]} deg")
        for i in isl[:8]:
            print(f"      ISLAND z {i[0]}: {i[1]} mm2 at {i[2]}")
        for w in sorted(wide, key=lambda t: -t[1])[:4]:
            print(f"      flat ceiling z {w[0]}: {w[1]} mm2 in {w[2]} at {w[3]}")
        bad += len(isl)
    if tot_h:
        print(f"TOTAL {tot_h:.1f} h, {tot_g:.0f} g")
    print("ok" if not bad else f"{bad} problems")


if __name__ == "__main__":
    main()
