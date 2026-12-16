"""Blender (bpy 5.x as a Python module) studio, project file and renders for SKYHOOK SH-05.

Meshes come straight from the exported STL files (trimesh), so every render shows exactly
the geometry that ships. Units: 1 Blender unit = 1 mm.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from . import params as P

COLORS = {
    "white": "EEECE7",      # warm white PLA
    "orange": "FF6A13",     # Odd Layer orange
    "graphite": "2B2D31",
    "black": "18191B",
    "silver": "A7ABB0",
    "blue": "2F5D9E",
    "desk": "D9D5CE",
    "wall": "E6E3DD",
    "pei": "1D1D20",
}
COLL = {}


# ===================================================================== helpers
def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    return tuple(srgb_to_lin(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)


def collection(name, parent=None):
    if name in COLL:
        return COLL[name]
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    COLL[name] = c
    return c


def mesh_object(name, tm, coll, mat=None, smooth_deg=32, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(tm.vertices).tolist(), [], np.asarray(tm.faces).tolist())
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    except AttributeError:
        pass
    ob.location = loc
    return ob


def material(name, hexcol, rough=0.5, layer=0.2, layer_bump=0.12, spec=0.45, sheen=0.0):
    """PLA-like material with fine layer lines along object Z (every part prints upright)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_lin(hexcol)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    if sheen:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if not layer:
        return m
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs[0])
    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 2 * math.pi / layer
    links.new(sep.outputs["Z"], mul.inputs[0])
    sin = nodes.new("ShaderNodeMath")
    sin.operation = "SINE"
    links.new(mul.outputs[0], sin.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = layer_bump
    bump.inputs["Distance"].default_value = 0.02
    links.new(sin.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def fabric(name, hexcol, rough=0.75, scale=1.6, strength=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_lin(hexcol)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Sheen Weight"].default_value = 0.4
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 10.0
    tc = nodes.new("ShaderNodeTexCoord")
    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.3
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def look_at(ob, target, up="Y"):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", up).to_euler()


def camera(name, loc, target, lens=70, ortho=None, coll="SH05_Cameras"):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.clip_start = 1.0
    cam.clip_end = 20000.0
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cam)
    collection(coll).objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def area_light(name, loc, target, size, power, color=(1, 1, 1), coll="SH05_Studio", spread=None):
    lt = bpy.data.lights.new(name, "AREA")
    lt.size = size
    lt.energy = power
    lt.color = color
    if spread is not None:
        lt.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, lt)
    ob.visible_camera = False
    collection(coll).objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def cyclorama(name, mat, coll, width=4000, depth=2600, height=2200, radius=600, y_back=900):
    """Seamless floor + curved backdrop (floor at z = 0, wall behind at +y)."""
    verts, faces = [], []
    prof = [(y, 0.0) for y in np.linspace(-depth, y_back - radius, 20)]
    for k in range(1, 17):
        a = math.radians(90 * k / 16)
        prof.append((y_back - radius + radius * math.sin(a), radius - radius * math.cos(a)))
    prof += [(y_back, z) for z in np.linspace(radius + 50, height, 8)]
    for i, (y, z) in enumerate(prof):
        verts += [(-width / 2, y, z), (width / 2, y, z)]
        if i:
            a = 2 * (i - 1)
            faces.append((a, a + 1, a + 3, a + 2))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    me.materials.append(mat)
    return ob


def setup_render(sc, samples=128, res=(1600, 1200)):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"


def set_visible(names):
    for name, c in COLL.items():
        hide = name not in names and name not in ("SH05_Cameras",)
        if name.startswith("SH05_Studio") or name == "SH05_Cyc":
            hide = name not in names
        c.hide_render = hide
        c.hide_viewport = hide


def shot(sc, cam, path, colls, res=(1600, 1200), samples=None):
    only = os.environ.get("SH_SHOTS")          # e.g. SH_SHOTS=01,03 renders only those
    if only and not any(os.path.basename(path).startswith(k) for k in only.split(",")):
        return False
    set_visible(colls)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    if samples:
        sc.cycles.samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path, flush=True)
    return True
