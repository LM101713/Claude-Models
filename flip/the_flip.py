#!/usr/bin/env python3
"""
ODD LAYER FL-05 · THE FLIP
A desk organiser whose two halves rise, pass over the top and settle beside the base, level all
the way. All joints are printed; gravity holds both ends.

Run inside Blender 4.5 or newer (nothing to install):
    blender -b -P the_flip.py -- --blend --render
or with Blender as a Python module (pip install bpy):
    python the_flip.py                  geometry, STL and 3MF
    python the_flip.py --validate       ...and check the exported files (pip install manifold3d)
    python the_flip.py --blend          ...and the animated .blend
    python the_flip.py --render         ...and the product renders (Cycles)
    python the_flip.py --film           ...and the frames of the opening film
"""

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402

from fl import export as X  # noqa: E402
from fl import geom as G  # noqa: E402
from fl import parts as PT  # noqa: E402

FILES = {"Base": "FL05_A_Base.stl", "Shell": "FL05_B_Shell_x2.stl", "Lid": "FL05_C_Lid_x2.stl",
         "Tray_Grid": "FL05_D_Tray_Grid.stl", "Tray_Lanes": "FL05_E_Tray_Lanes.stl", "Arm": "FL05_F_Arm_x8.stl",
         "Arm_Loose": "FL05_F_Arm_Loose_x8_alt.stl", "Arm_Snug": "FL05_F_Arm_Snug_x8_alt.stl",
         "Fit_Coupon": "FL05_T_Fit_Coupon.stl"}

# plates for a 256 x 256 bed, one colour each: (part, x, y, rotation about Z in degrees)
PLATES = {
    "FL05_plate1_shells_lids": [("Shell", -39, 57, 0), ("Shell", 39, 57, 180), ("Lid", -38, -54, 0), ("Lid", 38, -54, 180)],
    "FL05_plate2_base_trays": [("Base", 0, 53, 0), ("Tray_Grid", -32, -50, 0), ("Tray_Lanes", 32, -50, 0)],
    "FL05_plate3_arms": [("Arm", x, y, 0) for x in (-30, 30) for y in (-24, -8, 8, 24)],
    "FL05_fit_test_first": [("Fit_Coupon", 0, 24, 0), ("Arm", 0, 0, 0), ("Arm_Loose", 0, -16, 0), ("Arm_Snug", 0, -32, 0)],
}


def main(argv):
    ap = argparse.ArgumentParser()
    for f in ("validate", "quick", "blend", "render", "film"):
        ap.add_argument("--" + f, action="store_true")
    ap.add_argument("--samples", type=int, default=160)
    ap.add_argument("--shots", default="")
    a = ap.parse_args(argv)
    t0 = time.time()
    from mathutils import Matrix

    bpy.ops.wm.read_factory_settings(use_empty=True)
    G.collection("_work")
    parts = PT.build_all()
    print(f"{len(parts)} parts built ({time.time() - t0:.1f}s)")

    stl = os.path.join(HERE, "models", "stl")
    mf = os.path.join(HERE, "models", "3mf")
    os.makedirs(stl, exist_ok=True)
    os.makedirs(mf, exist_ok=True)
    meta = {}
    for k, ob in parts.items():
        bed = PT.on_bed(ob, k)
        X.write_stl(os.path.join(stl, FILES[k]), *X.arrays(ob, bed))
        meta[k] = dict(file=FILES[k], bed=[list(r) for r in bed])
    with open(os.path.join(HERE, "models", "FL05_parts.json"), "w") as f:
        json.dump(meta, f, indent=1)  # file name and bed placement of every part
    for name, items in PLATES.items():
        X.write_3mf(os.path.join(mf, name + ".3mf"), [
            (f"{p}_{i + 1}", *X.arrays(parts[p], Matrix.Translation((x, y, 0)) @ Matrix.Rotation(r * 3.14159265 / 180, 4, "Z")
                                       @ PT.on_bed(parts[p], p))) for i, (p, x, y, r) in enumerate(items)])
    print(f"exported ({time.time() - t0:.1f}s)")

    if a.validate:
        from fl import report, validate

        res = validate.run(stl, meta, a.quick)
        validate.save(res, os.path.join(HERE, "models", "FL05_validation.json"))
        report.write(res, os.path.join(HERE, "models", "FL05_validation_report.md"))
        n = sum(c["ok"] for c in res["checks"])
        print(f"{n}/{len(res['checks'])} checks pass ({time.time() - t0:.0f}s)")
    if a.blend or a.render or a.film:
        from fl import scene

        scene.build(parts, HERE, a.render, a.film, a.samples, [s for s in a.shots.split(",") if s])
    print(f"done ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else
         ([] if os.path.basename(sys.argv[0]).lower().startswith("blender") else sys.argv[1:]))
