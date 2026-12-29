"""Front set for the looks work: timing cover with water pump, running accessory belt, damper, alternator.

    python3.13 v2/looks/front3.py            # everything: asm/, print/, reg/front.json (about 2 minutes)
    python3.13 v2/looks/front3.py --draft    # coarse castings, for a quick look
    python3.13 v2/looks/front3.py --numbers  # belt, load and fit numbers only

How it works
  * The cover (43F) is one casting: timing cover, belt housing, pump and the rear half of the alternator. It
    prints with its flat back on the bed. It hangs on the same 3 magnets as today; two M3 screw heads on its back
    drop into the end plate's screw holes and carry the weight and the belt pull.
  * Four pulleys turn on 686 bearings, on real M6 screws in captive nuts. The damper drives them with a flat
    stretchy belt, so everything at the front moves when the engine runs.
  * The damper is on the crank's D-shaft with the same light fit and the same stop as the old one.
All numbers in mm, engine frame (+X front, +Z up).
"""
import json
import math
import os
import sys

from front3_tools import *  # noqa: F401,F403
from front3_tools import P, Point, Polygon, np, unary_union, shapely  # noqa: F401

DRAFT = "--draft" in sys.argv

# ---------------------------------------------------------------------------
# layout along X
# ---------------------------------------------------------------------------
X0 = P.COVER_X0                       # 118.25: end plate and pan wall
X_IN = 139.75                         # nothing of the cover behind this, over the belt drive (as today)
X_FACE = 142.15                       # front of the cover behind the damper
X_BELT = 153.0                        # middle of belt, pulleys and bearings
BELT_W, BELT_T, BELT_STRETCH = 9.0, 1.0, 0.025
PULLEY_W = 12.5
BRG = P.BEARING_686                   # 6 x 13 x 5
X_NOSE = X_BELT - BRG["w"] / 2        # bearings sit against the bosses here
SCREW6 = 30.0                         # M6 x 30 through every pulley
R_M6 = 3.1                            # hole for an M6 bolt to slide through
X_NUT = 133.6                         # M6 lock nuts sit in pockets behind the bosses up to here; the bolt sticks out 2 mm
FILM = 0.25                           # one layer closes the bolt hole over a nut pocket: no support needed, the bolt pushes through
M6_CORE = 5.45                        # hole for an M6 bolt that cuts its own thread (damper bolt, filler plug)

# ---------------------------------------------------------------------------
# pulleys (y, z, radius the belt runs on, turn: +1 clockwise seen from the front)
# ---------------------------------------------------------------------------
CRANK = (0.0, 0.0, 35.0, 1)
IDLER_L = (-50.0, 33.0, 15.0, 1)
PUMP = (2.0, 60.5, 15.0, -1)          # driven by the back of the belt, as on many real engines
ALT = (74.0, 60.0, 15.0, 1)
IDLER_R = (58.0, 25.0, 15.0, 1)
PULLEYS = dict(crank=CRANK, idler_left=IDLER_L, pump=PUMP, alternator=ALT, idler_right=IDLER_R)

# inside of the cover: what has to fit in there
R_PULLEY60 = 24.2                     # 60T pulley: flange radius 21.5
MOTOR_Z = (P.MOTOR_SLOT_TOP, P.MOTOR_SLOT_BOTTOM)      # motor shaft, both ends of its slots
MAGNETS = [tuple(m) for m in P.COVER_MAGNETS]
PEGS = [(-42.0, -3.0), (42.0, -3.0)]  # screw holes of the end plate: 6.3 wide, 3 mm free above the screw head

ALT_R = 26.0                          # alternator body
ALT_LUGS = (80.0, 200.0, 311.0)       # angles of the 3 long screws (311, not 320: stays inside |y| 100)
ALT_LUG_R = 29.5
X_ALT1, X_ALT2, X_ALT3 = 126.5, 133.5, 145.5            # rear half | stator | front half

NECK_AT, NECK_DIR = (126.0, 31.5, 77.5), (0.86, 0.28, 0.42)    # pump outlet
FILL_AT, FILL_DIR = (126.0, -19.0, 82.0), (0.36, -0.52, 0.78)  # filler stub, upper left

# M3 screws round the casting: (y, z, height of the boss top)
FLANGE_BOLTS = [(-8.0, 95.0, 128.0), (13.0, 96.0, 128.0), (-37.5, 78.0, 128.0), (-56.5, 57.0, 128.0), (-67.5, 31.0, 128.0), (-56.0, 11.5, 127.0),
                (-47.5, -13.0, 127.0), (-44.0, -34.0, 127.0), (-33.0, -62.0, 127.0), (-29.0, -88.0, 127.0),
                (47.5, -13.0, 127.0), (44.0, -34.0, 127.0), (33.0, -62.0, 127.0), (29.0, -88.0, 127.0), (68.5, 9.5, 127.0), (51.0, 95.0, 128.0)]
FACE_BOLTS = [(-21.0, 73.0, 141.0), (-27.5, 49.0, 141.0), (22.0, 41.5, 139.0), (4.0, 86.5, 141.0)]


