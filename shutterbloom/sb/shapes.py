"""The 2D animation cels: silhouettes as a function of a phase, in millimetres.

Every silhouette goes through `printable`, which removes slivers and closes slots that a
0.4 mm nozzle cannot draw.
"""

import math

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

NOZZLE = 0.42


def printable(g, wall=0.80, gap=0.4):
    """Morphological open (drop anything thinner than `wall`) and close (fill slots < `gap`)."""
    g = g.buffer(gap / 2, 12).buffer(-gap / 2, 12)
    g = g.buffer(-wall / 2, 12).buffer(wall / 2, 12)
    g = g.simplify(0.02)
    if g.geom_type == "MultiPolygon":
        g = max(g.geoms, key=lambda p: p.area)
    return Polygon(g.exterior, [h for h in g.interiors if Polygon(h).area > 0.3])


def bone(a, b, ra, rb, n=20):
    """Tapered capsule."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return unary_union([Point(*a).buffer(ra, n), Point(*b).buffer(rb, n)]).convex_hull


def chain(pts):
    return unary_union([bone(p[:2], q[:2], p[2], q[2]) for p, q in zip(pts, pts[1:])])


def arc(a, b, bulge, n=8):
    """Points from a to b along a parabola that bulges to the left of a->b by `bulge` x length."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    nrm = np.array([-d[1], d[0]])
    t = np.linspace(0, 1, n + 1)[:-1, None]
    return (a + d * t + nrm * bulge * 4 * t * (1 - t)).tolist()


# =====================================================================================
# bat, seen from above, flying towards +y; wingspan 1 when fully spread
# =====================================================================================


def bat(phase, span):
    """phase 0..1: 0 = wings fully spread (downstroke), 0.5 = folded back (upstroke)."""
    a = 0.5 + 0.5 * math.cos(2 * math.pi * phase)          # 1 spread, 0 folded
    f = 1 - a
    s = 0.33 + 0.19 * a                                     # half span
    wrist = (0.50 * s + 0.01, 0.17 + 0.04 * f)
    tip = (s, 0.03 - 0.23 * f)
    e1 = (0.68 * s, -0.12 - 0.17 * f)
    e2 = (0.36 * s, -0.165 - 0.10 * f)
    root = (0.05, -0.07 - 0.03 * f)
    pts = [(0.0, 0.185)]
    pts += [(0.036, 0.185), (0.098, 0.315), (0.108, 0.15)]  # ear
    pts += arc((0.085, 0.07), wrist, -0.06)
    pts += arc(wrist, tip, 0.08)
    pts += arc(tip, e1, -0.24)
    pts += arc(e1, e2, -0.28)
    pts += arc(e2, root, -0.14)
    pts += [root, (0.0, -0.27)]
    right = pts
    left = [(-x, y) for x, y in reversed(right[1:-1])]
    g = Polygon(right + left).buffer(0)
    return affinity.scale(g, span, span, origin=(0, 0))


# =====================================================================================
# T. rex, seen from the side, running towards +x; origin on the ground below the hip
# =====================================================================================

THIGH, SHIN, META, TOE = 3.5, 3.4, 2.1, 1.7


