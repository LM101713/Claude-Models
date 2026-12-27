"""Finds anything that would start printing in mid-air: a slice island with nothing under it.

    python3.13 tools/check_islands.py 36B_intake_base 31_valve_cover ...
    python3.13 tools/check_islands.py --stage-c        # every outside part (engine #1 stage C)

Every layer is compared with the layer below (print orientation, the part's own layer height).
A small island is normal where a rib tip or letter begins; the report lists islands over 1 mm2 ("AIR").
"wide" = flat areas more than 6 mm wide printed over nothing (a bridge or an overhang): fine when both ends
sit on walls, needs supports when they do not. Look at those by eye in the slicer.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "cad")]
STAGE_C = ["31_valve_cover", "31B_oil_cap", "32_plug_boot", "33_header_primary_A", "34_header_plate_A", "35_collector_A", "35B_collector_B",
           "36_intake_lid", "36B_intake_base", "36C_throttle_body", "42_bellhousing", "43_front_cover", "44_damper", "45_accessory_module",
           "45B_alternator_body", "46_stand_plate", "47_bracket", "48_controls_plinth", "41_pan_floor_panel", "40_oil_pan"]
MIN = 1.0
SUPPORTS = ("36B_", "45_")      # printed with supports on purpose (D58): islands are fine there
BAD = 20.0                      # mm2: an island this big on a part printed without supports fails the check


def islands(name):
    import numpy as np
    import trimesh
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    import part_sources
    import printcheck
    m = trimesh.load(part_sources.resolve(name), force="mesh")
    h = printcheck.settings_for(name)[1]
    z0, z1 = m.bounds[0][2], m.bounds[1][2]
    zs = np.arange(0.2 + h / 2, z1 - z0, h)
    zs = np.r_[0.1, zs]
    secs = []
    for z in zs:                              # a slice exactly on a facet edge can fail: nudge it 0.01 mm
        for dz in (0.0, 0.011, -0.013, 0.023):
            s = m.section_multiplane(plane_origin=[0, 0, z0], plane_normal=[0, 0, 1], heights=[z + dz])[0]
            try:
                s is None or s.polygons_full
                break
            except ValueError:
                continue
        secs.append(s)
    out, wide, prev = [], [], None
    for z, s in zip(zs, secs):
        polys = []
        if s is not None:
            T = s.metadata["to_3D"]
            for p in s.polygons_full:
                g = Polygon([(T[:2, :2] @ np.array(c[:2])) + T[:2, 3] for c in p.exterior.coords],
                            [[(T[:2, :2] @ np.array(c[:2])) + T[:2, 3] for c in r.coords] for r in p.interiors])
                polys.append(g.buffer(0))
        if prev is not None:
            for g in polys:
                if g.area > MIN and g.intersection(prev).area < 0.02 * g.area:
                    c = g.representative_point()
                    b = g.bounds
                    out.append((round(float(z), 1), round(g.area, 1), (round(b[2] - b[0], 1), round(b[3] - b[1], 1)), (round(c.x), round(c.y))))
            new = unary_union(polys).difference(prev.buffer(h * 1.1)).buffer(-3.0)
            if new.area > 1.0:
                new = new.buffer(3.0)
                b = new.bounds
                wide.append((round(float(z), 1), round(new.area), (round(b[2] - b[0]), round(b[3] - b[1]))))
        prev = unary_union(polys).buffer(0.0) if polys else None
    return name, out, wide


if __name__ == "__main__":
    names = STAGE_C if "--stage-c" in sys.argv else sys.argv[1:]
    n = 0
    with ProcessPoolExecutor(3) as ex:
        for name, o, wide in ex.map(islands, names):
            n += sum(1 for i in o if i[1] > BAD and not name.startswith(SUPPORTS))
            print(f"  {'AIR ' if o else 'ok  '} {name}" + "".join(f"\n        z {z} mm: {a} mm2, {s[0]} x {s[1]} mm at {c}" for z, a, s, c in sorted(o, key=lambda t: -t[1])[:8])
                  + "".join(f"\n        wide, z {z} mm: {a} mm2 in {w[0]} x {w[1]} mm" for z, a, w in sorted(wide, key=lambda t: -t[1])[:4]), flush=True)
    print("PASS: nothing starts in mid-air" if not n else f"FAIL: {n} big islands")
    sys.exit(1 if n else 0)
