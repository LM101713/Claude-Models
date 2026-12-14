"""Module 1: main chassis plate (two halves joined by plan-view dovetails), battery tray, ESC deck,
upper deck (centre spine).

The 372 mm plate is longer than the 256 mm bed, so it is split at x = 0. Three dovetails carry
in-plane load; the battery tray (right) and ESC deck (left) are bolted across the joint and carry
bending. Every chassis screw head sits in a counterbore on the underside (flush, 6 mm ride height).
Integrated: servo towers, bellcrank posts, receiver pad, strap slots + underside strap channels,
spur clearance pocket.
"""

import numpy as np

from . import geo as G
from . import params as K
from .hardware import STRAP_SLOT_IN, STRAP_SLOT_OUT, RX_PAD_T
from .kin import gb_to_world
from .m3_drivetrain import MM_BOLTS, TAB_HOLE_X
from .reg import Hole, Inst, Part

F3 = K.FAST["M3"]
HOLE_R = F3["hole"] / 2
Z0, Z1 = K.RIDE, K.Z_CH_TOP

# ------------------------------------------------------------------ plan outline (y >= 0 half, mirrored)
HALF = [(K.CH_X[1], 0.0), (K.CH_X[1], 34.0), (K.CH_X[1] - 6.0, 40.0), (160.0, 40.0), (157.0, K.CH_HALF_W_AXLE), (103.0, K.CH_HALF_W_AXLE),
        (101.0, 50.0), (75.0, K.CH_HALF_W_MID), (-90.0, K.CH_HALF_W_MID), (-102.0, 60.0), (-104.0, K.CH_HALF_W_AXLE),
        (-157.0, K.CH_HALF_W_AXLE), (-160.0, 40.0), (K.CH_X[0] + 6.0, 40.0), (K.CH_X[0], 34.0), (K.CH_X[0], 0.0)]


def outline():
    pts = HALF + [(x, -y) for x, y in reversed(HALF[1:-1])]
    return G.poly(pts)


DOVETAILS = [-48.0, 0.0, 48.0]       # y centres
DT = (12.0, 9.0, 13.0)               # depth (x), half-width at the root (x=0), half-width at the tip
DT_CLR = 0.15


def dovetail(yc, grow=0.0):
    d, w0, w1 = DT
    return G.poly([(0.5, yc - w0), (0.5, yc + w0), (-d, yc + w1), (-d, yc - w1)]).offset(grow, G._round(), 2.0, 32) \
        if grow else G.poly([(0.5, yc - w0), (0.5, yc + w0), (-d, yc + w1), (-d, yc - w1)])


# ------------------------------------------------------------------ battery tray / ESC deck layout
TRAY_Z = (Z1, Z1 + 4.0)
RAIL_H = 8.0
DECK_Z = (Z1, Z1 + 3.0)
LIP_H = 2.0


def batt_box():
    return (K.BATT_X0, K.BATT_X0 + K.BATT[0], -12.0 - K.BATT[1], -12.0)


def tray_extent():
    bx0, bx1, by0, by1 = batt_box()
    c = K.BATT_CLR
    return (bx0 - c - 3.0, bx1 + c + 3.0, STRAP_SLOT_OUT[0] - 2.5, 1.2)


TRAY_BOLTS = [(-19.0, -3.65), (16.0, -3.65), (-68.0, -3.65), (46.0, -3.65)]
BAY_X = (K.ESC_X0, K.ESC_X0 + K.ESC_BAY[1])           # 45 along x
BAY_Y = (K.ESC_Y0, K.ESC_Y0 + K.ESC_BAY[0])           # 55 across
DECK = (BAY_X[0] - 2.0, BAY_X[1] + 2.0, 1.5, BAY_Y[1] + 2.0)
DECK_BOLTS = [(-19.0, 6.5), (12.0, 6.5)]
VENTS = [(-25.0, -20.0), (-18.5, -14.0), (3.0, 8.0), (10.5, 15.5)]   # x ranges of deck/chassis vent slots (clear of the joint)
VENT_Y = (BAY_Y[0] + 8.0, BAY_Y[1] - 8.0)

