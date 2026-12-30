"""
Product renders for SpikeRoll V2 (Blender / bpy, Cycles).

    python scene.py SHOT [scale]      SHOT: hero, spin, zones   (scale 0.4 = quick look)
"""
import math
import os
import sys
from dataclasses import replace

import bpy
import numpy as np
from mathutils import Matrix, Vector

from spikeroll import VARIANTS, Roller, to_blender

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, TEAL, VIOLET = "2A35C4", "EB4F06", "0E8C8A", "7A2FB5"


def lin(h):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)


def silk(name, cols, zonal=False):
    """Silk PLA with 0.2 mm layer lines. Two colours = a gradient filament along the print height.
    zonal: colour each texture band from the 'zone' attribute (for the explainer picture only)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Metallic"].default_value = .62; b.inputs["Roughness"].default_value = .27
    tc, sep = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    if zonal:
        at = N.new("ShaderNodeAttribute"); at.attribute_name = "tint"
        L(at.outputs["Color"], b.inputs["Base Color"]); b.inputs["Metallic"].default_value = .35
    elif len(cols) == 1:
        b.inputs["Base Color"].default_value = lin(cols[0])
    else:
        mr, ramp = N.new("ShaderNodeMapRange"), N.new("ShaderNodeValToRGB")
        mr.inputs["From Max"].default_value = 76
        e = ramp.color_ramp.elements; e[0].color, e[1].color = lin(cols[0]), lin(cols[-1])
        for i, c in enumerate(cols[1:-1], 1): e.new(i / (len(cols) - 1)).color = lin(c)
        L(sep.outputs["Z"], mr.inputs["Value"]); L(mr.outputs[0], ramp.inputs[0]); L(ramp.outputs[0], b.inputs["Base Color"])
    mul, sn, bp = N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeBump")
    mul.operation, sn.operation = "MULTIPLY", "SINE"; mul.inputs[1].default_value = 2 * math.pi / .2
    bp.inputs["Strength"].default_value = .10; bp.inputs["Distance"].default_value = .03
    L(sep.outputs["Z"], mul.inputs[0]); L(mul.outputs[0], sn.inputs[0]); L(sn.outputs[0], bp.inputs["Height"])
    L(bp.outputs[0], b.inputs["Normal"])
    return m


def roller(P, cols, zonal=False, q=40):
    V, F, C = Roller(replace(P, quality=q)).mesh()
    ob, _ = to_blender("roller", V, F); me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(22))
    if zonal:
        a = me.color_attributes.new("tint", "FLOAT_COLOR", "CORNER")
        tint = np.array([lin(BLUE), lin("FF6A13"), lin("8FA0F6"), lin("D9DDF2")], np.float32)
        z = C[F]; z = np.where((z == 3).all(1), 3, np.where(z == 3, -1, z).max(1))
        a.data.foreach_set("color", np.repeat(tint[z], 3, 0).ravel())
    me.materials.append(silk("silk", cols, zonal))
    return ob


def lie(ob, heading, xy=(0, 0), roll=0):
    """Lay a roller on its side, resting on its tips, centred on xy."""
    co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = Matrix.Rotation(math.radians(heading), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Z")
    w = co @ np.array(M.to_3x3()).T; c = (w.max(0) + w.min(0)) / 2
    ob.matrix_world = Matrix.Translation((xy[0] - c[0], xy[1] - c[1], -w[:, 2].min())) @ M


def area(loc, tgt, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new("a", l); o.matrix_world = Matrix.Translation(loc) @ (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.collection.objects.link(o)


def studio(W, H, samples, bg="E9EAF2", world=.32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = lin("E9EAF2"); w.node_tree.nodes["Background"].inputs[1].default_value = world
    m = bpy.data.materials.new("floor"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(bg); b.inputs["Roughness"].default_value = .7
    bpy.ops.mesh.primitive_plane_add(size=6000); bpy.context.object.data.materials.append(m)
    area((-190, -170, 260), (0, 0, 30), 70, 2.9e6); area((230, -120, 130), (0, 0, 30), 60, 4.5e5, (1, .9, .8))
    area((60, 240, 220), (0, 0, 40), 110, 1.7e6, (.88, .92, 1))


def dark(W, H, samples, left, right):
    """Black glossy table, coloured light from behind on both sides: the facets catch the edges."""
    studio(W, H, samples, bg="06060A", world=.03); b = bpy.data.materials["floor"].node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .22
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    area((-90, -150, 190), (0, 0, 15), 40, 1.05e6)
    area((-190, 60, 70), (0, 0, 20), 50, 2.0e6, left); area((190, 60, 70), (0, 0, 20), 50, 2.0e6, right)
    area((0, 120, 190), (0, 0, 15), 50, 5e5)


def sign(text, loc, width, cols, power=.85):
    """Glowing letters standing behind the parts. cols: colour at the left and right end."""
    cu = bpy.data.curves.new("sign", "FONT"); cu.body = text; cu.align_x = "CENTER"; cu.extrude = .02
    cu.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf")
    o = bpy.data.objects.new("sign", cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    k = width / o.dimensions.x; o.scale = (k,) * 3; o.location = loc; o.rotation_euler.x = math.pi / 2
    m = bpy.data.materials.new("sign"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new
    em, tc, sp, rp = N.new("ShaderNodeEmission"), N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = lin(cols[0]), lin(cols[1]); em.inputs[1].default_value = power
    L(tc.outputs["Generated"], sp.inputs[0]); L(sp.outputs["X"], rp.inputs[0]); L(rp.outputs[0], em.inputs[0]); L(em.outputs[0], N["Material Output"].inputs[0])
    cu.materials.append(m)


def shoot(out, tgt, direction, width, lens=85):
    """width: how many mm across the frame at the target."""
    sc = bpy.context.scene; cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    cam.lens = lens; cam.sensor_fit = "HORIZONTAL"; cam.clip_end = 5000
    loc = Vector(direction).normalized() * (width / (2 * math.tan(cam.angle_x / 2))) + Vector(tgt)
    co.matrix_world = Matrix.Translation(loc) @ (Vector(tgt) - loc).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)


def main(shot, k=1.0):
    out = f"{HERE}/renders/{shot}.png"; os.makedirs(f"{HERE}/renders", exist_ok=True)
    P = VARIANTS["SpikeRoll_V2"]; s = lambda w, h, n: (int(w * k), int(h * k), max(12, int(n * min(1, k + .1))))
    q = 60 if k > .6 else 24
    if shot == "hero":
        studio(*s(1600, 1200, 48)); lie(roller(P, [BLUE], q=q), -62, roll=float(os.environ.get("ROLL", 110)))
        shoot(out, (0, 0, 15), (0, -1, .8), 118)
    elif shot == "spin":
        studio(*s(1800, 1000, 40))
        for i in range(3):
            o = roller(P, [BLUE], q=q); o.location.x = (i - 1) * 50; o.rotation_euler.z = math.radians(120 * i + 20)
        shoot(out, (0, 0, 36), (0, -1, .34), 168)
    elif shot == "zones":
        studio(*s(1200, 1200, 40)); o = roller(P, [BLUE], True, q=q); o.rotation_euler.z = math.radians(float(os.environ.get("ROLL", -14)))
        shoot(out, (0, 0, 37), (0, -1, .30), 96)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
