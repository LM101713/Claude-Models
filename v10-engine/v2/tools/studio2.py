"""Picture studio for the looks work (job 5): the same camera and light for before and after.

    python3.13 v2/tools/studio2.py before   front34 side    # engine #1's parts as they are, today's colours
    python3.13 v2/tools/studio2.py recolour front34 side    # the same shapes in the new colours
    python3.13 v2/tools/studio2.py after    front34 side    # the v2 engine with the new looks parts (v2/looks/reg/*.json)
    options: --engine1 (after: on engine #1 instead of v2) --only intake,headers (which new sets)
             --size 1600x1200 --samples 96 --quick (small and noisy) --name <file name start>

A scene is a list of engine-frame STLs with a material name. New parts say in their registry entry
which old parts they replace. Pictures go to v2/renders/looks/<scene>_<view>.png.
"""
import argparse
import glob
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from skin import bpyutil as U  # noqa: E402

LOOKS = os.path.join(ROOT, "v2", "looks")
OUT = os.path.join(ROOT, "v2", "renders", "looks")
# camera direction from the engine, zoom, what to look at (None = whole engine, else a point in engine mm)
VIEWS = {
    "front34": ((1.0, 0.9, 0.45), 1.0, None),
    "rear34": ((-1.0, -0.9, 0.45), 1.0, None),
    "side": ((0.0, -1.0, 0.12), 1.0, None),
    "front": ((1.0, 0.0, 0.15), 1.0, None),
    "left34": ((0.75, -1.0, 0.4), 1.0, None),
    "top34": ((0.6, -0.7, 1.0), 1.15, None),
    "intake": ((0.7, -0.7, 0.8), 2.1, (0, 0, 130)),
    "headers": ((0.35, -1.0, 0.15), 1.9, (-20, -100, 0)),
    "wires": ((-0.5, -1.0, 0.6), 1.9, (-20, -95, 60)),
    "nose": ((1.0, 0.35, 0.25), 1.8, (140, 0, 20)),
    "race_front34": ((1.0, 0.9, 0.42), 0.95, (11, 0, 26)),
    "race_left34": ((0.9, -0.95, 0.42), 0.95, (11, 0, 26)),
    "race_nose": ((1.0, 0.55, 0.28), 1.75, (135, 5, 12)),
    "race_top": ((0.8, 0.9, 0.75), 1.8, (0, 0, 138)),
}


# ---------------------------------------------------------------------------
# materials: base colour, metallic, roughness, bump (0..1 cast grain)
# ---------------------------------------------------------------------------
MATS = {
    "cast_silver": ((0.60, 0.61, 0.62), 0.85, 0.46, 0.35),
    "machined": ((0.72, 0.73, 0.74), 1.0, 0.24, 0.0),
    "black_satin": ((0.018, 0.018, 0.020), 0.0, 0.42, 0.10),
    "black_cast": ((0.022, 0.022, 0.024), 0.0, 0.62, 0.45),
    "black_gloss": ((0.012, 0.012, 0.014), 0.0, 0.16, 0.0),
    "stainless": ((0.62, 0.56, 0.49), 1.0, 0.24, 0.05),
    "weld": ((0.45, 0.36, 0.30), 1.0, 0.38, 0.3),
    "steel": ((0.70, 0.71, 0.73), 1.0, 0.20, 0.0),
    "dark_steel": ((0.16, 0.16, 0.17), 0.9, 0.42, 0.0),
    "rubber": ((0.012, 0.012, 0.012), 0.0, 0.75, 0.0),
    "braid": ((0.03, 0.03, 0.032), 0.1, 0.55, 0.6),
    "brass": ((0.75, 0.55, 0.22), 1.0, 0.25, 0.0),
    "copper": ((0.72, 0.32, 0.16), 1.0, 0.30, 0.0),
    # plain filament, no paint: what the easy version really looks like
    "pla_silver": ((0.50, 0.51, 0.53), 0.25, 0.42, 0.0),
    "pla_black": ((0.022, 0.022, 0.024), 0.0, 0.70, 0.0),
    "pla_dark": ((0.20, 0.205, 0.215), 0.35, 0.40, 0.0),
    "petg_red": ((0.55, 0.015, 0.012), 0.0, 0.35, 0.0),
    "pla_old": ((0.42, 0.42, 0.42), 0.0, 0.5, 0.0),
    "led_red": ((0.9, 0.04, 0.02), 0.0, 0.3, 0.0),
    "red": ((0.55, 0.015, 0.012), 0.0, 0.32, 0.0),
    "blue": ((0.02, 0.10, 0.55), 0.0, 0.32, 0.0),
    "amber": ((0.95, 0.65, 0.25), 0.0, 0.3, 0.0),
    "walnut": ((0.16, 0.075, 0.035), 0.0, 0.35, 0.0),
    # the old palette, for honest "before" pictures
    "old_grey": ((0.66, 0.67, 0.69), 0.75, 0.58, 0.0),
    "old_black": ((0.025, 0.025, 0.027), 0.0, 0.78, 0.0),
    "old_header": ((0.80, 0.80, 0.78), 0.3, 0.35, 0.0),
}
_M = {}


