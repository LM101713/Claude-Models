"""Looks set "headers": 4-into-1 headers with real bolts, spark plug wires in looms, a distributor.

    python3.13 v2/looks/headers3.py              # builds everything: asm/, print/, reg/headers.json (about 10 seconds)
    python3.13 v2/looks/headers3.py --quick      # the same with plain weld beads (faster, for trying a shape)

How one bank goes together (bank B is the mirror image, shifted by BANK_OFFSET):
    34H face plate   silver like the head. Covers the head's exhaust face and carries the threads for the flange bolts:
                     the printed heads only have two inserts, and exactly those two take the outer bolts.
    33H elbow x 4    flange + weld + first bend. Prints standing on its own flange: no brim, no supports.
    35H bundle       the four tubes from the first bend down to the merge collector, one piece, printed standing on the
                     collector mouth. Goes on the four elbow spigots with glue; the seam hides under a weld bead.
    35T tail pipe    thin open pipe, held by a real band clamp 35K (M3 screw and nut), no glue.
    32H boot x 8, 32L loom bracket x 8 (sits under a flange bolt), 32D wire divider x 2, 39A 39B 39C distributor.
Elbows and bundle become one header on the bench. It comes off as one piece with 12 bolts, as on a real engine.

Everything is a manifold3d solid (closed by construction). Lengths in mm, engine frame: +X front, +Z up, bank A = -Y.
Port frame (u, v, w): origin on the head's outboard face in the middle of the port, u = forward, v = up along the head,
w = straight out of the port.
"""
import json
import math
import os
import sys

import numpy as np
import trimesh
from manifold3d import CrossSection, FillRule, Manifold, Mesh, OpType, triangulate
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec as S  # noqa: E402  (v2's numbers, read only)

C = S.C
QUICK = "--quick" in sys.argv
ASM, PRINT, REG = (os.path.join(HERE, d) for d in ("asm", "print", "reg"))

# ---------------------------------------------------------------------------
# numbers
# ---------------------------------------------------------------------------
H = math.sqrt(0.5)
XA = list(C.BANK_A_CYL_X)                          # ports of bank A, front to rear
YO, PORT_Z = C.BLOCK_Y_OUT, C.DECK_DIST + C.EXH_PORT_Z
P0 = np.array([0.0, (YO - PORT_Z) * H, (YO + PORT_Z) * H])            # port centre on the head's face (x = 0)
U_, V_, N_ = np.array([1.0, 0, 0]), np.array([0, -H, H]), np.array([0, -H, -H])
TUBE_R = 11.5                                      # 23 mm tube = 2.2 inch on the real engine: a big race header
PLATE_T, PAD_T, FLANGE_T = 4.0, 2.0, 5.0           # face plate, its raised port pads, flange: together 11
FACE_W = PLATE_T + PAD_T                           # flange sits here
OUT_W = FACE_W + FLANGE_T
BOLTS = ((16.0, 8.0), (-16.0, 8.0), (-17.0, -8.4)) # flange bolts (u, v). The upper ones of the end ports hit the head's inserts
EAR_R = 5.0
BOOT_UV = (C.PLUG_BOOT["dx"], C.PLUG_BOOT["z"] - C.EXH_PORT_Z)        # (15, -12): the plug sits at the 4th corner
# tubes
STUB, ELBOW_R, LEAN = 12.5, 28.0, 8.0              # straight out of the port, first bend radius, the elbows end leaning this much rearward
PHI, PRINT_UP = 46.0, 40.0                         # collector axis / print direction, degrees from vertical
MERGE = np.array([-83.0, -110.9, -63.5])           # middle of the four tubes where the collector begins
CY, CE = 10.4, 11.2                                # half pitch of the 2 x 2 bundle, across / along
SLOT = ((1, -1), (1, 1), (-1, 1), (-1, -1))        # tubes 0 1 2 3: front low out, front low in, rear high in, rear high out
DROP = (10.0, 2.0, 0.5, 5.0)                       # straight drop after the joint
R2, R3 = (60.0, 34.0, 36.0, 30.0), (90.0, 40.0, 50.0, 27.0)      # as big as the room allows: long sweeps look right
VIA = ((), (((-6.0, -103.0, -12.0), 45.0),), (((-53.0, -104.0, -12.0), 40.0),), ())   # tubes 1 and 2 duck inboard early
SPIGOT_R, SPIGOT_L = 8.2, 8.0
SOCKET_R = SPIGOT_R + C.CLEARANCE + 0.15          # + 0.15 (D140): the builder's printers make holes about 0.3 mm too small, and 4 of these go in at once
COL_L, COL_R = 40.0, 17.5                          # collector length and outlet radius
TAIL_R, TAIL_EXIT, TAIL_X = 32.0, 5.0, -146.0      # tail bend radius, last bit points down by this, end of the pipe
TAIL_WALL = 1.7
# wires
WIRE_R = 1.5                                       # real 3 mm silicone wire
LOOM_Z, LOOM_Y0, PITCH = 61.5, -118.8, 4.4         # flat ribbon of 4 wires beside the valve cover
DIVIDER = (-66.0, 95.0)                            # y, z of the wires at the loose divider behind the head
WIRE_BEND = 12.5
# distributor (engine frame). Its pedestal sits on the roof of the rear end plate, behind the banks
DX, PED_Z0, PED_Z1 = -115.5, 48.0, 63.0            # axis, pedestal bottom and top
BODY_Z0, HOLD_Y = 61.6, 15.9                       # body stands in a pocket; hold-down bolt outside the bowl, so a straight key reaches it
CAP_Z, DECK_Z, TOWER_Z = 87.5, 97.0, 107.0         # cap: joint, deck, tower tips
TOWER_R, TOWER_PCR = 2.85, 8.9                     # 8 towers round the cap, 4 for each bank
SEG = 96

INFO = {}                                          # numbers for the report


# ---------------------------------------------------------------------------
# solids
# ---------------------------------------------------------------------------
def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def solid(v, f):
    m = Manifold(Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)))
    if "noerror" not in str(m.status()).replace(" ", "").lower():
        raise ValueError(f"not closed: {m.status()}")
    return m if m.volume() > 0 else Manifold(Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)[:, ::-1]))


def add(*ms):
    ms = [m for m in ms if m is not None]
    return ms[0] if len(ms) == 1 else Manifold.batch_boolean(ms, OpType.Add)


def skin(rings, closed=False):
    """Solid through a list of equal rings of 3D points; closed = the last ring joins the first (a weld bead)."""
    n, k = len(rings[0]), len(rings)
    v = np.vstack(rings)
    i, j = np.arange(n), (np.arange(n) + 1) % n
    f = []
    for a in range(k if closed else k - 1):
        p, q = a * n, ((a + 1) % k) * n
        f += [np.c_[p + i, p + j, q + j], np.c_[p + i, q + j, q + i]]
    if not closed:
        v = np.vstack([v, rings[0].mean(0), rings[-1].mean(0)])
        a, b, e = n * k, n * k + 1, (k - 1) * n
        f += [np.c_[np.full(n, a), j, i], np.c_[np.full(n, b), e + i, e + j]]
    return solid(v, np.vstack(f))


