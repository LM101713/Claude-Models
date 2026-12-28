"""Slice every concept with the same settings and print filament, time and shape measurements."""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, trimesh
import geometry as G
tmp = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
runs = [(k, f) for k in G.MODELS for f in ("15%", "8%")]
here = os.path.dirname(os.path.abspath(__file__))
info = {}
for k in G.MODELS:
    V, F, _ = G.build(k, .5); G.save_stl(f"{tmp}/{k}.stl", V, F)
    m = trimesh.Trimesh(V, F, process=False)
    c, a, n = m.triangles_center, m.area_faces, m.face_normals
    side = (c[:, 2] > 1) & (np.hypot(c[:, 0], c[:, 1]) > 9)
    oh = np.degrees(np.arcsin(np.clip(-n[:, 2], -1, 1)))
    w = np.argsort(oh[side]); cum = np.cumsum(a[side][w]) / a[side].sum()
    info[k] = dict(watertight=bool(m.is_watertight), shells=int(m.body_count), volume_cm3=round(float(m.volume) / 1e3, 1),
                   size_mm=[round(float(x), 1) for x in m.extents], steepest_overhang_deg=round(float(oh[side].max()), 1),
                   overhang_p99_deg=round(float(oh[side][w][np.searchsorted(cum, .99)]), 1),
                   area_over_45_pct=round(float(100 * a[side & (oh > 45)].sum() / a[side].sum()), 2))
def go(r):
    k, f = r; g = f"{tmp}/{k}_{f[:-1]}.gcode"
    p = subprocess.run(["prusa-slicer", "--load", f"{here}/slicer.ini", "--fill-density", f, "--center", "128,128", "-g", "-o", g, f"{tmp}/{k}.stl"], capture_output=True, text=True)
    t = open(g).read()
    gr = float(re.search(r"total filament used \[g\] = ([\d.]+)|filament used \[g\] = ([\d.]+)", t).group(0).split("=")[1])
    s = re.search(r"estimated printing time \(normal mode\) = (.*)", t).group(1)
    q = {u: int(v) for v, u in re.findall(r"(\d+)([hms])", s)}
    return k, f, gr, q.get("h", 0) * 60 + q.get("m", 0) + q.get("s", 0) / 60, [l for l in p.stdout.splitlines() + p.stderr.splitlines() if "arning" in l or "tabil" in l]
with ThreadPoolExecutor(4) as ex:
    for k, f, g, t, w in ex.map(go, runs):
        info[k][f"infill_{f[:-1]}"] = dict(grams=round(g, 1), minutes=round(t)); info[k].setdefault("warnings", w)
json.dump(info, open(f"{here}/measurements.json", "w"), indent=1)
for k, v in info.items(): print(k, v)
