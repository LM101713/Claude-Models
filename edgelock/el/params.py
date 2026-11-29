"""EL-01 EdgeLock: every dimension in one place (millimetres, degrees, newtons).

USE FRAME (how it sits on a desk)
    x  perpendicular to the desk edge. The desk is at x < 0, its front face at x = 0,
       +x points out towards the user.
    y  along the desk edge (the dock is symmetric about y = 0).
    z  vertical. The desk top is at z = 0 and the desk underside at z = -T.

PARTS
    BODY  head (sits on the desk top, holds 4 cables) + spine (hangs down in front of the
          desk edge). Printed lying on its front face (use +x down), so every functional
          face is either a vertical wall or flat on the bed.
    JAW   collar that slides on the spine + arm that reaches under the desk. Printed lying
          on its side (use y vertical), so the whole jaw profile is drawn in the print plane.

MECHANISM
    The jaw is a self-locking sliding jaw, like the sliding jaw of a bar clamp. The desk
    pushes down on the ridge at the arm tip, a long way (L) from the spine. That moment tips
    the collar until its outer wall bears on the spine at the top of the collar and its inner
    wall at the bottom. The two contact forces squeeze the spine, and friction there grows in
    step with the load. The jaw locks whenever mu >= h / (2 L), whatever the clearance.
"""

from dataclasses import dataclass, field
import math