def mat(name):
    if name in _M:
        return _M[name]
    base, metal, rough, bump = MATS[name]
    m = bpy.data.materials.new("M_" + name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if name in ("black_gloss", "red", "blue", "walnut", "black_satin"):
        b.inputs["Coat Weight"].default_value = 0.25
    if name == "amber":
        b.inputs["Transmission Weight"].default_value = 0.6
        b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.15, 1.0)
        b.inputs["Emission Strength"].default_value = 1.2
    if name == "led_red":
        b.inputs["Emission Color"].default_value = (1.0, 0.05, 0.02, 1.0)
        b.inputs["Emission Strength"].default_value = 2.5
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 1.6          # object coordinates are millimetres: grain about 0.6 mm
        no.inputs["Detail"].default_value = 3.0
        bu = nt.nodes.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value = bump * 0.35
        bu.inputs["Distance"].default_value = 0.12
        nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
        nt.links.new(no.outputs["Fac"], bu.inputs["Height"])
        nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    if name.startswith("pla_"):                          # layer lines: fine waves up the engine, 0.2 mm apart (0.4 here, so they show)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.bands_direction = "Z"
        wv.inputs["Scale"].default_value = 0.8
        bu = nt.nodes.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = 0.25, 0.05
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        nt.links.new(wv.outputs["Color"], bu.inputs["Height"])
        nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    _M[name] = m
    return m


# ---------------------------------------------------------------------------
# scenes
# ---------------------------------------------------------------------------
def old_material(n):
    if n.startswith(("valve_cover", "oil_cap", "pan", "damper", "accessory", "stand", "bracket", "plinth")):
        return "old_black"
    if n.startswith(("header_", "collector", "throttle")):
        return "old_header"
    if n.startswith("boot"):
        return "amber"
    return "steel" if n.startswith("edition") else "old_grey"


def before():
    out = [(n, f, old_material(n)) for n, f in _asm()]
    for n in ("end_plate_front", "end_plate_rear", "valley_beam"):
        out.append((n, os.path.join(ROOT, "skin", "core", n + ".stl"), "dark_steel"))
    return out


