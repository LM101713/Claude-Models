"""
Checks the exported fidgets: mesh of every ring, overhangs, gaps, and a rigid-body simulation of each pair of
neighbouring rings (slide, twist, and trying to work a ring loose). Writes models/checks.json.

    python check.py

The simulation treats rings as rigid. Real walls flex a little, so it cannot prove a print holds together.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import manifold3d as m3
import numpy as np
import trimesh

from fidget import HERE, Fidget, variants


def solid(m):
    s = m3.Manifold(m3.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))); assert s.status() == m3.Error.NoError; return s


def pose(s, H, dz=0., twist=0., dx=0., dy=0., tilt=0., way=0.):
    """Move a ring about its own centre. Angles in degrees; way = direction of the tilt axis."""
    return s.translate((0, 0, -H / 2)).rotate((0, 0, twist - way)).rotate((tilt, 0, 0)).rotate((0, 0, way)).translate((dx, dy, H / 2 + dz))


def limit(hits, hi, n=22):
    lo = 0.
    for _ in range(n):
        mid = (lo + hi) / 2; lo, hi = (lo, mid) if hits(mid) else (mid, hi)
    return lo


def pair(job):
    """Outer ring k against its inner neighbour."""
    name, k = job; P = dict(variants())[name]; H = P.height
    b = sorted(trimesh.load(f"{HERE}/models/{name}.stl").split(only_watertight=False), key=lambda x: -np.ptp(x.vertices[:, 0]))
    o, i = solid(b[k]), solid(b[k + 1]); bad = lambda s: (o ^ s).volume() > 1e-3
    gap = o.min_gap(i, 3.); up = limit(lambda z: bad(pose(i, H, z)), H); down = limit(lambda z: bad(pose(i, H, -z)), H)
    tw = limit(lambda t: bad(pose(i, H, twist=t)), 60 / P.sides * 3); barrier = 0.; rng = np.random.default_rng(k)
    # try to escape: to get out, a ring must pass every height between the stop and halfway out. At each height, search for
    # the pose that overlaps least; the tightest height is the barrier. No overlap there would mean a way out.
    for z in (.37 * H, .45 * H, .5 * H, .55 * H):
        f = lambda q: (o ^ pose(i, H, z, *q)).volume(); w = np.array([360 / P.sides / 2, 1.5, 1.5, 14, 180.])
        q = min([rng.uniform(-1, 1, 5) * w for _ in range(50)] + [np.zeros(5)], key=f); v = f(q); s = .3
        for _ in range(110):
            c = q + rng.normal(size=5) * w * s; u = f(c)
            if u < v: q, v = c, u
            else: s = max(s * .96, .01)
        barrier = max(barrier, v)
    return name, k, dict(gap=gap, up=up, down=down, twist=tw, barrier=barrier)


def static(name):
    m = trimesh.load(f"{HERE}/models/{name}.stl"); t = trimesh.load(f"{HERE}/models/{name}.3mf", force="mesh"); b = m.split(only_watertight=False)
    n, a, c = m.face_normals, m.area_faces, m.triangles_center; down = np.degrees(np.arcsin(np.clip(-n[:, 2], -1, 1))); bed = c[:, 2] < .01
    F = Fidget(dict(variants())[name]); low = sorted(b, key=lambda x: -np.ptp(x.vertices[:, 0]))
    return name, dict(watertight=bool(m.is_watertight), winding_ok=bool(m.is_winding_consistent), separate_parts=len(b), expected_parts=len(F.rings) + 1,
        every_part_a_solid=all(x.is_volume for x in b), zero_area_faces=int((a < 1e-9).sum()), stl_matches_3mf=bool(abs(m.volume - t.volume) < 1),
        size_mm=[round(float(x), 1) for x in m.extents], volume_cm3=round(float(m.volume) / 1e3, 1), all_parts_on_bed=all(abs(x.bounds[0, 2]) < 1e-4 for x in b),
        steepest_overhang_deg=round(float(down[~bed].max()), 1), middle_piece_bed_contact_mm2=round(float(low[-1].area_faces[(low[-1].face_normals[:, 2] < -.99) & (low[-1].triangles_center[:, 2] < .01)].sum())))


if __name__ == "__main__":
    names = [n for n, _ in variants()]; jobs = [(n, k) for n, P in variants() if not P.stick for k in range(len(Fidget(P).rings))]      # the stick changes no ring
    with ProcessPoolExecutor(4) as ex:
        out = dict(ex.map(static, names)); rows = list(ex.map(pair, jobs, chunksize=1))
    for n in names:
        r = [x for m, _, x in rows if m == n.replace("_Stick", "")]; f = lambda k, g: round(float(g(x[k] for x in r)), 2)
        out[n]["simulated"] = dict(smallest_gap_mm=f("gap", min), slide_up_mm=[f("up", min), f("up", max)], slide_down_mm=[f("down", min), f("down", max)],
            total_rise_mm=f("up", sum), twist_each_way_deg=[f("twist", min), f("twist", max)], total_twist_deg=f("twist", sum),
            weakest_barrier_mm3=f("barrier", min), rings_held=bool(all(x["barrier"] > 1 for x in r)))
    json.dump(out, open(f"{HERE}/models/checks.json", "w"), indent=1); print(json.dumps(out, indent=1))
