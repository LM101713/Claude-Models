#!/usr/bin/env python3
"""Odd Layer PC-01 post clock: parametric geometry (build123d).

Every part is modelled in its print orientation, sitting on z = 0.
  python3 post_clock.py                                   default 19th Hole edition
  python3 post_clock.py --name "SMITH FAMILY" --est "EST. 1998" --dial "SMITH"
"""
import argparse, json, math, os
from concurrent.futures import ProcessPoolExecutor
from build123d import *
from fontTools.ttLib import TTFont
from shapely.geometry import Polygon as Polygon_

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"

# ---------------------------------------------------------------- parameters
# Clearances (per side, mm). UNVERIFIED until a test print proves them.
C_SLIP = 0.20       # glued tenons, rings on spigot
C_COVER = 0.25      # back cover in shell
C_DIAL = 0.30       # dial in fascia recess
SNAP = 0.40         # back cover bump height

FASCIA_T = 5.0      # green plate
RELIEF = 1.2        # gold on top of the fascia
LIP_T = 1.2         # ledge the dial rests on
R_OPEN, R_DIAL_REC = 56.0, 60.5
RING_IN, RING_OUT, RING_H, RING_SINK = 58.0, 65.0, 3.4, 0.6
DIAL_T, DIAL_INK = 3.0, 0.6
SHAFT_HOLE = 10.0   # threaded bushing of a standard quartz movement
SHELL_IN = 2.0      # shell outline inside the fascia outline
SHELL_T, SHELL_D = 2.4, 40.0
GROOVE = 1.2        # shell edge sinks this far into the fascia back
COVER_T = 2.2
TAB_T, TAB_H, TAB_B = 1.4, 12.0, 9.5   # snap tab thickness, height, bump height
TEN_X, TEN_Z, TEN_H = 16.0, 24.0, 12.0
POST_D, POST_L, SPIG_D, POST_TEN = 32.0, 150.0, 20.0, 14.0
FLUTES = 20
BASE_R = 65.0
BASE_H = 38.0
PLUG_R, PLUG_T = 42.5, 2.4
R1_H, BAND_H, R2_H, R3_H = 5.0, 7.0, 5.0, 4.0   # rings: base, band, column foot, column top
CAP_H = 44.0
HOUR_BORES, MIN_BORES = (5.0, 5.2, 5.4), (3.2, 3.4, 3.6)


# ---------------------------------------------------------------- 2D helpers
def silhouette():
    """Fascia outline, dial centre at the origin. Arcs and lines only so it offsets cleanly."""
    right = [
        ("arc", (0, 121), (24 * math.sin(math.pi / 4), 97 + 24 * math.cos(math.pi / 4)), (24, 97)),
        ("line", (24, 97), (24, 92)), ("line", (24, 92), (28.5, 92)),
        ("arc", (28.5, 92), (34.5, 80.5), (46, 74.5)),
        ("arc", (46, 74.5), (56.5, 72.8), (66, 68)),
        ("line", (66, 68), (66, 64)),
        ("arc", (66, 64), (61.8, 60.5), (60, 55)),
        ("line", (60, 55), (60, math.sqrt(70**2 - 60**2))),
        ("arc", (60, math.sqrt(70**2 - 60**2)), (70, 0), (48, -math.sqrt(70**2 - 48**2))),
        ("line", (48, -math.sqrt(70**2 - 48**2)), (41, -61)),
        ("line", (41, -61), (41, -68)),
        ("arc", (41, -68), (33, -71.5), (28, -80)),
        ("line", (28, -80), (0, -80)),
    ]
    edges = []
    for s in (1, -1):
        for k, *p in right:
            p = [(s * x, y) for x, y in p]
            edges.append(Line(*p) if k == "line" else ThreePointArc(*p))
    return make_face(Wire(edges)).face()


_poly = None


def inset(face, d):
    """Fascia outline moved inward by d. Done on a dense polygon because the CAD kernel's own
    2D offset fails on the short arcs; the polygon stays within 0.005 mm of the true curve."""
    global _poly
    if not d:
        return face
    if _poly is None:
        pts = []
        for e in face.outer_wire().order_edges():
            n = 1 if e.geom_type == GeomType.LINE else max(4, int(e.length / 0.25))
            pts += [(p.X, p.Y) for p in (e @ (i / n) for i in range(n))]
        _poly = Polygon_(pts)
        assert _poly.is_valid
    q = _poly.buffer(-d, join_style="mitre", mitre_limit=3).simplify(0.005)
    assert q.geom_type == "Polygon", q.geom_type
    return make_face(Polyline(*list(q.exterior.coords)[:-1], close=True))


