"""Module 4: front aero splitter, rear wing + stays (PAHT-CF) and TPU 95A impact bumpers."""

import math

import numpy as np

from . import geo as G
from . import params as K
from .m1_chassis import BUMPER_F_BOLTS, BUMPER_R_BOLTS, SPLITTER_BOLTS, Z1
from .m2_suspension import TOWER_STAY_HOLES
from .kin import gb_to_world
from .reg import Hole, Inst, Part

F3 = K.FAST["M3"]
HOLE_R = F3["hole"] / 2

# ------------------------------------------------------------------ splitter
SPL_X0 = 163.5                         # clears the front gearbox column bosses
SPL_Z = (Z1, Z1 + K.SPLITTER_T)
CHIN = (K.SPLITTER_X[1] - 5.0, K.SPLITTER_X[1], Z1 - 3.0)     # chin lip x range and bottom z


def splitter():
    x1 = K.SPLITTER_X[1]
    w = K.SPLITTER_HALF_W
    plan = G.poly([(SPL_X0, -38.0), (SPL_X0, 38.0), (176.0, 38.0), (192.0, w), (x1 - 4.0, w), (x1, w - 4.0),
                   (x1, -(w - 4.0)), (x1 - 4.0, -w), (192.0, -w), (176.0, -38.0)])
    plate = G.ext(plan, *SPL_Z)
    chin = G.ext(plan ^ G.rect(CHIN[0], CHIN[1], -w, w), CHIN[2], SPL_Z[0] + 0.01)
    fences = [G.ext(plan ^ G.rect(192.0, x1, s * (w - 3.0) if s > 0 else -w, w if s > 0 else -(w - 3.0)), CHIN[2], SPL_Z[0] + 0.01)
              for s in (1, -1)]
    m = G.union([plate, chin] + fences)
    bolts = SPLITTER_BOLTS + BUMPER_F_BOLTS
    m = G.diff(m, [G.cylz(SPL_Z[0] - 1, SPL_Z[1] + 1, x, y, HOLE_R, 32) for x, y in bolts])
    holes = [Hole("M3", (x, y, SPL_Z[0]), (0, 0, 1), K.SPLITTER_T, "splitter") for x, y in bolts]
    return m, holes


# ------------------------------------------------------------------ bumpers (TPU 95A)
BUMP_WALL = 5.0
NUT_POCKET_D = 6.0


def _bumper_plan(front):
    s = 1 if front else -1
    xa, xb = (K.BUMPER_F_X if front else (-K.BUMPER_R_X[1], -K.BUMPER_R_X[0]))
    cs = G.hull2(G.rect(xa, xa + 4.0, -72.0, 72.0), G.circ(xb - 10.0, 58.0, 10.0), G.circ(xb - 10.0, -58.0, 10.0),
                 G.rect(xb - 4.0, xb, -42.0, 42.0))
    if not front:
        cs = cs.mirror([1, 0])
    return cs


def bumper(front):
    z0 = SPL_Z[1] if front else Z1
    z1 = z0 + K.BUMPER_H
    plan = _bumper_plan(front)
    bolts = BUMPER_F_BOLTS if front else BUMPER_R_BOLTS
    inner = plan.offset(-BUMP_WALL, G._round(), 2.0, 32)
    for x, y in bolts:
        inner = inner - G.circ(x, y, 8.0)
    m = G.ext(plan, z0, z1) - G.ext(inner, z0 + BUMP_WALL, z1 + 1)
    cuts = []
    for x, y in bolts:
        cuts.append(G.cylz(z0 - 1, z1 + 1, x, y, HOLE_R, 32))
        cuts.append(G.hexprism((x, y, z1 - NUT_POCKET_D), (x, y, z1 + 1), F3["pocket_af"]))
    m = G.diff(m, cuts)
    holes = [Hole("M3", (x, y, z0), (0, 0, 1), K.BUMPER_H - NUT_POCKET_D, "bumper") for x, y in bolts]
    return m, holes, z1 - NUT_POCKET_D


