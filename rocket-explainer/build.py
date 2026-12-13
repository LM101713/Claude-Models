"""Build the film's Blender scene and save it.

    python3 build.py                # writes rocket_explainer.blend
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402

from rk import story  # noqa: E402


def main():
    t = time.time()
    story.build()
    out = os.path.join(HERE, 'rocket_explainer.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print(f'built in {time.time() - t:.1f} s -> {out}')


if __name__ == '__main__':
    main()