def _asm():
    d = os.path.join(ROOT, "skin", "assembly")
    return [(f[:-4], os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(".stl")]


# finish of the engine #1 parts that stay, in the new colour scheme (black block, silver heads: docs/FINISH_PLAN.md)
NEW_FINISH = [("crankcase", "black_cast"), ("block", "black_cast"), ("bank_", "black_cast"), ("head_", "cast_silver"), ("valve_cover", "black_satin"), ("oil_cap", "machined"),
              ("header_plate", "machined"), ("header_", "stainless"), ("collector", "stainless"), ("boot", "red"), ("intake", "cast_silver"),
              ("throttle", "machined"), ("pan", "cast_silver"), ("bellhousing", "cast_silver"), ("front_cover", "cast_silver"), ("damper", "black_satin"),
              ("accessory", "black_satin"), ("alternator", "cast_silver"), ("stand", "black_satin"), ("bracket", "black_satin"), ("plinth", "black_satin"),
              ("edition", "brass"), ("end_plate", "black_cast"), ("valley_beam", "black_cast")]


def new_material(n):
    for k, m in NEW_FINISH:
        if n.startswith(k):
            return m
    return "cast_silver"


COVERS = ("valve_cover", "oil_cap", "header", "collector", "boot", "intake", "throttle", "front_cover", "accessory", "alternator", "damper", "bellhousing")


def base(engine1):
    """[(name, file)] of the engine the new parts sit on: engine #1, or v2 with the covers it still borrows from engine #1."""
    core = os.path.join(ROOT, "skin", "core")
    if engine1:
        return _asm() + [(n, os.path.join(core, n + ".stl")) for n in ("end_plate_front", "end_plate_rear", "valley_beam")]
    out = [(n, f) for n, f in _asm() if n.startswith(COVERS)]
    for f in sorted(glob.glob(os.path.join(ROOT, "v2", "parts", "reg", "*.json"))):
        for p in json.load(open(f))["parts"]:
            if p.get("kind") == "static" and not p["name"].startswith(("rail", "elec", "hall", "motor", "belt", "pulley", "spacer", "bearing")):
                out.append((p["name"], os.path.join(ROOT, p["file"]) if "/" in p["file"] else os.path.join(ROOT, "v2", "parts", "asm", p["file"])))
    return out


def after(only=None, engine1=False, looks=True):
    new, gone = [], []
    for f in sorted(glob.glob(os.path.join(LOOKS, "reg", "*.json"))) if looks else []:
        if only and os.path.basename(f)[:-5] not in only:
            continue
        d = json.load(open(f))
        gone += d.get("replaces", [])
        for p in d["parts"]:
            if p.get("file"):
                path = os.path.join(ROOT, p["file"]) if "/" in p["file"] else os.path.join(LOOKS, "asm", p["file"])
                new.append((p["name"], path, p.get("mat", "cast_silver")))
    return [(n, f, new_material(n)) for n, f in base(engine1) if not any(n.startswith(g) for g in gone)] + new


def easy():
    """Engine #1 with the easy version (v2/looks/easy), everything as it comes off the printer."""
    d = json.load(open(os.path.join(LOOKS, "easy", "easy.json")))
    black = ("stand", "bracket", "plinth")
    return [(n, f, "pla_black" if n.startswith(black) else "pla_old") for n, f in base(True) if not any(n.startswith(g) for g in d["replaces"])] + \
           [(p["name"], os.path.join(ROOT, p["file"]), p["mat"]) for p in d["parts"] if "magnets" not in p["name"]]


def race():
    """Engine #1 with the stock car set (v2/looks/race): plain filament, block and banks in black."""
    d = json.load(open(os.path.join(LOOKS, "race", "race.json")))
    black = ("stand", "bracket", "plinth", "crankcase", "bank_", "end_plate", "valley_beam")
    return [(n, f, "pla_black" if n.startswith(black) else "pla_silver") for n, f in base(True) if not any(n.startswith(g) for g in d["replaces"])] + \
           [(p["name"], os.path.join(ROOT, p["file"]), p["mat"]) for p in d["parts"] if "magnets" not in p["name"]]


def put(name, path, material):
    bpy.ops.wm.stl_import(filepath=path, global_scale=1.0)
    o = bpy.context.selected_objects[0]
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(mat(material))
    bpy.context.view_layer.objects.active = o
    # merge the STL's loose corners, then smooth everything flatter than 32 degrees
    me = o.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(32))
    except AttributeError:
        U.shade(o)
    if len(me.polygons) < 80000:                          # big flat faces stay flat next to a rounded edge (else: false light
        wn = o.modifiers.new("flat", "WEIGHTED_NORMAL")   # triangles). Not for the fine-meshed castings: there it makes speckles
        wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 100, True
    return o


