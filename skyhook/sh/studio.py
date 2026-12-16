"""Blender project and renders for SKYHOOK SH-05 (bpy 5.x as a Python module).

Everything shown is the exported geometry (the same meshes as the STL files); the headphones
are the generic S / M / L envelopes used by the clearance check, not a real product.
"""
import math
import os

import bpy
import numpy as np

from . import headphones as H
from . import params as P
from . import scene as S

PLATE_TOP = 4.5                     # build plates in the print-plate shot stand on the floor, 4 mm thick

PALETTES = {
    "Classic": dict(core="EEECE7", nose="FF6A13", pad="2B2D31"),
    "Midnight": dict(core="2B2D31", nose="A7ABB0", pad="18191B"),
    "Apollo": dict(core="D9DCE0", nose="2F5D9E", pad="EEECE7"),
}


def _mesh_data(name, tm, smooth_deg=30):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(tm.vertices).tolist(), [], np.asarray(tm.faces).tolist())
    me.validate()
    me.update()
    for poly in me.polygons:
        poly.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    except AttributeError:
        pass
    return me


def _obj(name, me, coll, mat, loc=(0, 0, 0), rot_z=0.0):
    ob = bpy.data.objects.new(name, me)
    S.collection(coll).objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (0, 0, rot_z)
    if mat is not None:                      # mesh data is shared, so materials go on the object
        if len(me.materials) == 0:
            me.materials.append(None)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat
    return ob


def _headphones(prefix, size, xb, zs, coll, mats, offset=(0, 0, 0)):
    for n, m in H.build(size, xb, zs, segs=72).items():
        mat = (mats["band"] if n == "band" else mats["pad"] if n.startswith("pad") else
               mats["metal"] if n.startswith("slider") else mats["shell"])
        me = _mesh_data(f"{prefix}_{n}", m, 40)
        _obj(f"{prefix}_{n}", me, coll, mat, loc=offset)


def _pei_plate(name, coll, size, loc, mat):
    import trimesh
    plate = trimesh.creation.box(extents=(size[0], size[1], 4.0))
    plate.apply_translation((0, 0, PLATE_TOP - 2.0))     # kept off the floor: coplanar faces shade black
    me = _mesh_data(name, plate, 10)
    return _obj(name, me, coll, mat, loc=loc)