def _leg(phase, hip, k):
    """One leg at gait phase 0..1 (0 = foot furthest forward, about to land)."""
    p = (phase % 1.0) * 2 * math.pi
    if p < math.pi:      # stance: the foot travels backwards on the ground
        x = 3.9 * math.cos(p)
        y, heel = 0.0, 0.15 + 0.75 * (p / math.pi) ** 2
    else:                # swing: forwards and up
        x = 3.9 * math.cos(p)
        y = 2.9 * math.sin(p - math.pi) ** 1.0
        heel = 0.9 - 0.75 * (p - math.pi) / math.pi + 0.35 * math.sin(p - math.pi)
    ball = np.array([x + 0.2, y + 0.45])
    ankle = ball + META * np.array([-math.sin(heel), math.cos(heel)])
    hip = np.asarray(hip, float)
    d = ankle - hip
    L = min(np.linalg.norm(d), THIGH + SHIN - 0.05)
    base = math.atan2(d[1], d[0])
    c = (THIGH**2 + L * L - SHIN**2) / (2 * THIGH * L)
    knee = hip + THIGH * np.array([math.cos(base + math.acos(c)), math.sin(base + math.acos(c))])
    lift = -0.5 * math.sin(max(0.0, p - math.pi))
    toe = ball + TOE * np.array([math.cos(lift), math.sin(lift) if y > 0.05 else 0.0])
    return unary_union([
        bone(hip, knee, 1.75 * k, 1.0 * k),
        bone(knee, ankle, 0.95 * k, 0.62 * k),
        bone(ankle, ball, 0.60 * k, 0.55 * k),
        bone(ball, toe, 0.55 * k, 0.45 * k),
    ])


def trex(phase, length=17.0):
    """phase 0..1 = half a stride: at phase 1 the legs have swapped, which a silhouette
    cannot tell apart, so the 8 cels loop without a seam."""
    k = 1.0
    bob = 0.45 * math.cos(2 * math.pi * phase)
    nod = 0.25 * math.sin(2 * math.pi * phase)
    hip = np.array([0.0, 6.9 + bob])
    X = lambda x, y: (hip[0] + x, hip[1] + y)
    body = chain([
        (*X(-0.4, 0.2), 2.15), (*X(2.6, 0.9), 2.0), (*X(4.3, 2.3), 1.45), (*X(5.3, 3.7 + nod), 1.35),
    ])
    tail = chain([
        (*X(-0.4, 0.2), 2.15), (*X(-3.0, 0.75 - 0.3 * nod), 1.35),
        (*X(-5.4, 1.35 - 0.9 * nod), 0.85), (*X(-7.6, 2.3 - 2.0 * nod), 0.46),
    ])
    hx, hy = X(5.6, 4.5 + nod)
    head = unary_union([
        Polygon([(hx - 1.6, hy + 1.0), (hx - 0.2, hy + 1.45), (hx + 1.5, hy + 1.1), (hx + 3.7, hy + 0.75),
                 (hx + 4.15, hy + 0.1), (hx + 3.9, hy - 0.45), (hx + 0.2, hy - 0.5), (hx - 1.4, hy - 1.4)]),
        Polygon([(hx - 1.2, hy - 0.8), (hx + 0.4, hy - 1.0), (hx + 3.0, hy - 1.75 - 0.5 * nod),
                 (hx + 2.9, hy - 2.45 - 0.5 * nod), (hx + 0.6, hy - 2.1), (hx - 1.0, hy - 1.8)]),
    ]).buffer(0.12)
    ax, ay = X(3.9, 0.7)
    sw = 0.35 * math.sin(2 * math.pi * phase)
    arm = unary_union([bone((ax, ay), (ax + 1.0, ay - 1.35 + sw * 0.3), 0.55, 0.46),
                       bone((ax + 1.0, ay - 1.35 + sw * 0.3), (ax + 2.0, ay - 1.25 + sw), 0.46, 0.44)])
    legs = [_leg(phase / 2, hip + (0.1, -0.3), k), _leg(phase / 2 + 0.5, hip + (0.1, -0.3), k)]
    g = unary_union([body, tail, head, arm] + legs)
    # eye
    eye = Point(hx + 0.35, hy + 0.25).buffer(0.40, 12)
    g = g.difference(eye)
    return affinity.scale(g, length / 17.0, length / 17.0, origin=(0, 0))


def rock(seed, size, turn):
    rng = np.random.default_rng(seed)
    n = 7
    a = np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(-0.18, 0.18, n)
    r = size * rng.uniform(0.80, 1.08, n)
    g = Polygon(np.c_[np.cos(a) * r, np.sin(a) * r])
    return affinity.rotate(g, turn, origin=(0, 0))
