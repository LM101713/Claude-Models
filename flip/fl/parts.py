"""
FL-05 THE FLIP: the printed parts.

Each function returns one closed solid in the use frame (right half, closed), except the arm,
which is built about its own base pin with the arm along +X. `PRINT` holds the rotation that
puts each part on the bed.
"""

import math

from mathutils import Matrix

from . import geom as G
from .params import D, P

E = 1.0  # overshoot of cutters beyond the surface they cut


def both(fn):
    """Build a feature on the back (+1) and the front (-1) wall."""
    return [fn(1), fn(-1)]


def box(x0, x1, y0, y1, z0, z1, name="box"):
    return G.prism(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def intersect(a, b):
    return G.apply_bool(a, b, "INTERSECT")


def half_plan(x0, x1, y, r, ch0=0.0, seg=10):
    """Plan outline: square (optionally chamfered) corners at x0, radius r at x1."""
    pts = [(x0 + ch0, -y), (x1 - r, -y)]
    pts += G.arc(x1 - r, -y + r, r, -math.pi / 2, 0, seg)[1:]
    pts += G.arc(x1 - r, y - r, r, 0, math.pi / 2, seg)
    pts += [(x0 + ch0, y), (x0, y - max(ch0, 0.01)), (x0, -y + max(ch0, 0.01))]
    return pts


def coved(x0, x1, y0, y1, z0, z1, r, cove, n=6):
    """Pocket cutter with rounded vertical corners and a rounded floor edge (a finger or a tool
    can slide small parts up it)."""
    rings = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        ins = cove * (1 - math.sin(a))
        rings.append((z0 + cove * (1 - math.cos(a)),
                      G.rrect(x0 + ins, x1 - ins, y0 + ins, y1 - ins, max(r - ins, 0.4))))
    rings.append((z1, G.rrect(x0, x1, y0, y1, r)))
    return G.loft("cell", rings)


# =====================================================================================
# arm
# =====================================================================================


def flat_circle(cx, r, f, trim, seg=20):
    """Circle of radius r about (cx, 0) cut by flats at +-f, flat corners trimmed at 45 deg."""
    a = math.asin(f / r)
    xc = math.sqrt(r * r - f * f)
    lim = xc + f - trim  # |x| + |z| <= lim
    right = []
    for i in range(seg + 1):
        t = -a + 2 * a * i / seg
        x, z = r * math.cos(t), r * math.sin(t)
        if x + abs(z) <= lim + 1e-9:
            right.append((x, z))
    x_f = lim - f
    # exact corners where the 45-degree trim meets the arc
    s = (lim + math.sqrt(2 * r * r - lim * lim)) / 2
    x_a, z_a = (s, lim - s) if s < r else (r, 0)
    if x_a < z_a:
        x_a, z_a = z_a, x_a
    pts = [(x_f, -f), (x_a, -z_a)] + [q for q in right if abs(q[1]) < z_a - 1e-6] + [(x_a, z_a), (x_f, f)]
    pts += [(-x, z) for x, z in reversed(pts)]
    return [(cx + x, z) for x, z in pts]


def arm(pin_r=P.PIN_R, flat=P.FLAT, name="Arm"):
    """One part, used eight times. Base pin (with its lug) at the origin, shell pin at x = L.
    Lies on its edge on the bed: the pins print as short horizontal cylinders with flats."""
    f, c = flat, P.ARM_CH
    y0, y1 = D.Y_ARM0, D.Y_ARM1

    def bar(ins_y, z):
        x = math.sqrt(pin_r**2 - z**2)
        return [(-x + ins_y, y0 + ins_y), (D.L + x - ins_y, y0 + ins_y), (D.L + x - ins_y, y1 - ins_y),
                (-x + ins_y, y1 - ins_y)]

    zs = [-f, -f + c] + [(-f + c) + (2 * (f - c)) * i / 10 for i in range(1, 10)] + [f - c, f]
    ob = G.loft(name, [(z, bar(c if abs(z) > f - 1e-9 else 0.0, z)) for z in zs])
    pr = flat_circle(0.0, pin_r, f, P.PIN_TRIM)
    tip = flat_circle(0.0, pin_r - P.PIN_TIP_CH, f - P.PIN_TIP_CH, P.PIN_TRIM)
    if len(tip) != len(pr):
        tip = [(x * (1 - P.PIN_TIP_CH / pin_r), z * (1 - P.PIN_TIP_CH / f)) for x, z in pr]
    shell_pin = G.loft_y("sp", [(y1 - 0.5, pr), (D.Y_PIN - P.PIN_TIP_CH, pr), (D.Y_PIN, tip)])
    shell_pin.data.transform(Matrix.Translation((D.L, 0, 0)))
    base_pin = G.prism_y("bp", pr, D.Y_LUG0, y0 + 0.5)
    # the lug: same height as the arm, reaching past the pin towards the arm's far end
    r = P.LUG_REACH
    a = math.asin((f - P.PIN_TRIM) / r)
    lug = [(0, -f), (r * math.cos(a) - P.PIN_TRIM, -f)] + G.arc(0, 0, r, -a, a, 8) + \
        [(r * math.cos(a) - P.PIN_TRIM, f), (0, f)]
    lug = G.prism_y("lug", lug, D.Y_LUG0, D.Y_LUG1)
    return G.union(ob, shell_pin, base_pin, lug)


# =====================================================================================
# base
# =====================================================================================


def base():
    x, y, h = D.X_BASE, D.Y_BASE, P.BASE_H

    def plan(i):
        return G.rrect(-x + i, x - i, -y + i, y - i, P.BASE_R - i)

    ob = G.loft("Base", [(0, plan(0.6)), (0.6, plan(0)), (h - 0.6, plan(0)), (h, plan(0.6))])
    xi, yi = x - P.END_T, D.Y_BASE_IN
    y_l = -yi + P.LANE
    cells = [coved(-xi, xi, -yi, y_l, P.FLOOR, h + E, 3.0, P.COVE),
             coved(-xi, -P.DIV / 2, y_l + P.DIV, yi, P.FLOOR, h + E, 3.0, P.COVE),
             coved(P.DIV / 2, xi, y_l + P.DIV, yi, P.FLOOR, h + E, 3.0, P.COVE)]
    G.cut(ob, G.join_cutters("cells", cells))
    return G.cut(ob, *base_pivot_cutters())


def base_pivot_cutters():
    """Four pivots per long wall: a round bearing hole, a notch that lets the lug through at one
    arm angle only (arm level, pointing at the centre), and the closed pocket it turns in."""
    out = []
    for side in (1, -1):
        for xb, zb in D.BASE_PINS:
            for sx in (1, -1):
                cx = sx * xb
                ya, yb = side * (D.Y_WEB - 0.01), side * (D.Y_BASE + E)
                hole = G.prism_y("h", G.circle(cx, zb, D.SEAT_R, P.SEG), ya, yb)
                # keyway with a rounded end, on the side facing the centre
                r, h = P.LUG_NOTCH, D.SLOT_H
                t = math.asin(h / r)
                way = [(0, -h)] + G.arc(0, 0, r, -t, t, 10) + [(0, h)]
                notch = G.prism_y("n", [(cx - sx * u, zb + v) for u, v in way], ya, yb)
                pocket = G.prism_y("p", G.circle(cx, zb, P.LUG_POCKET_R, P.SEG),
                                   side * D.Y_POCKET, side * D.Y_WEB)
                out += [G.union(pocket, hole, notch)]
    return out


# =====================================================================================
# shell
# =====================================================================================


def shell_seat_cutters():
    """Two blind pin seats per skirt, each reached by a level slot from the seam edge. The slot
    is narrower than the pin and passes it only when the arm is level."""
    out = []
    for side in (1, -1):
        ya, yb = side * (D.Y_SKIRT - E), side * D.Y_SEAT
        y_face = side * D.Y_SKIRT
        for xw, zw in D.WING_PINS:
            seat = G.prism_y("s", G.circle(xw, zw, D.SEAT_R, P.SEG), ya, yb)
            h = D.SLOT_H
            # slot with a flared mouth at the seam edge
            pts = [(-E, zw - h - 1.0), (P.SEAM, zw - h - 1.0), (P.SEAM + 1.6, zw - h), (xw, zw - h),
                   (xw, zw + h), (P.SEAM + 1.6, zw + h), (P.SEAM, zw + h + 1.0), (-E, zw + h + 1.0)]
            slot = G.prism_y("c", pts, ya, yb)
            # half of the slot's print-time ceiling (its lower edge) is relieved at 45 degrees
            r = 1.1
            prof = [(zw - h + 0.01, side * (D.Y_SKIRT + r)), (zw - h - r - E, y_face - side * E),
                    (zw - h + 0.01, y_face - side * E)]
            relief = G.prism_x("r", prof, -E, xw)
            out.append(G.union(seat, slot, relief))
    return out


def shell(mark=True):
    H = P.H

    def plan(i, s):
        return half_plan(P.SEAM + s, P.W / 2 - i, D.Y_OUT - i, P.R_OUT - i, P.CH_SEAM)

    ob = G.loft("Shell", [(0, plan(P.CH_FOOT, 0.3)), (P.CH_FOOT, plan(0, 0)), (H - P.CH_TOP, plan(0, 0)),
                          (H, plan(P.CH_TOP, 0.3))])
    solid_block = ob.copy()
    solid_block.data = ob.data.copy()
    G.COLL["_work"].objects.link(solid_block)
    # cavity: thin skirts low down, thicker where the pins are
    low = G.prism("low", half_plan(-5, D.X_IN, D.Y_THIN, P.R_OUT - P.SKIRT_THIN), -E, P.Z_THIN)
    high = G.prism("high", half_plan(-5, D.X_IN, D.Y_SKIRT, P.R_IN_UP), P.Z_THIN - 0.01, H + E)
    G.cut(ob, G.union(low, high))

    # seam wall: closes the half, and above Z_TIE ties the two skirts together
    xs0, xs1 = P.SEAM, P.SEAM + P.SEAM_WALL
    y_t = D.Y_TRAY
    wall = box(xs0, xs1, -y_t, y_t, P.Z_SEAM_WALL, H)
    tie = box(xs0, xs1, -(D.Y_SKIRT + 0.5), D.Y_SKIRT + 0.5, P.Z_TIE, H)
    wall = intersect(G.union(wall, tie), solid_block)
    # finger notch: straight sides, then 45 degrees down to a 9 mm flat (a short bridge in print)
    d0, w, n = P.DIP_Z, P.SLOT_Y, 4.5
    dip = G.prism_x("dip", [(d0, -n), (d0, n), (d0 + w - n, w), (H + E, w), (H + E, -w), (d0 + w - n, -w)], -E, xs1 + E)
    G.cut(wall, dip)

    # tray ledges (45-degree top, the tray's flange sits on it)
    zp = P.TRAY_FLANGE_Z - P.TRAY_REST
    yl = D.Y_SKIRT - P.LEDGE

    def ledge(s):
        ys = D.Y_SKIRT + 0.3
        return G.prism_x("ledge", [(P.Z_TIE, s * yl), (yl + zp, s * yl), (ys + zp, s * ys), (P.Z_TIE, s * ys)],
                         xs1 - 0.5, 64.5)

    # sloped shelf under the hinge: stops the tray sliding outwards, catches stray parts
    t = 1.6 * math.sqrt(2)
    xt, xw = P.TRAY_X1 + 0.6, D.X_IN + 0.4
    k = -13.4
    shelf = G.prism_y("shelf", [(xt, xt + k - t), (xw, xw + k - t), (xw, xw + k), (xt, xt + k)],
                      -(D.Y_SKIRT + 0.3), D.Y_SKIRT + 0.3)

    # hinge stubs for the lid: flats let its fork drop on at LID_KEY degrees and at no other angle
    def stub(s):
        prof = flat_circle(0.0, P.STUB_R, P.STUB_FLAT, 0.0)
        k_ = math.radians(P.THROAT_DIR - P.LID_KEY)
        c, q = math.cos(k_), math.sin(k_)
        prof = [(P.HX + c * u - q * v, P.HZ + q * u + c * v) for u, v in prof]
        return G.prism_y("stub", prof, s * (D.Y_SKIRT + 0.3), s * (D.Y_SKIRT - P.STUB_L))

    G.union(ob, wall, shelf, *both(ledge), *both(stub))
    for c in shell_seat_cutters():
        G.cut(ob, c)

    # V-key: ridge at the back, groove at the front; its twin half is turned round, so they mate
    kh = P.KEY_H
    z0, z1 = 40.5, 50.5

    def key(y, d, b, za, zb):
        """V prism: depth d from the seam plane, half base b, 45-degree ends."""
        return G.loft("key", [(za, [(xs0 + 0.3, y - b), (xs0 + 0.3, y + b), (xs0 + 0.2, y)]),
                              (za + d, [(xs0 + 0.3, y - b), (xs0 + 0.3, y + b), (xs0 - d, y)]),
                              (zb - d, [(xs0 + 0.3, y - b), (xs0 + 0.3, y + b), (xs0 - d, y)]),
                              (zb, [(xs0 + 0.3, y - b), (xs0 + 0.3, y + b), (xs0 + 0.2, y)])])

    G.union(ob, key(P.KEY_Y, kh, kh + 0.3, z0, z1))
    g = kh - 2 * P.SEAM + 0.35  # groove depth: ridge height past the seam + 0.35
    groove = G.prism("groove", [(xs0 - E, -P.KEY_Y - g - E), (xs0 + g, -P.KEY_Y), (xs0 - E, -P.KEY_Y + g + E)],
                     z0 - 3, z1 + 2)
    G.cut(ob, groove)

    if mark:
        t = G.text_solid("mark", "ODD LAYER", 5.0, 0, 1.0, spacing=1.12)
        # text plane XY -> front face XZ, 0.5 deep
        t.data.transform(Matrix.Translation((53.0, -D.Y_OUT + 0.5, 7.2)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        G.cut(ob, t)
    return ob


# =====================================================================================
# lift-out tray
# =====================================================================================


def tray(kind="grid"):
    """'grid': six cells for screws and components. 'lanes': two long cells for stationery."""
    x0, x1, z0, z1 = P.TRAY_X0, P.TRAY_X1, P.TRAY_Z0, P.TRAY_Z1
    y, yf = D.Y_TRAY, D.Y_ARM1
    zf = y + P.TRAY_FLANGE_Z  # where the 45-degree flange starts
    ze = yf + P.TRAY_FLANGE_Z

    def plan(yy, i=0.0):
        return G.rrect(x0 + i, x1 - i, -yy + i, yy - i, 2.0 - i, 6)

    ob = G.loft("Tray", [(z0, plan(y, 0.5)), (z0 + 0.5, plan(y)), (zf, plan(y)), (ze, plan(yf)),
                         (z1 - 0.4, plan(yf)), (z1, plan(yf, 0.4))])
    w, dv = P.TRAY_WALL, P.DIV
    xa, xb, yi = x0 + w, x1 - w, y - w
    zc = z0 + P.TRAY_FLOOR
    xm = (xa + xb) / 2
    xcells = ((xa, xm - dv / 2), (xm + dv / 2, xb))
    if kind == "grid":
        cy = (2 * yi - 2 * dv) / 3
        ys = (-yi, -yi + cy, -yi + cy + dv, yi - cy - dv, yi - cy, yi)
        ycells = ((ys[0], ys[1]), (ys[2], ys[3]), (ys[4], ys[5]))
    else:
        ycells = ((-yi, yi),)
    zt = z1 + E
    cells = []
    for xc in xcells:
        for yc in ycells:
            c = coved(*xc, *yc, zc, zt, 2.0, P.COVE if kind == "lanes" else 3.5)
            # follow the flange outwards at the two long ends
            for s in (1, -1):
                if abs(yc[1 if s > 0 else 0]) < yi - 0.1:
                    continue
                zi = zf + w * (math.sqrt(2) - 1)  # keeps the sloped wall as thick as the rest
                yy = yf - w
                fun = G.prism_x("f", [(zi, s * (yi - 3)), (zi, s * yi), (zi + yy - yi, s * yy), (zt, s * yy),
                                      (zt, s * (yi - 3))], xc[0], xc[1])
                G.union(c, fun)
            cells.append(c)
    # finger scoop: the wall under the finger slot leans back at 45 degrees
    b = P.SLOT_Y + 1.2
    t = w * math.sqrt(2)
    zs, xs = P.SCOOP_Z, x0

    def wedge(name, dz, half, x_lo, xmax):
        return G.prism_y(name, [(x_lo, zs - dz - (xs - x_lo)), (xmax, zs - dz + xmax - xs),
                                (xmax, zt + E), (x_lo, zt + E)], -half, half)

    for c in cells:
        if min(v.co.x for v in c.data.vertices) < xm - 5:
            G.cut(c, wedge("block", t, b, xs - 3, xs + zt - zs + t))
    G.cut(ob, G.join_cutters("cells", cells))
    xmax = xs + z1 - zs
    G.cut(ob, wedge("scoop", 0.0, P.SLOT_Y, xs - 3, xmax))
    ob.name = "Tray_" + kind.capitalize()
    return ob


# =====================================================================================
# lid
# =====================================================================================


def lid():
    H, t = P.H, P.LID_T
    zb = H - t
    x0, y = P.SEAM + P.SEAM_WALL + P.LID_GAP, D.Y_SKIRT - P.LID_GAP
    ax, az, R = P.HX, P.HZ, P.HUB_R
    # outer edge stays inside a circle about the hinge, so it turns without touching the wall
    edge = [(ax + math.sqrt(R * R - (H - az) ** 2) - 0.02, H),
            (ax + R * math.cos(math.radians(15)), az + R * math.sin(math.radians(15)))]
    xe = ax + math.sqrt(R * R - (zb - az) ** 2) - 0.12
    slab = G.prism_y("Lid", [(x0, zb), (xe, zb), (edge[1][0], edge[1][1]), edge[0], (x0, H)], -y, y)

    def plan(i):
        return half_plan(x0 + i, ax + R + 0.1, y - i, 1.0, 0.5)

    slab = intersect(slab, G.loft("pl", [(zb - E, plan(0)), (H - 0.5, plan(0)), (H, plan(0.5))]))
    hw = P.HUB_W

    def hub(s):
        c = G.circle(ax, az, R, P.SEG)
        h = G.prism_y("hub", c, s * y, s * (y - hw))
        top = box(ax - 9, ax + 9, -60, 60, H, H + 9)
        return G.cut(h, top)

    G.union(slab, *both(hub))
    for s in (1, -1):
        bore = G.prism_y("b", G.circle(ax, az, P.HOLE_R, P.SEG), s * (y + E), s * (y - hw - E))
        th = P.THROAT
        c, q = math.cos(math.radians(P.THROAT_DIR)), math.sin(math.radians(P.THROAT_DIR))
        thr = G.prism_y("t", [(ax + c * u - q * v, az + q * u + c * v) for u, v in ((0, -th), (9, -th), (9, th), (0, th))],
                        s * (y + E), s * (y - hw - E))
        # the fork opens below the plate only: the visible edge stays whole
        G.cut(slab, G.union(bore, intersect(thr, box(ax - 9, ax + 9, -60, 60, az - 9, zb))))
    # finger slot, half in each lid
    yy, r = P.SLOT_Y, 7.0

    def slot(i):
        return G.rrect(-20, P.SLOT_X + i, -yy - i, yy + i, r + i)

    G.cut(slab, G.loft("slot", [(zb - E, slot(0)), (H - 0.6, slot(0)), (H, slot(0.6)), (H + E, slot(0.6))]))
    slab.name = "Lid"
    return slab


# =====================================================================================
# fit coupon: one real base pivot and one real shell seat on a common foot
# =====================================================================================


def coupon(base_ob, shell_ob):
    def piece(src, bx, mat):
        me = src.data.copy()
        o = G.bpy.data.objects.new("piece", me)
        G.COLL["_work"].objects.link(o)
        intersect(o, bx)
        o.data.transform(mat)
        return o

    xb, zb = D.BASE_PINS[0]
    a = piece(base_ob, box(xb - 11, xb + 9, D.Y_BASE_IN - 0.01, D.Y_BASE + E, 4.0, 25.0),
              Matrix.Translation((-xb, -D.Y_BASE, -4.0 + 0.8)))
    xw, zw = D.WING_PINS[0]
    flip = Matrix.Rotation(math.pi, 4, "X")
    b = piece(shell_ob, box(-E, 16.0, D.Y_SKIRT - 0.001, D.Y_OUT + E, zw - 8.5, zw + 8.5),
              Matrix.Translation((-8, 14 + D.Y_OUT, zw + 8.5 + 0.8)) @ flip)
    foot = G.loft("Fit_Coupon", [(0, G.rrect(-13, 11, -8.0, 20.0, 2)), (1.0, G.rrect(-13, 11, -8.0, 20.0, 2))])
    return G.union(foot, a, b)


# =====================================================================================
# print orientation
# =====================================================================================

FLIP_X = Matrix.Rotation(math.pi, 4, "X")
PRINT = {
    "Base": Matrix(),
    "Shell": FLIP_X,  # top rim on the bed
    "Tray_Grid": Matrix(),
    "Tray_Lanes": Matrix(),
    "Lid": FLIP_X,  # visible face on the bed
    "Arm": Matrix(),  # already on its edge
    "Arm_Loose": Matrix(),
    "Arm_Snug": Matrix(),
    "Fit_Coupon": Matrix(),
}
QTY = {"Base": 1, "Shell": 2, "Tray_Grid": 1, "Tray_Lanes": 1, "Lid": 2, "Arm": 8}


def on_bed(ob, name):
    """Matrix that puts a part on the bed: rotated, centred in XY, lowest point at z = 0."""
    M = PRINT[name]
    co = [M @ v.co for v in ob.data.vertices]
    cx = (min(c.x for c in co) + max(c.x for c in co)) / 2
    cy = (min(c.y for c in co) + max(c.y for c in co)) / 2
    return Matrix.Translation((-cx, -cy, -min(c.z for c in co))) @ M


def build_all():
    p = {}
    p["Arm"] = arm()
    p["Base"] = base()
    p["Shell"] = shell()
    p["Tray_Grid"] = tray("grid")
    p["Tray_Lanes"] = tray("lanes")
    p["Lid"] = lid()
    p["Arm_Snug"] = arm(P.PIN_R + 0.1, P.FLAT, "Arm_Snug")
    p["Arm_Loose"] = arm(P.PIN_R - 0.1, P.FLAT - 0.1, "Arm_Loose")
    p["Fit_Coupon"] = coupon(p["Base"], p["Shell"])
    for k, o in p.items():
        o.name = o.data.name = k
    return p