def tangents(p, closed=False):
    d = np.roll(p, -1, 0) - p if closed else np.diff(p, axis=0)
    d = d / np.linalg.norm(d, axis=1)[:, None]
    if closed:
        t = d + np.roll(d, 1, 0)
    else:
        t = np.vstack([d[:1], d[1:] + d[:-1], d[-1:]])
    return t / np.linalg.norm(t, axis=1)[:, None]


def sweep(path, r, seg=SEG, closed=False):
    """Round bar along a path. r = one radius or one per point."""
    p = np.asarray(path, float)
    if not closed:
        p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-4]]
    r = np.full(len(p), float(r)) if np.isscalar(r) else np.asarray(r, float)
    t = tangents(p, closed)
    a = 2 * np.pi * np.arange(seg) / seg
    u = unit(np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < 0.9 else (0, 1, 0)))
    rings = []
    for c, d, q in zip(p, t, r):
        u = unit(u - d * (u @ d))
        rings.append(c + q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(d, u)))
    if closed:                                      # the frame has turned a little on its way round: turn each ring back a bit
        end = unit(u - t[0] * (u @ t[0]))
        k0 = rings[0][0] - p[0]
        ang = math.atan2(np.cross(unit(k0), end) @ t[0], unit(k0) @ end)
        u, rings = unit(k0), []
        for i, (c, d, q) in enumerate(zip(p, t, r)):
            u = unit(u - d * (u @ d))
            b = a - ang * i / len(p)
            rings.append(c + q * (np.cos(b)[:, None] * u + np.sin(b)[:, None] * np.cross(d, u)))
    return skin(rings, closed)


def frame(m, o, ez, ex=None):
    """Part built round the origin along +Z -> origin at o, +Z along ez."""
    ez = unit(ez)
    ex = np.array([1.0, 0, 0]) if ex is None else np.asarray(ex, float)
    ex = ex - ez * (ex @ ez)
    if np.linalg.norm(ex) < 1e-6:
        ex = np.cross(ez, (0, 1.0, 0))
    ex = unit(ex)
    return m.transform(np.c_[ex, np.cross(ez, ex), ez, np.asarray(o, float)])


def cyl(r, z0, z1, x=0.0, y=0.0, r2=None, n=SEG):
    return Manifold.cylinder(z1 - z0, r, r if r2 is None else r2, n).translate((x, y, z0))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def turned(profile, n=SEG):
    return Manifold.revolve(CrossSection([np.array(profile, float)], FillRule.NonZero), n)


def points(shape, step=0.7):
    """Outline of a shapely polygon as evenly spaced points, counter-clockwise."""
    ring = Polygon(shape.exterior).exterior
    n = max(24, int(ring.length / step))
    p = np.array([ring.interpolate(ring.length * i / n).coords[0] for i in range(n)])
    x, y = p.T
    return p if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else p[::-1]


def inset(p, d):
    a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
    a, b = a / np.linalg.norm(a, axis=1)[:, None], b / np.linalg.norm(b, axis=1)[:, None]
    n1, n2 = np.c_[-a[:, 1], a[:, 0]], np.c_[-b[:, 1], b[:, 0]]
    return p + d / np.maximum(0.4, 1 + (n1 * n2).sum(1))[:, None] * (n1 + n2)


def prism(p, z0, z1, top=0.0, bottom=0.0, steps=5):
    """Outline (points or shapely) from z0 to z1. top: rounded edge radius. bottom: 45 degree chamfer (first layer squish)."""
    p = points(p) if hasattr(p, "exterior") else np.asarray(p, float)
    rings = [(inset(p, bottom), z0), (p, z0 + bottom)] if bottom else [(p, z0)]
    if top:
        for t in np.radians(np.linspace(0, 90, steps + 1)):
            rings.append((inset(p, top * (1 - math.cos(t))), z1 - top * (1 - math.sin(t))))
    else:
        rings.append((p, z1))
    n = len(p)
    v = np.vstack([np.c_[q, np.full(n, z)] for q, z in rings])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    f = []
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        f += [np.c_[a + i, a + j, b + j], np.c_[a + i, b + j, b + i]]
    lo = np.asarray(triangulate([rings[0][0]]))[:, ::-1]
    hi = np.asarray(triangulate([rings[-1][0]])) + (len(rings) - 1) * n
    return solid(v, np.vstack(f + [lo, hi]))


def slab(shape, z0, z1):
    polys = []
    for g in getattr(shape, "geoms", [shape]):
        polys += [np.array(g.exterior.coords)[:-1]] + [np.array(r.coords)[:-1] for r in g.interiors]
    return CrossSection(polys, FillRule.EvenOdd).extrude(z1 - z0).translate((0, 0, z0))


