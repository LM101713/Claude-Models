"""Module 2: lower / upper A-arms, front C-hubs + steering knuckles, rear carriers (2 deg toe-in),
shock towers, bellcranks and drag link.

Arms are planar four-bars (all pivots along X). Front camber 1.5 deg comes from the wheel frame
(the knuckle bearing axis is tilted, the hard points are set in that frame); rear toe-in 2 deg and
camber 1 deg are built into the carrier bearing bore. Parts are designed in world coordinates at
their first instance (front-left / rear-left) and placed elsewhere by matrices.
"""

import math

import numpy as np

from . import geo as G
from . import params as K
from .kin import gb_to_world, kingpin_dir_wf, steer_geometry
from .reg import Hole, Inst, Part

F3 = K.FAST["M3"]
HOLE_R = F3["hole"] / 2
INS_R = K.INSERT_HOLE / 2
INS_EYE = K.INSERT_EYE_R
EYE_R = 5.0                  # every pivot eye / boss radius (3.3 mm wall around a 3.4 hole)
PIV_CLR = 5.3                # clearance radius kept free around a mating eye
LUG_IN, LUG_OUT = K.OUT_BOSS + K.LUG_GAP, K.OUT_BOSS + K.LUG_GAP + K.LUG_W     # 6.2 .. 12.2
BRIDGE = (22.3, 25.8)        # C-hub bridge over the arm eye (wheel frame |z|)
KN_HALF_Z = 15.0             # knuckle plate half height (clears the C-hub ears)


def _arm_frame(p_in, p_out):
    u = np.array([0.0, p_out[1] - p_in[1], p_out[2] - p_in[2]])
    L = float(np.linalg.norm(u))
    u /= L
    w = np.cross([1.0, 0, 0], u)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = [1.0, 0, 0], u, w, p_in
    return M, L


def _hl(M, p, d, L, label, size="M3"):
    return Hole(size, tuple(G.P(M, p)), tuple(G.V(M, d)), L, label)


# ------------------------------------------------------------------ arms
def lower_arm(cr):
    """Front-left lower arm in world coordinates; returns (shape, holes, frame)."""
    M, La = _arm_frame(cr.A, cr.C)
    Mi = np.linalg.inv(M)
    s = G.P(Mi, cr.shock_lo)            # (x', u, w) of the shock eye
    us, ws, xs = s[1], s[2], s[0]
    lug = (xs - 3.0 - K.LUG_GAP - K.LUG_W, xs - 3.0 - K.LUG_GAP)   # 18.8 .. 24.8 (toward the axle)
    blk = K.LA_BLOCK
    plan = G.poly([(-blk, 0), (blk, 0), (K.OUT_BOSS, La - 6.0), (K.OUT_BOSS, La), (-K.OUT_BOSS, La), (-K.OUT_BOSS, La - 6.0)])
    branch = G.poly([(4.0, us - 10.0), (lug[0] + 0.5, us - 7.0), (lug[0] + 0.5, La - 5.6), (4.0, La - 5.6)])
    parts = [G.cylx(-blk, blk, 0, 0, EYE_R), G.cylx(-K.OUT_BOSS, K.OUT_BOSS, La, 0, EYE_R),
             G.ext(plan + branch, -EYE_R, 3.0)]
    prof = G.hull2(G.circ(us, ws, INS_EYE), G.rect(us - 8.0, us + 2.0, -EYE_R, 0.0))
    parts.append(G.xf(prof.extrude(lug[1] - lug[0]), G.T(lug[0], 0, 0) @ G._yz_to_xy()))
    m = G.union(parts)
    # keep the shock branch 10.5 mm clear of the outer pivot where the upright lugs swing (|x'| 5.7..12.7)
    clear = G.box(K.OUT_BOSS - 0.3, LUG_OUT + 0.5, La - 10.5, La + 8.0, -EYE_R - 1, EYE_R + 1)
    m = G.diff(m, [clear, G.cylx(-blk - 1, blk + 1, 0, 0, HOLE_R, 32), G.cylx(-K.OUT_BOSS - 1, K.OUT_BOSS + 1, La, 0, HOLE_R, 32),
                   G.cylx(lug[0] - 1, lug[1] + 1, us, ws, INS_R, 32)])
    m = m + G.cylx(-K.OUT_BOSS, K.OUT_BOSS, La, 0, EYE_R) - G.cylx(-K.OUT_BOSS - 1, K.OUT_BOSS + 1, La, 0, HOLE_R, 32)
    holes = [_hl(M, (-blk, 0, 0), (1, 0, 0), 2 * blk, "inner hinge"),
             _hl(M, (-K.OUT_BOSS, La, 0), (1, 0, 0), 2 * K.OUT_BOSS, "outer pivot"),
             _hl(M, (lug[0], us, ws), (1, 0, 0), K.LUG_W, "shock pin insert", "INS")]
    return G.xf(m, M), holes, M, lug


