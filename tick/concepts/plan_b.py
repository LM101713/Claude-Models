"""Concept B, CALIBRE: every part as 2D outlines (shapely) in the plane the printer draws.
x along the thumb edge, y up towards the thumb, z = print height above the bed (movement side at z = 0)."""
import math

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from params import B, ratchet_poly, wheel_poly

GAP = 0.40                       # print-in-place gap between moving bodies
Z_ARCH, Z_SLAB, Z_DECK = 12.5, 13.9, 14.3


def rnd(p, r):
    """round convex and concave corners"""
    return p.buffer(-r, 12).buffer(2 * r, 12).buffer(-r, 12)


def smooth(pts, n=3):
    """Chaikin corner cutting, ends kept"""
    for _ in range(n):
        q = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        pts = q + [pts[-1]]
    return pts


def outline(inset=0.0):
    r = B.R_CORNER
    return box(B.X0 + r, B.Y0 + r, B.X1 - r, B.Y1 - r).buffer(r - inset, 24)


def leaf_poly(pos="FREE"):
    """tick leaf with its two lift pads; bent to the beam-model shape when the slider has moved"""
    import numpy as np
    from calibre_sim import RC, beam, leaf, leaf_t
    top, L = B.Y_LEAF, B.LEAF_L
    foot_top = B.Y0 + 4.5
    d = np.linspace(0, L, 141)
    under = top - np.array([float(leaf_t(v)) for v in d])
    pad = np.zeros_like(d)
    for m in ("SOFT", "HARD"):
        a = B.FOOT[m]
        need = np.interp(a, d, under) - (foot_top - leaf(m)["foot_lift"])      # pad height that gives the lift
        pad = np.maximum(pad, np.interp(d, [a - 3.4, a - 1.3, a, a + 1.3, a + 2.2], [0, need + .12, need, need + .12, 0]))
    under = under - pad
    if pos == "FREE":
        u = np.zeros_like(d)
    else:
        l = leaf(pos)
        _, _, x, y = beam(B.FOOT[pos], l["foot_lift"], l["k"] * l["pre"])
        u = np.interp(d, x, y)
    X = B.X_ROOT + d
    p = Polygon([(B.X_ROOT - 1.5, top)] + list(zip(X, top + u)) + [(X[-1] + 0.9, top + u[-1]), (X[-1] + 0.9, under[-1] + u[-1])]
                + list(zip(X[::-1], (under + u)[::-1])) + [(B.X_ROOT - 1.5, under[0])])
    c = Point(B.X_ROOT + L, -(B.RT + B.NOSE_CLEAR + B.NOSE_R) + u[-1])
    nose = c.buffer(B.NOSE_R, 24).intersection(box(B.X_ROOT + L - 1.7, top + u[-1] - 0.6, B.X_ROOT + L + 1.7, 0))
    return unary_union([p.buffer(0), nose])


def wheel_window():
    return Point(0, 0).buffer(B.RT + 0.6, 48)


def slider(pos="FREE"):
    """returns (lower outlines, bridging slab outline)"""
    f = B.X_ROOT + B.FOOT[pos]
    x0, x1 = f - 11.0, f - 1.4
    rail0, rail1 = B.RAIL
    top = rnd(box(x0, rail1 + GAP, x1, B.Y1 + 1.6), 0.7)
    mid = box(x0, B.Y_LEAF + GAP + 0.25, x1, rail0 - GAP)
    foot = rnd(unary_union([box(x0 + 1.5, B.Y0 + 2.6, f, B.Y0 + 4.3), Point(f - 0.9, B.Y0 + 3.6).buffer(0.9)]), 0.3)
    slab = box(x0, B.Y0 + 2.6, x1, B.Y1 + 0.2)
    return [top, mid, foot], slab


def key(theta=0.0, w=0.0):
    hx, hy = B.HINGE
    px, py = B.PAWL
    pad = Polygon([(12.9, B.Y1 + 2.0), (20, B.Y1 + 1.15), (B.X_KEY, B.Y1 + 0.5), (B.X_KEY, hy + 2.4), (hx, hy + 4.2), (hx, hy - 4.2),
                   (hx - 4.5, hy - 3.6), (21.0, 1.4), (17.9, -1.0), (17.2, -3.0), (16.6, -11.6), (13.2, -11.6),
                   (13.2, -10.4), (14.4, -9.4), (14.8, -3.0), (14.8, 1.0), (13.3, 4.4)])
    body = rnd(pad.union(Point(hx, hy).buffer(4.2, 32)), 0.45).difference(Point(hx, hy).buffer(2.9, 24))
    root = py - B.FINGER_L
    fx = 11.45 + w
    finger = LineString(smooth([(13.6, root - 0.7), (fx, root - 0.7), (fx, root + 2.0), (fx, py + 1.2)])).buffer(B.FINGER_T / 2, 8)
    s = math.tan(math.radians(B.PAWL_BACK))
    nose = Polygon([(px + w, py), (fx, py), (fx, py + 3.0), (px + w + 0.1 + 2.0 * s, py + 2.2)]).buffer(-0.12, 8).buffer(0.12, 8)
    finger = unary_union([finger, nose])
    rot = lambda g: affinity.rotate(g, math.degrees(theta), origin=(hx, hy))
    return rot(body), rot(finger)


