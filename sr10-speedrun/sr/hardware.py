"""Purchased parts as exact outer envelopes (inner detail simplified).

Items in one *kit* may touch or overlap each other (a gear mesh, a shaft in a bearing, a ball in
its rod end). Every other pair, and every printed part against everything, must not overlap.
"""

import math

import numpy as np

from . import geo as G
from . import params as K
from .kin import CORNERS, gb_to_world, steer_geometry
from .reg import Hw, TwoPoint

F3 = K.FAST["M3"]
F4 = K.FAST["M4"]


def module_od(n, m):
    return (n + 2) * m


PINION_CONFIGS = {                      # name -> (teeth, module, centre distance)
    "16T 32P (min slot)": (16, K.GEAR_MOD, K.centre_distance(16, K.GEAR_MOD)),
    "24T 32P (static)": (24, K.GEAR_MOD, K.centre_distance(24, K.GEAR_MOD)),
    "28T Mod0.8 (max slot)": (28, 0.8, K.centre_distance(28, 0.8)),
}
STATIC_PINION = "24T 32P (static)"


# ------------------------------------------------------------------ envelope builders
def ring_y(y0, y1, r_in, r_out):
    return G.cyly(y0, y1, 0, 0, r_out) - G.cyly(y0 - 0.01, y1 + 0.01, 0, 0, r_in)


def ring_x(x0, x1, r_in, r_out, y=0.0, z=0.0):
    return G.cylx(x0, x1, y, z, r_out) - G.cylx(x0 - 0.01, x1 + 0.01, y, z, r_in)


