"""Does anything in the easy version start printing in mid-air? Every layer of every print file against the one below (Manifold slices).

    python3.13 v2/looks/easy3_islands.py
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "tools"), os.path.dirname(HERE)]
import meshlib as ML  # noqa: E402


def look(p):
    m = ML.solid(os.path.join(HERE, "easy", "print", p["print"]))
    lay, top, air, wide = p["layer"], m.bounding_box()[5], [], []
    old, z = m.slice(0.1), 0.2 + lay / 2
    first = old.area()
    while z < top:
        now = m.slice(z)
        for q in now.decompose():
            if q.area() > 1.0 and (q ^ old).area() < 0.02:
                b = q.bounds()
                air.append((round(q.area(), 1), round(z, 1), [round(v) for v in b]))
        over = (now - old.offset(0.6)).offset(-3.0)                              # a strip more than 6 mm wide over nothing
        if over.area() > 5:
            wide.append((round(over.area()), round(z, 1)))
        old, z = now, z + lay
    return p["partno"], p["title"], round(first), round(top), air, wide


if __name__ == "__main__":
    ps = [p for p in json.load(open(os.path.join(HERE, "easy", "easy.json")))["parts"] if p.get("print")]
    with ProcessPoolExecutor(4) as ex:
        for no, t, first, top, air, wide in ex.map(look, ps):
            print(f"{no:4s} {t:34s} bed {first:6d} mm2, {top:3d} high, starts in air: {len(air)} {sorted(air, reverse=True)[:4]}, wide flat over nothing: {wide[:4]}", flush=True)