def upper_arm(cr):
    M, Lb = _arm_frame(cr.B, cr.D)
    blk = K.UA_BLOCK
    plan = G.poly([(-blk, 0), (blk, 0), (K.OUT_BOSS, Lb - 6.0), (K.OUT_BOSS, Lb), (-K.OUT_BOSS, Lb), (-K.OUT_BOSS, Lb - 6.0)])
    m = G.union([G.cylx(-blk, blk, 0, 0, EYE_R), G.cylx(-K.OUT_BOSS, K.OUT_BOSS, Lb, 0, EYE_R), G.ext(plan, -EYE_R, 1.0)])
    m = G.diff(m, [G.cylx(-blk - 1, blk + 1, 0, 0, HOLE_R, 32), G.cylx(-K.OUT_BOSS - 1, K.OUT_BOSS + 1, Lb, 0, HOLE_R, 32)])
    holes = [_hl(M, (-blk, 0, 0), (1, 0, 0), 2 * blk, "inner hinge"), _hl(M, (-K.OUT_BOSS, Lb, 0), (1, 0, 0), 2 * K.OUT_BOSS, "outer pivot")]
    return G.xf(m, M), holes, M


# ------------------------------------------------------------------ front C-hub and knuckle (wheel frame)
def _pivots_wf(cr):
    Mi = np.linalg.inv(cr.Mw_left)
    return G.P(Mi, cr.C), G.P(Mi, cr.D)


def chub(cr):
    kd = kingpin_dir_wf()
    kp0 = np.array([0.0, K.KP_Y, 0.0])
    I = np.eye(4)
    Cw, Dw = _pivots_wf(cr)
    e0, e1 = K.CH_EAR_S
    parts, cuts = [], []
    for sg, P in ((1, Dw), (-1, Cw)):
        ear = G.kp_cyl(I, kp0, kd, min(sg * e0, sg * e1), max(sg * e0, sg * e1), EYE_R)
        zb0, zb1 = sorted((sg * BRIDGE[0], sg * BRIDGE[1]))
        bridge = G.box(-LUG_OUT, LUG_OUT, P[1] - 3.5, P[1] + 3.5, zb0, zb1)
        prof = G.hull2(G.circ(P[1], P[2], INS_EYE), G.rect(P[1] - 3.5, P[1] + 3.5, zb0, zb1))
        for xa, xb in ((LUG_IN, LUG_OUT), (-LUG_OUT, -LUG_IN)):
            parts.append(G.xf(prof.extrude(xb - xa), G.T(xa, 0, 0) @ G._yz_to_xy()))
        web = G.hull([ear, G.box(-5.0, 5.0, P[1] + 2.0, P[1] + 3.5, zb0, zb1)])
        web = G.diff(web, [G.cylx(-LUG_IN - 0.1, LUG_IN + 0.1, P[1], P[2], PIV_CLR)])
        parts += [ear, bridge, web]
        # kingpin screw: hole + head access above the ear
        cuts.append(G.kp_cyl(I, kp0, kd, sg * (e0 - 2), sg * (e1 + 0.01), HOLE_R, 32))
        s_head = sg * e1
        cuts.append(G.kp_cyl(I, kp0, kd, min(s_head, s_head + sg * 20), max(s_head, s_head + sg * 20), F3["head_d"] / 2 + 0.8, 32))
        cuts.append(G.cylx(-LUG_OUT - 1, LUG_OUT + 1, P[1], P[2], HOLE_R, 32))
        cuts.append(G.cylx(-LUG_OUT - 1, -LUG_IN + 0.01, P[1], P[2], INS_R, 32))      # heat-set insert in the rear lug
    yp = (Dw[1] - 3.5, Dw[1] + 3.5)
    parts.append(G.box(LUG_IN, LUG_OUT, yp[0], yp[1], -BRIDGE[1], BRIDGE[1]))          # front post
    m = G.diff(G.union(parts), cuts)
    holes = []
    for sg, P in ((1, Dw), (-1, Cw)):
        holes.append(Hole("M3", tuple(kp0 + kd * sg * e0), tuple(kd * sg), e1 - e0, "kingpin"))
        holes.append(Hole("M3", (LUG_IN, P[1], P[2]), (1, 0, 0), K.LUG_W, "arm pivot"))
        holes.append(Hole("INS", (-LUG_OUT, P[1], P[2]), (1, 0, 0), K.LUG_W, "arm pivot insert"))
    return m, holes


