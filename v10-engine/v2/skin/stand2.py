"""46B stand plate: engine #1's plate with an opening the whole floor panel drops through.

    python3.13 v2/skin/stand2.py              # build, export, registry (a few seconds)

Outline, thickness, feet and bracket screws are engine #1's (tools/skin/parts/stand.py), and so is the plinth 48.
The plate sits higher than engine #1's (spec.STAND_Z_TOP: the board leaves through the back, not from below), so v2
has its own shorter brackets 47C / 47D from the same code. New:
  opening   the floor panel with its drawer rails falls straight through it, the engine stays on its brackets
  channel   for the leads from the controls: it now really ends in the opening, under the hole in the pan,
            and has real loops for cable ties (engine #1's tie slots were blind)
  inserts   one hidden in the middle of each foot: with the rubber feet left off, the plate is
            screwed to the walnut base from below
  screws    2 x M3 x 8 from below into the plinth (D129, as engine #1)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import spec as S  # noqa: E402

import pan2 as PN  # noqa: E402  (the floor panel this opening has to pass, helpers)
from skin import bpyutil as U  # noqa: E402
from skin.params import P  # noqa: E402
from skin.parts import stand as S1  # noqa: E402  (engine #1's stand: shared numbers)

C = S.C
P.STAND["z_top"] = S.STAND_Z_TOP       # only in this process: v2's own height
D = S1._d()
ST, PL, ZT, ZB = D["ST"], D["PL"], D["ZT"], D["ZB"]

# ---------------------------------------------------------------------------
# This part's own numbers
# ---------------------------------------------------------------------------
PASS = 2.4                             # floor panel to the opening, each side: it falls through without aiming
OPEN_X = (PN.XR + PN.PANEL_BACK - PASS, PN.D["RX1"] + PASS)
OPEN_HW = PN.D["RY1"] + PASS
OPEN_R, OPEN_EDGE = 6.0, 1.0           # corner radius, broken top edge
CH_W, CH_D = ST["channel_w"], ST["channel_d"]      # wiring channel, engine #1's size
CH_WALL = 5.0                          # plastic between channel and opening: the leads cannot fall out sideways
UP = (10.0, 16.0)                      # hole up into the plinth: longer than engine #1's 10 x 10, a 4-pin plug (12.3 x 5.8) goes through
CH_JOG = 16.0                          # the channel moves outwards over this length behind the front beam
WIRE_EDGE = 2.5
TIE_X = (96.0, 12.0, -62.0)            # cable ties: near the plinth, middle, before the leads go up
TIE_W, TIE_H, TIE_SUNK = 4.4, 2.6, 1.6 # window for a 3.6 mm tie through the wall beside the channel; under the wall it lies in a groove


def _rbox(name, x0, x1, y0, y1, z0, z1, r):
    return U.rrect_prism(name, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r, z0, z1)


def channel_y():
    """Centre line of the channel beside the opening (-Y side, where the plinth is)."""
    return -(OPEN_HW + CH_WALL + CH_W / 2)


def channel_path():
    """Plan view of the leads' way: down out of the plinth, along the opening, to under the hole in the pan."""
    yp, yc = (PL["y"][0] + PL["y"][1]) / 2, channel_y()
    xm = PL["x0"] + PL["depth"] / 2
    x_out = sum(PN.LOOM_X) / 2
    xj = PL["x0"] - 2.0
    return [(xm, yp), (xj, yp), (xj - CH_JOG, yc), (x_out, yc)], (xm, yp), x_out


def _channel(pl):
    pts, (xm, yp), x_out = channel_path()
    w = CH_W / 2
    # straight pieces overlap at round corners
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L, a = math.hypot(xb - xa, yb - ya), math.degrees(math.atan2(yb - ya, xb - xa))
        b = U.box("channel", 0, L, -w, w, ZB - 1, ZB + CH_D)
        U.move(U.rot(b, 'Z', a), xa, ya, 0)
        U.boolean(pl, b)
    for x, y in pts[1:-1]:
        U.boolean(pl, U.cylinder("channel_bend", w, ZB - 1, ZB + CH_D, x, y, segs=48))
    U.boolean(pl, _rbox("channel_up", xm - UP[0] / 2, xm + UP[0] / 2, yp - UP[1] / 2, yp + UP[1] / 2, ZB - 1, ZT + 1, 2.0))    # up into the plinth
    # way out: the wall to the opening is gone under the pan's hole, corners rounded for the wires
    yc = channel_y()
    x0, x1 = PN.LOOM_X
    zc, e = ZB + CH_D + 1.5, WIRE_EDGE
    U.boolean(pl, _rbox("channel_out", x0, x1, yc - w, -OPEN_HW + 10.0, ZB - 1, zc, 4.0))
    # the two corners the leads bend round, on their way out of the plinth and up to the pan
    U.boolean(pl, U.prism("edge_out", [(-OPEN_HW - e, zc - 0.01), (-OPEN_HW + 1, zc - 0.01), (-OPEN_HW + 1, zc + e + 1)], x0 + 1.0, x1 - 1.0))
    xh, zr = xm - UP[0] / 2, ZB + CH_D
    U.boolean(pl, PN.prism_y("edge_up", [(xh - e, zr - 0.01), (xh + 1, zr - 0.01), (xh + 1, zr + e + 1)], yp - w, yp + w))
    for x in TIE_X:                                        # the tie goes round the leads and what is left of the wall
        U.boolean(pl, U.box("tie_window", x - TIE_W / 2, x + TIE_W / 2, yc + w - 1, -OPEN_HW + 1, ZB + CH_D - TIE_H, ZB + CH_D))
        U.boolean(pl, U.box("tie_groove", x - TIE_W / 2, x + TIE_W / 2, yc + w - 1, -OPEN_HW + 1, ZB - 1, ZB + TIE_SUNK))


