"""Exports: print-oriented STLs, packed 3MF plates, and the assembled car (GLB + 3MF)."""

import math
import os

import numpy as np
import trimesh

from . import geo as G
from . import params as K
from .checks import print_shape

MODULE_RGB = {1: (64, 68, 76), 2: (78, 84, 96), 3: (52, 60, 66), 4: (40, 42, 47)}
TPU_RGB = (236, 112, 28)
HW_RGB = {
    "steel": (176, 178, 184), "alu": (60, 110, 200), "tyre": (22, 22, 24), "wheel": (205, 207, 212),
    "motor": (30, 85, 170), "battery": (40, 40, 44), "strap": (20, 20, 20), "esc": (24, 24, 26),
    "servo": (24, 24, 26), "shock": (200, 45, 40), "screw": (34, 34, 36), "air": (90, 200, 255),
}
SPACING = 6.0           # mm between parts on a plate


def tmesh(m, rgb=None):
    v, t = G.mesh_arrays(m)
    mesh = trimesh.Trimesh(v, t, process=False)
    if rgb is not None:
        mesh.visual.face_colors = np.tile(np.array([*rgb, 255], np.uint8), (len(t), 1))
    return mesh


def stl_name(p):
    return f"M{p.module}_{p.key}.stl"


def export_stls(car, outdir):
    os.makedirs(outdir, exist_ok=True)
    out = []
    for p in car.parts.values():
        path = os.path.join(outdir, stl_name(p))
        tmesh(print_shape(p)).export(path)
        out.append(path)
    return out


# ------------------------------------------------------------------ plates
def _flat_footprint(s):
    """Rotate a print-oriented solid about Z so its minimum-area rectangle is axis aligned."""
    from shapely.geometry import MultiPoint
    v, _ = G.mesh_arrays(s)
    rect = MultiPoint(v[:, :2]).convex_hull.minimum_rotated_rectangle
    xs, ys = rect.exterior.coords.xy
    a = math.degrees(math.atan2(ys[1] - ys[0], xs[1] - xs[0]))
    r = G.xf(s, G.Rz(-a))
    b = r.bounding_box()
    if b[4] - b[1] > b[3] - b[0]:
        r = G.xf(r, G.Rz(90))
    b = r.bounding_box()
    return r.translate([-b[0], -b[1], -b[2]])


def pack_plates(car, materials=None):
    """Shelf-pack every printed copy onto 256 x 256 plates, one material per plate."""
    lim = K.BED[0] - 2 * K.BED_MARGIN
    jobs = []
    for p in car.parts.values():
        if materials and p.material not in materials:
            continue
        s = _flat_footprint(print_shape(p))
        b = s.bounding_box()
        for i in range(p.qty):
            jobs.append((p, i, s, b[3] - b[0], b[4] - b[1]))
    plates = []
    for mat in sorted({j[0].material for j in jobs}):
        todo = sorted([j for j in jobs if j[0].material == mat], key=lambda j: (-j[4], -j[3]))
        bins = []                                   # first-fit decreasing shelf packing
        for j in todo:
            p, i, s, w, h = j
            done = False
            for b in bins:
                for sh in b["shelves"]:
                    if h <= sh["h"] + 1e-6 and sh["x"] + w <= lim + 1e-6:
                        b["placed"].append((p, i, s.translate([sh["x"] + K.BED_MARGIN, sh["y"] + K.BED_MARGIN, 0])))
                        sh["x"] += w + SPACING
                        done = True
                        break
                if not done and b["top"] + h <= lim + 1e-6:
                    sh = dict(y=b["top"], h=h, x=w + SPACING)
                    b["shelves"].append(sh)
                    b["placed"].append((p, i, s.translate([K.BED_MARGIN, sh["y"] + K.BED_MARGIN, 0])))
                    b["top"] += h + SPACING
                    done = True
                if done:
                    break
            if not done:
                if w > lim + 1e-6 or h > lim + 1e-6:
                    raise RuntimeError(f"{p.key} does not fit the bed")
                bins.append(dict(shelves=[dict(y=0.0, h=h, x=w + SPACING)], top=h + SPACING,
                                 placed=[(p, i, s.translate([K.BED_MARGIN, K.BED_MARGIN, 0]))]))
        plates += [(mat, b["placed"]) for b in bins]
    return plates


def export_plates(car, outdir):
    os.makedirs(outdir, exist_ok=True)
    out = []
    for n, (mat, placed) in enumerate(pack_plates(car), 1):
        tag = "PAHT-CF" if "PA" in mat else "TPU95A"
        sc = trimesh.Scene()
        names = []
        for p, i, s in placed:
            nm = f"{p.key}_{i + 1}" if p.qty > 1 else p.key
            sc.add_geometry(tmesh(s, TPU_RGB if "TPU" in mat else MODULE_RGB[p.module]), node_name=nm, geom_name=nm)
            names.append(nm)
        path = os.path.join(outdir, f"plate{n:02d}_{tag}.3mf")
        sc.export(path)
        out.append((path, mat, names))
    return out


# ------------------------------------------------------------------ assembly
def item_rgb(it, car):
    if it.kind == "part":
        p = car.parts[it.key]
        return TPU_RGB if "TPU" in p.material else MODULE_RGB[p.module]
    return HW_RGB.get(it.color, (150, 150, 150))


def export_assembly(items, car, path, include_air=False):
    sc = trimesh.Scene()
    seen = {}
    for it in items:
        if it.color == "air" and not include_air:
            continue
        nm = it.name.replace(" ", "_").replace("/", "-")
        seen[nm] = seen.get(nm, 0) + 1
        if seen[nm] > 1:
            nm = f"{nm}_{seen[nm]}"
        sc.add_geometry(tmesh(it.shape, item_rgb(it, car)), node_name=nm, geom_name=nm)
    sc.export(path)
    return path