def _hub_body(half_z=KN_HALF_Z):
    """Bearing housing + 45-deg chamfered plate, hub frame (bearing axis = y)."""
    plate = G.profile_yz([(-12.0, -half_z), (-12.0, half_z), (-12.0 + (half_z - 8.2), 8.2), (-5.0, 8.2), (-5.0, -8.2),
                          (-12.0 + (half_z - 8.2), -8.2)], -8.2, 8.2)
    housing = G.cyly(-5.01, K.KN_HOUSING[1], 0, 0, 8.2)
    # 45-deg fillets under the plate corners (wheel-side face prints down)
    housing = housing + G.hull([G.box(-8.2, 8.2, -5.01, -5.0, -8.2, 8.2), G.cyly(-1.61, -1.6, 0, 0, 8.2)])
    cuts = [G.cyly(K.BRG_W_IN[0] - 0.01, K.BRG_W_IN[1], 0, 0, K.SEAT_MR105 / 2),
            G.cyly(K.BRG_W_OUT[0], K.BRG_W_OUT[1] + 0.01, 0, 0, K.SEAT_MR105 / 2),
            G.cyly(K.BRG_W_IN[1] - 0.01, K.BRG_W_OUT[0] + 0.01, 0, 0, K.SHOULDER_MR105 / 2)]
    return G.union([plate, housing]), cuts


