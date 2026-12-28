"""
Pictures showing all three SpikeRoll sizes (Blender / bpy, Cycles). Rollers and the key ring are to scale.

    python scene.py SHOT [scale]      SHOT: cover, lineup, together, testplate   (scale 0.4 = quick look)
"""
import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [f"{ROOT}/spikeroll-keychain"]
spec = importlib.util.spec_from_file_location("keyscene", f"{ROOT}/spikeroll-keychain/scene.py")
K = importlib.util.module_from_spec(spec); spec.loader.exec_module(K)
S, MINI, REG = K.S, K.MINI, K.VARIANTS["SpikeRoll_V2"]


def stand(ob, x, y, turn):
    ob.location = (x, y, 0); ob.rotation_euler.z = math.radians(turn); return ob


def key_and_ring(col, q, heading, xy, roll):
    """Keychain lying down with a steel ring through its loop, nudged so ring, loop and table do not cut into each other."""
    o = K.key(col, q); S.lie(o, heading, xy, roll); K.ring(o); r = K.bpy.context.object
    r.matrix_world.translation += K.Matrix.Translation((0, 0, .22)).translation - .5 * (o.matrix_world.to_3x3() @ K.Vector((0, 0, 1))).normalized(); return o


def label(src, dst):
    """Sizes under the lineup."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(src).convert("RGB"); d = ImageDraw.Draw(im); k = im.width / 1600
    f = lambda s, b: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", int(s * k))
    for x, a, b in ((455, "Regular", "76 mm"), (905, "Mini", "60 mm"), (1255, "Keychain", "41 mm")):
        d.text((x * k, 1040 * k), a, fill="#1d1f2b", font=f(46, 1), anchor="mm"); d.text((x * k, 1098 * k), b, fill="#5b5f70", font=f(38, 0), anchor="mm")
    im.save(dst)


def main(shot, k=1.0):
    os.makedirs(f"{HERE}/renders", exist_ok=True); out = f"{HERE}/renders/{shot}.png"
    s = lambda w, h, n: (int(w * k), int(h * k), max(12, int(n * min(1, k + .1)))); q = 36 if k > .6 else 24
    if shot == "cover":
        S.studio(*s(1600, 1200, 44))
        stand(S.roller(REG, [S.BLUE], q=q), -21, 22, 25); S.lie(S.roller(MINI, [S.ORANGE], q=q), -66, (24, -6), 135)
        key_and_ring(S.TEAL, q, 112, (-34, -46), 262)
        S.shoot(out, (0, -4, 31), (.10, -1, .52), 160)
    elif shot == "lineup":
        S.studio(*s(1600, 1200, 40))
        stand(S.roller(REG, [S.BLUE], q=q), -34, 0, 20); stand(S.roller(MINI, [S.ORANGE], q=q), 10, 0, 20); stand(K.key(S.TEAL, q), 45, 0, 20)
        S.shoot(out, (0, 0, 27), (0, -1, .30), 156); label(out, out)
    elif shot == "together":
        S.studio(*s(1600, 1200, 40))
        S.lie(S.roller(REG, [S.BLUE], q=q), -58, (-8, 34), 110); S.lie(S.roller(MINI, [S.BLUE], q=q), -58, (0, -4), 135)
        key_and_ring(S.BLUE, q, 122, (-2, -36), 262)
        S.shoot(out, (2, 0, 14), (.05, -1, 1.25), 176)
    elif shot == "testplate":
        import numpy as np, trimesh
        sys.path.insert(0, HERE); from testplate import PIECES
        S.studio(*s(1600, 1200, 32), bg="2A2C31", world=.4)
        for n, c in zip(PIECES, (S.BLUE, S.ORANGE, S.TEAL, S.TEAL)):
            m = trimesh.load(f"{HERE}/models/pieces/{n}.stl"); ob, _ = K.to_blender(n, np.asarray(m.vertices), np.asarray(m.faces))
            ob.data.polygons.foreach_set("use_smooth", np.ones(len(m.faces), bool)); ob.data.set_sharp_from_angle(angle=math.radians(24)); ob.data.materials.append(S.silk(n, [c])); at = PIECES[n][4]; ob.location = (*at, 0)
        S.shoot(out, (-2, -2, 5), (.15, -1, 1.0), 112)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