def light(sc, bb):
    x0, x1, y0, y1, z0, z1 = bb
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    span = max(x1 - x0, y1 - y0, z1 - z0)

    def area(loc, energy, sx, sy):
        bpy.ops.object.light_add(type="AREA", location=c + Vector(loc) * span)
        L = bpy.context.object
        L.data.energy, L.data.shape, L.data.size, L.data.size_y = energy, "RECTANGLE", sx * span, sy * span
        L.rotation_euler = (c - L.location).to_track_quat("-Z", "Y").to_euler()
    area((1.4, -1.7, 1.7), 2.4e6, 1.6, 1.0)      # key
    area((1.3, 1.9, 1.0), 1.6e6, 1.8, 1.4)       # fill, front right
    area((-2.0, -0.9, 1.2), 1.7e6, 0.7, 1.8)     # rim strip
    area((-1.6, 1.8, 0.9), 1.1e6, 0.7, 1.8)
    area((0.0, 0.0, 2.6), 1.3e6, 2.6, 1.2)       # top softbox: gives the long highlight on pipes and covers
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.60, 0.61, 0.63, 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.42
    # one seamless grey sweep: floor + curved wall far behind, no horizon line
    bpy.ops.mesh.primitive_plane_add(size=span * 60, location=(c.x, c.y, z0 - 0.2))
    f = bpy.context.object
    m = bpy.data.materials.new("sweep")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.36, 0.365, 0.375, 1.0)
    b.inputs["Roughness"].default_value = 0.85
    f.data.materials.append(m)
    return c


def controls(plinth):
    """The four bought controls in the front face of the plinth (docs/BOM.md E7 to E10). For the pictures only."""
    bb = U.bbox(plinth)
    x, z = bb[1], bb[4] + 15.0                   # front face; holes 15 mm above the stand plate
    out = []

    def add(name, o, m):
        o.name = "stand_ctl_" + name
        o.data.materials.clear()
        o.data.materials.append(mat(m))
        U.shade(o)
        out.append(o)

    def ring(name, r1, r0, a, b, y, m, soft=0.0):
        o = U.cylinder(name, r1, x + a, x + b, y, z, "X", segs=96)
        if r0:
            U.boolean(o, U.cylinder(name + "_in", r0, x + a - 1, x + b + 1, y, z, "X", segs=96))
        if soft:
            U.bevel_edges(o, soft, 2, lambda c, d: abs(c.x - (x + b)) < 0.05)
        add(name, o, m)
    # 12 V jack: nut, threaded barrel, pin
    nut = U.cylinder("nut", 8.0, x, x + 2.0, -100.0, z, "X", segs=6)
    U.boolean(nut, U.cylinder("nut_in", 5.6, x - 1, x + 3, -100.0, z, "X", segs=64))
    add("jack_nut", nut, "dark_steel")
    ring("jack_barrel", 5.6, 3.1, -6.0, 3.0, -100.0, "black_satin", 0.4)
    ring("jack_floor", 3.1, 0, -6.0, -5.5, -100.0, "rubber")
    ring("jack_pin", 1.0, 0, -5.5, 2.0, -100.0, "steel")
    # power rocker: round bezel, tilted paddle
    ring("rocker_bezel", 11.6, 9.0, 0.0, 2.2, -78.0, "black_satin", 0.6)
    ring("rocker_floor", 9.0, 0, -2.0, 0.2, -78.0, "rubber")
    pad = U.box("paddle", x - 4.0, x + 3.6, -78.0 - 5.6, -78.0 + 5.6, z - 7.4, z + 7.4)
    U.bevel_edges(pad, 0.7, 2, lambda c, d: c.x > x + 3.5)
    U.rot(pad, "Y", 9.0, (x, -78.0, z))
    add("rocker_paddle", pad, "black_gloss")
    # speed knob: turned aluminium, knurled rim, a line on its face
    knob = U.cylinder("knob", 10.0, x + 0.8, x + 15.0, -46.0, z, "X", segs=96)
    for i in range(48):
        a = 2 * math.pi * i / 48
        U.boolean(knob, U.cylinder("kn", 0.45, x + 2.5, x + 13.0, -46.0 + 10.1 * math.cos(a), z + 10.1 * math.sin(a), "X", segs=8))
    U.bevel_edges(knob, 0.8, 2, lambda c, d: c.x > x + 14.9)
    add("knob", knob, "machined")
    line = U.box("line", x + 15.0, x + 15.15, -46.5, -45.5, z + 2.5, z + 8.8)
    U.rot(line, "X", 35.0, (x, -46.0, z))
    add("knob_line", line, "black_satin")
    # START: stainless bezel, red light ring, stainless cap
    ring("start_bezel", 9.4, 7.0, 0.0, 2.2, -22.0, "steel", 0.7)
    ring("start_light", 7.0, 5.7, 0.0, 1.7, -22.0, "led_red")
    ring("start_cap", 5.7, 0, 0.0, 2.6, -22.0, "steel", 0.4)
    return out