@dataclass(frozen=True)
class Params:
    # ---------------- product envelope ----------------
    T_MIN: float = 12.0        # rated desk thickness range (listing promise)
    T_MAX: float = 45.0
    T_CHECK_MIN: float = 10.0  # validation sweep goes a little past the rating
    T_CHECK_MAX: float = 46.0

    # ---------------- spine (part of the body) ----------------
    W_SP: float = 8.0          # spine thickness in x (print Z height: layer-accurate)
    B_SP: float = 22.0         # spine width in y
    Z_SP_END: float = -64.3    # bottom end of the spine
    R_SP_END: float = 5.0      # rounding of the spine's bottom corners (y-z plane)
    C_SP_BED: float = 0.5      # chamfer on the spine's bed-side edges (fights elephant foot)

    # capture tongue: keeps the jaw from sliding off the spine's bottom end
    TG_ROOT_Z: float = -41.0   # tongue is attached here, free at the spine end
    TG_T: float = 1.8          # tongue thickness (y)
    TG_SLOT: float = 2.4       # slot behind the tongue (y) - more than the bump deflection
    BUMP_H: float = 2.0        # bump stands this far proud of the spine's +y face
    BUMP_TOP_Z: float = -59.7  # flat stop face of the bump (the jaw rests on it)
    BUMP_BOT_Z: float = -63.3  # bottom of the entry ramp

    # ---------------- head (part of the body) ----------------
    D_HEAD: float = 20.0       # how far the head reaches over the desk (x = -D_HEAD .. 0)
    W_HEAD: float = 54.0       # width along the edge
    H_HEAD: float = 11.0       # height above the desk top
    R_HEAD_BACK: float = 3.0   # fillet, back-top edge (where the plugs rest)
    C_HEAD_FRONT: float = 2.5  # chamfer, front-top edge (cables bend over it)
    R_PLAN_BACK: float = 6.0   # plan-view rounding of the back corners
    R_PLAN_FRONT: float = 1.5
    R_SIDE_TOP: float = 2.5    # rounding of the side-top edges (y-z plane)
    RELIEF: float = 1.2        # square groove in the inner corner, so a sharp desk edge seats fully
    GUSSET_R: float = 5.0      # concave fillet between spine sides and head underside

    # cable seats (keyhole: round seat + snap throat + 45-degree entry flare)
    SEAT_D: tuple = (3.6, 4.4, 5.2, 6.0)
    SEAT_PITCH: float = 12.5
    SEAT_FLOOR: float = 2.4    # material under the seats
    THROAT_SNAP: float = 0.9   # throat is this much narrower than the seat
    FLARE: float = 0.9         # 45-degree entry flare depth
    SEAT_EDGE_C: float = 0.5   # chamfer of the seat edge at the plug face
    BELL: float = 2.0          # 45-degree bellmouth under the seat at the front exit
    DOT_D: float = 1.3         # size dots on the top face (1..4 dots = seat 1..4)
    DOT_DEPTH: float = 0.5

    # ---------------- jaw ----------------
    C_X: float = 0.25          # clearance per side, bore to spine, x (the jam faces)
    C_Y: float = 0.50          # clearance per side, y (also absorbs the bridged ceiling)
    T_IN: float = 2.8          # collar inner wall (under the desk)
    T_OUT: float = 3.2         # collar outer wall (in front of the desk)
    T_SIDE: float = 2.6        # collar side walls
    H_BORE: float = 10.0       # h: top-outer contact to bottom-inner contact (the LOCKING pair)
    Z_TOP_OUT: float = 2.4     # outer wall top (jaw frame). The outer wall stands in FRONT of the desk,
                               # so it may rise above the desk-underside line; this keeps the collar short
    Z_JAW_BOT: float = -13.2   # outer wall, side walls and push button bottom (jaw frame). The inner wall
                               # stops higher (Z_TOP_OUT - H_BORE), so the LOCKING contact pair is H_BORE
                               # long but the PUSHING pair (top-inner / bottom-outer) is longer than it
                               # would otherwise be: pushing at the button then slides instead of jamming
    X_RIDGE: float = -27.0     # ridge (desk contact) position
    R_RIDGE: float = 1.5       # ridge crown radius
    RIDGE_RISE: float = 1.5    # ridge crown stands this far above the sloped arm top (= crown radius)
    ARM_SLOPE_DEG: float = 5.0 # arm top falls away from the ridge towards the spine
    X_ARM_TIP: float = -30.5
    ARM_TIP_T: float = 4.4     # arm thickness at the tip
    ARM_ROOT_BOT: float = -8.6 # arm underside where it meets the push button (jaw frame)
    # push button (under the arm root, inner side): push here to slide the jaw up
    BTN_X0: float = -6.0
    BTN_X1: float = -1.4       # inner face of the pocket under the inner wall
    BTN_DROP: float = 3.0      # below the collar bottom
    # release tab (front): press down here to release
    TAB_LEN: float = 10.5      # beyond the collar's outer face
    TAB_T: float = 3.4
    TAB_GUSSET: float = 4.0    # 45-degree gusset under the tab root (stiffens the outer wall's free top)
    SIDE_STEP: float = 2.0     # side walls stop level with the inner wall, except this 2 mm next to the outer wall
    C_JAW_EDGE: float = 0.6    # chamfer on the jaw's top side face (as printed)
    C_JAW_BED: float = 0.2     # chamfer on the jaw's bed side face (kept small for first-layer area)

    # ---------------- text ----------------
    WORDMARK_L: str = "EDGELOCK"
    WORDMARK_R: str = "ODD LAYER"
    TEXT_H: float = 4.2
    TEXT_DEPTH: float = 0.6

    # ---------------- materials / mechanics ----------------
    E_PLA: float = 3500.0      # MPa, printed PLA along the roads (conservative)
    E_PETG: float = 2000.0
    SY_PLA: float = 45.0       # MPa, printed PLA tensile along the roads (conservative)
    SY_PETG: float = 40.0
    EPS_PLA: float = 0.025     # allowable strain for a one-time snap, PLA
    RHO_PLA: float = 1.24      # g/cm3
    RHO_PETG: float = 1.27
    MU_RANGE: tuple = (0.20, 0.30, 0.45, 0.60)   # static friction, printed PLA/PETG on itself
    MU_DESIGN_LOW: float = 0.20                  # must still lock here
    MU_DESIGN_HIGH: float = 0.60                 # must still slide when pushed at the button
    MU_DESK: float = 0.30                        # PLA on laminate / lacquered wood (static)
    F_PUSH: float = 40.0       # firm thumb-and-finger squeeze when fitting it
    F_LIFT: float = 50.0       # a hard upward yank on the dock (service load)
    F_ABUSE: float = 150.0     # someone pulls hard on the dock: no permanent damage wanted

    # ---------------- printer-variation corners ----------------
    # in-plane holes print up to 0.2 mm small, bosses up to 0.1 mm large, Z within +-0.1
    HOLE_ERR: tuple = (-0.20, 0.05)
    BOSS_ERR: tuple = (-0.05, 0.10)
    Z_ERR: tuple = (-0.10, 0.05)
    BRIDGE_SAG: float = 0.25

    # ---------------- cables & plugs ----------------
    # smallest plug cross-section we expect on each seat's cables (thickness x width), mm
    PLUG_MIN: tuple = ((4.6, 7.6), (5.0, 8.0), (5.6, 8.4), (6.2, 9.0))


