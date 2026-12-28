"""46 stand plate, 47 brackets (L/R), 48 controls plinth, 49 edition plate -
from params.json. Engine frame, +X = front. Since D129 this module leads and cad/stand_v8.py is the old shape:
no wire channel (the plinth's back is open, the leads lie on top of the plate), the plinth is screwed on from
below, its names are on the top face, and the brass plate sits on the walnut base, not on the plate's edge."""
import math

from .. import bpyutil as U
from .. import fitcut as F
from ..params import P


BRACKET_FILLET = 4.0
PLINTH_SCREWS = ((131.0, -38.0), (129.0, -93.0))     # x, y: 1.3 mm or more to jack, rocker, pot and START, 1.9 to the rubber foot


def _d():
    ST, PL = P.STAND, P.PLINTH
    XC = ST["x_offset"]
    d = dict(ST=ST, PL=PL, XC=XC, X0=XC - ST["l"] / 2, X1=XC + ST["l"] / 2, Y0=-ST["w"] / 2, Y1=ST["w"] / 2, ZT=ST["z_top"])
    d["ZB"] = d["ZT"] - ST["t"]
    d["SY1"] = P.PAN["w_sump"] / 2
    return d


def _rbox(name, x0, x1, y0, y1, z0, z1, r):
    return U.rrect_prism(name, (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r, z0, z1)


def bracket_positions():
    return [(x, sgn) for x in P.STAND["bracket_x"] for sgn in (-1, 1)]


def bracket(sgn=1):
    """One outline (foot + strut + tab, inner corners rounded) pushed to its width, both sides chamfered; 47B is the mirror."""
    if sgn < 0:
        left = bracket(1)
        right = U.mirror_y(left, "47B_bracket_R")
        F.FITS[right.name] = [dict(f, p=[f["p"][0], -f["p"][1], f["p"][2]], d=[f["d"][0], -f["d"][1], f["d"][2]]) for f in F.FITS.get(left.name, [])]
        U.delete(left)
        return right
    from shapely.geometry import Polygon, box as rect
    from shapely.ops import unary_union
    d = _d()
    ST, ZT = d["ST"], d["ZT"]
    t, w = ST["bracket_t"], ST["bracket_w"]
    yf, yw, z_tab, hh = ST["foot_y"], d["SY1"] + 0.2, ST["bracket_tab_z"], ST["bracket_tab_h"] / 2
    A, B = (yf - 14.0, ZT + t / 2), (yw + t / 2, z_tab - hh + 2.0)
    dy, dz = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dy, dz)
    ny, nz = -dz / L * t / 2, dy / L * t / 2
    strut = Polygon([(A[0] + ny, A[1] + nz), (B[0] + ny, B[1] + nz), (B[0] - ny, B[1] - nz), (A[0] - ny, A[1] - nz)])
    shape = unary_union([rect(yf - 22, ZT, yf + 20, ZT + t), rect(yw, z_tab - hh, yw + t, z_tab + hh), strut])
    r = BRACKET_FILLET                                                      # closing: only the inner corners get filled
    shape = shape.buffer(r, quad_segs=16, join_style="mitre", mitre_limit=20).buffer(-r, quad_segs=16).simplify(0.01)
    outline = [p for p in shape.exterior.coords][:-1]
    b = U.prism_chamfered("47_bracket_L", outline, -w / 2, w / 2, 1.0)
    for dx in (-8.0, 8.0):
        U.boolean(b, U.cylinder("tab_clear", P.hole["M3_CLEAR"] / 2, yw - 1, yw + t + 1, dx, z_tab, "Y"))
        U.boolean(b, U.cylinder("tab_cbore", P.hole["M3_CBORE"] / 2, yw + t - P.SCREW_FLOOR + 1.5, yw + t + 6, dx, z_tab, "Y"))
        U.boolean(b, U.cylinder("foot_ins", P.insert_hole / 2, ZT - 1, ZT + P.INSERT_DEPTH, dx, yf))
    zs = [v.co.z for v in b.data.vertices]
    if abs(min(zs) - ZT) > 0.05 or abs(max(zs) - (z_tab + hh)) > 0.05:      # the old bevelled version broke at some heights
        raise SystemExit(f"bracket: z {min(zs):.2f}..{max(zs):.2f}, should be {ZT:.2f}..{z_tab + hh:.2f}")
    U.shade(b)
    return b


def stand_plate():
    d = _d()
    ST, PL, XC, X0, X1, Y0, Y1, ZT, ZB = d["ST"], d["PL"], d["XC"], d["X0"], d["X1"], d["Y0"], d["Y1"], d["ZT"], d["ZB"]
    pl = _rbox("46_stand_plate", X0, X1, Y0, Y1, ZB, ZT, 8.0)
    U.bevel_edges(pl, ST["chamfer"], 1, lambda c, dd: abs(c.z - ZT) < 0.2 and abs(dd.z) < 0.1)
    cw, cd = ST["cutout"]
    U.boolean(pl, _rbox("cutout", -cw / 2, cw / 2, -cd / 2, cd / 2, ZB - 1, ZT + 1, 6.0))
    for x, sgn in bracket_positions():
        for dx in (-8.0, 8.0):
            U.boolean(pl, U.cylinder("br_clear", P.hole["M3_CLEAR"] / 2, ZB - 1, ZT + 1, x + dx, sgn * ST["foot_y"]))
            U.boolean(pl, U.cylinder("br_cbore", P.hole["M3_CBORE"] / 2, ZB - 1, ZB + ST["t"] - P.SCREW_FLOOR, x + dx, sgn * ST["foot_y"]))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x = XC + sx * (ST["l"] / 2 - ST["feet_inset"])
            y = sy * (ST["w"] / 2 - ST["feet_inset"])
            ring = U.cylinder("foot_ring", ST["feet_d"] / 2 + 0.5, ZB - 1, ZB + 0.4, x, y)
            U.boolean(ring, U.cylinder("foot_ring_in", ST["feet_d"] / 2 - 0.3, ZB - 2, ZB + 1, x, y))
            U.boolean(pl, ring)
    for px, py in PLINTH_SCREWS:                                      # up into the plinth's two pillars, heads sunk
        U.boolean(pl, U.cylinder("pl_clear", P.hole["M3_CLEAR"] / 2, ZB - 1, ZT + 1, px, py))
        U.boolean(pl, U.cylinder("pl_cbore", P.hole["M3_CBORE"] / 2, ZB - 1, ZB + ST["t"] - P.SCREW_FLOOR, px, py))
    U.shade(pl)
    return pl


