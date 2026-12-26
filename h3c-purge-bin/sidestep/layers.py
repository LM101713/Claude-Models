"""Layer-by-layer printability. python -m sidestep.layers part.stl ...  (STL already in print orientation)

For each 0.2 mm layer: what is not carried by the layer below, allowing 0.2 mm of overhang (45 deg)."""
import sys

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh
from shapely.geometry import Polygon
from shapely.ops import unary_union


def run(path, h=0.2):
    t = trimesh.load(path); t.merge_vertices(digits_vertex=4)
    m = Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    top, prev, worst, first = m.bounding_box()[5], None, (0, 0), 0

    def sec(z):
        cs = m.slice(z)
        out = Polygon()
        for c in cs.to_polygons():
            if len(c) > 2:
                out = out.symmetric_difference(Polygon(c).buffer(0))
        return out
    n = int(round(top / h))
    islands = 0
    for i in range(n):
        s = sec((i + 0.5) * h)
        if prev is None:
            first = s.area
        else:
            free = s.difference(prev.buffer(h * 1.05))
            w = 0                                                   # width of the widest unsupported patch
            for g in getattr(free, "geoms", [free]):
                if g.area > 0.05:
                    lo, hi = 0, 20
                    for _ in range(12):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if not g.buffer(-mid).is_empty else (lo, mid)
                    w = max(w, 2 * lo)
            islands += sum(1 for g in getattr(s, "geoms", [s]) if g.area > .05 and not g.intersects(prev))
            if w > worst[0]:
                worst = (w, i * h)
        prev = s
    print(f"{path.split('/')[-1]:20s} {n} layers, bed contact {first:.0f} mm2, floating islands {islands}, widest unsupported {worst[0]:.2f} mm at z = {worst[1]:.1f}")


for p in sys.argv[1:]:
    run(p)
