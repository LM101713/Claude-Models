"""
Quick gap test: three tiny pentagon fidgets (a middle piece and one ring each) with 0.35, 0.45 and 0.55 mm between rings.
Dimples on the middle piece tell them apart: 1 = 0.35, 2 = 0.45 (what the fidgets use), 3 = 0.55.

    python ringtest.py [BAMBU_STUDIO_DIR]
"""
import json, os, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import manifold3d as m3
import numpy as np
import trimesh

from fidget import HERE, SHAPES, Fidget, write_3mf, write_stl

GAPS = (.35, .45, .55)


def build():
    Vs, Fs, o, n = [], [], 0, 0
    for i, g in enumerate(GAPS):
        P = replace(SHAPES["Pentagon"], gap=g, size=6.6 + 1.6 + g, core=6.0); parts = Fidget(P).parts(); assert len(parts) == 2
        V, F = parts[-1]; M = m3.Manifold(m3.Mesh(V.astype(np.float32), F.astype(np.uint32)))
        for d in range(i + 1): M -= m3.Manifold.cylinder(2, .8, .8, 32).translate((2.6 * (d - i / 2), 0, P.height - .8))
        q = M.to_mesh(); parts[-1] = (np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts))
        for V, F in parts: Vs.append(V + [(i - 1) * 24, 0, 0]); Fs.append(F + o); o += len(V); n += 1
    return np.concatenate(Vs), np.concatenate(Fs), n


if __name__ == "__main__":
    V, F, n = build(); f = f"{HERE}/models/Ring_Gap_Test"; write_stl(f + ".stl", V, F); write_3mf(f + ".3mf", V, F, "Ring_Gap_Test")
    m = trimesh.load(f + ".stl"); print("watertight", m.is_watertight, "parts", m.body_count, "of", n, "size", m.extents.round(1))
    if len(sys.argv) > 1:
        sys.path.insert(0, HERE); from profiles import p
        tmp = tempfile.mkdtemp()

        def go(k):
            r, out = p.job(sys.argv[1], k, f"{tmp}/{k}", stl=f + ".stl", title="Ring Gap Test"); d = f"{HERE}/profiles/Ring_Gap_Test_{k}.3mf"; p.mark(out, d); e = p.read(d); return k, dict(minutes=e["minutes"], grams=e["grams"])
        with ThreadPoolExecutor(4) as ex: res = dict(ex.map(go, p.PRINTERS))
        json.dump(res, open(f"{HERE}/profiles/ringtest.json", "w"), indent=1); print(res)