# ---------------------------------------------------------------------------
# 43F: the casting
# ---------------------------------------------------------------------------
def cover_outline():
    low = Polygon([(-46, 8), (-47, -28), (-38.5, -46), (-31, -64), (-27.5, -94.4), (27.5, -94.4), (31, -64), (38.5, -46), (47, -28), (46, 8)])
    up = Polygon([(-46, 6), (-60, 14), (-65, 32), (-55, 54), (-38, 74), (-30, 88), (-12, 95), (50, 95), (60, 88), (50, 40), (66, 26), (66, 12), (46, 6)])
    g = unary_union([low, up, disc(ALT[0], ALT[1], ALT_R)] + [disc(*polar(ALT, ALT_LUG_R, a), 4.8) for a in ALT_LUGS])
    g = soft(unary_union([g] + [disc(y, z, 5.4) for y, z, _ in FLANGE_BOLTS]), 3.0)
    return g & shapely.box(-120, -94.4, 120, 120)


def drive_room():
    """Space the belt drive needs: 60T pulley, belt, motor pulley (all slot positions), motor screw heads."""
    zt, zb = MOTOR_Z
    belt = hull(disc(0, 0, R_PULLEY60), disc(0, zt, 11.6), disc(0, zb, 11.6))
    posts = unary_union([disc(y, z, 4.3) for y, z in MAGNETS])
    heads = soft(shapely.box(-20.4, zb - 15.5 - 4.6, 20.4, zt + 15.5 + 4.6), 2.0)
    return belt - posts, heads


def casting():
    h = 0.9 if DRAFT else 0.5
    c = Cast((X0 - 1.5, X_NOSE + 2), (-76, 108), (-98, 103), h)
    out = cover_outline()
    c.F = c.block(c.flat(out), 123.4, 1.3, 0.04)                                 # flange
    # belt housing: round over the 60T pulley, narrow over the motor pulley
    tun = soft(hull(disc(0, 0, 29.0), disc(0, -72.0, 15.2)), 2)
    c.add(c.block(c.flat(soft(out.buffer(-5.5), 3) & shapely.box(-60, -92, 60, 40)), 129.5, 2.0, 0.10), 2.5)
    c.add(c.block(c.flat(shapely.box(-27, -94.4, 27, -78)), 126.8, 1.6, 0.0), 2.5)  # bottom rail: 3.5 mm over the motor screw heads
    c.add(c.block(c.flat(tun), X_FACE, 2.4, 0.05), 3.5)
    # left lobe, carries the idler
    lobe = soft(hull(disc(-50, 33, 10.5), disc(-36, 58, 11), disc(-14, 60, 18)), 3)
    c.add(c.block(c.flat(lobe), 134.0, 2.4, 0.07), 3.5)
    # right: arm to the idler, plate behind the alternator
    c.add(c.block(c.flat(hull(disc(58, 25, 10.5), disc(24, 26, 12))), 131.0, 2.2, 0.08), 3.5)
    # pump: flat faced body with a snail round it that grows towards the outlet
    c.add(c.block(np.hypot(c.Y - PUMP[0], c.Z - PUMP[1]) - 29.0, 134.5, 2.2, 0.07), 3.5)
    th = np.degrees(np.arctan2(c.Z - PUMP[1], c.Y - PUMP[0]))
    s = ((20.0 - th) % 360.0) / 325.0                                            # 0 behind the outlet, 1 in it ...
    s = np.where(s <= 1.0, s, 1.0 - np.clip((s - 1.0) / (35.0 / 325.0), 0, 1))    # ... and back to 0 without a step
    rt = 3.6 + 6.6 * s ** 1.1
    rc = 21.0 + 6.5 * s
    rho = np.hypot(c.Y - PUMP[0], c.Z - PUMP[1]) - rc
    snail = np.hypot(rho, np.maximum(c.X - 130.5, 0)) - rt
    c.add(snail.astype(np.float32), 2.6)
    c.post(PUMP[0], PUMP[1], 16.8, 139.5, 0.8, 2.5)
    # outlet and filler stub
    c.stub(NECK_AT, NECK_DIR, 11.8, 19.5, 5)
    c.stub(FILL_AT, FILL_DIR, 7.4, 13.5, 5)
    # screw bosses, webs from the bosses into the body
    for y, z, top in FLANGE_BOLTS:
        c.post(y, z, 4.5, top, 0.8, 2.6)
    for y, z, top in FACE_BOLTS:
        c.post(y, z, 4.5, top, 0.8, 3.0)
    ribs = [((-56.5, 57), (-40, 48), 129, 133), ((-67.5, 31), (-50, 33), 128, 134), ((-56, 11.5), (-34, 16), 128, 136), ((-47.5, -13), (-24, -10), 128, 140),
            ((-44, -34), (-24, -26), 128, 140), ((-33, -62), (-16, -58), 128, 139), ((47.5, -13), (24, -10), 128, 140), ((44, -34), (24, -26), 128, 140),
            ((33, -62), (16, -58), 128, 139), ((68.5, 9.5), (58, 25), 128, 131), ((13, 96), (4, 86.5), 128, 137), ((-37.5, 78), (-21, 73), 128, 138), ((-27.5, 49), (-14, 54), 138, 137.5), ((-21, 73), (-11, 68), 138, 137.5), ((-27.5, 49), (-44, 40), 137, 133.5)]
    for p, q, a, b in ribs:
        c.rib(p, q, 2.2, (a - 1.0, b))
    # the joint line between timing cover and sump, and the ribs under it
    c.add(c.block(c.flat(shapely.box(-37, -48.0, 37, -43.0)), 132.5, 1.0, 0.06), 2.0)
    c.add(c.block(c.flat(shapely.box(-22, -48.0, 22, -43.0)), X_FACE + 1.7, 1.0, 0.03), 1.6)
    for y in (-8.0, 0.0, 8.0):
        c.rib((y, -48), (y * 0.8, -78.5), 2.2, (X_FACE + 1.7, X_FACE + 1.2), 1.6, 0.8)
    # alternator: rear half and the lugs for its 3 screws
    c.add(c.block(np.hypot(c.Y - ALT[0], c.Z - ALT[1]) - ALT_R, X_ALT1 + 1, 0.8, 0.02), 1.5)
    for a in ALT_LUGS:
        y, z = polar(ALT, ALT_LUG_R, a)
        c.post(y, z, 4.4, X_ALT1 + 1, 0.8, 2.5)
    for y, z in PEGS:                                                            # metal for the two screws behind
        c.post(y, z, 4.6, X0 + 11.6, 1.2, 3)
    # bearing bosses: 1.4 mm short of the pulleys, then a thin neck that reaches into them
    for p, r in ((IDLER_L, 8.0), (PUMP, 9.5), (IDLER_R, 8.0)):
        c.post(p[0], p[1], r, X_BELT - PULLEY_W / 2 - 1.4, 1.0, 4)
        c.post(p[0], p[1], 6.4, X_NOSE - 0.8, 0.5, 0.8, 0.0)
    c.no_undercut()
    return c.solid(0.012)


