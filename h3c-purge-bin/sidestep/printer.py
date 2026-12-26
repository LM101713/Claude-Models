"""The H3C rear, rebuilt from the solved panel map (manifold3d solids in the panel frame, mm)."""
import math
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType
from .panel import V, SCREWS, COLUMN_SCREWS, HATCH_SCREWS, BRACKETS, OBLONGS

CX = (V["pan_l"] + V["pan_r"]) / 2           # printer centreline
W, D = V["body_w"], V["body_d"]
YB, YT = V["pan_b"], V["pan_t"]


def pg(pts):
    """Polygon with its winding made counter-clockwise (manifold3d fills positive winding only)."""
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return CrossSection([pts if a > 0 else pts[::-1]])


def rr(x0, x1, y0, y1, r, n=20):
    r = min(r, (x1 - x0) / 2 - 1e-3, (y1 - y0) / 2 - 1e-3)
    pts = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return CrossSection([pts])


def ex(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(x, y, r, z0, z1, r2=None, n=40):
    return Manifold.cylinder(z1 - z0, r, r if r2 is None else r2, n).translate((x, y, z0))


def footprint(w, z0, z1, R, y0, y1):
    """Rounded rectangle in plan (x, z), extruded in y."""
    m = rr(CX - w / 2, CX + w / 2, -z1, -z0, R, 40).extrude(y1 - y0)      # plan (x, -z) -> up
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, -1, 0, 0]], float))


def grille(l, r, b, t, pitch=4.05, d=2.95):
    dy = pitch * math.sqrt(3) / 2
    ny, nx = int(round((t - b - d) / dy)) + 1, int(round((r - l - d - pitch / 2) / pitch)) + 1
    ox, oy = (l + r) / 2 - ((nx - 1) * pitch + pitch / 2) / 2, (b + t) / 2 - (ny - 1) * dy / 2
    h = [CrossSection.circle(d / 2, 14).translate((ox + i * pitch + (j % 2) * pitch / 2, oy + j * dy)) for j in range(ny) for i in range(nx)]
    return CrossSection.batch_boolean(h, OpType.Add)


