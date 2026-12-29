"""Intake set of the new looks: one cast manifold with 8 free runners, lid, throttle body, fuel rails, valley cover.

    python3.13 v2/looks/intake3.py                 # build everything: asm/, print/, reg/intake.json (about half a minute)
    python3.13 v2/looks/intake3.py --draft         # coarse casting, for a quick look

How it prints is the idea of the design. The manifold stands on its two flanges the way it sits on the engine, and
nothing on it hangs over more than 45 degrees, so it needs NO supports although the runners are free:
  - the flanges lie on the heads' 45 degree valley faces; their lower edges are cut flat and are the feet
  - the plenum has no floor but a keel like a boat (45 degrees), standing on a thin rib in the middle
  - each runner is round on top and V-shaped underneath, with a thin web below it down to its flange (real castings
    have such webs too); the web sits 11 mm back in the shadow
  - the plenum is open on top; the lid closes it along the parting line you see on a real one
All faces you see are upright walls or look up. Bank B is bank A moved forward by BANK_OFFSET, as on the heads.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import spec as S  # noqa: E402
from intake3_tools import (R2, Grid, box, cyl, disc, frame, hexagon, join, nearest, on_bank, plate, r_inter, r_union,  # noqa: E402
                           rrect, rrect_cs, save, screw, slab, spline, tube, turned)
from manifold3d import CrossSection, Manifold  # noqa: E402

C = S.C                                # engine #1's config + fits.py (read only)
IT = C.INTAKE
ASM, PRINT, REG = (os.path.join(HERE, d) for d in ("asm", "print", "reg"))

# ---------------------------------------------------------------------------
# The engine (read only)
# ---------------------------------------------------------------------------
CYL = {"A": C.BANK_A_CYL_X, "B": C.BANK_B_CYL_X}           # front to rear
FACE = C.BLOCK_Y_VALLEY                                    # y' of the heads' valley faces
PORT = C.DECK_DIST + IT["port_z"]                          # z' of the port centres
HEAD_TOP = C.DECK_DIST + C.HEAD_H                          # z' of the heads' top faces
POCKET = IT["port_depth"]
PILOT, PILOT_LYING = 2.65, C.M3_SELFTAP_LYING              # M3 that cuts its own thread
CLEAR = C.hole(C.M3_CLEAR)

# ---------------------------------------------------------------------------
# This set
# ---------------------------------------------------------------------------
GAP = 0.1                              # flange to head
FL_T = 3.6                             # flange thickness
FL_Y = FACE + GAP + FL_T               # y' of the flange's visible face
BED = 92.0                             # engine z of the cut that makes the feet
WALL_Y, WALL = 28.0, 2.2               # plenum half width, wall
X_REAR, X_LID, X_PAD = -91.0, 64.0, 95.0                   # plenum: rear wall, end of the lid, face for the throttle body
Z_PART, Z_LID, Z_NECK = 164.0, 173.0, 170.5                # parting line, top of the lid, top of the throttle pad
NECK_W, NECK_TOP = 23.0, 166.8         # neck between plenum and throttle pad: half width, top
LID_RIM = 3.6                          # thickness of the lid's rim, under the screw heads
Z_KEEL, Z_KEEL_F = 126.0, 116.0                            # here the walls turn into the keel (sides + rear, front)
RUN_A, RUN_B, RUN_R = (15.4, 14.6), (10.0, 9.7), 8.6       # runner half width (plenum, flange), half height, corner radius
WEB_T = 7.0
BOSS_Y, BOSS_R = 29.5, 4.8                                 # lid screw bosses
BOSS_X = (57.0, None, -84.5)                               # front, middle (in the gap of each bank), rear
FL_SCREW_H = 46.5                                          # y' of the seats of the flange screws (M3 x 8 ends inside the flange)
# injectors stand along z' at this y'; seat; fuel rail axis. Everything here stays at y' above 30: the needle lanes to the
# 8 oil holes of the piston rails (y' = RAIL_OFFSET 25.5, 6 mm wide, one over every cylinder) stay free
INJ_Y, INJ_SEAT, RAIL_Z = 42.7, 127.2, 147.0
INJ_NOSE, INJ_CONE, INJ_L = 6.0, 2.4, 6.6                  # nose diameter (leaves 1.4 mm of runner to the head), cone above it, length
RAIL_D, RAIL_X = 8.0, (-97.0, 100.0)
TB_Z, TB_X = 143.5, 96.0                                   # throttle axis height, rear face (1 mm gasket behind it)
TB_SQ, TB_BOLT, TB_L, TB_BORE = 54.0, 21.3, 35.0, 42.0
TB_LUG = 3.0                           # thickness of the corner lugs under the screw heads
TB_SHAFT, TB_FLAT, TB_TILT = 11.0, 27.4, 14.0              # shaft: this far in front of the rear face; side faces; plate angle
VC_Z, VC_T = 84.0, 2.6                                     # valley cover: top, thickness


def mid_boss_x(side):
    x = CYL[side]
    return (x[1] + x[2]) / 2


def lid_bosses():
    """(x, y) of the 6 lid screws."""
    out = []
    for side, s in (("A", -1), ("B", 1)):
        out += [(BOSS_X[0], s * BOSS_Y), (mid_boss_x(side), s * BOSS_Y), (BOSS_X[2], s * BOSS_Y)]
    return out


def flange_screws(side):
    """(x, z') of the screws on one flange: one in every gap, two in front (you look straight at those)."""
    x = CYL[side]
    return [(x[0] + 22.5, 98.5), (x[0] + 22.5, 113.5)] + [(v - C.CYL_PITCH / 2, 113.5) for v in x[:3]]


# ---------------------------------------------------------------------------
# the casting
# ---------------------------------------------------------------------------
def runner_path(n=700):
    """Middle line of a runner in the (|y|, z) plane, plenum to flange: out of the wall, over and down.
    Returns points, direction angle below horizontal, part of the length (0..1)."""
    e = np.array([(PORT - FL_Y) * R2, (PORT + FL_Y) * R2])                         # middle of the port on the flange
    d0, d1 = math.radians(12.0), math.radians(82.0)
    t0, t1 = np.array([math.cos(d0), -math.sin(d0)]), np.array([math.cos(d1), -math.sin(d1)])
    p0 = np.array([WALL_Y - 4.0, 145.5])
    c = [p0, p0 + 21.0 * t0, e - 25.0 * t1, e]
    t = np.linspace(0, 1, n)[:, None]
    p = (1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1] + 3 * (1 - t) * t ** 2 * c[2] + t ** 3 * c[3]
    k = np.linspace(0, 1, 60)[:, None]
    p = np.vstack([p0 - 16.0 * t0 * (1 - k[:-1]), p, e + 16.0 * t1 * k[1:]])     # straight on at both ends
    g = np.gradient(p, axis=0)
    ang = np.arctan2(-g[:, 1], g[:, 0])
    s = np.clip((np.arange(len(p)) - 59) / (n - 1.0), 0, 1)
    return p, ang, s


def runner_field(gr):
    """All 8 runners (field over the grid)."""
    u, z = np.abs(gr.y[0, :, 0]), gr.z[0, 0, :]
    U, Z = np.meshgrid(u, z, indexing="ij")
    p, ang, s = runner_path()
    q = np.stack([U.ravel(), Z.ravel()], 1).astype(np.float32)
    i = np.concatenate([((c[:, None, :] - p[None].astype(np.float32)) ** 2).sum(2).argmin(1) for c in np.array_split(q, 60)])
    n = np.stack([np.sin(ang), np.cos(ang)], 1)                                      # outward / up
    f = lambda a: a.reshape(1, len(u), len(z)).astype(np.float32)  # noqa: E731
    d = f(((q - p[i]) * n[i]).sum(1))
    a, b = f(np.interp(s[i], [0, 1], RUN_A)), f(np.interp(s[i], [0, 1], RUN_B))
    # underneath, the runner narrows no faster than a 45 degree overhang allows: a V where it lies flat, the full round
    # section where it stands steeper than 45 degrees
    k = f(1 / np.sqrt(np.maximum(np.cos(2 * ang[i]), 0.02)))
    v1 = b - (a - WEB_T / 2) / k
    dx = np.where(gr.y < 0, np.abs(nearest(gr.x, CYL["A"])), np.abs(nearest(gr.x, CYL["B"])))
    sec = rrect(dx, d, a, b, RUN_R)
    vee = (dx - a + k * (-d - v1)) / np.sqrt(1 + k * k)
    t = r_inter(sec, vee, 1.5)
    t = r_inter(t, 15.0 - np.abs(gr.y), 6.0)                                          # ends inside the plenum; the last one shows softly on the rear wall
    foot = BED + (BED - FL_Y / R2) + 0.4                                            # |y| + z of the 45 degree line through the flange's foot
    web = np.maximum(np.maximum(dx - WEB_T / 2, d), (foot - (np.abs(gr.y) + gr.z)) * R2)
    return r_union(t, web, 2.5), dx


def plenum_field(gr, grow=0.0):
    """Box of the plenum with keel; grow < 0: the hollow inside it."""
    x, y, z = gr.x, np.abs(gr.y), gr.z
    x1 = X_LID + 4.0
    w = rrect(x - (X_REAR + x1) / 2, y, (x1 - X_REAR) / 2, WALL_Y, 6.0)
    keel = (y - z - (WALL_Y - Z_KEEL)) * R2
    b = r_inter(r_inter(r_inter(w, keel, 5.0), end_slope(-x + X_REAR, z, Z_KEEL), 5.0), end_slope(x - x1, z, Z_KEEL_F + 6.0), 5.0)
    return r_inter(b, z - (Z_PART + LID_RIM), 2.5) - grow                             # in front of the lid: level with its rim


def end_slope(d, z, z0):
    """End wall of the keel: leans back 30 degrees below z0 (d = how far outside the wall)."""
    return np.where(z < z0, (d + (z0 - z) * math.tan(math.radians(30))) * math.cos(math.radians(30)), d)


def front_end(x, z):
    """Pad face, below it leaning back. Runs 6 mm too far forward: cut flat afterwards."""
    return end_slope(x - (X_PAD + 6.0), z, Z_KEEL_F + 6.0 / math.tan(math.radians(30)))


def neck_field(gr):
    """From the plenum to the throttle body: a slim neck, a square pad, and a cast boss behind each upper screw."""
    x, y, z = gr.x, np.abs(gr.y), gr.z
    end = front_end(x, z)
    keel = (y - z - (27.0 - 121.0)) * R2                                           # lower than the plenum's keel: meat round the lower screws
    core = r_inter(r_inter(np.maximum(rrect(y, z - (NECK_TOP - 60.0), NECK_W, 60.0, 9.0), 55.0 - x), keel, 4.0), end, 4.0)
    pad = np.maximum(r_inter(r_inter(rrect(y, z - TB_Z, 27.0, 27.0, 8.0), 88.0 - x, 1.2), keel, 3.0), end)
    r = 5.4 - 0.22 * np.maximum(88.0 - x, 0)
    boss = np.maximum(np.sqrt((y - TB_BOLT) ** 2 + (z - TB_Z - TB_BOLT) ** 2) - r, np.maximum(66.0 - x, x - 92.0))
    return r_union(r_union(core, boss, 2.4), pad, 2.4)


def casting(h):
    gr = Grid((-101, -70, BED - 3), (105, 70, Z_NECK + 2), h)
    x, y, z = gr.x, gr.y, gr.z
    u = np.abs(y)
    yb, zb = (z - u) * R2, (z + u) * R2                                              # y', z' of the nearer bank
    A = y < 0
    run, dx = runner_field(gr)
    box_f = r_union(plenum_field(gr), neck_field(gr), 3.5)
    rib = np.maximum(np.maximum(u - 2.75, z - 104.0), np.maximum(-x - 62.0, front_end(x, z) + 1.0))
    box_f = r_union(box_f, rib, 2.0)
    # big casting fillets where you see them, small ones underneath (a big round there would be a flat ceiling to print)
    t = np.clip((z - 116.0) / 16.0, 0, 1)
    f = r_union(box_f, run, 2.0 + 5.5 * t * t * (3 - 2 * t))

    # flanges: feet of the runners, a strip along the head, ears for the screws
    pick = lambda fa, fb: np.where(A, fa, fb)  # noqa: E731
    feet = rrect(dx, zb - 107.3, 18.2, 14.2, 6.5)
    strip = pick(*[rrect(x - (CYL[s][0] + CYL[s][-1] + 5.0) / 2, zb - 92.0, (CYL[s][0] - CYL[s][-1]) / 2 + 21.0, 10.5, 4.0) for s in "AB"])
    ears = pick(*[np.minimum.reduce([disc(x - a, zb - b, 5.6) for a, b in flange_screws(s)]) for s in "AB"])
    out = r_union(r_union(feet, strip, 5.0), ears, 5.0)
    fl = np.maximum(r_inter(out, yb - FL_Y, 0.9), 34.0 - yb)
    f = r_union(f, fl, 3.5)
    boss = pick(*[np.minimum.reduce([disc(x - a, zb - b, 4.3) for a, b in flange_screws(s)]) for s in "AB"])
    f = r_union(f, np.maximum(r_inter(boss, yb - FL_SCREW_H, 0.6), 38.0 - yb), 1.8)
    # injector seats on the outer side of the runners
    seat = np.maximum(r_inter(disc(dx, yb - INJ_Y, 6.4), zb - INJ_SEAT, 0.6), 108.0 - zb)
    f = r_union(f, seat, 4.0)
    # lid screw bosses: round columns that run out into the wall
    col = [np.sqrt((x - a) ** 2 + (y - b) ** 2) - (BOSS_R - 0.55 * np.maximum(150.0 - z, 0)) for a, b in lid_bosses()]
    f = r_union(f, np.maximum(np.minimum.reduce(col), z - Z_NECK), 2.5)
    # hollow plenum, open on top; the neck in front of it stays full (sparse infill on the printer)
    f = np.maximum(f, -r_inter(plenum_field(gr, -WALL), x - (X_LID - 2.6), 3.0))
    return gr.solid(f, 0.012)


def head_room():
    """Everything the heads take, with the gap: cut off the casting."""
    c = box(-200, 200, -80, FACE + GAP, -100, HEAD_TOP + 0.8)
    return join([on_bank(c, "A"), on_bank(c, "B")])


def plugs():
    """Runner ends in the heads' pockets. Cut at stub_y_max like engine #1's, so the manifold drops straight in."""
    out = []
    p = slab(rrect_cs(IT["runner_w"], IT["runner_h"], IT["runner_r"]), 0, POCKET - 0.5 + GAP + 0.5)      # local z = into the head
    for s in "AB":
        for x in CYL[s]:
            m = p.transform(frame((x, FACE + GAP + 0.5, PORT), (1, 0, 0), (0, 0, 1), (0, -1, 0)))
            out.append(on_bank(m, s))
    # cut level below: the tip of the plug would hang lower than its root and start in mid-air on the printer
    return join(out) ^ box(-200, 200, -IT["stub_y_max"], IT["stub_y_max"], (FACE + GAP + PORT - IT["runner_h"] / 2) * R2 + 1.0, 200)


CORNERS = [("A", 0), ("A", 3), ("B", 0), ("B", 3)]         # runners with a magnet in the plug


def body(h):
    m = casting(h)
    m -= box(-200, X_LID, -100, 100, Z_PART, 250)
    m -= box(X_PAD, 300, -31, 31, 0, 250)                      # only the throttle pad: cut right across, two flange screws of bank B stood in the air
    m -= box(-200, 300, -100, 100, 0, BED)
    m -= head_room()
    m += plugs()
    # feet: 0.6 mm step on the edge that meets the heads, so first-layer squish cannot lift the manifold
    e = (BED - FL_Y / R2) + (FL_T + GAP) / R2 - 0.7
    m -= join([box(-200, 200, e, e + 9, BED - 1, BED + 0.6), box(-200, 200, -e - 9, -e, BED - 1, BED + 0.6)]) - plugs()
    cut = [cyl(PILOT / 2, Z_PART - 9.0, Z_PART + 1, a, b, seg=32) for a, b in lid_bosses()]
    for sy in (-1, 1):
        for sz in (-1, 1):
            cut.append(cyl(PILOT_LYING / 2, -9.5, 1, seg=32).transform(frame((X_PAD, sy * TB_BOLT, TB_Z + sz * TB_BOLT), (0, 1, 0), (0, 0, 1), (1, 0, 0))))
    up = lambda x, y, z: frame((x, y, z), (1, 0, 0), (0, 0, -1), (0, 1, 0))  # noqa: E731     local z = y'
    r = INJ_NOSE / 2 + 0.2
    for s in "AB":
        cut += [on_bank(cyl(PILOT_LYING / 2, -9.0, 1, seg=32).transform(up(x, FL_SCREW_H, z)), s) for x, z in flange_screws(s)]
        for x in CYL[s]:                                                            # injector: hole, cone, spot face through the casting fillet
            cut += [on_bank(turned([(0, -INJ_L - 0.8), (r, -INJ_L - 0.8), (r, -INJ_CONE - 0.1), (r + INJ_CONE + 0.1, 0), (6.3, 0), (6.3, 16.0), (0, 16.0)], 64).translate((x, INJ_Y, INJ_SEAT)), s)]
    for s, i in CORNERS:                                                            # magnet, and room for its partner glued in the head
        y0 = FACE - POCKET
        c = Manifold.batch_hull([cyl(3.8, y0 - 1, FACE + 0.4, 0, y) for y in (0.0, POCKET + 1.6)])         # a slot downhill: the manifold lifts straight up
        c += cyl((C.MAGNET["d"] + C.HOLE_COMP + 0.1) / 2, y0, FACE + 0.4 + C.MAGNET["h"] + 0.2)
        cut.append(on_bank(c.transform(up(CYL[s][i], 0, PORT)), s))
    return m - join(cut)


def lid():
    gr = Grid((X_REAR - 6, -38, Z_PART - 1), (X_LID + 2, 38, Z_LID + 2), 0.45)
    x, y, z = gr.x, gr.y, gr.z
    x1 = X_LID - 0.5
    xm, hl = (X_REAR + x1) / 2, (x1 - X_REAR) / 2
    out = rrect(x - xm, y, hl, WALL_Y, 6.0)
    out = r_union(out, np.minimum.reduce([disc(x - a, y - b, BOSS_R + 0.1) for a, b in lid_bosses()]), 2.5)
    zr = Z_PART + LID_RIM
    rim = r_inter(out, z - zr, 1.0)
    top = rrect(x - xm, y, hl - 6.0, WALL_Y - 5.2, 6.0)
    c, s = math.cos(math.radians(25)), math.sin(math.radians(25))
    f = r_union(rim, r_inter((top + (z - zr) * s / c) * c, z - Z_LID, 2.4), 2.2)
    m = gr.solid(f)
    foot = m.slice(Z_PART + 1.6).offset(-0.7)                                         # stands back 0.7 mm: the dark parting line
    m = (m - box(-200, 200, -100, 100, 0, Z_PART + 0.7)) + slab(foot, Z_PART + 0.02, Z_PART + 0.71)
    return m - join([cyl(CLEAR / 2, 0, 250, a, b, seg=40) for a, b in lid_bosses()])


# ---------------------------------------------------------------------------
# throttle body (local frame: z = forward along the bore, x = engine y, y = engine z; origin on the axis, rear face)
# ---------------------------------------------------------------------------
TB = frame((TB_X, 0, TB_Z), (0, 1, 0), (0, 0, 1), (1, 0, 0))


def tb_holes(d, z0, z1):
    return join([cyl(d / 2, z0, z1, sx * TB_BOLT, sy * TB_BOLT, seg=40) for sx in (-1, 1) for sy in (-1, 1)])


UNIT_SCREWS = [(6.6, 11.2), (-6.6, -11.2)]                 # on the side units (local x = along the bore, y = up)


def throttle_body():
    r = TB_BORE / 2
    m = plate(TB_SQ, TB_SQ, 8.0, 0, 5.5, 0.8)
    m += turned([(0, 0), (24.4, 0), (24.4, 20.4), (23.8, 21.0), (23.2, 21.6), (23.2, 23.0), (22.6, 23.2), (22.6, 24.4), (23.2, 24.6), (23.2, 27.2),
                 (25.6, 30.0), (25.6, TB_L - 0.9), (25.3, TB_L - 0.25), (24.7, TB_L), (0, TB_L)], 160)
    pad = plate(2 * TB_FLAT, 29.0, 2.0, 0, 21.4, 0.8)                                 # flat sides for the two black units
    m += pad
    bell = [(0, -1), (r, -1), (r, TB_L - 5.0)] + [(r + 2.6 * (1 - math.cos(a)), TB_L - 5.0 + 5.0 * math.sin(a)) for a in np.linspace(0.1, 1.5, 12)] + [(r + 2.7, TB_L + 1), (0, TB_L + 1)]
    m -= turned(bell, 160)
    for sx in (-1, 1):
        for sy in (-1, 1):                                                              # corner lugs milled down: an M3 x 8 gets 4 mm of thread
            m -= Manifold.batch_hull([cyl(4.3, TB_LUG, 9, sx * (TB_BOLT + d), sy * (TB_BOLT + d), seg=64) for d in (0, 9)])
    m -= tb_holes(CLEAR, -1, 9)
    m -= cyl(1.7, -40, 40, seg=40).rotate((0, 90, 0)).translate((0, 0, TB_SHAFT))       # throttle shaft
    for sx in (-1, 1):                                                                  # M2.5 screws of the units
        for a, b in UNIT_SCREWS:
            m -= cyl(1.1, -7.0, 1, seg=24).rotate((0, sx * 90, 0)).translate((sx * TB_FLAT, b, TB_SHAFT - sx * a))
    return m


def throttle_plate():
    """Front face through the middle of the shaft: the steel rod lies half in a groove, as on a real one."""
    t = 2.8
    m = box(-30, 30, -30, 30, -t, 0) - cyl(1.65, -40, 40, seg=32).rotate((0, 90, 0))
    m = m.rotate((-TB_TILT, 0, 0))
    return m ^ cyl(TB_BORE / 2 - 0.3, -20, 20, seg=160)


def side_unit(kind):
    """Black boxes on the throttle shaft. Local frame: z = away from the throttle body, x = along the bore, y = up."""
    gr = Grid((-13, -18, -1), (13, 27, 24), 0.35)
    x, y, z = gr.x, gr.y, gr.z
    f = r_inter(rrect(x, y, 10.0, 15.0, 3.2), z - 4.2, 0.8)
    if kind == "motor":
        f = r_union(f, r_inter(rrect(x, y - 0.5, 8.0, 10.0, 3.0), z - 11.0, 1.2), 1.0)
        f = np.minimum(f, r_inter(disc(x, y - 0.5, 8.6), z - 17.5, 1.0))
        f = np.minimum(f, r_inter(disc(x, y - 0.5, 6.2), z - 20.5, 1.2))
        con = r_inter(rrect(x + 2.0, z - 3.0, 3.6, 4.0, 1.2), np.abs(y - 15.0) - 5.4, 0.8)
    else:
        f = r_union(f, r_inter(disc(x, y, 9.4), z - 9.5, 1.2), 1.0)
        f = np.minimum(f, r_inter(disc(x, y, 6.6), z - 12.5, 1.0))
        lug = np.minimum.reduce([disc(x - 9.0 * math.sin(a), y - 9.0 * math.cos(a), 2.6) for a in (0.9, 3.0, 5.1)])
        f = r_union(f, r_inter(lug, z - 8.0, 0.6), 0.8)
        con = r_inter(rrect(x, z - 3.0, 4.8, 4.0, 1.4), np.abs(y - 15.2) - 5.6, 0.8)
    m = gr.solid(np.minimum(f, con)) - box(-50, 50, -50, 50, -10, 0)
    if kind == "motor":
        m -= cyl(12.0, 13.0, 14.2, 0, 0.5) - cyl(7.9, 12.0, 15.0, 0, 0.5)              # ring groove
    y0, cx, w = (20.4, -2.0, 4.4) if kind == "motor" else (20.8, 0.0, 6.6)
    m -= plate(w, 3.4, 0.8, 0, 5, 0.1).transform(frame((cx, y0 - 2.6, 3.8), (1, 0, 0), (0, 0, -1), (0, 1, 0)))        # socket for the plug
    m -= cyl(1.7, -1, 3.8, seg=40)
    for a, b in UNIT_SCREWS:
        m -= cyl(1.45, -1, 9, a, b, seg=32) + cyl(2.5, 4.2, 30, a, b, seg=40)
    return m


UNITS = {"motor": frame((TB_X + TB_SHAFT, -TB_FLAT - 0.1, TB_Z), (1, 0, 0), (0, 0, 1), (0, -1, 0)),
         "sensor": frame((TB_X + TB_SHAFT, TB_FLAT + 0.1, TB_Z), (-1, 0, 0), (0, 0, 1), (0, 1, 0))}


# ---------------------------------------------------------------------------
# fuel system (local frame of an injector: origin on its seat, z = z' = up to the rail, y = y')
# ---------------------------------------------------------------------------
def injector():
    gr = Grid((-8, -13, -9), (8, 9, 28), 0.3)
    x, y, z = gr.x, gr.y, gr.z
    zr = RAIL_Z - INJ_SEAT
    r = np.sqrt(x * x + y * y)
    f = np.maximum(r_inter(r - INJ_NOSE / 2, -INJ_L - z, 0.5), z - 3.0)
    f = np.minimum(f, np.maximum(np.maximum(r - 5.4 - z, -z - INJ_CONE - 0.6), z - 0.3))                   # centring cone, prints without a ledge
    f = np.minimum(f, np.maximum(r_inter(r - 5.6, z - 2.4, 0.5), -z))                                      # collar
    f = np.minimum(f, np.maximum(np.maximum(r - 4.2, -z), z - 13.5))
    f = np.minimum(f, np.maximum(r_inter(r - 5.2, z - 11.6, 0.5), (r - z + 4.6) * R2))                     # upper ring
    # plug: points away from the engine, 45 degrees underneath, stops short of the needle lanes
    plug = np.maximum(rrect(x, z - 6.6, 3.2, 3.9, 1.0), np.maximum(-y - 10.6, y))
    f = np.minimum(f, np.maximum(plug, (-y - z - 0.6) * R2))
    clip = r_inter(np.sqrt(y * y + (z - zr) ** 2) - 5.9, np.abs(x) - 4.2, 0.8)                             # ring round the rail
    neck = np.maximum(np.maximum(r - 4.2, 10 - z), z - zr)
    m = gr.solid(np.minimum(f, r_union(clip, neck, 1.5)))
    return m - cyl(RAIL_D / 2 + 0.15, -20, 20, seg=72).rotate((0, 90, 0)).translate((0, 0, zr))


def octagon(af, l, c):
    """Lying on a flat along local x, edges broken."""
    o = lambda a, h: Manifold.cylinder(2 * h, a / 2 / math.cos(math.pi / 8), -1, 8).rotate((0, 0, 22.5)).translate((0, 0, -h)).rotate((0, 90, 0))  # noqa: E731
    return Manifold.batch_hull([o(af, l / 2 - c), o(af - 2 * c, l / 2)])


def nut(z0, af=10.4, h=4.6, d=9.4, l=4.4):
    """Hose nut standing on z0: hex with turned corners, step, collar with a rounded rim."""
    x = hexagon(af, z0, z0 + h) ^ turned([(0, z0), (af / 2 + 0.55, z0), (af / 2 + 0.55, z0 + h - 0.9), (af / 2 - 0.4, z0 + h), (0, z0 + h)], 64)
    z1 = z0 + h
    return x + turned([(0, z1 - 0.1), (d / 2 - 0.7, z1 - 0.1), (d / 2 - 0.7, z1 + 0.7), (d / 2, z1 + 1.4), (d / 2, z1 + l - 0.8), (d / 2 - 0.25, z1 + l - 0.25), (d / 2 - 0.8, z1 + l), (0, z1 + l)], 64)


BLOCK_AF, HOSE_R = 11.4, 3.4


def end_block():
    """Fitting on a rail end. Local: the rail comes in along +x, the hose goes 7 mm deep into the nut on +z. Prints lying on
    the flat opposite the nut."""
    b = octagon(BLOCK_AF, 9.6, 1.0) + nut(BLOCK_AF / 2 - 0.2) + cyl(2.0, 1.8, BLOCK_AF / 2 - 0.1, r2=5.1, seg=48)       # cone: the nut prints without a ledge
    b -= cyl(RAIL_D / 2 + 0.15, -10, 2.6, seg=72).rotate((0, 90, 0))
    return b - cyl(HOSE_R + 0.2, BLOCK_AF / 2 + 1.6, 30, seg=48)


def regulator():
    """Fuel pressure regulator in the middle of the front hose (the hose runs straight through). Local: hose along x, can on +z."""
    af = 10.6
    b = octagon(af, 22.0, 0.9)
    c = octagon(af - 1.6, 26.0, 0.8)
    can = turned([(0, -af / 2), (6.6, -af / 2), (6.6, 4.6), (5.6, 5.2), (5.6, 6.0), (6.6, 6.6), (6.6, 8.6), (6.0, 9.2), (3.4, 9.2), (3.4, 9.0), (2.0, 9.0), (2.0, 10.6), (1.6, 11.0), (0, 11.0)], 96)
    can += hexagon(6.6, 9.0, 9.9)
    return (b + c + can) - cyl(HOSE_R + 0.2, -30, 30, seg=48).rotate((0, 90, 0))


RAIL_U, RAIL_ZE = (RAIL_Z - INJ_Y) * R2, (RAIL_Z + INJ_Y) * R2                       # rail axis: |y|, z in the engine
STUB = {"front": -24.0, "rear": 48.0}                                                 # the hoses leave inwards at this angle to level
BLOCK_X = {"front": RAIL_X[1] + 1.0, "rear": RAIL_X[0] - 1.0}
HOSES = {   # (x, |y|, z) from the nut to the middle
    "front": [(107.0, 46.0, 121.2), (106.4, 27.0, 112.0), (105.4, 14.0, 108.0), (105.4, 8.0, 107.6), (105.4, 0.0, 107.6)],       # under the throttle body, over the flange screws; regulator ends 1.8 mm before the front set
    "rear": [(-97.6, 52.0, 155.0), (-95.4, 36.0, 161.0), (-95.0, 0.0, 164.6)]}        # over the last runner, behind the plenum


def block_at(side, end):
    s, a = -1 if side == "A" else 1, math.radians(STUB[end])
    ez = np.array([0.0, -s * math.cos(a), math.sin(a)])
    ex = np.array([1.0 if end == "front" else -1.0, 0, 0])
    return frame((BLOCK_X[end], s * RAIL_U, RAIL_ZE), ex, np.cross(ez, ex), ez)


def hose(end):
    """Braided hose from one rail to the other."""
    a = math.radians(STUB[end])
    out = lambda d: (BLOCK_X[end], RAIL_U - d * math.cos(a), RAIL_ZE + d * math.sin(a))  # noqa: E731
    half = [out(8.4), out(11.5), out(15.0)] + HOSES[end]
    pts = spline([(x, -u, z) for x, u, z in half] + [(x, u, z) for x, u, z in half[-2::-1]], 480)
    if "--sizes" in sys.argv:
        print(f"      {end} hose: {np.linalg.norm(np.diff(pts, axis=0), axis=1).sum():.0f} mm")
    return tube(pts, HOSE_R, braid=True)


# ---------------------------------------------------------------------------
# valley
# ---------------------------------------------------------------------------
V0 = FACE / R2                                                                        # valley walls: z = |y| + V0
VC_X = (-96.0, 104.0)
VC_SCREWS = [(x, s * 14.0) for x in (-53.0, -3.0, 47.0) for s in (-1, 1)]                # in the gaps between the runners
NECK_X = 93.5


def valley_cover():
    """Flat black plate, 45 degree sides: lies in the V under the runners. Printed top down."""
    hw = VC_Z - V0 - 0.3
    m = CrossSection([[(-hw, VC_Z), (-(hw - VC_T), VC_Z - VC_T), (hw - VC_T, VC_Z - VC_T), (hw, VC_Z)]])
    L = VC_X[1] - VC_X[0]
    m = m.extrude(L).transform(frame((VC_X[0], 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    # front wall: closes the dark V you look into below the throttle body
    zt = V0 + 4.6                                                                     # clear of the ridge at the bottom of the V
    ht = zt - V0 - 0.5
    w = CrossSection([[(-hw + 0.5, VC_Z - 0.5), (-ht, zt), (ht, zt), (hw - 0.5, VC_Z - 0.5)]]).extrude(2.6)
    m += w.transform(frame((VC_X[1] - 2.6, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    m -= slab(rrect_cs(104.0, 17.0, 6.0), 0, 200).translate((0, 0, 0))                  # nobody sees this strip under the keel: saves print time
    for x, y in VC_SCREWS + neck_screws():
        m += cyl(3.8, VC_Z - 8.4, VC_Z - 1, x, y, seg=48)
        m -= cyl(PILOT / 2, VC_Z - 12, VC_Z + 1, x, y, seg=32)
    return m


def neck_screws():
    return [(NECK_X, -15.0), (NECK_X, 15.0)]


def water_neck():
    """Thermostat housing on the front of the valley cover, open neck forward."""
    gr = Grid((-14, -22, -1), (26, 22, 18), 0.35)
    x, y, z = gr.x, gr.y, gr.z
    ring = r_union(disc(x, y, 12.0), np.minimum(disc(x, y - 15.0, 5.0), disc(x, y + 15.0, 5.0)), 8.0)
    f = r_inter(ring, z - 3.6, 0.8)
    f = r_union(f, np.sqrt(x * x + y * y + np.maximum(z - 3.0, 0) ** 2) - 11.0, 1.6)
    n = np.sqrt(y * y + (z - 6.3) ** 2)                                               # lies on the bed with a 1 mm flat
    f = r_union(f, r_inter(np.maximum(n - 6.6, -x), x - 21.0, 0.5), 3.0)
    f = np.minimum(f, np.sqrt(np.maximum(n - 6.7, 0) ** 2 + np.maximum(np.abs(x - 18.8) - 0.3, 0) ** 2) - 0.75)        # hose bead
    m = gr.solid(f) - box(-50, 50, -50, 50, -10, 0)
    m -= cyl(4.9, 2, 40, seg=64).rotate((0, 90, 0)).translate((0, 0, 6.3))
    return m - join([cyl(CLEAR / 2, -1, 20, 0, y, seg=40) + cyl(3.3, 3.6, 20, 0, y, seg=40) for _, y in neck_screws()])


# ---------------------------------------------------------------------------
# bought parts
# ---------------------------------------------------------------------------
def m3s(places):
    return join([screw().transform(p) for p in places])


def m25s(places):
    return join([screw(2.5, S.M25["l"], S.M25["head_d"], S.M25["head_h"], 2.0).transform(p) for p in places])


def real_screws():
    up = lambda x, y, z: frame((x, y, z), (1, 0, 0), (0, 1, 0), (0, 0, 1))  # noqa: E731
    out = {"lid_screws": m3s([up(a, b, Z_PART + LID_RIM + 0.02) for a, b in lid_bosses()])}
    fl = []
    for s in "AB":
        m = m3s([frame((x, FL_SCREW_H + 0.02, z), (1, 0, 0), (0, 0, -1), (0, 1, 0)) for x, z in flange_screws(s)])
        fl.append(on_bank(m, s))
    out["flange_screws"] = join(fl)
    out["throttle_screws"] = m3s([frame((TB_X + TB_LUG + 0.02, sy * TB_BOLT, TB_Z + sz * TB_BOLT), (0, 1, 0), (0, 0, 1), (1, 0, 0)) for sy in (-1, 1) for sz in (-1, 1)])
    out["unit_screws"] = join([m25s([frame((a, b, 4.22), (1, 0, 0), (0, 1, 0), (0, 0, 1)) for a, b in UNIT_SCREWS]).transform(UNITS[k]) for k in UNITS])
    out["valley_screws"] = m3s([up(x, y, VC_Z + 0.02) for x, y in VC_SCREWS] + [up(x, y, VC_Z + 3.72) for x, y in neck_screws()])
    return out


def magnets():
    """(in the manifold, in the heads)"""
    r, h = C.MAGNET["d"] / 2, C.MAGNET["h"]
    up = lambda x, y: frame((x, y, PORT), (1, 0, 0), (0, 0, -1), (0, 1, 0))  # noqa: E731
    mine = [on_bank(cyl(r, 0, h, seg=48).transform(up(CYL[s][i], FACE + 0.45)), s) for s, i in CORNERS]
    theirs = [on_bank(cyl(r, 0, h, seg=48).transform(up(CYL[s][i], FACE - POCKET + 0.05)), s) for s, i in CORNERS]
    return join(mine), join(theirs)


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
def flat(m):
    """Print position: lowest point on z = 0, middle on 0, 0."""
    b = m.bounding_box()
    return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def build(draft=False):
    for d in (ASM, PRINT, REG):
        os.makedirs(d, exist_ok=True)
    reg = []

    def put(name, m, mat, order, way=(0, 0, 1), printed=None, partno=None, title="", qty=1, price=None, press=None, note="", layer=0.2, walls=3, infill=15, brim=0,
            material="ASA", pattern="gyroid"):
        save(m, os.path.join(ASM, name + ".stl"))
        p = dict(name=name, file=name + ".stl", mat=mat, partno=partno, title=title, print=None, qty=qty, order=order, way=list(way), press=press or {}, note=note)
        if printed is not None:
            p["print"] = f"{partno}_{name}.stl"
            p.update(material=material, layer=layer, walls=walls, infill=infill, pattern=pattern, brim=brim, supports="none")
            save(flat(printed), os.path.join(PRINT, p["print"]))
        if price is not None:
            p["price"] = price
        reg.append(p)
        print(f"  {name:18s} {m.num_tri():7d} triangles  {m.volume() / 1000:6.1f} cm3", flush=True)
        return m

    # press: only the plastic that real screw threads cut into (measured overlap + about 10 %)
    pair = lambda f: join([f("A"), f("B")])  # noqa: E731
    # valley first: it lies in the V, the manifold comes on top of it
    vc = valley_cover()
    put("valley_cover", vc, "black_satin", 10, printed=vc.rotate((180, 0, 0)), partno="36V", title="valley cover", note="top face down on the textured plate; black, no paint")
    nk = water_neck()
    put("water_neck", nk.translate((NECK_X, 0, VC_Z + 0.02)), "cast_silver", 11, printed=nk, partno="36N", title="thermostat housing", layer=0.16, note="standing on its flange")
    scr = real_screws()
    put("valley_screws", scr["valley_screws"], "steel", 12, title="M3 x 8 socket head", qty=8, price=0.3, press={"valley_cover": 80.0})
    mine, theirs = magnets()
    put("head_magnets", theirs, "steel", 13, title="6 x 3 magnet, glued into the heads' runner pockets", qty=4, price=0.2, way=(0, 0, 1))
    # the manifold with everything that is screwed on at the bench
    b = body(0.9 if draft else 0.55)
    put("manifold", b, "cast_silver", 20, printed=b, partno="36M", title="intake manifold, 8 runners", brim=4, infill=10, pattern="lightning",
        note="as it sits on the engine; stands on both flanges and the rib; lightning infill saves 0.8 h, it carries nothing")
    put("manifold_magnets", mine, "steel", 20, title="6 x 3 magnet", qty=4, price=0.2)
    put("flange_screws", scr["flange_screws"], "steel", 20, title="M3 x 8 socket head", qty=10, price=0.4, press={"manifold": 98.0})
    inj = injector()
    at = lambda s: join([on_bank(inj.translate((x, INJ_Y, INJ_SEAT + 0.05)), s) for x in CYL[s]])  # noqa: E731
    put("injectors", pair(at), "black_satin", 20, printed=inj, partno="36J", title="injector", qty=8, layer=0.2, brim=3, infill=15, note="nose down; black, no paint")
    rail = cyl(RAIL_D / 2, *RAIL_X, seg=96).transform(frame((0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    put("fuel_rails", join([rail.translate((0, s * RAIL_U, RAIL_ZE)) for s in (-1, 1)]), "black_gloss", 20, title=f"8 mm black rod, {RAIL_X[1] - RAIL_X[0]:.0f} mm", qty=2, price=1.6)
    eb = end_block()
    put("rail_fittings", join([eb.transform(block_at(s, e)) for s in "AB" for e in ("front", "rear")]), "cast_silver", 20, printed=eb, partno="36K", title="rail end fitting", qty=4,
        layer=0.16, infill=30, brim=3, note="nut up")
    rg = regulator()
    put("fuel_regulator", rg.transform(frame(HOSES["front"][-1], (0, 1, 0), (0, 0, 1), (1, 0, 0))), "cast_silver", 20, printed=rg, partno="36R", title="fuel regulator, threaded on the front hose",
        layer=0.16, infill=30, brim=3, note="can up")
    for e in ("front", "rear"):
        put(f"fuel_hose_{e}", hose(e), "braid", 20, title=f"6 mm braided sleeve over 6 mm rubber cord, cut {145 if e == 'front' else 151} mm", qty=1, price=0.5)
    ld = lid()
    put("plenum_lid", ld, "cast_silver", 21, printed=ld, partno="36L", title="plenum lid", note="flat side down, iron the top")
    put("lid_screws", scr["lid_screws"], "steel", 22, title="M3 x 8 socket head", qty=6, price=0.25, press={"manifold": 38.0})
    fw = (1, 0, 0)
    gk = plate(TB_SQ, TB_SQ, 8.0, 0.03, 0.97, 0.1) - tb_holes(CLEAR, -1, 9)
    put("throttle_gasket", gk.transform(frame((X_PAD, 0, TB_Z), (0, 1, 0), (0, 0, 1), (1, 0, 0))), "rubber", 23, fw, printed=gk, partno="36G", title="throttle gasket",
        note="closed in the middle: makes the bore black and deep")
    tb = throttle_body()
    put("throttle_body", tb.transform(TB), "machined", 24, fw, printed=tb, partno="36T", title="throttle body", layer=0.16, note="square flange down: the layers look like turning marks")
    pl = throttle_plate()
    put("throttle_plate", pl.translate((0, 0, TB_SHAFT)).transform(TB), "brass", 24, fw, printed=pl.rotate((TB_TILT, 0, 0)), partno="36D", title="throttle plate", infill=100, layer=0.16,
        note="groove up")
    put("throttle_shaft", cyl(1.5, -30, 30, seg=40).rotate((0, 90, 0)).translate((0, 0, TB_SHAFT)).transform(TB), "steel", 24, fw, title="3 x 60 steel rod (same as the piston rails)", qty=1, price=0.5)
    for k, no, ti in (("motor", "36E", "throttle motor"), ("sensor", "36S", "throttle sensor")):
        un = side_unit(k)
        put("throttle_" + k, un.transform(UNITS[k]), "black_satin", 24, fw, printed=un, partno=no, title=ti, layer=0.16, note="flat side down; black, no paint")
    put("unit_screws", scr["unit_screws"], "steel", 24, fw, title="M2.5 x 10 socket head", qty=4, price=0.2, press={"throttle_body": 24.0})
    put("throttle_screws", scr["throttle_screws"], "steel", 25, fw, title="M3 x 8 socket head", qty=4, price=0.15, press={"manifold": 20.0})
    with open(os.path.join(REG, "intake.json"), "w") as fh:
        json.dump({"replaces": ["intake_lid", "intake_base", "throttle"], "parts": reg}, fh, indent=1)
    return reg


if __name__ == "__main__":
    build("--draft" in sys.argv)
