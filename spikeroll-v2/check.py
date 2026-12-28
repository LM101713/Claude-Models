"""
Checks the files in models/ as a printer would receive them: re-reads each STL and 3MF from disk,
measures them, and slices them. Writes models/checks.json.

    python check.py           needs numpy, scipy, trimesh, shapely, manifold3d, networkx, lxml; prusa-slicer on PATH
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import manifold3d, numpy as np, trimesh
from shapely.geometry import Polygon
from spikeroll import VARIANTS, Roller

HERE = os.path.dirname(os.path.abspath(__file__)); MD = f"{HERE}/models"


def layers(m, L, dz=.2):
    """Outline of every printed layer: islands, sideways growth, and what a 0.42 mm line cannot reach."""
    zs = np.arange(dz / 2, L, dz)
    secs = m.section_multiplane([0, 0, 0], [0, 0, 1], zs)
    islands, grow, lost, prev = 0, 0., 0., None
    for z, s in zip(zs, secs):
        T = s.metadata["to_3D"]
        polys = []
        for p in s.polygons_full:
            c = np.asarray(p.exterior.coords); polys.append(Polygon((np.c_[c, np.zeros(len(c)), np.ones(len(c))] @ T.T)[:, :2]))
        islands = max(islands, len(polys))
        p = max(polys, key=lambda q: q.area)
        if prev is not None and z > .4:
            pts = np.asarray(p.exterior.coords)[::2]
            from shapely import points, distance
            out = distance(points(pts), prev); grow = max(grow, float(out.max()))
        prev = p
        o = p.buffer(-.21).buffer(.2101)
        from shapely import points, distance
        lost = max(lost, float(distance(points(np.asarray(p.exterior.coords)[::2]), o).max()))
    return dict(layers=len(zs), regions_per_layer_max=islands, max_sideways_growth_mm=round(grow, 3), max_tip_loss_mm=round(lost, 2))


def rolling(V, L):
    """Resting height of each end while rolling on a flat table: ripple and left/right difference."""
    f = np.linspace(0, 2 * np.pi, 1440, endpoint=False); D = np.c_[np.cos(f), np.sin(f)]
    s = [(V[k][:, :2] @ D.T).max(0) for k in (V[:, 2] < L / 2, V[:, 2] >= L / 2)]
    return dict(ripple_mm=round(float(max(np.ptp(x) for x in s)), 2), end_height_mm=[round(float(x.mean()), 2) for x in s],
                tilt_max_mm=round(float(np.abs(s[0] - s[1]).max()), 2))


def geometry(name):
    P = VARIANTS[name]; m = trimesh.load(f"{MD}/{name}.stl"); t = trimesh.load(f"{MD}/{name}.3mf", force="mesh")
    n, a, c = m.face_normals, m.area_faces, m.triangles_center; r = np.hypot(c[:, 0], c[:, 1])
    side = (c[:, 2] > P.rim_height) & (c[:, 2] < P.length - P.rim_height) & (r > P.dish_diameter / 2 + .5)   # not the dish or socket
    oh = np.degrees(np.arcsin(np.clip(-n[:, 2], -1, 1)))
    mf = manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    out = dict(
        watertight=bool(m.is_watertight), consistent_winding=bool(m.is_winding_consistent), shells=int(m.body_count),
        manifold_library_status=str(mf.status()).split(".")[-1], degenerate_faces=int((a < 1e-7).sum()),
        side_surface_folds=int(((n[side, 0] * c[side, 0] + n[side, 1] * c[side, 1]) <= 0).sum()),
        stl_and_3mf_volume_match=bool(abs(m.volume - t.volume) < 1), triangles=len(m.faces),
        size_mm=[round(float(x), 2) for x in m.extents], volume_cm3=round(float(m.volume) / 1e3, 1), lowest_z=round(float(m.bounds[0, 2]), 4),
        steepest_overhang_deg=round(float(oh[side].max()), 1), side_area_over_45_pct=round(float(100 * a[side & (oh > 45)].sum() / a[side].sum()), 2),
        bed_contact_mm2=round(float(a[(n[:, 2] < -.99) & (c[:, 2] < .01)].sum())))
    out.update(layers(m, P.length)); out["rolling"] = rolling(np.asarray(m.vertices), P.length)
    return out


def slice_(job):
    name, infill, walls, pat, tmp = job; g = f"{tmp}/{name}_{infill}_{walls}_{pat}.gcode"
    p = subprocess.run(["prusa-slicer", "--load", f"{HERE}/slicer.ini", "--fill-density", f"{infill}%", "--perimeters", str(walls), "--fill-pattern", pat, "-g", "-o", g, f"{MD}/{name}.stl"], capture_output=True, text=True)
    t = open(g).read(); q = {u: int(v) for v, u in re.findall(r"(\d+)([hms])", re.search(r"normal mode\) = (.*)", t).group(1))}
    log = p.stdout + p.stderr
    return name, f"{walls} walls, {infill}% {pat}", dict(grams=round(float(re.search(r"filament used \[g\] = ([\d.]+)", t).group(1)), 1),
        minutes=round(q.get("h", 0) * 60 + q.get("m", 0) + q.get("s", 0) / 60), warnings=[l.strip() for l in log.splitlines() if re.search("adhesion|floating|loose|empty layer", l, re.I)])


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(); names = list(VARIANTS)
    jobs = [(names[0], 10, 2, "gyroid", tmp), (names[0], 15, 2, "gyroid", tmp), (names[0], 10, 3, "lightning", tmp), (names[1], 10, 2, "gyroid", tmp)]
    with ThreadPoolExecutor(4) as ex:
        sl = list(ex.map(slice_, jobs))
    res = {n: geometry(n) for n in names}
    for n, k, v in sl: res[n].setdefault("slicer_estimates", {})[k] = v
    json.dump(res, open(f"{MD}/checks.json", "w"), indent=1); print(json.dumps(res, indent=1))
