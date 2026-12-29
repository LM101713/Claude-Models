"""
Renders for SpikeRoll Keychain (Blender / bpy, Cycles), using the V2 studio.

    python scene.py SHOT [scale]      SHOT: hero, loop   (scale 0.4 = quick look)
"""
import importlib.util
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

from spikeroll_keychain import HERE, KeyLoop, build
from spikeroll import VARIANTS, to_blender  # noqa: F401

spec = importlib.util.spec_from_file_location("studio", f"{HERE}/../spikeroll-v2/scene.py")
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)


def key(col, q=48):
    _, V, F = build(q); ob, _ = to_blender("keychain", V, F); me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(24))
    me.materials.append(S.silk("silk", [col])); return ob


def ring(ob, dia=32, wire=2.2):
    """A steel split ring through the loop, its far side resting on the table. A prop: not part of the print."""
    m = bpy.data.materials.new("steel"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = .22; b.inputs["Base Color"].default_value = (.62, .64, .67, 1)
    M = ob.matrix_world; R = M.to_3x3(); touch = M @ Vector((0, 0, KeyLoop().peak - wire * .7)); n = R @ Vector((0, 1, 0)); d = R @ Vector((0, 0, 1))
    t = math.asin(min((touch.z - wire / 2) / dia, 1)); u = (d * math.cos(t) - Vector((0, 0, 1)) * math.sin(t)).normalized()
    n = (n - u * n.dot(u)).normalized(); w = n.cross(u)
    bpy.ops.mesh.primitive_torus_add(major_radius=dia / 2, minor_radius=wire / 2, major_segments=160, minor_segments=24)
    r = bpy.context.object; bpy.ops.object.shade_smooth(); r.data.materials.append(m)
    r.matrix_world = Matrix.Translation(touch + u * dia / 2) @ Matrix((n, u, w)).transposed().to_4x4()


def main(shot, k=1.0):
    os.makedirs(f"{HERE}/renders", exist_ok=True); out = f"{HERE}/renders/{shot}.png"
    s = lambda w, h, n: (int(w * k), int(h * k), max(12, int(n * min(1, k + .1))))
    q = 48 if k > .6 else 24; roll = float(os.environ.get("ROLL", 262))
    if shot == "hero":
        S.studio(*s(1600, 1200, 40)); o = key(S.TEAL, q); S.lie(o, 118, (0, 0), roll)
        ring(o)
        S.shoot(out, (13, 0, 11), (0, -1, .8), 136)
    elif shot == "loop":
        S.studio(*s(1200, 1200, 36)); o = key(S.TEAL, q); o.rotation_euler.z = math.radians(float(os.environ.get("ROLL", 32)))
        S.shoot(out, (0, 0, 80), (0, -1, .42), 56)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
