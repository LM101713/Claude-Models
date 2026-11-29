"""EL-01 EdgeLock geometry (manifold3d). Everything is built in the USE frame (see params.py).

Each part is made from 2D profiles drawn in planes that are horizontal in its print
orientation, extruded and intersected. Rounded corners therefore live in the print plane,
and the edges that touch the bed get 45-degree chamfers.
"""

import math

import numpy as np
from manifold3d import CrossSection, FillRule, JoinType, Manifold

from .params import (P, X_BORE_IN, X_BORE_OUT, X_WALL_IN, X_WALL_OUT, Y_BORE, Y_JAW,
                     X_RIDGE_FOOT, Z_COLLAR_BOT, Z_TOP_OUT, arm_top_z, seat_y, seat_zc, throat)

SEG90 = 10          # arc segments per quarter turn
CIRC = 64           # circle segments


# ------------------------------------------------------------------ 2D helpers
def _ccw(pts):
    a = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        a += x0 * y1 - x1 * y0
    return pts if a > 0 else pts[::-1]


def fillet(pts, radii):
    """Round polygon corners. pts: [(u, v)], radii: per-vertex radius (0 = sharp).
    Works for convex and concave corners."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = (np.array(pts[(i - 1) % n], float), np.array(pts[i], float),
                      np.array(pts[(i + 1) % n], float))
        r = radii[i]
        if r <= 0:
            out.append(tuple(p1))
            continue
        a, b = p0 - p1, p2 - p1
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        ang = math.acos(max(-1.0, min(1.0, float(a @ b))))
        if ang < 1e-6 or abs(ang - math.pi) < 1e-6:
            out.append(tuple(p1))
            continue
        t = r / math.tan(ang / 2)
        t = min(t, 0.49 * la, 0.49 * lb)
        r = t * math.tan(ang / 2)
        q0, q1 = p1 + a * t, p1 + b * t
        bis = (a + b) / np.linalg.norm(a + b)
        c = p1 + bis * (r / math.sin(ang / 2))
        a0 = math.atan2(*(q0 - c)[::-1])
        a1 = math.atan2(*(q1 - c)[::-1])
        d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        k = max(2, int(math.ceil(abs(d) / (math.pi / 2) * SEG90)))
        for j in range(k + 1):
            t_ = a0 + d * j / k
            out.append((c[0] + r * math.cos(t_), c[1] + r * math.sin(t_)))
    return out


def cs(pts):
    return CrossSection([np.array(_ccw(list(pts)), dtype=float)], FillRule.Positive)


def rrect(u0, u1, v0, v1, r=(0, 0, 0, 0)):
    """Rounded rectangle; r = (u0v0, u1v0, u1v1, u0v1) corner radii."""
    return cs(fillet([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], list(r)))


def circle(u, v, r):
    return CrossSection.circle(r, CIRC).translate([u, v])


# ------------------------------------------------------------------ 3D helpers
def _stack(c2, h, c0, c1, n=5):
    """Extrude along local +w from 0 to h with 45-degree (stair-approximated) end chamfers."""
    parts = []
    z = 0.0
    if c0 > 0:
        for k in range(n):
            ins = c0 * (1 - (k + 0.5) / n)
            parts.append(Manifold.extrude(c2.offset(-ins, JoinType.Round), c0 / n).translate([0, 0, z]))
            z += c0 / n
    mid = h - c0 - c1
    parts.append(Manifold.extrude(c2, mid).translate([0, 0, z]))
    z += mid
    if c1 > 0:
        for k in range(n):
            ins = c1 * ((k + 0.5) / n)
            parts.append(Manifold.extrude(c2.offset(-ins, JoinType.Round), c1 / n).translate([0, 0, z]))
            z += c1 / n
    return Manifold.batch_boolean(parts, _ADD) if len(parts) > 1 else parts[0]


from manifold3d import OpType  # noqa: E402

_ADD = OpType.Add


def ext_z(c2, z0, z1, c0=0.0, c1=0.0):
    """Profile in (x, y), extruded along z."""
    return _stack(c2, z1 - z0, c0, c1).translate([0, 0, z0])


def ext_y(c2, y0, y1, c0=0.0, c1=0.0):
    """Profile in (x, z), extruded along y. c0 is the chamfer at y0, c1 at y1."""
    m = _stack(c2, y1 - y0, c1, c0)            # local w=0 maps to y1
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float))


def ext_x(c2, x0, x1, c0=0.0, c1=0.0):
    """Profile in (y, z), extruded along x. c0 is the chamfer at x0, c1 at x1."""
    m = _stack(c2, x1 - x0, c0, c1)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def union(ms):
    return Manifold.batch_boolean(list(ms), _ADD)


# ------------------------------------------------------------------ text
def text_cs(s, cap_h, squeeze=0.82):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath

    fp = FontProperties(family="DejaVu Sans", weight="bold")
    em = cap_h / 0.729
    tp = TextPath((0, 0), s, size=em, prop=fp)
    polys = [np.array(p, float) for p in tp.to_polygons() if len(p) >= 3]
    sec = CrossSection(polys, FillRule.EvenOdd)
    (u0, v0), (u1, v1) = np.array(sec.bounds()[:2]), np.array(sec.bounds()[2:])
    sec = sec.translate([-(u0 + u1) / 2, -(v0 + v1) / 2]).scale([squeeze, 1.0])
    return sec


# ------------------------------------------------------------------ BODY
def spine_profile():
    """Front profile of the spine (y, z), including the capture tongue's bump on +y."""
    b = P.B_SP / 2
    zt, zb, h = P.BUMP_TOP_Z, P.BUMP_BOT_Z, P.BUMP_H
    pts = [
        (-b, 1.0),
        (-b, P.Z_SP_END),
        (b, P.Z_SP_END),
        (b, zb),                    # bottom of the entry ramp
        (b + h, zb + 2.6),          # 28-degree entry ramp (the collar pushes the tongue in)
        (b + h, zt + 0.15),         # crest
        (b + h - 0.3, zt + 0.12),
        (b, zt),                    # stop face, hooked 5 degrees so it cannot cam the tongue in
        (b, 1.0),
    ]
    radii = [0, P.R_SP_END, 1.0, 0, 0.5, 0.3, 0, 0, 0]
    sec = cs(fillet(pts, radii))
    # slot behind the tongue (rounded at its root to spread the bending stress)
    s0 = b - P.TG_T - P.TG_SLOT
    s1 = b - P.TG_T
    slot = rrect(s0, s1, P.Z_SP_END - 2, P.TG_ROOT_Z, (0, 0, P.TG_SLOT / 2 - 0.01, P.TG_SLOT / 2 - 0.01))
    return sec - slot