def knuckle(cr):
    kd = kingpin_dir_wf()
    kp0 = np.array([0.0, K.KP_Y, 0.0])
    I = np.eye(4)
    body, cuts = _hub_body()
    b0, b1 = K.KN_BOSS_S
    parts = [body]
    ins_s = b1 - K.INSERT_DEPTH                     # heat-set insert pocket in the outer end of each boss
    for sg in (1, -1):
        boss_n = G.kp_cyl(I, kp0, kd, *sorted((sg * b0, sg * 12.6)), 5.5)
        boss_t = G.kp_cyl(I, kp0, kd, *sorted((sg * 12.5, sg * b1)), INS_EYE)
        zw = sorted((sg * 8.0, sg * KN_HALF_Z))
        web = G.hull([G.kp_cyl(I, kp0, kd, *sorted((sg * b0, sg * KN_HALF_Z)), 4.8), G.box(-4.8, 4.8, -12.5, -11.0, *zw)])
        parts += [boss_n, boss_t, web]
        cuts.append(G.kp_cyl(I, kp0, kd, *sorted((sg * 6.0, sg * (b1 + 1))), HOLE_R, 32))
        cuts.append(G.kp_cyl(I, kp0, kd, *sorted((sg * ins_s, sg * (b1 + 0.01))), INS_R, 32))
    # steering arm (ball stud from below the arm, ball 5.5 above its top face)
    kx, ky, kz = K.KN_ARM
    za = (kz - 5.5 - K.DL_BOSS_T, kz - 5.5)         # 6.2 thick: takes a 5.7 insert
    arm = G.ext(G.hull2(G.rect(-8.2, -5.5, -12.0, -3.0), G.circ(kx, ky, INS_EYE)), *za)
    parts.append(arm)
    cuts.append(G.cylz(za[0] - 1, za[1] + 1, kx, ky, INS_R, 32))
    cuts.append(G.cyly(K.KP_Y - 12.0, K.KN_HOUSING[0] - 0.01, 0, 0, K.CVD_JOINT_D / 2 + 0.6))   # CVD cup runs inside the arm
    m = G.diff(G.union(parts), cuts)
    holes = [Hole("INS", tuple(kp0 + kd * ins_s), tuple(kd), K.INSERT_DEPTH, "kingpin insert"),
             Hole("INS", tuple(kp0 - kd * b1), tuple(kd), K.INSERT_DEPTH, "kingpin insert"),
             Hole("INS", (kx, ky, za[0]), (0, 0, 1), za[1] - za[0], "steering ball stud insert")]
    return m, holes


# ------------------------------------------------------------------ rear carrier (rear wheel frame, toe in the bore)
def carrier(cr):
    Cw, Dw = _pivots_wf(cr)
    body, cuts = _hub_body()
    Mtoe = G.Rz(-K.TOE_R)
    parts = [G.xf(body, Mtoe)]
    cuts = [G.xf(c, Mtoe) for c in cuts]
    cheek = G.hull2(G.circ(Cw[1], Cw[2], INS_EYE), G.circ(Dw[1], Dw[2], INS_EYE), G.rect(-20.0, -11.6, -15.0, 15.0))
    wedge = G.poly([(7.7, -11.5), (LUG_OUT + 0.1, -11.5), (LUG_OUT + 0.1, -16.1 - (LUG_OUT - 12.2))])   # 45-deg underside
    for xa, xb in ((7.7, LUG_OUT), (-LUG_OUT, -7.7)):
        ch = G.xf(cheek.extrude(xb - xa), G.T(xa, 0, 0) @ G._yz_to_xy())
        w = G.ext(wedge if xa > 0 else wedge.mirror([1, 0]), -16.0, 16.0)
        parts.append(ch - G.xf(w, np.eye(4)))
    for P in (Cw, Dw):
        lug = G.circ(P[1], P[2], INS_EYE)
        for xa, xb in ((LUG_IN, 7.8), (-7.8, -LUG_IN)):
            parts.append(G.xf(lug.extrude(xb - xa), G.T(xa, 0, 0) @ G._yz_to_xy()))
        cuts.append(G.cylx(-LUG_OUT - 1, LUG_OUT + 1, P[1], P[2], HOLE_R, 32))
        cuts.append(G.cylx(-LUG_OUT - 1, -LUG_IN + 0.01, P[1], P[2], INS_R, 32))
    m = G.diff(G.union(parts), cuts)
    holes = []
    for P in (Cw, Dw):
        holes.append(Hole("M3", (LUG_IN, P[1], P[2]), (1, 0, 0), K.LUG_W, "arm pivot"))
        holes.append(Hole("INS", (-LUG_OUT, P[1], P[2]), (1, 0, 0), K.LUG_W, "arm pivot insert"))
    return m, holes


# ------------------------------------------------------------------ shock tower (rear GB-local, x toward car centre)
TOWER_STAY_HOLES = [(14.0, 32.0), (14.0, 44.0), (-14.0, 32.0), (-14.0, 44.0)]   # (y, z) local, wing stays


