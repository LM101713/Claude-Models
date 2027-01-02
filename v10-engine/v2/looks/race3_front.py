"""Stock car front for race3.py: flat cover with water pump and small alternator, two toothed belts, oil pump with three hoses.

Nothing here runs on bearings. What turns is the hub: crank damper and crank pulley in one piece. The belts stand still
round it with 1.3 mm of air, each in one piece with its pulleys.
"""
import math

import numpy as np

import front3 as F
from front3_tools import P, Cast, Point, Polygon, box, disc, hexbar, hull, pieces, polar, rod, shapely, slab, soft, turned, union, unary_union

R2 = math.sqrt(0.5)
X0, X_IN, X_FACE, XD, X_SHAFT = F.X0, F.X_IN, F.X_FACE, F.XD, F.X_SHAFT

# ---------------------------------------------------------------------------
# numbers
# ---------------------------------------------------------------------------
PITCH, TOOTH = 3.3, 0.95               # toothed belt as on race engines, to scale; radius of a tooth
BELT_T = 1.5                           # back of the belt
BELT_W = 6.0
XA, XB = 156.2, 163.6                  # back edge of the oil pump's belt, of the water pump's belt
teeth_r = lambda n: n * PITCH / (2 * math.pi)  # noqa: E731
N_CRANK, N_OIL, N_WATER, N_ALT = 24, 34, 38, 20
R_CRANK, R_OIL, R_WATER, R_ALT = (teeth_r(n) for n in (N_CRANK, N_OIL, N_WATER, N_ALT))
AIR = 1.3                              # standing belt to turning pulley
WATER, ALT, OIL = (0.0, 62.0), (-57.0, 37.0), (60.0, -29.0)
ROTOR2 = (68.0, -38.0)                 # second rotor of the oil pump: gives its oval body
PUMP_R, X_PUMP0, X_PUMP1 = 13.0, 126.0, 152.5
PORT_Y, PORT_Z = 67.0, -54.0           # hoses leave the pump here, straight down
HOSE_X = (130.0, 139.3, 148.6)
HOSE_R, NUT_R, HOSE_FLAT, HOSE_BEND = 3.3, 4.3, 2.7, 17.0
BLOCK = (22.0, 37.0, -93.5, -74.5)     # the block where the hoses end: y, y, z, z
HOSE_Z = -83.5
ALT_R, X_ALT = 18.0, 149.0
DAMPER_R, X_DAMP = 33.0, 154.6
X_HUB = 170.0
IDLER_R, IDLER_S = 7.0, 39.0           # tensioner of the oil pump's belt: the belt's second hold, so it cannot tilt onto the crank pulley
SPIGOT = 9.0                           # hex across the flats that keeps a belt from turning

BOLTS = [(s * y, z, t) for s in (-1, 1) for y, z, t in
         ((11.0, 91.0, 127.0), (33.0, 77.5, 127.0), (47.5, -13.0, 127.0), (43.5, -36.0, 127.0), (34.0, -60.0, 127.0))] + [(-29.5, -88.0, 127.0)]


def idler_at():
    """Middle of the tensioner: under the lower run of the oil pump's belt, touching its back."""
    r1, r2 = R_CRANK + AIR + TOOTH + BELT_T, R_OIL + BELT_T
    d = math.hypot(*OIL)
    u = np.array(OIL) / d
    v = np.array((u[1], -u[0]))                                                    # down, away from the middle
    a = (r1 - r2) / d
    n = a * u + math.sqrt(1 - a * a) * v
    t = np.array((-n[1], n[0]))
    t = t if t @ u > 0 else -t
    return tuple(n * (r1 + IDLER_R - 0.4) + t * IDLER_S)


