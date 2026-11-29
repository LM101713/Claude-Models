"""EL-01 EdgeLock: hand calculations (statics of the jam lock, fitting, release, strength,
capture snap, cable seats). Every number is computed from params.py.

Statics of the collar (2D, in the x-z plane, per unit of anything; all forces on the JAW):
    desk on ridge      F down at (X_RIDGE, 0) (+ optional ridge friction f along x)
    LOCKING pair       N at (W_SP, Z_TOP_OUT)  pushing +x   (outer wall's top edge on the spine)
                       N at (0,    Z_COLLAR_BOT) pushing -x (inner wall's bottom edge on the spine)
    PUSHING pair       N at (0,    Z_TOP_IN_EDGE) pushing -x (inner wall's top edge)
                       N at (W_SP, Z_JAW_BOT)  pushing +x   (outer wall's bottom edge)
    friction mu*N at each contact, opposing the sliding that is about to happen.
Moments are taken about the spine's inner face at desk-underside height, M = x*Fz - z*Fx.
"""

import math

from .params import (P, H_PUSH, L_JAM, X_BORE_IN, X_BORE_OUT, X_TAB_PRESS, Y_BORE, Z_COLLAR_BOT, Z_TOP_IN_EDGE,
                     Z_TOP_OUT, seat_y, throat)

W = P.W_SP
H_LOCK = Z_TOP_OUT - Z_COLLAR_BOT          # locking pair length (= H_BORE)
R = -P.X_RIDGE                             # ridge distance from the spine's inner face
X_BTN = 0.5 * (P.BTN_X0 + X_BORE_IN)      # centre of the push button (negative: under the desk)
X_TAB = X_TAB_PRESS                        # where a thumb presses the release tab


# ------------------------------------------------------------------ the lock
def lock_margin(mu, f_ratio=0.0):
    """Ratio (available friction) / (needed) for the desk load alone; > 1 means it holds.
    f_ratio: ridge friction as a fraction of F (+ = pushes the jaw towards +x)."""
    F, f = 1.0, f_ratio
    # Fx: N1 - N2 + f = 0 ; M: R F - Z_TOP N1 + W mu N1 + Z_BOT N2 = 0 (friction up, slip down)
    a = H_LOCK - W * mu
    n2 = (R * F + (Z_TOP_OUT - W * mu) * f) / a
    n1 = n2 - f
    return mu * (n1 + n2) / F


def mu_lock_min(f_ratio=0.0):
    lo, hi = 0.01, 1.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if lock_margin(m, f_ratio) >= 1.0:
            hi = m
        else:
            lo = m
    return hi


def contact_force(F):
    """Normal force at each locking contact for a desk load F (statics, friction mobilised)."""
    return F * (R + W / 2) / H_LOCK


# ------------------------------------------------------------------ fitting it (push the button up)
def mu_push_slide_max(x_push=X_BTN):
    """Before the ridge reaches the desk: pushing up at x_push (< 0, inner side) tips the collar
    onto the PUSHING pair. It slides if mu < this value."""
    return H_PUSH / (2 * abs(x_push) + W)


def preload_ratio(mu, x_push=X_BTN):
    """Clamping force kept per newton of push at the button, once the ridge is on the desk.
    The locking pair carries it, and its friction resists further upward travel:
    F/P = (h + W mu - 2 mu x_b) / (h + W mu + 2 mu R)."""
    return (H_LOCK + W * mu - 2 * mu * x_push) / (H_LOCK + W * mu + 2 * mu * R)


def cocks_before_release(mu, x_push=X_BTN):
    """At the end of the push the net moment must already be in the locking direction, so the
    collar does not have to rotate (and lose squeeze) when the thumb lets go."""
    F = preload_ratio(mu, x_push)
    return R * F + x_push * 1.0 > 0         # moment of desk load + push (P = 1)


# ------------------------------------------------------------------ taking it off (press the tab)
def release_force(mu, F, x_tab=X_TAB):
    """Downward press on the tab that unlocks a clamp holding F:
    P > F (2 mu R - h + W mu) / (h - W mu + 2 mu x_tab)."""
    num = F * (2 * mu * R - H_LOCK + W * mu)
    return max(0.0, num / (H_LOCK - W * mu + 2 * mu * x_tab))


def mu_pull_down_slide_max(x_pull=X_BTN):
    """Sliding the jaw DOWN by pulling the button: tips onto the locking pair (desk-free)."""
    return H_LOCK / (2 * abs(x_pull) + W)


def mu_self_drop_max(x_cg):
    """Hanging free, the jaw slides down under its own weight if mu is below this."""
    return H_LOCK / (2 * (abs(x_cg) if x_cg < 0 else 0.0) + W) if x_cg < 0 else 9.9