def tower():
    x0, x1 = K.TOWER_X
    zt0, zt1 = K.TOWER_TAB_Z
    zs = None
    from .kin import Corner
    c = Corner("RL")
    zs = c.shock_up[2] - K.Z_AX
    ys = K.SHOCK_UP_Y
    prof = G.poly([(-20.0, zt0), (20.0, zt0), (ys + 6.5, zs - 12.0), (ys + 6.5, zs + 3.0), (ys + 1.0, zs + 8.5),
                   (-ys - 1.0, zs + 8.5), (-ys - 6.5, zs + 3.0), (-ys - 6.5, zs - 12.0)])
    window = G.rrect(-8.0, 8.0, zt1 + 20.0, zs - 4.0, 4.0)
    plate = G.xf((prof - window).extrude(x1 - x0), G.T(x0, 0, 0) @ G._yz_to_xy())
    tab = G.box(x1 - 0.01, -23.2, -17.0, 17.0, zt0, zt1)
    gus = G.profile_xz([(x1 - 0.01, zt1 - 0.01), (-30.0, zt1 - 0.01), (x1 - 0.01, zt1 + 16.0)], -3.0, 3.0)
    bosses = [G.cylx(x1 - 0.01, K.SHOCK_X - 3.0 - K.LUG_GAP, s * ys, zs, 5.5) for s in (1, -1)]
    m = G.union([plate, tab, gus] + bosses)
    cuts = [G.cylz(zt0 - 1, zt1 + 1, cx, cy, HOLE_R, 32) for cx, cy in K.GB_COLS if cx < 0]
    cuts += [G.cylx(x0 - 1, K.SHOCK_X, s * ys, zs, HOLE_R, 32) for s in (1, -1)]
    cuts += [G.cylx(x0 - 1, x0 + K.INSERT_DEPTH, s * ys, zs, INS_R, 32) for s in (1, -1)]     # inserts from the back face
    cuts += [G.cylx(x0 - 1, x1 + 1, y, z, HOLE_R, 32) for y, z in TOWER_STAY_HOLES]
    m = G.diff(m, cuts)
    holes = [Hole("M3", (cx, cy, zt0), (0, 0, 1), zt1 - zt0, "GB through-bolt") for cx, cy in K.GB_COLS if cx < 0]
    xb = x0 + K.INSERT_DEPTH
    holes += [Hole("M3", (xb, s * ys, zs), (1, 0, 0), K.SHOCK_X - 3.0 - K.LUG_GAP - xb, "shock top pin") for s in (1, -1)]
    holes += [Hole("INS", (x0, s * ys, zs), (1, 0, 0), K.INSERT_DEPTH, "shock top insert") for s in (1, -1)]
    holes += [Hole("M3", (x0, y, z), (1, 0, 0), x1 - x0, "wing stay") for y, z in TOWER_STAY_HOLES]
    return m, holes, zs


# ------------------------------------------------------------------ steering linkage
def bellcrank(g, side):
    s = 1 if side == "L" else -1
    z0, z1 = K.BC_Z
    zb = z0 + K.DL_BOSS_T                                   # local boss: the tie-rod ball stud screws into an insert
    tr = g["tr_" + side]
    pts = [(K.BC_PIVOT[0], s * K.BC_PIVOT[1], 5.5), (tr[0], tr[1], INS_EYE), (K.DL_ARM[0], s * K.DL_ARM[1], EYE_R)]
    m = G.ext(G.hull2(*[G.circ(x, y, r) for x, y, r in pts]), z0, z1) + G.cylz(z1 - 0.01, zb, tr[0], tr[1], INS_EYE)
    cuts = [G.cylz(z0 - 1, zb + 1, x, y, HOLE_R, 32) for x, y, _ in (pts[0], pts[2])]
    cuts.append(G.cylz(z0 - 1, zb + 1, tr[0], tr[1], INS_R, 32))
    m = G.diff(m, cuts)
    holes = [Hole("M3", (x, y, z0), (0, 0, 1), z1 - z0, "bellcrank") for x, y, _ in (pts[0], pts[2])]
    holes.append(Hole("INS", (tr[0], tr[1], z0), (0, 0, 1), zb - z0, "tie-rod ball stud insert"))
    return m, holes