def letter(bank, size, z0, z1, flip):
    """The bank's letter, cut into faces that are hidden later. Bank B parts are built as bank A parts and mirrored at the
    end, so their B goes in mirrored along `flip` and reads right in the finished part."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    t = TextPath((0, 0), bank, size=size, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    g = None
    for q in t.to_polygons():
        if len(q) > 3:
            q = Polygon(q).buffer(0)
            g = q if g is None else g.symmetric_difference(q)
    b = g.bounds
    m = slab(affinity.translate(g, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2), z0, z1)
    return m if bank == "A" else m.mirror(flip)


def smooth(shape, r):
    """Round the inner corners (r) and the outer ones (r / 2) of an outline."""
    s = shape.buffer(r, 24).buffer(-r, 24)
    return s.buffer(-r / 2, 24).buffer(r / 2, 24)


def port(m, k):
    """Port frame of cylinder k (0 = front) -> engine frame."""
    return m.transform(np.c_[U_, V_, N_, P0 + np.array([XA[k], 0, 0])])


def at(k, u, v, w):
    return P0 + np.array([XA[k] + u, 0, 0]) + V_ * v + N_ * w


# ---------------------------------------------------------------------------
# paths
# ---------------------------------------------------------------------------
def arc_path(pts, radii, step=3.0):
    """Straight lines with round corners. Returns the points and, per corner, where its arc starts and ends."""
    pts = [np.asarray(p, float) for p in pts]
    out, ends = [pts[0]], []
    for i in range(1, len(pts) - 1):
        q, t1, t2 = pts[i], unit(pts[i] - pts[i - 1]), unit(pts[i + 1] - pts[i])
        b = math.acos(np.clip(t1 @ t2, -1, 1))
        if b < 1e-4:
            continue
        r = radii[i - 1]
        tl = r * math.tan(b / 2)
        nrm = unit(t2 - t1 * (t1 @ t2))
        c = q - t1 * tl + nrm * r
        n = max(3, int(math.degrees(b) / step))
        for k in range(n + 1):
            g = b * k / n
            out.append(c - nrm * r * math.cos(g) + t1 * r * math.sin(g))
        ends.append(((q - t1 * tl, t1), (q + t2 * tl, t2)))
    out.append(pts[-1])
    return np.array(out), ends


DOWN = np.array([-math.sin(math.radians(LEAN)), 0, -math.cos(math.radians(LEAN))])      # the way every elbow ends
F = np.array([-math.sin(math.radians(PHI)), 0, -math.cos(math.radians(PHI))])           # collector axis, flow direction
E_ = np.array([math.cos(math.radians(PHI)), 0, -math.sin(math.radians(PHI))])           # across the collector, front-low
Y_ = np.array([0, 1.0, 0])
UP_BUNDLE = np.array([math.sin(math.radians(PRINT_UP)), 0, math.cos(math.radians(PRINT_UP))])
OUTLET = MERGE + F * COL_L


def elbow_path():
    """Port frame: out of the flange, first bend, end J (all elbows are the same part)."""
    d = np.array([DOWN @ U_, DOWN @ V_, DOWN @ N_])
    tl = ELBOW_R * math.tan(math.acos(d[2]) / 2)
    c1 = np.array([0, 0, STUB + tl])
    j = c1 + d * tl
    p, _ = arc_path([(0, 0, FACE_W), c1, j + d * 0.001], [ELBOW_R], 2.0)
    return p, j, d


def tube_path(k):
    """Bundle tube k from its joint J to the collector. Returns points, joint, bead positions."""
    _, j, _ = elbow_path()
    j = at(k, *j)
    q = MERGE + SLOT[k][0] * CE * E_ + SLOT[k][1] * CY * Y_
    a, b = 20.0, 20.0
    for _ in range(400):                             # corner points so that straight + bends just fill the way
        c2, c3 = j + DOWN * a, q - F * b
        n2 = np.array(VIA[k][0][0]) if VIA[k] else c3
        n3 = np.array(VIA[k][-1][0]) if VIA[k] else c2
        a = 0.5 * a + 0.5 * (R2[k] * math.tan(math.acos(np.clip(DOWN @ unit(n2 - c2), -1, 1)) / 2) + DROP[k])
        b = 0.5 * b + 0.5 * (R3[k] * math.tan(math.acos(np.clip(F @ unit(c3 - n3), -1, 1)) / 2) + 1.0)
    pts = [j, c2] + [np.array(p) for p, _ in VIA[k]] + [c3, q]
    path, ends = arc_path(pts, [R2[k]] + [r for _, r in VIA[k]] + [R3[k]])
    return path, j, ends


# ---------------------------------------------------------------------------
# weld beads
# ---------------------------------------------------------------------------
def bead_line(p, r=1.0, closed=True, pitch=1.25):
    """Row of overlapping puddles ("stack of dimes") along a line of points."""
    p = np.asarray(p, float)
    q = np.vstack([p, p[:1]]) if closed else p
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n_p = max(3, int(round(s[-1] / pitch)))
    m = n_p * (3 if QUICK else 6)
    t = np.linspace(0, s[-1], m + (0 if closed else 1), endpoint=not closed)
    pts = np.c_[[np.interp(t, s, q[:, i]) for i in range(3)]].T
    ph = (t / s[-1] * n_p) % 1.0
    rr = r * (0.90 + 0.10 * (1 - ph) ** 0.8)                                          # every puddle lies a little over the next one
    if not closed:
        rr[0], rr[-1] = r * 0.3, r * 0.3
    return sweep(pts, rr, 12, closed)


def bead_ring(o, d, r, size=1.0):
    d = unit(d)
    u = unit(np.cross(d, (0, 1.0, 0) if abs(d[1]) < 0.9 else (1.0, 0, 0)))
    a = 2 * np.pi * np.arange(180) / 180
    return bead_line(o + (r - 0.35 * size) * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(d, u)), 1.3 * size)


# ---------------------------------------------------------------------------
# header parts, bank A
# ---------------------------------------------------------------------------
def flange_shape(grow=0.0):
    """Flange outline in (u, v): three bolt ears round the tube, a bite out of the 4th corner for the spark plug."""
    d = Point(0, 0).buffer(15.0, 48)
    s = unary_union([unary_union([Point(b).buffer(EAR_R, 32), Point(0, 0).buffer(11.0, 48)]).convex_hull for b in BOLTS] + [d])
    s = unary_union([s, unary_union([Point(b).buffer(EAR_R, 32) for b in BOLTS[:2]]).convex_hull])
    s = smooth(s, 5.0).buffer(grow, 24)
    bite = Point(BOOT_UV).buffer(6.4 - grow, 48)
    s = s.difference(bite)
    return max(getattr(s, "geoms", [s]), key=lambda g: g.area).buffer(-1.0, 24).buffer(1.0, 24)


def face_plate(bank):
    """34H / 34J. Flat back on the bed. Port pads and plug bosses stand 2 mm proud, as on a machined casting."""
    fp = C.EXH_FLANGE_PLATE
    x0, x1 = C.BLOCK_X_MIN + fp["end_inset"], C.BLOCK_X_MAX - fp["end_inset"]
    v0, v1 = fp["z0"] - C.EXH_PORT_Z, fp["z1"] - C.EXH_PORT_Z
    base = smooth(rect(x0, v0, x1, v1), 4.0)
    m = [prism(points(base, 1.0), 0, PLATE_T, 1.2, 0.3)]
    pads = [affinity.translate(flange_shape(1.4), x, 0) for x in XA]
    clip = rect(x0 + 0.6, v0 + 0.6, x1 - 0.6, v1 - 0.6)
    for x, g in zip(XA, pads):
        g = g.intersection(clip).buffer(-0.8, 16).buffer(0.8, 16)
        m.append(prism(g, PLATE_T - 1, FACE_W, 0.6))
        m.append(prism(Point(x + BOOT_UV[0], BOOT_UV[1]).buffer(6.9, 48).intersection(clip).buffer(-0.8, 16).buffer(0.8, 16), PLATE_T - 1, FACE_W, 0.6))
    m = add(*m)
    cut = []
    for k, x in enumerate(XA):
        cut.append(cyl(C.PLUG_BOOT["shaft_d"] / 2 + 0.25, -1, FACE_W + 1, x + BOOT_UV[0], BOOT_UV[1]))
        for i, (u, v) in enumerate(BOLTS):
            thru = (k == 0 and i == 0) or (k == len(XA) - 1 and i == 1)              # these two go on into the head's inserts
            r = 2.0 if thru else C.M3_SELFTAP / 2                                     # roomy: head and plate may shrink differently
            cut += [cyl(r, -1, FACE_W + 1, x + u, v, n=48), cyl(r, FACE_W - 0.5, FACE_W + 0.01, x + u, v, r2=r + 0.5, n=48)]
        cut.append(letter(bank, 9.0, FACE_W - 0.5, FACE_W + 1, (1, 0, 0)).translate((x, 0, 0)))        # hidden under the flange
    return m - add(*cut)


def elbow(bank):
    """33H / 33J: flange, fillet weld, stub and first bend, spigot. Port frame."""
    p, j, d = elbow_path()
    m = add(prism(flange_shape(), FACE_W, OUT_W, 1.0, 0.4), sweep(p, TUBE_R),
            bead_ring(np.array([0, 0, OUT_W + 0.35]), (0, 0, 1), TUBE_R + 0.45, 1.25))
    sp = add(cyl(SPIGOT_R, -2, SPIGOT_L - 1), cyl(SPIGOT_R, SPIGOT_L - 1, SPIGOT_L, r2=SPIGOT_R - 1))
    sp = sp - letter(bank, 8.0, SPIGOT_L - 0.6, SPIGOT_L + 1, (0, 1, 0))
    m = add(m, frame(sp, j, d))
    return m - add(*[cyl((C.M3_CLEAR + C.HOLE_COMP) / 2, 0, OUT_W + 1, u, v, n=48) for u, v in BOLTS])


def lobes(a):
    """Radius of the outline round the 2 x 2 tubes (each grown by a) as a function of the angle in the plane E_, Y_."""
    th = 2 * np.pi * np.arange(240) / 240
    d = np.c_[np.cos(th), np.sin(th)]
    best = np.zeros(len(th))
    for se, sy in SLOT:
        c = np.array([se * CE, sy * CY])
        b = d @ c
        q = a * a - c @ c + b * b
        best = np.maximum(best, np.where(q > 0, b + np.sqrt(np.maximum(q, 0)), 0))
    return d, best


def collector():
    """Merge collector: a cup shaped like four tubes that turns into one round pipe."""
    d, cup = lobes(TUBE_R + 1.1)
    cup = (np.roll(cup, 1) + 2 * cup + np.roll(cup, -1)) / 4                       # a hair of radius in the grooves
    rings = []
    for t in np.r_[-3.0, np.linspace(0, COL_L - 9.0, 26), COL_L + 6.0]:
        g = np.clip(t / (COL_L - 9.0), 0, 1)
        g = g * g * (3 - 2 * g)
        rho = (1 - g) * cup + g * COL_R
        rings.append(MERGE + F * t + (d[:, :1] * rho[:, None]) * E_ + (d[:, 1:] * rho[:, None]) * Y_)
    return skin(rings), rings[0]


def crease(pa, pb):
    """Line of the weld between two tubes that grow into each other: their outer meeting line, on the outboard side and the other."""
    from scipy.spatial import cKDTree
    def dense(p):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        t = np.arange(0, s[-1], 1.0)
        return np.c_[[np.interp(t, s, p[:, i]) for i in range(3)]].T
    a, b = dense(pa), dense(pb)
    dist, i = cKDTree(b).query(a)
    t = tangents(a)
    lines = {1: [], -1: []}
    for q, o, e, dd in zip(a, b[i], t, dist):
        if dd < 2 * TUBE_R - 0.35:
            n = unit(np.cross(e, o - q))
            for s in lines:
                lines[s].append((q + o) / 2 + s * n * (math.sqrt(TUBE_R ** 2 - dd * dd / 4) + 0.1))
    return [np.array(v) for v in lines.values() if len(v) > 6]


def bundle(bank):
    """35H / 35J: the four tubes with the merge collector. Engine frame."""
    m, cut, paths = [], [], []
    for k in range(4):
        p, j, ends = tube_path(k)
        paths.append(p)
        q = np.vstack([p, p[-1] + F * 6])
        m.append(sweep(q, TUBE_R))
        m.append(bead_ring(j + DOWN * 1.35, DOWN, TUBE_R + 0.05))                     # covers the glue joint
        marks = [ends[0][1], ends[-1][0]]                                              # end of the second bend, start of the last one
        if k == 3:                                                                     # its second bend ends right behind the joint
            marks = marks[1:]
        for o, d in marks:
            m.append(bead_ring(o, d, TUBE_R + 0.05))
        cut.append(frame(add(cyl(SOCKET_R, -1, SPIGOT_L + 0.6), cyl(SOCKET_R + 0.6, -0.01, 0.6, r2=SOCKET_R)), j, DOWN))
        cut.append(frame(letter(bank, 8.0, SPIGOT_L, SPIGOT_L + 1.2, (0, 1, 0)), j, DOWN, (1, 0, 0)))
    c, lip = collector()
    m.append(c)
    m.append(bead_line(lip + F * 1.2, 0.95))
    for a, b in ((0, 1), (2, 3), (0, 3), (1, 2)):
        for line in crease(paths[a], paths[b]):
            m.append(bead_line(line, 1.0, False))
    m = add(*m) - add(*cut)
    return m.trim_by_plane(tuple(UP_BUNDLE), float(OUTLET @ UP_BUNDLE)), paths


def tail_path():
    x = np.array([-math.cos(math.radians(TAIL_EXIT)), 0, -math.sin(math.radians(TAIL_EXIT))])
    tl = TAIL_R * math.tan(math.acos(F @ x) / 2)
    c = OUTLET + F * (6.5 + tl)
    end = c + x * ((TAIL_X - c[0]) / x[0])
    return arc_path([OUTLET - F * 8, c, end], [TAIL_R], 2.0), x, end


def tail():
    """35T: thin pipe, rolled lip at the open end. The same part on both banks. Engine frame, bank A."""
    (p, ends), x, end = tail_path()
    lip = turned([(0, 0), (COL_R + 0.5, 0), (COL_R + 1.1, 0.6), (COL_R + 1.1, 2.6), (COL_R, 3.7), (0, 3.7)])
    m = add(sweep(p, COL_R), frame(lip, end, -x), bead_ring(ends[0][1][0], x, COL_R + 0.05, 1.0))
    inner = np.vstack([p, p[-1] + x * 3])
    m = m - sweep(inner, COL_R - TAIL_WALL) - frame(cyl(COL_R - TAIL_WALL + 0.7, -0.01, 0.7, r2=COL_R - TAIL_WALL), end, -x)
    return m.trim_by_plane(tuple(-UP_BUNDLE), float(-OUTLET @ UP_BUNDLE))


CLAMP_W, CLAMP_GAP = 9.0, 2.6


def clamp():
    """35K: band clamp round the joint collector / tail, a real M3 x 16 and nut pull it tight. Built along +Z, ears at +X."""
    ri = COL_R + 0.15
    w = CLAMP_W / 2
    ring = turned([(ri, -w), (ri + 1.7, -w), (ri + 1.7, -w + 1.4), (ri + 2.9, -w + 2.6), (ri + 2.9, w - 2.6), (ri + 1.7, w - 1.4), (ri + 1.7, w), (ri, w)])
    ears = prism(smooth(rect(ri + 0.8, -6.6, ri + 9.4, 6.6), 2.0), -w, w, 0.7, 0.4) - cyl(ri, -w - 1, w + 1)
    m = add(ring, ears) - box(ri - 3, ri + 20, -CLAMP_GAP / 2, CLAMP_GAP / 2, -w - 1, w + 1)
    x = ri + 5.9
    return m - cyl((C.M3_CLEAR + C.HOLE_COMP) / 2, -20, 20, n=32).rotate((90, 0, 0)).translate((x, 0, 0))


CLAMP_EAR = unit(-E_ * 0.9 + Y_ * -0.35)               # ears point up and back, a little outboard: seen, but inside |y| 135


# ---------------------------------------------------------------------------
# plug wires
# ---------------------------------------------------------------------------
ARM = np.array([math.sin(math.radians(27.0)), math.cos(math.radians(27.0)), 0.0])     # the boot's arm in the port frame: up between two flanges
BOOT_W, ARM_L, BOOT_BEND = 16.2, 17.0, 6.0
UP_BOOT = unit(ARM + np.array([0, 0, -1.0]))                                          # both legs rise at 45 degrees on the printer


def boot():
    """32H: 90 degree boot, a 9 mm shaft for the head's crush socket and a hole for 3 mm wire. Port frame, port at (0, 0)."""
    o = np.array([*BOOT_UV, 0.0])
    shaft = C.PLUG_BOOT["shaft_l"]
    corner, end = o + (0, 0, BOOT_W), o + (0, 0, BOOT_W) + ARM * ARM_L
    p, _ = arc_path([o + (0, 0, FACE_W + 0.05), corner, end], [BOOT_BEND], 6.0)
    body = sweep(p, np.interp(np.linspace(0, 1, len(p)), [0, 0.62, 1.0], [4.9, 4.7, 3.6]), 64)
    m = [body, cyl(C.PLUG_BOOT["shaft_d"] / 2, -shaft + 0.6, FACE_W + 0.3).translate(o), cyl(3.9, -shaft, -shaft + 0.6, r2=4.5).translate(o),
         cyl(5.6, FACE_W + 0.05, FACE_W + 1.4).translate(o), cyl(5.6, FACE_W + 1.4, FACE_W + 2.2, r2=4.8).translate(o)]
    for i in range(3):                                                                # strain relief rings at the wire end
        m.append(frame(turned([(0, -0.9), (3.6, -0.9), (4.5 - 0.2 * i, -0.3), (4.5 - 0.2 * i, 0.3), (3.6, 0.9), (0, 0.9)], 48), end - ARM * (5.6 - 2.3 * i), ARM))
    m = add(*m) - frame(cyl(WIRE_R + 0.12, -11.0, 1.0, n=32), end, ARM)
    return m.trim_by_plane(tuple(UP_BOOT), float((corner - UP_BOOT * (4.7 - 1.2 - BOOT_BEND * (math.sqrt(2) - 1))) @ UP_BOOT))      # small flat to print on