SERVO_INS_DEPTH = K.INSERT_DEPTH + 1.6     # pocket 8.0 deep: 5.7 insert + room for the M3x8 tip
SERVO_TOWER_W = 5.0                 # half width of a tower around its ear hole along x
SPLITTER_BOLTS = [(168.5, 32.0), (168.5, -32.0)]
BUMPER_F_BOLTS = [(179.0, 25.0), (179.0, -25.0)]      # >= 3 mm to the chassis nose (counterbore) and the bumper nut pocket
BUMPER_R_BOLTS = [(-179.0, 25.0), (-179.0, -25.0)]
POST_R = 6.0


def servo_ears():
    sx0, sy = K.SERVO_POS
    xm = sx0 + K.SERVO[0] / 2
    hx, hy = K.SERVO_EAR_PITCH[0] / 2, K.SERVO_EAR_PITCH[1] / 2
    return [(xm + dx, sy + dy) for dx in (-hx, hx) for dy in (-hy, hy)]


def chassis_bolts():
    """Every vertical bolt through the chassis (x, y, label). Heads are in underside counterbores."""
    out = []
    for front in (True, False):
        M = gb_to_world(front)
        for cx, cy in K.GB_COLS:
            p = G.P(M, (cx, cy, 0))
            out.append((p[0], p[1], "gearbox"))
        if not front:
            for x, y in MM_BOLTS:
                p = G.P(M, (x, y, 0))
                out.append((p[0], p[1], "motor mount"))
    out += [(x, y, "battery tray") for x, y in TRAY_BOLTS]
    out += [(x, y, "ESC deck") for x, y in DECK_BOLTS]
    out += [(K.BC_PIVOT[0], s * K.BC_PIVOT[1], "bellcrank post") for s in (1, -1)]
    out += [(x, y, "splitter") for x, y in SPLITTER_BOLTS]
    out += [(x, y, "front bumper") for x, y in BUMPER_F_BOLTS]
    out += [(x, y, "rear bumper") for x, y in BUMPER_R_BOLTS]
    return out


