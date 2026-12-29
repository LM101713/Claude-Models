"""Crank bed: puts a v2 crank together straight, and shows with a pointer whether it runs true.

    python3.13 v2/jigs/crank_jig.py          # parts, registry (parts/reg/crank_jig.json)

What makes a built-up crank crooked, worst first (worked out with random errors at every joint):
  1. a pin seat that is not square: 0.01 mm across a 7.5 mm seat is a kink you see 100 mm further on;
  2. a web that is twisted a little about its pin: half a degree moves the middle of the next web 0.1 mm;
  3. pressing in line with the crank: the pins sit 13 mm beside that line, so every joint gets bent.
So nothing is pressed (each pin's own screw pulls it in, exactly along the pin), and while a screw pulls, the bed
holds the middle of every piece on one line. The crush ribs then set in that position.

The parts:
  CJ1 bed    one long straight corner: a floor and a back wall.
  CJ2..CJ4   "shoes": L-blocks that clip onto the round parts of the crank and slide along in the corner with them.
             34 = the round middle of 06 / 07 / 08, 10 = the shoulder of a main shaft, 608 = a bearing on a shaft.
             A shoe has no wrong way round. ALL shoes are printed together: their errors are then the same and cancel.
             The thin arm only keeps the shoe on (and its round part in the corner). Broken off, the shoe still works.
  CJ5 gauge  one printed piece with a thin bending strip as its hinge (no play). The pointer moves 10 times as
             far as the crank wobbles: 1 tooth = 0.2 mm.

How to use it (stand so that the front of the crank is on your left; press with the left hand, turn screws with the
right; writing on every crank piece faces right = the back):
  A. On the table: a thin skin of plastic closes the screw hole of 05F, 06, 07 and 08 on purpose. Push an M3 x 10 through
     it from the side without writing, and shake the small disc out. Slide bearing, spacer, bearing onto each pin, up to
     its collar. Push the pins into 05F, 06, 07 and 08 on the side with the writing (they stop after 4.6 mm), and pull
     them in from the other side: M3 x 10 with its spring washer, until it stops hard (about 0.3 N m, two fingers on the
     key). The washer is flat then, but you cannot see it: the caliper in step G tells if the pin is home.
     Bolt the shafts to 05F and 05R: 3 screws M3 x 8 with nylon patch each, no washers.
  B. Lay 05F in the bed: shoe 10 under its shoulder, a spare 608 with shoe 608 on the end of the shaft.
  C. Slip 06 onto pin 1 by hand until it stops, put shoe 34 under it. Turn the crank so pin 1 is on top. Press the crank
     into the corner with the left hand, turn the screw (M3 x 10, spring washer) until it stops hard, about 0.3 N m.
     Wait 20 seconds, once more.
  D. Check it right away: take the new shoe off, push the gauge against the posts with its nose on the round part, turn
     the crank once. More than 2 teeth (on part 07: more than 1): loosen that screw 3 turns (its spring washer has to let go), press harder,
     tighten again.
  E. The same with 07, with 08, and with 05R (shoe 10 under the rear shoulder).
  F. Last test: only the two 608s in their shoes, against the shoulders of both shafts. The round middle of 07: 1 tooth or
     less (it runs in the centre catch, 0.4 mm away all round). The other round parts: 2 teeth is fine.
  G. Caliper: 13.0 to 13.1 mm between the webs at every pin, on both sides of it (more: that pin is not home), and
     218.3 +-0.3 mm from shoulder to shoulder of the two shafts.
To open a joint again: take its screw out and the washer off it, screw it back in until it touches, then 7 turns out, and
push on its head with a 5 mm rod: that moves the pin 3.5 mm, past its ribs. Never pull two webs apart by hand.
Bed tuning (once): if the first cranks all wobble with the high side in the same place, the 34 shoes sit too low or too
far back (your printer makes the round parts a bit thinner than 34). One strip of tape on both pads lifts by 0.05 mm.

Frame: the crank's axis is X (front of the engine +X), floor at z = -26, back wall at y = -26.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cad"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402

import cadquery as cq  # noqa: E402
from common import C, box, safe_clean  # noqa: E402
from crank2 import on_bed, report, save  # noqa: E402

# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------
H = 26.0                           # axis to floor and to back wall: the webs sweep 24, so they turn 2 mm clear
BED_X = (-121.0, 156.0)
FLOOR_T, WALL_T, WALL_TOP = 5.0, 5.0, 12.0
GROOVE = 2.0                       # groove in the corner: the shoes never ride on a rounded corner
RIB_D, RIB_T, RIB_N = 14.0, 5.0, 7   # triangles behind the wall
LIP_T, LIP_H = 4.0, 6.0            # front lip: stiffens the floor
# the gauge leans against these posts, at the height of its nose; one stands on either side of the nose at all 3 round
# parts. Against the lip alone the nose would tip it over (it pushes with 0.7 N, 26 mm up; the gauge weighs 23 g)
POST_X, POST_W, POST_TOP = (-62.0, -12.0, 38.0, 88.0, 138.0), 9.0, 2.0

# shoes: (radius it carries, thickness). 10: the rear shaft's shoulder is only 8.05 mm long behind the heads of the flange screws,
# and a shoe 608 may stand right beside it
SHOE = {"34": (C.JOURNAL_R, 8.0), "10": (C.SHAFT_SHOULDER_D / 2, 6.5), "608": (C.BEARING_608["od"] / 2, 8.0)}
SHOE_QTY = {"34": 3, "10": 2, "608": 2}
SHOE_END = 10.0                    # the arms reach this far past the middle
FOOT, FOOT_IN = 7.0, 0.6           # it stands on two feet per side, hollow in between
SHOE_EDGE = 0.5                    # both rims chamfered: the squashed first layer never touches the bed
CLIP = {"34": 2.4, "10": 1.2, "608": 2.0}      # thickness of the spring arm
CLIP_ROOM, CLIP_PUSH, CLIP_END = 1.0, 0.8, 30.0   # arm clear of the round part by 1.0; its bump pushes 0.8 in; it ends 30 deg past the top

# gauge: seen from above in use. It prints upside down, so the plate with the lever lies on the printer's bed
RATIO_IN, RATIO_OUT = 10.0, 100.0  # hinge to nose, hinge to tip
PLATE_Z = (-3.0, 3.0)              # the lever's plane is at the height of the crank's axis
PRELOAD = 0.6                      # the crank pushes the nose this far: 6 mm at the tip, the pointer then stands mid-scale
LEVER_Y, LEVER_W, TIP_W = 34.0, 5.0, 1.6       # where the lever's middle runs when it is mid-scale
LEAF_T, LEAF_L = 0.9, 6.0          # the bending strip: 2 lines thick
NOSE_W = 3.0
RAIL_Y = (45.0, 52.0)
GAUGE_X = (-9.0, 111.0)
BAR_X0 = 102.2                     # the scale's teeth start here, 1 mm in front of the pointer's tip
TOOTH, TOOTH_D = 1.0, 2.5          # teeth 1 wide, 1 apart: pitch 2.0 = 0.2 mm of wobble
LIP_Y = RAIL_Y[1] + 0.3


def prism(pts, x0, x1):
    """(y, z) outline along X."""
    return cq.Workplane("YZ").workplane(offset=x0).polyline(pts).close().extrude(x1 - x0).val()


def slab(pts, z0, z1):
    """(x, y) outline along Z."""
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(z1 - z0).val()


# ---------------------------------------------------------------------------
# CJ1 bed
# ---------------------------------------------------------------------------
def bed():
    x0, x1 = BED_X
    f = -H
    b = box(x0, x1, -H - WALL_T, LIP_Y + LIP_T, f - FLOOR_T, f)
    b = b.fuse(box(x0, x1, -H - WALL_T, -H, f - FLOOR_T, WALL_TOP))
    b = b.fuse(box(x0, x1, LIP_Y, LIP_Y + LIP_T, f - FLOOR_T, f + LIP_H))
    y = LIP_Y + LIP_T
    for x in POST_X:
        b = b.fuse(prism([(LIP_Y, f - FLOOR_T), (y + 7.0, f - FLOOR_T), (y, POST_TOP), (LIP_Y, POST_TOP)], x - POST_W / 2, x + POST_W / 2))
    tri = [(-H - WALL_T + 0.1, f - FLOOR_T), (-H - WALL_T - RIB_D, f - FLOOR_T), (-H - WALL_T + 0.1, WALL_TOP - 4)]
    for i in range(RIB_N):
        x = x0 + (x1 - x0 - RIB_T) * i / (RIB_N - 1)
        b = b.fuse(prism(tri, x, x + RIB_T))
    b = b.cut(box(x0 - 1, x1 + 1, -H - GROOVE / 2, -H + GROOVE / 2, f - GROOVE / 2, f + GROOVE / 2))
    # what goes where, readable from the front (the front of the crank is on the reader's left)
    stations = [("05F", 74.0), ("06", 50.0), ("07", 0.0), ("08", -50.0), ("05R", -87.5)]
    for t, x in stations + [("FRONT", 113.0), ("BACK", -110.5)]:
        size = 9.0 if (t, x) in stations else 5.5
        p = cq.Plane(origin=(x, 39.0, f - 0.6), xDir=(-1, 0, 0), normal=(0, 0, 1))
        b = b.cut(cq.Workplane(p).text(t, size, 1.0, halign="center", valign="center", kind="bold").val())
    return safe_clean(b)


# ---------------------------------------------------------------------------
# CJ2 .. CJ4 shoes
# ---------------------------------------------------------------------------
def _clip(kind):
    """Spring arm from the back block over the top. In the (y, z) plane, angles from +Z towards +Y."""
    r, t = SHOE[kind]
    a, ro = r + CLIP_ROOM, r + CLIP_ROOM + CLIP[kind]

    def at(rad, deg):
        return rad * math.sin(math.radians(deg)), rad * math.cos(math.radians(deg))
    angles = [-80 + i * (CLIP_END + 80) / 40 for i in range(41)]
    arm = prism([at(ro, q) for q in angles] + [at(a, q) for q in angles[::-1]], -t / 2, t / 2)
    # bump, and a tongue that leads the round part in from the front
    b = 1.2
    arm = arm.fuse(cq.Workplane("YZ").workplane(offset=-t / 2).center(*at(r - CLIP_PUSH + b, CLIP_END)).circle(b).extrude(t).val())
    tip = [at(a, CLIP_END - 4), at(ro, CLIP_END - 4), (at(ro, CLIP_END)[0] + 4.0, at(ro, CLIP_END)[1] + 1.5), (at(a, CLIP_END)[0] + 4.0, at(ro, CLIP_END)[1] - 0.3)]
    return arm.fuse(prism(tip, -t / 2, t / 2))


def shoe(kind):
    """L-block, the same from below and from the back. A round part of radius r touches the two inner faces."""
    r, t = SHOE[kind]
    e, h, c = SHOE_END, H, 3.0
    pts = [(-h + c, -h), (e, -h), (e, -r), (-r, -r), (-r, e), (-h, e), (-h, -h + c)]
    s = cq.Workplane().add(prism(pts, -t / 2, t / 2)).faces("<X or >X").chamfer(SHOE_EDGE).val()
    y0, y1 = -h + c + FOOT, e - FOOT
    s = s.cut(prism([(y0, -h - 1), (y1, -h - 1), (y1, -h), (y1 - FOOT_IN, -h + FOOT_IN), (y0 + FOOT_IN, -h + FOOT_IN), (y0, -h)], -t, t))
    s = s.cut(prism([(-h - 1, y0), (-h - 1, y1), (-h, y1), (-h + FOOT_IN, y1 - FOOT_IN), (-h + FOOT_IN, y0 + FOOT_IN), (-h, y0)], -t, t))
    s = s.fuse(_clip(kind))
    m = -(h + r) / 2
    p = cq.Plane(origin=(-t / 2 + 0.5, (-h + e) / 2 if kind == "34" else m + 1, m), xDir=(0, -1, 0), normal=(-1, 0, 0))
    return safe_clean(s.cut(cq.Workplane(p).text(kind, 6.0 if kind == "34" else 7.0, 1.0, halign="center", valign="center", kind="bold").val()))


# ---------------------------------------------------------------------------
# CJ5 wobble gauge
# ---------------------------------------------------------------------------
def _turn(shape, deg):
    return shape.rotate((0, LEVER_Y + LEVER_W / 2 + LEAF_L / 2, 0), (0, LEVER_Y + LEVER_W / 2 + LEAF_L / 2, 1), deg)


def lever(used=True):
    """The moving part. used=True: mid-scale, as it stands when the nose touches a crank that runs true."""
    z0, z1 = PLATE_Z
    y, w = LEVER_Y, LEVER_W / 2
    bar = slab([(-3.0, y - w), (20.0, y - w), (RATIO_OUT, y - TIP_W / 2), (RATIO_OUT + 1.2, y), (RATIO_OUT, y + TIP_W / 2), (20.0, y + w), (-3.0, y + w)], z0, z1)
    n, yn = RATIO_IN, C.JOURNAL_R
    nose = slab([(n - NOSE_W / 2, y), (n - NOSE_W / 2, yn + 1.0), (n - 0.5, yn), (n + 0.5, yn), (n + NOSE_W / 2, yn + 1.0), (n + NOSE_W / 2 + 2.5, y)], z0, z1)
    s = bar.fuse(nose)
    return s if used else _turn(s, math.degrees(-PRELOAD / RATIO_IN))


def gauge(used=False):
    """In use position. used=False = as printed: the pointer points 6 mm inwards until the nose touches the crank."""
    z0, z1 = PLATE_Z
    x0, x1 = GAUGE_X
    r0, r1 = RAIL_Y
    y_leaf = LEVER_Y + LEVER_W / 2
    plate = box(x0, x1, r0, r1, z0, z1)                                   # rail along the front
    plate = plate.fuse(box(x0, 4.0, y_leaf + LEAF_L, r1, z0, z1))         # block that holds the bending strip
    bar = box(BAR_X0, x1, S.C.WEB_CW_R + 2.5, r1, z0, z1)                 # scale
    for i in range(-3, 5):
        y = LEVER_Y + 2 * TOOTH * i
        bar = bar.cut(box(BAR_X0 - 1, BAR_X0 + TOOTH_D, y - TOOTH / 2, y + TOOTH / 2, z0 - 1, z1 + 1))
    bar = bar.cut(box(BAR_X0 - 1, BAR_X0 + 2 * TOOTH_D, LEVER_Y - TOOTH / 2, LEVER_Y + TOOTH / 2, z0 - 1, z1 + 1))    # long gap = mid-scale
    body = plate.fuse(bar)
    # legs: wall under the rail, feet under both ends (U-shaped from above, so it stands by itself)
    body = body.fuse(box(x0, x1, r1 - 4.0, r1, -H, z0 + 0.1))
    body = body.fuse(box(x1 - 4.0, x1, S.C.WEB_CW_R + 2.5, r1, -H, z0 + 0.1))
    body = body.fuse(box(x0, x0 + 4.0, S.C.WEB_CW_R + 2.5, r1, -H, PLATE_Z[1]))
    for t, x in (("1 tooth", 69.5), ("= 0.2 mm", 19.5)):       # in the gaps between the bed's posts, wherever the gauge stands
        p = cq.Plane(origin=(x, r1 - 0.6, (z0 - H) / 2), xDir=(-1, 0, 0), normal=(0, 1, 0))
        body = body.cut(cq.Workplane(p).text(t, 8.0, 1.0, halign="center", valign="center", kind="bold").val())
    # bending strip: rooted 1 mm in both parts
    leaf = box(-LEAF_T / 2, LEAF_T / 2, y_leaf - 1.0, y_leaf + LEAF_L + 1.0, z0, z1)
    return safe_clean(body.fuse(leaf).fuse(lever(used)))


def print_gauge():
    g = gauge().rotate((0, 0, 0), (1, 0, 0), 180)
    b = g.BoundingBox()
    return g.translate(cq.Vector(-b.center.x, -b.center.y, -b.zmin))


def print_flat(s):
    b = s.BoundingBox()
    return s.translate(cq.Vector(-b.center.x, -b.center.y, -b.zmin))


def main():
    P = dict(material="PLA", supports="none", brim=0, group="jig", kind="spare")
    rows = [("crank_bed", "CJ1", "crank bed: long straight corner", "CJ1_crank_bed", print_flat(bed()), dict(layer=0.20, walls=4, infill=20, qty=1, note="no brim; PLA stays straight; let it cool on the bed; lay a steel ruler on floor and wall to check")),
            ("crank_shoe_34", "CJ2", "crank bed shoe 34 (06 / 07 / 08)", "CJ2_crank_shoe_34", on_bed(shoe("34"), -1), dict(material="PETG", layer=0.20, walls=4, infill=30, qty=SHOE_QTY["34"], note="no brim; print ALL 7 shoes on one plate, flat")),
            ("crank_shoe_10", "CJ3", "crank bed shoe 10 (main shaft shoulder)", "CJ3_crank_shoe_10", on_bed(shoe("10"), -1), dict(material="PETG", layer=0.20, walls=4, infill=30, qty=SHOE_QTY["10"], note="no brim; same plate as CJ2")),
            ("crank_shoe_608", "CJ4", "crank bed shoe 608 (bearing on a shaft)", "CJ4_crank_shoe_608", on_bed(shoe("608"), -1), dict(material="PETG", layer=0.20, walls=4, infill=30, qty=SHOE_QTY["608"], note="no brim; same plate as CJ2; needs 2 spare 608 bearings that stay with the jig")),
            ("wobble_gauge", "CJ5", "wobble gauge, 1 tooth = 0.2 mm", "CJ5_wobble_gauge", print_gauge(), dict(layer=0.20, walls=3, infill=20, qty=1, material="PETG", note="no brim; upside down, legs up; PETG because the thin strip bends"))]
    reg = []
    for name, no, title, f, shape, how in rows:
        report(no, shape, save(shape, os.path.join(S.PRINT, f + ".stl")))
        save(shape, os.path.join(S.STEP, f + ".step"))
        reg.append({**dict(name=name, partno=no, title=title, print=f + ".stl", step=f + ".step"), **P, **how})
    with open(os.path.join(S.REG, "crank_jig.json"), "w") as fh:
        json.dump(dict(parts=reg), fh, indent=1)


if __name__ == "__main__":
    main()