def wire_path(k, bank):
    """Wire of cylinder k (0 = front), bank A frame: boot, hook up into the ribbon beside the cover, round the rear
    corner, across behind the head, distributor. The front cylinder's wire lies next to the engine, the rear one
    outermost: each one leaves the ribbon without crossing another."""
    r = WIRE_BEND
    end = np.array([*BOOT_UV, BOOT_W]) + ARM * ARM_L
    y, x = LOOM_Y0 - PITCH * k, C.BLOCK_X_MIN - 3.4 - PITCH * k
    q = np.array([0, y, LOOM_Z]) - P0
    vk, wk = q @ V_, q @ N_
    vh = max(vk, end[1] + 1.454 * r + 0.8)                                            # room for a full bend above the boot
    turn = end + ARM * ((vh - end[1]) / ARM[1])
    t = math.radians(22.5 + 45.0 * k)                                                 # its tower, on its own bank's side
    tx, ty = DX - (0 if bank == "A" else C.BANK_OFFSET) + TOWER_PCR * math.cos(t), -TOWER_PCR * math.sin(t)     # bank B is built in A's frame and shifted later
    top = TOWER_Z + 1.5 + 11.0 * math.tan(math.radians(61.0))
    slope = (DIVIDER[1] - LOOM_Z) / (DIVIDER[0] - y)                                    # all four pass the divider side by side
    tower = [(x, -33.0, LOOM_Z + slope * (-33.0 - y)), (tx, ty, top), (tx, ty, TOWER_Z - 7.5)]
    pts = [at(k, *(end - ARM * 9.5)), at(k, *turn), at(k, 9.0, vh, BOOT_W), at(k, -9.0, vk, wk), (x, y, LOOM_Z)] + tower
    if math.hypot(vh - vk, BOOT_W - wk) < 0.5:                                         # outermost wire: already in line
        return fit_path(pts[:2] + pts[4:], [r, 12.0 + PITCH * k, 25.0, 11.0])
    return fit_path(pts, [r, 16.0, 16.0, 12.0 + PITCH * k, 25.0, 11.0])


