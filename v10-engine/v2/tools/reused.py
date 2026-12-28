"""Registers the engine #1 parts that v2 keeps (banks closed, heads, end plates, rails, bearings, covers ...).

    python3.13 v2/tools/reused.py

Needs the pipeline's meshes (skin/assembly, skin/core). Builds the closed bank (no windows, D112) in the
engine frame from the same Blender code as tools/closed_banks.py. Engine #1's files are only read.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import pose  # noqa: E402
import spec as S  # noqa: E402

SKIN, CORE = "skin/assembly/", "skin/core/"


def closed_banks():
    from skin import bpyutil as U, params
    from skin.parts import block
    params.data()["config"]["WINDOWS"] = False
    U.reset_scene()
    b = block.cylinder_bank()
    ok, msg = U.finalize(b)
    assert ok, msg
    tmp = os.path.join(S.ASM, "_bank.stl")
    U.export_stl(b, tmp, do_finalize=True)
    m = trimesh.load(tmp)
    for k in "AB":
        w = m.copy()
        w.apply_transform(pose.bank(k))
        w.export(os.path.join(S.ASM, f"bank_{k}_closed.stl"))
        ref = trimesh.load(os.path.join(S.ROOT, SKIN, f"bank_{k}.stl"))
        assert np.allclose(ref.bounds, w.bounds, atol=0.06), k
    os.remove(tmp)


def main():
    closed_banks()
    P = [dict(name=f"bank_{k}", file=f"bank_{k}_closed.stl", kind="static", partno="03", title="cylinder bank (closed)",
              print="stl/production50/03_cylinder_bank_CLOSED.stl", qty=1, group="block") for k in "AB"]
    P += [dict(name=f"head_{k}", file=f"{SKIN}head_{k}.stl", kind="static", partno="30" if k == "A" else "30B", title=f"cylinder head {k}", qty=1,
               print=f"skin/30{'B' if k == 'B' else ''}_cylinder_head_{k}.stl", group="block") for k in "AB"]
    P += [dict(name=n, file=f"{CORE}{n}.stl", kind="static", partno="04", title="end plate", qty=1, print="stl/04_end_plate.stl", group="block")
          for n in ("end_plate_front", "end_plate_rear")]
    P += [dict(name=n, file=f"{CORE}{n}.stl", kind="static", partno="H", title="608 bearing", qty=1, print=None, group="steel")
          for n in ("bearing608_front", "bearing608_rear")]
    P += [dict(name=f"rail_{c}", file=f"{CORE}rail_{c}.stl", kind="static", partno="M03", title="3 x 60 rail", qty=1, print=None, group="steel") for c in range(1, 9)]
    with open(os.path.join(S.REG, "reused.json"), "w") as f:
        json.dump(dict(parts=P), f, indent=1)
    print(len(P), "parts reused from engine #1")


if __name__ == "__main__":
    main()
