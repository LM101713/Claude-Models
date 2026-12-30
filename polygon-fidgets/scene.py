"""
Pictures of the fidgets (Blender / bpy, Cycles), to scale. Raised rings are only shown in positions where no two
rings overlap: every pose is checked before rendering.

    python scene.py SHOT [scale]      SHOT: hero, triangle, pentagon, flat, plate, thumb   (scale 0.4 = quick look)
"""
import importlib.util
import math
import os
import sys

import numpy as np

from fidget import HERE, Fidget, variants

spec = importlib.util.spec_from_file_location("studio", f"{HERE}/../spikeroll-v2/scene.py")
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
P = dict(variants()); RED = "D0161B"


def posed(name, lift=0., share=0.):
    """Rings with each one raised by `lift` against the one around it, and turned by `share` of the most it can turn at that height."""
    import manifold3d as m3
    out, z, t, last = [], 0., 0., None
    for k, (V, F) in enumerate(Fidget(P[name]).parts()):
        if k: z += lift

        def at(a):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); W = V @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + [0, 0, z]
            return W, m3.Manifold(m3.Mesh(W.astype(np.float32), F.astype(np.uint32)))
        if k and share:
            lo, hi = 0., 12.
            for _ in range(16):
                mid = (lo + hi) / 2; lo, hi = (lo, mid) if (last ^ at(t + mid)[1]).volume() > 1e-3 else (mid, hi)
            t += share * lo
        W, M = at(t)
        assert last is None or (last ^ M).volume() < 1e-3, f"{name}: ring {k} would overlap its neighbour"
        last = M; out.append((W, F))
    print(name, "lift", lift, "total twist", round(t, 1)); return out


def put(name, col, xy=(0, 0), turn=0., lift=0., share=0.):
    import bpy
    mat = S.silk(name, [col]); root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for i, (V, F) in enumerate(posed(name, lift, share)):
        ob, _ = S.to_blender(f"{name}_{i}", V, F); ob.data.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); ob.data.set_sharp_from_angle(angle=math.radians(24))
        ob.data.materials.append(mat); ob.parent = root
    root.location = (*xy, 0); root.rotation_euler.z = math.radians(turn)


def main(shot, k=1.0):
    os.makedirs(f"{HERE}/renders", exist_ok=True); out = f"{HERE}/renders/{shot}.png"; s = lambda w, h, n: (int(w * k), int(h * k), max(12, int(n * min(1, k + .1))))
    if shot == "hero":
        S.studio(*s(1600, 1200, 44))
        put("Triangle_Fidget_Stick", RED, (-46, 4), 14, 2.1, .9); put("Pentagon_Fidget_Stick", S.BLUE, (46, 4), 8, 2.1, .9)
        S.shoot(out, (0, 0, 29), (0, -1, .62), 184)
    elif shot in ("triangle", "pentagon"):
        n, c = ("Triangle_Fidget", RED) if shot == "triangle" else ("Pentagon_Fidget", S.BLUE)
        S.studio(*s(1600, 1200, 44)); put(n, c, (0, 0), 16, 2.1, .9); S.shoot(out, (0, 0, 9), (0, -1, .8), 122)
    elif shot == "thumb":
        S.dark(*s(1600, 1200, 48), (.08, .30, 1), (.05, 1, .55)); S.sign("TRIANGLE", (0, 62, 30), 116, ("00B4FF", "00FF66"))
        put("Triangle_Fidget", "E0121A", (0, -8), 16, 2.1, .9); S.shoot(out, (0, 0, 22), (0, -1, .5), 124, 60)
    elif shot == "flat":
        S.studio(*s(1600, 1000, 44)); put("Triangle_Fidget", RED, (-45, -5), 0, 0, .9); put("Pentagon_Fidget", S.BLUE, (43, 0), 0, 0, .9)
        S.shoot(out, (0, 0, 0), (0, -.001, 1), 190)
    elif shot == "plate":
        S.studio(*s(1600, 1200, 40), bg="2A2C31", world=.4)
        for n, c, xy in (("Triangle_Fidget", RED, (-46, -46)), ("Triangle_Fidget_Stick", RED, (-46, 40)), ("Pentagon_Fidget", S.BLUE, (46, -40)), ("Pentagon_Fidget_Stick", S.BLUE, (46, 44))): put(n, c, xy)
        S.shoot(out, (0, -4, 6), (0, -1, 1.1), 236)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
