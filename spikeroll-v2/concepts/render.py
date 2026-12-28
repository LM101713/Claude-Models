"""Cycles renders of the concept meshes.  python render.py OUT.png WxH SAMPLES VIEW key[:N][@hex] ..."""
import math, sys
import bpy, numpy as np
from mathutils import Vector
import geometry as G


def lin(h):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)


def silk(name, hexcol):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexcol)
    b.inputs["Metallic"].default_value = .62; b.inputs["Roughness"].default_value = .27
    # 0.2 mm layer lines
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    mul, sn, bp = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeBump")
    mul.operation, sn.operation = "MULTIPLY", "SINE"; mul.inputs[1].default_value = 2 * math.pi / .2
    bp.inputs["Strength"].default_value = .10; bp.inputs["Distance"].default_value = .03
    L = nt.links.new
    L(tc.outputs["Object"], sep.inputs[0]); L(sep.outputs["Z"], mul.inputs[0]); L(mul.outputs[0], sn.inputs[0])
    L(sn.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    return m


def obj(spec, res):
    col = "2A35C4"
    if "@" in spec: spec, col = spec.split("@")
    key, N = (spec.split(":") + [None])[:2]
    V, F, _ = G.build(key, res, int(N) if N else None)
    me = bpy.data.meshes.new(key)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * 3)
    me.update(); me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(24))
    ob = bpy.data.objects.new(spec, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(silk(spec, col)); return ob


def area(loc, tgt, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new("a", l); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def main(out, size, samples, view, specs, bg="E9EAF2", res=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; W, H = map(int, size.split("x"))
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = lin(bg); w.node_tree.nodes["Background"].inputs[1].default_value = .32
    fl = bpy.data.materials.new("floor"); fl.use_nodes = True
    fl.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = lin(bg)
    fl.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
    bpy.ops.mesh.primitive_plane_add(size=6000); bpy.context.object.data.materials.append(fl)
    n = len(specs); gap = 52
    for i, s in enumerate(specs):
        o = obj(s, res)
        if view == "lie":
            rz = math.radians(-62 + 0 * i); o.rotation_euler = (math.radians(90), 0, rz)
            d = Vector((math.sin(rz), -math.cos(rz), 0)); o.location = -d * 40 + Vector((0, 0, 18.6))
        elif view == "end":
            o.location = ((i - (n - 1) / 2) * gap, 0, 0)
        else:
            o.rotation_euler = (0, 0, math.radians(-14)); o.location = ((i - (n - 1) / 2) * gap, 0, 0)
    area((-190, -170, 260), (0, 0, 40), 70, 2.9e6); area((230, -120, 130), (0, 0, 40), 60, 4.5e5, (1, .9, .8))
    area((60, 240, 220), (0, 0, 50), 110, 1.7e6, (.88, .92, 1))
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    cam.lens = 85; cam.clip_end = 5000
    span = max(96 * W / H if n == 1 else 0, n * gap + 6, 96 * W / H)
    if view == 'lie': span = 112
    tgt, loc = {"stand": ((0, 0, 39), (0, -1, .34)), "lie": ((0, 0, 15), (0, -1, .8)),
                "end": ((0, 0, 60), (0, -1, 1.15))}[view]
    dist = span / (2 * math.tan(cam.angle_x / 2 if W >= H else math.atan(math.tan(cam.angle_x / 2) * W / H)))
    loc = Vector(loc).normalized() * dist + Vector(tgt); co.location = loc
    co.rotation_euler = (Vector(tgt) - loc).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    import os
    a = sys.argv[1:]
    main(os.path.abspath(a[0]), a[1], int(a[2]), a[3], a[4:], res=float(os.environ.get("RES", 1)))