DL_Z = (K.BC_Z[1] + 0.2, K.BC_Z[1] + 4.2)
DL_R = HOLE_R + K.WALL_MIN + 0.05   # 4.75: the wall rule with tessellation margin; the bar still clears the pivot nuts at full lock


def drag_link():
    x, y = K.DL_ARM
    bx, by = K.DL_BALL
    zb = DL_Z[0] + K.DL_BOSS_T
    m = G.ext(G.stadium((x, y), (x, -y), DL_R), *DL_Z) + G.cylz(DL_Z[0], zb, bx, by, INS_EYE)
    cuts = [G.cylz(DL_Z[0] - 1, DL_Z[1] + 1, x, sy, HOLE_R, 32) for sy in (y, -y)]
    cuts.append(G.cylz(DL_Z[0] - 1, zb + 1, bx, by, INS_R, 32))
    m = G.diff(m, cuts)
    holes = [Hole("M3", (x, sy, DL_Z[0]), (0, 0, 1), DL_Z[1] - DL_Z[0], "drag link") for sy in (y, -y)]
    holes.append(Hole("INS", (bx, by, DL_Z[0]), (0, 0, 1), zb - DL_Z[0], "servo-link ball stud insert"))
    return m, holes


# ------------------------------------------------------------------ registration
def _xh(hs, M):
    return [Hole(h.size, tuple(G.P(M, h.p)), tuple(G.V(M, h.d)), h.L, h.label) for h in hs]


THREADLOCK = "Screws into heat-set inserts: a drop of medium (blue) threadlocker on assembly."


