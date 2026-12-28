"""
Rechecks the three SpikeRoll sizes from the exported files: mesh, overhangs over the WHOLE part (ends, sockets and
loop included), and how thick every spike tip is. Writes recheck.json.

    python recheck.py
"""
import json, os
from concurrent.futures import ProcessPoolExecutor

import manifold3d
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FILES = {"Regular": ("spikeroll-v2/models/SpikeRoll_V2", 76.0, .20, 1.8), "Mini": ("spikeroll-mini/models/SpikeRoll_Mini", 60.0, .20, 1.6),
         "Keychain": ("spikeroll-keychain/models/SpikeRoll_Keychain", 31.0, .24, 1.4)}
LINE = .42


def tips(m, L, rim, layer):
    """Every spike tip on the side: width across 0.4 mm below the tip, around and along the print height."""
    V = np.asarray(m.vertices); r = np.hypot(V[:, 0], V[:, 1]); th = np.arctan2(V[:, 1], V[:, 0])
    ok = (V[:, 2] > rim + 1.2) & (V[:, 2] < L - rim - 1.2) & (r > .5 * r.max()); V, r, th = V[ok], r[ok], th[ok]
    X = np.c_[th * r.mean(), V[:, 2]]; per = 2 * np.pi * r.mean()
    X3 = np.concatenate([X, X + [per, 0], X - [per, 0]]); R3 = np.tile(r, 3); T = cKDTree(X3)
    near = T.query_ball_point(X, .75); peak = np.array([r[i] >= R3[n].max() - 1e-6 for i, n in enumerate(near)])
    out = []
    for i in np.flatnonzero(peak):
        n = np.array(T.query_ball_point(X[i], 5.)); d = X3[n] - X[i]; h = r[i] - R3[n]
        w = []
        for ax in (0, 1):
            line = np.abs(d[:, 1 - ax]) < .16; a, hh = d[line, ax], h[line]; o = np.argsort(a); a, hh = a[o], hh[o]
            up, dn = a[(a > 0) & (hh > .4)], a[(a < 0) & (hh > .4)]
            w.append((up.min() if len(up) else 5) - (dn.max() if len(dn) else -5))
        prom = np.percentile(h, 98)
        if prom > .5 and max(w) < 9: out.append((w[0], w[1], prom))
    return np.array(out)


def one(k):
    path, L, layer, rim = FILES[k]; m = trimesh.load(f"{ROOT}/{path}.stl"); t = trimesh.load(f"{ROOT}/{path}.3mf", force="mesh")
    n, a, c = m.face_normals, m.area_faces, m.triangles_center; down = np.degrees(np.arcsin(np.clip(-n[:, 2], -1, 1))); bed = c[:, 2] < .01
    mf = manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    e = np.sort(m.edges, 1); u, cnt = np.unique(e, axis=0, return_counts=True)
    over = ~bed & (down > 45.5); worst = np.argmax(np.where(bed, -1, down)); w = tips(m, L, rim, layer)
    return k, dict(watertight=bool(m.is_watertight), winding_ok=bool(m.is_winding_consistent), shells=int(m.body_count), edges_not_shared_by_two=int((cnt != 2).sum()),
        zero_area_faces=int((a < 1e-9).sum()), duplicate_faces=int(len(m.faces) - len(np.unique(np.sort(m.faces, 1), axis=0))), manifold_library=str(mf.status()).split(".")[-1],
        stl_matches_3mf=bool(abs(m.volume - t.volume) < 1), size_mm=[round(float(x), 1) for x in m.extents],
        steepest_overhang_deg=round(float(down[worst]), 1), steepest_at_mm=[round(float(np.hypot(*c[worst, :2])), 1), round(float(c[worst, 2]), 1)],
        area_past_45_5_mm2=round(float(a[over].sum()), 2), tips_measured=len(w), narrowest_tip_around_mm=round(float(w[:, 0].min()), 2), narrowest_tip_along_mm=round(float(w[:, 1].min()), 2),
        lines_across_narrowest_tip=round(float(w[:, 0].min() / LINE), 1), layers_through_narrowest_tip=round(float(w[:, 1].min() / layer), 1))


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: res = dict(ex.map(one, FILES))
    json.dump(res, open(f"{HERE}/recheck.json", "w"), indent=1)
    for k in res["Regular"]: print(f"{k:32}", *[f"{str(res[s][k]):>22}" for s in res])
