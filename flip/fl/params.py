"""
FL-05 THE FLIP: every dimension, in millimetres, with the reason for it.

Frame: X = width (seam at x = 0), Y = depth (front is -Y), Z = up, desk at z = 0.
Everything is defined for the RIGHT half in its closed position. The left half is the same
set of parts turned 180 degrees about Z.
"""

import math


class P:
    # ---- envelope (brief: about 150 x 110 x 65) ---------------------------------------
    W = 150.0
    DEPTH = 110.0
    H = 65.0
    SEAM = 0.2  # each half stops this far short of x = 0: a 0.4 seam, wide enough never to fuse visually

    # ---- the linkage --------------------------------------------------------------------
    ALPHA = 45.0  # arm angle above horizontal at BOTH ends: arms swing 135 -> 45 deg. 45 is the
    #               compromise between holding (weight pulls home) and effort (side pull = weight)
    TRAVEL_HALF = 33.0  # half of a shell's sideways travel. 66 total uncovers 132 of the base's 140
    XW_IN = 5.2  # shell inner pivot from the seam: pin seat (3.75) + 1.25 of wall
    XB_OUT = 65.0  # base outer pivot: as far out as the lug pocket (5.4) and end wall (1.4) allow
    ZB_OUT = 7.7  # base outer pivot height: lug pocket (5.4) + 2.3 floor
    STAGGER = 7.4  # inner pivots sit this much higher, so that with the arms level (assembly)
    #                the two entry slots stay separate: 2.55 + 3.75 + 1.1 rib

    # ---- arm and its pins (one part, printed lying on its edge) -------------------------
    PIN_R = 3.5
    FLAT = 2.3  # half height across the flats. Print height 4.6 = 23 layers of 0.2; arcs start
    #             at 49 deg from horizontal, so the pins need no support
    PIN_TRIM = 0.35  # corner trim at the flats: takes elephant foot off the bearing arc
    ARM_T = 4.0  # arm thickness (Y)
    ARM_CH = 0.2  # edge break. Kept small: the arm needs its bed contact (print with a 3 mm brim)
    LUG_T = 1.6  # lug that locks the arm behind the base wall
    LUG_REACH = 4.9  # 1.4 beyond the pin surface
    PIN_TIP_CH = 0.5

    # ---- moving fits (all of them) ------------------------------------------------------
    C_ROT = 0.25  # radial, pin in seat. "Rotating" starting point 0.3, reduced to 0.25 because
    #               play turns into tilt (Stage 2); Loose and Snug arms cover +-0.1
    C_SLOT = 0.25  # per side, pin flats in the entry slot
    C_AX = 0.3  # axial, each side of the arm and of the lug
    LUG_POCKET_R = 5.4
    LUG_NOTCH = 5.2

    # ---- shell --------------------------------------------------------------------------
    SKIRT_T = 3.4  # front/back wall where the pins sit: 2.2 seat + 1.2 face
    SKIRT_THIN = 2.2  # below the pins
    Z_THIN = 34.0
    SIDE_T = 2.2
    SEAT_D = 2.2
    SEAM_WALL = 2.6
    Z_SEAM_WALL = 39.2  # high enough for the seam wall to pass over the base rim on the way in;
    #                     the tray, fitted last, reaches lower and blocks the way back out
    Z_TIE = 52.7  # above this the seam wall joins the skirts and ties them together
    R_OUT = 6.0  # with R_IN_UP this leaves 1.7 at the thinnest point of the corner
    R_IN_UP = 0.8  # upper inner corner stays nearly square: the lid's hinge hubs turn in it
    CH_TOP = 1.2
    CH_FOOT = 0.8
    CH_SEAM = 0.6
    DIP_Z = 48.0  # bottom of the finger notch in the seam wall
    LEDGE = 2.0
    KEY_Y = 32.0  # V-key on the seam: lines the two halves up front to back
    KEY_H = 1.2

    # ---- base -----------------------------------------------------------------------------
    BASE_GAP = 1.0  # to the shell side wall: room for a half to sag on its joint play
    BASE_H = 32.0
    FLOOR = 2.0
    END_T = 2.0
    WEB = 2.4  # wall the lug locks behind
    COVER = 1.2  # skin between the lug pocket and the tray, so screws cannot get in
    BASE_R = 3.5
    LANE = 26.0  # full-length lane for tools and short pens
    DIV = 1.6

    # ---- lift-out tray ----------------------------------------------------------------------
    TRAY_X0 = 3.2
    TRAY_X1 = 62.8
    TRAY_Z0 = 33.6
    TRAY_Z1 = 61.9  # the shut lid rests on this rim
    TRAY_WALL = 1.6
    TRAY_FLOOR = 1.6
    TRAY_FLANGE_Z = 5.3  # flange underside is the 45-degree plane z = y + this
    TRAY_REST = 0.2  # ledge plane sits this far below it (the tray settles onto it)
    SCOOP_Z = 53.0
    COVE = 4.0

    # ---- lid and its hinge --------------------------------------------------------------------
    LID_T = 3.0
    LID_GAP = 0.4
    HX, HZ = 68.0, 61.2  # hinge axis
    HUB_R = 4.4
    HUB_W = 6.0
    STUB_R = 2.5
    STUB_FLAT = 1.65
    STUB_L = 2.3
    HOLE_R = 2.8
    THROAT = 1.95
    THROAT_DIR = -45.0  # fork opening on the shut lid: down and outwards, so it prints open-side up
    LID_KEY = 50.0  # lid angle at which it lifts off: half way between shut (0) and open (103)
    SLOT_Y = 15.0  # finger slot half length
    SLOT_X = 9.0

    SEG = 72


