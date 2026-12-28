"""
Measures the exported keychain as a printer receives it (STL and 3MF re-read from disk), loop included.
Writes models/checks.json.

    python check.py
"""
import json

import manifold3d
import numpy as np
import trimesh
from shapely import distance, points
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from spikeroll_keychain import BODY, HERE, LOOP, NAME, KeyLoop

K, L = KeyLoop(), BODY.length


def sections(m, dz=.24):
    zs = np.arange(dz / 2, m.bounds[1, 2], dz); out = []
    for s in m.section_multiplane([0, 0, 0], [0, 0, 1], zs):
        T = s.metadata["to_3D"]; f = lambda c: (np.c_[c, np.zeros(len(c)), np.ones(len(c))] @ T.T)[:, :2]
        out.append([Polygon(f(np.asarray(p.exterior.coords)), [f(np.asarray(h.coords)) for h in p.interiors]) for p in s.polygons_full])
    return zs, out


def main():
    m = trimesh.load(f"{HERE}/models/{NAME}.stl"); t = trimesh.load(f"{HERE}/models/{NAME}.3mf", force="mesh")
    n, a, c = m.face_normals, m.area_faces, m.triangles_center
    down = np.degrees(np.arcsin(np.clip(-n[:, 2], -1, 1))); bed = c[:, 2] < .01
    mf = manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    zs, lay = sections(m)
    grow = floating = lost = 0.; count = []
    for i, ps in enumerate(lay):
        u = unary_union(ps); count.append(len(ps))
        if i:
            pts = np.concatenate([np.asarray(r.coords) for p in ps for r in [p.exterior, *p.interiors]])
            grow = max(grow, float(distance(points(pts), prev).max())) if zs[i] > .4 else grow
            floating += sum(not p.intersects(prev) for p in ps)
        lost = max(lost, float(distance(points(np.concatenate([np.asarray(p.exterior.coords) for p in ps])), u.buffer(-.21).buffer(.2101)).max())) if zs[i] < K.ztop - .4 else lost
        prev = u
    # loop: measured on the mesh, not taken from the parameters
    sec = m.section([0, 1, 0], [0, 0, 0]); P, T = sec.to_2D(); poly = P.polygons_full[0]; hole = Polygon(poly.interiors[0]) if poly.interiors else None
    clear = 2 * float(hole.representative_point().distance(hole.exterior)) if hole is None else 2 * max(
        float(points(x, y).distance(hole.exterior)) for x in np.linspace(*hole.bounds[::2], 60) for y in np.linspace(*hole.bounds[1::2], 60) if hole.contains(points(x, y)))
    j = int(np.argmin(abs(zs - K.zc))); legs = lay[j]
    leg = [round(float(v), 2) for v in (min(p.bounds[2] - p.bounds[0] for p in legs), min(p.bounds[3] - p.bounds[1] for p in legs))]
    # weakest layer for a ring pulled up, sideways across the thin direction, and sideways in the loop's plane
    arm = K.peak; worst = dict(pull=1e9, bend=1e9)
    for z, ps in zip(zs, lay):
        if L + BODY.dish_depth * -1 < z < K.zc:
            A = sum(p.area for p in ps); I = 0.; y = max(p.bounds[3] for p in ps)
            for p in ps:
                for y0 in np.arange(-6, 6, .1): I += p.intersection(box(-20, y0, 20, y0 + .1)).area * (y0 + .05) ** 2
            worst["pull"] = min(worst["pull"], A); worst["bend"] = min(worst["bend"], I / y / (arm - z))
    s = 20.0                                             # MPa across layers: a cautious figure for PLA, not a measurement
    side = (c[:, 2] > BODY.rim_height) & ~bed
    out = dict(
        watertight=bool(m.is_watertight), consistent_winding=bool(m.is_winding_consistent), shells=int(m.body_count),
        manifold_library_status=str(mf.status()).split(".")[-1], degenerate_faces=int((a < 1e-9).sum()),
        stl_and_3mf_volume_match=bool(abs(m.volume - t.volume) < 1), triangles=len(m.faces),
        size_mm=[round(float(x), 2) for x in m.extents], roller_height_mm=L, volume_cm3=round(float(m.volume) / 1e3, 2), lowest_z=round(float(m.bounds[0, 2]), 4),
        steepest_overhang_roller_deg=round(float(down[side & (c[:, 2] < L)].max()), 1), steepest_overhang_loop_deg=round(float(down[c[:, 2] > L].max()), 1),
        area_over_45_5_mm2=round(float(a[side & (down > 45.5)].sum()), 2), bed_contact_mm2=round(float(a[(n[:, 2] < -.99) & bed].sum())),
        layers=len(zs), regions_max=max(count), floating_regions=int(floating), max_sideways_growth_mm=round(grow, 3), max_tip_loss_mm=round(lost, 2),
        loop=dict(ring_clearance_dia_mm=round(clear, 2), leg_width_mm=leg[0], leg_thickness_mm=leg[1], crown_mm=round(float(m.bounds[1, 2] - K.peak), 2),
                  weakest_layer_mm2=round(worst["pull"], 1), estimated_pull_N=round(worst["pull"] * s), estimated_sideways_N=round(worst["bend"] * s)))
    json.dump(out, open(f"{HERE}/models/checks.json", "w"), indent=1); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
