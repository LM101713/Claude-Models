"""Build every part once. python -m sidestep.build <work_dir> [release_dir]

work_dir     STL in the installed position, used by the checks and the renders
release_dir  STEP in the installed position and STL turned to its print orientation
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cadquery as cq

from . import parts
from .params import SLOPE

TILT = math.degrees(math.atan(SLOPE))


def oriented(name, s):
    if name in ("spine", "hood"):                    # outer face on the bed
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    elif name == "canister":                         # upright
        s = s.rotate((0, 0, 0), (1, 0, 0), 90)
    elif name == "cap":                              # sloped top face on the bed
        s = s.rotate((0, 0, 0), (0, 0, 1), TILT).rotate((0, 0, 0), (1, 0, 0), -90)
    else:                                            # keys on their side
        s = s.rotate((0, 0, 0), (0, 1, 0), 90)
    b = s.val().BoundingBox()
    return s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def one(a):
    name, work, rel = a
    s = parts.ALL[name]()
    v = s.val()
    assert s.solids().size() == 1 and v.isValid(), name
    cq.exporters.export(s, f"{work}/{name}.stl", tolerance=0.03, angularTolerance=0.08)
    size = ""
    if rel:
        cq.exporters.export(s, f"{rel}/{name}.step")
        o = oriented(name, s)
        b = o.val().BoundingBox()
        size = f"bed {b.xlen:.1f} x {b.ylen:.1f}, height {b.zlen:.1f} mm"
        cq.exporters.export(o, f"{rel}/{name}.stl", tolerance=0.03, angularTolerance=0.08)
    return f"{name:9s} 1 solid, {v.Volume() / 1000:6.1f} cm3  {size}"


def main(work, rel=None):
    for d in (work, rel):
        if d:
            os.makedirs(d, exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, [(n, work, rel) for n in parts.ALL]):
            print(r)


if __name__ == "__main__":
    main(*sys.argv[1:3])
