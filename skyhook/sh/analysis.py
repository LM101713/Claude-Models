"""Measurements on the exported meshes: saddle profile, where a headband comes to rest,
headphone clearance, stability."""
import math

import numpy as np
import trimesh

from . import params as P
from . import headphones as H


def top_heights(mesh, xs, ys, z_from=600.0):
    """Highest surface point of `mesh` above each (x, y) (NaN if the ray misses)."""
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    origins = np.stack([X.ravel(), Y.ravel(), np.full(X.size, z_from)], 1)
    dirs = np.tile([0, 0, -1.0], (X.size, 1))
    locs, idx, _ = mesh.ray.intersects_location(origins, dirs, multiple_hits=False)
    z = np.full(X.size, np.nan)
    z[idx] = locs[:, 2]
    return z.reshape(X.shape)


def band_rest(stand, size):
    """Slide a headband (flat across its width, arc of radius r_in along y) along the hook
    and find where it rests lowest. Returns (xb, zs, info): band centre x and the height of
    the band's inside top."""
    h = size
    phi = math.radians(62.0)
    rc = (h["gap"] / 2 + h["cup_t"] * 0.55) / math.sin(phi)
    r_in = rc - h["band_t"] / 2
    ys = np.linspace(-22.0, 22.0, 45)
    sag = r_in - np.sqrt(r_in ** 2 - ys ** 2)              # how far the band dips at offset y
    xs = np.arange(P.R - 6.0, P.R + P.HOOK_REACH + 6.0, 0.5)
    top = top_heights(stand, xs, ys)
    top = np.where(np.isnan(top), -1e9, top)
    need = top + sag[None, :]                               # band top must be >= this
    best = None
    half = h["band_w"] / 2
    for xb in np.arange(P.R + half, P.R + P.HOOK_REACH - half + 0.01, 0.5):
        m = (xs >= xb - half) & (xs <= xb + half)
        zs = need[m].max()
        if best is None or zs < best[1] - 1e-6:
            best = (xb, zs)
    xb, zs = best
    m = (xs >= xb - half) & (xs <= xb + half)
    contact = np.argwhere(need[m] > zs - 0.25)
    return xb, zs, dict(r_in=r_in, contact_points=int(len(contact)))


def saddle_profile(stand):
    xs = np.arange(P.R, P.R + P.HOOK_REACH + 1, 0.5)
    z = top_heights(stand, xs, [0.0])[:, 0]
    return xs, z


def _man(tm):
    from manifold3d import Manifold, Mesh
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))


def clearance(stand, size, xb, zs, search=60.0):
    """Smallest gap (mm) between each hanging part of the headphones (cups, pads, yokes,
    sliders) and the stand; negative = overlap (mm3 of interference, as a negative number).
    The band is checked only away from its contact zone (|y| > 30 mm)."""
    from manifold3d import Manifold
    parts, band = H.clearance_parts(size, xb, zs)
    st = _man(stand)
    out = {}
    for name, m in parts.items():
        hm = _man(m)
        ov = (hm ^ st).volume()
        out[name] = -ov if ov > 1e-6 else float(hm.min_gap(st, search))
    bm = _man(band)
    far = (Manifold.cube((400, 400, 400), True).translate((0, 230, 0))
           + Manifold.cube((400, 400, 400), True).translate((0, -230, 0)))
    bf = bm ^ far.translate((xb, 0, zs))
    ov = (bf ^ st).volume()
    out["band (|y|>30)"] = -ov if ov > 1e-6 else float(bf.min_gap(st, search))
    return out