def gusset_profile(sign):
    b, r = P.B_SP / 2, P.GUSSET_R
    blk = rrect(b - 0.5, b + r, -r, 0.5) if sign > 0 else rrect(-b - r, -b + 0.5, -r, 0.5)
    cyl = circle(sign * (b + r), -r, r)
    return blk - cyl


def build_spine():
    sp = ext_x(spine_profile(), 0.0, P.W_SP, c0=0.4, c1=P.C_SP_BED)
    g = ext_x(gusset_profile(+1) + gusset_profile(-1), 0.0, P.W_SP, c0=0.0, c1=P.C_SP_BED)
    return sp + g


def build_head():
    D, W, H = P.D_HEAD, P.W_HEAD / 2, P.H_HEAD
    side = cs(fillet([(-D, 0), (P.W_SP, 0), (P.W_SP, H - P.C_HEAD_FRONT),
                      (P.W_SP - P.C_HEAD_FRONT, H), (-D, H)],
                     [1.0, 0, 0.6, 0.6, P.R_HEAD_BACK]))
    a = ext_y(side, -W, W)
    plan = rrect(-D, P.W_SP, -W, W, (P.R_PLAN_BACK, P.R_PLAN_FRONT, P.R_PLAN_FRONT, P.R_PLAN_BACK))
    b = ext_z(plan, -1.0, H + 1.0)
    front = rrect(-W, W, 0.0, H, (0.8, 0.8, P.R_SIDE_TOP, P.R_SIDE_TOP))
    c = ext_x(front, -D - 1.0, P.W_SP, c0=0.0, c1=0.6)      # 0.6 chamfer on the bed-side edges
    head = a ^ b ^ c
    # square relief groove in the inner corner: a sharp desk edge seats fully
    head -= box(-P.RELIEF, 0.0, -W - 1, W + 1, -0.5, P.RELIEF)
    return head


