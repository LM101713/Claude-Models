"""Blender (bpy) stage: a sunny blue table, the reels in their printed colours, cameras."""

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import geom as G
from .bands import split
from .params import COL, SEAT, THR_LEN, TIP_H

MATS = {}


def lin(h):
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def reset(w, h, samples, blue="2F6FE4", exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = exposure
    world = bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.86, 1.0, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    # sun: hard shadow, like the light this top wants to be filmed in
    s = bpy.data.lights.new("Sun", "SUN")
    s.energy, s.angle, s.color = 4.2, math.radians(1.6), (1.0, 0.95, 0.86)
    ob = bpy.data.objects.new("Sun", s)
    sc.collection.objects.link(ob)
    ob.rotation_euler = Vector((-0.62, -0.50, 0.72)).to_track_quat("Z", "Y").to_euler()
    # table
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
    t = bpy.context.active_object
    t.name = "Table"
    t.data.materials.append(material("Table", blue, 0.62, layers=False))
    return sc


def material(name, hexcol, rough=0.42, layers=True, bump=0.16):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexcol)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.45
    if layers:     # 0.2 mm layer lines
        tc = nodes.new("ShaderNodeTexCoord")
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(tc.outputs["Object"], sep.inputs[0])
        mul = nodes.new("ShaderNodeMath")
        mul.operation, mul.inputs[1].default_value = "MULTIPLY", 2 * math.pi / 0.2
        links.new(sep.outputs["Z"], mul.inputs[0])
        sn = nodes.new("ShaderNodeMath")
        sn.operation = "SINE"
        links.new(mul.outputs[0], sn.inputs[0])
        bp = nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.03
        links.new(sn.outputs[0], bp.inputs["Height"])
        links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mesh_object(name, m, mat, smooth=32):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(float)
    t = np.asarray(mesh.tri_verts).astype(int)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], t.tolist())
    me.update()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def foot_bands(foot_print, swaps):
    """The foot's colour stripes: it is printed thread down beside its reel, so the filament
    changes cut it at the same heights, upside down."""
    zt = TIP_H + SEAT + THR_LEN
    return [(c, p.translate((0, 0, -zt)).rotate((180, 0, 0))) for c, p in split(foot_print, swaps)]


def add_top(name, reel, swaps, foot_print, loc=(0, 0), spin=0.0, lean=0.0, lean_dir=0.0, foot=True, mats=None):
    """A whole top standing on its tip (lean > 0 rests it on its rim)."""
    mats = mats if mats is not None else MATS
    for c in COL:
        if c not in mats:
            mats[c] = material("PLA_" + c, COL[c], 0.50 if c == "charcoal" else 0.40)
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    parts = [(c, p.translate((0, 0, G.reel_z()))) for c, p in split(reel, swaps)]
    if foot:
        parts += foot_bands(foot_print, swaps)
    for i, (c, p) in enumerate(parts):
        mesh_object(f"{name}_{i}_{c}", p, mats[c]).parent = e
    a, d = math.radians(lean), math.radians(lean_dir)
    e.matrix_world = (Matrix.Translation((*loc, 0)) @ Matrix.Rotation(d, 4, "Z") @ Matrix.Rotation(a, 4, "Y")
                      @ Matrix.Rotation(-d, 4, "Z") @ Matrix.Rotation(math.radians(spin), 4, "Z"))
    return e


def camera(loc, target, lens=70, fstop=None, focus=None):
    c = bpy.data.cameras.new("Cam")
    c.lens, c.clip_start, c.clip_end = lens, 1, 8000
    o = bpy.data.objects.new("Cam", c)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length
    return o


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
