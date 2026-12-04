"""Workbench helpers, v2 (2026-12-01): quick prints, no screws.

  J1 board holder (print 2): two identical end stands. Each has an upright wall along a short edge
     of the 90 x 70 board and two posts with pegs that drop into the board's own M3 corner holes.
     The board just lifts off, flips over and drops back on: either side up, held 30 mm above the
     table (room for parts or untrimmed legs hanging underneath). Nothing touches the board except
     the 7 mm post tops at the corners (nearest pad 7.9 mm from a hole centre).
  J3 insert guide (print 2: A and B): a short tower that holds a heat-set insert upright on its hole
     while the iron pushes it in. A window shows the insert going down: stop when its top reaches
     the bottom edge of the window (0.8 mm proud), then the flat steel block. A = 4.85 mm bore
     (snug on the 4.6 mm insert), B = 5.05 mm (if A is too tight). 12 mm across: fits most spots.

    python3.13 tools/jigs/solder_jigs.py
      -> stl/J1_board_holder.stl, stl/J3_insert_guide_A.stl, stl/J3_insert_guide_B.stl,
         PRINT_THIS_FIRST/NEXT_C3_bench_helpers_LAYER_0.20mm.3mf (2 x J1 + A + B)
"""
import os
import sys

import cadquery as cq
import trimesh

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools"))
from det3mf import write_3mf  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STL = os.path.join(ROOT, "stl")
OUT_3MF = os.path.join(ROOT, "PRINT_THIS_FIRST", "NEXT_C3_bench_helpers_LAYER_0.20mm.3mf")

# board (pcb/footprints.json): 90 x 70, M3 holes (3.2 mm) 2.5 mm in from each corner
BH, HOLE_IN, HOLE_D = 70.0, 2.5, 3.2
H = 30.0                  # board underside above the table
WALL_T, WALL_GAP = 3.0, 0.5
FOOT_W, FOOT_T = 18.0, 2.5
POST_D = 7.0
PEG_D, PEG_H = 2.8, 3.0

# insert guide
G_D, G_H = 12.0, 7.0      # tower: the 5.7 mm insert stands fully inside it
RELIEF_D, RELIEF_H = 7.5, 0.8
WIN_W = 2.4               # window: narrower than the insert, so it can't escape
TAB_L, TAB_W, TAB_T = 22.0, 9.0, 3.0


def board_holder():
    """Local frame: board edge on x = 0 (board towards +x), holes at x = 2.5, y = 2.5 / 67.5."""
    L = BH + 5.0
    y0 = -2.5
    wall = cq.Workplane("XY").box(WALL_T, L, H, centered=False).translate((-WALL_GAP - WALL_T, y0, 0))
    foot = cq.Workplane("XY").box(FOOT_W, L, FOOT_T, centered=False).translate((-WALL_GAP - FOOT_W, y0, 0))
    h = wall.union(foot)
    for hy in (HOLE_IN, BH - HOLE_IN):
        arm = cq.Workplane("XY").box(HOLE_IN + WALL_GAP + WALL_T, POST_D, H, centered=(False, True, False)) \
            .translate((-WALL_GAP - WALL_T, hy, 0))
        post = cq.Workplane("XY").center(HOLE_IN, hy).circle(POST_D / 2).extrude(H)
        peg = (cq.Workplane("XY").workplane(offset=H).center(HOLE_IN, hy).circle(PEG_D / 2).extrude(PEG_H)
               .faces(">Z").edges().chamfer(0.6))
        h = h.union(arm).union(post).union(peg)
    lab = (cq.Workplane("XY").workplane(offset=FOOT_T - 0.5).center(-WALL_GAP - FOOT_W / 2 - 1.0, BH / 2)
           .transformed(rotate=(0, 0, 90)).text("BOARD HOLDER  x2", 4.0, 0.5, kind="bold"))
    return h.cut(lab)


def insert_guide(bore, label):
    """Printed upside down: the tab is on the bed. In use the tab is at the top, 4 mm above the part."""
    g = cq.Workplane("XY").circle(G_D / 2).extrude(G_H)
    g = g.union(cq.Workplane("XY").box(TAB_L, TAB_W, TAB_T, centered=(False, True, False)))
    g = g.cut(cq.Workplane("XY").circle(bore / 2).extrude(G_H))
    # relief for the plastic ring (at the part, i.e. the top while printing)
    g = g.cut(cq.Workplane("XY").workplane(offset=G_H - RELIEF_H).circle(RELIEF_D / 2).extrude(RELIEF_H))
    # window on the side away from the tab, from the relief up to 1 mm below the tab side
    g = g.cut(cq.Workplane("XY").workplane(offset=1.0).center(-G_D / 2, 0)
              .rect(G_D, WIN_W).extrude(G_H - 1.0 - RELIEF_H))
    g = g.cut(cq.Workplane("XY").workplane(offset=TAB_T - 0.5).center(TAB_L - 6.0, 0)
              .text(label, 6.0, 0.5, kind="bold"))
    return g


def main():
    os.makedirs(STL, exist_ok=True)
    parts = {"J1_board_holder": board_holder(),
             "J3_insert_guide_A": insert_guide(4.85, "A"),
             "J3_insert_guide_B": insert_guide(5.05, "B")}
    meshes = {}
    for name, shp in parts.items():
        p = os.path.join(STL, name + ".stl")
        cq.exporters.export(shp, p, tolerance=0.02, angularTolerance=0.1)
        bb = shp.val().BoundingBox()
        print(f"{name}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, valid {shp.val().isValid()}, "
              f"solids {len(shp.val().Solids())}")
        m = trimesh.load(p, force="mesh")
        m.apply_translation(-m.bounds[0])
        meshes[name] = m
    # plate: two holders side by side, the two guides in front
    scene = trimesh.Scene()
    x = 10.0
    for k in range(2):
        m = meshes["J1_board_holder"].copy()
        m.apply_translation((x, 10.0, 0))
        scene.add_geometry(m, node_name=f"J1_board_holder_{k + 1}")
        x += m.bounds[1][0] - m.bounds[0][0] + 10.0
    for name in ("J3_insert_guide_A", "J3_insert_guide_B"):
        m = meshes[name].copy()
        m.apply_translation((x, 10.0, 0))
        scene.add_geometry(m, node_name=name)
        x += m.bounds[1][0] - m.bounds[0][0] + 8.0
    write_3mf(scene, OUT_3MF)
    print("plate width", round(x, 1), "->", OUT_3MF)


if __name__ == "__main__":
    main()
