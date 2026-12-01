"""J3 heat-insert guide: a handle with a guide tower at each end.

Set a tower over the insert hole, drop the insert into the tower's bore (it stands on the hole
mouth, held upright by the bore), then push it down with the iron through the bore. The bore
keeps the insert vertical; the iron only supplies heat. Two bores because printed holes come out
a little small: "A" 4.85 mm (snug on the 4.6 mm insert), "B" 5.05 mm (use if A is too tight).
A relief under each tower leaves room for the plastic ring that rises around the insert.

    python3.13 tools/jigs/insert_guide.py  -> stl/J3_insert_guide.stl (+ PRINT_THIS_FIRST copy)
Print PETG (it is touched by the hot tip), bottom face down, 0.20 mm, 4 walls, no supports.
"""
import os
import shutil

import cadquery as cq

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOWER_D, TOWER_H = 16.0, 12.0
BAR_L, BAR_W, BAR_T = 70.0, 14.0, 6.0
RELIEF_D, RELIEF_H = 7.5, 0.8
BORES = (("A", 4.85), ("B", 5.05))


def guide():
    x0 = BAR_L / 2
    g = cq.Workplane("XY").box(BAR_L, BAR_W, BAR_T, centered=(True, True, False))
    for (lab, d), sx in zip(BORES, (-1, 1)):
        cx = sx * x0
        g = g.union(cq.Workplane("XY").center(cx, 0).circle(TOWER_D / 2).extrude(TOWER_H))
        g = g.cut(cq.Workplane("XY").center(cx, 0).circle(d / 2).extrude(TOWER_H))
        g = g.cut(cq.Workplane("XY").center(cx, 0).circle(RELIEF_D / 2).extrude(RELIEF_H))
        g = g.cut(cq.Workplane("XY").workplane(offset=BAR_T - 0.6).center(sx * (x0 - 14.0), 0)
                  .text(lab, 6.0, 0.6, kind="bold"))
    return g.cut(cq.Workplane("XY").workplane(offset=BAR_T - 0.6).text("INSERT", 4.0, 0.6, kind="bold"))


def main():
    g = guide()
    out = os.path.join(ROOT, "stl", "J3_insert_guide.stl")
    cq.exporters.export(g, out, tolerance=0.02, angularTolerance=0.1)
    shutil.copy(out, os.path.join(ROOT, "PRINT_THIS_FIRST", "NEXT_J3_insert_guide_PETG.stl"))
    bb = g.val().BoundingBox()
    print(f"J3: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, valid {g.val().isValid()}, solids {len(g.val().Solids())}")


if __name__ == "__main__":
    main()