def neck_frame(t):
    n = np.asarray(NECK_DIR) / np.linalg.norm(NECK_DIR)
    return tuple(np.asarray(NECK_AT) + n * t), n


def cover():
    m = casting()
    cut, add = [], []
    m = m.trim_by_plane((1, 0, 0), X0)                                           # flat back
    belt, heads = drive_room()
    cut += [slab(belt, X0 - 1, X_IN), slab(heads, X0 - 1, X0 + 5.05), rod(P.SHAFT_D / 2 + 1.5, X0, X_FACE + 9)]
    cut.append(rod(31.0, X_FACE, X_FACE + 12))                                   # flat face behind the damper
    for y, z in MAGNETS:
        a, b = crush_bore("magnet_6_thin", X0 - 0.5, X0 + P.MAGNET["h"] + P.MAGNET_DEPTH_CLEAR, y, z, "lo")
        cut.append(a)
        add.append(b)
    for y, z in PEGS:                                                            # M3 x 8 from behind, head sunk 0.8: 2.2 mm stands out
        cut += [rod(P.M3_SELFTAP / 2, X0 - 1, X0 + 9.6, y, z), rod(P.hole["M3_CBORE"] / 2, X0 - 1, X0 + 0.8, y, z)]
    # pulley bosses: nose 7.5 wide (touches the bearing's inner ring only), M6 hole, nut pocket from behind
    for p in (IDLER_L, PUMP, IDLER_R):
        y, z = p[:2]
        cut += [rod(20.0, X_NOSE - 0.8, X_NOSE + 5, y, z), rod(R_M6, X_NUT + FILM, X_NOSE + 5, y, z), hexbar(10.3, X0 - 1, X_NUT, y, z)]
        add.append(rod(P.BEARING_686_INNER_SHOULDER / 2, X_NOSE - 0.9, X_NOSE, y, z) - rod(R_M6, X0, X_NOSE + 1, y, z))
    cut.append(rod(19.0, 139.1, 141.0, PUMP[0], PUMP[1]) - rod(10.8, 139.0, 142, PUMP[0], PUMP[1]))   # turned face round the pump shaft
    # machined screw seats
    for y, z, top in FLANGE_BOLTS + FACE_BOLTS:
        cut += [rod(3.9, top - 0.25, top + 6, y, z), rod(P.M3_SELFTAP / 2, top - 8.6, top + 1, y, z)]
    # outlet: socket for the neck, faced square; filler: faced, with a shallow well
    p, n = neck_frame(18.0)
    cut += [rod_dir(12.0, p, n, 14, r2=26.0), rod_dir(8.15, neck_frame(8.0)[0], n, 14, 128)]
    n2 = np.asarray(FILL_DIR) / np.linalg.norm(FILL_DIR)
    q = np.asarray(FILL_AT) + n2 * 12.5
    cut += [rod_dir(12, q, n2, 8), rod_dir(M6_CORE / 2, q - n2 * 10.5, n2, 12)]
    # alternator rear half: open in front, slots round the outside, holes for the 3 screws
    y, z = ALT[:2]
    cut.append(rod(ALT_R + 1.0, X_ALT1, X_ALT1 + 30, y, z))
    cut += [rod(5.2, X_ALT1, X_ALT1 + 30, *polar(ALT, ALT_LUG_R, a)) for a in ALT_LUGS]
    cut.append(rod(22.5, X0 + 3.0, X_ALT1 + 1, y, z))
    slot = box(X0 + 4.2, X_ALT1 - 1.4, -1.5, 1.5, 21, 27.2).translate((0, y, z))
    keep = [a for a in range(0, 360, 15) if all(abs((a + 90 - b + 180) % 360 - 180) > 13 for b in ALT_LUGS) and not 130 < (a + 90) % 360 < 262]
    cut += [slot.translate((0, -y, -z)).rotate((a, 0, 0)).translate((0, y, z)) for a in keep]
    for a in ALT_LUGS:
        cut.append(rod(P.M3_SELFTAP / 2, X0 + 1.3, X_ALT1 + 1, *polar(ALT, ALT_LUG_R, a)))
    out = cover_outline()
    cut.append(slab(out.buffer(8) - out.buffer(-0.45), X0 + 2.0, X0 + 2.7))      # gasket line all round
    m = m - union(cut) + union(add)
    return pieces(m)[0]