def shock(a, b):
    """70 mm shock between eye centres a (lower) and b (upper); pins along world x."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    u = (b - a) / L
    ex = np.array([1.0, 0, 0])
    hw = K.SHOCK_EYE_W / 2
    parts = []
    for c in (a, b):
        parts.append(G.cyl(c - ex * hw, c + ex * hw, K.SHOCK_EYE_OD / 2, 32) - G.cyl(c - ex * (hw + 1), c + ex * (hw + 1), 1.5, 24))
    parts.append(G.cyl(a + u * 4.0, a + u * 7.0, 1.6, 24))
    parts.append(G.cyl(a + u * 7.0, b - u * 14.0, K.SHOCK_SPRING_D / 2, 48))
    parts.append(G.cyl(b - u * 14.0, b - u * 8.0, K.SHOCK_BODY_D / 2, 48))
    parts.append(G.cyl(b - u * 8.0, b - u * 4.2, 3.0, 24))
    return G.union(parts)


def rod_link(a, b, r_end=5.0, r_rod=2.5):
    """Turnbuckle with plastic rod ends on 6.8 mm balls (envelope: spheres + rod)."""
    return G.union([G.sphere(a, r_end, 32), G.sphere(b, r_end, 32), G.cyl(a, b, r_rod, 24)])


STUD_THREAD = 6.0          # M3 x 6 ball stud, screwed into a heat-set insert or a tapped horn


def insert(p, n):
    """Brass heat-set insert, flush at p, body along n. Drawn at the pocket bore (the knurls melt into
    the wall), so it never overlaps the printed part; the screw runs inside its 3.0 bore."""
    p, n = np.asarray(p, float), np.asarray(n, float) / np.linalg.norm(n)
    return G.cyl(p, p + n * K.INSERT_L, K.INSERT_HOLE / 2 - 0.02, 24) - G.cyl(p - n, p + n * (K.INSERT_L + 1), 1.5, 16)


def ball_stud(c, n, t, nut=True):
    """M3 ball stud: 6.8 ball at c, collar/neck toward the mounting face 5.5 below along -n.
    nut=True: thread through a part of thickness t with a nylock on the far side.
    nut=False: M3 x 6 thread into a heat-set insert / tapped hole (no nut)."""
    c, n = np.asarray(c, float), np.asarray(n, float) / np.linalg.norm(n)
    s0 = c - n * 5.5                        # mounting face
    L = (t + 4.0 + 1.5) if nut else STUD_THREAD
    parts = [G.sphere(c, 3.4, 32), G.cyl(s0, c, 3.2, 24), G.cyl(s0 - n * L, s0, 1.45, 16)]
    if nut:
        n0 = s0 - n * t
        parts.append(G.hexprism(n0 - n * F3["nut_h"], n0, F3["nut_af"]) - G.cyl(n0 - n * 5, n0 + n, 1.4, 16))
    return G.union(parts)


def cvd_shaft(a, b):
    return G.cyl(a, b, K.CVD_SHAFT_D / 2, 24)


def centre_shaft(a, b):
    return G.cyl(a, b, K.CENTER_SHAFT_D / 2, 24)


# ------------------------------------------------------------------ gearboxes
def gb_hw(front, pinion=STATIC_PINION):
    M = gb_to_world(front)
    tag = "F" if front else "R"
    kit = "gb" + tag
    out = []

    def add(name, shape, bom="", color="steel", body="CHASSIS", k=kit):
        out.append(Hw(name, G.xf(shape, M), body, k, bom, color))

    yb0, yb1 = K.DIFF_BRG_Y - 2, K.DIFF_BRG_Y + 2
    diff = G.union([G.cyly(-17.8, 17.8, 0, 0, K.DIFF_CASE_D / 2), G.cyly(K.RING_Y[0], K.RING_Y[1], 0, 0, K.RING_OD / 2),
                    G.cyly(-yb1, yb1, 0, 0, 5.0), G.cyly(yb1 - 0.01, K.OUTDRIVE_Y[1], 0, 0, K.OUTDRIVE_D / 2),
                    G.cyly(-K.OUTDRIVE_Y[1], -yb1 + 0.01, 0, 0, K.OUTDRIVE_D / 2)])
    whL, whR = ("FL", "FR") if front else ("RL", "RR")
    add(f"Diff {tag} (42T ring, outdrives)", diff, "diff", "alu", k=f"{kit}|wh{whL}|wh{whR}")
    for s in (1, -1):
        add(f"6700 diff bearing {tag}{'+' if s > 0 else '-'}", ring_y(min(s * yb0, s * yb1), max(s * yb0, s * yb1), 5.0, 7.5), "6700")
    nose_end = K.NOSE_END_F if front else K.NOSE_END_R
    cup = K.CUP_X_F if front else K.CUP_X_R
    add(f"Bevel pinion 15T {tag}", G.cylx(*K.BEVEL_PINION_X, 0, 0, K.BEVEL_PINION_OD / 2), "pinion15", "steel")
    add(f"Input shaft {tag}", G.cylx(10.0, cup[1], 0, 0, K.AXLE_D / 2), "inshaft", "steel")
    seats = [K.BRG1_X] + ([K.BRG2_X_F] if front else [K.BRG2_X_R])
    for i, (x0, x1) in enumerate(seats):
        add(f"MR105 input {tag}{i}", ring_x(x0, x1, 2.5, 5.0), "MR105")
    add(f"Input cup {tag}", G.cylx(cup[0], cup[1], 0, 0, K.CUP_D / 2), "cup", "steel", k=kit + "|cs")
    for cx, cy in K.GB_COLS:                 # upper-deck standoffs on the inner through-bolts
        if cx > 0:
            so = G.hexprism((cx, cy, K.CAP_PAD_T), (cx, cy, K.CAP_PAD_T + K.STANDOFF_L), K.STANDOFF_AF) \
                - G.cylz(K.CAP_PAD_T - 1, K.CAP_PAD_T + K.STANDOFF_L + 1, cx, cy, 1.5, 16)
            add(f"Deck standoff M3x30 {tag}{'+' if cy > 0 else '-'}", so, "standoff", "alu", k="deck")
    if not front:
        n, m, cd = PINION_CONFIGS[pinion]
        add("Spur 54T 32P + adapter hub", G.union([G.cylx(K.SPUR_X - K.SPUR_FACE / 2, K.SPUR_X + K.SPUR_FACE / 2, 0, 0, K.SPUR_OD / 2),
                                                 G.cylx(K.SPUR_HUB[0], K.SPUR_HUB[1], 0, 0, K.SPUR_HUB[2] / 2)]),
            "spur", "steel")
        xf_ = K.MOTOR_PLATE_X0 + K.MOTOR_PLATE_T            # motor face
        bx1 = K.MOTOR_PLATE_X0 - 0.5                        # set-screw boss faces the motor
        px1 = bx1 - K.PINION_BOSS[0]                        # teeth: in line with the spur
        motor = G.union([G.cylx(xf_, xf_ + K.MOTOR_L, cd, 0, K.MOTOR_D / 2),
                         G.cylx(xf_ - 1.5, xf_ + 0.01, cd, 0, K.MOTOR_BOSS_D / 2),
                         G.cylx(xf_ - K.MOTOR_SHAFT_L, xf_, cd, 0, K.MOTOR_SHAFT_D / 2, 24)])
        add("3650 motor", motor, "motor", "motor")
        add(f"Pinion {n}T", G.union([G.cylx(px1 - K.PINION_FACE, px1, cd, 0, module_od(n, m) / 2),
                                     G.cylx(px1 - 0.01, bx1, cd, 0, K.PINION_BOSS[1] / 2)]), f"pinion{n}", "steel")
    return out


def motor_screws(car, pinion=STATIC_PINION):
    n, m, cd = PINION_CONFIGS[pinion]
    M = gb_to_world(False)
    x_head = K.MOTOR_PLATE_X0                    # heads sit proud beside the pinion boss (no counterbore)
    fs = []
    for s in (1, -1):
        p = G.P(M, (x_head, cd, s * K.MOTOR_HOLE_PCD / 2))
        f = car.add_fast("Motor to mount", "M3", p, (1, 0, 0), K.MOTOR_PLATE_X0 + K.MOTOR_PLATE_T - x_head, "CHASSIS",
                         "motor mount + 3650 motor (threaded)", nut="thread", kit="gbR")
        fs.append(f)
    return fs


# ------------------------------------------------------------------ corners
def corner_hw(cr):
    """Wheel, tyre, axle, hub, nut, bearings; all on the knuckle / carrier body (wheel frame)."""
    c = cr.name
    body = "KN_" + c
    kit = "wh" + c
    Mh = cr.Mh
    out = []

    def add(name, shape, bom="", color="steel"):
        out.append(Hw(name, G.xf(shape, Mh), body, kit, bom, color))

    hw_ = K.TIRE_W / 2
    tyre = G.cyly(-hw_, hw_, 0, 0, K.TIRE_OD / 2, 96) - G.cyly(-hw_ - 1, hw_ + 1, 0, 0, K.RIM_OD / 2, 96)
    rim = G.cyly(-hw_, hw_, 0, 0, K.RIM_OD / 2, 96) - G.cyly(-hw_ - 1, K.WHEEL_FACE_Y, 0, 0, K.RIM_ID / 2, 96) \
        - G.cyly(K.WHEEL_FACE_Y - 1, hw_ + 1, 0, 0, 2.6, 24)
    add(f"Tyre {c}", tyre, "tyre", "tyre")
    add(f"Wheel {c}", rim, "wheel", "wheel")
    y0 = K.KP_Y - 5.0
    axle = G.union([G.cyly(y0, K.BRG_W_IN[0] - 0.5, 0, 0, K.CVD_JOINT_D / 2),
                    G.cyly(K.BRG_W_IN[0] - 0.51, K.WHEEL_FACE_Y + K.HEX_L + 4.0, 0, 0, K.AXLE_D / 2, 24)])
    add(f"CVD axle {c}", axle, "cvd", "steel")
    hexhub = G.hexprism((0, K.WHEEL_FACE_Y, 0), (0, K.WHEEL_FACE_Y + K.HEX_L, 0), K.HEX_AF, 30) \
        - G.cyly(K.WHEEL_FACE_Y - 1, K.WHEEL_FACE_Y + K.HEX_L + 1, 0, 0, 2.5, 24)
    add(f"12 mm hex hub {c}", hexhub, "hex", "alu")
    y1 = K.WHEEL_FACE_Y + K.HEX_L
    add(f"M4 wheel nut {c}", G.hexprism((0, y1, 0), (0, y1 + F4["nut_h"], 0), F4["nut_af"]) - G.cyly(y1 - 1, y1 + 6, 0, 0, 2.0, 16),
        "wheelnut", "steel")
    for i, (a, b) in enumerate((K.BRG_W_IN, K.BRG_W_OUT)):
        add(f"MR105 hub {c}{i}", ring_y(a, b, 2.5, 5.0), "MR105")
    return out


def build(car, corners, pinion=STATIC_PINION):
    for front in (True, False):
        car.hw += gb_hw(front, pinion)
    motor_screws(car, pinion)
    # centre shaft (universal joints in the cups)
    a = G.P(gb_to_world(False), (K.CUP_X_R[1] - 4.0, 0, 0))
    b = G.P(gb_to_world(True), (K.CUP_X_F[1] - 4.0, 0, 0))
    car.hw.append(Hw("Centre driveshaft", centre_shaft(a, b), "CHASSIS", "gbF|gbR|cs", "cshaft", "steel"))
    car.data["centre_shaft_len"] = float(np.linalg.norm(b - a))
    for c in CORNERS:
        cr = corners[c]
        car.hw += corner_hw(cr)
        gb = "gbF" if cr.front else "gbR"
        car.two.append(TwoPoint(f"CVD shaft {c}", "CHASSIS", cr.cvd_in, "KN_" + c, cr.cvd_out, cvd_shaft,
                                f"{gb}|wh{c}", "cvdshaft", "steel"))
        car.two.append(TwoPoint(f"Shock {c}", "LA_" + c, cr.shock_lo, "CHASSIS", cr.shock_up, shock,
                                "sh" + c, "shock", "shock"))
    # ---------------- steering hardware
    g = steer_geometry(corners)
    for side, s in (("L", 1), ("R", -1)):
        cr = corners["F" + side]
        n_kn = G.V(cr.Mw, (0, 0, 1))
        car.hw.append(Hw(f"Ball stud knuckle F{side}", ball_stud(cr.kn_ball, n_kn, 0, nut=False), "KN_F" + side, "tr" + side, "ballstud"))
        car.hw.append(Hw(f"Insert knuckle arm F{side}", insert(cr.kn_ball - n_kn * (5.5 + K.DL_BOSS_T), n_kn), "KN_F" + side,
                         "tr" + side, "insert", "brass"))
        car.hw.append(Hw(f"Ball stud bellcrank tie rod {side}", ball_stud(g["tr_" + side], (0, 0, -1), 0, nut=False),
                         "BC_" + side, "tr" + side, "ballstud"))
        car.hw.append(Hw(f"Insert bellcrank {side}", insert(g["tr_" + side] + np.array([0, 0, 5.5 + K.DL_BOSS_T]), (0, 0, -1)),
                         "BC_" + side, "tr" + side, "insert", "brass"))
        car.two.append(TwoPoint(f"Tie rod F{side}", "BC_" + side, g["tr_" + side], "KN_F" + side, cr.kn_ball, rod_link,
                                "tr" + side, "tierod", "alu"))
    car.hw.append(Hw("Ball stud drag link (servo link)", ball_stud(g["sv_L"], (0, 0, 1), 0, nut=False), "DL", "sv", "ballstud"))
    car.hw.append(Hw("Insert drag link", insert(g["sv_L"] - np.array([0, 0, 5.5 + K.DL_BOSS_T]), (0, 0, 1)), "DL", "sv", "insert", "brass"))
    car.hw.append(Hw("Ball stud servo horn", ball_stud(g["horn_ball"], (0, 0, 1), 0, nut=False), "HORN", "sv|servo", "ballstud"))
    car.two.append(TwoPoint("Servo link", "HORN", g["horn_ball"], "DL", g["sv_L"], rod_link, "sv", "servolink", "alu"))
    # ---------------- servo, horn
    sx0, sy = K.SERVO_POS
    L, W, H = K.SERVO
    z0 = K.SERVO_Z0
    xm = sx0 + L / 2
    ear_x = (xm - K.SERVO_EAR_L / 2, xm + K.SERVO_EAR_L / 2)
    ez = z0 + K.SERVO_EAR_Z
    servo = G.union([G.box(sx0, sx0 + L, sy - W / 2, sy + W / 2, z0, z0 + H),
                     G.box(ear_x[0], ear_x[1], sy - W / 2, sy + W / 2, ez, ez + K.SERVO_EAR_T),
                     G.cylz(z0 + H - 0.01, z0 + H + K.SERVO_SPLINE_H, g["servo_out"][0], sy, 3.0, 32)])
    hx = (K.SERVO_EAR_PITCH[0] / 2, K.SERVO_EAR_PITCH[1] / 2)
    for dx in (-hx[0], hx[0]):
        for dy in (-hx[1], hx[1]):
            servo = servo - G.cylz(ez - 1, ez + K.SERVO_EAR_T + 1, xm + dx, sy + dy, F3["hole"] / 2, 24)
    car.hw.append(Hw("Steering servo 20 kg", servo, "CHASSIS", "servo", "servo", "servo"))
    out = g["servo_out"]
    zt = out[2]
    horn = G.hull([G.cylz(zt, zt + K.HORN_T, out[0], out[1], 5.0, 32),
                   G.cylz(zt, zt + K.HORN_T, g["horn_ball"][0], g["horn_ball"][1], 3.5, 32)]) \
        - G.cylz(zt - 1, zt + K.HORN_T + 1, g["horn_ball"][0], g["horn_ball"][1], 1.6, 16)
    car.hw.append(Hw("Servo horn (alloy, 25T)", horn, "HORN", "servo|sv", "horn", "alu"))
    car.data["servo_ears"] = [(xm + dx, sy + dy) for dx in (-hx[0], hx[0]) for dy in (-hx[1], hx[1])]
    car.data["servo_ear_z"] = ez
    # ---------------- battery, ESC, receiver
    bx0 = K.BATT_X0
    by0, by1 = -12.0 - K.BATT[1], -12.0
    car.data["batt_box"] = (bx0, bx0 + K.BATT[0], by0, by1)
    tray_top = K.Z_CH_TOP + 4.0
    car.hw.append(Hw("LiPo 3S 5000", G.box(bx0, bx0 + K.BATT[0], by0, by1, tray_top, tray_top + K.BATT[2]), "CHASSIS",
                     "batt", "battery", "battery"))
    for i, sx in enumerate(K.STRAP_X):
        car.hw.append(Hw(f"Battery strap {i + 1}", strap(sx, by0, by1, tray_top), "CHASSIS", "batt", "strap", "strap"))
    deck_top = K.Z_CH_TOP + 3.0
    # bay is 45 (x) by 55 (y); the ESC lies with its 50 mm side across the car
    ex0 = K.ESC_X0 + (K.ESC_BAY[1] - K.ESC_ENV[1]) / 2
    ey0 = K.ESC_Y0 + (K.ESC_BAY[0] - K.ESC_ENV[0]) / 2
    esc = G.box(ex0, ex0 + K.ESC_ENV[1], ey0, ey0 + K.ESC_ENV[0], deck_top, deck_top + K.ESC_ENV[2])
    car.hw.append(Hw("ESC 80-120 A with fan", esc, "CHASSIS", "esc", "esc", "esc"))
    air = G.box(ex0, ex0 + K.ESC_ENV[1], ey0, ey0 + K.ESC_ENV[0], deck_top + K.ESC_ENV[2], deck_top + K.ESC_ENV[2] + K.ESC_AIR)
    car.hw.append(Hw("ESC fan air (keep clear)", air, "CHASSIS", "esc", "", "air"))
    rx0, ry0 = K.RX_POS
    rz0 = K.Z_CH_TOP + RX_PAD_T
    car.hw.append(Hw("Receiver", G.box(rx0, rx0 + K.RX_ENV[0], ry0, ry0 + K.RX_ENV[1], rz0, rz0 + K.RX_ENV[2]), "CHASSIS",
                     "rx", "rx", "esc"))
    car.data["deck_top"] = deck_top
    car.data["tray_top"] = tray_top


STRAP_T = 1.0
RX_PAD_T = 1.5
STRAP_SLOT_IN = (-11.5, -8.5)
STRAP_SLOT_OUT = (-63.5, -60.5)


def strap(xc, by0, by1, tray_top):
    """Hook-and-loop strap: over the battery, down both sides, through the tray/chassis slots and
    back under the chassis in a 1.5 mm channel."""
    x0, x1 = xc - K.STRAP_W / 2, xc + K.STRAP_W / 2
    t = STRAP_T
    ztop = tray_top + K.BATT[2]
    yo = sum(STRAP_SLOT_OUT) / 2
    yi = sum(STRAP_SLOT_IN) / 2
    zb = K.RIDE + 0.2
    parts = [G.box(x0, x1, yo - t / 2, yi + t / 2, ztop, ztop + t),                 # over the top
             G.box(x0, x1, yo - t / 2, yo + t / 2, zb, ztop + t),                   # outer side, through slot
             G.box(x0, x1, yi - t / 2, yi + t / 2, zb, ztop + t),                   # inner side, through slot
             G.box(x0, x1, yo - t / 2, yi + t / 2, zb, zb + t)]                     # under the chassis
    return G.union(parts)
