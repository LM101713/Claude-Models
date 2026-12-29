"""Registers the engine #1 parts that v2 keeps as they are (end plates, rails, 608 bearings).

    python3.13 v2/tools/reused.py

Needs the pipeline's meshes (skin/core). Engine #1's files are only read. Banks and heads: the 50 have their own
versions, v2/skin/top2.py.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402

CORE = "skin/core/"


def main():
    # print settings as in docs/BOM.md
    P = [dict(name=n, file=f"{CORE}{n}.stl", kind="static", partno="04", title="end plate", qty=1, print="stl/04_end_plate.stl", group="block",
              material="ASA", layer=0.28, walls=4, infill=15, brim=0, supports="none", note="outer face (3 magnet holes) on the bed, bearing seat up; both ends the same part")
         for n in ("end_plate_front", "end_plate_rear")]
    P += [dict(name=n, file=f"{CORE}{n}.stl", kind="static", partno="H", title="608 bearing", qty=1, print=None, group="steel")
          for n in ("bearing608_front", "bearing608_rear")]
    P += [dict(name=f"rail_{c}", file=f"{CORE}rail_{c}.stl", kind="static", partno="M03", title="3 x 60 rail", qty=1, print=None, group="steel") for c in range(1, 9)]
    with open(os.path.join(S.REG, "reused.json"), "w") as f:
        json.dump(dict(parts=P), f, indent=1)
    print(len(P), "parts reused from engine #1")


if __name__ == "__main__":
    main()