_tt = TTFont(FONT); _cmap = _tt.getBestCmap(); _hmtx = _tt["hmtx"]; _upm = _tt["head"].unitsPerEm
CAP = _tt["OS/2"].sCapHeight / _upm


def adv(ch):
    return _hmtx[_cmap[ord(ch)]][0] / _upm


def glyph(ch, cap):
    """One letter, baseline at y=0, centred on its advance width (placed from the font's own metrics)."""
    fs = cap / CAP
    g = _tt["glyf"][_cmap[ord(ch)]]
    t = Text(ch, font_size=fs, font_path=FONT)
    t = scale(t, (g.yMax - g.yMin) / _upm * fs / t.bounding_box().size.Y)
    bb = t.bounding_box()
    return Pos(g.xMin / _upm * fs - adv(ch) * fs / 2 - bb.min.X, g.yMin / _upm * fs - bb.min.Y) * t


def text_line(s, cap, y, track=0.0, max_w=None):
    fs = cap / CAP
    w = sum(adv(c) * fs for c in s) + track * (len(s) - 1)
    if max_w and w > max_w:
        cap *= max_w / w; track *= max_w / w; fs = cap / CAP; w = max_w
    x, out = -w / 2, []
    for c in s:
        a = adv(c) * fs
        if c != " ":
            out += (Pos(x + a / 2, y) * glyph(c, cap)).faces()
        x += a + track
    return out


def text_arc(s, cap, r, top=True, track=0.4, max_deg=74):
    """Letters around the dial. r is the baseline radius. Shrinks to fit max_deg."""
    fs = cap / CAP
    w = sum(adv(c) * fs for c in s) + track * (len(s) - 1)
    k = min(1.0, math.radians(max_deg) * r / w)
    cap, track, fs, w = cap * k, track * k, fs * k, w * k
    a, out = -w / 2, []
    for c in s:
        ad = adv(c) * fs
        th = math.degrees((a + ad / 2) / r)
        if c != " ":
            g = glyph(c, cap)
            out += ((Rot(0, 0, -th) * Pos(0, r) * g) if top else (Rot(0, 0, th) * Pos(0, -r) * g)).faces()
        a += ad + track
    return out, cap


