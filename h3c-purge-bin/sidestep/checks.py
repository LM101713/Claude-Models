"""Checks on the exported meshes: fit, motion, keep-outs, printability, statics."""
import json
import math
import sys

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh, OpType
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

from . import printer
from .panel import KEEPOUT, SRC, V
from .params import P, SLOPE

NAMES = ("spine", "hood", "canister", "cap", "key_L", "key_R")
UP = {  # print orientation: part-frame direction that points up on the bed
    "spine": (0, 0, -1), "hood": (0, 0, -1), "canister": (0, 1, 0), "cap": None, "key_L": (1, 0, 0), "key_R": (1, 0, 0)}
RHO = 1.27e-3        # PETG g/mm3


def load(d):
    m = {}
    for n in NAMES:
        t = trimesh.load(f"{d}/{n}.stl")
        t.merge_vertices(digits_vertex=4)
        assert t.is_watertight, n
        m[n] = Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    return m


def hit(a, b):
    return max((a ^ b).volume(), 0.0)


def shadow(ms):
    return unary_union([Polygon(c).buffer(0) for m in ms for c in m.project().to_polygons() if len(c) > 2])


def overhang(m, up, limit=45.0):
    """Area (mm2) of faces steeper than `limit` from vertical that hang in the air, and the widest such patch."""
    q = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], q.tri_verts, process=False)
    u = np.array(up, float) / np.linalg.norm(up)
    h = t.vertices @ u
    n = t.face_normals @ u
    fz = h[t.faces]
    bad = (n < -math.sin(math.radians(limit)) - 0.02) & (fz.min(1) > h.min() + 0.05)
    if not bad.any():
        return 0.0, 0.0
    sub = t.submesh([np.where(bad)[0]], append=True)
    sub.merge_vertices()
    big = 0
    for c in sub.split(only_watertight=False):
        e = sorted(c.bounding_box_oriented.primitive.extents) if len(c.faces) > 1 else [0, 0, 0]
        big = max(big, e[1])
    return float(t.area_faces[bad].sum()), float(big)


def run(d):
    R, m = {}, load(d)
    dock = Manifold.batch_boolean([m["spine"], m["hood"], m["key_L"], m["key_R"]], OpType.Add)
    can = m["canister"] + m["cap"]

    # 1 static fit
    pairs = [("spine", "hood"), ("spine", "canister"), ("hood", "canister"), ("hood", "cap"), ("canister", "cap"), ("spine", "key_L"), ("spine", "key_R"), ("spine", "cap")]
    R["interference_mm3"] = {f"{a}+{b}": round(hit(m[a], m[b]), 2) for a, b in pairs}

    # 2 canister leaves: up, then out
    path = [(0, y, 0) for y in np.linspace(0, P.lift, 26)] + [(0, P.lift, z) for z in np.linspace(0.4, 12, 24)]
    R["canister_path_max_mm3"] = round(max(hit(can.translate(p), dock) for p in path), 2)
    # seated: pulling straight out must be blocked
    R["canister_pull_blocked_mm3"] = round(hit(can.translate((0, 0, 3)), dock), 1)

    # 3 dock goes on: in, then down, against the real panel
    g = printer.build()
    pan = g["panel"] + g["louvre"] + g["screws"] + g["chute"]
    dd = P.install_drop
    pth = [(0, dd, z) for z in np.linspace(12, 0, 25)] + [(0, y, 0) for y in np.linspace(dd, 0, 26)]
    v = [hit(dock.translate(p), pan) for p in pth]
    R["dock_path_max_mm3"] = round(max(v), 2)
    R["dock_pull_blocked_mm3"] = round(hit(dock.translate((0, 0, 2.5)), pan), 1)
    R["collar_side_play_mm"] = P.collar_clear

    # 4 keep-outs
    s = shadow([dock, can])
    R["keepout"] = {}
    for n, (l, r, b, t) in KEEPOUT.items():
        q = sbox(l, b, r, t)
        R["keepout"][n] = {"covered_pct": round(100 * s.intersection(q).area / q.area, 2), "gap_mm": round(s.distance(q), 1)}
    bb = (dock + can).bounding_box()
    R["size_mm"] = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5], 1)]
    R["projection_mm"], R["rear_clearance_mm"] = round(bb[5], 1), V["rear_clearance"]
    R["pull_needed_mm"] = round(P.spine_z1 - (P.can_z0 - P.cleat_d) + 0.2, 1)

    # 5 capacity
    w = P.wall
    inlet = P.ramp0 - P.hood_r - P.notch_step
    cav = printer.footprint(P.can_w - 2 * w, P.can_z0 + w, P.can_z1 - w, P.can_R - w, P.can_b + P.floor, inlet).translate(((P.can_l() + P.can_r()) / 2 - printer.CX, 0, 0))
    R["capacity_to_inlet_l"] = round(cav.volume() / 1e6, 2)
    R["slide_deg"] = 45
    R["passage_mm"] = [round(P.notch_z[1] - P.notch_z[0], 1), round((P.can_top0 - 8) - (P.ramp0 - P.hood_r), 1)]
    R["outlet_open_pct"] = round(100 * (V["outlet_w"] - 2 * (V["outlet_rim"] + P.collar_clear + P.collar_t)) / (V["outlet_w"] - 2 * V["outlet_rim"]))

    # 6 print
    R["print"] = {}
    for n in NAMES:
        up = UP[n] or tuple(-np.array([SLOPE, 1, 0]) / math.hypot(SLOPE, 1))
        a, wd = overhang(m[n], up)
        q = m[n].to_mesh()
        vv = np.asarray(q.vert_properties)[:, :3] @ (np.array(up) / np.linalg.norm(up))
        R["print"][n] = {"solid_cm3": round(m[n].volume() / 1000, 1), "mass_g_solid": round(m[n].volume() * RHO), "height_mm": round(float(vv.max() - vv.min()), 1),
                         "unsupported_mm2": round(a, 1), "widest_mm": round(wd, 1)}

    # 7 statics, canister full. Purge bulk density is an assumption.
    bulk = 0.30e-3
    mw = R["capacity_to_inlet_l"] * 1e6 * bulk
    mc = can.volume() * RHO
    F = (mw + mc) * 9.81e-3
    xc = (P.can_l() + P.can_r()) / 2
    key = (V["hook_x_in"] + V["hook_x_out"]) / 2
    T = F * (xc - key)                                   # twist about the right key, N mm
    arm = V["outlet_h"] - 2 * V["outlet_rim"] - P.install_drop - 10            # height over which the collar can push back
    R["statics"] = {"waste_g": round(mw), "canister_g": round(mc), "load_N": round(F, 2), "twist_Nmm": round(T),
                    "collar_side_force_N": round(T / arm, 1),
                    "key_shear_MPa": round(F / (P.key_w * (V["hook_recess_d"] - V["sheet_t"] - .5)), 2)}
    return R


if __name__ == "__main__":
    r = run(sys.argv[1])
    print(json.dumps(r, indent=1))
