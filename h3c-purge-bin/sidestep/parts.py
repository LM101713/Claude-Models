"""SIDESTEP parts, CadQuery. Four printed bodies: spine, hood, canister, cap, plus two hook keys."""
import cadquery as cq
from .params import P, SLOPE, mark_polys
from .panel import V, SCREWS

S45 = 0.5 ** 0.5


def poly(pts, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def prism_yz(pts, x0, x1):
    """Profile in (z, y) extruded along x."""
    w = cq.Workplane("YZ").workplane(offset=x0).polyline([(y, z) for z, y in pts]).close()
    return w.extrude(x1 - x0)


# ------------------------------------------------------------------ hood
def hood_outline(off=0.0):
    l, r = P.hood_l + off, P.hood_r - off
    k = off * (1 + SLOPE ** 2) ** 0.5
    return [(l, P.hood_t(l) - k), (r, P.hood_t(r) - k), (r, P.hood_b(r) + k), (l, P.hood_b(l) + k)]


def hood_solid(off, z0, z1, R, edge):
    """Prism with rounded corners and a front fillet that starts at 45 deg, so it prints face down."""
    k = edge * (1 - S45)
    o = hood_outline(off)
    zt = z1 + (k if edge else 0)
    b = poly(o, z0, zt)
    zm = (z0 + zt) / 2
    for (x, y), rad in zip(o, (R, R, 0, R)):
        if rad > 0.3:
            b = b.edges("|Z").edges(cq.selectors.NearestToPointSelector((x, y, zm))).fillet(rad)
    if edge:
        b = b.faces(">Z").edges().fillet(edge)
        b = b.cut(box(-400, 400, -400, 400, z1, z1 + 50))
    return b


def hood():
    w = P.wall
    outer = hood_solid(0, P.spine_z0, P.hood_z, P.hood_R, P.hood_edge)
    inner = hood_solid(w, P.spine_z0 - 1, P.hood_z - w, P.hood_R - w, P.hood_edge - w)
    h = outer.cut(inner)
    # 45 deg slide: a wall that is a straight extrusion along z
    x0, x1 = P.hood_l + w * 0.5, P.hood_r
    t = w / S45
    ramp = poly([(x0, P.ramp0 - x0), (x1, P.ramp0 - x1), (x1, P.ramp0 - x1 - t), (x0, P.ramp0 - x0 - t)], P.spine_z1 + 0.2, P.hood_z - w * 0.5)
    h = h.union(ramp.intersect(hood_solid(0.4, 0, P.hood_z - 0.4, P.hood_R - .4, P.hood_edge - .4)))
    # outlet into the canister, open to the back so nothing bridges
    top = P.can_top0 - 8.0
    xa, xb = P.hood_r - 2 * w, P.hood_r + 1
    h = h.cut(poly([(xa, P.ramp0 - xa), (xb, P.ramp0 - xb), (xb, top), (xa, top)], P.spine_z1 + 0.2, P.outlet_z))
    # let the spine tail pass under the right wall
    h = h.cut(box(P.hood_r - 2 * w, P.hood_r + 1, -200, SPINE_NECK_T + 0.4, -1, P.spine_z1 + 0.2))
    # snap ridges on the inner walls
    for x, ys, sgn in ((P.hood_l + w, (44, -20, -66), 1), (P.hood_r - w, (44, 0), -1)):
        for y in ys:
            r = prism_ridge(x, y, sgn)
            h = h.union(r)
    return h


SPINE_NECK_T = -54.0      # top of the spine where it leaves the hood


def prism_ridge(x, y, sgn, grow=0.0, L=14.0):
    zc = (P.spine_z0 + P.spine_z1) / 2
    d, hh = 0.7 + grow, 1.1 + grow
    pts = [(x - sgn * 0.5, zc - hh - .5), (x, zc - hh), (x + sgn * d, zc), (x, zc + hh), (x - sgn * 0.5, zc + hh + .5)]
    return cq.Workplane("XZ").workplane(offset=-(y + L / 2 + grow)).polyline(pts).close().extrude(L + 2 * grow)


# ------------------------------------------------------------------ spine
def spine():
    i = P.wall + P.spine_inset
    plate = hood_solid(i, P.spine_z0, P.spine_z1, P.hood_R - i, 0)
    # trim to the hood's own lower edge, then add the tail behind the canister
    tail = box(P.hood_r - i - 12, P.can_r() - 7, P.spine_tail, SPINE_NECK_T, P.spine_z0, P.spine_z1)
    tail = tail.cut(box(P.hood_r - i - 13, P.can_l() + 7, -400, P.hood_b(P.hood_r) + 6, -5, 50))
    xa, k = P.hood_r - 40, i * (1 + SLOPE ** 2) ** 0.5
    tail = tail.cut(poly([(xa, P.hood_b(xa) + k), (P.hood_r + 0.5, P.hood_b(P.hood_r + 0.5) + k), (P.hood_r + 0.5, -400), (xa, -400)], -5, 50))
    # top of the tail runs parallel to the cap and stays hidden behind it
    f = lambda x: SPINE_NECK_T - SLOPE * (x - P.hood_r)
    tail = tail.cut(poly([(P.hood_r, f(P.hood_r)), (200, f(200)), (200, 200), (P.hood_r, 200)], -5, 50))
    tail = tail.edges("|Z").edges(">X").fillet(8)
    tail = tail.edges("|Z").edges("<Y").edges("<X").fillet(8)
    s = plate.union(tail)
    # purge window
    cx = V["outlet_w"] / 2 - V["outlet_rim"] - P.collar_clear
    ct = V["outlet_h"] / 2 - V["outlet_rim"] - P.collar_clear - P.install_drop
    r = V["outlet_r"] - V["outlet_rim"]
    win = box(-cx + P.collar_t, cx - P.collar_t, -V["outlet_h"] / 2 - 3, ct - P.collar_t, -20, 20).edges("|Z").edges(">Y").fillet(r - P.collar_t)
    # collar: inverted U that enters the outlet
    col = box(-cx, cx, -V["outlet_h"] / 2 + 10, ct, -P.collar_in, P.spine_z0 + 0.5).edges("|Z").edges(">Y").fillet(r)
    col = col.faces("<Z").edges().chamfer(0.6)
    s = s.union(col).cut(win)
    # keyholes for the canister cleats: open window above, dovetail seat below
    xc = (P.can_l() + P.can_r()) / 2
    c = P.cleat_clear
    for y in P.cleat_y:
        y0, y1 = y - P.cleat_h / 2, y + P.cleat_h / 2
        s = s.cut(cleat_prism(xc, y0 - c, y1 + 1, c))
        ww = P.cleat_w / 2 + P.cleat_flare + 1.0
        s = s.cut(box(xc - ww, xc + ww, y1, y1 + P.lift + 0.5, -5, 20))
    # key pockets
    for sx in (-1, 1):
        s = s.cut(key_block(sx, P.key_clear))
    # pads so the plate never rides on paint or screw heads
    for x, y in ((-33, 60), (28, 30), (-33, -20), (103, -189), (49, -189)):
        s = s.union(cq.Workplane("XY").circle(3.5).extrude(P.pad + 0.5).translate((x, y, 0)))
    for x, y in SCREWS:
        if P.hood_l < x < P.can_r() and P.spine_tail - 5 < y < P.hood_t0:
            s = s.cut(cq.Workplane("XY").circle(4.6).extrude(P.spine_z0 + 1.6 + 5).translate((x, y, -5)))
    # snap grooves
    for x, ys, sgn in ((P.hood_l + P.wall, (44, -20, -66), 1), (P.hood_r - P.wall, (44, 0), -1)):
        for y in ys:
            s = s.cut(prism_ridge(x, y, sgn, 0.2))
    return s


def cleat_prism(xc, y0, y1, c=0.0):
    a, f, z1, d = P.cleat_w / 2 + c, P.cleat_flare, P.can_z0, P.cleat_d
    zin = P.spine_z1 + 0.01 if c else z1 + 0.6
    zt = P.spine_z0 - 0.01 if c else z1 - d
    k = f / d
    pts = [(xc - a - k * (z1 - zin), zin), (xc + a + k * (z1 - zin), zin), (xc + a + k * (z1 - zt), zt), (xc - a - k * (z1 - zt), zt)]
    return cq.Workplane("XZ").workplane(offset=-y1).polyline(pts).close().extrude(y1 - y0)


# ------------------------------------------------------------------ hook keys
def key_x(sx):
    return sx * (V["hook_x_in"] + V["hook_x_out"]) / 2


def key_block(sx, c=0.0):
    """Dovetailed body that sits in the spine (tapered so it cannot pull through)."""
    x, w = key_x(sx), P.key_w / 2 + c
    y0, y1 = V["hook_y"] - 6.5 - c, V["hook_y"] + 7.5 + c
    k = 1.4
    z0, z1 = P.spine_z0 - (0.01 if c else 0), P.spine_z1 + (0.01 if c else 0)
    pts = [(z0, y0), (z1, y0 - k), (z1, y1 + k), (z0, y1)]
    return prism_yz(pts, x - w, x + w)


def key(sx=1):
    """J-hook. Printed on its side so the layer lines run along the hook, not across it."""
    x, w = key_x(sx), P.key_w / 2
    e, d, t = V["hook_y"], V["hook_recess_d"], V["sheet_t"]
    c = 0.25
    b = key_block(sx)
    neck = [(P.spine_z0 + .5, e + 0.1), (P.spine_z0 + .5, e + 3.4), (-d + c + 2.15, e + 3.4), (-d + c, e + 0.9), (-d + c, e - 3.7),
            (-d + c + 0.7, e - 4.5), (-t - c - 0.3, e - 4.5), (-t - c, e - 3.7), (-t - c, e + 0.1)]
    return b.union(prism_yz(neck, x - w, x + w))


# ------------------------------------------------------------------ canister and cap
def can_foot(off, y0, y1, R, Rb):
    l, r, z0, z1 = P.can_l() + off, P.can_r() - off, P.can_z0 + off, P.can_z1 - off
    b = box(l, r, y0, y1, z0, z1)
    b = b.edges("|Y").edges(">Z").fillet(R)
    b = b.edges("|Y").edges("<Z").fillet(Rb)
    return b


def above(y_at_left, slope=SLOPE):
    """Half space above the sloped line (outer top reference)."""
    l = P.can_l()
    x0, x1 = l - 40, P.can_r() + 40
    f = lambda x: y_at_left - slope * (x - l)
    return poly([(x0, f(x0)), (x1, f(x1)), (x1, 200), (x0, 200)], -50, 150)


def canister(logo=True):
    w = P.wall
    k = P.can_edge * (1 - S45)
    o = can_foot(0, P.can_b - k, P.can_top0 + 20, P.can_R, P.can_Rb)
    o = o.faces("<Y").edges().fillet(P.can_edge)
    o = o.cut(box(-400, 400, -400, P.can_b, -50, 150))
    inner = can_foot(w, P.can_b + P.floor, P.can_top0 + 30, P.can_R - w, P.can_Rb - w)
    inner = inner.faces("<Y").edges().fillet(2.4)
    c = o.cut(inner)
    c = c.cut(above(P.can_top0 - P.cap_t - P.cap_gap))
    # inlet: a notch open to the rim, so there is no bridge and the canister can lift past the hood
    nb = P.ramp0 - P.hood_r - P.notch_step
    c = c.cut(box(P.can_l() - 1, P.can_l() + w + 1.5, nb, 100, *P.notch_z))
    # cleats
    xc = (P.can_l() + P.can_r()) / 2
    for y in P.cleat_y:
        y0, y1 = y - P.cleat_h / 2, y + P.cleat_h / 2
        cl = cleat_prism(xc, y0, y1)
        lead = prism_yz([(P.can_z0, y0), (P.can_z0 - 8, y0 + 8), (P.can_z0 - 8, y0 - 1), (P.can_z0 + .0, y0 - 1)], xc - 40, xc + 40)
        c = c.union(cl.cut(lead))
    # heel fins rest on the panel; the lower edge leaves the wall at 45 deg
    a, b = P.can_z0 + 1, P.can_b + 8
    for x in (P.can_l() + 12, P.can_r() - 12):
        c = c.union(prism_yz([(a, b), (0.4, b + a - 0.4), (0.4, b + 20), (a, b + 30)], x - 1.5, x + 1.5))
    # fingernail relief under the low end of the cap
    yr = P.can_t(P.can_r()) - P.cap_t - P.cap_gap
    c = c.cut(box(P.can_r() - 1.0, P.can_r() + 5, yr - 3.2, yr + 5, 26, 44).edges("|X").edges("<Y").fillet(3.0))
    # grip flutes on the right flank and the exposed part of the left flank
    for i in range(6):
        z = 20 + i * 4.6
        for x in (P.can_r(), P.can_l()):
            f = cq.Workplane("XZ").workplane(offset=-(-158)).center(x, z).circle(0.95).extrude(92)
            c = c.cut(f)
    if logo:
        c = c.cut(logo_solid(P.can_z1 - P.logo_depth, P.can_z1 + 5))
    return c


def logo_solid(z0, z1, off=0.0):
    b = None
    for p in mark_polys(P.logo_h, (P.can_l() + P.can_r()) / 2, P.logo_y):
        q = poly(p, z0, z1)
        b = q if b is None else b.union(q)
    return b


def cap():
    w = P.wall
    o = can_foot(0, -140, 40, P.can_R, P.can_Rb)
    k = P.cap_edge * (1 - S45) * (1 + SLOPE ** 2) ** 0.5
    o = o.cut(above(P.can_top0 + k)).cut(below(P.can_top0 - P.cap_t))
    n = (SLOPE, 1, 0)
    o = o.faces(cq.selectors.DirectionMinMaxSelector(cq.Vector(*n), True)).edges().fillet(P.cap_edge)
    o = o.cut(above(P.can_top0))
    # lip that locates in the canister mouth
    lo = can_foot(w + 0.25, -160, 40, P.can_R - w - .25, P.can_Rb - w - .25 if P.can_Rb - w - .25 > .6 else .8)
    li = can_foot(w + 0.25 + 1.8, -170, 50, P.can_R - w - 2, 0.6)
    lip = lo.cut(li).cut(above(P.can_top0 - P.cap_t + 0.5)).cut(below(P.can_top0 - P.cap_t - 5.5))
    lip = lip.cut(box(P.can_l() - 5, P.can_l() + 8, -200, 100, P.notch_z[0] - 1, P.notch_z[1] + 1))
    return o.union(lip)


def below(y_at_left):
    l = P.can_l()
    x0, x1 = l - 40, P.can_r() + 40
    f = lambda x: y_at_left - SLOPE * (x - l)
    return poly([(x0, f(x0)), (x1, f(x1)), (x1, -400), (x0, -400)], -50, 150)


ALL = {"spine": spine, "hood": hood, "canister": canister, "cap": cap,
       "key_L": lambda: key(-1), "key_R": lambda: key(1)}