# ---------------------------------------------------------------------------
# 43N: pump outlet (looks machined). A 16 mm aluminium tube fits the same hole
# ---------------------------------------------------------------------------
def neck():
    pr = [(8.6, 6.6), (8.6, 7.6), (9.0, 8.0), (18.05, 8.0), (18.05, 9.9), (19.7, 9.9), (20.6, 9.0), (21.6, 8.0), (32.6, 8.0), (33.4, 8.75), (34.4, 8.75), (35.2, 8.0),
          (36.9, 8.0), (37.2, 7.7), (37.2, 6.75), (37.05, 6.6)]
    return turned(pr, seg=160)


def neck_placed(m):
    n = np.asarray(NECK_DIR) / np.linalg.norm(NECK_DIR)
    a = np.cross(n, (0, 0, 1.0))
    a /= np.linalg.norm(a)
    return m.transform(np.stack([n, a, np.cross(n, a), np.asarray(NECK_AT)], 1))


# ---------------------------------------------------------------------------
# 45P / 45Q: pulleys on a 686 bearing. Back flat on the bed, bearing goes in from behind
# ---------------------------------------------------------------------------
XB, XF = X_BELT - PULLEY_W / 2, X_BELT + PULLEY_W / 2


def grooves(x0, n, pitch, depth, r, y=0.0, z=0.0):
    """V grooves turned into a rim of radius r (poly-V look)."""
    out = []
    for i in range(n):
        x = x0 + pitch * (i + 0.5)
        out.append(turned([(x - depth - 0.1, r + 0.1), (x - 0.12, r - depth), (x + 0.12, r - depth), (x + depth + 0.1, r + 0.1)], y, z))
    return union(out)


def pulley(grooved):
    r, xw = 15.0, X_BELT + 1.2                                                   # xw: front of the web
    crown = [(XB + 0.5, r - 0.3), (X_BELT - 2.5, r - 0.05), (X_BELT, r), (X_BELT + 2.5, r - 0.05), (XF - 0.6, r - 0.3)]
    pr = [(XB, 7.4), (XB, r - 0.9)] + crown + [(XF, r - 0.9), (XF, 12.5), (XF - 0.6, 11.9), (xw + 0.8, 11.7), (xw, 10.9), (xw, 9.4), (xw + 0.6, 8.8),
                                              (X_BELT + 3.2, 8.5), (X_BELT + 3.6, 8.1), (X_BELT + 3.6, 5.6), (X_BELT + 2.5, 5.5), (X_BELT + 2.5, 6.0), (X_NOSE - 0.4, 6.0), (X_NOSE - 0.4, 7.4)]
    m = turned(pr)
    if grooved:
        m -= grooves(XB + 1.1, 7, 1.47, 0.5, r)
    else:                                                                        # smooth rim with two fine turned lines
        for x in (XB + 1.5, XF - 1.6):
            m -= turned([(x - 0.35, r + 0.1), (x - 0.1, r - 0.6), (x + 0.1, r - 0.6), (x + 0.35, r + 0.1)])
    a, b = crush_bore("bearing_686", X_NOSE - 0.45, X_BELT + 2.5, 0, 0, "lo")
    m -= around(rod(1.35, XB - 1, XF, 10.3, 0, seg=40), 8, 0, 0, 22.5)
    return m - a + (b ^ rod(9, X_NOSE - 0.4, X_BELT + 2.6))


# ---------------------------------------------------------------------------
# 44D: crank damper, turns with the crank
# ---------------------------------------------------------------------------
XD, XD1 = P.DAMPER_X0, 174.6
X_SHAFT = P.SHAFT_END_X_FRONT + P.CRANK_DX       # 156.25 on both engines: the end of the bore is the stop
X_HUB = 166.8                                    # front of the hub (washer sits here)


def damper():
    R0 = CRANK[2]
    pr = [(XD, 0), (XD, 35.8), (XD + 1.2, 37.0), (147.0, 37.0), (148.1, R0 - 0.1), (X_BELT, R0), (157.9, R0 - 0.1), (158.4, R0 - 0.9), (159.0, R0 - 0.9),
          (162.9, 38.0), (XD1 - 1.4, 38.0), (XD1 - 0.4, 37.55), (XD1, 36.6), (XD1, 28.6), (XD1 - 0.7, 27.6), (162.6, 26.6), (161.0, 25.2), (160.5, 23.8), (160.5, 13.6), (161.1, 12.6),
          (X_HUB - 0.8, 11.4), (X_HUB, 10.6), (X_HUB, 0)]
    m = turned(pr, seg=240)
    m -= grooves(163.0, 7, 1.47, 0.62, 38.0)
    m -= grooves(148.6, 6, 1.47, 0.45, R0)
    m -= turned([(XD1 - 0.5, 32.2), (XD1 + 0.1, 32.6), (XD1 + 0.1, 31.8)], seg=240)                     # fine turned line on the face
    m -= around(rod(3.3, 151.0, 175, 19.2, 0, seg=64) + rod(3.3, 160.1, 160.9, 19.2, 0, r2=4.1, seg=64), 6, 0, 0, 0)
    m -= rod(M6_CORE / 2, X_SHAFT + 1.7, X_HUB + 1, seg=64)
    # timing mark: a short line on the front face, at the top when cylinder 1 is up
    m -= slab(shapely.LineString([(0, 34.0), (0, 40.0)]).buffer(0.6), XD1 - 0.7, XD1 + 1)
    # D bore: same numbers as engine #1's damper (light crush fit, comes off by hand)
    c, lead = P.crush["dpin_shaft"], P.CRUSH_LEAD
    r = c["bore"] / 2
    flat = P.SHAFT_D / 2 - P.SHAFT_FLAT_DEPTH + 0.05 + P.HOLE_COMP / 2
    m -= rod(r, XD - 1, X_SHAFT, seg=128) - box(XD - 2, X_SHAFT + 1, -9, 9, flat, 9)
    m -= rod(r + lead, XD - 0.02, XD + lead, r2=r, seg=128)
    for a in (125.0, 235.0):
        m += rod(c["rib_r"], XD + lead + 0.05, X_SHAFT + 0.3, c["rib_centre_r"] * math.sin(math.radians(a)), c["rib_centre_r"] * math.cos(math.radians(a)), seg=24)
    return m


