"""Module 3: diff gearbox housings (front long-nose, rear short-nose), the slotted 3650 motor mount
(printed, plus a carrier + 3 mm aluminium plate option) and the removable spur / pinion dust cover.

Everything is modelled in the gearbox-local frame (origin at the diff centre, +x toward the car
centre, z up) and mapped to the world by kin.gb_to_world(). The housing is split at the shaft
plane z = 0:
  * lower half prints bottom-down (all bores open upward: no overhang),
  * cap prints split-face-down, every bore in it is a 45-degree teardrop (or a truncated one with
    a short flat bridge) so it needs no support.
"""

import math

import numpy as np

from . import geo as G
from . import params as K
from .kin import gb_to_world
from .reg import Hole, Inst, Part

R2 = math.sqrt(2.0)
F3 = K.FAST["M3"]


# ------------------------------------------------------------------ teardrop bores (apex toward +z)
def _tear_cs(u, v, r, vmax=None):
    cs = G.hull2(G.circ(u, v, r), G.circ(u, v + r * R2 - 0.02, 0.02, 8))
    if vmax is not None and v + r * R2 > vmax:
        cs = cs ^ G.rect(u - r - 1, u + r + 1, v - r - 1, vmax)
    return cs


def tear_y(y0, y1, x, z, r, zmax=None):
    m = _tear_cs(x, z, r, zmax).extrude(y1 - y0)
    return G.xf(m, G.T(0, y0, 0) @ G._xz_to_xy())


def tear_x(x0, x1, y, z, r, zmax=None):
    m = _tear_cs(y, z, r, zmax).extrude(x1 - x0)
    return G.xf(m, G.T(x0, 0, 0) @ G._yz_to_xy())


def _bore_x(x0, x1, r, cap):
    return tear_x(x0, x1, 0, 0, r) if cap else G.cylx(x0, x1, 0, 0, r)


def _bore_y(y0, y1, r, cap, zmax=None):
    return tear_y(y0, y1, 0, 0, r, zmax) if cap else G.cyly(y0, y1, 0, 0, r)


# ------------------------------------------------------------------ housing
Z_LI_L = K.Z_LI - K.Z_AX                 # lower-arm hinge axis, local z (-15.7)


SPOT_R = 3.8        # spot face radius: M3 nylock corners (3.18) + 0.6


def upper_hinge_z():
    from .kin import Corner
    return Corner("FL").B[2] - K.Z_AX      # upper-arm hinge axis, local z


def _column_pad(cx, cy, z0, z1):
    """Column boss r=GB_COL_R joined to the nearest box edge."""
    c = G.circ(cx, cy, K.GB_COL_R)
    if cx < K.GB_X[0]:
        e = G.rect(K.GB_X[0] - 0.5, K.GB_X[0] + 4, cy - 4.5, cy + 4.5)
    else:
        e = G.rect(K.GB_X[1] - 5, K.GB_X[1] + 0.5, cy - 5, cy + 5)
    return G.ext(G.hull2(c, e), z0, z1)


def _cuts(front, cap):
    """Bores common to both halves (cap versions are teardrops)."""
    yb0, yb1 = K.DIFF_BRG_Y - K.B6700[2] / 2, K.DIFF_BRG_Y + K.B6700[2] / 2   # 18 .. 22
    zmax = K.GB_ZTOP - 2.0 if cap else None
    cuts = [
        _bore_y(-yb0 - 0.01, yb0 + 0.01, K.GB_CAV_R, cap, zmax),                       # diff chamber
        _bore_y(yb0, yb1, K.SEAT_6700 / 2, cap), _bore_y(-yb1, -yb0, K.SEAT_6700 / 2, cap),
        _bore_y(yb1 - 0.01, K.GB_Y + 8, K.SHOULDER_6700 / 2, cap),
        _bore_y(-K.GB_Y - 8, -yb1 + 0.01, K.SHOULDER_6700 / 2, cap),
        _bore_x(6.0, 22.0, 8.0, cap),                                                    # bevel pinion pocket
        _bore_x(21.9, K.BRG1_X[0] + 0.01, K.SHOULDER_MR105 / 2, cap),
        _bore_x(*K.BRG1_X, K.SEAT_MR105 / 2, cap),
    ]
    if front:
        cuts += [_bore_x(K.BRG1_X[1] - 0.01, K.BRG2_X_F[0] + 0.01, K.SHOULDER_MR105 / 2, cap),
                 _bore_x(*K.BRG2_X_F, K.SEAT_MR105 / 2, cap),
                 _bore_x(K.BRG2_X_F[1] - 0.01, K.NOSE_END_F + 1, K.SHOULDER_MR105 / 2, cap)]
    else:
        cuts += [_bore_x(K.BRG1_X[1] - 0.01, K.NOSE_END_R + 1, K.SHOULDER_MR105 / 2, cap)]
    for cx, cy in K.GB_COLS:
        cuts.append(G.cylz(K.GB_ZBOT - 1, K.CAP_PAD_T + 1, cx, cy, F3["hole"] / 2, 32))
    return cuts