def fit_path(pts, radii):
    """arc_path, but a corner gets a smaller radius when its straights are too short. Remembers the tightest bend."""
    pts = [np.asarray(p, float) for p in pts]
    L = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    out = []
    for i in range(1, len(pts) - 1):
        b = math.acos(np.clip(unit(pts[i] - pts[i - 1]) @ unit(pts[i + 1] - pts[i]), -1, 1))
        room = min(L[i - 1] * (1.0 if i == 1 else 0.6), L[i] * (1.0 if i == len(pts) - 2 else 0.6))
        out.append(min(radii[i - 1], 0.98 * room / max(1e-6, math.tan(b / 2))))
        if b > 0.3:
            INFO["wire_bend"] = min(INFO.get("wire_bend", 99.0), out[-1])
    p, _ = arc_path(pts, out, 6.0)
    return p


def comb(n=4, base=1.6):
    """Outline (a, b) of a bar with n snap-in clips for 3 mm wire along a, opening towards +b, and the holes to cut.
    Clip centres at a = i * PITCH, b = 0."""
    r = WIRE_R + 0.05
    bar = rect(-r - 1.3, -r - base, (n - 1) * PITCH + r + 1.3, 1.0).buffer(-0.7).buffer(0.7, 8)
    cut = []
    for i in range(n):
        a = i * PITCH
        cut += [Point(a, 0).buffer(r, 24), rect(a - 1.2, 0, a + 1.2, 3), Polygon([(a - 1.2, 0.35), (a + 1.2, 0.35), (a + 1.8, 1.3), (a - 1.8, 1.3)])]
    return bar, unary_union(cut)


