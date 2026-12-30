"""
Pictures showing both SpikeRolls (Blender / bpy, Cycles). Rollers and the key ring are to scale.

    python scene.py SHOT [scale]      SHOT: cover, lineup, thumb   (scale 0.4 = quick look)
"""
import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [f"{ROOT}/spikeroll-keychain"]
spec = importlib.util.spec_from_file_location("keyscene", f"{ROOT}/spikeroll-keychain/scene.py")
K = importlib.util.module_from_spec(spec); spec.loader.exec_module(K)
S, REG = K.S, K.VARIANTS["SpikeRoll_V2"]


def stand(ob, x, y, turn):
    ob.location = (x, y, 0); ob.rotation_euler.z = math.radians(turn); return ob


def key_and_ring(col, q, heading, xy, roll):
    """Keychain lying down with a steel ring through its loop, nudged so ring, loop and table do not cut into each other."""
    o = K.key(col, q); S.lie(o, heading, xy, roll); K.ring(o); r = K.bpy.context.object
    r.matrix_world.translation += K.Matrix.Translation((0, 0, .22)).translation - .5 * (o.matrix_world.to_3x3() @ K.Vector((0, 0, 1))).normalized(); return o


def touching():
    """Stop if two parts of the scene cut into each other."""
    from mathutils.bvhtree import BVHTree
    t = []
    for o in [o for o in K.bpy.data.objects if o.type == "MESH" and o.name != "Plane"]:
        M = o.matrix_world; t.append((o.name, BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])))
    bad = [(a, b) for i, (a, x) in enumerate(t) for b, y in t[:i] if x.overlap(y)]
    print("parts", [n for n, _ in t], "touching", bad); assert not bad, f"Error: parts touch {bad}"


def label(src, dst):
    """Sizes under the lineup."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(src).convert("RGB"); d = ImageDraw.Draw(im); k = im.width / 1600
    f = lambda s, b: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", int(s * k))
    for x, a, b in ((520, "SpikeRoll", "76 mm"), (1080, "SpikeRoll Keychain", "88 mm with loop")):
        d.text((x * k, 1040 * k), a, fill="#1d1f2b", font=f(46, 1), anchor="mm"); d.text((x * k, 1098 * k), b, fill="#5b5f70", font=f(38, 0), anchor="mm")
    im.save(dst)


def main(shot, k=1.0):
    os.makedirs(f"{HERE}/renders", exist_ok=True); out = f"{HERE}/renders/{shot}.png"
    s = lambda w, h, n: (int(w * k), int(h * k), max(12, int(n * min(1, k + .1)))); q = 48 if k > .6 else 24
    if shot == "cover":
        S.studio(*s(1600, 1200, 44))
        stand(S.roller(REG, [S.BLUE], q=q), -34, 24, 25)
        key_and_ring(S.ORANGE, q, 112, (2, -34), 262)
        S.shoot(out, (2, 0, 29), (.10, -1, .52), 160)
    elif shot == "lineup":
        S.studio(*s(1600, 1200, 40))
        stand(S.roller(REG, [S.BLUE], q=q), -29, 0, 20); stand(K.key(S.ORANGE, q), 29, 0, 20)
        S.shoot(out, (0, 0, 32), (0, -1, .30), 166); label(out, out)
    elif shot == "thumb":
        S.dark(*s(1600, 1200, 48), (.08, .30, 1), (1, .10, .45)); S.sign("SPIKEROLL", (4, 66, 40), 146, ("FF0A50", "FF5A00"))
        a = S.roller(REG, ["1226E8"], q=q); S.lie(a, -52, (-33, 20), 60)
        key_and_ring("FF4A00", q, 48, (20, -14), 250); touching()
        S.shoot(out, (7, 0, 27), (0, -1, .36), 160, 60)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
