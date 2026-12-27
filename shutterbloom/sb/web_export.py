"""Light meshes for the web page: the same solids, without the hidden socket and engraving."""

import base64
import json
import math

import numpy as np

from . import export as E
from . import geom as G
from .params import COL, HUB_H, SEAT, T_DISC, THR_LEN, TIP_H

Q = 0.002  # mm per int16 step


def shade(m, crease=34.0):
    """Split vertices at creases: (positions, normals, indices)."""
    v, t = E.arrays(m)
    tri = v[t]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(fn, axis=1)
    keep = area > 1e-9
    t, fn, area = t[keep], fn[keep], area[keep]
    un = fn / area[:, None]
    order = np.argsort(t.ravel(), kind="stable")
    corner_face = order // 3
    vert = t.ravel()[order]
    start = np.searchsorted(vert, np.arange(len(v) + 1))
    cos = math.cos(math.radians(crease))
    out = np.zeros((len(t) * 3, 3))
    for i in range(len(v)):
        cs = order[start[i]:start[i + 1]]
        if len(cs) == 0:
            continue
        f = corner_face[start[i]:start[i + 1]]
        a = un[f]
        w = (a @ a.T > cos).astype(float) @ (fn[f])
        out[cs] = w / (np.linalg.norm(w, axis=1)[:, None] + 1e-20)
    pos = np.round(v[t.ravel()] / Q).astype(np.int16)
    nrm = np.round(out * 127).astype(np.int8)
    key = np.c_[pos.astype(np.int32), nrm.astype(np.int32)]
    uq, inv = np.unique(key, axis=0, return_inverse=True)
    return uq[:, :3].astype(np.int16), uq[:, 3:].astype(np.int8), inv.ravel()


def pack(m, tol):
    p, n, i = shade(m.simplify(tol))
    it = np.uint16 if len(p) < 65536 else np.uint32
    b = lambda a: base64.b64encode(a.tobytes()).decode()
    print(f"   {len(i) // 3} triangles, {len(p)} vertices")
    return dict(q=Q, pos=b(p), nrm=b(n), idx=b(i.astype(it)), wide=it is np.uint32)


def solid_pack(m):
    """The printable blank, for building an STL in the browser (positions + indices only)."""
    v, t = E.arrays(m.simplify(0.004))
    p = np.round(v / 0.001).astype(np.int32)
    b = lambda a: base64.b64encode(a.tobytes()).decode()
    return dict(q=0.001, pos=b(p.astype(np.int32)), idx=b(t.astype(np.uint32)))


def write(folder, phys):
    folder.mkdir(parents=True, exist_ok=True)
    foot = G.foot_seated().trim_by_plane((0, 0, -1), -(TIP_H + 0.1))
    zt = TIP_H + SEAT + THR_LEN
    jobs = {n: (r["fn"](cut=False), r["swaps"], 0.02 if n == "bloom" else 0.006) for n, r in G.REELS.items()}
    jobs["blank"] = (G.reel_blank(cut=False), G.REELS["colony"]["swaps"], 0.006)
    for n, (m, swaps, tol) in jobs.items():
        print(n)
        q = phys.get(n) or phys["colony"]
        d = dict(name=n, z0=G.reel_z(), bands=[[COL[c], round(z, 3)] for c, z in swaps],
                 phys={k: q[k] for k in ("mass_g", "I3", "I1", "rpm_crit", "tip_over_deg")}, mesh=pack(m, tol))
        (folder / f"{n}.json").write_text(json.dumps([d]))
    (folder / "foot.json").write_text(json.dumps([dict(name="foot", flip=round(zt, 3), mesh=pack(foot, 0.01))]))
    (folder / "blank_print.json").write_text(json.dumps([dict(
        name="blank_print", top=T_DISC, hub=HUB_H, mesh=solid_pack(G.reel_blank()))]))