# ---------------------------------------------------------------------------
# 45B: belt, printed in TPU as a ring standing on its edge, so the layers run along it like the ribs of a real one
# ---------------------------------------------------------------------------
def belt_line(off):
    ln, wraps, pts, pull = belt_path([(y, z, r + BELT_T / 2 + 0.03, t) for y, z, r, t in PULLEYS.values()], 72)
    ring = Polygon(pts).buffer(0)
    return ln, wraps, pull, ring.buffer(off, quad_segs=24)


def belt_ribs(outer, inner, x0):
    """Band between two outlines; 4 fine lines along its outside."""
    x1 = x0 + BELT_W
    m = slab(outer(0.0) - inner, x0, x1)
    for i in range(4):
        x = x0 + BELT_W * (i + 1) / 5
        m -= slab(outer(2.0) - outer(-0.22), x - 0.3, x + 0.3)
    return m


def belt():
    ln, wraps, pull, _ = belt_line(0)
    return belt_ribs(lambda e: belt_line(BELT_T / 2 + e)[3], belt_line(-BELT_T / 2)[3], X_BELT - BELT_W / 2)


def belt_free(stretch=BELT_STRETCH):
    """Print shape: a circle, shorter than the path by the stretch."""
    r = belt_line(0)[0] / (1 + stretch) / (2 * math.pi)
    big = lambda e: Point(0, 0).buffer(r + BELT_T / 2 + e, quad_segs=90)  # noqa: E731
    return belt_ribs(big, Point(0, 0).buffer(r - BELT_T / 2, quad_segs=90), 0.0)


# ---------------------------------------------------------------------------
# alternator: 45F front half, 45S stator, 45W windings (the rear half is part of the cover)
# ---------------------------------------------------------------------------
def alternator_front():
    x, nose = X_ALT2, P.BEARING_686_INNER_SHOULDER / 2
    front = XB - 1.4                                                             # flat front face, clear of the pulley
    pr = [(x, 23.4), (x, 26.0), (x + 4.4, 26.0), (x + 5.6, 25.5), (front - 0.9, 18.6), (front, 17.2), (front, 6.4), (X_NOSE - 0.8, 6.4), (X_NOSE - 0.8, nose), (X_NOSE, nose), (X_NOSE, 0),
          (x, 0), (x, 9.6), (x + 5.4, 9.6), (front - 2.2, 14.0), (front - 2.2, 16.0), (x + 3.6, 23.4)]
    m = turned(pr, seg=192)
    cuts = []
    # inner row: windows in the sloping face, the copper shows through them
    for i in range(20):
        w = [polar((0, 0), r, 18.0 * i + 9 + d) for r, d in ((12.6, -5.4), (20.1, -6.0), (20.1, 6.0), (12.6, 5.4))]
        cuts.append(slab(Polygon(w).buffer(-0.6).buffer(0.6, quad_segs=8), x + 3, front + 4))
    # outer row: teeth round the edge
    for i in range(40):
        a = 9.0 * i + 4.5
        if any(abs((a - b + 180) % 360 - 180) < 11 for b in ALT_LUGS):
            continue
        t = [polar((0, 0), 22.9, a), polar((0, 0), 30, a)]
        cuts.append(slab(shapely.LineString(t).buffer(0.9, quad_segs=8), x + 2.6, front + 4))
    m -= union(cuts)
    m += turned([(front - 1, 9.0), (front + 0.7, 8.6), (front + 0.7, 6.0), (front - 1, 6.0)])      # raised ring round the shaft
    # screw lugs, webbed into the wall
    for a in ALT_LUGS:
        c = polar((0, 0), ALT_LUG_R, a)
        g = unary_union([hull(disc(*c, 4.4), disc(*polar((0, 0), 23.8, a), 5.0)) - disc(0, 0, 23.4), disc(*c, 4.4)])
        m += slab(g, x, x + 7.4) ^ turned([(x, 0), (x, 34.2), (x + 6.6, 34.0), (x + 7.4, 33.0), (x + 7.4, 0)])
        m -= rod(P.hole["M3_CLEAR"] / 2, x - 1, x + 9, *c, seg=48) + rod(3.9, x + 7.0, x + 12, *c, seg=48)
    m -= rod(R_M6, x + 5.0 + FILM, X_NOSE + 1, seg=64) + hexbar(10.3, x - 1, x + 5.0)
    return m.translate((0, ALT[0], ALT[1]))