# ------------------------------------------------------------------ rear wing
def wing_frame():
    """Wing frame: u along the chord from the LE (0) to the TE (c), v = normal (up), y = span.
    The flat upper face is v = 0; the trailing edge top sits at (WING_X_TE, WING_Z)."""
    a = math.radians(K.WING_AOA)
    d = np.array([-math.cos(a), 0.0, math.sin(a)])      # LE -> TE (rearward, rising: leading edge down)
    n = np.array([math.sin(a), 0.0, math.cos(a)])
    te = np.array([K.WING_X_TE, 0.0, K.WING_Z])
    le = te - d * K.WING_CHORD
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = d, [0, 1.0, 0], n, le
    return M, n


def airfoil(c=K.WING_CHORD, t=0.12, n=60):
    """Flat-top section: v = 0 on top, thickness below (NACA 4-digit distribution, 0.8 mm TE)."""
    xs = [c * (1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    bot = []
    for x in xs:
        r = x / c
        yt = 5 * t * (0.2969 * math.sqrt(r) - 0.1260 * r - 0.3516 * r * r + 0.2843 * r ** 3 - 0.1036 * r ** 4) * c
        bot.append((x, -(2 * yt + 0.8 * r)))
    pts = [(c, 0.0), (0.0, 0.0)] + bot[1:]
    return G.poly(pts)


FIN_Y = (8.0, 20.0)                  # wing fins and stays (each side, mirrored)
STAY_X = (K.XR + K.TOWER_X[0] - 8.0, K.XR + K.TOWER_X[0])       # stay plate against the tower's outer face
FIN_X = (STAY_X[1] + 0.2, STAY_X[1] + 8.2)
FIN_Z0 = 96.0
STAY_Z = (60.0, 114.0)
WING_BOLT_Z = (101.0, 108.0)               # 7 mm apart: two M3 nuts (6.35 across corners) clear


def wing():
    M, n = wing_frame()
    sec = airfoil()
    half = K.WING_SPAN / 2
    body = G.xf(G.xf(sec.extrude(2 * half), G.T(0, -half, 0) @ G._xz_to_xy()), M)
    plates = []
    # endplates (below the flat face only, so the wing prints flat-face-down)
    ep = G.rrect(-4.0, K.WING_CHORD + 3.0, -17.0, 0.0, 3.0)
    for s in (1, -1):
        y0 = s * half - (2.5 if s > 0 else 0.0)
        plates.append(G.xf(G.xf(ep.extrude(2.5), G.T(0, y0, 0) @ G._xz_to_xy()), M))
    # mounting fins: vertical plates hanging under the wing, bolted to the stays along x
    fins = []
    for s in (1, -1):
        y0, y1 = sorted((s * FIN_Y[0], s * FIN_Y[1]))
        fin = G.box(FIN_X[0], FIN_X[1], y0, y1, FIN_Z0, K.WING_Z + 1)
        top = G.xf(G.box(-50, 50, -200, 200, -40, 0.0), M)       # keep below the flat face
        fins.append(fin ^ top)
    m = G.union([body] + plates + fins)
    cuts = []
    for s in (1, -1):
        for z in WING_BOLT_Z:
            cuts.append(G.cylx(FIN_X[0] - 1, FIN_X[1] + 1, s * sum(FIN_Y) / 2, z, HOLE_R, 32))
    m = G.diff(m, cuts)
    holes = [Hole("M3", (FIN_X[0], s * sum(FIN_Y) / 2, z), (1, 0, 0), FIN_X[1] - FIN_X[0], "wing fin") for s in (1, -1)
             for z in WING_BOLT_Z]
    return m, holes, n


def stay():
    y0, y1 = FIN_Y
    m = G.box(STAY_X[0], STAY_X[1], y0, y1, *STAY_Z)
    yc = sum(FIN_Y) / 2
    Mr = gb_to_world(False)
    tower_pts = [G.P(Mr, (K.TOWER_X[0], y, z)) for y, z in TOWER_STAY_HOLES if y > 0]
    cuts = [G.cylx(STAY_X[0] - 1, STAY_X[1] + 1, p[1], p[2], HOLE_R, 32) for p in tower_pts]
    cuts += [G.cylx(STAY_X[0] - 1, STAY_X[1] + 1, yc, z, HOLE_R, 32) for z in WING_BOLT_Z]
    m = G.diff(m, cuts)
    holes = [Hole("M3", (STAY_X[0], p[1], p[2]), (1, 0, 0), STAY_X[1] - STAY_X[0], "stay to tower") for p in tower_pts]
    holes += [Hole("M3", (STAY_X[0], yc, z), (1, 0, 0), STAY_X[1] - STAY_X[0], "stay to wing") for z in WING_BOLT_Z]
    return m, holes, tower_pts


def build(car):
    I = np.eye(4)
    sp, sp_h = splitter()
    car.add_part(Part("SPLITTER", "Front aero splitter with chin lip and side fences (sacrificial, flexible)", 4, "TPU 95A", sp, sp_h, G.Rx(180),
                      "Top face (+Z, flat) down: chin lip and fences point up", [Inst("SPLITTER", I, "CHASSIS")]))
    for front in (True, False):
        bm, bm_h, z_nut = bumper(front)
        key = "BUMPER_F" if front else "BUMPER_R"
        car.add_part(Part(key, f"{'Front' if front else 'Rear'} impact bumper", 4, "TPU 95A", bm, bm_h, I,
                          "Bottom face (-Z) down", [Inst(key, I, "CHASSIS")],
                          "Hollow (5 mm walls) so it crushes; nylocks sit in hex pockets in the top."))
        car.data["bumper_nut_z_" + ("F" if front else "R")] = z_nut
    wg, wg_h, n = wing()
    car.add_part(Part("WING", "Rear wing, inverted flat-top section, 6 deg, endplates", 4, "PAHT-CF", wg, wg_h,
                      G.face_down(n), "Flat upper face down (endplates and fins point up)", [Inst("WING", I, "CHASSIS")]))
    st, st_h, tower_pts = stay()
    yc = sum(FIN_Y) / 2
    car.add_part(Part("WING_STAY", "Wing stay (x2, identical)", 4, "PAHT-CF", st, st_h, G.Ry(90),
                      "Large flat side (+X, the face against the tower) down",
                      [Inst("WING_STAY_L", I, "CHASSIS"), Inst("WING_STAY_R", G.T(0, -2 * yc, 0), "CHASSIS")]))
    # ---------------- fasteners
    zh = K.RIDE + F3["cb_h"]
    for x, y in SPLITTER_BOLTS:
        car.add_fast("Splitter to chassis", "M3", (x, y, zh), (0, 0, 1), SPL_Z[1] - zh, "CHASSIS", "chassis + splitter")
    for x, y in BUMPER_F_BOLTS:
        car.add_fast("Front bumper", "M3", (x, y, zh), (0, 0, 1), car.data["bumper_nut_z_F"] - zh, "CHASSIS",
                     "chassis + splitter + TPU bumper (nylock in top pocket)")
    for x, y in BUMPER_R_BOLTS:
        car.add_fast("Rear bumper", "M3", (x, y, zh), (0, 0, 1), car.data["bumper_nut_z_R"] - zh, "CHASSIS",
                     "chassis + TPU bumper (nylock in top pocket)")
    for s in (1, -1):
        for p in tower_pts:
            car.add_fast("Wing stay to tower", "M3", (STAY_X[0], s * p[1], p[2]), (1, 0, 0),
                         K.TOWER_X[1] - K.TOWER_X[0] + STAY_X[1] - STAY_X[0], "CHASSIS", "stay + rear tower")
        for z in WING_BOLT_Z:
            car.add_fast("Wing to stay", "M3", (STAY_X[0], s * yc, z), (1, 0, 0), FIN_X[1] - STAY_X[0], "CHASSIS",
                         "stay + wing fin")
