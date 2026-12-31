"""Measured checks on the exported STL files. Writes models/checks.json."""
import json, os, itertools, numpy as np, trimesh
from concurrent.futures import ProcessPoolExecutor
from common import *
import shapely
from shapely.ops import unary_union


def layers(m, zs):
    out = []
    for z in zs:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None:
            out.append(shapely.Polygon()); continue
        p, M = s.to_2D()
        g = unary_union(list(p.polygons_full))
        out.append(shapely.affinity.affine_transform(g, [M[0, 0], M[0, 1], M[1, 0], M[1, 1], M[0, 3], M[1, 3]]))
    return out


def part(n):
    m = load(n); r = dict(watertight=bool(m.is_watertight and m.is_winding_consistent), volume_cm3=round(float(m.volume) / 1000, 2),
                          bodies=int(m.body_count), size=[round(float(v), 1) for v in m.extents], min_z=round(float(m.bounds[0][2]), 3))
    # unsupported span: what a layer adds beyond the layer below grown by 0.2 mm (45 degrees at 0.2 mm layers)
    h = 0.2; zs = np.arange(h / 2, m.extents[2], h)
    L = layers(m, m.bounds[0][2] + zs + 1e-4); worst, wz = 0.0, None
    if not n.startswith(("01_fascia_GOLD", "02_dial_BLACK")):
        for a, b, z in zip(L, L[1:], zs[1:]):
            d = b.difference(a.buffer(h * 1.12))
            for g in getattr(d, "geoms", [d]):
                if g.area > 0.05:
                    w = 2 * shapely.maximum_inscribed_circle(g, tolerance=0.05).length
                    if w > worst: worst, wz = w, float(z)
    r["widest_unsupported_mm"] = round(worst, 2); r["at_z"] = None if wz is None else round(wz, 1)
    # thinnest solid region on the layer: share of area lost when opened by 0.4 mm
    if "GOLD" in n and n.startswith("01") or "BLACK" in n and n.startswith("02"):
        g = L[1]; op = g.buffer(-0.21).buffer(0.21); r["detail_thinner_than_0.42mm_pct"] = round(100 * (1 - op.area / g.area), 2)
    return n, r


def clash(job):
    a, Ma, b, Mb = job
    x, y = load(a), load(b); x.apply_transform(Ma); y.apply_transform(Mb)
    if (x.bounds[0] > y.bounds[1] + .01).any() or (y.bounds[0] > x.bounds[1] + .01).any():
        return None
    try:
        i = trimesh.boolean.intersection([x, y], engine="manifold"); v = float(i.volume) if len(i.vertices) else 0.0
    except Exception as e:
        return a, b, str(e)
    return a, b, round(v, 3)


def main():
    asm, info = assembly()
    J = [(a, asm[a], b, asm[b]) for a, b in itertools.combinations(asm, 2)]
    with ProcessPoolExecutor(4) as ex:
        fa = ex.map(part, names()); fb = ex.map(clash, J, chunksize=8)
        parts = dict(fa); cl = [c for c in fb if c]
    bad = [c for c in cl if isinstance(c[2], str) or c[2] > 0.05]
    plates = {}
    for nm, (PL, bed) in PLATES.items():
        ms = {n: placed(n, p) for n, p in PL.items()}
        b = np.array([m.bounds for m in ms.values()]); foot = {}
        for n, m in ms.items():
            foot.setdefault(n[:2] + (n if n[:2] in ("13", "14") else ""), []).append(unary_union([g for g in layers(m, [0.3, 1.0]) if not g.is_empty]))
        foot = {k: unary_union(v) for k, v in foot.items() if v}
        gap = min([foot[x].distance(foot[y]) for x, y in itertools.combinations(foot, 2)] or [99])
        plates[nm] = dict(bed=bed, used_min=b[:, 0].min(0)[:2].round(1).tolist(), used_max=b[:, 1].max(0)[:2].round(1).tolist(), tallest=round(float(b[:, 1, 2].max()), 1), smallest_gap=round(gap, 1))
    json.dump(dict(parts=parts, clashes=bad, touching_pairs=cl, plates=plates, assembly=info), open(os.path.join(HERE, "models/checks.json"), "w"), indent=1)
    for n, r in parts.items(): print(n, r)
    print("CLASHES", bad); print(plates); print(info)


if __name__ == "__main__":
    main()