def gb_lower(front):
    nose_end = K.NOSE_END_F if front else K.NOSE_END_R
    z0 = K.GB_ZBOT
    body = [G.box(K.GB_X[0], K.GB_X[1], -K.GB_Y, K.GB_Y, z0, 0)]
    body += [_column_pad(cx, cy, z0, 0) for cx, cy in K.GB_COLS]
    body.append(G.cylx(18.0, nose_end, 0, 0, K.NOSE_R) ^ G.box(17, nose_end + 1, -20, 20, -20, 0))
    kw = 0.72 * K.NOSE_R                  # keel under the nose: the half-cylinder prints without support
    body.append(G.box(18.0, nose_end, -kw, kw, z0, -0.5 * K.NOSE_R))
    # lower-arm hinge lugs (blocks down to the base: no overhang)
    for s in (1, -1):
        prof = G.hull2(G.circ(s * K.Y_LI, Z_LI_L, K.INSERT_EYE_R), G.rect(min(s * 18, s * 24), max(s * 18, s * 24), z0, Z_LI_L + 3))
        prof = prof + G.rect(min(s * 18, s * (K.Y_LI + 5)), max(s * 18, s * (K.Y_LI + 5)), z0, Z_LI_L)
        for xa, xb in ((K.LA_BLOCK + K.LUG_GAP, K.LA_BLOCK + K.LUG_GAP + K.LUG_W),
                       (-K.LA_BLOCK - K.LUG_GAP - K.LUG_W, -K.LA_BLOCK - K.LUG_GAP)):
            body.append(G.xf(prof.extrude(xb - xa), G.T(xa, 0, 0) @ G._yz_to_xy()))
    m = G.union(body)
    cuts = _cuts(front, cap=False)
    # recess for the lower-arm hinge block (cylinder r5 about the hinge axis) between the lugs
    xr = K.LA_BLOCK + K.LUG_GAP
    for s in (1, -1):
        y0, y1 = (K.Y_LI - 5 - 0.2, 40) if s > 0 else (-40, -K.Y_LI + 5 + 0.2)
        cuts.append(G.box(-xr, xr, y0, y1, z0 - 1, Z_LI_L + 5.8))
    for s in (1, -1):                       # hinge pin holes; heat-set insert in the far (-x) lug
        cuts.append(G.cylx(-30, 30, s * K.Y_LI, Z_LI_L, F3["hole"] / 2, 32))
        xl = K.LA_BLOCK + K.LUG_GAP
        cuts.append(G.cylx(-xl - K.LUG_W - 0.01, -xl + 0.01, s * K.Y_LI, Z_LI_L, K.INSERT_HOLE / 2, 32))
        for sx in (1, -1):                  # spot faces: pin head and nylock sit outside the lugs
            x0 = K.LA_BLOCK + K.LUG_GAP + K.LUG_W
            cuts.append(G.cylx(min(sx * x0, sx * (x0 + 12)), max(sx * x0, sx * (x0 + 12)), s * K.Y_LI, Z_LI_L, SPOT_R, 48))
    return G.diff(m, cuts)