LOOM_W, TAB_T = 6.4, 1.6


def loom():
    """32L: wire bracket under the upper rear flange bolt. One outline pushed 7 mm along the engine: prints lying on its
    side, and being the same from both sides it fits both banks. Port frame of its flange, bolt at u = -16."""
    bu, bv = BOLTS[1]
    w0 = OUT_W
    def vw(y, z):                                    # engine (y, z) -> port frame (v, w)
        q = np.array([0, y, z]) - P0
        return q @ V_, q @ N_
    # the comb lies level in the engine: a = outboard, b = up
    o, a, b = np.array(vw(LOOM_Y0, LOOM_Z)), np.array(vw(-1, 0)) - np.array(vw(0, 0)), np.array(vw(0, 1)) - np.array(vw(0, 0))
    bar, holes = (affinity.affine_transform(g, [a[0], b[0], a[1], b[1], o[0], o[1]]) for g in comb())
    foot = rect(bv - 3.6, w0, bv + 5.2, w0 + TAB_T)
    j0, j1 = np.array([bv + 4.4, w0 + TAB_T / 2]), o + a * PITCH * 1.05 - b * 3.0
    arm = LineString([j0, j0 + np.array([3.0, 0.0]), j1]).buffer(TAB_T / 2 + 0.15, 12)
    shape = unary_union([bar, foot, arm]).buffer(0.8, 8).buffer(-0.8, 8).difference(holes)
    pts = [(v, w) for v, w in shape.exterior.coords]
    m = slab(Polygon(pts), -LOOM_W / 2, LOOM_W / 2)
    m = m.transform(np.array([[0, 0, 1.0, bu], [1.0, 0, 0, 0], [0, 1.0, 0, 0]]))       # (v, w, u) -> (u, v, w)
    return m - cyl((C.M3_CLEAR + C.HOLE_COMP) / 2, w0 - 1, w0 + TAB_T + 0.01, bu, bv, n=32)


def divider_flat():
    bar, holes = comb()
    return slab(bar.difference(holes), -3.0, 3.0)


def divider(bank):
    """32D: the same comb without a foot, keeps the four wires together halfway to the distributor. Engine frame, bank A."""
    paths = [wire_path(k, bank) for k in range(4)]
    y = DIVIDER[0]
    pt, tg = [], []
    for p in paths:
        i = np.argmin(np.abs(p[:-1, 1] + p[1:, 1] - 2 * y))
        t = unit(p[i + 1] - p[i])
        s = (y - p[i, 1]) / (p[i + 1, 1] - p[i, 1])
        pt.append(p[i] + (p[i + 1] - p[i]) * s)
        tg.append(t)
    t = unit(np.mean(tg, 0))
    a = unit((pt[3] - pt[0]) - t * ((pt[3] - pt[0]) @ t))
    b = np.cross(t, a)
    b = b if b[2] > 0 else -b
    m = divider_flat()
    ez = np.cross(a, b)
    return m.transform(np.c_[a, b, ez, pt[0]]), (a, b, ez, pt[0])


# ---------------------------------------------------------------------------
# distributor, engine frame
# ---------------------------------------------------------------------------
def hold_down(grow=0.0):
    """Foot of the distributor with its clamp arm, outline in (x, y)."""
    arm = unary_union([Point(DX, 4.0).buffer(4.2, 24), Point(DX, HOLD_Y).buffer(3.5, 24)]).convex_hull
    return smooth(unary_union([Point(DX, 0).buffer(7.6, 48), arm]), 3.0).buffer(grow, 24)


def dist_pedestal():
    """39A, black like the block. A notch fits the ridge of the end plate, a hook drops behind it: it cannot slide.
    Held by thin double-sided tape on the two slopes (nothing to screw into on a printed block)."""
    x0, x1 = -121.8, -108.55
    foot = smooth(rect(x0, -13.5, x1, HOLD_Y + 4.0), 3.0)
    top = hold_down(1.7).intersection(rect(x0, -30, x1, 30))
    m = Manifold.hull(add(prism(foot, PED_Z0, PED_Z0 + 5.0, 0, 0.3), prism(top, PED_Z1 - 3.0, PED_Z1, 0.8)))
    g = 0.2                                                                           # room for the tape
    roof = Polygon([(-30, 56.6 + g - 30), (0, 56.6 + g), (30, 56.6 + g - 30), (30, 0), (-30, 0)])
    m = m - slab(roof, -118.25 - g, x1 + 5).transform(np.array([[0, 0, 1.0, 0], [1.0, 0, 0, 0], [0, 1.0, 0, 0]]))
    return m - slab(hold_down(0.15), BODY_Z0, PED_Z1 + 1) - cyl(C.M3_SELFTAP / 2, PED_Z0 + 2.0, PED_Z1, DX, HOLD_Y, n=32)


def dist_body():
    """39B, silver: foot with clamp arm, shaft housing, bowl. Stands on its flat foot on the printer."""
    z, r, b = BODY_Z0, 6.2, 11.8
    prof = [(0, z), (r, z), (r, 67.0), (r + 0.9, 67.9), (r + 0.9, 69.0), (r, 69.9), (r, 71.0), (b - 0.8, 71.0 + b - r), (b, 77.4), (b, 79.6),
            (b - 0.7, 80.3), (b - 0.7, 81.3), (b, 82.0), (b, 84.6), (b + 0.7, 85.3), (b + 0.7, CAP_Z), (0, CAP_Z)]
    m = add(prism(hold_down(), z, z + 3.0, 0.7), turned(prof).translate((DX, 0, 0)), cyl(5.0, CAP_Z - 1, CAP_Z + 1.8, DX, 0))
    return m - cyl((C.M3_CLEAR + C.HOLE_COMP) / 2, z - 1, z + 4, DX, HOLD_Y, n=32) - cyl(C.M3_SELFTAP / 2, CAP_Z - 7.0, CAP_Z + 3, DX, 0, n=32)