P = Params()


# ---------------- derived geometry ----------------
def seat_y(i):
    n = len(P.SEAT_D)
    return (i - (n - 1) / 2.0) * P.SEAT_PITCH


def seat_zc(d):
    return P.SEAT_FLOOR + d / 2.0


def throat(d):
    return d - P.THROAT_SNAP


TAN_SLOPE = math.tan(math.radians(P.ARM_SLOPE_DEG))
X_BORE_IN = -P.C_X                      # bore inner face (towards desk)
X_BORE_OUT = P.W_SP + P.C_X             # bore outer face
X_WALL_IN = X_BORE_IN - P.T_IN          # inner wall's inner face
X_WALL_OUT = X_BORE_OUT + P.T_OUT       # outer wall's outer face
Y_BORE = P.B_SP / 2 + P.C_Y
Y_JAW = Y_BORE + P.T_SIDE               # jaw half-width
X_RIDGE_FOOT = P.X_RIDGE + P.R_RIDGE    # where the sloped arm top starts (spine side)


def arm_top_z(x):
    """Jaw frame: the ridge crown is z = 0. The arm top falls away towards +x at ARM_SLOPE."""
    return -P.RIDGE_RISE - TAN_SLOPE * (x - X_RIDGE_FOOT)


Z_TOP_OUT = P.Z_TOP_OUT                 # top-outer jam contact (jaw frame)
Z_TOP_IN = arm_top_z(X_BORE_IN)
Z_COLLAR_BOT = Z_TOP_OUT - P.H_BORE     # bottom-inner jam contact (jaw frame)
Z_TOP_IN_EDGE = None                    # set below (needs arm_top_z)
SPINE_CX = P.W_SP / 2                   # spine centre line, x
L_JAM = SPINE_CX - P.X_RIDGE            # lever arm of the desk load about the spine centre
L_BTN = SPINE_CX - 0.5 * (P.BTN_X0 + X_BORE_IN)
X_TAB_PRESS = X_WALL_OUT + 0.6 * P.TAB_LEN
L_TAB = X_TAB_PRESS - SPINE_CX


def summary():
    return dict(
        L_jam=L_JAM, L_btn=L_BTN, L_tab=L_TAB, h=P.H_BORE,
        mu_lock_min=P.H_BORE / (2 * L_JAM),
        z_top_out=Z_TOP_OUT, z_collar_bot=Z_COLLAR_BOT,
        jaw_width=2 * Y_JAW, seats=[(seat_y(i), d, throat(d)) for i, d in enumerate(P.SEAT_D)],
    )


Z_TOP_IN_EDGE = arm_top_z(X_BORE_IN)    # top-inner edge (pushing pair)
H_PUSH = Z_TOP_IN_EDGE - P.Z_JAW_BOT    # length of the pushing contact pair
