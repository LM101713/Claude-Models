"""
Slices the fidgets with Bambu Studio's own 0.20 mm Standard presets, one project per fidget and printer in profiles/,
then reads the print paths back to make sure rings never touch.

    python profiles.py BAMBU_STUDIO_DIR      (the folder holding bin/ and share/BambuStudio)
"""
import collections, importlib.util, json, math, os, re, sys, tempfile, zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from shapely.geometry import LineString
from shapely.ops import unary_union

from fidget import HERE, Fidget, variants

spec = importlib.util.spec_from_file_location("slicing", f"{HERE}/../spikeroll-mini/profiles.py")
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)


def arc(kind, x, y, nx, ny, q):
    """Points along a G1 line or a G2 / G3 arc (Bambu Studio writes rounded corners as arcs)."""
    if kind not in "23": return [(x, y), (nx, ny)]
    cx, cy = x + float(q.get("I", 0)), y + float(q.get("J", 0)); r = math.hypot(x - cx, y - cy)
    a, b = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx); d = (b - a) % (2 * math.pi)
    if kind == "2": d -= 2 * math.pi
    n = max(2, int(abs(d) * r / .3) + 1); return [(cx + r * math.cos(a + d * i / n), cy + r * math.sin(a + d * i / n)) for i in range(n)] + [(nx, ny)]


def paths(job):
    """Islands of plastic on each layer, and the narrowest air gap between rings, with every line drawn at its real width."""
    f, rings, height = job; g = zipfile.ZipFile(f).read("Metadata/plate_1.gcode").decode()
    lay, z, w, x, y, rel, feat = collections.defaultdict(list), 0., .42, 0., 0., [], ""
    for l in g.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = float(l[11:])
        elif l.startswith("; LINE_WIDTH:"): w = float(l[13:])
        elif l.startswith("; FEATURE:"): feat = l[10:].strip()
        elif l[:3] in ("G1 ", "G2 ", "G3 ", "G0 "):
            q = dict(re.findall(r"([XYEIJ])(-?[\d.]+)", l)); nx, ny = float(q.get("X", x)), float(q.get("Y", y))
            if float(q.get("E", 0)) > 0 and (nx, ny) != (x, y) and z and feat not in ("Custom", "Prime tower"): lay[round(z, 2)].append(LineString(arc(l[1], x, y, nx, ny, q)).buffer(w / 2, 3))
            x, y = nx, ny
    out = {}
    for k in [q for i, q in enumerate(sorted(lay)) if q <= height + .01 and (i < 3 or i % 4 == 0)]:
        u = unary_union(lay[k]); geo = sorted(getattr(u, "geoms", [u]), key=lambda s: -s.convex_hull.area); geo = [s for s in geo if s.area > 1]
        out[k] = (len(geo), min((a.distance(b) for a, b in zip(geo, geo[1:])), default=9))
    first = min(out)
    return dict(layers_checked=len(out), layers_with_all_rings_separate=sum(n == rings for n, _ in out.values()), first_layer_gap_mm=round(out[first][1], 2),
                narrowest_gap_mm=round(min(d for _, d in out.values()), 2), supports="; FEATURE: Support" in g)


def main(bs, only_read=False):
    tmp = tempfile.mkdtemp(); os.makedirs(f"{HERE}/profiles", exist_ok=True); jobs = [(n, k) for n, _ in variants() for k in p.PRINTERS]

    def go(j):
        n, k = j; t = f"{tmp}/{n}"
        if only_read: return f"{n}_{k}", p.read(f"{HERE}/profiles/{n}_{k}.3mf")
        r, out = p.job(bs, k, t, stl=f"{HERE}/models/{n}.stl", title=n.replace("_", " "))
        if not os.path.exists(out): raise SystemExit(f"{n} {k}: {(r.stdout + r.stderr)[-1500:]}")
        f = f"{HERE}/profiles/{n}_{k}.3mf"; p.mark(out, f); return f"{n}_{k}", p.read(f)
    with ThreadPoolExecutor(4) as ex: res = dict(ex.map(go, jobs))
    parts = {n: len(Fidget(P).rings) + 1 for n, P in variants()}
    with ProcessPoolExecutor(4) as ex:
        chk = ex.map(paths, [(f"{HERE}/profiles/{n}_{k}.3mf", parts[n], P.height) for n, P in variants() for k in p.PRINTERS])
        for j, c in zip(jobs, chk): res["_".join(j)]["paths"] = c
    json.dump(res, open(f"{HERE}/profiles/estimates.json", "w"), indent=1)
    for k, v in res.items(): print(k, v["minutes"], "min", v["grams"], "g", v["paths"], [w.split('"')[1] for w in v["warnings"]])


if __name__ == "__main__":
    main(sys.argv[1], "--read" in sys.argv)      # --read: skip slicing, only re-check the saved projects
