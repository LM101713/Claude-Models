#!/usr/bin/env python3
"""
ODD LAYER  ·  TOWER 001  ·  M1 spool module (stage 1 of the tower system)

An open, stackable module that holds one 1 kg filament spool lying flat. Identical modules
stack into a tower; each one locks to the one below with four drop-and-slide dovetail keys
and two hidden flexure clicks. This file is the parametric source of truth: every dimension
is a named parameter in `Params`, the geometry is built in build123d (OpenCascade B-rep), and
the same script checks the fits with real boolean geometry and exports STEP / STL / 3MF.

    pip install -r requirements.txt
    python tower001.py                         # build, validate, export to ./models
    python tower001.py --set spool_w_max=72    # change any parameter
    python tower001.py --params my.json        # or load overrides from JSON
    python tower001.py --quick                 # skip the slow sweeps

Frame (module coordinates)
--------------------------
x : left (-) / right (+), symmetric about x = 0
y : 0 at the FRONT face, increasing toward the back (into the tower)
z : 0 on the print bed / the top of the module below, increasing up
The module is built in print orientation: floor on the bed, keys pointing up.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from build123d import (Axis, Box, Color, Compound, Cylinder, Mesher, Plane, Polygon, Pos, Rot,
                       chamfer, export_step, export_stl, extrude)

try:
    from shapely.geometry import LineString, LinearRing
    from shapely.ops import unary_union
except ImportError:  # only the wordmark needs shapely
    LineString = None

HERE = Path(__file__).resolve().parent


# ======================================================================================
# PARAMETERS: every dimension lives here. Lengths in mm, angles in degrees.
# Values marked (A) are assumptions, (T) are FDM tolerances that are UNVERIFIED until
# printed. Spool sources: ENGINEERING.md section 3.
# ======================================================================================
@dataclass
class Params:
    # ---- spool envelope (A) ------------------------------------------------------------
    spool_d_max: float = 210.0     # largest flange diameter accepted (Creality listing 210, Inland 206.5)
    spool_d_min: float = 194.0     # smallest 1 kg flange found (Sunlu Elite, Jayo cardboard)
    spool_w_max: float = 78.0      # widest spool accepted (Ninjatek 75 is the widest found)
    spool_w_ref: float = 67.0      # reference spool for renders (Bambu, Spectrum, Anycubic)
    side_clear: float = 1.5        # per side, at spool_d_max, spool to pillar / curb
    rear_play: float = 2.0         # at spool_d_max, spool on the lips to the rear stop
    top_clear: float = 8.0         # widest spool to the underside of the module above

    # ---- retention ---------------------------------------------------------------------
    lip_x: float = 70.0            # front lips cover |x| >= lip_x; the spool rim bulges out between
    lip_h: float = 4.0             # lip height above the floor plane
    lip_ramp_deg: float = 45.0     # inner face of the lip (the spool rides up it to come out)
    lip_end_chamfer: float = 4.0   # plan-view chamfer on the inner end of each lip
    curb_h: float = 5.0            # rear stop height above the floor plane (under the rear window)
    curb_t: float = 4.0            # rear stop thickness

    # ---- floor -------------------------------------------------------------------------
    floor_d: float = 6.0           # depth of every floor member; the spool sits at z = floor_d
    front_t: float = 9.0           # front beam depth (y)
    rear_t: float = 7.0            # rear beam depth (y)
    rail_t: float = 11.0           # side rail outer face at a + rail_t (flush with the A-frame ribs)
    rail_w: float = 6.0            # side rail width (x); a pad at mid-depth widens it inward for the click
    ring_r: float = 50.0           # mean radius of the support ring (cores are 80-105 mm)
    ring_w: float = 4.5
    spoke_w: float = 3.2

    # ---- side supports -----------------------------------------------------------------
    pillar_x: float = 15.0         # corner pillar size across (x)
    pillar_y: float = 19.0         # corner pillar size front-to-back (y); set by the key layout
    pillar_chamfer: float = 1.0    # inner vertical pillar edges
    pillar_chamfer_out: float = 2.5  # outer vertical pillar edges (the light-catching edge)
    edge_chamfer: float = 0.5      # top edges and every bed edge that shows (hides elephant foot)
    # each side and the rear carry one A-frame: two ribs that stand on the floor beam and meet
    # in an apex node at the top. The open triangle between them is the TOWER 001 window.
    rib_w: float = 5.5             # rib width in the wall plane
    rib_d: float = 11.0            # side rib depth, inward from the rail face; = rail_t puts the rib
                                   # inner faces flush with the pillars. Deeper than rail_w: pads carry the feet
    rib_d_rear: float = 7.0        # rear rib depth, inward from the back face (<= rear_t)
    knee_h: float = 20.0           # knee gusset from each side rib foot into the pillar, its height on the
                                   # pillar above the floor (0 = none); the top slopes down at 45 deg.
                                   # It anchors the rib feet in the pillars instead of the thin rail.
    rib_chamfer: float = 0.8       # outer edges of the ribs and the window
    win_slope: float = 50.0        # window flanks and ribs, deg from horizontal (>= 45: no support)
    win_h: float = 74.0            # window height, floor plane to apex
    node_w: float = 10.0           # apex node width; its top carries the module above
    boss_end: float = 1.2          # post boss (only when rib_d < rail_t): square ends above its V underside
    apex_relief: float = 0.2       # node tops sit this far below the pillar tops

    # ---- stacking key (drop-and-slide dovetail) ---------------------------------------
    key_len: float = 6.5           # along y
    key_b0: float = 4.4            # width at the root
    key_b1: float = 7.4            # width at the top of the flank (flank 27 deg from vertical)
    key_h: float = 3.5
    key_top_chamfer: float = 0.6   # lead-in for the drop
    key_clear: float = 0.25        # (T) flank / side clearance per side
    key_clear_top: float = 0.4     # (T) key top to keyway ceiling
    key_clear_y: float = 0.4       # (T) free length behind the key in the dovetail run
    window_extra: float = 0.8      # (T) drop window is this much longer than the key
    stop_wall: float = 2.5         # rear-pillar wall the key stops against
    mouth_chamfer: float = 0.5     # keyway mouth (bed side) lead-in / elephant-foot relief

    # ---- detent (flexure click) --------------------------------------------------------
    det_post_x: float = 3.0
    det_post_y: float = 3.0
    det_post_h: float = 3.0
    det_post_chamfer: float = 0.6
    det_clear: float = 0.3         # (T) post to slot walls
    det_interf: float = 0.7        # (T) nub height off the arm face; the arm deflects det_interf - det_clear
    det_gap_y: float = 0.1         # (T) locked: post to the hold ramp, along the slide (free play before the click)
    det_ramp_hold: float = 55.0    # hold ramp, deg to the slide direction (steep: resists pulling forward)
    det_ramp_entry: float = 35.0   # entry ramp, deg to the slide direction (gentle: clicks in easily)
    det_nub_flat: float = 0.4      # flat top of the nub
    det_arm_t: float = 2.2
    det_arm_reach: float = 15.0    # root of the arm to the nub peak
    det_slit: float = 1.0          # gap that frees the arm (>= 1.0: survives elephant foot)
    det_gap_top: float = 0.8       # air gap above the arm (bridge sag allowance)
    det_wall: float = 1.2          # minimum wall around the cavity (inner side)
    det_outer_wall: float = 3.0    # wall between the outer slit and the rail face (wordmark side)

    # ---- wordmark ----------------------------------------------------------------------
    brand_left: str = "ODD LAYER"
    brand_right: str = "TOWER 001"
    text_h: float = 3.6
    text_w: float = 2.5            # letter box width (W is 1.4x)
    text_track: float = 1.0
    text_stroke: float = 0.8
    text_depth: float = 0.5

    # ---- export ------------------------------------------------------------------------
    stl_tol: float = 0.02
    stl_ang: float = 0.2

    # ---------------------------------------------------------------------------------
    def d(self):
        """Derived dimensions."""
        R = self.spool_d_max / 2
        a = R + self.side_clear                                    # inner half-width
        y_l = self.front_t                                          # lip foot line
        yc_front = y_l + math.sqrt(R ** 2 - self.lip_x ** 2)       # largest spool on the lips
        y_rear_in = yc_front + R + self.rear_play
        D = y_rear_in + self.rear_t
        H = self.floor_d + self.spool_w_max + self.top_clear
        y_mid = D / 2
        # key / keyway layout along y, relative to each pillar's front face
        L = self.key_len
        dov_end = L + self.key_clear_y                              # end of dovetail run (front pillar)
        win = (dov_end, dov_end + L + self.window_extra)            # drop window (front pillar)
        rear_key0 = self.stop_wall                                  # rear key starts here
        rear_win = (rear_key0 + dov_end, rear_key0 + dov_end + L + self.window_extra)
        s_nom = dov_end + self.window_extra / 2                     # nominal drop offset
        # click fork, x measured outward from the pillar inner face plane (x = a):
        # inner wall | slit | arm | slot (post) | arm | slit | outer wall | rail face
        post_off = (self.rail_t - self.det_outer_wall - self.det_slit - self.det_arm_t
                    - self.det_clear - self.det_post_x / 2)
        pad_in = post_off - (self.det_post_x / 2 + self.det_clear + self.det_arm_t
                             + self.det_slit + self.det_wall)
        win_hw = self.win_h / math.tan(math.radians(self.win_slope))  # window half-base
        return dict(R=R, a=a, y_l=y_l, yc_front=yc_front, y_rear_in=y_rear_in, D=D, H=H,
                    y_mid=y_mid, W=2 * (a + self.pillar_x), dov_end=dov_end, win=win,
                    rear_key0=rear_key0, rear_win=rear_win, s_nom=s_nom,
                    s_min=dov_end, s_max=dov_end + self.window_extra,
                    post_off=post_off, pad_in=pad_in, win_hw=win_hw)

    def check(self):
        D = self.d()
        msgs = []
        if self.lip_x >= self.spool_d_min / 2 - 5:
            msgs.append("lip_x too large: the smallest spool would pass between the lips")
        if D["rear_win"][1] > self.pillar_y - 2.0:
            msgs.append(f"pillar_y {self.pillar_y} too short for the rear keyway ({D['rear_win'][1]:.1f} + 2)")
        if self.key_b1 + 2 * self.key_clear > self.pillar_x - 2 * 2.0:
            msgs.append("keyway lips thinner than 2.0 mm: widen pillar_x or narrow the key")
        if self.top_clear < self.lip_h + 3:
            msgs.append("top_clear must exceed lip_h + 3 so the widest spool can be tilted out")
        if D["post_off"] - self.det_post_x / 2 < 0.5 or D["post_off"] + self.det_post_x / 2 > self.rail_t - 0.5:
            msgs.append("detent post does not sit on the apex node (move it with det_outer_wall)")
        if self.det_outer_wall - self.text_depth < 2.0:
            msgs.append("less than 2 mm of wall between the wordmark and the click slit")
        z_cav = self.det_post_h + self.apex_relief + 0.4 + self.det_gap_top
        if z_cav > self.floor_d - 1.2 + 1e-6:
            msgs.append(f"detent cavity ({z_cav:.1f}) leaves less than 1.2 mm of rail above it")
        if self.rib_d > self.rail_t + 1e-6:
            msgs.append("side ribs reach inside the pillar plane (rib_d > rail_t)")
        if self.rib_d_rear > self.rear_t + 1e-6:
            msgs.append("rear ribs deeper than the rear beam they stand on")
        if self.win_slope < 45:
            msgs.append("window flanks flatter than 45 deg need support")
        H = D["H"]
        z_out = self.floor_d + self.win_h + self.rib_w / math.cos(math.radians(self.win_slope))
        if z_out > H - self.apex_relief - 1.0:
            msgs.append(f"A-frame apex ({z_out:.1f}) reaches the top: lower win_h or narrow rib_w")
        if D["y_mid"] - D["win_hw"] - self.rib_w / math.sin(math.radians(self.win_slope)) < self.pillar_y + 3:
            msgs.append("side A-frame feet run into the pillars: lower win_h or steepen win_slope")
        return msgs


# ======================================================================================
# geometry helpers
# ======================================================================================
def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
            for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]


def prism_yz(pts, x0, x1):
    """Polygon in (y, z), extruded along +x from x0 to x1."""
    pl = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return extrude(pl * Polygon(*_ccw(pts), align=None), amount=x1 - x0)


def prism_xz(pts, y0, y1):
    """Polygon in (x, z), extruded along y from y0 to y1."""
    pl = Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return extrude(pl * Polygon(*_ccw(pts), align=None), amount=y1 - y0)


def prism_xy(pts, z0, z1):
    """Polygon in (x, y), extruded along +z from z0 to z1."""
    return Pos(0, 0, z0) * extrude(Polygon(*_ccw(pts), align=None), amount=z1 - z0)


def mirror_x(shape):
    from build123d import mirror
    return mirror(shape, about=Plane.YZ)


def fuse_all(shapes):
    out = shapes[0]
    rest = [s for s in shapes[1:]]
    if rest:
        out = out.fuse(*rest)
    return out.clean()


def bar_yz(p0, p1, w, x0, x1, side=+1):
    """A straight bar in the y-z plane. p0->p1 is one EDGE of the bar (not its centreline);
    the bar extends by `w` to the `side` of that edge (side=+1: to the left of p0->p1)."""
    (y0, z0), (y1, z1) = p0, p1
    L = math.hypot(y1 - y0, z1 - z0)
    ny, nz = -(z1 - z0) / L * side, (y1 - y0) / L * side
    pts = [(y0, z0), (y1, z1), (y1 + ny * w, z1 + nz * w), (y0 + ny * w, z0 + nz * w)]
    return prism_yz(pts, x0, x1)


def bar_xz(p0, p1, w, y0, y1, side=+1):
    (x0, z0), (x1, z1) = p0, p1
    L = math.hypot(x1 - x0, z1 - z0)
    nx, nz = -(z1 - z0) / L * side, (x1 - x0) / L * side
    pts = [(x0, z0), (x1, z1), (x1 + nx * w, z1 + nz * w), (x0 + nx * w, z0 + nz * w)]
    return prism_xz(pts, y0, y1)


def chamfered_pillar(x0, x1, y0, y1, z0, z1, cv, ch, cv_out=None, outer_x=None):
    """Box with chamfered vertical edges (cv; cv_out on the two edges at x = outer_x) and
    chamfered top and bottom edges (ch)."""
    b = box(x0, x1, y0, y1, z0, z1)
    vert = b.edges().filter_by(Axis.Z)
    if cv_out and outer_x is not None:
        outer = [e for e in vert if abs(e.center().X - outer_x) < 1e-6]
        b = chamfer(outer, cv_out)
        inner_x = x0 if abs(outer_x - x1) < 1e-6 else x1
        vert = [e for e in b.edges().filter_by(Axis.Z) if abs(e.center().X - inner_x) < 1e-6]
    b = chamfer(vert, cv)
    tb = [e for e in b.edges() if abs(e.center().Z - z0) < 1e-6 or abs(e.center().Z - z1) < 1e-6]
    return chamfer(tb, ch)


def a_frame_profile(P, uc, z0, zt):
    """Outline (u along the wall, v = z) of one A-frame and its window, as shapely polygons.
    The window is the triangle base 2*hw on the floor plane z0, apex win_h above it; the ribs
    are rib_w wide around its flanks; the apex node is node_w wide with a flat top at zt and
    its bottom buried 0.5 mm in the ribs. The rib feet sink 0.5 mm into the beam below."""
    from shapely.geometry import Polygon as SP, box as sbox
    th = math.radians(P.win_slope)
    hw = P.win_h / math.tan(th)
    za = z0 + P.win_h
    win = SP([(uc - hw, z0), (uc + hw, z0), (uc, za)])
    outer = win.buffer(P.rib_w, join_style=2, mitre_limit=20)
    frame = outer.difference(win).difference(sbox(uc - hw, z0 - 60, uc + hw, z0))
    nw = P.node_w / 2
    z_edge = za + P.rib_w / math.cos(th) - nw * math.tan(th)       # rib outer edge at u = uc +- nw
    node = sbox(uc - nw, z_edge - 0.5, uc + nw, zt)
    shape = frame.union(node).intersection(sbox(uc - 500, z0 - 0.5, uc + 500, zt))
    shape = shape.simplify(1e-6)
    return shape, win


def chamfer_face_edges(solid, pick, c):
    """Chamfer the edges of `solid` whose centre satisfies pick(center). If OpenCascade refuses,
    the edges are left sharp and a warning is printed (the geometry checks still run on it)."""
    edges = [e for e in solid.edges() if pick(e.center())]
    if not edges or c <= 0:
        return solid
    try:
        return chamfer(edges, c)
    except Exception as ex:  # pragma: no cover
        print(f"  WARNING: chamfer of {len(edges)} edges failed ({ex}); left sharp")
        return solid


# ======================================================================================
# wordmark: a small stroke alphabet (no font files, identical output on every machine)
# ======================================================================================
def _glyph_lines(ch, w, h):
    def arc(cx, cy, r, a0, a1, n=12):
        return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                 cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    r = w * 0.48
    if ch in "O0":
        return [[(r, 0), (w - r, 0)] + arc(w - r, r, r, -90, 0) + [(w, h - r)]
                + arc(w - r, h - r, r, 0, 90) + [(r, h)] + arc(r, h - r, r, 90, 180)
                + [(0, r)] + arc(r, r, r, 180, 270)]
    if ch == "D":
        return [[(0, 0), (0, h), (w - r, h)] + arc(w - r, h - r, r, 90, 0)
                + [(w, r)] + arc(w - r, r, r, 0, -90) + [(0, 0)]]
    if ch == "L":
        return [[(0, h), (0, 0), (w, 0)]]
    if ch == "A":
        return [[(0, 0), (w / 2, h), (w, 0)], [(w * 0.2, h * 0.36), (w * 0.8, h * 0.36)]]
    if ch == "Y":
        m = h * 0.45
        return [[(0, h), (w / 2, m), (w, h)], [(w / 2, m), (w / 2, 0)]]
    if ch == "E":
        return [[(w, h), (0, h), (0, 0), (w, 0)], [(0, h / 2), (w * 0.82, h / 2)]]
    if ch == "R":
        mid = h * 0.47
        br = (h - mid) / 2
        return [[(0, 0), (0, h), (w - br, h)] + arc(w - br, h - br, br, 90, -90) + [(0, mid)],
                [(w * 0.42, mid), (w, 0)]]
    if ch == "T":
        return [[(0, h), (w, h)], [(w / 2, h), (w / 2, 0)]]
    if ch == "W":
        return [[(0, h), (w * 0.22, 0), (w * 0.5, h * 0.66), (w * 0.78, 0), (w, h)]]
    if ch == "1":
        return [[(w * 0.18, h * 0.76), (w * 0.62, h), (w * 0.62, 0)]]
    raise ValueError(f"no glyph for {ch!r}")


def _glyph_width(ch, P):
    return P.text_w * (1.45 if ch == "W" else 1.0)


def text_polygons(text, P):
    """Shapely polygons for a line of text; origin at the left end of the baseline."""
    from shapely.affinity import translate
    polys, x = [], 0.0
    s = P.text_stroke
    for ch in text:
        gw = _glyph_width(ch, P)
        if ch == " ":
            x += gw * 0.75 + P.text_track
            continue
        shapes = []
        for ln in _glyph_lines(ch, gw - s, P.text_h - s):
            closed = len(ln) > 3 and math.dist(ln[0], ln[-1]) < 1e-6
            geom = LinearRing(ln[:-1]) if closed else LineString(ln)
            shapes.append(geom.buffer(s / 2, cap_style=2, join_style=2, mitre_limit=2.0))
        g = translate(unary_union(shapes), x + s / 2, s / 2)
        polys += list(g.geoms) if hasattr(g, "geoms") else [g]
        x += gw + P.text_track
    return polys, x - P.text_track


def text_cutters(text, P, plane_origin, x_dir, normal, centre_u, centre_v):
    """Deboss tools for `text` on a flat face. `normal` points out of the face; the tools run
    from `text_depth` inside the face to 1 mm outside it."""
    if LineString is None:
        print("  (shapely missing: wordmark skipped)")
        return []
    polys, total = text_polygons(text, P)
    ox, oy, oz = plane_origin
    nx, ny, nz = normal
    d = P.text_depth
    pl = Plane(origin=(ox - nx * d, oy - ny * d, oz - nz * d), x_dir=x_dir, z_dir=normal)
    tools = []
    du, dv = centre_u - total / 2, centre_v - P.text_h / 2
    for poly in polys:
        outer = [(x + du, y + dv) for x, y in list(poly.exterior.coords)[:-1]]
        prism = extrude(pl * Polygon(*_ccw(outer), align=None), amount=d + 1.0)
        for hole in poly.interiors:
            hp = [(x + du, y + dv) for x, y in list(hole.coords)[:-1]]
            prism = prism - extrude(pl * Polygon(*_ccw(hp), align=None), amount=d + 1.0)
        tools.append(prism)
    return tools


# ======================================================================================
# CONNECTION FEATURES
# ======================================================================================
def key_profile(P: Params, grow=0.0, extend_down=0.0):
    """Dovetail key cross-section in (x, z), key centred on x = 0, root at z = 0."""
    b0, b1, h, c = P.key_b0 / 2, P.key_b1 / 2, P.key_h, P.key_top_chamfer
    return [(-b0, -extend_down), (b0, -extend_down), (b0, 0), (b1, h - c), (b1 - c, h),
            (-(b1 - c), h), (-b1, h - c), (-b0, 0)]


def key_solid(P: Params, xc, y0, z_top, extend_down=0.0):
    # extend_down fills the pillar's top-edge chamfer under a key that sits at a face
    prof = [(x + xc, z + z_top) for x, z in key_profile(P, extend_down=extend_down)]
    # remove the duplicate collinear points left by extend_down = 0
    clean = []
    for p in prof:
        if not clean or math.dist(p, clean[-1]) > 1e-9:
            clean.append(p)
    if math.dist(clean[0], clean[-1]) < 1e-9:
        clean.pop()
    clean = [p for i, p in enumerate(clean)
             if not _collinear(clean[i - 1], p, clean[(i + 1) % len(clean)])]
    return prism_xz(clean, y0, y0 + P.key_len)


def _collinear(a, b, c):
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) < 1e-9


def keyway_cutter(P: Params, xc, y_dov0, y_dov1, y_win0, y_win1):
    """Cavity in the bottom of a pillar (z = 0 is the module bottom):
    a dovetail run [y_dov0, y_dov1] that holds the key down, and an open drop window
    [y_win0, y_win1] behind it. Both get a 45 deg mouth chamfer at the bed."""
    c, ct = P.key_clear, P.key_clear_top
    b0, b1, h = P.key_b0 / 2 + c, P.key_b1 / 2 + c, P.key_h
    top = h + ct
    hf = h - P.key_top_chamfer            # the key flank ends here; keep the keyway flank parallel
    dov = [(xc - b0, -1.0), (xc + b0, -1.0), (xc + b0, 0.0), (xc + b1, hf), (xc + b1, top),
           (xc - b1, top), (xc - b1, hf), (xc - b0, 0.0)]
    tools = [prism_xz(dov, y_dov0, y_dov1),
             box(xc - b1, xc + b1, y_win0, y_win1, -1.0, top)]
    m = P.mouth_chamfer
    # mouth chamfers along both long edges of the dovetail run and around the window
    for w, ya, yb in ((b0, y_dov0, y_dov1), (b1, y_win0, y_win1)):
        tools.append(prism_xz([(xc - w - m, -1.0), (xc + w + m, -1.0), (xc + w + m, 0.0),
                               (xc + w, m), (xc - w, m), (xc - w - m, 0.0)], ya, yb))
    # window front/back mouth chamfers
    for ya, sgn in ((y_win0, -1), (y_win1, +1)):
        pts = [(ya, -1.0), (ya + sgn * (m + 1.0), -1.0), (ya + sgn * m, 0.0), (ya, m)]
        tools.append(prism_yz(pts, xc - b1 - m, xc + b1 + m))
    return tools


def detent_post(P: Params, xc, yc, z0):
    px, py, h, c = P.det_post_x, P.det_post_y, P.det_post_h, P.det_post_chamfer
    b = box(xc - px / 2, xc + px / 2, yc - py / 2, yc + py / 2, z0 - 0.5, z0 + h)
    top = [e for e in b.edges() if abs(e.center().Z - (z0 + h)) < 1e-6]
    return chamfer(top, c)


def detent_geometry(P: Params, side, D):
    """Cavity tools and nubs for the flexure click in the bottom of one side rail.
    side = +1 (right, +x) or -1 (left). Returns (cutters, adders, info).

    The click is a FORK: the post of the module below runs in a slot between two flexure arms,
    and both arms carry a nub. The two nubs squeeze the post from opposite sides, so the post
    and the apex it stands on see no net sideways force: the click force comes only from the
    arms, however much the frame under the post flexes. (A one-sided arm pushes the post
    sideways, and a frame softer than the arm takes the deflection instead of the arm.)

    In module coordinates the post of the module BELOW sits at y_mid when locked; during the
    drop it is s further back. Each arm is rooted behind the slot, with its free end at the
    front; the nubs sit just behind the locked post."""
    a, y_mid = D["a"], D["y_mid"]
    sx = 1 if side > 0 else -1
    pc = a + D["post_off"]                                   # post centre (|x|)
    c, t, sl = P.det_clear, P.det_arm_t, P.det_slit
    x_s0, x_s1 = pc - P.det_post_x / 2 - c, pc + P.det_post_x / 2 + c   # slot
    x_ai, x_ao = (x_s0 - t, x_s0), (x_s1, x_s1 + t)                     # inner / outer arm
    x_ti, x_to = (x_ai[0] - sl, x_ai[0]), (x_ao[1], x_ao[1] + sl)       # inner / outer slit
    x_pad = (x_ti[0] - P.det_wall, a + P.rail_t)                         # pad, inner face to rail face
    hp = P.det_post_y / 2
    h_slot = P.det_post_h + P.apex_relief + 0.4             # cavity height above z = 0
    y_s0 = y_mid - hp - c                                    # slot front end (locked pocket)
    y_s1 = y_mid + hp + D["s_max"] + 0.6                     # slot rear end (drop position)
    # nub, in plan: p = protrusion off the arm face (into the slot). The hold ramp crosses the
    # post's face line (p = det_clear) det_gap_y behind the locked post, so the module can move
    # forward det_gap_y before it meets the click. If print error closes that gap the ramps
    # preload the module back against its hard stop instead.
    i = P.det_interf
    kh, ke = 1 / math.tan(math.radians(P.det_ramp_hold)), 1 / math.tan(math.radians(P.det_ramp_entry))
    y_hold0 = y_mid + hp + P.det_gap_y - c * kh             # hold ramp at p = 0
    nub_y0 = y_hold0 - 0.3 * kh                              # buried start (p = -0.3)
    y_top0 = y_hold0 + i * kh
    y_top1 = y_top0 + P.det_nub_flat
    nub_y1 = y_top1 + (i + 0.3) * ke
    nub_peak = (y_top0 + y_top1) / 2
    y_root = nub_peak + P.det_arm_reach                      # arm roots (behind the slot)
    y_free = y_s0 - sl                                       # front gap frees the arm ends
    z_top = h_slot + P.det_gap_top

    def X(x0, x1):
        return (sx * x0, sx * x1) if sx > 0 else (sx * x1, sx * x0)
    cut = []
    cut.append(box(*X(x_s0, x_s1), y_s0, y_s1, -1.0, h_slot))                   # slot
    cut.append(box(*X(x_ti[0], x_to[1]), y_free, y_root, h_slot - 0.01, z_top))  # air over both arms
    for xa, xb in (x_ti, x_to):                                                  # slits
        cut.append(box(*X(xa, xb), y_free, y_root, -1.0, z_top))
    # gap at the free ends, across both arms and the slot (no edge is shared with a wall)
    cut.append(box(*X(x_ti[0], x_to[1]), y_free, y_s0, -1.0, z_top))
    cut.append(box(*X(x_s0, x_s1), y_s1 - 0.01, y_root, -1.0, z_top))          # slot tail (clear)
    nubs = []
    for face, d in ((x_s1, -1), (x_s0, +1)):        # outer arm face looks inward, inner arm outward
        pts = [(face - d * 0.3, nub_y0), (face + d * i, y_top0), (face + d * i, y_top1), (face - d * 0.3, nub_y1)]
        if sx < 0:
            pts = [(-x, y) for x, y in pts]
        nubs.append(prism_xy(pts, 0.0, h_slot - 0.01))
    info = dict(post_xc=sx * pc, y_slot=(y_s0, y_s1), y_root=y_root, y_free=y_free,
                nub_peak=nub_peak, nub_y=(nub_y0, nub_y1), arm_len=y_root - y_free, reach=P.det_arm_reach,
                h_slot=h_slot, z_top=z_top, x_slot=(x_s0, x_s1), x_arms=(x_ai, x_ao),
                x_slits=(x_ti, x_to), x_pad=x_pad, arms=2)
    return cut, nubs, info


# ======================================================================================
# THE MODULE
# ======================================================================================
def make_module(P: Params, log=print, wordmark=True):
    t0 = time.time()
    D = P.d()
    a, Dp, H, y_mid = D["a"], D["D"], D["H"], D["y_mid"]
    fd, px, py = P.floor_d, P.pillar_x, P.pillar_y
    e = P.edge_chamfer
    parts = []

    # ---- corner pillars ---------------------------------------------------------------
    for sx in (-1, 1):
        x0, x1 = (a, a + px) if sx > 0 else (-a - px, -a)
        for y0 in (0.0, Dp - py):
            parts.append(chamfered_pillar(x0, x1, y0, y0 + py, 0, H, P.pillar_chamfer, e,
                                          cv_out=P.pillar_chamfer_out, outer_x=(x1 if sx > 0 else x0)))

    # ---- side rails (the floor beam each A-frame stands on) ----------------------------
    # rail_w wide along its length; a pad at mid-depth widens it inward (at floor level, under
    # the spool) to house the click fork of this module over the post of the module below.
    _, _, dinfo = detent_geometry(P, +1, D)
    pad_half = max(dinfo["y_root"] - y_mid, y_mid - dinfo["y_free"]) + P.det_wall + 2.0
    for sx in (-1, 1):
        xo = sx * (a + P.rail_t)
        for xi, y0, y1 in ((sx * (a + P.rail_t - P.rail_w), py - 1, Dp - py + 1),
                           (sx * dinfo["x_pad"][0], y_mid - pad_half, y_mid + pad_half)):
            prof = [(xi, 0), (xo - sx * e, 0), (xo, e), (xo, fd), (xi, fd)]
            parts.append(prism_xz(prof, y0, y1))

    # ---- front beam + lips -------------------------------------------------------------
    ft = P.front_t
    parts.append(prism_yz([(e, 0), (ft, 0), (ft, fd), (0, fd), (0, e)], -a - 1, a + 1))
    lh = P.lip_h
    run = lh / math.tan(math.radians(P.lip_ramp_deg))
    lip = [(0, fd - 0.5), (ft, fd - 0.5), (ft, fd), (ft - run, fd + lh), (0.8, fd + lh), (0, fd + lh - 0.8)]
    ec = P.lip_end_chamfer
    for sx in (-1, 1):
        x0, x1 = (P.lip_x, a + 1) if sx > 0 else (-a - 1, -P.lip_x)
        l = prism_yz(lip, x0, x1)
        # plan-view chamfer on the inner end (where the spool rim bears on the lip)
        xe = P.lip_x * sx
        tri = [(xe, ft + 1), (xe, ft - ec), (xe + sx * ec, ft + 1)]
        l = l - prism_xy(tri, fd - 1, fd + lh + 1)
        parts.append(l)

    # ---- rear beam + curb --------------------------------------------------------------
    rt = P.rear_t
    parts.append(prism_yz([(Dp - rt, 0), (Dp - e, 0), (Dp, e), (Dp, fd), (Dp - rt, fd)], -a - 1, a + 1))
    cx = D["win_hw"] + P.curb_h / math.tan(math.radians(P.win_slope)) + 1.0
    parts.append(box(-cx, cx, Dp - rt, Dp - rt + P.curb_t + 0.5, fd - 0.5, fd + P.curb_h))

    # ---- support ring + spokes ---------------------------------------------------------
    ri, ro = P.ring_r - P.ring_w / 2, P.ring_r + P.ring_w / 2
    parts.append(Pos(0, y_mid, fd / 2) * (Cylinder(ro, fd) - Cylinder(ri, fd + 2)))
    targets = [(0, ft / 2), (0, Dp - rt / 2),
               (a + 2, py - 2), (-a - 2, py - 2), (a + 2, Dp - py + 2), (-a - 2, Dp - py + 2)]
    for tx, ty in targets:
        ang = math.atan2(ty - y_mid, tx)
        L = math.hypot(tx, ty - y_mid)
        r0 = P.ring_r
        ux, uy = math.cos(ang), math.sin(ang)
        nx, ny = -uy, ux
        w = P.spoke_w / 2
        p0 = (r0 * ux, y_mid + r0 * uy)
        p1 = (tx, ty)
        pts = [(p0[0] + nx * w, p0[1] + ny * w), (p1[0] + nx * w, p1[1] + ny * w),
               (p1[0] - nx * w, p1[1] - ny * w), (p0[0] - nx * w, p0[1] - ny * w)]
        parts.append(prism_xy(pts, 0, fd))

    # ---- A-frames: one per side and one at the rear -----------------------------------
    # Two ribs stand on the floor beam and meet in an apex node; the open triangle between them
    # is the window. Ribs and window flanks are win_slope (>= 45 deg), so every downward face
    # prints without support and the window closes in a point. The node's flat top, apex_relief
    # below the pillar tops, carries the module above at mid-span; on the sides it also carries
    # the click post (on a boss with a V underside that reaches inward over the post).
    zt = H - P.apex_relief
    th = math.radians(P.win_slope)
    nw = P.node_w / 2
    frame = {}
    prof, win = a_frame_profile(P, y_mid, fd, zt)
    # rib feet, outer edge on the floor plane, and the knee gussets (pillar face to rib foot)
    hw, s_th = D["win_hw"], math.sin(th)
    u_feet = [(y_mid - hw - P.rib_w / s_th, y_mid - hw), (y_mid + hw, y_mid + hw + P.rib_w / s_th)]
    if P.knee_h > 0:
        from shapely.geometry import Polygon as SP
        c_th = 1 / math.tan(th)
        u0 = u_feet[0][0]
        zp = fd + P.knee_h
        zk = (zp - u0 + py + fd * c_th) / (1 + c_th)          # where the 45 deg top meets the rib
        uk = u0 + (zk - fd) * c_th
        knee = SP([(py - 0.5, fd - 0.5), (u0 + 1.0, fd - 0.5), (uk + 1.0, zk), (uk, zk), (py - 0.5, zp)])
        knee_r = SP([(Dp - u, z) for u, z in knee.exterior.coords])
        prof = prof.union(knee).union(knee_r).simplify(1e-6)
        u_feet = [(py - 1.0, u_feet[0][1]), (u_feet[1][0], Dp - py + 1.0)]
    for sx in (-1, 1):
        xo = sx * (a + P.rail_t)
        xi = xo - sx * P.rib_d
        f = prism_yz(list(prof.exterior.coords)[:-1], min(xo, xi), max(xo, xi))
        parts.append(chamfer_face_edges(f, lambda c: abs(c.X - xo) < 1e-6 and c.Z > fd + 0.3, P.rib_chamfer))
        if P.rib_d > P.rail_w + 1e-6:
            # the ribs are deeper than the rail: a pad under each foot carries the inner part
            xr = xo - sx * P.rail_w
            for u_a, u_b in u_feet:
                parts.append(box(*sorted((xi, xr + sx * 0.5)), u_a - 1.0, u_b + 1.0, 0, fd))
        if abs(P.rail_t - P.rib_d) > 1e-6:
            # post boss over the node, reaching inward to the pillar plane
            boss = [(y_mid - nw, zt), (y_mid - nw, zt - P.boss_end), (y_mid, zt - P.boss_end - nw * math.tan(th)),
                    (y_mid + nw, zt - P.boss_end), (y_mid + nw, zt)]
            parts.append(prism_yz(boss, *sorted((sx * a, xi + sx * 0.2))))
    wb = win.bounds
    frame["side_window"] = dict(y0=wb[0], y1=wb[2], z0=wb[1], z1=wb[3])
    prof_r, win_r = a_frame_profile(P, 0.0, fd, zt)
    f = prism_xz(list(prof_r.exterior.coords)[:-1], Dp - P.rib_d_rear, Dp)
    parts.append(chamfer_face_edges(f, lambda c: abs(c.Y - Dp) < 1e-6 and c.Z > fd + 0.3, P.rib_chamfer))
    wb = win_r.bounds
    frame["rear_window"] = dict(x0=wb[0], x1=wb[2], z0=wb[1], z1=wb[3])
    frame["rib_area_side_mm2"] = prof.area
    frame["rib_area_rear_mm2"] = prof_r.area

    # ---- stacking keys on the pillar tops ---------------------------------------------
    for sx in (-1, 1):
        xc = sx * (a + px / 2)
        parts.append(key_solid(P, xc, 0.0, H, extend_down=e + 0.05))
        parts.append(key_solid(P, xc, Dp - py + D["rear_key0"], H))

    # ---- detent posts on the side apexes ----------------------------------------------
    det_info = {}
    det_cut, det_add = [], []
    for sx in (-1, 1):
        c, add, info = detent_geometry(P, sx, D)
        det_cut += c
        det_add += add
        det_info[sx] = info
        parts.append(detent_post(P, info["post_xc"], y_mid, zt))

    body = fuse_all(parts)
    # clip to the envelope (spoke ends)
    body = body & box(-a - px - 0.001, a + px + 0.001, -0.001, Dp + 0.001, -0.001, H + P.det_post_h + 1)

    # ---- cuts: keyways, detent cavities, wordmark -------------------------------------
    cuts = []
    for sx in (-1, 1):
        xc = sx * (a + px / 2)
        # front pillar: dovetail run open to the front face, window behind it
        cuts += keyway_cutter(P, xc, -1.0, D["dov_end"], *D["win"])
        # rear pillar: stop wall, dovetail run, window
        y0 = Dp - py
        cuts += keyway_cutter(P, xc, y0 + D["rear_key0"], y0 + D["rear_key0"] + D["dov_end"],
                              y0 + D["rear_win"][0], y0 + D["rear_win"][1])
    cuts += det_cut
    if wordmark:
        xl = -(a + P.rail_t)
        yt = y_mid
        cuts += text_cutters(P.brand_left, P, (xl, 0, 0), (0, -1, 0), (-1, 0, 0),
                             centre_u=-yt, centre_v=fd / 2)
        cuts += text_cutters(P.brand_right, P, (a + P.rail_t, 0, 0), (0, 1, 0), (1, 0, 0),
                             centre_u=yt, centre_v=fd / 2)
    body = body.cut(*cuts)
    body = body.fuse(*det_add).clean()
    sol = body.solids()
    if len(sol) != 1:
        log(f"  WARNING: module has {len(sol)} solids")
    log(f"  module built in {time.time() - t0:.1f} s, volume {body.volume / 1000:.1f} cm3")
    return body, dict(det=det_info, frame=frame)


# ======================================================================================
# FIT COUPON: the key and the click, printed small, before the 3-hour module
# ======================================================================================
def make_coupon(P: Params, clear_delta=0.0):
    """A = a pillar top (key) + a detent post; B = a pillar bottom (keyway) + the click fork.
    Uses the REAR pillar's layout (stop wall, dovetail run, drop window), so one coupon tests the
    drop, the slide, the hard stop, the hook and the click. The post sits beside the key.
    clear_delta changes the keyway clearance only (B), to test -0.1 / 0 / +0.1."""
    Q = dataclasses.replace(P, key_clear=P.key_clear + clear_delta)
    D = Q.d()
    px, py = Q.pillar_x, Q.pillar_y
    hA = 6.0
    # piece A: a block the size of a pillar top plus a pad for the post
    A = chamfered_pillar(-px / 2, px / 2, 0, py, 0, hA, Q.pillar_chamfer, Q.edge_chamfer)
    A = A.fuse(box(px / 2 - 0.5, px / 2 + 16, 2, py - 2, 0, hA - Q.apex_relief))
    A = A.fuse(key_solid(Q, 0.0, D["rear_key0"], hA))
    post_x = px / 2 + 8
    post_y = py / 2 + 1.0
    A = A.fuse(detent_post(Q, post_x, post_y, hA - Q.apex_relief))
    # piece B: pillar bottom with the front keyway, and a rail stub with the slot + arm
    hB = 8.0
    B = chamfered_pillar(-px / 2, px / 2, 0, py, 0, hB, Q.pillar_chamfer, Q.edge_chamfer)
    # the module's detent cavity, re-centred on this post; build it with a fake 'a'
    Dd = dict(D)
    Dd["a"] = post_x - D["post_off"]
    Dd["y_mid"] = post_y
    cut, add, info = detent_geometry(Q, +1, Dd)
    x_lo = min(px / 2 - 0.5, info["x_pad"][0])
    x_hi = info["x_pad"][1]
    y_lo = info["y_free"] - Q.det_wall - 1.0
    y_hi = info["y_root"] + 3.0
    B = B.fuse(box(x_lo, x_hi, min(y_lo, 0), max(y_hi, py), 0, 6.0))
    B = B.cut(*keyway_cutter(Q, 0.0, D["rear_key0"], D["rear_key0"] + D["dov_end"], *D["rear_win"]))
    B = B.cut(*cut).fuse(*add).clean()
    return A, B, info


# ======================================================================================
# VALIDATION (meshes + manifold3d booleans for the sweeps; build123d for exports)
# ======================================================================================
def to_mesh(shape, tol=0.05, ang=0.3):
    import numpy as np
    import trimesh
    v, t = shape.tessellate(tol, ang)
    return trimesh.Trimesh(np.array([(p.X, p.Y, p.Z) for p in v]), np.array(t), process=True)


def to_manifold(mesh):
    import manifold3d as m3
    import numpy as np
    mm = m3.Mesh(vert_properties=np.asarray(mesh.vertices, dtype=np.float32),
                 tri_verts=np.asarray(mesh.faces, dtype=np.uint32))
    M = m3.Manifold(mm)
    if M.status() != m3.Error.NoError:
        raise RuntimeError(f"manifold import failed: {M.status()}")
    return M


def mvol(M):
    return float(M.volume())


def mbox(M):
    b = M.bounding_box()
    return tuple(round(v, 2) for v in b)


def spool_envelope(Dd, W, y_c, z0):
    import manifold3d as m3
    return m3.Manifold.cylinder(W, Dd / 2, Dd / 2, 128).translate((0, y_c, z0))


def validate(P: Params, module, quick=False, log=print):
    import numpy as np
    D = P.d()
    a, Dp, H, y_mid = D["a"], D["D"], D["H"], D["y_mid"]
    out = {}
    mesh = to_mesh(module, tol=0.02, ang=0.2)
    M = to_manifold(mesh)
    out["mesh"] = dict(watertight=bool(mesh.is_watertight), winding=bool(mesh.is_winding_consistent),
                       bodies=len(mesh.split(only_watertight=False)), volume_cm3=mesh.volume / 1000,
                       euler=int(mesh.euler_number))
    bb = mesh.bounds
    out["bbox"] = dict(x=float(bb[1][0] - bb[0][0]), y=float(bb[1][1] - bb[0][1]),
                       z=float(bb[1][2] - bb[0][2]), zmin=float(bb[0][2]))

    def inter(A, B):
        return mvol(A ^ B)

    # --- 1. stacking: locked, drop, slide, lift, lateral ------------------------------
    up = lambda dx=0.0, dy=0.0, dz=0.0: M.translate((dx, dy, H + dz))
    st = {}
    st["locked_interference_mm3"] = inter(M, up())
    s = D["s_nom"]
    st["drop_offset_mm"] = s
    st["drop_window_range_mm"] = (D["s_min"], D["s_max"])
    # vertical descent at the drop offset must be free (from 12 mm above down to seated)
    st["drop_path_max_interference_mm3"] = max(inter(M, up(dy=-s, dz=dz)) for dz in np.linspace(12, 0, 25))
    # slide from drop to locked: only the detent may interfere; report where
    slide = []
    for dy in np.linspace(-s, 0, 45):
        v = inter(M, up(dy=dy))
        slide.append((float(dy), v))
    st["slide_profile"] = slide
    # where is the interference during the slide? (should be only at the detent arms)
    worst = max(slide, key=lambda t: t[1])
    if worst[1] > 1e-3:
        I = M ^ up(dy=worst[0])
        st["slide_interference_bbox"] = mbox(I)
    # interference with the detent cut out of both copies: must be zero all the way
    st["slide_free_without_detent_mm3"] = None
    # lift: the locked module must be held down (keys hook) -> find uplift play
    lo, hi = 0.0, 3.0
    if inter(M, up(dz=hi)) > 1e-4:
        for _ in range(18):
            mid = (lo + hi) / 2
            if inter(M, up(dz=mid)) > 1e-4:
                hi = mid
            else:
                lo = mid
        st["uplift_play_mm"] = (lo + hi) / 2
    else:
        st["uplift_play_mm"] = None   # not held!
    # lateral play
    lo, hi = 0.0, 2.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if inter(M, up(dx=mid)) > 1e-4:
            hi = mid
        else:
            lo = mid
    st["lateral_play_mm"] = (lo + hi) / 2
    # forward: from locked, how far can it move forward before the detent resists?
    lo, hi = 0.0, 3.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if inter(M, up(dy=-mid)) > 1e-4:
            hi = mid
        else:
            lo = mid
    st["free_forward_before_click_mm"] = (lo + hi) / 2
    # backward: hard stop
    lo, hi = 0.0, 2.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if inter(M, up(dy=mid)) > 1e-4:
            hi = mid
        else:
            lo = mid
    st["free_backward_mm"] = (lo + hi) / 2
    out["stack"] = st
    log(f"  stack: locked {st['locked_interference_mm3']:.3f} mm3, drop path "
        f"{st['drop_path_max_interference_mm3']:.3f}, uplift play {st['uplift_play_mm']}, "
        f"lateral play {st['lateral_play_mm']:.2f}")

    # --- 2. spools ---------------------------------------------------------------------
    upper = up()
    sp = []
    R_lip = lambda R: D["y_l"] + math.sqrt(R ** 2 - P.lip_x ** 2)   # spool centre on the lips
    for Dd in (P.spool_d_min, 200.0, 203.0, 206.5, P.spool_d_max):
        R = Dd / 2
        for W in (60.0, P.spool_w_ref, 75.0, P.spool_w_max):
            yc_lip = R_lip(R)
            yc_back = D["y_rear_in"] - R
            res = dict(D=Dd, W=W, yc_on_lips=yc_lip, yc_pushed_back=yc_back,
                       play_y=yc_back - yc_lip, protrusion_front=-(yc_lip - R),
                       side_clear=a - R)
            for tag, yc in (("lips", yc_lip), ("back", yc_back)):
                S = spool_envelope(Dd, W, yc, P.floor_d + 0.02)
                res[f"int_module_{tag}"] = inter(S, M)
                res[f"int_upper_{tag}"] = inter(S, upper)
            res["top_gap"] = H - (P.floor_d + W)
            sp.append(res)
    out["spools"] = sp

    # removal: largest spool, pushed back, tilted about its rear bottom edge until its rim
    # clears the lip tops, then slid forward out of the module - check it misses the module above
    R = P.spool_d_max / 2
    W = P.spool_w_max
    yc = D["y_rear_in"] - R
    piv_y, piv_z = yc + R, P.floor_d
    lip_contact_y = yc - math.sqrt(R ** 2 - P.lip_x ** 2)
    th = math.asin((P.lip_h + 0.5) / (piv_y - lip_contact_y))
    import manifold3d as m3
    S0 = spool_envelope(2 * R, W, yc, P.floor_d + 0.02)
    worst = 0.0
    for dy in np.linspace(0, -(R * 2 + 30), 30):
        S = S0.translate((0, -piv_y, -piv_z)).rotate((-math.degrees(th), 0, 0)).translate((0, piv_y + dy, piv_z))
        worst = max(worst, inter(S, upper))
    top_rise = W * math.cos(th) + 2 * R * math.sin(th) - W
    out["removal"] = dict(tilt_deg=math.degrees(th), top_edge_rise_mm=top_rise,
                          gap_to_module_above_while_tilted=P.top_clear - top_rise,
                          max_interference_with_module_above_mm3=worst)
    log(f"  removal tilt {math.degrees(th):.2f} deg, top rises {top_rise:.1f} mm, "
        f"interference with module above {worst:.3f} mm3")

    out["containment"] = spool_containment(P, M, log)
    out["assembly"] = validate_assembly(P, M, 4, log)

    # --- 3. printability on the mesh ---------------------------------------------------
    out["print"] = printability(mesh, P)
    return out


def spool_containment(P: Params, M, log=print):
    """How far each spool can slide sideways before the frame stops it, and whether it is still
    standing on the support ring there (so it cannot drop off the floor or out through a side)."""
    D = P.d()
    inter = lambda A, B: mvol(A ^ B)
    out = []
    for Dd in (P.spool_d_min, P.spool_d_max):
        R = Dd / 2
        for W in (60.0, P.spool_w_max):
            for tag, yc in (("lips", D["y_l"] + math.sqrt(R ** 2 - P.lip_x ** 2)), ("back", D["y_rear_in"] - R)):
                S = spool_envelope(Dd, W, yc, P.floor_d + 0.02)
                lo, hi = 0.0, 40.0
                if inter(S.translate((hi, 0, 0)), M) < 1e-3:
                    shift = None                         # not stopped within 40 mm
                else:
                    for _ in range(16):
                        mid = (lo + hi) / 2
                        if inter(S.translate((mid, 0, 0)), M) > 1e-3:
                            hi = mid
                        else:
                            lo = mid
                    shift = (lo + hi) / 2
                    hit = mbox(S.translate((hi + 0.3, 0, 0)) ^ M)
                off = math.hypot(shift or 40.0, yc - D["y_mid"])
                out.append(dict(D=Dd, W=W, at=tag, side_shift_mm=shift,
                                stopped_by_x=(hit[0], hit[3]) if shift is not None else None,
                                stopped_at_z=(hit[2], hit[5]) if shift is not None else None,
                                ring_covered_margin_mm=R - off - (P.ring_r + P.ring_w / 2)))
    worst = max((o["side_shift_mm"] or 99) for o in out)
    log(f"  spool containment: largest sideways shift before contact {worst:.1f} mm")
    return out


def validate_assembly(P: Params, M, n=4, log=print):
    """Build an n-module tower the way a user does: module k is lowered at the drop offset onto
    modules 0..k-1 (each already holding a spool), slid back until it clicks, then gets its own
    spool. Every step is checked against everything already in place."""
    import numpy as np
    D = P.d()
    H, s = D["H"], D["s_nom"]
    inter = lambda A, B: mvol(A ^ B)
    R_lip = lambda R: D["y_l"] + math.sqrt(R ** 2 - P.lip_x ** 2)
    spec = [(P.spool_d_max, P.spool_w_max, "lips"), (P.spool_d_min, 60.0, "back"),
            (200.0, P.spool_w_ref, "lips"), (206.5, 75.0, "back")]
    mods, spools, steps = [], [], []
    for k in range(n):
        mk = lambda dy=0.0, dz=0.0: M.translate((0, dy, k * H + dz))
        step = dict(module=k)
        if mods:
            below = mods[0]
            for X in mods[1:] + spools:
                below = below + X
            step["drop_max_mm3"] = max(inter(below, mk(-s, dz)) for dz in np.linspace(14, 0, 15))
            slide = [(float(dy), inter(below, mk(dy))) for dy in np.linspace(-s, 0, 23)]
            step["slide_max_mm3"] = max(v for _, v in slide)
            dyw = max(slide, key=lambda t: t[1])[0]
            bb = mbox(below ^ mk(dyw)) if step["slide_max_mm3"] > 1e-3 else None
            # the only contact allowed while sliding: the click nubs of module k on the posts of k-1
            step["slide_contact_bbox"] = bb
            step["slide_contact_is_click_only"] = bb is None or (
                min(abs(bb[0]), abs(bb[3])) > D["a"] and bb[1] > D["y_mid"] - 15 and bb[4] < D["y_mid"] + 25
                and bb[2] > k * H - 1 and bb[5] < k * H + P.det_post_h + 1)
            step["locked_mm3"] = inter(below, mk())
            step["bears_on_module_below"] = inter(mods[-1], mk(dz=-0.05)) > 0.01   # seated, not floating
        mods.append(mk())
        Dd, W, at = spec[k % len(spec)]
        yc = R_lip(Dd / 2) if at == "lips" else D["y_rear_in"] - Dd / 2
        sp = spool_envelope(Dd, W, yc, k * H + P.floor_d + 0.02)
        step["spool"] = f"{Dd:g} x {W:g} on the {at}"
        step["spool_load_mm3"] = max(inter(sp, X) for X in mods)
        spools.append(sp)
        steps.append(step)
    # the finished tower: every pair of bodies
    worst = 0.0
    for i, A in enumerate(mods):
        for B in mods[i + 1:] + spools:
            worst = max(worst, inter(A, B))
    tower = mods[0]
    for X in mods[1:]:
        tower = tower + X
    bb = mbox(tower)
    out = dict(n=n, steps=steps, final_worst_mm3=worst,
               tower_size_mm=(bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]))
    log(f"  assembly of {n}: worst drop {max(t.get('drop_max_mm3', 0) for t in steps):.4f} mm3, "
        f"final worst {worst:.4f} mm3, tower {out['tower_size_mm'][2]:.1f} mm tall")
    return out


def validate_coupons(P: Params, coupons):
    """Same stacking measurements as the module, on each fit coupon pair (A below, B on top)."""
    import numpy as np
    D = P.d()
    out = {}
    for tag, (A, B) in coupons.items():
        MA, MB = to_manifold(to_mesh(A, 0.02, 0.2)), to_manifold(to_mesh(B, 0.02, 0.2))
        hA = A.bounding_box().max.Z - P.key_h
        up = lambda dx=0.0, dy=0.0, dz=0.0: MB.translate((dx, dy, hA + dz))
        inter = lambda X, Y: mvol(X ^ Y)

        def play(f, hi):
            lo = 0.0
            for _ in range(16):
                mid = (lo + hi) / 2
                if inter(MA, f(mid)) > 1e-4:
                    hi = mid
                else:
                    lo = mid
            return (lo + hi) / 2
        out[tag] = dict(
            key_clear=P.key_clear + {"tight": -0.1, "std": 0.0, "loose": 0.1}[tag],
            locked_mm3=inter(MA, up()),
            drop_mm3=max(inter(MA, up(dy=-D["s_nom"], dz=z)) for z in np.linspace(8, 0, 17)),
            slide_max_mm3=max(inter(MA, up(dy=dy)) for dy in np.linspace(-D["s_nom"], 0, 24)),
            uplift_mm=play(lambda d: up(dz=d), 3.0), lateral_mm=play(lambda d: up(dx=d), 2.0),
            fwd_before_click_mm=play(lambda d: up(dy=-d), 3.0), back_mm=play(lambda d: up(dy=d), 2.0),
            solids=(len(A.solids()), len(B.solids())))
    return out


def printability(mesh, P, overhang_deg=45.0):
    import numpy as np
    n = mesh.face_normals
    cz = mesh.triangles_center[:, 2]
    area = mesh.area_faces
    down = n[:, 2] < -math.sin(math.radians(90 - overhang_deg)) - 1e-3   # steeper than 45 from vertical
    on_bed = cz < 0.05
    horiz = n[:, 2] < -0.999
    res = {}
    # the debossed wordmark on the rail outer faces: its pockets are text_depth deep, so their
    # sloped roofs are 0.5 mm ledges (one extrusion line); counted separately, not hidden
    D = P.d()
    xo = D["a"] + P.rail_t
    ax = np.abs(mesh.triangles_center[:, 0])
    in_text = (ax > xo - P.text_depth - 0.05) & (ax < xo + 1e-3) & (cz < P.floor_d)
    # sloped overhangs (not horizontal, not bed, not in the text pockets): must be empty
    sloped_all = down & ~horiz & ~on_bed
    res["text_pocket_overhang_area_mm2"] = float(area[sloped_all & in_text].sum())
    sloped = sloped_all & ~in_text
    res["sloped_overhang_area_mm2"] = float(area[sloped].sum())
    if sloped.any():
        sub = mesh.submesh([np.nonzero(sloped)[0]], append=True)
        res["sloped_overhang_bbox"] = [list(map(float, sub.bounds[0])), list(map(float, sub.bounds[1]))]
        # worst angle from vertical
        res["worst_overhang_from_vertical_deg"] = float(np.degrees(np.arccos(-n[sloped, 2].min())) * 0 +
                                                       90 - np.degrees(np.arcsin(-n[sloped, 2].min())))
    # horizontal down-facing faces off the bed = bridges; report their spans
    br = horiz & ~on_bed
    spans = []
    if br.any():
        sub = mesh.submesh([np.nonzero(br)[0]], append=True)
        for c in sub.split(only_watertight=False):
            ext = c.extents
            spans.append(dict(z=float(c.bounds[0][2]), span=float(min(ext[0], ext[1])),
                              length=float(max(ext[0], ext[1])), area=float(c.area)))
    spans.sort(key=lambda d: -d["span"])
    res["bridges"] = spans[:12]
    res["bridge_count"] = len(spans)
    res["max_bridge_span_mm"] = spans[0]["span"] if spans else 0.0
    # steepest non-bed downward face overall, excluding horizontal bridges
    nz = n[:, 2]
    mask = (nz < -1e-3) & ~horiz & ~on_bed
    res["steepest_sloped_face_from_vertical_deg"] = float(np.degrees(np.arcsin(-nz[mask].min()))) if mask.any() else 0.0
    # wall thickness by inward rays
    pts, fi = __import__("trimesh").sample.sample_surface(mesh, 20000, seed=3)
    dirs = -mesh.face_normals[fi]
    locs, idx, _ = mesh.ray.intersects_location(pts + dirs * 1e-3, dirs, multiple_hits=False)
    d = np.linalg.norm(locs - pts[idx], axis=1) if len(locs) else np.array([0.0])
    res["wall_p0_5"] = float(np.percentile(d, 0.5))
    res["wall_p2"] = float(np.percentile(d, 2))
    res["wall_median"] = float(np.median(d))
    # thin spots: where are walls < 1.2 mm?
    thin = d < 1.15
    if thin.any():
        tp = pts[idx][thin]
        res["thin_points"] = int(thin.sum())
        res["thin_bbox"] = [list(map(float, tp.min(0))), list(map(float, tp.max(0)))]
    # bed contact area
    res["bed_contact_mm2"] = float(area[on_bed & (nz < -0.999)].sum())
    return res


# ======================================================================================
# mechanics (hand calculations, documented in ENGINEERING.md)
# ======================================================================================
# slicer estimates for the module (PrusaSlicer 2.7 with a Bambu-like 0.2 mm profile: 2 walls,
# 15 % grid, 5 top / 3 bottom layers, PLA 1.24 g/cm3). Update after re-slicing.
MODULE_MASS_KG = 0.110
PRINT_TIME_NOTE = "≈4 h 10 min (slicer estimate)"


def mechanics(P: Params, det_info, n_modules=(1, 4, 6, 8, 10), E=2400.0):
    D = P.d()
    out = {}
    # detent arm: cantilever, load at the nub peak
    # the post meets the nub det_clear off the arm face, so the arm deflects det_interf - det_clear
    t, h, L = P.det_arm_t, P.det_post_h + P.apex_relief + 0.4, P.det_arm_reach
    d = P.det_interf - P.det_clear
    I = h * t ** 3 / 12
    F = 3 * E * I * d / L ** 3
    strain = 3 * t * d / (2 * L ** 2)
    mu = 0.3

    def push(deg):          # force along the slide to ride a ramp against the arm (wedge + friction)
        tn = math.tan(math.radians(deg))
        return F * (tn + mu) / (1 - mu * tn)
    arms = det_info[1].get("arms", 1)        # arms per side: the fork squeezes the post from both sides
    out["detent"] = dict(arm_t=t, arm_h=h, reach=L, deflection=d, spring_force_N=F, arms_per_side=arms,
                         peak_strain_pct=strain * 100, hold_per_arm_N=push(P.det_ramp_hold),
                         hold_per_side_N=arms * push(P.det_ramp_hold),
                         hold_total_N=2 * arms * push(P.det_ramp_hold),
                         entry_per_side_N=arms * push(P.det_ramp_entry),
                         entry_total_N=2 * arms * push(P.det_ramp_entry),
                         net_side_force_on_post_N=0.0 if arms == 2 else F, mu=mu, E_MPa=E)
    # key: uplift capacity per key, shear of the two keyway lips (layer-direction shear)
    lip = (P.pillar_x - P.key_b1 - 2 * P.key_clear) / 2
    tau = 8.0   # MPa, conservative interlayer shear for PLA
    out["key"] = dict(lip_min_mm=lip, uplift_per_key_N=2 * P.key_len * lip * tau,
                      flank_deg=math.degrees(math.atan((P.key_b1 - P.key_b0) / 2 / (P.key_h - P.key_top_chamfer))),
                      engagement_per_side_mm=(P.key_b1 - P.key_b0) / 2 - P.key_clear)
    # tip-over: rigid tower on its own footprint (no base yet), horizontal push at the top.
    # Module mass from the slicer estimate; spool 1.25 kg (1 kg filament + a plastic spool).
    # Forward: the spools sit forward of the module centre (on the lips), which shortens the
    # lever about the front edge; the 200 mm spool's centre on the lips is used.
    m_mod, m_sp = MODULE_MASS_KG, 1.25
    yc = D["y_l"] + math.sqrt(100.0 ** 2 - P.lip_x ** 2)
    lever_front = (m_mod * D["y_mid"] + m_sp * yc) / (m_mod + m_sp)
    tip = []
    for n in n_modules:
        Wt = n * (m_mod + m_sp) * 9.81
        Ht = n * D["H"]
        for axis, lever in (("side", D["W"] / 2), ("front", lever_front)):
            tip.append(dict(n=n, axis=axis, height_mm=Ht, lever_mm=lever, push_at_top_N=Wt * lever / Ht))
    out["tip"] = tip
    # pulling a spool straight out without lifting it: its rim rides up the 45 deg lips. Upper
    # bound: the whole spool weight on the ramp; typical: half (it pivots on its rear edge).
    # The pull reaches the joint under that module, where the clicks and the friction from the
    # weight on the joint resist. Worst case: the top module (nothing above it).
    g = 9.81
    tl = math.tan(math.radians(P.lip_ramp_deg))
    ramp = (tl + mu) / (1 - mu * tl)
    pull_typ = 0.5 * m_sp * g * ramp + mu * 0.5 * m_sp * g
    pull_max = m_sp * g * ramp
    hold_top = out["detent"]["hold_total_N"] + mu * (m_mod + m_sp) * g
    out["spool_pull"] = dict(pull_typical_N=pull_typ, pull_upper_bound_N=pull_max,
                             top_module_resists_N=hold_top,
                             margin_upper_bound=hold_top / pull_max,
                             note="hand calculation, mu = 0.3 PLA on PLA; needs a physical test")
    out["tip_note"] = ("Push needed at the top is the same for any number of full modules (weight and "
                       "height both scale with n); what grows with height is how easily the top gets "
                       "pushed or pulled. Empty upper modules lower it.")
    return out


# ======================================================================================
# export
# ======================================================================================
GRAPHITE = (0.17, 0.18, 0.20)
ORANGE = (1.0, 0.42, 0.05)


def export_all(P: Params, module, coupons, outdir: Path, log=print):
    stl, step, mf = outdir / "stl", outdir / "step", outdir / "3mf"
    for d in (stl, step, mf):
        d.mkdir(parents=True, exist_ok=True)
    D = P.d()
    items = {"T001_M1_spool_module": module}
    for tag, (A, B) in coupons.items():
        items[f"T001_T_coupon_A_key"] = A
        items[f"T001_T_coupon_B_keyway_{tag}"] = B
    for name, s in items.items():
        bb = s.bounding_box()
        s = Pos(0, 0, -bb.min.Z) * s
        export_stl(s, str(stl / f"{name}.stl"), tolerance=P.stl_tol, angular_tolerance=P.stl_ang)
        export_step(s, str(step / f"{name}.step"))
    # two-module stack, locked (for CAD import / checking)
    up = Pos(0, 0, D["H"]) * module
    export_step(Compound(children=[module, up]), str(step / "T001_check_two_module_stack.step"))

    def plate(fname, entries):
        m = Mesher()
        for i, (shape, color, x, y) in enumerate(entries):
            bb = shape.bounding_box()
            s = Pos(x - (bb.min.X + bb.max.X) / 2, y - (bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * shape
            s.color = Color(*color)
            s.label = f"part{i}"
            m.add_shape(s, linear_deflection=P.stl_tol, angular_deflection=P.stl_ang)
        m.write(str(mf / fname))
    plate("T001_M1_spool_module.3mf", [(module, GRAPHITE, 128, 128)])
    A = coupons["std"][0]
    plate("T001_T_fit_coupon_set.3mf",
          [(A, GRAPHITE, 60, 90), (A, GRAPHITE, 100, 90), (A, GRAPHITE, 140, 90),
           (coupons["tight"][1], ORANGE, 60, 150), (coupons["std"][1], ORANGE, 100, 150),
           (coupons["loose"][1], ORANGE, 140, 150)])
    log("  exported STL / STEP / 3MF")


# ======================================================================================
# report
# ======================================================================================
def write_report(P: Params, rep, path: Path):
    D = P.d()
    L = []
    w = L.append
    checks = rep["checks"]
    w("# TOWER 001 · M1 spool module · CAD validation report\n")
    w(f"Generated by `tower001.py` on {time.strftime('%Y-%m-%d %H:%M')}. Every number below is measured on")
    w("the exported geometry (manifold booleans on the tessellated solid, ray casts on the STL) or")
    w("computed from the parameters. Nothing here has been printed yet.\n")
    w(f"**Result: {sum(c[1] for c in checks)} of {len(checks)} checks pass.**\n")
    w("| Check | Result | Detail |\n|---|---|---|")
    for name, ok, det in checks:
        w(f"| {name} | {'PASS' if ok else '**FAIL**'} | {det} |")
    w("\n## Key dimensions\n")
    w("| | mm |\n|---|---|")
    for k in ("W", "D", "H", "a", "y_mid", "s_nom"):
        w(f"| {k} | {D[k]:.2f} |")
    w(f"| print height incl. keys | {D['H'] + P.key_h:.2f} |")
    w("\n## Spool matrix (diameter x width)\n")
    w("| Spool | Side clearance | Front play | Rim protrudes | Gap to module above | Interference |")
    w("|---|---|---|---|---|---|")
    for s in rep["validation"]["spools"]:
        intr = max(s["int_module_lips"], s["int_module_back"], s["int_upper_lips"], s["int_upper_back"])
        w(f"| {s['D']:g} x {s['W']:g} | {s['side_clear']:.1f} | {s['play_y']:.1f} | "
          f"{s['protrusion_front']:.1f} | {s['top_gap']:.1f} | {intr:.3f} mm3 |")
    v = rep["validation"]
    w("\n## Stacking connection\n")
    st = v["stack"]
    for k in ("locked_interference_mm3", "drop_offset_mm", "drop_window_range_mm",
              "drop_path_max_interference_mm3", "uplift_play_mm", "lateral_play_mm",
              "free_forward_before_click_mm", "free_backward_mm", "slide_interference_bbox"):
        if k in st:
            w(f"- `{k}`: {st[k]}")
    w("\nSlide from the drop position to locked (offset of the upper module in y, interference volume):\n")
    w("```")
    for dy, vv in st["slide_profile"][::4]:
        w(f"  dy = {dy:6.2f} mm   interference = {vv:7.3f} mm3")
    w("```")
    w("\n## Printability (print orientation as exported)\n")
    pr = v["print"]
    for k, val in pr.items():
        if k == "bridges":
            continue
        w(f"- `{k}`: {val}")
    w("\nBridges (horizontal down-facing faces off the bed), widest first:\n")
    w("| z | span | length | area |\n|---|---|---|---|")
    for b in pr["bridges"]:
        w(f"| {b['z']:.2f} | {b['span']:.2f} | {b['length']:.2f} | {b['area']:.1f} |")
    cp = rep.get("coupons", {})
    if cp:
        w("\n## Fit coupons (rear-pillar joint: stop wall, dovetail run, drop window, click)\n")
        w("| Coupon | key_clear | Locked | Drop path | Lift to bear | Side play | Free before click | Past the stop |")
        w("|---|---|---|---|---|---|---|---|")
        for k, c in cp.items():
            w(f"| B {k} | {c['key_clear']:.2f} | {c['locked_mm3']:.3f} mm3 | {c['drop_mm3']:.3f} mm3 | "
              f"{c['uplift_mm']:.2f} | {c['lateral_mm']:.2f} | {c['fwd_before_click_mm']:.2f} | {c['back_mm']:.2f} |")
    w("\n## Mechanics (hand calculations)\n")
    me = rep["mechanics"]
    w("```")
    w(json.dumps({k: v for k, v in me.items() if k != "tip"}, indent=2))
    w("```")
    w("\nPush at the top that tips a free-standing tower (rigid, own footprint, full spools):\n")
    w("| Modules | Height mm | Sideways N | Forward N |\n|---|---|---|---|")
    tips = me["tip"]
    for n in sorted({t["n"] for t in tips}):
        sd = [t for t in tips if t["n"] == n and t["axis"] == "side"][0]
        fw = [t for t in tips if t["n"] == n and t["axis"] == "front"][0]
        w(f"| {n} | {sd['height_mm']:.0f} | {sd['push_at_top_N']:.1f} | {fw['push_at_top_N']:.1f} |")
    w("\n## Parameters\n")
    w("```json")
    w(json.dumps(dataclasses.asdict(P), indent=1))
    w("```")
    path.write_text("\n".join(L) + "\n")


def build_checks(P: Params, rep):
    D = P.d()
    v = rep["validation"]
    st, pr, sp = v["stack"], v["print"], v["spools"]
    C = []
    m = v["mesh"]
    C.append(("Mesh watertight, one body, consistent winding",
              m["watertight"] and m["bodies"] == 1 and m["winding"],
              f"watertight={m['watertight']}, bodies={m['bodies']}, volume {m['volume_cm3']:.1f} cm3"))
    bb = v["bbox"]
    C.append(("Fits a 256 x 256 x 256 plate (A1, P1S, X1C, P2S) with 5 mm margin",
              bb["x"] <= 246 and bb["y"] <= 246 and bb["z"] <= 256,
              f"{bb['x']:.1f} x {bb['y']:.1f} x {bb['z']:.1f} mm"))
    C.append(("Fits the H2C (300 x 320 x 325 using both nozzles)",
              bb["x"] <= 300 and bb["y"] <= 320 and bb["z"] <= 320, "yes" if bb["x"] <= 300 else "no"))
    C.append(("Two modules locked: no interference", st["locked_interference_mm3"] < 0.01,
              f"{st['locked_interference_mm3']:.4f} mm3"))
    C.append(("Upper module lowers straight down at the drop offset", st["drop_path_max_interference_mm3"] < 0.01,
              f"offset {st['drop_offset_mm']:.2f} mm (window {st['drop_window_range_mm'][0]:.2f}-{st['drop_window_range_mm'][1]:.2f})"))
    slide_bbox = st.get("slide_interference_bbox")
    det = rep["det_info"]
    ok_slide = True
    detail = "no interference"
    if slide_bbox:
        # interference must sit inside the detent zone of the upper module (rail, near y_mid)
        x0, y0, z0, x1, y1, z1 = slide_bbox
        zone_ok = (min(abs(x0), abs(x1)) > D["a"]) and (y0 > D["y_mid"] - 15) and (y1 < D["y_mid"] + 25) \
                  and (z0 > D["H"] - 1)
        ok_slide = zone_ok
        detail = f"only at the detent nubs (bbox x {x0:.1f}..{x1:.1f}, y {y0:.1f}..{y1:.1f}, z {z0:.1f}..{z1:.1f})" \
            if zone_ok else f"UNEXPECTED interference bbox {slide_bbox}"
    C.append(("Slide to lock: the only contact is the detent click", ok_slide, detail))
    C.append(("Locked module cannot lift off (keys hook)", st["uplift_play_mm"] is not None and st["uplift_play_mm"] < 1.0,
              f"uplift play {st['uplift_play_mm']:.2f} mm, then the dovetails bear" if st["uplift_play_mm"] else "NOT HELD"))
    C.append(("Lateral play at the keys <= 0.35 mm", st["lateral_play_mm"] <= 0.35,
              f"{st['lateral_play_mm']:.2f} mm"))
    C.append(("Hard stop going back (no free travel past locked)", st["free_backward_mm"] < 0.05,
              f"{st['free_backward_mm']:.3f} mm"))
    C.append(("Detent engages within 0.5 mm of locked", st["free_forward_before_click_mm"] < 0.5,
              f"{st['free_forward_before_click_mm']:.2f} mm of free play before the click"))
    worst_int = max(max(s["int_module_lips"], s["int_module_back"], s["int_upper_lips"], s["int_upper_back"]) for s in sp)
    C.append(("Spools 194-210 dia x 60-78 wide: no interference (module or the one above)", worst_int < 0.01,
              f"worst {worst_int:.4f} mm3 over {len(sp)} cases"))
    retained = all(s["play_y"] >= 0 and s["D"] / 2 > P.lip_x + 5 for s in sp)
    C.append(("Every spool is held by the lips (rim bears on lips before leaving)", retained,
              f"rim protrudes {min(s['protrusion_front'] for s in sp):.1f}-{max(s['protrusion_front'] for s in sp):.1f} mm when pulled to the lips"))
    ct = v["containment"]
    ok = all(c["side_shift_mm"] is not None and c["side_shift_mm"] < 20 and c["ring_covered_margin_mm"] > 0
             for c in ct)
    C.append(("Spools cannot slide out sideways: the A-frames stop them while they still stand on the ring", ok,
              f"sideways travel before contact {min(c['side_shift_mm'] or 99 for c in ct):.1f}-"
              f"{max(c['side_shift_mm'] or 99 for c in ct):.1f} mm; ring still covered by "
              f">= {min(c['ring_covered_margin_mm'] for c in ct):.0f} mm"))
    asm = v["assembly"]
    st4 = asm["steps"][1:]
    ok = all(t["drop_max_mm3"] < 0.01 and t["locked_mm3"] < 0.01 and t["slide_contact_is_click_only"]
             and t["bears_on_module_below"] for t in st4) and all(t["spool_load_mm3"] < 0.01 for t in asm["steps"])
    C.append((f"{asm['n']} modules assemble in order (drop, slide, click) with a spool in each one below", ok,
              f"worst drop {max(t['drop_max_mm3'] for t in st4):.4f} mm3, worst locked "
              f"{max(t['locked_mm3'] for t in st4):.4f} mm3, slide contact only at the clicks: "
              f"{all(t['slide_contact_is_click_only'] for t in st4)}"))
    C.append((f"Finished {asm['n']}-module tower with {asm['n']} spools: no two bodies overlap",
              asm["final_worst_mm3"] < 0.01,
              f"worst pair {asm['final_worst_mm3']:.4f} mm3 over every module and spool pair; "
              f"{asm['tower_size_mm'][0]:.0f} x {asm['tower_size_mm'][1]:.0f} x {asm['tower_size_mm'][2]:.1f} mm"))
    rm = v["removal"]
    C.append(("Widest, largest spool tilts out under the module above", rm["max_interference_with_module_above_mm3"] < 0.01,
              f"tilt {rm['tilt_deg']:.2f} deg, gap left {rm['gap_to_module_above_while_tilted']:.1f} mm"))
    C.append(("No sloped overhang steeper than 45 deg from vertical (outside the 0.5 mm text pockets)",
              pr["sloped_overhang_area_mm2"] < 1.0,
              f"area beyond 45: {pr['sloped_overhang_area_mm2']:.2f} mm2; inside the debossed wordmark "
              f"(0.5 mm-deep ledges): {pr['text_pocket_overhang_area_mm2']:.1f} mm2"))
    C.append(("Every bridge spans <= 10 mm", pr["max_bridge_span_mm"] <= 10.0,
              f"widest {pr['max_bridge_span_mm']:.2f} mm, {pr['bridge_count']} bridge faces"))
    C.append(("Walls >= 1.2 mm (0.5th percentile of ray samples)", pr["wall_p0_5"] >= 1.15,
              f"p0.5 {pr['wall_p0_5']:.2f} mm, p2 {pr['wall_p2']:.2f} mm, median {pr['wall_median']:.2f} mm"))
    me = rep["mechanics"]
    C.append(("Detent arm strain <= 1.5 % (PLA yields near 2.5 %)", me["detent"]["peak_strain_pct"] <= 1.5,
              f"{me['detent']['peak_strain_pct']:.2f} %, {me['detent']['arms_per_side']} arms per side, "
              f"calculated hold {me['detent']['hold_total_N']:.0f} N per module"))
    sp_ = me["spool_pull"]
    C.append(("Calc: yanking a spool out does not unclick the top module", sp_["margin_upper_bound"] >= 1.3,
              f"pull {sp_['pull_typical_N']:.0f}-{sp_['pull_upper_bound_N']:.0f} N vs "
              f"{sp_['top_module_resists_N']:.0f} N (hand calc, needs a physical test)"))
    cp = rep.get("coupons", {})
    if cp:
        ok = all(c["locked_mm3"] < 1e-3 and c["drop_mm3"] < 1e-3 and c["back_mm"] < 0.01
                 and c["fwd_before_click_mm"] < 0.5 and c["slide_max_mm3"] > 0.05 and c["solids"] == (1, 1)
                 for c in cp.values())
        C.append(("Fit coupons (-0.1 / 0 / +0.1) reproduce the joint: drop, slide, stop, click, hook", ok,
                  ", ".join(f"{k}: lift {c['uplift_mm']:.2f} / side {c['lateral_mm']:.2f} mm" for k, c in cp.items())))
    C.append(("Design checks in Params.check()", not rep["param_msgs"], "; ".join(rep["param_msgs"]) or "none"))
    return C


# ======================================================================================
def parse_overrides(P: Params, sets, json_path):
    fields = {f.name: f for f in dataclasses.fields(P)}
    if json_path:
        for k, v in json.loads(Path(json_path).read_text()).items():
            if k not in fields:
                raise SystemExit(f"unknown parameter {k}")
            setattr(P, k, v)
    for s in sets or []:
        k, v = s.split("=", 1)
        if k not in fields:
            raise SystemExit(f"unknown parameter {k}")
        t = type(getattr(P, k))
        setattr(P, k, t(v) if t is not str else v)
    return P


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", action="append", help="override a parameter: name=value")
    ap.add_argument("--params", help="JSON file of parameter overrides")
    ap.add_argument("--quick", action="store_true", help="build and export only")
    ap.add_argument("--out", default=str(HERE / "models"))
    args = ap.parse_args()
    P = parse_overrides(Params(), args.set, args.params)
    msgs = P.check()
    for m in msgs:
        print("PARAM CHECK:", m)
    D = P.d()
    print(f"TOWER 001 M1: {D['W']:.1f} x {D['D']:.1f} x {D['H']:.1f} mm (+{P.key_h} keys)")
    module, info = make_module(P)
    coupons = {}
    for tag, dc in (("tight", -0.1), ("std", 0.0), ("loose", 0.1)):
        A, B, _ = make_coupon(P, dc)
        coupons[tag] = (A, B)
    out = Path(args.out)
    export_all(P, module, coupons, out)
    if args.quick:
        return
    rep = {"param_msgs": msgs, "det_info": info["det"]}
    rep["validation"] = validate(P, module)
    rep["coupons"] = validate_coupons(P, coupons)
    rep["mechanics"] = mechanics(P, info["det"])
    rep["checks"] = build_checks(P, rep)
    (out / "T001_validation.json").write_text(json.dumps(
        {k: v for k, v in rep.items() if k != "det_info"}, indent=1, default=str))
    write_report(P, rep, out / "T001_validation_report.md")
    n_ok = sum(c[1] for c in rep["checks"])
    print(f"checks: {n_ok}/{len(rep['checks'])} pass")
    for name, ok, det in rep["checks"]:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {det}")


if __name__ == "__main__":
    main()