def seat_profile(i, grow=0.0):
    d = P.SEAT_D[i]
    y, zc, s = seat_y(i), seat_zc(d), throat(d)
    H, f = P.H_HEAD, P.FLARE
    c = circle(y, zc, d / 2 + grow)
    t = rrect(y - s / 2 - grow, y + s / 2 + grow, zc, H + 1.0)
    fl = cs([(y - s / 2 - grow, H - f), (y + s / 2 + grow, H - f),
             (y + s / 2 + grow + f + 1.0, H + 1.0), (y - s / 2 - grow - f - 1.0, H + 1.0)])
    return c + t + fl


def build_seats():
    cuts = []
    D = P.D_HEAD
    for i in range(len(P.SEAT_D)):
        cuts.append(ext_x(seat_profile(i), -D - 1.0, P.W_SP + 1.0))
        # 45-degree edge chamfer where the plug rests (stair-approximated)
        n, c = 4, P.SEAT_EDGE_C
        for k in range(n):
            g = c * (1 - (k + 0.5) / n)
            cuts.append(ext_x(seat_profile(i, g), -D - 1.0, -D + (k + 1) * c / n))
        # bellmouth: 45-degree relief under the seat at the front exit (cable bends down here)
        d = P.SEAT_D[i]
        y = seat_y(i)
        tri = cs([(P.W_SP + 0.5, P.SEAT_FLOOR + 0.5), (P.W_SP - P.BELL, P.SEAT_FLOOR + 0.5),
                  (P.W_SP + 0.5, P.SEAT_FLOOR - P.BELL)])
        cuts.append(ext_y(tri, y - d / 2, y + d / 2))
    return union(cuts)


def build_body():
    body = build_head() + build_spine()
    body -= build_seats()
    return body


# ------------------------------------------------------------------ JAW
def _arm_under_z(x):
    """Underside of the arm, from the tip to the push button (jaw frame)."""
    z0 = -2.6 - P.ARM_TIP_T
    z1 = P.ARM_ROOT_BOT
    return z0 + (z1 - z0) * (x - P.X_ARM_TIP) / (P.BTN_X0 - P.X_ARM_TIP)


def jaw_profile():
    """Side profile of the jaw (x, z), jaw frame: ridge crown at z = 0.

    The outer wall stands in front of the desk, so it rises above the desk-underside line
    (to Z_TOP_OUT) and carries the release tab on top. The inner wall and arm stay below it.
    Jam contacts: top-outer edge (X_BORE_OUT, Z_TOP_OUT) and bottom-inner edge
    (X_BORE_IN, Z_COLLAR_BOT), H_BORE apart.
    """
    xr, rr = P.X_RIDGE, P.R_RIDGE
    tip = P.X_ARM_TIP
    z_btn = P.Z_JAW_BOT
    x_tab = X_WALL_OUT + P.TAB_LEN
    z_tab_bot = Z_TOP_OUT - P.TAB_T
    cx, cz = xr, -rr
    crown = [(cx + rr * math.cos(t), cz + rr * math.sin(t)) for t in np.linspace(0, math.pi, 25)]
    zb = P.Z_JAW_BOT
    z_in = arm_top_z(X_BORE_IN)
    outline = [
        (tip, _arm_under_z(tip)),              # arm tip, underside
        (P.BTN_X0, _arm_under_z(P.BTN_X0)),    # arm underside meets the push button
        (P.BTN_X0, zb),                        # push button; flat underside all the way to the outer wall
        (X_WALL_OUT, zb),                      # outer wall, bottom
        (X_WALL_OUT, z_tab_bot - P.TAB_GUSSET),  # 45-degree gusset under the release tab
        (X_WALL_OUT + P.TAB_GUSSET, z_tab_bot),
        (x_tab, z_tab_bot),
        (x_tab, Z_TOP_OUT),                    # tab tip, top
        (X_BORE_OUT, Z_TOP_OUT),               # top-outer jam edge (sharp, on purpose)
        (X_BORE_OUT - P.SIDE_STEP, z_in),      # side walls: short steep step down ...
        (X_BORE_IN, z_in),                     # ... then level with the inner wall top (no one-sided bridge)
    ] + crown + [(tip, -2.6)]
    radii = [1.8, 2.0, 1.6, 1.4, 1.2, 1.2, 1.3, 1.3, 0, 0.6, 0] + [0] * len(crown) + [1.2]
    sec = cs(fillet(outline, radii))
    # grip: three bumps on the release tab, three grooves under the push button
    for xb in (X_WALL_OUT + 3.4, X_WALL_OUT + 5.8, X_WALL_OUT + 8.2):
        sec += circle(xb, Z_TOP_OUT - 0.05, 0.6)
    for xg in np.linspace(P.BTN_X0 + 1.3, P.BTN_X1 - 1.3, 3):
        sec -= circle(xg, z_btn - 0.15, 0.55)
    return sec