def stator():
    a, b = X_ALT1, X_ALT2
    pr = [(a - 2.0, 10.4), (a - 2.0, 21.9), (a - 1.6, 22.3), (a, 22.3), (a, 25.3), (b - 2.1, 25.3), (b, 23.2), (b + 1.2, 23.2), (b + 1.2, 10.4)]
    m = turned(pr, seg=160)
    for i in range(3):
        x = a + 1.1 + 1.45 * i
        m -= turned([(x, 25.5), (x, 24.6), (x + 0.6, 24.6), (x + 0.6, 25.5)], seg=160)
    return m.translate((0, ALT[0], ALT[1]))


def windings():
    """Copper coil ends: a round ring of 30 slightly twisted bundles on a flat foot."""
    x0 = X_ALT2 + 1.2
    c = Cast((x0 - 1.0, x0 + 7.5), (-24.5, 24.5), (-24.5, 24.5), 0.5 if DRAFT else 0.3)
    rho, th = np.hypot(c.Y, c.Z), np.arctan2(c.Z, c.Y)
    xx = np.maximum(c.X - (x0 + 2.0), 0)                                         # stays 0.6 clear of the front half's roof
    d = np.hypot((rho - 17.4) / 4.6, xx / 2.9)
    bump = 0.55 * np.abs(np.sin(15 * th + 0.35 * (rho - 17.4)))
    c.F = ((d - 1.0) * 2.9 + 0.55 - bump).astype(np.float32)
    m = c.solid(0.01).trim_by_plane((1, 0, 0), x0)
    m -= rod(12.4, x0 - 1, x0 + 9)
    m = (m + (rod(22.7, x0, x0 + 1.4) - rod(12.4, x0 - 1, x0 + 3))) ^ rod(22.8, x0 - 1, x0 + 12)
    return pieces(m)[0].translate((0, ALT[0], ALT[1]))


# ---------------------------------------------------------------------------
# bought hardware
# ---------------------------------------------------------------------------
def bearing686(y, z):
    a, b = X_NOSE, X_NOSE + BRG["w"]
    return turned([(a, 3.0), (a, 4.0), (a + 0.25, 4.05), (a + 0.25, 5.6), (a, 5.65), (a, 6.5), (b, 6.5), (b, 5.65), (b - 0.25, 5.6), (b - 0.25, 4.05), (b, 4.0), (b, 3.0)], y, z, 64)


WASHER = 0.5                                     # M3 washers, 7 mm wide


def washer3(x, y, z):
    return rod(3.5, x, x + WASHER, y, z, seg=48) - rod(1.2, x - 1, x + 2, y, z, seg=24)


def hex_bolt6(x_seat, ln, washer=None):
    """M6 hex head bolt (10 across the flats, 4 high), optional wide washer under it."""
    m = hexbar(10.0, x_seat, x_seat + 4.0, corner=0.7) + rod(M6_CORE / 2 - 0.02, x_seat - ln, x_seat + 0.1, seg=48)
    if washer:
        t = 1.6
        m = m.translate((t, 0, 0)) + turned([(x_seat, 0), (x_seat, washer / 2 - 0.2), (x_seat + 0.2, washer / 2), (x_seat + t - 0.2, washer / 2), (x_seat + t, washer / 2 - 0.2), (x_seat + t, 0)], seg=96)
    return m


def hardware():
    m3 = union([cap_screw(3, 8, top - 0.25 + WASHER, y, z, 17 * i) + washer3(top - 0.25, y, z) for i, (y, z, top) in enumerate(FLANGE_BOLTS + FACE_BOLTS)])
    pegs = union([cap_screw(3, 8, -(X0 + 0.8), -y, z).rotate((0, 0, 180)) for y, z in PEGS])     # heads point backwards
    m6 = []
    for i, p in enumerate((IDLER_L, PUMP, IDLER_R, ALT)):
        seat = X_NUT if p is not ALT else X_ALT2 + 5.0
        m6.append(cap_screw(6, SCREW6, X_NOSE + BRG["w"], p[0], p[1], 11 * i))
        m6.append(hexbar(10.0, seat - 6.0, seat - 0.02, p[0], p[1], 0) - rod(2.96, 100, 160, p[0], p[1], seg=48))
    alt = union([cap_screw(3, 20, X_ALT2 + 7.0 + WASHER, *polar(ALT, ALT_LUG_R, a), 20) + washer3(X_ALT2 + 7.0, *polar(ALT, ALT_LUG_R, a)) for a in ALT_LUGS])
    plug = hex_bolt6(0, 10)
    n2 = np.asarray(FILL_DIR) / np.linalg.norm(FILL_DIR)
    a = np.cross(n2, (0, 0, 1.0))
    a /= np.linalg.norm(a)
    plug = plug.transform(np.stack([n2, a, np.cross(n2, a), np.asarray(FILL_AT) + n2 * 12.52], 1))
    mag = union([rod(P.MAGNET["d"] / 2 - 0.02, X0 + 0.05, X0 + P.MAGNET["h"] + 0.05, y, z, seg=64) for y, z in MAGNETS])
    return dict(front_m3=m3, front_pegs=pegs, front_m6=union(m6), front_alt_screws=alt, front_plug=plug, front_magnets=mag,
                front_bearings=union([bearing686(p[0], p[1]) for p in (IDLER_L, PUMP, IDLER_R, ALT)]))


# ---------------------------------------------------------------------------
# everything: build, place, print position, registry
# ---------------------------------------------------------------------------
def at(m, p):
    return m.translate((0, p[0], p[1]))