# ------------------------------------------------------------------ strength (PLA, conservative)
def stresses(F, arm_t_crit, arm_lever, spine_core_w):
    """Bending stresses (MPa) for a ridge force F (N)."""
    b_arm = 2 * (Y_BORE + P.T_SIDE) - 2 * P.C_JAW_EDGE
    s_arm = 6 * F * arm_lever / (b_arm * arm_t_crit ** 2)
    M_sp = F * (R + W / 2)
    s_sp_full = 6 * M_sp / (P.B_SP * W ** 2)
    s_sp_core = 6 * M_sp / (spine_core_w * W ** 2)
    N = contact_force(F)
    span = 2 * Y_BORE
    # the outer wall's top stands free above the side walls (z_in): a cantilever plate loaded at its top
    # edge by N. Weakest section: where the side walls stop; the tab gusset has started deepening it.
    z_in = Z_TOP_IN_EDGE
    depth = P.T_OUT + max(0.0, z_in - (Z_TOP_OUT - P.TAB_T - P.TAB_GUSSET))
    b_w = 2 * (Y_BORE + P.T_SIDE) - 2 * P.C_JAW_EDGE
    s_wall = 6 * N * (Z_TOP_OUT - z_in) / (b_w * depth ** 2)
    return dict(arm=s_arm, spine=s_sp_full, spine_tongue_zone=s_sp_core, outer_wall=s_wall,
                contact_N=N, contact_line_load=N / (P.B_SP - 2 * P.C_SP_BED))


# ------------------------------------------------------------------ capture snap
def snap():
    L = P.TG_ROOT_Z - 0.5 * (P.BUMP_TOP_Z + P.BUMP_BOT_Z)
    t = P.TG_T
    d_max = P.BUMP_H                      # collar pushed against the -y face while passing
    eps = 3 * t * d_max / (2 * L * L)
    b = P.B_SP / 2
    out = b + P.BUMP_H
    worst_wall = Y_BORE + P.C_Y + max(P.HOLE_ERR)   # collar shifted +y, bore printed large
    return dict(tongue_len=L, deflection=d_max, slot=P.TG_SLOT, strain=eps,
                catch_overlap_min=out - worst_wall, catch_overlap_nom=out - Y_BORE)


# ------------------------------------------------------------------ cable seats
def seats():
    rows = []
    for i, d in enumerate(P.SEAT_D):
        s = throat(d)
        pt, pw = P.PLUG_MIN[i]
        rows.append(dict(i=i, y=seat_y(i), d=d, throat=s, cable_lo=s + 0.3, cable_hi=d + 0.2,
                         plug_min=pt, plug_stop_margin=pt - s,
                         snap_squeeze_pct=100 * (d - 0.2 - s) / (d - 0.2)))
    return rows


# ------------------------------------------------------------------ the whole set
def run(arm_t_crit, arm_lever, spine_core_w, jaw_cg_x):
    out = {}
    out["geometry"] = dict(h_lock=H_LOCK, h_push=H_PUSH, ridge_from_face=R, L_from_centre=L_JAM,
                           x_button=X_BTN, x_tab=X_TAB)
    out["mu_lock_min"] = {"no ridge friction": mu_lock_min(0.0),
                          "ridge friction +0.3F": mu_lock_min(+P.MU_DESK),
                          "ridge friction -0.3F": mu_lock_min(-P.MU_DESK)}
    out["mu_push_slide_max"] = {"button centre": mu_push_slide_max(X_BTN),
                                "button far edge": mu_push_slide_max(P.BTN_X0)}
    out["mu_pull_down_slide_max"] = mu_pull_down_slide_max()
    out["mu_self_drop_max"] = mu_self_drop_max(jaw_cg_x)
    table = []
    for mu in P.MU_RANGE:
        k = preload_ratio(mu)
        F = k * P.F_PUSH
        table.append(dict(mu=mu, locks=lock_margin(mu) >= 1, lock_margin=lock_margin(mu),
                          push_slides=mu < mu_push_slide_max(), preload_ratio=k, preload_N=F,
                          cocked=cocks_before_release(mu), release_N=release_force(mu, F),
                          side_hold_N=2 * P.MU_DESK * F))
    out["by_mu"] = table
    F_pre = preload_ratio(0.30) * P.F_PUSH
    out["F_pre_typ"] = F_pre
    out["stress"] = {name: stresses(F_pre + Q, arm_t_crit, arm_lever, spine_core_w)
                     for name, Q in (("preload only", 0.0), ("service lift 50 N", P.F_LIFT),
                                     ("abuse 150 N", P.F_ABUSE))}
    out["snap"] = snap()
    out["seats"] = seats()
    return out