def seg_dist(c, p, q, r0, r1):
    """Distance field of a round bar that runs from p to q (x, y, z), radius r0 to r1."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    v = q - p
    w = (c.X - p[0], c.Y - p[1], c.Z - p[2])
    t = np.clip((w[0] * v[0] + w[1] * v[1] + w[2] * v[2]) / (v @ v), 0, 1)
    d = np.sqrt(sum((w[i] - t * v[i]) ** 2 for i in range(3)))
    return (d - (r0 + t * (r1 - r0))).astype(np.float32)


def pump_shape(grow=0.0):
    """The oil pump seen from the front: two rotors side by side, flat pad below for the hoses."""
    a = hull(disc(*OIL, PUMP_R), disc(*ROTOR2, PUMP_R))
    return unary_union([a, shapely.box(PORT_Y - 7.5, PORT_Z, PORT_Y + 7.5, PORT_Z + 12)]).buffer(grow, quad_segs=24)


def outline():
    low = Polygon([(-46, 8), (-47, -28), (-38.5, -46), (-31, -64), (-27.5, -94.4), (27.5, -94.4), (31, -64), (38.5, -46), (47, -28), (46, 8)])
    up = Polygon([(-46, 6), (-52, 16), (-52, 44), (-34, 73), (-26, 84), (-14, 93), (14, 93), (26, 84), (34, 73), (52, 44), (52, 16), (46, 6)])
    g = unary_union([low, up, disc(*ALT, ALT_R + 1.0), pump_shape(2.2), hull(disc(*OIL, 14), disc(38, -10, 12), disc(38, -40, 8)), shapely.box(*(BLOCK[0], BLOCK[2] - 0.9, BLOCK[1] + 1.5, BLOCK[3] + 1.5))])
    g = soft(unary_union([g] + [disc(y, z, 5.4) for y, z, _ in BOLTS]), 3.0)
    return g & shapely.box(-120, -94.4, 120, 120)


def casting(draft):
    c = Cast((X0 - 1.5, 161.0), (-80, 86), (-98, 101), 0.9 if draft else 0.5)
    out = outline()
    c.F = c.block(c.flat(out), 123.4, 1.3, 0.04)
    c.add(c.block(c.flat(soft(out.buffer(-6.0), 3)), 126.6, 1.6, 0.06), 1.5)                         # raised field: a milled plate
    # housing over the hidden drive, straight sides and a flat face
    tun = soft(hull(disc(0, 0, 29.5), disc(0, -72.0, 15.2), shapely.box(-15.2, -86, 15.2, -72)), 2)
    c.add(c.block(c.flat(shapely.box(-27, -94.4, 27, -78)), 126.8, 1.6, 0.0), 2.0)
    c.add(c.block(c.flat(tun), X_FACE, 1.8, 0.04), 2.5)
    for y in (-9.0, 0.0, 9.0):                                                      # three ribs down the housing
        c.rib((y, -38), (y * 0.72, -80), 2.2, (X_FACE + 1.5, X_FACE + 1.2), 1.4, 0.7)
    for a in (150, 180, 210, 330, 0, 30):                                            # and webs that stiffen its foot
        p, q = polar((0, 0), 28.0, a), polar((0, 0), 43.0, a)
        c.rib(p, q, 2.2, (139.5, 126.5), 2.0)
    for s in (-1, 1):
        c.rib((s * 17, -58), (s * 33, -61), 2.2, (138.5, 126.5), 2.0)
    # water pump: round body, long nose, two legs down to the block, inlet on top
    r = np.hypot(c.Y - WATER[0], c.Z - WATER[1])
    c.add(c.block(r - 24.0, 137.5, 3.5, 0.06), 3.0)
    c.add(c.block(r - 15.0, 143.0, 2.5, 0.10), 3.0)
    for s in (-1, 1):
        c.add(seg_dist(c, (128.5, s * 10.0, 62.0), (127.5, s * 37.0, 41.0), 9.5, 8.6), 4.5)
        foot = hull(disc(s * 37 - 7.5, 47.5, 4.6), disc(s * 37 + 7.5, 34.5, 4.6), disc(s * 37, 41, 9.5))
        c.add(c.block(c.flat(foot), 129.6, 0.9, 0.03), 1.5)
    c.post(*WATER, 8.6, XB, 0.5, 3.0, 0.015)
    c.stub((131.0, 11.0, 78.0), (0.62, 0.30, 0.72), 7.6, 17.5, 4.0)
    for k in range(6):                                                              # bolts of the pump's cover
        y, z = polar(WATER, 20.0, 60 * k + 30)
        c.post(y, z, 2.9, 138.6, 0.5, 1.2)
    # small alternator
    r = np.hypot(c.Y - ALT[0], c.Z - ALT[1])
    c.add(c.block(r - ALT_R, X_ALT, 3.0, 0.0), 2.5)
    c.post(*ALT, 6.0, XB, 0.5, 2.5, 0.01)
    c.rib((-42, 22), (-26, 10), 3.0, (132.0, 138.0), 2.5)
    c.rib((-44, 47), (-24, 56), 3.0, (132.0, 132.0), 2.5)
    q = idler_at()
    c.post(*q, 6.0, XA, 0.5, 3.0, 0.02)
    c.rib(q, (q[0] - 12.0, q[1] + 4.0), 2.6, (150.0, 141.0), 2.0)
    # foot of the oil pump, block for the hoses
    c.add(c.block(c.flat(pump_shape(1.2)), X_PUMP0, 1.0, 0.03), 2.0)
    b = shapely.box(BLOCK[0], BLOCK[2], BLOCK[1], BLOCK[3])
    c.add(c.block(c.flat(b.buffer(-4.0).buffer(4.0, quad_segs=24)), 153.5, 1.5, 0.0), 1.5)
    for y, z, t in BOLTS:
        c.post(y, z, 4.5, t, 0.8, 2.2)
    for y, z in F.PEGS:
        c.post(y, z, 4.6, X0 + 11.6, 1.2, 3)
    c.no_undercut()
    return c.solid(0.012)


def cap(x, y, z, turn=0.0, d=3.0):
    """Head of a cap screw, printed in, standing on x."""
    s = d / 3.0
    return rod(2.75 * s, x - 0.6, x + 2.6 * s, y, z, seg=40) - hexbar(2.5 * s, x + 1.2 * s, x + 4, y, z, turn)


def cover(draft=False):
    m = casting(draft).trim_by_plane((1, 0, 0), X0)
    cut, add = [], []
    belt, heads = F.drive_room()
    cut += [slab(belt, X0 - 1, X_IN), slab(heads, X0 - 1, X0 + 5.05), rod(P.SHAFT_D / 2 + 1.5, X0, X_FACE + 9)]
    cut.append(rod(29.0, X_FACE, X_FACE + 5))
    for y, z in F.MAGNETS:
        a, b = F.crush_bore("magnet_6_thin", X0 - 0.5, X0 + P.MAGNET["h"] + P.MAGNET_DEPTH_CLEAR, y, z, "lo")
        cut.append(a)
        add.append(b)
    for y, z in F.PEGS:
        cut += [rod(P.M3_SELFTAP / 2, X0 - 1, X0 + 9.6, y, z), rod(P.hole["M3_CBORE"] / 2, X0 - 1, X0 + 0.8, y, z)]
    # water pump: hex for the belt, M3 x 8 in front; alternator: round peg
    y, z = WATER
    cut.append(rod(30, XB, XB + 9, y, z))
    add.append(hexbar(SPIGOT, XB - 0.5, XB + 3.0, y, z, 0) - rod(P.M3_SELFTAP / 2, XB - 7.0, XB + 9, y, z, seg=32))
    cut.append(rod(P.M3_SELFTAP / 2, XB - 7.0, XB + 9, y, z, seg=32))
    cut.append(rod(15.9, 143.0, XB, y, z) - rod(8.7, 142, XB + 1, y, z) - rod(15.0, 142, 143.01, y, z))
    cut.append(rod(20, XB, XB + 9, *ALT))
    add.append(rod(3.5, XB - 0.5, XB + 3.0, *ALT, seg=64))
    cut.append(rod(6.9, XA, XA + 9, *idler_at()))
    add.append(rod(3.5, XA - 0.5, XA + 3.0, *idler_at(), seg=64))
    # alternator: cooling slots in front and round the side, one groove between its two halves
    for k in range(18):
        a = math.radians(20 * k)
        s = box(X_ALT - 2.2, X_ALT + 1, -1.1, 1.1, 8.6, 15.0).rotate((math.degrees(a), 0, 0))
        cut.append(s.translate((0, *ALT)))
    for k in range(24):
        s = box(133.5, 143.5, -1.0, 1.0, ALT_R - 1.5, ALT_R + 2).rotate((15 * k + 7.5, 0, 0)).translate((0, *ALT))
        cut.append(s ^ slab(disc(*ALT, ALT_R + 1.5) - shapely.box(-41.0, -100, 100, 100), 120, 160))
    cut.append((rod(ALT_R + 3, 130.2, 131.2, *ALT) - rod(ALT_R - 0.9, 129, 132, *ALT)) ^ slab(Point(ALT).buffer(25) - shapely.box(-41.5, -100, 100, 100), 120, 160))
    # inlet: faced, shallow bore
    n = np.array((0.62, 0.30, 0.72)) / np.linalg.norm((0.62, 0.30, 0.72))
    p = np.array((131.0, 11.0, 78.0))
    cut += [F.rod_dir(14, p + n * 16.0, n, 9), F.rod_dir(5.4, p + n * 9.0, n, 12)]
    add.append((F.rod_dir(8.6, p + n * 11.0, n, 2.2) - F.rod_dir(5.4, p + n * 9.0, n, 12)))
    # oil pump: one M3 x 16 from behind, oval spigot that stops it from turning
    cy, cz = (OIL[0] + ROTOR2[0]) / 2, (OIL[1] + ROTOR2[1]) / 2
    cut.append(slab(pump_shape(0.5), X_PUMP0, X_PUMP1 + 5))                          # flat seat, nothing of the casting stands over it
    add.append(slab(pump_shape(-7.0), X_PUMP0 - 0.5, X_PUMP0 + 2.0))
    hole = [rod(P.hole["M3_CLEAR"] / 2 + 0.1, X0 - 1, X_PUMP0 + 5, cy, cz, seg=48), rod(3.3, X0 - 1, X0 + 3.4, cy, cz, seg=48)]
    # hoses: one groove across the block, 3 mm deep
    g = NUT_R + 0.3
    cut.append(box(122.5, 200, BLOCK[1] - 3.0, BLOCK[1] + 9, HOSE_Z - g, HOSE_Z + g))
    for i, (y, z, t) in enumerate(BOLTS):
        cut.append(rod(3.9, t - 0.25, t + 8, y, z))
        add.append(cap(t - 0.25, y, z, 17 * i))
    for s in (-1, 1):
        for dy, dz in ((-7.5, 6.5), (7.5, -6.5)):
            add.append(cap(129.6, s * 37 + dy, 41 + dz, 11 * dy))
    o = outline()
    cut.append(slab(o.buffer(8) - o.buffer(-0.45), X0 + 2.0, X0 + 2.7))
    m = m - union(cut) + union(add) - union(hole)
    return sorted(pieces(m), key=lambda q: -q.volume())[0]


# ---------------------------------------------------------------------------
# oil pump and hoses
# ---------------------------------------------------------------------------
def oil_pump():
    """Three stages between two end plates, all in one. Prints standing on its back."""
    full, core = pump_shape(), pump_shape(-1.0)
    L = X_PUMP1 - X_PUMP0
    m = slab(core, X_PUMP0, X_PUMP1)
    edge = [X_PUMP0, X_PUMP0 + 3.0] + [X_PUMP0 + 3.0 + (L - 6.0) * k / 3 for k in (1, 2, 3)] + [X_PUMP1]
    for a, b in zip(edge[:-1], edge[1:]):                                           # plates with a fine dark joint between them
        m += slab(full, a + (0.0 if a == X_PUMP0 else 0.35), b - 0.35)
    # front bearing plate, nose, hex for the belt
    m += slab(hull(disc(*OIL, 9.5), disc(*ROTOR2, 7.0)), X_PUMP1 - 0.4, X_PUMP1 + 1.5)
    m += rod(6.6, X_PUMP1, XA, *OIL, seg=64) + hexbar(SPIGOT, XA - 0.5, XA + 3.0, *OIL, 0)
    for y, z in bolts_pump():
        m += cap(X_PUMP1 - 0.35, y, z, 0, 2.6)
    cy, cz = (OIL[0] + ROTOR2[0]) / 2, (OIL[1] + ROTOR2[1]) / 2
    m -= slab(pump_shape(-6.6), X_PUMP0 - 1, X_PUMP0 + 2.4)
    m -= rod(P.M3_SELFTAP / 2, X_PUMP0 - 1, X_PUMP0 + 14.0, cy, cz, seg=32)
    m -= rod(P.M3_SELFTAP / 2, XA - 8.0, XA + 9, *OIL, seg=32)
    return m


def bolts_pump():
    """6 bolts that hold the stages, 3.4 mm inside the edge of the oval."""
    ring = hull(disc(*OIL, PUMP_R - 3.3), disc(*ROTOR2, PUMP_R - 3.3)).exterior
    return [(q.x, q.y) for q in (ring.interpolate((k + 0.5) / 6, normalized=True) for k in range(6))]


def hose(x):
    """One hose with its two nuts, flat behind (bed side). Goes straight down from the pump, round the corner, into the block."""
    zc, yc = HOSE_Z + HOSE_BEND, PORT_Y - HOSE_BEND
    arc = [(yc + HOSE_BEND * math.cos(t), zc - HOSE_BEND * math.sin(t)) for t in np.linspace(0, math.pi / 2, 48)]
    pts = [(PORT_Y, PORT_Z - 0.15)] + [(PORT_Y, zc + 0.5)] + arc + [(yc - 0.5, HOSE_Z), (BLOCK[1] - 2.8, HOSE_Z)]
    fine = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(2, int(math.dist(a, b) / 0.8))
        fine += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    fine.append(pts[-1])
    import intake3 as I
    m = I.tube([(x, *q) for q in fine], HOSE_R, seg=48)
    z0 = PORT_Z - 0.15
    for p, n in (((x, PORT_Y, z0), (0, 0, -1)), ((x, BLOCK[1] - 2.8, HOSE_Z), (0, 1, 0))):
        p, n = np.asarray(p, float), np.asarray(n, float)
        k = 2.6 if n[1] else 0.0                                                    # the block hides this much
        m += F.rod_dir(NUT_R, p, n, 2.6 + k, seg=48) + F.rod_dir(NUT_R - 0.5, p + n * (2.4 + k), n, 1.0, seg=48) + F.rod_dir(NUT_R, p + n * (3.2 + k), n, 3.6, seg=6) + F.rod_dir(NUT_R - 0.35, p + n * (6.6 + k), n, 1.6, seg=48, r2=HOSE_R)
    return m.trim_by_plane((1, 0, 0), x - HOSE_FLAT)


# ---------------------------------------------------------------------------
# belts and turning hub
# ---------------------------------------------------------------------------
def along(pts, step):
    """Points on a closed line, one tooth apart."""
    ln = shapely.LineString(pts + [pts[0]])
    n = round(ln.length / step)
    return [ln.interpolate(k / n, normalized=True) for k in range(n)]


def gear(y, z, n, skip=None):
    """Toothed pulley, seen from the front. skip: no tooth gaps where the belt lies on it."""
    r = teeth_r(n)
    gaps = [polar((y, z), r + 0.15, 360.0 * k / n) for k in range(n)]
    if skip is not None:
        gaps = [g for g in gaps if not skip.contains(Point(polar((y, z), r + 0.8, math.degrees(math.atan2(g[1] - z, g[0] - y)))))]
    return Point(y, z).buffer(r, quad_segs=48) - unary_union([disc(*g, TOOTH) for g in gaps]) if gaps else Point(y, z).buffer(r, quad_segs=48)


def belt_set(x, wheels, screw, idler=None):
    """Belt and its pulleys in one piece. wheels: (y, z, teeth); the first one is the crank, which turns inside with AIR all round."""
    k = R_CRANK + AIR + TOOTH
    pul = [(0.0, 0.0, k, 1)] + [(y, z, teeth_r(n), 1) for y, z, n in wheels]
    ring = lambda e: F.belt_path([(y, z, r + e, t) for y, z, r, t in pul], 64)[2]  # noqa: E731
    inner = Polygon(ring(0.0))
    band = Polygon(ring(BELT_T)) - inner
    teeth = unary_union([disc(q.x, q.y, TOOTH) for q in along(ring(0.0), PITCH)]) & Polygon(ring(0.3))
    m = slab(unary_union([band, teeth]).buffer(0), x, x + BELT_W)
    for y, z, n in wheels:
        r = teeth_r(n)
        g = gear(y, z, n, band)
        m += slab(g, x, x + BELT_W)
        m += turned([(x + BELT_W - 0.02, 0), (x + BELT_W - 0.02, r + BELT_T - 0.3), (x + BELT_W + 0.5, r + BELT_T + 0.2), (x + BELT_W + 1.0, r + BELT_T + 0.2), (x + BELT_W + 1.0, 0)], y, z, 160)
        # dished face with round holes, as turned from the solid
        if r > 14:
            m -= turned([(x + 3.4, 8.6), (x + 3.4, r - 5.0), (x + 9, r - 2.0), (x + 9, 7.4)], y, z, 128)
            for i in range(6):
                m -= rod(2.6, x - 1, x + 9, *polar((y, z), (8.6 + r - 5.0) / 2, 60 * i + 15), seg=48)
        else:
            m -= turned([(x + 5.6, 5.2), (x + 5.6, r - 2.2), (x + 9, r - 1.4), (x + 9, 4.6)], y, z, 96)
    if idler:                                                                       # smooth wheel on the back of the belt, with its own peg hole
        m += turned([(x, 0), (x, IDLER_R), (x + BELT_W, IDLER_R), (x + BELT_W + 0.5, IDLER_R + 0.6), (x + BELT_W + 1.0, IDLER_R + 0.6), (x + BELT_W + 1.0, 0)], *idler, 128)
        m += cap(x + BELT_W + 1.0, *idler) - rod(9, x, x + BELT_W + 0.5, *idler)
        m -= rod(3.9, x - 1, x + 3.4, *idler, seg=64)
    for i, (y, z, n) in enumerate(wheels):
        if i == screw:                                                              # hex socket behind, M3 x 8 in front
            m -= hexbar(SPIGOT + 0.6, x - 1, x + 3.4, y, z, 0) + rod(P.hole["M3_CLEAR"] / 2, x, x + 12, y, z, seg=48) + rod(3.3, x + BELT_W, x + 12, y, z, seg=48)
        else:
            m -= rod(3.9, x - 1, x + 3.4, y, z, seg=64)
            m += cap(x + BELT_W + 1.0, y, z)
    return m


def belts():
    a = belt_set(XA, [(*OIL, N_OIL)], 0, idler_at())
    b = belt_set(XB, [(*ALT, N_ALT), (*WATER, N_WATER)], 1)
    return a, b


def hub():
    """Damper and toothed crank pulley in one piece, on the D end of the shaft. Prints with its back flat down."""
    r = DAMPER_R
    m = turned([(XD, 0), (XD, r - 0.8), (XD + 0.8, r), (XD + 4.2, r), (XD + 4.6, r - 0.5), (XD + 5.0, r), (X_DAMP - 1.0, r), (X_DAMP, r - 1.0), (X_DAMP, r - 4.6), (X_DAMP - 2.4, r - 7.0),
                (X_DAMP - 2.4, R_CRANK + 5.0), (X_DAMP, R_CRANK + 2.6), (X_DAMP, 0)], seg=240)
    m += slab(gear(0, 0, N_CRANK), X_DAMP - 1, X_HUB)
    m += turned([(X_HUB - 0.1, 0), (X_HUB - 0.1, 9.2), (X_HUB + 1.3, 9.2), (X_HUB + 1.6, 8.9), (X_HUB + 1.6, 0)], seg=96) + hexbar(10.0, X_HUB + 1.5, X_HUB + 5.0, corner=0.7)
    for k in range(6):                                                              # bolts in the groove of the damper
        m += cap(X_DAMP - 2.4, *polar((0, 0), (R_CRANK + 5.0 + r - 7.0) / 2, 60 * k + 15), 0, 3.0)
    for k in range(36):                                                             # degree marks on the edge
        s = 1.2 if k % 9 else 3.0
        m -= box(X_DAMP - s, X_DAMP + 1, -0.3, 0.3, r - 0.9, r + 1).rotate((10 * k, 0, 0))
    flat = P.SHAFT_D / 2 - P.SHAFT_FLAT_DEPTH + 0.15
    m -= rod(4.25, XD - 1, X_SHAFT, seg=128) - box(XD - 2, X_SHAFT + 1, -9, 9, flat, 9)
    return m.rotate((-P.THROW_PIN_A[0], 0, 0))


def build(put, real, E, draft=False):
    X, BACK = (1, 0, 0), None
    S, B, D = E.SILVER, E.BLACK, E.DARK
    hw = F.hardware()
    put("front_cover_r", cover(draft), S, "R11", "front cover with water pump", X, brim=4, infill=10, press={"front_magnets": 1.0},
        note="flat back down; tree supports from the bed only, in the hollow at the back")
    real("front_magnets", hw["front_magnets"], "magnet 6 x 3", 3, 10, X, {"front_cover_r": 1.0})
    real("front_pegs", hw["front_pegs"], "M3 x 8, from behind", 2, 10, X)
    put("oil_pump", oil_pump(), D, "R12", "oil pump", X, layer=0.16, walls=3, infill=20, brim=3, note="stands on its open back")
    cy, cz = (OIL[0] + ROTOR2[0]) / 2, (OIL[1] + ROTOR2[1]) / 2
    real("oil_pump_screw", F.cap_screw(3, 16, -(X0 + 3.38), -cy, cz).rotate((0, 0, 180)), "M3 x 16, from behind", 1, 10, X, {"oil_pump": 30.0})
    for i, x in enumerate(HOSE_X):
        put(f"oil_hose_{i + 1}", hose(x), B, "R13", "oil hose", X, qty=3 if i == 0 else 0, file="oil_hose", brim=3, walls=3, note="flat side down")
    a, b = belts()
    put("turning_hub_r", hub(), D, "R14", "damper with crank pulley, turns", X, order=20, turns=True, layer=0.16, walls=4, press={"main_shaft": 14.0}, note="flat back down")
    put("belt_oil", a, B, "R15", "belt of the oil pump", X, order=30, brim=3, walls=3, note="flat back down; stands still")
    put("belt_water", b, B, "R16", "belt of the water pump", X, order=31, brim=3, walls=3, note="flat back down; stands still")
    real("belt_screws", union([F.cap_screw(3, 8, XA + BELT_W + 0.02, *OIL), F.cap_screw(3, 8, XB + BELT_W + 0.02, *WATER)]), "M3 x 8", 2, 32, X, {"oil_pump": 30.0, "front_cover_r": 30.0})
    return BACK