def key_spring(theta=0.0):
    """U-leaf from the key round to the right wall"""
    hx, hy = B.HINGE
    a = affinity.rotate(Point(25.6, 0.2), math.degrees(theta), origin=(hx, hy))
    a = (a.x, a.y)
    sh = math.degrees(theta) / 12.8
    line = LineString(smooth([a, (25.6 + 1.0 * sh, -8), (25.6 + 0.6 * sh, -15.2), (31.6, -15.2), (31.6, -4.6), (B.X1 - 1.5, -4.6)]))
    return line.buffer(B.J_T / 2, 8)


def frame():
    """returns (open zone z 0..Z_DECK, deck outline)"""
    o = outline()
    ww = wheel_window()
    lane = box(B.X_ROOT, B.RAIL[1], -14.0, B.Y1 + 5).union(box(B.X_ROOT, B.Y_LEAF - 0.2, -14.0, B.RAIL[1]))
    lane = lane.difference(Point(0, 0).buffer(B.RT + 0.6 + 1.5, 48))
    low = rnd(box(B.X_ROOT, B.Y0 + 2.1, 21.6, B.Y_LEAF + 1.2), 0.8)
    kx, (hx, hy) = B.X_KEY + 0.55, B.HINGE
    keyz = unary_union([Polygon([(12.0, B.Y1 + 6), (kx, B.Y1 + 6), (kx, 5), (kx, B.Y0 + 2.1), (10, B.Y0 + 2.1), (8, -12), (12, -6)]),
                        Point(hx, hy).buffer(4.7, 32), box(20, -13.6, B.X1 - 2.2, hy).union(box(20, B.Y0 + 2.1, 31, 0))])
    cav = unary_union([ww, lane, low, rnd(keyz, 0.6), box(8.5, -6, 13.5, 6.5)])
    ch = o.difference(cav)
    rail = box(B.X_ROOT - 1, B.RAIL[0], -13.2, B.RAIL[1])
    ch = unary_union([ch, rail.difference(ww), box(B.X0 + 1, B.Y_LEAF - 2.6, B.X_ROOT, B.Y_LEAF + 0.6)]).intersection(o)
    ch = max(ch.geoms, key=lambda g: g.area) if ch.geom_type == "MultiPolygon" else ch
    deck = o
    return ch, deck


def face():
    """snap-on face over the movement side, with a window on the ratchet"""
    cut = Point(0, 0).buffer(10.9, 96).union(box(-7.6, 0, 7.6, 20))
    f = outline().difference(cut)
    return f.buffer(-1.3, 16).buffer(1.3, 16)                  # rounds the two lips


def wheel_parts(phase=0.0):
    return wheel_poly(phase=phase), ratchet_poly(phase=phase)


if __name__ == "__main__":
    # rest-pose and working-pose overlap check of the concept outlines
    ch, deck = frame()
    pins = [Point(0, 0).buffer(3.6), Point(*B.HINGE).buffer(2.5)]
    import json
    out = {}
    for pos in ("FREE", "SOFT", "HARD"):
        for th in (0.0, B.STROKE / (B.HINGE[0] - B.PAD_X)):
            sl, _ = slider(pos)
            kb, kf = key(th)
            w = Point(0, 0).buffer(B.RT, 96)
            parts = dict(frame=ch, wheel=w, slider=unary_union(sl), key=kb, spring=key_spring(th))
            n = list(parts)
            gaps = {f"{a}-{b}": round(parts[a].distance(parts[b]), 2) for i, a in enumerate(n) for b in n[i + 1:]
                    if (a, b) not in (("frame", "spring"), ("key", "spring"))}
            gaps["finger-frame"] = round(kf.distance(ch), 2)
            gaps["finger-ratchet"] = round(kf.distance(ratchet_poly()), 2) if th == 0 else None
            gaps["leaf-slider"] = round(leaf_poly().distance(unary_union(sl)), 2) if pos == "FREE" else None
            gaps["leaf-wheel"] = round(leaf_poly().distance(wheel_poly(phase=math.pi / B.N)), 2) if pos == "FREE" else None
            out[f"{pos} key {'down' if th else 'up'}"] = gaps
    for k, v in out.items():
        print(k, json.dumps(v))