def build_project(out, g, ninfo, hp, coupon_meshes=None, prn=None, render=False, samples=128, pct=100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S.COLL.clear()
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.001
    sc.unit_settings.length_unit = "MILLIMETERS"
    for c in ("SH05_Stand", "SH05_Phones_M", "SH05_Exploded", "SH05_Sizes", "SH05_Colours", "SH05_Print_Plates",
              "SH05_Studio", "SH05_Cyc", "SH05_Cameras"):
        S.collection(c)

    # ------------------------------------------------------------------ materials
    mat = {}
    for pal, cols in PALETTES.items():
        for part, hexc in cols.items():
            rough = 0.42 if part != "pad" else 0.72
            mat[(pal, part)] = S.material(f"PLA_{pal}_{part}", hexc, rough, layer=0.2, layer_bump=0.10)
    phones = dict(shell=S.material("Phones_shell", "2A2B2F", 0.42, layer=0),
                  pad=S.fabric("Phones_pads", "3B3C40", 0.75, 3.0, 0.15),
                  band=S.fabric("Phones_band", "262628", 0.7, 2.0, 0.2),
                  metal=S.material("Phones_metal", "9EA2A8", 0.28, layer=0, spec=0.6))
    desk = S.material("Studio_backdrop", "A9A49C", 0.7, layer=0, spec=0.2)
    pei = S.fabric("PEI_textured", "3B3934", 0.85, 60.0, 0.12)

    # ------------------------------------------------------------------ meshes (shared data)
    md = {n: _mesh_data(f"SH05_{n}", g[n]) for n in ("pad", "core", "nose")}
    C = PALETTES["Classic"]
    for n in ("pad", "core", "nose"):
        _obj(f"SH05_{n.capitalize()}", md[n], "SH05_Stand", mat[("Classic", n)])

    sizes = {h["size"]: h for h in hp}
    hM = [h for h in hp if h["size"].startswith("M")][0]
    _headphones("PhonesM", P.HEADPHONES[hM["size"]], hM["xb"], hM["zs"], "SH05_Phones_M", phones)

    # exploded: core and nose lifted off along the axis so both threaded joints show
    for n, dzz in (("pad", 0.0), ("core", 55.0), ("nose", 125.0)):
        _obj(f"Exploded_{n}", md[n], "SH05_Exploded", mat[("Classic", n)], loc=(0, 0, dzz))

    # sizes S / M / L side by side (camera looks at -Y side, so spread along x)
    for i, h in enumerate(hp):
        off = ((i - 1) * 330.0, 0, 0)
        for n in ("pad", "core", "nose"):
            _obj(f"Size{i}_{n}", md[n], "SH05_Sizes", mat[("Classic", n)], loc=off)
        _headphones(f"Size{i}", P.HEADPHONES[h["size"]], h["xb"], h["zs"], "SH05_Sizes", phones, offset=off)

    # colourways
    for i, pal in enumerate(PALETTES):
        off = ((i - 1) * 230.0, 0, 0)
        for n in ("pad", "core", "nose"):
            _obj(f"Colour_{pal}_{n}", md[n], "SH05_Colours", mat[(pal, n)], loc=off)

    # print plates (as exported: every part upright)
    if prn is not None:
        pm = {n: _mesh_data(f"SH05_print_{n}", prn[n]) for n in ("pad", "core", "nose")}
        _pei_plate("Plate_1", "SH05_Print_Plates", (300, 320), (-170, 0, 0), pei)
        _pei_plate("Plate_2", "SH05_Print_Plates", (300, 320), (170, 0, 0), pei)
        _obj("Print_core", pm["core"], "SH05_Print_Plates", mat[("Classic", "core")], loc=(-170 - 20, 0, PLATE_TOP))
        _obj("Print_pad", pm["pad"], "SH05_Print_Plates", mat[("Classic", "pad")], loc=(170 - 30, 0, PLATE_TOP))
        _obj("Print_nose", pm["nose"], "SH05_Print_Plates", mat[("Classic", "nose")], loc=(170 + 80, 0, PLATE_TOP))

    # ------------------------------------------------------------------ studio
    S.cyclorama("Backdrop", desk, S.COLL["SH05_Cyc"], width=6000, depth=3000, height=2600, radius=700, y_back=1100)
    w = bpy.data.worlds.new("SH05_World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = S.hex_lin("D8D4CE")
    bg.inputs["Strength"].default_value = 0.25
    S.area_light("Key", (-900, -600, 800), (0, 0, 170), 700, 4.2e6, color=(1.0, 0.96, 0.91), spread=100)
    S.area_light("Fill", (700, -900, 300), (0, 0, 170), 1000, 0.9e6, color=(0.92, 0.95, 1.0), spread=120)
    S.area_light("Rim", (500, 650, 650), (0, 0, 200), 400, 2.6e6, spread=40)
    S.area_light("Top", (0, -200, 1400), (0, 0, 0), 800, 0.8e6, spread=90)
    S.setup_render(sc, samples, (1600, 1200))
    sc.render.resolution_percentage = pct
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.0

    cams = dict(
        hero=S.camera("Cam_01_hero", (-760, -800, 430), (30, 0, 172), lens=70),
        product=S.camera("Cam_02_product", (-720, -720, 380), (14, 0, 174), lens=66),
        hook=S.camera("Cam_03_hook", (380, -360, 420), (48, 0, 205), lens=58),
        exploded=S.camera("Cam_04_exploded", (-800, -820, 520), (12, 0, 232), lens=64),
        side=S.camera("Cam_05_side", (20, -1400, 185), (20, 0, 185), ortho=400),
        plate=S.camera("Cam_06_plates", (0, -760, 620), (0, 0, 60), lens=45),
        sizes=S.camera("Cam_07_sizes", (0, -1500, 420), (0, 0, 165), lens=50),
        colours=S.camera("Cam_08_colours", (0, -1250, 380), (0, 0, 170), lens=50),
    )

    # embed the generator for reference
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for rel in ["skyhook.py"] + [os.path.join("sh", f) for f in sorted(os.listdir(os.path.join(here, "sh"))) if f.endswith(".py")]:
        t = bpy.data.texts.new(rel)
        with open(os.path.join(here, rel)) as fh:
            t.write(fh.read())

    blend = os.path.join(out, "models", "SH05_Skyhook.blend")
    S.set_visible(["SH05_Stand", "SH05_Phones_M", "SH05_Studio", "SH05_Cyc"])
    sc.camera = cams["hero"]
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    print("saved", blend, flush=True)

    if not render:
        return blend
    rd = os.path.join(out, "renders")
    os.makedirs(rd, exist_ok=True)
    std = ["SH05_Studio", "SH05_Cyc"]
    S.shot(sc, cams["hero"], os.path.join(rd, "01_hero.png"), ["SH05_Stand", "SH05_Phones_M"] + std)
    S.shot(sc, cams["product"], os.path.join(rd, "02_product.png"), ["SH05_Stand"] + std)
    S.shot(sc, cams["hook"], os.path.join(rd, "03_hook_detail.png"), ["SH05_Stand"] + std)
    S.shot(sc, cams["exploded"], os.path.join(rd, "04_exploded.png"), ["SH05_Exploded"] + std)
    S.shot(sc, cams["side"], os.path.join(rd, "05_side_profile.png"), ["SH05_Stand"] + std, res=(1200, 1400))
    if prn is not None:
        S.shot(sc, cams["plate"], os.path.join(rd, "06_print_plates.png"), ["SH05_Print_Plates"] + std)
    S.shot(sc, cams["sizes"], os.path.join(rd, "07_sizes_S_M_L.png"), ["SH05_Sizes"] + std, res=(2000, 1100))
    S.shot(sc, cams["colours"], os.path.join(rd, "08_colourways.png"), ["SH05_Colours"] + std, res=(1800, 1200))
    # leave the file showing the hero shot
    S.set_visible(["SH05_Stand", "SH05_Phones_M", "SH05_Studio", "SH05_Cyc"])
    sc.camera = cams["hero"]
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    return blend