def build(car, corners):
    I = np.eye(4)
    MY = G.MIRROR_Y
    Rz180 = G.Rz(180)
    FL, RL = corners["FL"], corners["RL"]
    # lower arms
    la, la_h, Mla, lug = lower_arm(FL)
    tilt = math.degrees(math.atan2(G.V(Mla, (0, 0, 1))[1], G.V(Mla, (0, 0, 1))[2]))
    car.add_part(Part("LA_A", "Lower A-arm, A-hand (front-left / rear-right)", 2, "PAHT-CF", la, la_h,
                      G.face_down(-G.V(Mla, (0, 0, 1))), "Flat underside (the face opposite the shock lug) down",
                      [Inst("LA_FL", I, "LA_FL"), Inst("LA_RR", Rz180, "LA_RR")]))
    car.add_part(Part("LA_B", "Lower A-arm, B-hand (front-right / rear-left)", 2, "PAHT-CF", G.xf(la, MY), _xh(la_h, MY),
                      G.face_down(-G.V(MY @ Mla, (0, 0, 1))), "Flat underside (the face opposite the shock lug) down",
                      [Inst("LA_FR", I, "LA_FR"), Inst("LA_RL", Rz180, "LA_RL")]))
    ua, ua_h, Mua = upper_arm(FL)
    car.add_part(Part("UA", "Upper A-arm (all four corners)", 2, "PAHT-CF", ua, ua_h,
                      G.face_down(-G.V(Mua, (0, 0, 1))), "Flat underside down",
                      [Inst("UA_FL", I, "UA_FL"), Inst("UA_FR", G.T(2 * K.XF, 0, 0) @ Rz180, "UA_FR"),
                       Inst("UA_RL", G.T(K.XR - K.XF, 0, 0), "UA_RL"), Inst("UA_RR", Rz180, "UA_RR")]))
    car.data["la_tilt_deg"] = tilt
    car.data["shock_lug_x"] = lug
    # front C-hubs and knuckles
    Mw = FL.Mw_left
    ch, ch_h = chub(FL)
    kn, kn_h = knuckle(FL)
    xpos = G.V(Mw, (1, 0, 0))
    ypos = G.V(Mw, (0, 1, 0))
    car.add_part(Part("CHUB_L", "Front C-hub, left", 2, "PAHT-CF", G.xf(ch, Mw), _xh(ch_h, Mw), G.face_down(xpos),
                      "Front face (+X: post and outer lug faces) down", [Inst("CHUB_FL", I, "UP_FL")],
                      "Caster 4 deg, kingpin %.0f mm inboard of the wheel centre." % -K.KP_Y))
    car.add_part(Part("CHUB_R", "Front C-hub, right", 2, "PAHT-CF", G.xf(ch, MY @ Mw), _xh(ch_h, MY @ Mw), G.face_down(xpos),
                      "Front face (+X: post and outer lug faces) down", [Inst("CHUB_FR", I, "UP_FR")]))
    car.add_part(Part("KN_L", "Front steering knuckle, left (1.5 deg camber in the bore)", 2, "PAHT-CF", G.xf(kn, Mw), _xh(kn_h, Mw),
                      G.face_down(ypos), "Wheel-side face (bearing end) down", [Inst("KN_FL", I, "KN_FL")]))
    car.add_part(Part("KN_R", "Front steering knuckle, right (1.5 deg camber in the bore)", 2, "PAHT-CF", G.xf(kn, MY @ Mw),
                      _xh(kn_h, MY @ Mw), G.face_down(G.V(MY, ypos)), "Wheel-side face (bearing end) down",
                      [Inst("KN_FR", I, "KN_FR")]))
    # rear carriers
    Mr = RL.Mw_left
    ca, ca_h = carrier(RL)
    yh = G.V(RL.Mh_left, (0, 1, 0))
    car.add_part(Part("CARR_L", "Rear hub carrier, left (2 deg toe-in, 1 deg camber in the bore)", 2, "PAHT-CF", G.xf(ca, Mr),
                      _xh(ca_h, Mr), G.face_down(yh), "Wheel-side face (bearing end) down", [Inst("CARR_RL", I, "UP_RL")]))
    car.add_part(Part("CARR_R", "Rear hub carrier, right (2 deg toe-in, 1 deg camber in the bore)", 2, "PAHT-CF", G.xf(ca, MY @ Mr),
                      _xh(ca_h, MY @ Mr), G.face_down(G.V(MY, yh)), "Wheel-side face (bearing end) down",
                      [Inst("CARR_RR", I, "UP_RR")]))
    # towers
    tw, tw_h, zs = tower()
    Mrg, Mfg = gb_to_world(False), gb_to_world(True)
    car.add_part(Part("TOWER", "Shock tower (front and rear)", 2, "PAHT-CF", G.xf(tw, Mrg), _xh(tw_h, Mrg), G.Ry(-90),
                      "Outer face (the flat plate face away from the car centre) down",
                      [Inst("TOWER_R", I, "CHASSIS"), Inst("TOWER_F", Mfg @ np.linalg.inv(Mrg), "CHASSIS")]))
    # steering
    g = steer_geometry(corners)
    for side in "LR":
        bc, bc_h = bellcrank(g, side)
        car.add_part(Part("BC_" + side, f"Steering bellcrank, {'left' if side == 'L' else 'right'}", 2,
                          "PAHT-CF", bc, bc_h, I, "Bottom face down", [Inst("BC_" + side, I, "BC_" + side)]))
    dl, dl_h = drag_link()
    car.add_part(Part("DRAG_LINK", "Steering drag link (parallelogram, servo-link ball in the middle)", 2, "PAHT-CF", dl, dl_h, I, "Bottom face down",
                      [Inst("DRAG_LINK", I, "DL")]))
    fasteners(car, corners, g, zs)


