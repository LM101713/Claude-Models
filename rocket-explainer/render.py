"""Render the film's 3D frames (RGBA PNG, transparent background) and the label anchors.

    python3 render.py --workers 2 --worker 0        # every 2nd frame starting at 1
    python3 render.py --times 12,64,130            # test stills (seconds), into frames/test
    python3 render.py --anchors-only                # anchors for every frame, no images

For each frame it also writes the screen position of every label anchor (A_* empties)
to frames/anchors/NNNNN.json, which overlay.py reads to draw leader lines.
Frames that already exist are skipped, so an interrupted render can be resumed.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

from rk.timeline import FPS, DURATION, F  # noqa: E402

RAW = os.path.join(HERE, 'frames', 'raw')
ANC = os.path.join(HERE, 'frames', 'anchors')


def anchors(sc):
    cam = sc.camera
    W, H = sc.render.resolution_x, sc.render.resolution_y
    out = {'cam': cam.name, 'ortho': cam.data.type == 'ORTHO',
           'ortho_scale': cam.data.ortho_scale, 'lens': cam.data.lens, 'pts': {}}
    for o in bpy.data.objects:
        if o.name.startswith('A_'):
            co = world_to_camera_view(sc, cam, o.matrix_world.translation)
            out['pts'][o.name[2:]] = [round(co.x * W, 2), round((1 - co.y) * H, 2), round(co.z, 3)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--blend', default=os.path.join(HERE, 'rocket_explainer.blend'))
    ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--worker', type=int, default=0)
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--end', type=float, default=DURATION)
    ap.add_argument('--times', default='')
    ap.add_argument('--anchors-only', action='store_true')
    ap.add_argument('--scale', type=int, default=100)
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

    bpy.ops.wm.open_mainfile(filepath=a.blend)
    sc = bpy.context.scene
    sc.render.resolution_percentage = a.scale
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(ANC, exist_ok=True)

    if a.times:
        tdir = os.path.join(HERE, 'frames', 'test')
        os.makedirs(tdir, exist_ok=True)
        for tt in a.times.split(','):
            f = F(float(tt))
            sc.frame_set(f)
            sc.render.filepath = os.path.join(tdir, f'{f:05d}.png')
            bpy.ops.render.render(write_still=True)
            with open(os.path.join(ANC, f'{f:05d}.json'), 'w') as fh:
                json.dump(anchors(sc), fh)
        return

    f0, f1 = F(a.start), min(F(a.end) - 1, sc.frame_end)
    frames = [f for f in range(f0, f1 + 1) if (f - 1) % a.workers == a.worker]
    t_start = time.time()
    done = 0
    for f in frames:
        png = os.path.join(RAW, f'{f:05d}.png')
        js = os.path.join(ANC, f'{f:05d}.json')
        need_png = not a.anchors_only and not os.path.exists(png)
        if not need_png and os.path.exists(js):
            continue
        sc.frame_set(f)
        with open(js, 'w') as fh:
            json.dump(anchors(sc), fh)
        if need_png:
            sc.render.filepath = png + '.tmp.png'
            bpy.ops.render.render(write_still=True)
            os.replace(png + '.tmp.png', png)
        done += 1
        if done % 25 == 0:
            el = time.time() - t_start
            print(f'[worker {a.worker}] frame {f} ({done}/{len(frames)}) {el / done:.2f} s/frame', flush=True)
    print(f'[worker {a.worker}] finished {done} frames in {time.time() - t_start:.0f} s', flush=True)


if __name__ == '__main__':
    main()