def dist_cap():
    """39C, black: round cap with 8 towers, the coil under the middle (so there is no coil wire to miss). One real screw in
    the centre holds it. Prints as it sits, base down."""
    r = 12.6
    prof = [(0, CAP_Z), (r - 0.3, CAP_Z), (r, CAP_Z + 0.3), (r, CAP_Z + 3.0), (r - 0.9, CAP_Z + 3.9), (r - 0.9, DECK_Z - 1.6), (r - 1.4, DECK_Z - 0.5),
            (r - 2.4, DECK_Z), (4.6, DECK_Z), (4.6, DECK_Z + 1.4), (4.0, DECK_Z + 2.0), (0, DECK_Z + 2.0)]
    m, cut = [turned(prof)], []
    for i in range(8):
        t = math.radians(22.5 + 45.0 * i)
        x, y = TOWER_PCR * math.cos(t), TOWER_PCR * math.sin(t)
        q = TOWER_R
        m.append(turned([(0, CAP_Z + 4), (q + 0.35, CAP_Z + 4), (q + 0.35, DECK_Z + 1.0), (q, DECK_Z + 2.2), (q, TOWER_Z - 0.5), (q - 0.5, TOWER_Z), (0, TOWER_Z)], 48).translate((x, y, 0)))
        cut.append(cyl(WIRE_R + 0.12, TOWER_Z - 8.5, TOWER_Z + 1, x, y, n=32))
    cut += [cyl((C.M3_CLEAR + C.HOLE_COMP) / 2, CAP_Z - 1, DECK_Z + 4, n=32), cyl(5.2, CAP_Z - 1, CAP_Z + 2.0)]
    return (add(*m) - add(*cut)).translate((DX, 0, 0))


# ---------------------------------------------------------------------------
# real hardware (origin on the bearing face, head along +Z)
# ---------------------------------------------------------------------------
def screw(length, n=40):
    """M3 socket head cap screw. Thread drawn at its core size, so its own hole does not count as a hit."""
    head = turned([(0, 0), (2.63, 0), (2.75, 0.12), (2.75, 2.72), (2.47, 3.0), (0, 3.0)], n) - cyl(1.45, 1.4, 4, n=6)
    return add(head, turned([(0, -length), (0.95, -length), (1.3, -length + 0.35), (1.3, 0.05), (0, 0.05)], 24))


def nut():
    e = 2.75 / math.cos(math.pi / 6)
    return (cyl(e, 0, 2.4, n=6) ^ turned([(0, 0), (2.8, 0), (e, 0.25), (e, 2.15), (2.8, 2.4), (0, 2.4)], 48)) - cyl(1.45, -1, 4, n=24)


# ---------------------------------------------------------------------------
# out
# ---------------------------------------------------------------------------
def tidy(m):
    """Same shape without the slivers that open up when an STL rounds the points to 32 bit."""
    for tol in (1e-4, 3e-4, 1e-3):
        m = m.simplify(tol)
        q = m.to_mesh()
        t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3].astype(np.float32), np.asarray(q.tri_verts), process=False)
        t.merge_vertices(digits_vertex=5)
        t.update_faces(t.nondegenerate_faces())
        if t.is_watertight:
            return t
    raise ValueError("mesh does not close")


def save(m, folder, name):
    t = tidy(m)
    n = len(m.decompose())
    if n != 1 and not name.startswith(("wires", "screws", "flange_bolts")):       # bought things
        raise ValueError(f"{name}: {n} pieces")
    os.makedirs(folder, exist_ok=True)
    t.export(os.path.join(folder, name))
    return len(t.faces), t.volume / 1000


def lay(m, up):
    """Turn a part so that `up` points up on the printer, put it on z = 0."""
    m = m.transform(np.linalg.inv(np.vstack([frame_matrix(up), [0, 0, 0, 1]]))[:3, :4])
    b = m.bounding_box()
    return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def frame_matrix(ez):
    ez = unit(ez)
    ex = np.array([1.0, 0, 0]) if abs(ez[0]) < 0.9 else np.array([0, 1.0, 0])
    ex = unit(ex - ez * (ex @ ez))
    return np.c_[ex, np.cross(ez, ex), ez, np.zeros(3)]


def other_bank(m):
    """Bank A part -> bank B: mirror image, shifted forward by the bank offset."""
    return m.mirror((0, 1, 0)).translate((C.BANK_OFFSET, 0, 0))


