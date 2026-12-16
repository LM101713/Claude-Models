"""SKYHOOK SH-05 geometry (build123d / OpenCascade B-rep).

Every part is built in the global assembly frame (desk at z = 0). The export step moves
each part down to sit on the bed; all three print in their assembled orientation.
"""
import math
import os

from build123d import (Align, Axis, BuildLine, BuildSketch, Compound, Cylinder, Line, Location, Plane,
                       Solid, Text, ThreePointArc, Bezier, Transition, chamfer, extrude, fillet,
                       make_face, revolve, sweep, Box, Vector)
from bd_warehouse.thread import Thread

from . import params as P

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# --------------------------------------------------------------------------- 2D helpers
def rounded_polygon(pts, radii):
    """Closed polygon in a 2D (u, v) plane with a tangent fillet arc of radius radii[i]
    at vertex i (0 = sharp). Returns a list of ('line', a, b) / ('arc', a, mid, b)."""
    n = len(pts)
    p = [(float(x), float(y)) for x, y in pts]
    corners = []
    for i in range(n):
        r = radii[i]
        if r <= 0:
            corners.append((p[i], p[i], None))
            continue
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        ux, uy = a[0] - b[0], a[1] - b[1]
        la = math.hypot(ux, uy)
        ux, uy = ux / la, uy / la
        vx, vy = c[0] - b[0], c[1] - b[1]
        lb = math.hypot(vx, vy)
        vx, vy = vx / lb, vy / lb
        th = math.acos(max(-1.0, min(1.0, ux * vx + uy * vy)))
        tl = r / math.tan(th / 2)
        if tl > la / 2 + 1e-6 and tl > la * 0.999 or tl > lb / 2 + 1e-6 and tl > lb * 0.999:
            raise ValueError(f"vertex {i}: radius {r} does not fit (tangent {tl:.2f}, sides {la:.2f}/{lb:.2f})")
        t1 = (b[0] + ux * tl, b[1] + uy * tl)
        t2 = (b[0] + vx * tl, b[1] + vy * tl)
        bx, by = ux + vx, uy + vy
        lbis = math.hypot(bx, by)
        bx, by = bx / lbis, by / lbis
        d = r / math.sin(th / 2)
        cx, cy = b[0] + bx * d, b[1] + by * d
        corners.append((t1, t2, (cx - bx * r, cy - by * r)))
    segs = []
    for i in range(n):
        j = (i + 1) % n
        s, e = corners[i][1], corners[j][0]
        # the two tangent points on side i -> j must not cross each other
        d = (p[j][0] - p[i][0], p[j][1] - p[i][1])
        if (e[0] - s[0]) * d[0] + (e[1] - s[1]) * d[1] < -1e-6:
            raise ValueError(f"fillets at vertices {i} and {j} overlap on their shared side")
        if math.hypot(e[0] - s[0], e[1] - s[1]) > 1e-6:
            segs.append(("line", s, e))
        if corners[j][2] is not None:
            segs.append(("arc", corners[j][0], corners[j][2], corners[j][1]))
    return segs


def face_from_segments(segs, plane=Plane.XZ):
    with BuildSketch(plane) as sk:
        with BuildLine():
            for s in segs:
                if s[0] == "line":
                    Line(s[1], s[2])
                else:
                    ThreePointArc(s[1], s[2], s[3])
        make_face()
    return sk.sketch


def _az(e):
    c = e.center()
    return math.degrees(math.atan2(c.Y, c.X)) % 360.0