def build():
    crank = lambda m: m.rotate((-P.THROW_PIN_A[0], 0, 0))  # noqa: E731   (crank angle 0)
    asm, prt = {}, {}
    asm["cover_front3"] = cover()
    prt["43F_timing_cover"] = lay_down(asm["cover_front3"])
    n = neck()
    asm["pump_neck3"], prt["43N_pump_neck"] = neck_placed(n), lay_down(n, "front")
    d = damper()
    asm["damper3"], prt["44D_damper"] = crank(d), lay_down(d)
    asm["damper3_bolt"] = crank(hex_bolt6(X_HUB, 10, 18))
    pg, ps = pulley(True), pulley(False)
    asm["pulley3_alternator"], asm["pulley3_idler_right"] = at(pg, ALT), at(pg, IDLER_R)
    asm["pulley3_pump"], asm["pulley3_idler_left"] = at(ps, PUMP), at(ps, IDLER_L)
    prt["45P_pulley_grooved"], prt["45Q_pulley_smooth"] = lay_down(pg), lay_down(ps)
    asm["belt3"], prt["45B_belt_TPU"] = belt(), lay_down(belt_free())
    prt["45B_belt_TPU_test_loose"], prt["45B_belt_TPU_test_tight"] = lay_down(belt_free(0.015)), lay_down(belt_free(0.035))   # TPU rolls differ: try all three
    asm["alternator3_front"] = alternator_front()
    prt["45F_alternator_front"] = lay_down(asm["alternator3_front"])
    asm["alternator3_stator"] = stator()
    prt["45S_alternator_stator"] = lay_down(asm["alternator3_stator"], "front")
    asm["alternator3_windings"] = windings()
    prt["45W_alternator_windings"] = lay_down(asm["alternator3_windings"])
    asm.update(hardware())
    return asm, prt


def numbers():
    """What the running belt costs the engine. E, friction and bearing drag are book values, not measured here."""
    pul = list(PULLEYS.items())
    ln, wraps, pull, _ = belt_line(0)
    no_r = belt_path([(y, z, r + BELT_T / 2 + 0.03, t) for n, (y, z, r, t) in pul if n != "idler_right"])[0]
    free = ln / (1 + BELT_STRETCH)
    area = BELT_W * BELT_T - 4 * 0.6 * 0.22
    print(f"belt path {ln:.1f} mm, belt made {free:.1f} mm ({BELT_STRETCH * 100:.1f} % stretch), ring {free / math.pi:.1f} mm across; path without the right idler {no_r:.1f} mm")
    for (n, p), w, v in zip(pul, wraps, pull):
        gap = math.hypot(p[0], p[1]) - 38.0 - p[2]
        print(f"  {n:12s} wrap {w:4.0f} deg, pull {math.hypot(*v):.2f} x belt tension" + (f", {gap:.1f} mm from the damper's rim, {CRANK[2] / p[2] * 120:.0f} RPM at 120" if n != "crank" else f" (y {v[0]:+.2f}, z {v[1]:+.2f}: up, away from the drive belt)"))
    R0 = CRANK[2] / 1000
    for tag, E, mu, brg in (("soft TPU", 10, 0.5, 0.1), ("middle", 25, 0.6, 0.3), ("stiff TPU", 60, 0.7, 1.0)):
        T = E * BELT_STRETCH * area
        k = math.exp(mu * math.radians(wraps[0]))
        slip = 2 * T * (k - 1) / (k + 1) * R0
        bend = 0.3 * E * BELT_W * BELT_T ** 3 / 12 / 15.0 ** 2 * 5              # N at the belt: a third of the bending work is lost at each pulley
        drag = bend * R0 + 4 * brg / 1000 * CRANK[2] / 15.0
        print(f"  {tag:9s} E {E:2d} MPa: tension {T:4.1f} N new; crank pulled up {T * math.hypot(*pull[0]):4.1f} N; drag at the crank {drag * 1000:4.1f} mN m; belt slips at {slip:.3f} N m")
    d = to_trimesh(damper())
    m = 0.041 + 0.013                                                            # sliced damper + bolt and washer, kg
    I = d.moment_inertia[0, 0] / d.volume * m * 1e-6
    w = 2 * math.sqrt(4.0 ** 2 - 3.5 ** 2)
    ln_d = X_SHAFT - P.DAMPER_X0
    press = lambda t: 12 * t * 1000 / (ln_d * w * w)  # noqa: E731
    print(f"damper {m * 1000:.0f} g, inertia {I * 1e6:.0f} kg mm2: a dead stop in 5 ms puts {I * 12.57 / 0.005:.2f} N m on its D joint, in 1 ms {I * 12.57 / 0.001:.2f}")
    print(f"D joint pressure: {press(0.28):.0f} MPa at 0.28 N m, {press(0.98):.0f} MPa at 0.98; the plastic gives way at about 45 MPa = {0.28 * 45 / press(0.28):.2f} N m")
    print(f"push of the damper's rim if it is held: {0.28 / 0.038:.0f} N, first moment of a dead stop {0.98 / 0.038:.0f} N; belt speed at 120 RPM {2 * math.pi * R0 * 2:.2f} m/s")