def build_jaw():
    # -y side goes on the bed: tiny chamfer there (more first-layer grip), normal one on the top face
    j = ext_y(jaw_profile(), -Y_JAW, Y_JAW, c0=P.C_JAW_BED, c1=P.C_JAW_EDGE)
    # bore: the spine passes through here
    j -= box(X_BORE_IN, X_BORE_OUT, -Y_BORE, Y_BORE, -40, 10)
    # pocket under the inner wall, inside the bore's width only: the inner wall touches the spine only
    # down to Z_COLLAR_BOT (that sets the short locking pair), while the side walls keep their material
    # there, so the bridge over the bore is anchored on both sides when printing
    j -= box(P.BTN_X1, X_BORE_IN + 0.01, -Y_BORE, Y_BORE, P.Z_JAW_BOT - 1.0, Z_COLLAR_BOT)
    # lead-in chamfers on the two non-contact bore edges (top-inner, bottom-outer)
    zt_in = arm_top_z(X_BORE_IN)
    tri_ti = cs([(X_BORE_IN + 0.01, zt_in + 0.5), (X_BORE_IN - 0.9, zt_in + 0.5), (X_BORE_IN + 0.01, zt_in - 0.9)])
    tri_bo = cs([(X_BORE_OUT - 0.01, P.Z_JAW_BOT - 0.5), (X_BORE_OUT + 0.9, P.Z_JAW_BOT - 0.5),
                 (X_BORE_OUT - 0.01, P.Z_JAW_BOT + 0.9)])
    j -= ext_y(tri_ti + tri_bo, -Y_BORE, Y_BORE)
    # wordmark on the +y side of the arm (top face in print)
    t = text_cs(P.WORDMARK_L, 2.7).mirror([1, 0])   # reads correctly from +y
    xc = -17.6
    zc = 0.5 * (arm_top_z(xc) + _arm_under_z(xc))
    j -= ext_z(t, 0, P.TEXT_DEPTH + 0.2).transform(
        np.array([[1, 0, 0, xc], [0, 0, -1, Y_JAW + 0.2], [0, 1, 0, zc]], float))
    return j


# ------------------------------------------------------------------ placement
def jaw_in_use(jaw, T, tilt_deg=0.0, pivot=None):
    """Jaw on the spine with its ridge crown touching the desk underside (z = -T).
    tilt_deg > 0 tips the arm DOWN (the jam direction) about the y axis through `pivot`."""
    m = jaw
    if tilt_deg:
        px, pz = pivot if pivot else (P.W_SP / 2, (Z_TOP_OUT + Z_COLLAR_BOT) / 2)
        m = m.translate([-px, 0, -pz]).rotate([0, -tilt_deg, 0]).translate([px, 0, pz])
        # re-seat so the highest point under the desk touches it
        under = _highest_under_desk(m)
        m = m.translate([0, 0, -under[2]])
    return m.translate([0, 0, -T])


def _highest_under_desk(m, x_max=-0.3):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    sel = v[v[:, 0] < x_max]
    k = int(np.argmax(sel[:, 2]))
    return sel[k]


def body_to_print(body):
    """Use +x down: print X = use z, print Y = use y, print Z = W_SP - use x."""
    m = body.rotate([0, 90, 0])         # (x, y, z) -> (z, y, -x)
    return to_bed(m)


def jaw_to_print(jaw):
    """Use +y up: print X = use x, print Y = -use z, print Z = use y."""
    return to_bed(jaw.rotate([90, 0, 0]))


def to_bed(m):
    (x0, y0, z0, x1, y1, z1) = m.bounding_box()
    return m.translate([-(x0 + x1) / 2, -(y0 + y1) / 2, -z0])


def desk(T, x0=-160.0, y=120.0):
    return box(x0, 0.0, -y, y, -T, 0.0)
