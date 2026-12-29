import sys, numpy as np, math
sys.dont_write_bytecode = True
import stairs as ST
from prints2 import table
T = table()
from shapely.geometry import Polygon
for nm, d in T.items():
    if nm.startswith(("T41", "CJ", "P6B", "01T", "41H1", "09U_nut", "T16")): continue
    P = ST.Part(d["path"], d["layer"])
    a, b = ST.HF.cut(P.M, 0.05), ST.HF.cut(P.M, 1.2)
    def holes(g):
        out = []
        for p in ST.HF.polys(g):
            for r in p.interiors:
                q = Polygon(r)
                if q.area < 2400: out.append((q.centroid.x, q.centroid.y, 2 * math.sqrt(q.area / math.pi), 4 * math.pi * q.area / q.length ** 2))
        return out
    A, B = holes(a), holes(b); res = {}
    for x, y, D, c in A:
        m = [t for t in B if math.hypot(t[0] - x, t[1] - y) < 0.4]
        if not m: continue
        lead = (D - m[0][2]) / 2
        res.setdefault((round(D, 2), round(m[0][2], 2), round(lead, 2), "round" if c > .95 else "slot"), 0); res[(round(D, 2), round(m[0][2], 2), round(lead, 2), "round" if c > .95 else "slot")] += 1
    print(f"{nm:30s}", "; ".join(f"{n} x {k[3]} {k[1]} ({'no chamfer' if k[2] < 0.1 else 'chamfer ' + str(k[2])})" for k, n in sorted(res.items())) or "no holes on the bed")