def edition_plate(number=1):
    d = _d()
    X1, ZT, ZB = d["X1"], d["ZT"], d["ZB"]
    e = P.EDITION_PLATE
    zc = (ZT + ZB) / 2
    x0 = X1 - e["depth"] + e["tape"]
    ring_a = [(x0, P.edition_y + u, zc + v) for u, v, _ in U.rrect_ring(0, 0, e["w"], e["h"], e["r"], 0)]
    ring_b = [(x0 + e["t"], P.edition_y + u, zc + v) for u, v, _ in U.rrect_ring(0, 0, e["w"], e["h"], e["r"], 0)]
    plate = U.loft("49_edition_plate", [ring_a, ring_b])
    face = x0 + e["t"]
    for text, size, dz in P.edition_texts:
        tm = U.text_mesh("edition_text", text.format(number=number), size, 0.5 * 2)
        # text drawn in XY (+X right, +Y up) -> plate face: right = +Y, up = +Z, normal +X
        U.rot(tm, 'X', 90)          # +Y (up) -> +Z first,
        U.rot(tm, 'Z', 90)          # then +X -> +Y. The other way round the letters stand edge-on (D129)
        U.move(tm, face - 0.12 + 0.5, P.edition_y, zc + dz)
        U.boolean(plate, tm)
    U.shade(plate)
    return plate


def plinth():
    d = _d()
    ST, PL, ZT = d["ST"], d["PL"], d["ZT"]
    x0, x1 = PL["x0"], PL["x0"] + PL["depth"]
    y0, y1 = PL["y"]
    z0, z1 = ZT, ZT + PL["h"]
    bx = _rbox("48_controls_plinth", x0, x1, y0, y1, z0, z1, 4.0)
    U.bevel_edges(bx, 1.5, 2, lambda c, dd: abs(c.z - z1) < 0.2 and abs(dd.z) < 0.1)
    w = PL["wall"]
    U.boolean(bx, _rbox("plinth_in", x0 + w, x1 - PL["face_t"], y0 + w, y1 - w, z0 - 1, z1 - w, 2.0))
    zc = ZT + PL["controls_z"]
    sizes = {c[0]: c[3] for c in P.CONTROLS}
    for name, y in PL["controls"]:
        dia = sizes[name]
        U.boolean(bx, U.cylinder("ctl_hole", dia / 2 + P.HOLE_COMP / 2, x1 - PL["face_t"] - 1, x1 + 1, y, zc, "X"))
        if name == "speed":
            U.boolean(bx, U.cylinder("pot_tab", P.POT_TAB["d"] / 2, x1 - PL["face_t"] - 1, x1 + 1, y + P.POT_TAB["dy"], zc, "X"))
        tm = U.text_mesh("label", P.plinth_labels[name], 5.0, 0.5 * 2)
        U.rot(tm, 'Z', 90)          # read from the front: right = +Y, up = away from you (-X)
        U.move(tm, x1 - 9.0, y, z1)
        U.boolean(bx, tm)
    # open back (it faces the pan, nobody sees it): the START button with its red socket is about 45 mm deep, the box
    # only 34, and the leads leave this way. Prints top down, so no supports.
    U.boolean(bx, U.box("open_back", x0 - 1, x0 + w + 0.01, -102.0, -14.0, z0 - 1, z1 - w))
    for px, py in PLINTH_SCREWS:
        U.boolean(bx, U.cylinder("scr_pillar", 4.5, z0, z1 - w + 0.1, px, py), "UNION")
        U.boolean(bx, U.cylinder("scr_ins", P.insert_hole / 2, z0 - 1, z0 + P.INSERT_DEPTH, px, py))
    U.shade(bx)
    return bx


def build_all():
    return {"stand_plate": stand_plate(), "bracket": bracket(1), "bracket_m": bracket(-1), "plinth": plinth(), "edition_plate": edition_plate()}


def placed(lib):
    out = [("stand_plate", U.copy(lib["stand_plate"], "stand_plate")), ("plinth", U.copy(lib["plinth"], "plinth"))]   # the brass plate sits on the walnut base
    for x, sgn in bracket_positions():
        b = U.copy(lib["bracket"] if sgn > 0 else lib["bracket_m"], f"bracket_{'R' if sgn < 0 else 'L'}{x:+.0f}")
        U.move(b, x, 0, 0)
        out.append((b.name, b))
    return out
