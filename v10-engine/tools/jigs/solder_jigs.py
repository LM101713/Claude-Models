"""Soldering helpers for the controller board (printed, PLA or PETG):

  J1 flip frame : the 90 x 70 board screws onto 4 pillars (its own M3 corner holes, M3 x 8 screws).
                  Ring side down: parts go in from the top, their legs have 20 mm below the board.
                  Flipped onto the 4 tall corner posts: the solder side faces up, steady, hands free;
                  the parts hang into the 36 mm space under it (hold them in with tape).
  J2 leg bender : lay the part's body across the step, press both legs down over the edges; the legs
                  end up at the board's hole spacing (10.16 mm resistors / small diodes, 15.24 mm D1).

    python3.13 tools/jigs/solder_jigs.py   -> stl/J1_flip_frame.stl, stl/J2_leg_bender.stl, plate C3
"""
import os
import sys

import cadquery as cq

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fits  # noqa: E402

STL = os.path.join(ROOT, "stl")

# board (pcb/footprints.json: 90 x 70, holes 2.5 mm in from each corner, 3.2 mm)
BW, BH, HOLE_IN = 90.0, 70.0, 2.5
PILLAR_H = 20.0          # board height above the table, ring side down (room for untrimmed legs)
POST_H = 56.0            # corner posts: flipped, the parts hang into POST_H - PILLAR_H - 1.6
RING_W, RING_T = 8.0, 4.0
GAP = 1.5                # board edge to ring


def flip_frame():
    ox, oy = BW / 2 + GAP + RING_W, BH / 2 + GAP + RING_W
    ix, iy = BW / 2 + GAP, BH / 2 + GAP
    ring = (cq.Workplane("XY").rect(2 * ox, 2 * oy).extrude(RING_T)
            .cut(cq.Workplane("XY").rect(2 * ix, 2 * iy).extrude(RING_T)))
    f = ring
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx, hy = sx * (BW / 2 - HOLE_IN), sy * (BH / 2 - HOLE_IN)
            # pillar under the board hole + an arm to the ring corner
            pil = cq.Workplane("XY").center(hx, hy).circle(4.0).extrude(PILLAR_H)
            arm = (cq.Workplane("XY").polyline([(hx - sx * 2.5, hy), (sx * ox, hy), (sx * ox, sy * oy), (hx, sy * oy),
                                                 (hx, hy - sy * 2.5)]).close().extrude(PILLAR_H))
            post = cq.Workplane("XY").center(sx * (ox - 4.0), sy * (oy - 4.0)).rect(8.0, 8.0).extrude(POST_H)
            f = f.union(pil).union(arm).union(post)
            # self-tapping pilot for an M3 x 8 through the board hole
            f = f.cut(cq.Workplane("XY").workplane(offset=PILLAR_H - 9.0).center(hx, hy).circle(fits.M3_SELFTAP / 2).extrude(10.0))
    lab = cq.Workplane("XY").workplane(offset=RING_T - 0.6).center(0, -(oy - RING_W / 2)).text(
        "SOLDER FLIP FRAME  -  posts up = put parts in", 3.2, 0.7, kind="bold")
    return f.cut(lab)


def leg_bender():
    # steps: (inner width, label). Leg pitch = width + lead diameter.
    steps = [(10.16 - 0.6, "R 10.16"), (10.16 - 0.8, "D 10.16"), (15.24 - 1.3, "D1 15.24")]
    L, H = 22.0, 14.0
    out = None
    x = 0.0
    for w, label in steps:
        blk = cq.Workplane("XY").box(L, w, H, centered=(False, True, False)).translate((x, 0, 0))
        # base wider than the step, so the bent legs have a floor
        base = cq.Workplane("XY").box(L, w + 12.0, 3.0, centered=(False, True, False)).translate((x, 0, 0))
        part = blk.union(base)
        part = part.cut(cq.Workplane("XY").workplane(offset=H - 0.6).center(x + L / 2, 0)
                        .text(label, 2.6, 0.7, kind="bold"))
        out = part if out is None else out.union(part)
        x += L + 2.0
    # one continuous base under all three steps (the bent legs land on it)
    base = cq.Workplane("XY").box(x - 2.0, (15.24 - 1.3) + 12.0, 3.0, centered=(False, True, False))
    return out.union(base)


def main():
    os.makedirs(STL, exist_ok=True)
    for name, shp in (("J1_flip_frame", flip_frame()), ("J2_leg_bender", leg_bender())):
        cq.exporters.export(shp, os.path.join(STL, name + ".stl"), tolerance=0.02, angularTolerance=0.1)
        bb = shp.val().BoundingBox()
        print(f"{name}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, valid {shp.val().isValid()}, solids {len(shp.val().Solids())}")


if __name__ == "__main__":
    main()