def chassis_full():
    """Whole plate before the split (world)."""
    plate = G.ext(outline(), Z0, Z1)
    ears = servo_ears()
    ez = K.SERVO_Z0 + K.SERVO_EAR_Z
    adds = []
    sy = K.SERVO_POS[1]
    for xh in sorted({round(x, 3) for x, _ in ears}):
        if xh < K.SERVO_POS[0] + K.SERVO[0] / 2:
            x0, x1 = xh - SERVO_TOWER_W, min(xh + SERVO_TOWER_W, K.SERVO_POS[0] - 0.2)
        else:
            x0, x1 = max(xh - SERVO_TOWER_W, K.SERVO_POS[0] + K.SERVO[0] + 0.2), xh + SERVO_TOWER_W
        adds.append(G.ext(G.rrect(x0, x1, sy - K.SERVO[1] / 2 - 0.5, sy + K.SERVO[1] / 2 + 0.5, 1.5), Z1 - 0.01, ez))
    for s in (1, -1):
        adds.append(G.cylz(Z1 - 0.01, K.BC_Z[0], K.BC_PIVOT[0], s * K.BC_PIVOT[1], POST_R))
        adds.append(G.cylz(Z1 - 0.01, Z1 + 3.0, K.BC_PIVOT[0], s * K.BC_PIVOT[1], POST_R + 3.0)
                    ^ G.ext(outline(), Z1 - 1.0, Z1 + 4.0))                               # foot, kept on the plate
    rx0, ry0 = K.RX_POS
    pad = G.ext(G.rrect(rx0, rx0 + K.RX_ENV[0], ry0, ry0 + K.RX_ENV[1], 2.0)
                - G.rrect(rx0 + 6, rx0 + K.RX_ENV[0] - 6, ry0 + 5, ry0 + K.RX_ENV[1] - 5, 2.0), Z1 - 0.01, Z1 + RX_PAD_T)
    adds.append(pad)
    m = G.union([plate] + adds)
    cuts = []
    for x, y in ears:                        # heat-set inserts in the tower tops (the servo screws go in from above)
        cuts.append(G.cylz(ez - SERVO_INS_DEPTH, ez + 1, x, y, K.INSERT_HOLE / 2, 32))
    for x, y, _ in chassis_bolts():
        cuts.append(G.cylz(Z0 - 1, 80.0, x, y, HOLE_R, 32))
        cuts.append(G.cylz(Z0 - 1, Z0 + F3["cb_h"], x, y, F3["cb_d"] / 2, 32))
    # strap slots and underside channels
    for xc in K.STRAP_X:
        for sl in (STRAP_SLOT_IN, STRAP_SLOT_OUT):
            cuts.append(G.box(xc - 10.5, xc + 10.5, sl[0], sl[1], Z0 - 1, Z1 + 1))
        cuts.append(G.box(xc - 11.0, xc + 11.0, STRAP_SLOT_OUT[0], STRAP_SLOT_IN[1], Z0 - 1, Z0 + 1.5))
    # ESC vents (through deck and chassis), receiver zip-tie slots
    for x0, x1 in VENTS:
        cuts.append(G.ext(G.rrect(x0, x1, VENT_Y[0], VENT_Y[1], 2.0), Z0 - 1, Z1 + 1))
    for yy in (ry0 + 1.5, ry0 + K.RX_ENV[1] - 4.5):
        cuts.append(G.box(rx0 + 8.0, rx0 + 11.0, yy, yy + 3.0, Z0 - 1, Z1 + 3))
        cuts.append(G.box(rx0 + K.RX_ENV[0] - 11.0, rx0 + K.RX_ENV[0] - 8.0, yy, yy + 3.0, Z0 - 1, Z1 + 3))
    # rear spur clearance pocket
    Mr = gb_to_world(False)
    sx = G.P(Mr, (K.SPUR_X, 0, 0))[0]
    cuts.append(G.box(sx - K.SPUR_FACE / 2 - 1.0, sx + K.SPUR_FACE / 2 + 1.0, -8.0, 8.0, Z1 - 1.5, Z1 + 1))
    return G.diff(m, cuts)


def split(full):
    front_cut = G.ext(G.rect(0.0, 200.0, -100, 100), Z0 - 1, 100)
    tabs = G.union([G.ext(dovetail(yc), Z0 - 1, 100) for yc in DOVETAILS])
    sockets = G.union([G.ext(dovetail(yc, DT_CLR), Z0 - 1, 100) for yc in DOVETAILS])
    plate_only = G.ext(G.rect(-20, 1, -100, 100), Z0 - 0.5, Z1 + 0.01)     # tabs are plate thickness only
    ch_f = (full ^ G.union([front_cut, tabs ^ plate_only]))
    ch_r = full - G.union([front_cut, sockets])
    return ch_f, ch_r


def tray():
    bx0, bx1, by0, by1 = batt_box()
    c = K.BATT_CLR
    x0, x1, y0, y1 = tray_extent()
    z0, z1 = TRAY_Z
    floor = G.ext(G.rrect(x0, x1, y0, y1, 3.0), z0, z1)
    px0, px1, py0, py1 = bx0 - c, bx1 + c, by0 - c, by1 + c
    rail = G.ext(G.rect(px0 - 3.0, px1 + 3.0, py0 - 3.0, py1 + 3.0) - G.rect(px0, px1, py0, py1), z1 - 0.01, z1 + RAIL_H)
    m = G.union([floor, rail])
    cuts = []
    for xc in K.STRAP_X:
        cuts.append(G.box(xc - 11.0, xc + 11.0, py0 - 4, py0 + 0.01, z1 - 0.02, z1 + RAIL_H + 1))      # rail gaps
        cuts.append(G.box(xc - 11.0, xc + 11.0, py1 - 0.01, py1 + 4, z1 - 0.02, z1 + RAIL_H + 1))
        for sl in (STRAP_SLOT_IN, STRAP_SLOT_OUT):
            cuts.append(G.box(xc - 10.5, xc + 10.5, sl[0], sl[1], z0 - 1, z1 + 1))
    for x, y in TRAY_BOLTS:
        cuts.append(G.cylz(z0 - 1, z1 + 1, x, y, HOLE_R, 32))
    # lightening windows in the floor under the pack (between straps)
    for wx0, wx1 in ((-34.0, 14.0),):
        cuts.append(G.ext(G.rrect(wx0, wx1, py0 + 8, py1 - 8, 4.0), z0 - 1, z1 + 1))
    m = G.diff(m, cuts)
    holes = [Hole("M3", (x, y, z0), (0, 0, 1), z1 - z0, "tray to chassis") for x, y in TRAY_BOLTS]
    return m, holes