def gb_cap(front):
    nose_end = K.NOSE_END_F if front else K.NOSE_END_R
    zt = K.GB_ZTOP
    zu = upper_hinge_z()
    body = [G.chamfer_box(K.GB_X[0], K.GB_X[1], -K.GB_Y, K.GB_Y, 0, zt, c_top=K.GB_CHAMFER, axis="x")]
    body += [_column_pad(cx, cy, 0, K.CAP_PAD_T) for cx, cy in K.GB_COLS]
    body.append(G.cylx(18.0, nose_end, 0, 0, K.NOSE_R) ^ G.box(17, nose_end + 1, -20, 20, 0, 20))
    # upper-arm hinge lugs with a 37-degree web down to the split face (prints without support)
    for s in (1, -1):
        prof = G.hull2(G.circ(s * K.Y_UI, zu, K.INSERT_EYE_R), G.rect(min(s * 18, s * 26), max(s * 18, s * 26), 0, 2))
        for xa, xb in ((K.UA_BLOCK + K.LUG_GAP, K.UA_BLOCK + K.LUG_GAP + K.LUG_W),
                       (-K.UA_BLOCK - K.LUG_GAP - K.LUG_W, -K.UA_BLOCK - K.LUG_GAP)):
            body.append(G.xf(prof.extrude(xb - xa), G.T(xa, 0, 0) @ G._yz_to_xy()))
    m = G.union(body)
    cuts = _cuts(front, cap=True)
    for s in (1, -1):
        cuts.append(G.cylx(-30, 30, s * K.Y_UI, zu, F3["hole"] / 2, 32))
        xl = K.UA_BLOCK + K.LUG_GAP
        cuts.append(G.cylx(xl - 0.01, xl + K.LUG_W + 0.01, s * K.Y_UI, zu, K.INSERT_HOLE / 2, 32))   # inboard lug
    if front:                               # steering clearance: bellcrank, tie-rod end and ball stud swing here at full lock
        for s in (1, -1):
            cuts.append(G.box(14.0, K.GB_X[1] + 1, min(s * 19.0, s * (K.GB_Y + 1)), max(s * 19.0, s * (K.GB_Y + 1)), -0.01, zt + 1))
    for cx, cy in K.GB_COLS:                # spot face above the inner-column pads: the nylock clears the cap wall
        if cx > 0:
            cuts.append(G.cylz(K.CAP_PAD_T, K.GB_ZTOP + 1, cx, cy, SPOT_R, 48))     # deck standoff stands here
    return G.diff(m, cuts)


def gb_holes(front, cap):
    """Holes for the wall check, GB-local."""
    hs = []
    z0, z1 = (0, K.CAP_PAD_T) if cap else (K.GB_ZBOT, 0)
    for cx, cy in K.GB_COLS:
        hs.append(Hole("M3", (cx, cy, z0), (0, 0, 1), z1 - z0, "GB through-bolt"))
    xs = (K.UA_BLOCK + K.LUG_GAP, K.UA_BLOCK + K.LUG_GAP + K.LUG_W) if cap else \
         (K.LA_BLOCK + K.LUG_GAP, K.LA_BLOCK + K.LUG_GAP + K.LUG_W)
    y, z = (K.Y_UI, upper_hinge_z()) if cap else (K.Y_LI, Z_LI_L)
    for s in (1, -1):
        for sx in (1, -1):
            x0 = xs[0] if sx > 0 else -xs[1]
            ins = (sx > 0) if cap else (sx < 0)        # upper hinge: insert inboard; lower hinge: insert outboard
            hs.append(Hole("INS" if ins else "M3", (x0, s * y, z), (1, 0, 0), K.LUG_W,
                           "arm hinge insert" if ins else "arm hinge pin"))
    return hs


# ------------------------------------------------------------------ motor mount (rear, local frame)
# Layout along the shaft (local x): spur 30.5-36.5 | pinion teeth 29.5-37.5 | pinion set-screw boss 37.5-42.5 |
# web 43-48 | motor. The 15 mm motor shaft caps the web at 5 mm, so the mount is stiffened instead by a
# 5 mm deep frame on the pinion side (everywhere except the corridor the screw heads and pinion boss move
# in): a 10 mm deep section. The motor screws need no counterbore: their heads sit beside the boss.
XF_, X0, XT = K.MOTOR_FRAME_X0, K.MOTOR_PLATE_X0, K.MOTOR_PLATE_X0 + K.MOTOR_PLATE_T
PLATE_Y = (-13.0, 54.0)
PLATE_Z = (K.GB_ZBOT, 22.0)
FLANGE_Y0 = -37.0
FLANGE_Z = (K.GB_ZBOT, K.GB_ZBOT + 8.0)
MM_BOLTS = [(33.0, 47.0), (33.0, -32.0), (40.2, -24.5)]       # >= 3 mm walls; chassis counterbores >= 3 mm apart     # (x, y) local, vertical
MOTOR_SCREW_DZ = K.MOTOR_HOLE_PCD / 2
CORRIDOR_R = MOTOR_SCREW_DZ + F3["head_d"] / 2 + 0.6           # 15.85: screw heads + pinion boss travel
TAB_Y = 7.0                                                    # upper-deck tab half width
TAB_Z1 = K.DECK_Z0 - K.Z_AX                                    # tab top = deck underside (local z)
TAB_BOSS_X0, TAB_BOSS_Z0 = 34.6, 26.0                          # boss toward the gearbox, above the spur cover
TAB_HOLE_X = 39.8                                              # deck screw / insert axis: 3.2 mm walls both ways
ALU_SCREWS = [(-8.0, 14.0), (14.0, -16.5), (47.0, -16.5)]      # (y, z): M3 countersunk, alu plate -> inserts in the frame
COVER_FOOT_T = 2.5