def stand_plate():
    XC, X0, X1, Y0, Y1 = D["XC"], D["X0"], D["X1"], D["Y0"], D["Y1"]
    pl = _rbox("46B_stand_plate", X0, X1, Y0, Y1, ZB, ZT, 8.0)
    U.bevel_edges(pl, ST["chamfer"], 1, lambda c, d: abs(c.z - ZT) < 0.2 and abs(d.z) < 0.1)
    # the opening, its top edge broken
    cx, cw = (OPEN_X[0] + OPEN_X[1]) / 2, OPEN_X[1] - OPEN_X[0]
    e = OPEN_EDGE
    ring = lambda o, z: U.rrect_ring(cx, 0.0, cw + 2 * o, 2 * (OPEN_HW + o), OPEN_R + o, z)  # noqa: E731
    U.boolean(pl, U.loft("opening", [ring(0, ZB - 1), ring(0, ZT - e), ring(e + 0.5, ZT + 0.5)]))
    # brackets, feet: engine #1's
    for x, s in S1.bracket_positions():
        for dx in (-8.0, 8.0):
            U.boolean(pl, U.cylinder("br_clear", P.hole["M3_CLEAR"] / 2, ZB - 1, ZT + 1, x + dx, s * ST["foot_y"]))
            U.boolean(pl, U.cylinder("br_cbore", P.hole["M3_CBORE"] / 2, ZB - 1, ZB + ST["t"] - P.SCREW_FLOOR, x + dx, s * ST["foot_y"]))
    for x, y in feet():
        r = U.cylinder("foot_ring", ST["feet_d"] / 2 + 0.5, ZB - 1, ZB + 0.4, x, y)
        U.boolean(r, U.cylinder("foot_ring_in", ST["feet_d"] / 2 - 0.3, ZB - 2, ZB + 1, x, y))
        U.boolean(pl, r)
        U.boolean(pl, U.cylinder("foot_ins", P.insert_hole / 2, ZB - 1, ZB + P.INSERT_DEPTH, x, y))
    _channel(pl)
    for x, y in S1.PLINTH_SCREWS:                                     # up into the plinth's two pillars, heads sunk
        U.boolean(pl, U.cylinder("pl_clear", P.hole["M3_CLEAR"] / 2, ZB - 1, ZT + 1, x, y))
        U.boolean(pl, U.cylinder("pl_cbore", P.hole["M3_CBORE"] / 2, ZB - 1, ZB + ST["t"] - P.SCREW_FLOOR, x, y))
    U.shade(pl)
    return pl


def feet():
    """Centres of the 4 rubber feet (and of the inserts for the walnut base)."""
    i = ST["feet_inset"]
    return [(D["XC"] + sx * (ST["l"] / 2 - i), sy * (ST["w"] / 2 - i)) for sx in (-1, 1) for sy in (-1, 1)]


def export():
    U.reset_scene()
    pl = stand_plate()
    PN.label(pl, "46B", (-20.0, D["Y1"], (ZT + ZB) / 2 - 1.0), (0, 1, 0), (-1, 0, 0), 5.0)      # long edge, +Y side, as engine #1
    # printed top face down, as engine #1's: the other way up the seats of its 10 screws are ceilings that start in the air
    PN._out(pl, "stand_plate.stl", "46B_stand_plate.stl", flip=True)
    how = dict(kind="static", material="ASA", layer=0.2, supports="none", group="stand")
    reg = [dict(name="stand_plate", file="stand_plate.stl", partno="46B", title="stand plate with a panel-size opening", print="46B_stand_plate.stl", qty=1,
                walls=4, infill=15, brim=8, note="top face (the one with the slanted edge) on the bed, screw seats and wire channel up", **how)]
    # brackets: engine #1's shape at v2's height, 2 left + 2 right; plinth 48: engine #1's part, only standing higher
    for sgn, no in ((1, "47C"), (-1, "47D")):
        for x, side in S1.bracket_positions():
            if side == sgn:
                name = f"bracket_{'L' if sgn > 0 else 'R'}{x:+.0f}"
                b = U.move(S1.bracket(sgn), x, 0, 0)
                U.finalize(b)
                U.export_stl(b, os.path.join(S.ASM, name + ".stl"), do_finalize=True)
                reg.append(dict(name=name, file=name + ".stl", partno=no, title="stand bracket", print=f"{no}_bracket.stl", qty=1, walls=4, infill=40, brim=0, note="lying on its side", **how))
        b = S1.bracket(sgn)
        U.rot(b, 'Y', 90)
        bb = U.bbox(b)
        U.move(b, -(bb[0] + bb[1]) / 2, -(bb[2] + bb[3]) / 2, -bb[4])
        U.finalize(b)
        U.export_stl(b, os.path.join(S.PRINT, f"{no}_bracket.stl"), do_finalize=True)
    b = S1.plinth()
    U.finalize(b)
    U.export_stl(b, os.path.join(S.ASM, "plinth.stl"), do_finalize=True)
    reg.append(dict(name="plinth", file="plinth.stl", partno="48", title="controls plinth", print="skin/48_controls_plinth.stl", qty=1, walls=3, infill=15, brim=0, note="top face down", **how))
    with open(os.path.join(S.REG, "stand2.json"), "w") as f:
        json.dump(dict(parts=reg), f, indent=1)


if __name__ == "__main__":
    export()