def build():
    out = {}
    # ---- rear panel
    face = rr(V["pan_l"], V["pan_r"], YB, YT, 2)
    ow, oh = V["outlet_w"] / 2, V["outlet_h"] / 2
    outlet = rr(-ow, ow, -oh, oh, V["outlet_r"])
    holes = outlet + grille(V["gl_l"], V["gl_r"], V["gl_b"], V["gl_t"]) + grille(V["gr_l"], V["gr_r"], V["gr_b"], V["gr_t"])
    module = rr(V["sw_l"], V["sw_r"], V["sw_b"], V["sw_t"], 3)
    holes = holes + module
    for x, y0, y1, y2 in OBLONGS:
        holes = holes + CrossSection.circle(3, 24).translate((x, y0)) + CrossSection.circle(3, 24).translate((x, y2)) + rr(x - 1.6, x + 1.6, y1 - 7, y1 + 7, 1.6)
    p = ex(face - holes, -1.2, 0)
    cut = [cyl(x, y, 4.6, -0.7, 1, 5.2) for x, y in SCREWS]
    hat = rr(V["hat_l"], V["hat_r"], V["hat_b"], V["hat_t"], 1.5)
    cut.append(ex(hat - hat.offset(-1.0, JoinType.Round), -1.0, 1))
    for s in (-1, 1):
        a, b = sorted((s * V["hook_x_in"], s * V["hook_x_out"]))
        cut.append(ex(rr(a, b, V["hook_y"], V["hook_y"] + V["hook_recess_h"] + 1.5, 1.5), -3, 1))
    for m in cut:
        p = p - m
    out["panel"] = p
    # stamped hook recesses: floor of the louvre
    lou = []
    for s in (-1, 1):
        a, b = sorted((s * V["hook_x_in"], s * V["hook_x_out"]))
        y0, y1, d = V["hook_y"], V["hook_y"] + V["hook_recess_h"], V["hook_recess_d"]
        prof = pg([(y0, -d - 1.2), (y0, -d), (y1 - 2.5, -d), (y1 + 1.5, 0), (y1 + 1.5, -1.2)])
        lou.append(prof.extrude(b - a).transform(np.array([[0, 0, 1, a], [1, 0, 0, 0], [0, 1, 0, 0]], float)))
    out["louvre"] = lou[0] + lou[1]
    # ---- purge chute seen through the outlet
    rim = V["outlet_rim"]
    o = rr(-ow + .15, ow - .15, -oh + .15, oh - .15, V["outlet_r"] - .15)
    shell = ex(o, -70, -0.5) - ex(o.offset(-rim + .15, JoinType.Round), -68, 1)
    ramp = pg([(-oh + .8, -1.2), (-oh + 88, -69), (-oh + .8, -69)])
    rp = ramp.extrude(2 * ow - 3).transform(np.array([[0, 0, 1, -ow + 1.5], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    out["chute"] = shell + rp
    out["dark"] = ex(rr(V["pan_l"] + 6, V["pan_r"] - 6, YB + 6, YT - 6, 4), -78, -74) + ex(
        rr(V["gl_l"] - 6, V["gl_r"] + 6, V["gl_b"] - 6, V["gl_t"] + 6, 2), -30, -28) + ex(rr(V["gr_l"] - 6, V["gr_r"] + 6, V["gr_b"] - 6, V["gr_t"] + 6, 2), -30, -28)
    # ---- hatch connectors
    con = CrossSection()
    for x in (150.5, 173.5):
        con = con + rr(x - 6.2, x + 6.2, -10.5, -3.2, .6) + rr(x - 3.2, x + 3.2, -4, -0.6, .5) + rr(x - 4.2, x + 4.2, -13, -10, .5)
    out["panel"] = out["panel"] - ex(con, -0.9, 1)
    out["connector"] = ex(con, -1.0, -0.85)
    # ---- switch and inlet
    sx0, sx1, sy0, sy1 = V["sw_l"], V["sw_r"], V["sw_b"], V["sw_t"]
    mx = (sx0 + sx1) / 2
    m = ex(module.offset(-0.25, JoinType.Round), -8, 1.6)
    ro = rr(mx - 11, mx + 11, sy1 - 20.5, sy1 - 5, 1)
    c14 = pg([(mx - 12.1, sy0 + 5), (mx + 12.1, sy0 + 5), (mx + 12.1, sy0 + 17), (mx + 7.6, sy0 + 21.8), (mx - 7.6, sy0 + 21.8), (mx - 12.1, sy0 + 17)])
    m = m - ex(ro, -1, 3) - ex(c14, -7, 3)
    out["module"] = m
    rk = pg([(sy1 - 20.2, 3.6), (sy1 - 12.7, 0.2), (sy1 - 5.3, 1.0), (sy1 - 5.3, -1), (sy1 - 20.2, -1)])
    out["rocker"] = rk.extrude(21.4).transform(np.array([[0, 0, 1, mx - 10.7], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    out["pins"] = ex(rr(mx - 7.6, mx - 5.6, sy0 + 8, sy0 + 12.5, .3) + rr(mx + 5.6, mx + 7.6, sy0 + 8, sy0 + 12.5, .3) + rr(mx - 1, mx + 1, sy0 + 13, sy0 + 17.5, .3), -7, 0.2)
    out["clips"] = ex(rr(sx0 - 6.6, sx0 - 3.6, sy1 - 20, sy1 - 3, 1.2) + rr(sx1 + 4.4, sx1 + 7.4, sy1 - 20, sy1 - 3, 1.2), -1, 1.1)
    # ---- screws
    scr = []
    pos = [(x, y, 0.0) for x, y in SCREWS + COLUMN_SCREWS] + [(x, y, 0.6) for x, y in HATCH_SCREWS]
    for b in BRACKETS:
        cxs = (-101.6, -76.7) if b[0] < 0 else (240.6, 264.2)
        pos += [(x, 75.8, 2.4) for x in cxs]
    for x, y, z in pos:
        hd = cyl(x, y, 2.85, z - 1.0, z + 0.1) + cyl(x, y, 2.85, z + 0.1, z + 0.75, 1.9)
        scr.append(hd - Manifold.cylinder(3, 1.15, 1.15, 6).translate((x, y, z - 0.5)))
    out["screws"] = Manifold.batch_boolean(scr, OpType.Add)
    # ---- spool-holder brackets
    br = []
    for l, r, b, t in BRACKETS:
        left = l < 0
        cs = rr(l, r, b, t, 11.5) + (rr(l, l + 30, b, t, 4) if left else rr(r - 30, r, b, t, 4))
        br.append(ex(cs, 0, 2.4))
    out["bracket"] = br[0] + br[1]
    # ---- body: silver shell with the panel aperture, arch in the skirt, black lip
    R = 40
    prof = lambda drop: pg([(-D - 5, YB - drop), (-D * 0.80, YB - drop), (-D * 0.755, YB + 24 - drop), (-D * 0.245, YB + 24 - drop), (-D * 0.20, YB - drop), (5, YB - drop), (5, 1500), (-D - 5, 1500)])
    side = lambda drop: prof(drop).extrude(W + 40).transform(np.array([[0, 0, 1, CX - W / 2 - 20], [0, 1, 0, 0], [1, 0, 0, 0]], float))
    body = footprint(W, -D, 0, R, YB - 5, YT) ^ side(0)
    body = body - ex(rr(V["pan_l"] - .7, V["pan_r"] + .7, YB - 6, YT + 5, 2), -90, 5)
    for x, y in COLUMN_SCREWS:
        body = body - cyl(x, y, 4.0, -0.7, 1, 4.4)
    out["body"] = body
    lip = footprint(W + 5, -D - 2.5, 2.5, R + 2.5, YB - 30, YB + 30) ^ (side(9.5) - side(0.6))
    out["lip"] = lip
    # side windows: dark glass
    gz0, gz1, gy0, gy1 = -D + 45, -46, 108, 262
    g = rr(gz0, gz1, gy0, gy1, 22).extrude(1.2)
    T = lambda x: np.array([[0, 0, 1, x], [0, 1, 0, 0], [1, 0, 0, 0]], float)
    out["glass"] = g.transform(T(CX + W / 2 - 0.4)) + g.transform(T(CX - W / 2 - 0.8))
    return out


def riser_rings():
    """AMS 3H lower housing: (y, width, rear z, front z, radius). Silhouette read from owner photos."""
    return [(YT + 0.8, 470, -10, -D + 14, 46), (YT + 60, 462, -12, -D + 40, 46), (YT + 170, 448, -14, -D + 90, 46), (YT + 250, 446, -14, -D + 100, 48),
            (YT + 290, 462, -10, -D + 80, 54), (YT + 325, 492, -2, -D + 45, 60), (YT + 360, 512, 6, -D + 20, 62), (YT + 420, 514, 8, -D + 14, 62)]