def build():
    parts, printed = [], {}
    wA, wB = [0.0, -H, -H], [0.0, H, -H]                      # straight off the port face
    how = dict(material="ASA", layer=0.2, walls=3, infill=15, brim=0, supports="none")

    def put(name, m, mat, no, title, way, order, pr=None, **kw):
        tri, vol = save(m, ASM, name + ".stl")
        e = dict(name=name, file=name + ".stl", mat=mat, partno=no, title=title, print=pr, order=order)
        if way is not None:
            e["way"] = [round(float(v), 4) for v in way]
        e.update(kw)
        parts.append(e)
        print(f"  {name:20s} {tri:7d} triangles {vol:6.1f} cm3", flush=True)

    def prn(no, fname, m, up, qty, **kw):
        f = f"{no}_{fname}.stl"
        p = lay(m, up)
        save(p, PRINT, f)
        b = p.bounding_box()
        printed[no] = dict(print=f, qty=qty, size=[round(b[i + 3] - b[i]) for i in range(3)], **{**how, **kw})
        return f

    def entry(no, i):
        """Print facts go into the first entry of a part only, with the number to print."""
        e = printed[no]
        return dict(pr=e["print"], **{k: v for k, v in e.items() if k not in ("print", "size")}) if i == 0 else dict(pr=e["print"], qty=0)

    # ---- plates (bank B: built like A with a mirrored letter, then mirrored)
    to_face = np.c_[U_, V_, N_, P0]
    for bank, no, w in (("A", "34H", wA), ("B", "34J", wB)):
        m = face_plate(bank)
        prn(no, f"exhaust_face_{bank}", m if bank == "A" else m.mirror((1, 0, 0)), (0, 0, 1), 1, note="flat back on the bed")
        m = m.transform(to_face)
        put(f"exhaust_face_{bank}", m if bank == "A" else other_bank(m), "cast_silver", no, f"exhaust face plate, bank {bank}", w, 10, **entry(no, 0))

    # ---- boots
    b = boot()
    prn("32H", "plug_boot", b, UP_BOOT, 8, layer=0.2, walls=3, infill=20, brim=4, note="stands on the flat at its corner, both legs rise at 45 degrees")
    for bank in "AB":
        for k in range(4):
            m = port(b, k)
            put(f"plug_boot_{bank}{k + 1}", m if bank == "A" else other_bank(m), "rubber", "32H", "spark plug boot", wA if bank == "A" else wB, 20,
                press={f"head_{bank}": 30.0}, **entry("32H", k + 4 * (bank == "B")))

    # ---- header: elbows + bundle + tail + clamp move as one
    off = {"A": [0, -1, 0], "B": [0, 1, 0]}
    bundles = {}
    for bank, no, no2 in (("A", "33H", "35H"), ("B", "33J", "35J")):
        e = elbow(bank)
        prn(no, f"header_elbow_{bank}", e if bank == "A" else e.mirror((1, 0, 0)), (0, 0, 1), 4, layer=0.16, note="stands on its flange")
        for k in range(4):
            m = port(e, k)
            put(f"header_elbow_{bank}{k + 1}", m if bank == "A" else other_bank(m), "stainless", no, "header flange and first bend", off[bank], 30, **entry(no, k))
        bu, paths = bundle(bank)
        prn(no2, f"header_bundle_{bank}", bu if bank == "A" else bu.mirror((0, 1, 0)), UP_BUNDLE, 1, layer=0.16, infill=10, brim=8,
            note="stands on the collector mouth, four tubes up")
        bundles[bank] = bu
    j = tube_path(0)[1]                                                               # test piece: top end of one tube with its socket and bead
    test = add(sweep([j, j + DOWN * 24], TUBE_R), bead_ring(j + DOWN * 1.35, DOWN, TUBE_R + 0.05)) - frame(
        add(cyl(SOCKET_R, -1, SPIGOT_L + 0.6), cyl(SOCKET_R + 0.6, -0.01, 0.6, r2=SOCKET_R)), j, DOWN)
    prn("T35", "joint_test", test, -DOWN, 1, layer=0.16)
    t = tail()
    (_, _), xdir, _ = tail_path()
    prn("35T", "tail_pipe", t, -xdir, 2, layer=0.16, walls=4, infill=0, brim=4, note="stands on its open end")
    cl = clamp()
    prn("35K", "band_clamp", cl, (0, 0, 1), 2, walls=4, infill=100, note="lies flat")
    cA = frame(cl, OUTLET, F, CLAMP_EAR)
    for bank in "AB":
        f = (lambda m: m) if bank == "A" else other_bank
        no = "35H" if bank == "A" else "35J"
        put(f"header_bundle_{bank}", f(bundles[bank]), "stainless", no, "four tubes and merge collector", off[bank], 30, **entry(no, 0))
        put(f"tail_pipe_{bank}", f(t), "stainless", "35T", "open tail pipe", off[bank], 30, **entry("35T", "AB".index(bank)))
        put(f"band_clamp_{bank}", f(cA), "machined", "35K", "band clamp", off[bank], 30, **entry("35K", "AB".index(bank)))

    # ---- looms, bolts
    lo = loom()
    prn("32L", "loom_bracket", lo, (1, 0, 0), 8, walls=3, infill=100, note="lies on its side")
    for bank in "AB":
        for k in range(4):
            m = port(lo, k)
            put(f"loom_{bank}{k + 1}", m if bank == "A" else other_bank(m), "black_satin", "32L", "wire bracket", wA if bank == "A" else wB, 35, **entry("32L", k + 4 * (bank == "B")))
    s10, s16 = [], []
    for k in range(4):
        for i, (u, v) in enumerate(BOLTS):
            long = (k == 0 and i == 0) or (k == 3 and i == 1)
            (s16 if long else s10).append(port(screw(16.0 if long else 10.0).translate((u, v, OUT_W + (TAB_T if i == 1 else 0))), k))
    for bank in "AB":
        f = (lambda m: m) if bank == "A" else other_bank
        w = wA if bank == "A" else wB
        put(f"flange_bolts_{bank}", f(add(*s10, *s16)), "steel", "H", "M3 x 10 (10) and M3 x 16 (2) socket head, stainless", w, 40, qty=1, price=0.5,
            press={"exhaust_face": 1.0, "head_": 1.0})
    sc = frame(screw(16.0), cA_point(1), cA_dir())
    nu = frame(nut(), cA_point(-1), -cA_dir())
    for bank in "AB":
        f = (lambda m: m) if bank == "A" else other_bank
        put(f"screws_clamp_{bank}", f(add(sc, nu)), "steel", "H", "M3 x 16 + nut", off[bank], 30, qty=1, price=0.04, press={"band_clamp": 1.0})

    # ---- wires
    lengths = {}
    for bank in "AB":
        ws = []
        for k in range(4):
            p = wire_path(k, bank)
            lengths[f"{bank}{k + 1}"] = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
            ws.append(sweep(p, WIRE_R, 20))
        w = add(*ws)
        put(f"wires_{bank}", w if bank == "A" else other_bank(w), "red", "H", "3 mm silicone wire", None, 60, qty=1, price=0.6,
            press={"loom": 1.0, "wire_divider": 1.0, "dist_cap": 1.0, "plug_boot": 1.0})
        d, ax = divider(bank)
        if bank == "A":
            prn("32D", "wire_divider", divider_flat(), (0, 0, 1), 2, walls=3, infill=100, note="lies flat")
        put(f"wire_divider_{bank}", d if bank == "A" else other_bank(d), "black_satin", "32D", "wire divider", None, 61, **entry("32D", "AB".index(bank)))
    INFO["wires"] = lengths

    # ---- distributor
    dp, db, dc = dist_pedestal(), dist_body(), dist_cap()
    up = [0, 0, 1]
    prn("39A", "distributor_pedestal", dp, up, 1, note="stands as it sits on the engine")
    prn("39B", "distributor_body", db, up, 1, note="stands on its flat foot")
    prn("39C", "distributor_cap", dc, up, 1, note="towers up")
    put("dist_pedestal", dp, "black_cast", "39A", "distributor pedestal", up, 50, **entry("39A", 0))
    put("dist_body", db, "machined", "39B", "distributor body with hold-down clamp", up, 51, **entry("39B", 0))
    put("dist_cap", dc, "black_satin", "39C", "distributor cap", up, 53, **entry("39C", 0))
    put("screws_hold_down", screw(10.0).translate((DX, HOLD_Y, BODY_Z0 + 3.0)), "steel", "H", "M3 x 10", up, 52, qty=1, price=0.03)
    put("screws_cap", screw(16.0).translate((DX, 0, DECK_Z + 2.0)), "steel", "H", "M3 x 16", up, 54, qty=1, price=0.03)
    return parts, printed, paths


def cA_dir():
    """The clamp screw's direction (across the ears)."""
    return unit(np.cross(F, unit(CLAMP_EAR - F * (CLAMP_EAR @ F))))


def cA_point(s):
    ex = unit(CLAMP_EAR - F * (CLAMP_EAR @ F))
    return OUTLET + ex * (COL_R + 0.15 + 5.9) + s * cA_dir() * 6.6


def main():
    parts, printed, paths = build()
    os.makedirs(REG, exist_ok=True)
    with open(os.path.join(REG, "headers.json"), "w") as f:
        json.dump(dict(replaces=["header_", "collector", "boot", "header_plate"], parts=parts), f, indent=1)
    print("print sizes:", {k: v["size"] for k, v in printed.items()})
    print("wire lengths (mm):", {k: round(v) for k, v in INFO["wires"].items()}, " tightest bend %.1f" % INFO["wire_bend"])


if __name__ == "__main__":
    main()