class D:
    """Derived geometry."""

    a = math.radians(P.ALPHA)
    L = P.TRAVEL_HALF / math.cos(a)  # arm length, pin to pin
    Q = P.TRAVEL_HALF * math.tan(a)  # height of a shell pin above its base pin at rest
    RISE = L - Q
    XB_IN = P.XW_IN + P.TRAVEL_HALF
    XW_OUT = P.XB_OUT - P.TRAVEL_HALF
    ZB_IN = P.ZB_OUT + P.STAGGER
    BASE_PINS = ((XB_IN, ZB_IN), (P.XB_OUT, P.ZB_OUT))
    WING_PINS = ((P.XW_IN, ZB_IN + Q), (XW_OUT, P.ZB_OUT + Q))
    SPAN = XB_IN and (P.XB_OUT - XB_IN)

    TH_CLOSED = 180.0 - P.ALPHA
    TH_OPEN = P.ALPHA

    # Y stack, outside to inside (back side)
    Y_OUT = P.DEPTH / 2
    Y_SKIRT = Y_OUT - P.SKIRT_T
    Y_THIN = Y_OUT - P.SKIRT_THIN
    Y_SEAT = Y_SKIRT + P.SEAT_D
    Y_ARM1 = Y_SKIRT - P.C_AX
    Y_ARM0 = Y_ARM1 - P.ARM_T
    Y_BASE = Y_ARM0 - P.C_AX
    Y_WEB = Y_BASE - P.WEB
    Y_LUG1 = Y_WEB - P.C_AX
    Y_LUG0 = Y_LUG1 - P.LUG_T
    Y_POCKET = Y_LUG0 - P.C_AX
    Y_BASE_IN = Y_POCKET - P.COVER
    Y_PIN = Y_SEAT - P.C_AX  # shell-side pin tip
    Y_TRAY = Y_ARM0 - 0.4

    X_IN = P.W / 2 - P.SIDE_T
    X_BASE = X_IN - P.BASE_GAP
    SEAT_R = P.PIN_R + P.C_ROT
    SLOT_H = P.FLAT + P.C_SLOT


def wing_offset(theta_deg):
    """Displacement (dx, dz) of the right shell from its closed position."""
    t, c = math.radians(theta_deg), math.radians(D.TH_CLOSED)
    return D.L * (math.cos(t) - math.cos(c)), D.L * (math.sin(t) - math.sin(c))


def arm_separation(theta_deg):
    """Perpendicular distance between the centre lines of a pair of arms."""
    t = math.radians(theta_deg)
    return D.SPAN * math.sin(t) + P.STAGGER * math.cos(t)


def tilt_from_play(theta_deg, c=P.C_ROT):
    """Worst tilt of a shell (deg) when its weight puts one arm in tension and the other in
    compression: each arm's effective length changes by 2c, in opposite directions."""
    return math.degrees(4 * c / arm_separation(theta_deg))