def deck():
    x0, x1, y0, y1 = DECK
    z0, z1 = DECK_Z
    floor = G.ext(G.rrect(x0, x1, y0, y1, 3.0), z0, z1)
    lip = G.ext(G.rect(x0, x1, y0 + 8.0, y1) - G.rect(BAY_X[0], BAY_X[1], y0 + 7.0, BAY_Y[1]), z1 - 0.01, z1 + LIP_H)
    m = G.union([floor, lip])
    cuts = [G.cylz(z0 - 1, z1 + 1, x, y, HOLE_R, 32) for x, y in DECK_BOLTS]
    for vx0, vx1 in VENTS:
        cuts.append(G.ext(G.rrect(vx0, vx1, VENT_Y[0], VENT_Y[1], 2.0), z0 - 1, z1 + 1))
    m = G.diff(m, cuts)
    holes = [Hole("M3", (x, y, z0), (0, 0, 1), z1 - z0, "deck to chassis") for x, y in DECK_BOLTS]
    return m, holes


def chassis_holes(half):
    hs = []
    for x, y, lab in chassis_bolts():
        if (x >= 0) == (half == "F"):
            hs.append(Hole("M3", (x, y, Z0 + F3["cb_h"]), (0, 0, 1), Z1 - Z0 - F3["cb_h"], f"chassis: {lab}"))
    if half == "F":
        ez = K.SERVO_Z0 + K.SERVO_EAR_Z
        hs += [Hole("INS", (x, y, ez), (0, 0, -1), K.INSERT_DEPTH, "servo tower insert") for x, y in servo_ears()]
    return hs


# ------------------------------------------------------------------ upper deck (centre spine)
def deck_points():
    """(x, y, kind): four standoffs on the inner gearbox through-bolts and the motor-mount tab."""
    pts = []
    for front in (True, False):
        M = gb_to_world(front)
        for cx, cy in K.GB_COLS:
            if cx > 0:
                p = G.P(M, (cx, cy, 0))
                pts.append((float(p[0]), float(p[1]), "standoff"))
    p = G.P(gb_to_world(False), (TAB_HOLE_X, 0, 0))
    pts.append((float(p[0]), float(p[1]), "motor mount"))
    return pts


def upper_deck():
    z0, z1 = K.DECK_Z0, K.DECK_Z0 + K.DECK_T
    pts = deck_points()
    xs = [p[0] for p in pts]
    xa, xb = min(xs), max(xs)
    w = K.DECK_HALF_W
    wx0, wx1, ww = K.DECK_WAIST
    body = G.poly([(xa, -w), (wx0 - 12, -w), (wx0, -ww), (wx1, -ww), (wx1 + 6, -w), (xb, -w),
                   (xb, w), (wx1 + 6, w), (wx1, ww), (wx0, ww), (wx0 - 12, w), (xa, w)])
    ends = [G.circ(x, y, 6.5) for x, y, k in pts if k == "standoff"]
    cs = body + G.hull2(*[e for e, p in zip(ends, [q for q in pts if q[2] == "standoff"]) if p[0] > 0]) \
        + G.hull2(*[e for e, p in zip(ends, [q for q in pts if q[2] == "standoff"]) if p[0] < 0])
    # lightening windows between the fixing points (leave full-width land at each end and at the waist)
    for x0, x1 in ((-70.0, -18.0), (-8.0, 34.0)):
        cs = cs - G.rrect(x0, x1, -7.0, 7.0, 5.0)
    m = G.ext(cs, z0, z1)
    # two 4 mm ribs along the edges of the waist: bending stiffness where the plate is narrow
    m = m + G.union([G.box(wx0 - 14, wx1 + 8, s * (ww - 1.5) - 1.5, s * (ww - 1.5) + 1.5, z1 - 0.01, z1 + 4.0) for s in (1, -1)])
    m = G.diff(m, [G.cylz(z0 - 1, z1 + 5, x, y, HOLE_R, 32) for x, y, _ in pts])
    holes = [Hole("M3", (x, y, z0), (0, 0, 1), K.DECK_T, f"deck: {k}") for x, y, k in pts]
    return m, holes