def _plate_cs():
    return G.rrect(PLATE_Y[0], PLATE_Y[1], PLATE_Z[0], PLATE_Z[1], 4.0) + G.rect(FLANGE_Y0, PLATE_Y[1], FLANGE_Z[0], FLANGE_Z[1])


def _yz(cs, x0, x1):
    return G.xf(cs.extrude(x1 - x0), G.T(x0, 0, 0) @ G._yz_to_xy())


def motor_mount(alu=False):
    """alu=False: all-printed mount. alu=True: carrier for the optional 3 mm aluminium plate (web 2 mm)."""
    cd0, cd1 = K.SLOT_CD
    xw = XT - (K.ALU_PLATE_T if alu else 0.0)                  # motor-side face of the printed web
    yz = _plate_cs()
    corridor = G.stadium((cd0, 0), (cd1, 0), CORRIDOR_R)
    web = _yz(yz, X0, xw)
    frame = _yz(yz - corridor, XF_, X0 + 0.01)
    tab = _yz(G.rect(-TAB_Y, TAB_Y, PLATE_Z[1] - 6.0, TAB_Z1), XF_, xw)           # ties into the upper deck
    tab = tab + _yz(G.rect(-TAB_Y, TAB_Y, TAB_BOSS_Z0, TAB_Z1), TAB_BOSS_X0, XF_ + 0.01)   # boss above the dust cover
    fl = [G.box(28.0, XF_ + 0.01, 24.0, PLATE_Y[1], *FLANGE_Z),
          G.box(28.0, XF_ + 0.01, FLANGE_Y0, -19.8, *FLANGE_Z)]      # spur clears this
    m = G.union([web, frame, tab] + fl)
    cuts = []
    # input-shaft bearing 2 (in the frame) and the shaft passage
    bx = K.BRG2_X_R
    cuts += [G.cylx(XF_ - 1, bx[0] + 0.01, 0, 0, K.SHOULDER_MR105 / 2), G.cylx(*bx, 0, 0, K.SEAT_MR105 / 2),
             G.cylx(bx[1] - 0.01, XT + 1, 0, 0, K.SHOULDER_MR105 / 2)]
    # motor boss / shaft obround and the two screw slots
    cuts.append(_yz(G.stadium((cd0, 0), (cd1, 0), K.MOTOR_BOSS_D / 2 + 0.5), XF_ - 1, XT + 1))
    for s in (1, -1):
        z = s * MOTOR_SCREW_DZ
        cuts.append(_yz(G.stadium((cd0, z), (cd1, z), F3["hole"] / 2), XF_ - 1, XT + 1))
    for bxy in MM_BOLTS:
        cuts.append(G.cylz(FLANGE_Z[0] - 1, FLANGE_Z[1] + 1, bxy[0], bxy[1], F3["hole"] / 2, 32))
    # upper-deck insert, vertical, in the top of the tab
    cuts.append(G.cylz(TAB_Z1 - K.INSERT_DEPTH - 2.0, TAB_Z1 + 1, TAB_HOLE_X, 0, K.INSERT_HOLE / 2, 32))
    if alu:
        for y, z in ALU_SCREWS:
            cuts.append(G.cylx(xw - K.INSERT_DEPTH, xw + 1, y, z, K.INSERT_HOLE / 2, 32))
    return G.diff(m, cuts)