def capsule(p, q, w):
    v = (q[0] - p[0], q[1] - p[1]); L = math.hypot(*v)
    f = SlotCenterToCenter(L, w)
    return Pos((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) * Rot(0, 0, math.degrees(math.atan2(v[1], v[0]))) * f


def scroll(w=1.5):
    """S-scroll bracket about 16 mm tall, 6 mm wide, centred on the origin."""
    out = None
    for s in (1, -1):
        pts = []
        for i in range(29):
            t = i / 28; a = math.radians(-90 + 430 * t); r = 3.0 * (1 - 0.80 * t)
            pts.append((s * (r * math.cos(a)), s * (5.0 + r * math.sin(a))))
        for a, b in zip(pts, pts[1:]):
            c = capsule(a, b, w); out = c if out is None else out + c
    for x0, x1 in ((-1.5, -1.5), (1.5, 1.5)):
        out = out + capsule((x0, -2.4), (x1, 2.4), w * 0.8)
    out = out + capsule((-1.8, 0), (1.8, 0), w * 0.9)
    return out


def flame():
    """Leaf finial standing on the pediment, 15 mm tall, leaning out (+x)."""
    return make_face(Wire([ThreePointArc((0, 0), (5.0, 4.6), (2.6, 9.6)), ThreePointArc((2.6, 9.6), (2.3, 12.4), (4.6, 15)),
                           ThreePointArc((4.6, 15), (-2.8, 12.0), (-3.4, 6.4)), ThreePointArc((-3.4, 6.4), (-2.6, 2.4), (0, 0))])).face()


FLAME_AT = (33.0, 78.5)


def fascia_outline():
    """The head silhouette plus a green backing behind each leaf finial (fascia only, not the shell)."""
    S = silhouette()
    f = offset(flame(), 1.0, kind=Kind.ARC)
    for s in (1, -1):
        g = f if s > 0 else mirror(f, Plane.YZ)
        S = S + Pos(s * FLAME_AT[0], FLAME_AT[1]) * g
    return S


def golf_flag(s=1.0):
    """Original medallion: pin, flag, ball and a rolling green."""
    hill = make_face(Wire([ThreePointArc((-11.4, -6.2), (-3, -3.4), (4, -6.0)), ThreePointArc((4, -6.0), (8, -7.0), (11.0, -6.4)),
                           ThreePointArc((11.0, -6.4), (0, -12.7), (-11.4, -6.2))]))
    pole = Pos(-2, 2.2) * Rectangle(1.3, 16.5)
    flag = make_face(Polyline((-2.2, 10.4), (7.6, 7.0), (-2.2, 3.6), close=True))
    ball = Pos(4.8, -3.6) * Circle(1.7)
    return scale(hill + pole + flag + ball, s)


def crossed_clubs():
    """Original 12 o'clock emblem: two crossed clubs and a ball, about 17 mm tall."""
    out = None
    for s in (1, -1):
        shaft = capsule((-s * 5.0, 8.5), (s * 5.0, -5.5), 1.1)
        grip = capsule((-s * 5.0, 8.5), (-s * 2.9, 5.56), 1.9)
        head = make_face(Polyline((s * 4.4, -4.6), (s * 5.8, -5.6), (s * 9.6, -5.0), (s * 9.4, -8.2), (s * 5.0, -7.6), close=True))
        g = shaft + grip + head
        out = g if out is None else out + g
    return scale(out + Pos(0, -6.9) * Circle(1.9), 1.12)


def up(faces, z0, h):
    faces = faces.faces() if hasattr(faces, "faces") else faces
    return [extrude(Pos(0, 0, z0) * f, h, dir=(0, 0, 1)) for f in faces]


def fuse(solids):
    solids = [s for x in solids for s in x.solids()]
    return solids[0].fuse(*solids[1:]) if len(solids) > 1 else solids[0]


def cyl(r, z0, h):
    return Pos(0, 0, z0) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def ringface(ro, ri):
    return Circle(ro) - Circle(ri)


# ---------------------------------------------------------------- parts
def fascia(name, est):
    S = silhouette()
    # edges broken in 0.2 mm steps, one per layer: same printed result as a chamfer
    g = extrude(inset(S, 0.4), FASCIA_T) + Pos(0, 0, 0.2) * extrude(inset(S, 0.2), FASCIA_T - 0.4) \
        + Pos(0, 0, 0.4) * extrude(S, FASCIA_T - 0.8) + extrude(fascia_outline(), FASCIA_T)
    g -= cyl(R_OPEN, -1, 20)
    g -= cyl(R_DIAL_REC, LIP_T, 20)
    g -= cyl(RING_OUT + C_SLIP, FASCIA_T - RING_SINK, 5)
    # shadow line round the bezel
    g -= extrude(Pos(0, 0, FASCIA_T - 0.8) * ringface(68.0, 66.8), 5)
    # groove for the shell edge
    slot = inset(S, SHELL_IN - C_SLIP) - inset(S, SHELL_IN + SHELL_T + C_SLIP)
    g -= extrude(slot, GROOVE)
    # gold relief
    gold = []
    band = inset(S, 1.0) - inset(S, 3.6)
    keep = Pos(0, 100) * Rectangle(200, 66.0)           # y > 67: the pediment
    gold += up(band & keep, FASCIA_T, RELIEF)
    for s in (1, -1):
        f = flame() if s > 0 else mirror(flame(), Plane.YZ)
        gold += up(Pos(s * FLAME_AT[0], FLAME_AT[1]) * f, FASCIA_T, RELIEF)
        sc = scroll()
        sc = sc if s > 0 else mirror(sc, Plane.YZ)
        gold += up(Pos(s * 54.6, 51.5) * sc, FASCIA_T, RELIEF)
        gold += up(Pos(s * 34.2, -65.6) * Rot(0, 0, -s * 62) * scale(sc, 0.78), FASCIA_T, RELIEF)
    gold += up(Pos(0, 98) * ringface(17.0, 15.2), FASCIA_T, RELIEF)
    gold += up(Pos(0, 98) * golf_flag(1.08), FASCIA_T, RELIEF)
    t, cap = text_arc(name.upper(), 8.6, 69.9, True, 0.5, 80)
    gold += up(t, FASCIA_T, RELIEF)
    t2, cap2 = text_arc(est.upper(), 5.8, 75.9, False, 0.5, 34)
    gold += up(t2, FASCIA_T, RELIEF)
    return g, fuse(gold), dict(name_cap=cap, est_cap=cap2)


NUM = ["", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


def numeral(txt, H=12.0, thick=1.9, thin=0.85, serif=0.8):
    """Condensed clock-face Roman numeral, joined serifs, centred on the origin."""
    W = {"I": 3.7, "V": 7.4, "X": 7.4}
    w = sum(W[c] for c in txt); x = -w / 2
    out = Pos(0, H / 2 - serif / 2) * Rectangle(w, serif) + Pos(0, -H / 2 + serif / 2) * Rectangle(w - (2.6 if txt[0] == "V" else 0), serif) \
        if "V" not in txt else None
    parts = [] if out is None else [out]
    h = H / 2
    def bar(x0, x1, t):         # slanted stroke with flat ends, x0 at the bottom, x1 at the top
        return make_face(Polyline((x0 - t / 2, -h), (x0 + t / 2, -h), (x1 + t / 2, h), (x1 - t / 2, h), close=True))
    for c in txt:
        m = x + W[c] / 2
        if c == "I":
            parts.append(Pos(m, 0) * Rectangle(thick, H))
            if out is None:
                parts += [Pos(m, k * (h - serif / 2)) * Rectangle(W[c], serif) for k in (1, -1)]
        elif c == "V":
            parts += [bar(m + 0.2, m - 2.2, thick * 1.05), bar(m + 0.2, m + 2.5, thin), Pos(m, h - serif / 2) * Rectangle(W[c], serif)]
        else:
            parts += [bar(m + 2.2, m - 2.2, thick * 1.05), bar(m - 2.2, m + 2.2, thin)]
        x += W[c]
    f = parts[0]
    for p in parts[1:]:
        f = f + p
    return f


def dial(word):
    d = cyl(R_DIAL_REC - C_DIAL, 0, DIAL_T)
    d = chamfer(d.edges().group_by(Axis.Z)[0], 0.4)
    ink = []
    for i in range(1, 12):
        th = -30 * i
        ink += up((Rot(0, 0, th) * Pos(0, 45.6) * numeral(NUM[i])).faces(), DIAL_T, DIAL_INK)
    for a, b in ((56.9, 56.2), (54.0, 53.3)):
        ink += up(ringface(a, b), DIAL_T, DIAL_INK)
    for i in range(60):
        ink += up((Rot(0, 0, 6 * i) * Pos(0, 55.1) * Rectangle(4.0 if i % 5 == 0 else 2.2, 2.5)).faces(), DIAL_T, DIAL_INK)
    ink += up(Pos(0, 41.8) * crossed_clubs(), DIAL_T, DIAL_INK)
    ink += up(text_line(word.upper(), 6.4, 21.0, 0.7, 50), DIAL_T, DIAL_INK)
    ink = fuse(ink)
    hole = cyl(SHAFT_HOLE / 2, -1, 10)
    return d - hole, ink - hole


def bezel():
    ro, ri, h = RING_OUT, RING_IN, RING_H
    p = make_face(Wire([Line((ri + 0.3, 0), (ro - 0.3, 0)), Line((ro - 0.3, 0), (ro, 0.3)), Line((ro, 0.3), (ro, 1.2)),
                        ThreePointArc((ro, 1.2), ((ro + ri) / 2 + 2.3, h - 0.45), ((ro + ri) / 2, h)),
                        ThreePointArc(((ro + ri) / 2, h), ((ro + ri) / 2 - 2.3, h - 0.45), (ri, 1.2)), Line((ri, 1.2), (ri, 0.3)), Line((ri, 0.3), (ri + 0.3, 0))]))
    return revolve(Plane.XZ * p, Axis.Z)


def tab_boxes():
    """(x, y, wx, wy, nx, ny) of the cover's snap tabs, on straight inner walls."""
    xi = 60 - SHELL_IN - SHELL_T; yi = -(80 - SHELL_IN - SHELL_T)
    return [(xi, 46.0, 0, 12.0, 1, 0), (-xi, 46.0, 0, 12.0, -1, 0), (18.0, yi, 8.0, 0, 0, -1), (-18.0, yi, 8.0, 0, 0, -1)]


def shell():
    """Printed front edge down, back opening up."""
    S = silhouette()
    out, inn = inset(S, SHELL_IN), inset(S, SHELL_IN + SHELL_T)
    s = extrude(out, SHELL_D) - extrude(inn, SHELL_D)
    # step the back cover drops into
    s -= extrude(Pos(0, 0, SHELL_D - COVER_T) * inset(S, SHELL_IN + SHELL_T / 2), COVER_T)
    # thick floor block round the tenon
    yb = -(80 - SHELL_IN)
    D = 10.0                                            # block depth into the head; its front ramps up at 45 degrees
    prof = make_face(Polyline((0, 0), (SHELL_T, 0), (SHELL_T, GROOVE + 0.4), (SHELL_T + D, GROOVE + 0.4 + D), (SHELL_T + D, 35), (0, 35), close=True))
    s += extrude(Plane(origin=(-(TEN_X + 8) / 2, yb, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * prof, TEN_X + 8)
    s -= Pos(0, yb + 6, SHELL_D / 2) * Box(TEN_X + 2 * C_SLIP, 13.4, TEN_Z + 2 * C_SLIP)
    # snap pockets
    for x, y, wx, wy, nx, ny in tab_boxes():
        z = SHELL_D - COVER_T - TAB_B
        d = SNAP + 0.35
        s -= Pos(x, y, z) * Box(wx + 1.2 if wx else 2 * d, wy + 1.2 if wy else 2 * d, 2.2)
    return s


def cover():
    """Printed outside face down, tabs up."""
    S = silhouette()
    c = extrude(inset(S, SHELL_IN + SHELL_T / 2 + C_COVER), COVER_T)
    # fingernail notch at the top
    c -= Pos(0, 121 - SHELL_IN - SHELL_T / 2, 0) * Box(14, 3.4, 2 * 1.2)
    for x, y, wx, wy, nx, ny in tab_boxes():
        g, t, h = C_COVER, TAB_T, TAB_H
        cx, cy = x - nx * (g + t / 2), y - ny * (g + t / 2)
        c += Pos(cx, cy, COVER_T) * Box(wx or t, wy or t, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # triangular bump, 45 degrees, no support
        b = SNAP + g
        tri = make_face(Polyline((0, -b), (b, 0), (0, b), close=True))
        L = wx or wy
        pl = Plane(origin=(x - nx * g - (0 if nx else L / 2), y - ny * g - (0 if ny else L / 2), COVER_T + TAB_B),
                   x_dir=(nx, ny, 0), z_dir=(0, 1, 0) if nx else (1, 0, 0))
        prism = extrude(pl * tri, L)
        c += prism
    # mirror so it goes in from behind
    return mirror(c, Plane.YZ)


def capital():
    """Neck block between head and column, printed upright."""
    c = loft([Circle(18), Pos(0, 0, 18) * RectangleRounded(56, 46, 1.5)])
    c += Pos(0, 0, 18) * extrude(RectangleRounded(56, 46, 1.5), 4)
    c += Pos(0, 0, 22) * extrude(RectangleRounded(52, 42, 1.5), 4)
    prof = [(26, 46, 37.5), (28, 43.6, 35.2), (31, 42, 33.6), (35, 42, 33.6), (38.5, 44, 34.6), (41.5, 48, 35.6), (CAP_H, 50, 36)]
    for (z0, a0, b0), (z1, a1, b1) in zip(prof, prof[1:]):
        c += loft([Pos(0, 0, z0) * RectangleRounded(a0, b0, 1.2), Pos(0, 0, z1) * RectangleRounded(a1, b1, 1.2)], ruled=True)
    t = Pos(0, 0, CAP_H) * Box(TEN_X, TEN_Z, TEN_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    c += chamfer(t.edges().group_by(Axis.Z)[-1], 1.0)
    c -= socket(POST_TEN + 0.6)
    return c


def socket(depth):
    r = SPIG_D / 2 + C_SLIP
    return cyl(r, -1, depth + 1) + Pos(0, 0, depth) * Cone(r, 0.8, r - 0.8, align=(Align.CENTER, Align.CENTER, Align.MIN)) \
        + cyl(r + 0.6, -1, 1.0) + Cone(r + 0.6, r, 0.6, align=(Align.CENTER, Align.CENTER, Align.MIN))


BASE_SPIG = 18.0


def column():
    p = Circle(POST_D / 2)
    c = extrude(p, POST_L)
    r = 1.75
    for i in range(FLUTES):
        a = 2 * math.pi * i / FLUTES
        x, y = (POST_D / 2 + 0.35) * math.cos(a), (POST_D / 2 + 0.35) * math.sin(a)
        f = Pos(x, y, 5) * Cylinder(r, POST_L - 10, align=(Align.CENTER, Align.CENTER, Align.MIN))
        f += Pos(x, y, 5) * Sphere(r) + Pos(x, y, POST_L - 5) * Sphere(r)
        c -= f
    t = cyl(SPIG_D / 2, POST_L, R3_H + POST_TEN)
    c += chamfer(t.edges().group_by(Axis.Z)[-1], 1.0)
    return c - socket(BASE_SPIG + 0.6)


def torus_ring(ro, h, ri=SPIG_D / 2 + C_SLIP):
    c = 0.5
    p = make_face(Wire([Line((ri, 0), (ro - 1.2, 0)), ThreePointArc((ro - 1.2, 0), (ro, h / 2), (ro - 1.2, h)), Line((ro - 1.2, h), (ri, h)), Line((ri, h), (ri, 0))]))
    return revolve(Plane.XZ * p, Axis.Z)


def band():
    return chamfer(cyl(19.5, 0, BAND_H).edges().filter_by(GeomType.CIRCLE), 0.5) - cyl(SPIG_D / 2 + C_SLIP, -1, 20)


def base():
    R, H = BASE_R, BASE_H
    p = make_face(Wire([
        Line((0, 0), (R - 0.6, 0)), Line((R - 0.6, 0), (R, 0.6)), Line((R, 0.6), (R, 5)),
        ThreePointArc((R, 5), (R - 3.2, 11.6), (R - 10, 14.6)),
        ThreePointArc((R - 10, 14.6), (R - 16, 16.4), (R - 20.5, 20.0)),
        Line((R - 20.5, 20.0), (R - 22, 20.0)),
        ThreePointArc((R - 22, 20.0), (R - 23.6, 24.6), (R - 28, 26.6)),
        ThreePointArc((R - 28, 26.6), (R - 36, 30.2), (R - 40, H)),
        Line((R - 40, H), (0, H)), Line((0, H), (0, 0))]))
    b = revolve(Plane.XZ * p, Axis.Z)
    # ballast pocket from below: 45 degree roof, closed by the plug
    b -= cyl(PLUG_R + C_COVER, -1, 1 + PLUG_T + 0.2)
    r0 = PLUG_R - 1.4
    b -= Pos(0, 0, PLUG_T + 0.2) * Cone(r0, r0 - 33.4, 33.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    t = cyl(SPIG_D / 2, H, R1_H + BAND_H + R2_H + BASE_SPIG)
    return b + chamfer(t.edges().group_by(Axis.Z)[-1], 1.0)


def plug():
    p = cyl(PLUG_R, 0, PLUG_T)
    return chamfer(p.edges().group_by(Axis.Z)[0], 0.4) - Pos(PLUG_R - 6, 0, 0) * Cylinder(4, 2.4)


def fit_test():
    """Post joint in miniature: a stub of the spigot and a slice of the socket."""
    a = chamfer(cyl(SPIG_D / 2, 0, 12).edges().group_by(Axis.Z)[-1], 1.0) + cyl(14, 0, 2)
    b = Pos(34, 0, 0) * (cyl(POST_D / 2 - 1.4, 0, 8) - cyl(SPIG_D / 2 + C_SLIP, -1, 20))
    return Compound(children=[a.solid(), b.solid()])


def hand(kind, bore):
    T = 1.6
    if kind == "hour":
        hub, L = 5.6, 35.0
        f = Circle(hub) + Pos(0, 12) * Rectangle(2.6, 16)
        spade = make_face(Wire([ThreePointArc((0, 17), (6.2, 20.0), (4.6, 25)), ThreePointArc((4.6, 25), (1.8, 29.2), (0, L)),
                                ThreePointArc((0, L), (-1.8, 29.2), (-4.6, 25)), ThreePointArc((-4.6, 25), (-6.2, 20), (0, 17))]))
        f += spade
    else:
        hub, L = 4.8, 51.0
        f = Circle(hub) + make_face(Polyline((-1.1, 0), (1.1, 0), (1.5, 30), (-1.5, 30), close=True))
        f += make_face(Wire([ThreePointArc((0, 27), (3.6, 30.4), (2.6, 36)), Line((2.6, 36), (0.45, L)), Line((0.45, L), (-0.45, L)),
                             Line((-0.45, L), (-2.6, 36)), ThreePointArc((-2.6, 36), (-3.6, 30.4), (0, 27))]))
    f -= Circle(bore / 2)
    return extrude(f, T)




def jobs(name, est, word):
    """name -> (colour(s), function). Independent, so they can run in parallel."""
    J = {
        "01_fascia": lambda: fascia(name, est), "02_dial": lambda: dial(word),
        "03_bezel_GOLD": bezel, "04_shell_GREEN": shell, "05_back_cover_GREEN": cover, "06_neck_GREEN": capital,
        "07_column_GREEN": column, "08_base_GREEN": base,
        "09_ring_base_GOLD": lambda: torus_ring(24.0, R1_H), "10_band_GREEN": band,
        "11_ring_column_foot_GOLD": lambda: torus_ring(21.5, R2_H), "12_ring_column_top_GOLD": lambda: torus_ring(19.5, R3_H),
        "15_base_plug_GREEN": plug, "16_fit_test_GREEN": fit_test,
    }
    for b in HOUR_BORES:
        J[f"13_hour_hand_{b:.1f}_BLACK"] = lambda b=b: hand("hour", b)
    for b in MIN_BORES:
        J[f"14_minute_hand_{b:.1f}_BLACK"] = lambda b=b: hand("minute", b)
    return J


def run(job):
    key, name, est, word, out = job
    r = jobs(name, est, word)[key]()
    info = {}
    if key == "01_fascia":
        parts = {"01_fascia_GREEN": r[0], "01_fascia_GOLD": r[1]}; info = r[2]
    elif key == "02_dial":
        parts = {"02_dial_CREAM": r[0], "02_dial_BLACK": r[1]}
    else:
        parts = {key: r}
    lines = []
    for n, s in parts.items():
        sol = s.solids()
        s = sol[0] if len(sol) == 1 else Compound(children=list(sol))
        export_stl(s, os.path.join(out, "stl", n + ".stl"), tolerance=0.02, angular_tolerance=0.12)
        export_step(s, os.path.join(out, "step", n + ".step"))
        bb = s.bounding_box().size
        lines.append(f"{n:32s} {len(sol):3d} solids  {bb.X:6.1f} x {bb.Y:6.1f} x {bb.Z:6.1f}  {s.volume/1000:7.1f} cm3")
    return lines, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="THE 19TH HOLE"); ap.add_argument("--est", default="EST. 2026"); ap.add_argument("--dial", default="CLUBHOUSE")
    ap.add_argument("--out", default=os.path.join(HERE, "models"))
    ap.add_argument("--only", default="", help="comma separated part numbers, e.g. 01,04")
    a = ap.parse_args()
    for d in ("stl", "step"):
        os.makedirs(os.path.join(a.out, d), exist_ok=True)
    only = [x for x in a.only.split(",") if x]
    keys = [k for k in jobs(a.name, a.est, a.dial) if not only or k[:2] in only]
    keys.sort(key=lambda k: k[:2] not in ("01", "02", "04", "07"))      # slow ones first
    info = dict(name=a.name, est=a.est, dial=a.dial)
    with ProcessPoolExecutor(3) as ex:
        for lines, i in ex.map(run, [(k, a.name, a.est, a.dial, a.out) for k in keys]):
            print("\n".join(lines), flush=True); info.update(i)
    if not only or "01" in only:
        json.dump(info, open(os.path.join(a.out, "edition.json"), "w"), indent=1); print(info)
        if info.get("name_cap", 9) < 5:
            print(f"WARNING: letters are only {info['name_cap']:.1f} mm tall. Under 5 mm they will not print cleanly: use a shorter name.")


if __name__ == "__main__":
    main()