def shoot(scene_name, items, views, size, samples):
    U.reset_scene()
    _M.clear()
    sc = bpy.context.scene
    objs = [put(*it) for it in items]
    if scene_name not in ("before", "recolour"):
        objs += [c for o in list(objs) if o.name.startswith("plinth") for c in controls(o)]
    bbs = [U.bbox(o) for o in objs]
    bb = tuple(f(b[i] for b in bbs) for i, f in enumerate((min, max, min, max, min, max)))
    body = [U.bbox(o) for o in objs if not o.name.startswith(("stand", "plinth", "edition", "bracket", "base", "mount"))]
    eb = tuple(f(b[i] for b in body) for i, f in enumerate((min, max, min, max, min, max)))
    light(sc, bb)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.15
    sc.render.resolution_x, sc.render.resolution_y = size
    os.makedirs(OUT, exist_ok=True)
    # one fixed frame for every scene: before and after line up exactly
    ref = (-140.0, 162.0, -129.0, 129.0, -102.0, 162.0)
    rad = 0.5 * math.sqrt((ref[1] - ref[0]) ** 2 + (ref[3] - ref[2]) ** 2 + (ref[5] - ref[4]) ** 2)
    mid = Vector(((ref[0] + ref[1]) / 2, (ref[2] + ref[3]) / 2, (ref[4] + ref[5]) / 2 - 20.0))
    for v in views:
        d, zoom, tgt = VIEWS[v]
        d = Vector(d).normalized()
        cd = bpy.data.cameras.new(v)
        cd.lens, cd.clip_end = 60.0, 100000
        cam = bpy.data.objects.new(v, cd)
        sc.collection.objects.link(cam)
        t = Vector(tgt) if tgt else mid
        cam.location = t + d * (rad / math.sin(math.atan(18.0 / cd.lens)) * 1.10 / zoom)
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        sc.render.filepath = os.path.join(OUT, f"{scene_name}_{v}.png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"  {scene_name}_{v}.png ({time.time() - t0:.0f} s)", flush=True)
    return eb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", choices=["before", "recolour", "after", "easy", "race"])
    ap.add_argument("views", nargs="+")
    ap.add_argument("--size", default="1600x1200")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--engine1", action="store_true")
    ap.add_argument("--name")
    a = ap.parse_args()
    size = tuple(int(v) for v in a.size.split("x"))
    if a.quick:
        size, a.samples = (800, 600), 16
    items = before() if a.scene == "before" else easy() if a.scene == "easy" else race() if a.scene == "race" else after(None, True, False) if a.scene == "recolour" else after(a.only.split(",") if a.only else None, a.engine1)
    shoot(a.name or a.scene, items, a.views, size, a.samples)


if __name__ == "__main__":
    main()