def registry():
    X = [1, 0, 0]
    ON = dict(order=10, way=X)                       # everything that sits on the cover comes off with it
    A = lambda **k: dict(material="ASA", layer=0.2, walls=3, infill=15, brim=0, supports="none", **k)  # noqa: E731
    out = [
        dict(name="cover_front3", mat="cast_silver", partno="43F", title="timing cover with pump", print="43F_timing_cover.stl", qty=1, press={"front_magnets": 1.0}, **ON,
             **dict(A(), infill=10, brim=4, supports="inside only", note="flat back on the bed, 4 mm brim; pull the support out of the belt room from behind")),
        dict(name="pump_neck3", mat="machined", partno="43N", title="pump outlet neck", print="43N_pump_neck.stl", qty=1, **ON, **dict(A(), brim=3, note="open end down, 3 mm brim; glue in, or use 16 mm aluminium tube")),
        dict(name="damper3", mat="black_satin", partno="44D", title="crank damper", print="44D_damper.stl", qty=1, turns=True, order=20, way=X, press={"main_shaft": 14.0, "belt3": 0.5},
             **dict(A(), walls=4, note="back down, top surface pattern concentric; black ASA, no paint")),
        dict(name="damper3_bolt", mat="steel", title="M6 x 10 hex bolt + 18 mm washer", print=None, qty=1, turns=True, order=20, way=X, price=0.20),
    ]
    for n, y in (("alternator", 1), ("idler_right", 0)):
        out.append(dict(name=f"pulley3_{n}", mat="black_satin", partno="45P", title="grooved pulley", print="45P_pulley_grooved.stl" if y else None, qty=2 if y else 0, press={"front_bearings": 12.0, "belt3": 0.5}, **ON,
                        **dict(A(), walls=4, infill=25, note="back down; black ASA, no paint")))
    for n, y in (("pump", 1), ("idler_left", 0)):
        out.append(dict(name=f"pulley3_{n}", mat="black_satin", partno="45Q", title="smooth pulley", print="45Q_pulley_smooth.stl" if y else None, qty=2 if y else 0, press={"front_bearings": 12.0, "belt3": 0.5}, **ON,
                        **dict(A(), walls=4, infill=25, note="back down; black ASA, no paint")))
    out += [
        dict(name="belt3", mat="rubber", partno="45B", title="accessory belt", print="45B_belt_TPU.stl", qty=1, press={"damper3": 0.5, "pulley3": 0.5}, order=30,
             material="TPU 95A black", layer=0.2, walls=2, infill=0, brim=0, supports="none", note="rolls on and off by hand over the right idler; no straight way off, so it is not in the pull test"),
        dict(name="alternator3_front", mat="cast_silver", partno="45F", title="alternator front half", print="45F_alternator_front.stl", qty=1, **ON, **A(note="flat rear edge on the bed")),
        dict(name="alternator3_stator", mat="black_satin", partno="45S", title="alternator stator", print="45S_alternator_stator.stl", qty=1, **ON, **A(note="front down; black ASA, no paint")),
        dict(name="alternator3_windings", mat="copper", partno="45W", title="alternator windings", print="45W_alternator_windings.stl", qty=1, **ON, **dict(A(note="flat side down; copper silk PLA, or copper paint"), material="PLA silk copper")),
        dict(name="front_m3", mat="steel", title=f"{len(FLANGE_BOLTS) + len(FACE_BOLTS)} x M3 x 8 cap screws + washers", print=None, qty=1, price=0.80, **ON),
        dict(name="front_pegs", mat="steel", title="2 x M3 x 8 cap screws (locate the cover)", print=None, qty=1, price=0.06, **ON),
        dict(name="front_m6", mat="steel", title="4 x M6 x 30 cap screws + 4 M6 lock nuts", print=None, qty=1, price=1.60, press={"cover_front3": 25.0, "alternator3_front": 9.0}, **ON),
        dict(name="front_alt_screws", mat="steel", title="3 x M3 x 20 cap screws", print=None, qty=1, price=0.15, **ON),
        dict(name="front_plug", mat="steel", title="M6 x 10 hex bolt (filler plug)", print=None, qty=1, price=0.10, **ON),
        dict(name="front_bearings", mat="steel", title="4 x 686 bearings", print=None, qty=1, price=1.60, press={"pulley3": 12.0}, **ON),
        dict(name="front_magnets", mat="steel", title="3 x 6 x 3 magnets (as today)", print=None, qty=1, price=0.0, press={"cover_front3": 1.0}, **ON),
    ]
    for p in out:
        p["file"] = p["name"] + ".stl"
    return dict(replaces=["front_cover", "damper", "accessory", "alternator"], parts=out)


def main():
    import time
    t = time.time()
    asm, prt = build()
    for d, folder in ((asm, ASM), (prt, PRINT)):
        for n, m in d.items():
            m = clean(m)
            k = len(pieces(m))
            one = not n.startswith(("front_", "damper3_bolt"))
            b = m.bounding_box()
            save(m, os.path.join(folder, n + ".stl"))
            print(f"  {n:26s} {m.num_tri():7d} triangles {m.volume() / 1000:7.2f} cm3  {b[3] - b[0]:6.1f} x {b[4] - b[1]:6.1f} x {b[5] - b[2]:6.1f} mm" + ("" if k == 1 or not one else f"   NOT ONE PIECE ({k})"), flush=True)
    os.makedirs(REG, exist_ok=True)
    with open(os.path.join(REG, "front.json"), "w") as f:
        json.dump(registry(), f, indent=1)
    print(f"{time.time() - t:.0f} s")


if __name__ == "__main__":
    numbers() if "--numbers" in sys.argv else main()