def build(car):
    full = chassis_full()
    ch_f, ch_r = split(full)
    I = np.eye(4)
    car.add_part(Part("CH_F", "Chassis plate, front half (servo towers, bellcrank posts, receiver pad)", 1, "PAHT-CF",
                      ch_f, chassis_holes("F"), I, "Bottom face (-Z, counterbored side) down",
                      [Inst("CH_F", I, "CHASSIS")], "Dovetail tabs slide into CH_R; splice bolts through tray and deck."))
    car.add_part(Part("CH_R", "Chassis plate, rear half", 1, "PAHT-CF", ch_r, chassis_holes("R"), I,
                      "Bottom face (-Z, counterbored side) down", [Inst("CH_R", I, "CHASSIS")]))
    tr, tr_h = tray()
    car.add_part(Part("BATT_TRAY", "Battery tray 140 x 48 pocket (3S 5000, up to 38.5 mm tall) with 2 strap slots", 1, "PAHT-CF", tr, tr_h, I,
                      "Bottom face (-Z) down", [Inst("BATT_TRAY", I, "CHASSIS")], "Splices the chassis joint (right side)."))
    dk, dk_h = deck()
    car.add_part(Part("ESC_DECK", "ESC deck 55 x 45 bay with vents", 1, "PAHT-CF", dk, dk_h, I, "Bottom face (-Z) down",
                      [Inst("ESC_DECK", I, "CHASSIS")], "Splices the chassis joint (left side); vents line up with the chassis."))
    ud, ud_h = upper_deck()
    car.add_part(Part("UPPER_DECK", "Upper deck / centre spine (ties both gearboxes and the motor mount)", 1, "PAHT-CF", ud, ud_h, I,
                      "Bottom face (-Z) down", [Inst("UPPER_DECK", I, "CHASSIS")],
                      "Sits on four M3 x 30 standoffs and the motor-mount tab, 59 mm above the chassis plate."))
    zt = K.DECK_Z0 + K.DECK_T
    for x, y, k in deck_points():
        if k == "standoff":
            car.add_fast("Upper deck to standoff", "M3", (x, y, zt), (0, 0, -1), K.DECK_T, "CHASSIS", "deck + M3 standoff",
                         nut="thread", kit="deck")
        else:
            car.add_fast("Upper deck to motor mount", "M3", (x, y, zt), (0, 0, -1), K.DECK_T + K.INSERT_L, "CHASSIS",
                         "deck + motor-mount tab (insert)", nut="insert")
    zh = Z0 + F3["cb_h"]
    ez = K.SERVO_Z0 + K.SERVO_EAR_Z + K.SERVO_EAR_T
    for x, y in TRAY_BOLTS:
        car.add_fast("Battery tray to chassis", "M3", (x, y, zh), (0, 0, 1), TRAY_Z[1] - zh, "CHASSIS", "chassis + tray")
    for x, y in DECK_BOLTS:
        car.add_fast("ESC deck to chassis", "M3", (x, y, zh), (0, 0, 1), DECK_Z[1] - zh, "CHASSIS", "chassis + deck")
    for x, y in servo_ears():
        car.add_fast("Servo to towers", "M3", (x, y, ez), (0, 0, -1), K.SERVO_EAR_T + K.INSERT_L, "CHASSIS",
                     "servo ear + tower (insert)", nut="insert")
