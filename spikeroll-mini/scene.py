"""
Renders for SpikeRoll Mini (Blender / bpy, Cycles), using the V2 studio.

    python scene.py SHOT [scale]      SHOT: hero, spin, trio, size, ends   (scale 0.4 = quick look)
"""
import importlib.util
import math
import os
import sys

from spikeroll_mini import HERE, MINI
from spikeroll import VARIANTS

spec = importlib.util.spec_from_file_location("studio", f"{HERE}/../spikeroll-v2/scene.py")
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)


def main(shot, k=1.0):
    os.makedirs(f"{HERE}/renders", exist_ok=True); out = f"{HERE}/renders/{shot}.png"
    s = lambda w, h, n: (int(w * k), int(h * k), max(12, int(n * min(1, k + .1))))
    q = 44 if k > .6 else 24
    roll = float(os.environ.get("ROLL", 110))
    if shot == "hero":
        S.studio(*s(1600, 1200, 40)); S.lie(S.roller(MINI, [S.ORANGE], q=q), -62, roll=roll)
        S.shoot(out, (0, 0, 12), (0, -1, .8), 84)
    elif shot == "spin":
        S.studio(*s(1800, 1000, 32))
        for i in range(3):
            o = S.roller(MINI, [S.ORANGE], q=q); o.location.x = (i - 1) * 41; o.rotation_euler.z = math.radians(120 * i + 20)
        S.shoot(out, (0, 0, 28.5), (0, -1, .34), 138)
    elif shot == "trio":
        S.studio(*s(1600, 1200, 32))
        for col, xy, r in (([S.TEAL], (11, -38), 125), ([S.ORANGE], (0, 0), 70), ([S.BLUE], (-11, 38), 110)):
            S.lie(S.roller(MINI, col, q=q), -58, xy, r)
        S.shoot(out, (3, 0, 10), (.05, -1, 1.25), 166)
    elif shot == "size":
        S.studio(*s(1600, 1200, 32))
        a = S.roller(VARIANTS["SpikeRoll_V2"], [S.BLUE], q=q); a.location.x = -21; a.rotation_euler.z = math.radians(20)
        b = S.roller(MINI, [S.ORANGE], q=q); b.location.x = 21; b.rotation_euler.z = math.radians(20)
        S.shoot(out, (0, 0, 36), (0, -1, .34), 130)
    elif shot == "ends":
        S.studio(*s(1600, 1000, 32))
        S.lie(S.roller(MINI, [S.ORANGE], q=q), -40, (-24, 0), roll); S.lie(S.roller(MINI, [S.ORANGE], q=q), 140, (24, 0), roll)
        S.shoot(out, (0, -4, 12), (0, -1, .55), 118)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