def fasteners(car, corners, g, zs):
    from .kin import CORNERS
    kd_wf = kingpin_dir_wf()
    for c in CORNERS:
        cr = corners[c]
        M = gb_to_world(cr.front)
        S = G.MIRROR_Y if c[1] == "R" else np.eye(4)
        # inner hinges: head on the inboard lug (toward the car centre), axis outboard (-x local)
        for name, y, z, half in (("Lower arm hinge", K.Y_LI, K.Z_LI - K.Z_AX, K.LA_BLOCK),
                                 ("Upper arm hinge", K.Y_UI, cr.B[2] - K.Z_AX, K.UA_BLOCK)):
            sy = (1 if c[1] == "L" else -1) * (-1 if cr.front else 1)     # front GB frame is Rz180: local y = -world y
            xo = half + K.LUG_GAP + K.LUG_W
            dr = -1.0 if name.startswith("Upper") else 1.0      # upper pins go in from outboard (bellcranks swing inboard)
            p = G.P(M, (dr * xo, sy * y, z))
            car.add_fast(f"{name} {c}", "M3", p, G.V(M, (-dr, 0, 0)), 2 * xo, "CHASSIS",
                         f"GB lugs + {name.split()[0].lower()} arm (insert in the far lug)", nut="insert")
        # outer pivots through the upright lugs (head on the +x wheel-frame side)
        Mw = S @ cr.Mw_left
        Mi = np.linalg.inv(cr.Mw_left)
        Cw, Dw = G.P(Mi, G.P(S, cr.C)), G.P(Mi, G.P(S, cr.D))        # left-hand design coordinates
        for nm, P in (("lower", Cw), ("upper", Dw)):
            p = G.P(Mw, (LUG_OUT, P[1], P[2]))
            car.add_fast(f"Outer {nm} pivot {c}", "M3", p, G.V(Mw, (-1, 0, 0)), 2 * LUG_OUT, "UP_" + c,
                         f"upright + {nm} arm (insert in the far lug)", nut="insert")
        # shock pins
        sy = (1 if c[1] == "L" else -1) * (-1 if cr.front else 1)
        xl = K.SHOCK_X
        p_top = G.P(M, (xl + 3.0, sy * K.SHOCK_UP_Y, zs))
        car.add_fast(f"Shock top pin {c}", "M3", p_top, G.V(M, (-1, 0, 0)), (xl + 3.0) - K.TOWER_X[0], "CHASSIS",
                     "shock eye + tower (insert)", nut="insert")
        p_lo = G.P(M, (xl - 3.0, sy * K.SHOCK_LO[0], K.SHOCK_LO[1] - K.Z_AX))
        car.add_fast(f"Shock bottom pin {c}", "M3", p_lo, G.V(M, (1, 0, 0)), 6.0 + K.LUG_GAP + K.LUG_W, "LA_" + c,
                     "shock eye + lower arm lug (insert)", nut="insert")
        # kingpins (front): head on the C-hub ear, captive nylock in the knuckle boss
        if cr.front:
            kp0 = np.array([0.0, K.KP_Y, 0.0])
            for sg in (1, -1):
                head = G.P(Mw, kp0 + kd_wf * sg * K.CH_EAR_S[1])
                car.add_fast(f"Kingpin {'upper' if sg > 0 else 'lower'} {c}", "M3", head, G.V(Mw, -kd_wf * sg),
                             K.CH_EAR_S[1] - K.KN_BOSS_S[1] + K.INSERT_L, "KN_" + c, "C-hub ear + knuckle (insert)", nut="insert")
    # steering pivots
    zh = K.RIDE + F3["cb_h"]
    for side, s in (("L", 1), ("R", -1)):
        car.add_fast(f"Bellcrank pivot {side}", "M3", (K.BC_PIVOT[0], s * K.BC_PIVOT[1], zh), (0, 0, 1), K.BC_Z[1] - zh,
                     "CHASSIS", "chassis post + bellcrank")
        p = (K.DL_ARM[0], s * K.DL_ARM[1], K.BC_Z[0])
        car.add_fast(f"Drag link pin {side}", "M3", p, (0, 0, 1), DL_Z[1] - K.BC_Z[0], "BC_" + side, "bellcrank + drag link")
