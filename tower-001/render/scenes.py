#!/usr/bin/env python3
"""Build the render scenes for TOWER 001 (GLB + JSON per scene) from the real CAD.

    python render/scenes.py            # writes render/out/<scene>.glb and <scene>.json
    cd render && node render.mjs       # renders every scene to ../renders/*.png

Every module mesh is tessellated from the same build123d solid that is exported for printing.
The spools are generic stand-ins (flanges, core, filament pack) sized from the spool survey in
ENGINEERING.md, not models of any brand's spool.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
import manifold3d as m3

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tower001 as tw  # noqa: E402

OUT = HERE / "out"
FIL = {"orange": "#ff6a13", "teal": "#14a3a0", "white": "#e9e9e4", "red": "#c8312b",
       "blue": "#2f62c9", "yellow": "#f2c230", "green": "#5aa843", "black": "#26272b"}


def mesh_of(shape, tol=0.03):
    v, t = shape.tessellate(tol, 0.15)
    return trimesh.Trimesh(np.array([(p.X, p.Y, p.Z) for p in v]), np.array(t), process=True)


def man(mesh):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                               tri_verts=np.asarray(mesh.faces, np.uint32)))


def tm(M):
    mm = M.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=True)


def spool(Dd=200.0, W=67.0, bore=55.0, core=86.0, fill=0.92, flange_t=2.2, seg=160):
    """Generic spool, bottom flange on z = 0, axis = z. Returns (plastic_mesh, filament_mesh)."""
    R = Dd / 2
    fl = m3.Manifold.cylinder(flange_t, R, R, seg) - m3.Manifold.cylinder(flange_t * 3, bore / 2, bore / 2, seg).translate((0, 0, -1))
    # six window cut-outs, as most plastic spools have
    win = m3.Manifold()
    for k in range(6):
        ang = k * 60 + 30
        c = m3.Manifold.cylinder(flange_t * 3, 14, 14, 48).translate((0, 0, -1))
        win += c.translate((62 * math.cos(math.radians(ang)), 62 * math.sin(math.radians(ang)), 0))
    fl = fl - win
    top = fl.translate((0, 0, W - flange_t))
    hub = m3.Manifold.cylinder(W, core / 2, core / 2, seg) - m3.Manifold.cylinder(W + 2, bore / 2, bore / 2, seg).translate((0, 0, -1))
    plastic = fl + top + hub
    r_fil = core / 2 + (R - 4 - core / 2) * fill
    pack = (m3.Manifold.cylinder(W - 2 * flange_t - 0.6, r_fil, r_fil, seg)
            - m3.Manifold.cylinder(W, core / 2 + 0.2, core / 2 + 0.2, seg).translate((0, 0, -1))).translate((0, 0, flange_t + 0.3))
    return tm(plastic), tm(pack)


class Scene:
    def __init__(self, name, cam=None, **extra):
        self.name, self.sc, self.meta = name, trimesh.Scene(), {"parts": [], "cam": cam or {}, **extra}

    def add(self, mesh, kind, color=None, label=None, at=None, side=None):
        i = len(self.meta["parts"])
        self.sc.add_geometry(mesh, node_name=f"p{i}", geom_name=f"p{i}")
        self.meta["parts"].append({"name": f"p{i}", "kind": kind, "color": color, "label": label,
                                   "at": at, "side": side})

    def write(self):
        OUT.mkdir(exist_ok=True)
        self.sc.export(OUT / f"{self.name}.glb")
        (OUT / f"{self.name}.json").write_text(json.dumps(self.meta))
        print("scene", self.name, len(self.meta["parts"]), "meshes")


def main(only=None):
    P = tw.Params()
    # optional overrides for trying variants: T001_SET="rib_d=11,knee_h=20"
    import os
    if os.environ.get("T001_SET"):
        tw.parse_overrides(P, os.environ["T001_SET"].split(","), None)
    D = P.d()
    H, Dp, a, y_mid = D["H"], D["D"], D["a"], D["y_mid"]
    module, info = tw.make_module(P)
    mod = mesh_of(module)
    Mmod = man(mod)
    # a 200 x 67 spool pulled forward onto the lips, where it naturally sits after use
    R = 100.0
    yc_lip = D["y_l"] + math.sqrt(R ** 2 - P.lip_x ** 2)
    yc_back = D["y_rear_in"] - R

    def spool_at(color, yc, z0, W=67.0, Dd=200.0):
        pl, fi = spool(Dd=Dd, W=W)
        T = trimesh.transformations.translation_matrix((0, yc, z0 + 0.02))
        return pl.copy().apply_transform(T), fi.copy().apply_transform(T)

    def want(n):
        return only is None or only in n

    # 01 hero: one module, one spool
    if want("hero"):
        s = Scene("hero", cam={"dir": [0.95, -1.55, 0.95], "fov": 20, "pad": 0.80, "dz": -8})
        s.add(mod, "graphite")
        pl, fi = spool_at("orange", yc_lip, P.floor_d)
        s.add(pl, "spool")
        s.add(fi, "filament", FIL["orange"])
        s.write()

    # 02 empty module, from above, to show the floor and the A-frames
    if want("empty"):
        s = Scene("empty", cam={"dir": [0.85, -1.25, 1.55], "fov": 20, "pad": 0.78})
        s.add(mod, "graphite")
        s.write()

    # 03 tower of four (illustrates the system; base and top are stage 2)
    if want("stack"):
        s = Scene("stack", cam={"dir": [1.0, -1.6, 0.55], "fov": 20, "pad": 0.84, "dz": 28})
        cols = ["teal", "white", "orange", "black"]
        ws = [67.0, 64.0, 67.0, 60.0]
        for k in range(4):
            T = trimesh.transformations.translation_matrix((0, 0, k * H))
            s.add(mod.copy().apply_transform(T), "graphite")
            yc = yc_lip if k != 1 else yc_back
            pl, fi = spool_at(cols[k], yc, k * H + P.floor_d, W=ws[k])
            s.add(pl, "spool")
            s.add(fi, "filament", FIL[cols[k]])
        s.write()

    # 04 connection: upper module raised, offset forward by the drop offset; front-left corner,
    # seen from low at the front so the key (lower) and the keyway + window (upper) both show
    if want("connect"):
        sN = D["s_nom"]
        lift = 24.0
        xk = -(a + P.pillar_x / 2)
        labels = [["DOVETAIL KEY · LOWER MODULE", [xk, 3.0, H + P.key_h], [-210, 40]],
                  ["KEYWAY · UPPER MODULE", [xk + 0.5, -3.0 - 0.0, H + lift + 1.0], [110, -110]]]
        s = Scene("connect", cam={"dir": [-0.95, -1.05, 0.30], "fov": 11, "pad": 0.50,
                                  "target": [xk + 6, 8, H + lift / 2]}, labels=labels)
        lower = mod.copy()
        upper = mod.copy().apply_transform(trimesh.transformations.translation_matrix((0, -sN, H + lift)))
        crop = m3.Manifold.cube((70, 70, 70)).translate((-a - 20, -20, H - 30))
        s.add(tm(man(lower) ^ crop), "graphite")
        s.add(tm(man(upper) ^ crop), "graphite_hi")
        s.write()

    # 05 section across the front dovetail (plane y = mid key), locked, seen from the front
    if want("section"):
        xk = -(a + P.pillar_x / 2)
        yk = P.key_len / 2
        keep = m3.Manifold.cube((400, 400, 400)).translate((-200, yk, -100))     # keep y > yk
        win = m3.Manifold.cube((44, 40, 36)).translate((xk - 22, yk - 1, H - 18))
        lower = man(mod) ^ keep ^ win
        upper = man(mod.copy().apply_transform(trimesh.transformations.translation_matrix((0, 0, H)))) ^ keep ^ win
        labels = [["KEY · LOWER MODULE", [xk + 2.2, yk, H + 1.0], [150, 70]],
                  ["KEYWAY · UPPER MODULE", [xk - 4.0, yk, H + P.key_h + 0.2], [-150, -80]],
                  ["0.25 mm FLANK CLEARANCE", [xk + 3.9, yk, H + 2.0], [130, -120]]]
        s = Scene("section", cam={"dir": [-0.12, -1.0, 0.10], "fov": 8, "pad": 0.48,
                                  "target": [xk, yk, H + 1.5]}, labels=labels)
        s.add(tm(lower), "graphite")
        s.add(tm(upper), "graphite_hi")
        s.write()

    # 06 print plate: module as printed on a 256 mm plate
    if want("plate"):
        s = Scene("plate", cam={"dir": [0.6, -1.25, 1.1], "fov": 20, "pad": 0.85}, plate=256)
        T = trimesh.transformations.translation_matrix((0, -Dp / 2, 0))
        s.add(mod.copy().apply_transform(T), "graphite")
        s.write()

    # 07 spool envelope: top view, smallest and largest spools on the lips
    if want("envelope"):
        s = Scene("envelope", cam={"dir": [0.0, -0.001, 1.0], "fov": 18, "pad": 0.80, "ortho": 1}, noshadow=1,
                  labels=[["FRONT: RIM PROTRUDES 18-21 mm BETWEEN THE LIPS", [0, -12, H], [0, 60]]])
        s.add(mod, "graphite")
        for Dd, col in ((210.0, "red"), (194.0, "teal")):
            Rr = Dd / 2
            yc = D["y_l"] + math.sqrt(Rr ** 2 - P.lip_x ** 2)
            ring = (m3.Manifold.cylinder(1.0, Rr, Rr, 256) - m3.Manifold.cylinder(3, Rr - 1.2, Rr - 1.2, 256).translate((0, 0, -1)))
            s.add(tm(ring.translate((0, yc, H + 6))), "filament", FIL[col])
        s.write()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