def motor_mount_holes(alu=False):
    hs = [Hole("M3", (x, y, FLANGE_Z[0]), (0, 0, 1), FLANGE_Z[1] - FLANGE_Z[0], "mount to chassis") for x, y in MM_BOLTS]
    xw = XT - (K.ALU_PLATE_T if alu else 0.0)
    for s in (1, -1):
        hs.append(Hole("M3", (X0, K.SLOT_CD[0], s * MOTOR_SCREW_DZ), (1, 0, 0), xw - X0, "motor slot",
                       p2=(X0, K.SLOT_CD[1], s * MOTOR_SCREW_DZ)))
    hs.append(Hole("INS", (TAB_HOLE_X, 0, TAB_Z1), (0, 0, -1), K.INSERT_DEPTH, "upper deck insert"))
    if alu:
        hs += [Hole("INS", (xw, y, z), (-1, 0, 0), K.INSERT_DEPTH, "alu plate insert") for y, z in ALU_SCREWS]
    return hs


def alu_plate():
    """Optional 3 mm 6061 plate (local frame): same outline as the printed web, motor side."""
    cd0, cd1 = K.SLOT_CD
    cs = _plate_cs() - G.stadium((cd0, 0), (cd1, 0), K.MOTOR_BOSS_D / 2 + 0.5) - G.circ(0, 0, K.SHOULDER_MR105 / 2)
    for s in (1, -1):
        cs = cs - G.stadium((cd0, s * MOTOR_SCREW_DZ), (cd1, s * MOTOR_SCREW_DZ), F3["hole"] / 2)
    for y, z in ALU_SCREWS:
        cs = cs - G.circ(y, z, F3["hole"] / 2)
    m = _yz(cs, XT - K.ALU_PLATE_T, XT)
    return m


# ------------------------------------------------------------------ spur / pinion dust cover
COVER_X = (28.8, XF_ - 0.25)
COVER_WALL = 1.6


def dust_cover():
    """Removable tunnel over the 54T spur and every pinion position. Extruded along the shaft axis, so it
    prints standing on its edge with no support; its two feet go under two of the motor-mount nuts."""
    cd1 = K.SLOT_CD[1]
    zf = FLANGE_Z[1]
    r_sp = K.SPUR_OD / 2 + 1.5
    r_pn = 0.8 * (K.PINION_T[1] + 2) / 2 + 1.0                  # largest pinion (28T Mod 0.8) + 1.0
    y_nut = MM_BOLTS[0][1] + 3.7                                  # the left mount nut sits outside every pinion's reach
    inner = G.hull2(G.circ(0, 0, r_sp), G.circ(cd1, 0, r_pn), G.rect(-r_sp, cd1 + r_pn, zf, zf + 1.0)) \
        + G.rrect(cd1, y_nut, zf - 2.0, zf + 12.0, 2.0)
    outer = inner.offset(COVER_WALL, G._round(), 2.0, 48)
    keep = G.rect(-60, 80, zf, 60)
    shell = (outer - inner) ^ keep
    foot_l = G.rect(40.0, y_nut + 0.5, zf, zf + COVER_FOOT_T)                # inside the tunnel, bolt (33, 44)
    foot_r = G.rect(FLANGE_Y0, -r_sp - 0.5, zf, zf + COVER_FOOT_T)        # outside, bolt (33, -32)
    m = _yz(shell, *COVER_X) + _yz(foot_l, 27.2, COVER_X[1]) + _yz(foot_r, 27.2, COVER_X[1])
    cuts = [G.cylz(zf - 1, zf + COVER_FOOT_T + 1, x, y, F3["hole"] / 2, 32) for x, y in MM_BOLTS[:2]]
    x3, y3 = MM_BOLTS[2]
    cuts.append(G.cylz(zf - 1, zf + 7.5, x3, y3, 4.2, 32))                        # third mount nut
    return G.diff(m, cuts)


def dust_cover_holes():
    zf = FLANGE_Z[1]
    return [Hole("M3", (x, y, zf), (0, 0, 1), COVER_FOOT_T, "cover foot") for x, y in MM_BOLTS[:2]]


# ------------------------------------------------------------------ registration
def _xf_holes(hs, M):
    out = []
    for h in hs:
        out.append(Hole(h.size, tuple(G.P(M, h.p)), tuple(G.V(M, h.d)), h.L, h.label,
                        None if h.p2 is None else tuple(G.P(M, h.p2))))
    return out