def _ang_dist(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def _fillet_first(shape, edges, radii, label):
    last = None
    for r in radii:
        try:
            return fillet(edges, r), r
        except Exception as ex:  # OCC refuses: try the next smaller radius
            last = ex
    raise RuntimeError(f"{label}: no fillet radius in {radii} worked ({last})")


# --------------------------------------------------------------------------- threads
def male_thread(z0, length):
    """External thread ridge (to fuse onto a THREAD_MALE_ROOT_R core cylinder)."""
    t = Thread(apex_radius=P.THREAD_MALE_APEX_R, apex_width=P.THREAD_APEX_W,
               root_radius=P.THREAD_MALE_ROOT_R, root_width=P.THREAD_ROOT_W,
               pitch=P.THREAD_P, length=length, end_finishes=("fade", "fade"))
    return _one_solid(t).moved(Location((0, 0, z0)))


def _one_solid(thread):
    """bd_warehouse returns the thread as several touching solids (turns + fade ends); fuse
    them first, or their shared seam faces survive as internal faces in the final part."""
    ss = Compound(thread.wrapped).solids()
    out = ss[0].fuse(*ss[1:]).clean() if len(ss) > 1 else ss[0]
    if len(out.solids()) != 1:
        raise RuntimeError("thread did not merge into one solid")
    return out.solids()[0]


def female_thread(z0, length, clear_r=None, clear_a=None):
    """Internal thread ridge (to fuse into a bore of radius THREAD_FEM_ROOT_R)."""
    cr = P.THREAD_CLEAR_R if clear_r is None else clear_r
    ca = P.THREAD_CLEAR_A if clear_a is None else clear_a
    root_r = P.THREAD_MALE_APEX_R + cr
    apex_r = P.THREAD_MALE_ROOT_R + cr
    hw = lambda r: P.THREAD_ROOT_W / 2 - (r - P.THREAD_MALE_ROOT_R)
    root_w = 2 * (P.THREAD_P / 2 - hw(root_r) - ca)
    apex_w = 2 * (P.THREAD_P / 2 - hw(apex_r) - ca)
    t = Thread(apex_radius=apex_r, apex_width=apex_w, root_radius=root_r, root_width=root_w,
               pitch=P.THREAD_P, length=length, end_finishes=("fade", "fade"))
    return _one_solid(t).moved(Location((0, 0, z0)))


def revolve_rz(pts):
    """Solid of revolution from an (r, z) polygon (closed along the axis)."""
    with BuildSketch(Plane.XZ) as sk:
        with BuildLine():
            for a, b in zip(pts, pts[1:] + pts[:1]):
                Line(a, b)
        make_face()
    return revolve(sk.sketch, Axis.Z)


# --------------------------------------------------------------------------- pad
def make_pad():
    pad = Cylinder(P.PAD_D / 2, P.PAD_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    pad = pad.rotate(Axis.Z, P.SEAM_AZ)
    top = [e for e in pad.edges() if e.center().Z > P.PAD_H - 1e-3 and e.length > 100]
    pad = fillet(top, P.PAD_TOP_ROUND)
    bot = [e for e in pad.edges() if e.center().Z < 1e-3 and e.length > 100]
    pad = chamfer(bot, P.BED_CHAMFER)
    # threaded spigot: root cylinder + root fillet + top chamfer + male ridge
    spig = Cylinder(P.THREAD_MALE_ROOT_R, P.SPIGOT_LEN + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    spig = spig.moved(Location((0, 0, P.PAD_H - 1.0)))
    tope = [e for e in spig.edges() if e.center().Z > P.PAD_H + P.SPIGOT_LEN - 1e-3]
    spig = chamfer(tope, 1.0)
    pad = pad.fuse(spig).clean()
    root = [e for e in pad.edges() if abs(e.center().Z - P.PAD_H) < 1e-3
            and abs(math.hypot(e.center().X, e.center().Y)) < 1e-3 and e.length < 2 * math.pi * P.THREAD_MALE_ROOT_R + 1]
    try:
        pad = fillet(root, 1.0)
    except Exception:
        pass
    z_t = P.PAD_H + P.SPIGOT_LEN - P.MALE_THREAD_LEN - 0.3
    pad = pad.fuse(male_thread(z_t, P.MALE_THREAD_LEN)).clean()
    return pad


# --------------------------------------------------------------------------- fins / hook
def fin_blank():
    """Landing-leg fin in the XZ plane (x = radius), core-local z = 0 at the pad top."""
    x_in = P.R - 6.0
    foot_in = P.FIN_TIP_R - P.FIN_FOOT
    z_in = (foot_in - x_in) * math.tan(math.radians(P.FIN_UNDER_ANG))
    tip = (P.FIN_TIP_R - P.FIN_TIP_RAKE, P.FIN_TIP_H)
    (c1x, c1z), (c2x, c2z) = P.FIN_LE_CTRL
    with BuildSketch(Plane.XZ) as fs:
        with BuildLine():
            Line((x_in, z_in), (foot_in, 0))
            Line((foot_in, 0), (P.FIN_TIP_R, 0))
            Line((P.FIN_TIP_R, 0), tip)
            Bezier(tip, (c1x, c1z), (c2x, c2z), (x_in, P.FIN_LE_TOP + 10.0))
            Line((x_in, P.FIN_LE_TOP + 10.0), (x_in, z_in))
        make_face()
    fin = extrude(fs.sketch, amount=P.FIN_T / 2, both=True)
    eds = [e for e in fin.edges() if e.center().Z > 0.05 and e.center().X > x_in + 0.5
           and abs(abs(e.center().Y) - P.FIN_T / 2) < 1e-3]
    fin, _ = _fillet_first(fin, eds, (P.FIN_EDGE_R, 3.0, 2.5), "fin edge")
    return fin


def _bend():
    """Slope, bend start (xb, zb), bend radius and bend centre (cx, cz) of the arm, global."""
    s = math.radians(P.HOOK_SLOPE)
    xb, rb = P.HOOK_BEND_X, P.HOOK_BEND_R
    zb = P.PAD_H + P.hook_path_z(xb)
    return s, xb, zb, rb, xb - rb * math.sin(s), zb + rb * math.cos(s)


def spine_outline():
    """Side outline (x, z global) of fin 0 + the rib that carries the arm, plus key points.

    landing-leg fin (same as the others) -> leading edge sweeps in to a waist 3.5 mm off the
    body -> turns into a 47 deg line -> tangent onto a circle around the arm's bend -> ends
    in a rounded cap on the bend; the top edge runs back hidden inside the arm and body."""
    z0 = P.PAD_H
    x_in = P.R - 6.0
    foot_in = P.FIN_TIP_R - P.FIN_FOOT
    z_un = z0 + (foot_in - x_in) * math.tan(math.radians(P.FIN_UNDER_ANG))
    tip = (P.FIN_TIP_R - P.FIN_TIP_RAKE, z0 + P.FIN_TIP_H)
    s, xb, zb, rb, cx, cz = _bend()
    a = math.radians(P.SPINE_ANG)
    ro, ri = rb + P.SPINE_DEPTH, rb + P.SPINE_INNER
    u = lambda t, r: (cx + r * math.cos(t), cz + r * math.sin(t))
    th_t = a - math.pi / 2                                   # tangent point of the 47 deg line
    pt = u(th_t, ro)
    w, rbl = P.SPINE_WAIST, P.SPINE_BLEND
    fx = P.R + w + rbl * (1 - math.sin(a))                   # end of the waist blend
    fz_line = pt[1] + (fx - pt[0]) * math.tan(a)
    zw = fz_line - rbl * math.cos(a)                         # waist height
    bc = (P.R + w + rbl, zw)                                 # blend centre
    pm = math.radians(180.0) - (math.pi / 2 - a) / 2
    bmid = (bc[0] + rbl * math.cos(pm), bc[1] + rbl * math.sin(pm))
    th_e = math.radians(P.SPINE_FADE_ANG)
    th_s = s - math.pi / 2                                    # where the bend starts
    rf = P.SPINE_FADE_R
    eo, ei = u(th_e, rf), u(th_e, ri)
    # taper: a cubic from the tangent point (radius ro) to (th_e, rf), tangent to the circle
    # at its start, so the rib sinks smoothly into the keel (and only gets steeper)
    k = (th_e - th_t) * (ro + rf) / 2 / 3
    tt = (-math.sin(th_t), math.cos(th_t))
    te = (-math.sin(th_e), math.cos(th_e))
    c1 = (pt[0] + k * tt[0], pt[1] + k * tt[1])
    c2 = (eo[0] - k * te[0], eo[1] - k * te[1])
    rm, rc = (rf + ri) / 2, (rf - ri) / 2
    cap_mid = (cx + rm * math.cos(th_e) - rc * math.sin(th_e), cz + rm * math.sin(th_e) + rc * math.cos(th_e))
    si = u(th_s, ri)
    t_in = (x_in - si[0]) / math.cos(s)
    ii = (x_in, si[1] + t_in * math.sin(s))
    (c1x, c1z), _ = P.FIN_LE_CTRL
    segs = [
        ("line", (x_in, z_un), (foot_in, z0)),
        ("line", (foot_in, z0), (P.FIN_TIP_R, z0)),
        ("line", (P.FIN_TIP_R, z0), tip),
        ("bezier", tip, (c1x, z0 + c1z), (P.R + w, zw - P.SPINE_LE_PULL), (P.R + w, zw)),
        ("arc", (P.R + w, zw), bmid, (fx, fz_line)),
        ("line", (fx, fz_line), pt),
        ("bezier", pt, c1, c2, eo),
        ("arc", eo, cap_mid, ei),
        ("arc", ei, u((th_e + th_s) / 2, ri), si),
        ("line", si, ii),
        ("line", ii, (x_in, z_un)),
    ]
    return segs, dict(waist_z=zw, tangent=pt, line_start=(fx, fz_line), x_in=x_in)


def spine_blank():
    segs, info = spine_outline()
    with BuildSketch(Plane.XZ) as fs:
        with BuildLine():
            for sg in segs:
                if sg[0] == "line":
                    Line(sg[1], sg[2])
                elif sg[0] == "bezier":
                    Bezier(*sg[1:])
                else:
                    ThreePointArc(sg[1], sg[2], sg[3])
        make_face()
    rib = extrude(fs.sketch, amount=P.FIN_T / 2, both=True)
    eds = [e for e in rib.edges() if e.center().Z > P.PAD_H + 0.05 and e.center().X > info["x_in"] + 0.5
           and abs(abs(e.center().Y) - P.FIN_T / 2) < 1e-3]
    rib, _ = _fillet_first(rib, eds, (P.FIN_EDGE_R, 3.0, 2.5), "spine edge")
    return rib, info


def hook_path(x_start=4.0):
    """Centre line of the arm (global frame): straight run, bend, short straight lip."""
    s, xb, zb, rb, cx, cz = _bend()
    z0 = P.PAD_H + P.hook_path_z(x_start)
    pe = (cx + rb, 0, cz)
    am = (-math.pi / 2 + s + 0.0) + (math.pi / 2 - s) / 2
    pm = (cx + rb * math.cos(am), 0, cz + rb * math.sin(am))
    with BuildLine() as pl:
        Line((x_start, 0, z0), (xb, 0, zb))
        ThreePointArc((xb, 0, zb), pm, pe)
        Line(pe, (pe[0], 0, pe[2] + P.HOOK_LIP_LEN))
    return pl.wire(), (x_start, z0, s)


def hook_blank():
    path, (x0, z0, s) = hook_path()
    t = Vector(math.cos(s), 0, math.sin(s))
    plane = Plane(origin=(x0, 0, z0), x_dir=(0, 1, 0), z_dir=t)
    pts, radii = P.hook_section()
    sec = face_from_segments(rounded_polygon(pts, radii), plane=plane).faces()[0]
    arm = sweep(sec, path=path, transition=Transition.ROUND)
    if not arm.is_valid or arm.volume < 1000:
        raise RuntimeError("hook sweep failed")
    top = max(arm.faces(), key=lambda f: f.center().Z)
    arm, _ = _fillet_first(arm, top.edges(), (P.HOOK_LIP_FILLET, 5.0, 4.0), "hook lip")
    return arm.rotate(Axis.Z, P.HOOK_AZ)


def _junction_edges(shape, az, z_lo, z_hi, spread=35.0):
    out = []
    for e in shape.edges():
        c = e.center()
        rr = math.hypot(c.X, c.Y)
        if abs(rr - P.R) < 2.5 and z_lo < c.Z < z_hi and e.length < P.CORE_H - 2 and _ang_dist(_az(e), az) < spread:
            out.append(e)
    return out


# --------------------------------------------------------------------------- text
def text_cutter(az):
    """Letters standing proud of a plane tangent to the body, clipped to a 0.6 mm skin."""
    font = os.path.join(HERE, P.TEXT_FONT)

    def glyph(ch):
        with BuildSketch() as s:
            Text(ch, font_size=P.TEXT_SIZE, font_path=font, align=(Align.MIN, Align.NONE))
        return s.sketch

    cap = glyph("H").bounding_box().max.Y          # cap height: centre the word on it
    glyphs = [glyph(ch) for ch in P.TEXT]
    widths = [g.bounding_box().size.X for g in glyphs]
    total = sum(widths) + P.TEXT_TRACK * (len(widths) - 1)
    a = math.radians(az)
    out_dir = Vector(math.cos(a), math.sin(a), 0)
    # The word runs down the body; letter tops point toward the hook (+X when az = 270),
    # so it reads top-to-bottom for someone facing the name.
    plane = Plane(origin=out_dir * (P.R + 1.0) + Vector(0, 0, P.PAD_H + P.TEXT_Z_CENTER),
                  x_dir=Vector(0, 0, -1), z_dir=out_dir)
    faces = []
    u = -total / 2
    for g, w in zip(glyphs, widths):
        g2 = g.moved(Location((u - g.bounding_box().min.X, -cap / 2, 0)))
        faces += [f.moved(plane.location) for f in g2.faces()]
        u += w + P.TEXT_TRACK
    solids = [extrude(f, amount=-(2.0 + P.TEXT_DEPTH)) for f in faces]
    letters = solids[0].fuse(*solids[1:]) if len(solids) > 1 else solids[0]
    skin = (Cylinder(P.R + 1.5, P.CORE_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
            - Cylinder(P.R - P.TEXT_DEPTH, P.CORE_H, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    skin = skin.moved(Location((0, 0, P.PAD_H)))
    return letters.intersect(skin)


# --------------------------------------------------------------------------- core
def make_core(with_text=True, log=print):
    z0 = P.PAD_H
    shoulder = P.THROAT_Z + (P.R - P.THROAT_R)                    # 45 deg shoulder above the throat
    mid_z = P.THROAT_Z * 0.5
    mid_r = P.THROAT_R + (P.BELL_R - P.THROAT_R) * 0.30           # concave bell flare
    c = P.BED_CHAMFER
    segs = [("line", (0, z0), (P.BELL_R - c, z0)),
            ("line", (P.BELL_R - c, z0), (P.BELL_R, z0 + c)),
            ("arc", (P.BELL_R, z0 + c), (mid_r, z0 + mid_z), (P.THROAT_R, z0 + P.THROAT_Z)),
            ("line", (P.THROAT_R, z0 + P.THROAT_Z), (P.R, z0 + shoulder)),
            ("line", (P.R, z0 + shoulder), (P.R, z0 + P.CORE_H)),
            ("line", (P.R, z0 + P.CORE_H), (0, z0 + P.CORE_H)),
            ("line", (0, z0 + P.CORE_H), (0, z0))]
    core = revolve(face_from_segments(segs), Axis.Z).rotate(Axis.Z, P.SEAM_AZ)
    for az in P.FIN_AZ:
        if P.SPINE and _ang_dist(az, P.HOOK_AZ) < 1e-6:
            continue                                   # this fin is part of the spine
        fin = fin_blank().moved(Location((0, 0, z0))).rotate(Axis.Z, az)
        core = core.fuse(fin).clean()
        je = _junction_edges(core, az, z0 + 20.0, z0 + P.FIN_LE_TOP + 15, spread=25.0)
        core, r = _fillet_first(core, je, (P.FIN_ROOT_FILLET, 4.0, 3.0), f"fin {az:.0f} root")
        log(f"  fin at {az:5.1f} deg: root fillet R{r}")
    arm = hook_blank()
    if P.SPINE:
        rib, _ = spine_blank()
        arm = rib.rotate(Axis.Z, P.HOOK_AZ).fuse(arm).clean()
    core = core.fuse(arm).clean()
    je = _junction_edges(core, P.HOOK_AZ, z0 + 20.0, z0 + P.CORE_H - 2, spread=60.0)
    core, r = _fillet_first(core, je, (P.FIN_ROOT_FILLET, 4.0, 3.0), "spine / hook root")
    log(f"  spine + hook: root fillet R{r}, {len(je)} junction edges")
    for gz in P.GROOVES:
        ring = (Cylinder(P.R + 1, P.GROOVE_W, align=(Align.CENTER, Align.CENTER, Align.CENTER))
                - Cylinder(P.R - P.GROOVE_DEPTH, P.GROOVE_W, align=(Align.CENTER, Align.CENTER, Align.CENTER)))
        if P.SPINE:                                    # the groove stops either side of the rib
            gap = Box(P.R + 5, 2 * P.GROOVE_SKIP, P.GROOVE_W + 2, align=(Align.MIN, Align.CENTER, Align.CENTER))
            ring = ring - gap.rotate(Axis.Z, P.HOOK_AZ)
        core = core - ring.moved(Location((0, 0, z0 + gz)))

    # bottom socket (receives the pad spigot): mouth chamfer, bore, 45 deg roof
    fr = P.THREAD_FEM_ROOT_R
    mc = P.MOUTH_CHAMFER
    sock = revolve_rz([(0, z0 - 1), (fr + mc + 1, z0 - 1), (fr, z0 + mc), (fr, z0 + P.SOCKET_DEPTH),
                       (0, z0 + P.SOCKET_DEPTH + fr)])
    core = core - sock
    core = core.fuse(female_thread(z0 + 0.2, P.SOCKET_DEPTH - 0.6)).clean()

    # top socket (receives the nose spigot): flat land, 45 deg seat, bore, flat floor
    zt = z0 + P.CORE_H
    land_r = P.R - P.NOSE_LAND
    z_seat = zt - (land_r - fr)
    floor = z_seat - P.SOCKET_DEPTH - 1.0
    top = revolve_rz([(0, zt + 1), (land_r + 0.0, zt + 1), (land_r, zt), (fr, z_seat), (fr, floor), (0, floor)])
    core = core - top
    zf = z_seat - (fr - P.THREAD_MALE_ROOT_R) - 0.6        # female ridges start below the nose's seat cone
    core = core.fuse(female_thread(floor + 0.4, zf - floor - 0.4)).clean()

    if with_text:
        for az in P.TEXT_SIDES:
            core = core - text_cutter(az)
        log(f"  engraved '{P.TEXT}' ({len(P.TEXT_SIDES)} side)")
    return core


# --------------------------------------------------------------------------- nose
def nose_profile_segments(z0):
    """Closed (r, z) outline of the nose: spigot, seat cone, overhang ring, ogive, blunt tip."""
    rho = P.ogive_rho()
    L, Rb, rn = P.NOSE_L, P.R, P.NOSE_TIP_R
    cx, cz = Rb - rho, z0                       # ogive arc centre
    zc = math.sqrt((rho - rn) ** 2 - (rho - Rb) ** 2) + z0   # tip sphere centre (on axis)
    k = rho / (rho - rn)
    tx, tz = cx + k * (0 - cx), cz + k * (zc - cz)            # tangent point ogive / sphere
    # a mid point on the ogive arc
    a0 = math.atan2(z0 - cz, Rb - cx)                         # angle of base point (= 0)
    a1 = math.atan2(tz - cz, tx - cx)
    am = (a0 + a1) / 2
    mx, mz = cx + rho * math.cos(am), cz + rho * math.sin(am)
    # a mid point on the tip sphere
    b0 = math.atan2(tz - zc, tx)
    bm = (b0 + math.pi / 2) / 2
    sx, sz = rn * math.cos(bm), zc + rn * math.sin(bm)

    land_r = P.R - P.NOSE_LAND
    seat_r = land_r - P.SEAT_CLEAR * math.sqrt(2)              # nose seat cone radius at the seam
    root = P.THREAD_MALE_ROOT_R
    z_cone_bot = z0 - (seat_r - root)
    spig_bot = z_cone_bot - 0.3 - P.MALE_THREAD_LEN - 0.9
    ch = 0.6
    segs = [
        ("line", (0, spig_bot), (root - ch, spig_bot)),
        ("line", (root - ch, spig_bot), (root, spig_bot + ch)),
        ("line", (root, spig_bot + ch), (root, z_cone_bot)),
        ("line", (root, z_cone_bot), (seat_r, z0)),
        ("line", (seat_r, z0), (Rb, z0)),
        ("arc", (Rb, z0), (mx, mz), (tx, tz)),
        ("arc", (tx, tz), (sx, sz), (0, zc + rn)),
        ("line", (0, zc + rn), (0, spig_bot)),
    ]
    return segs, dict(spig_bot=spig_bot, z_cone_bot=z_cone_bot, seat_r=seat_r, tip=zc + rn)


def make_nose():
    z0 = P.PAD_H + P.CORE_H
    segs, info = nose_profile_segments(z0)
    face = face_from_segments(segs)
    nose = revolve(face, Axis.Z)
    z_t = info["z_cone_bot"] - 0.3 - P.MALE_THREAD_LEN
    nose = nose.fuse(male_thread(z_t, P.MALE_THREAD_LEN)).clean()
    return nose, info


# --------------------------------------------------------------------------- test coupon
def make_coupon():
    """Thread fit test: one male plug and three female rings (tight / standard / loose).
    Each ring carries 1, 2 or 3 notches on its rim so they can be told apart."""
    parts = {}
    plug = Cylinder(20.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    plug = chamfer([e for e in plug.edges() if e.center().Z < 1e-3], P.BED_CHAMFER)
    stem = Cylinder(P.THREAD_MALE_ROOT_R, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0, 0, 2.0)))
    stem = chamfer([e for e in stem.edges() if e.center().Z > 11.9], 1.0)
    plug = plug.fuse(stem).fuse(male_thread(3.0, 8.4)).clean()
    parts["plug"] = plug
    for n, (name, cr) in enumerate((("tight", P.THREAD_CLEAR_R - 0.10), ("standard", P.THREAD_CLEAR_R),
                                    ("loose", P.THREAD_CLEAR_R + 0.10)), start=1):
        fr = P.THREAD_MALE_APEX_R + cr
        ring = Cylinder(21.0, 9.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        ring = chamfer([e for e in ring.edges() if e.center().Z < 1e-3], P.BED_CHAMFER)
        ring = ring - revolve_rz([(0, -1), (fr + 1.0 + 1, -1), (fr, 1.0), (fr, 8.0), (fr + 1.0, 9.0), (fr + 2, 10), (0, 10)])
        ring = ring.fuse(female_thread(0.2, 8.6, clear_r=cr)).clean()
        for k in range(n):
            notch = Box(3.0, 2.4, 2.0).moved(Location((21.0, 0, 9.0)))
            ring = ring - notch.rotate(Axis.Z, 90 + k * 20)
        parts[f"ring_{n}_{name}"] = (ring, cr)
    return parts