def build(car):
    for front in (True, False):
        M = gb_to_world(front)
        tag = "F" if front else "R"
        where = "front" if front else "rear"
        low = G.xf(gb_lower(front), M)
        cap = G.xf(gb_cap(front), M)
        car.add_part(Part(f"GB_LOWER_{tag}", f"Gearbox lower, {where}", 3, "PAHT-CF", low,
                          _xf_holes(gb_holes(front, False), M), np.eye(4),
                          "Bottom face (-Z, the face that sits on the chassis) down",
                          [Inst(f"GB_LOWER_{tag}", np.eye(4), "CHASSIS")],
                          "All bores open upward in this orientation: no supports."))
        car.add_part(Part(f"GB_CAP_{tag}", f"Gearbox cap, {where}", 3, "PAHT-CF", cap,
                          _xf_holes(gb_holes(front, True), M), np.eye(4),
                          "Split face (-Z, the flat face with the half-bores) down",
                          [Inst(f"GB_CAP_{tag}", np.eye(4), "CHASSIS")],
                          "Bores are 45-degree teardrops; the diff chamber ends in a 14 mm flat bridge."))
    Mr = gb_to_world(False)
    car.add_part(Part("MOTOR_MOUNT", "Adjustable 3650 motor mount (16T-28T, 32P / Mod 0.8), 10 mm framed section", 3, "PAHT-CF",
                      G.xf(motor_mount(), Mr), _xf_holes(motor_mount_holes(), Mr), G.Ry(90),
                      "Motor face (+X, the flat face the motor bolts against) down",
                      [Inst("MOTOR_MOUNT", np.eye(4), "CHASSIS")],
                      "Slots give a motor-axis travel of %.2f-%.2f mm from the input shaft. Top tab bolts to the upper deck." % K.SLOT_CD))
    car.add_part(Part("DUST_COVER", "Spur / pinion dust cover (removable)", 3, "PAHT-CF",
                      G.xf(dust_cover(), Mr), _xf_holes(dust_cover_holes(), Mr), G.Ry(90),
                      "Motor-side edge (+X) down: the tunnel stands on its edge",
                      [Inst("DUST_COVER", np.eye(4), "CHASSIS")],
                      "Held by two of the motor-mount nuts; lift off to change the pinion."))
    # optional aluminium-plate variant: not part of the printed set, checked and exported separately
    car.data["alu_variant"] = dict(
        mount=Part("MOTOR_MOUNT_AL", "Motor mount carrier for the optional 3 mm aluminium plate", 3, "PAHT-CF",
                   G.xf(motor_mount(True), Mr), _xf_holes(motor_mount_holes(True), Mr), G.Ry(90),
                   "Motor-side face (+X) down", [Inst("MOTOR_MOUNT_AL", np.eye(4), "CHASSIS")],
                   "Print INSTEAD of MOTOR_MOUNT when using the CNC plate."),
        plate=G.xf(alu_plate(), Mr), Mr=Mr,
        screws=[(tuple(G.P(Mr, (XT, y, z))), tuple(G.V(Mr, (-1, 0, 0)))) for y, z in ALU_SCREWS])
    # ---------------- fasteners
    zh = K.RIDE + F3["cb_h"]                      # head bearing face in the chassis counterbore
    for front in (True, False):
        M = gb_to_world(front)
        tag = "F" if front else "R"
        for i, (cx, cy) in enumerate(K.GB_COLS):
            outer = cx < 0
            ztop = K.Z_AX + K.CAP_PAD_T + (5.0 if outer else 0.0)
            p = G.P(M, (cx, cy, 0))
            if outer:
                car.add_fast(f"GB{tag} through-bolt outer {i}", "M3", (p[0], p[1], zh), (0, 0, 1),
                             ztop - zh, "CHASSIS", f"chassis + GB {where_of(front)} + shock tower")
            else:                             # the inner pair screws into the upper-deck standoffs instead of a nut
                car.add_fast(f"GB{tag} through-bolt inner {i}", "M3", (p[0], p[1], zh), (0, 0, 1),
                             ztop - zh, "CHASSIS", f"chassis + GB {where_of(front)} + deck standoff", nut="thread",
                             kit="deck", engage=(4.0, 12.0))
    for i, (x, y) in enumerate(MM_BOLTS):
        p = G.P(Mr, (x, y, 0))
        foot = COVER_FOOT_T if i < 2 else 0.0
        car.add_fast("Motor mount to chassis" + (" + dust cover" if foot else ""), "M3", (p[0], p[1], zh), (0, 0, 1),
                     K.Z_AX + FLANGE_Z[1] + foot - zh, "CHASSIS", "chassis + motor mount" + (" + cover foot" if foot else ""))
    car.data["motor_screw_grip"] = XT - X0


def where_of(front):
    return "front" if front else "rear"
