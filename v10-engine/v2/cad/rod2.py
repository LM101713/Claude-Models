"""09U rod + 09C cap: the con-rod that clamps round its bearing instead of being pressed onto it.

    python3.13 v2/cad/rod2.py          # builds, exports STL + STEP, writes parts/reg/rod2.json

Same length, bearing and bushing as cad/rods_pistons.conrod(), so it also runs on engine #1's crank. New:
split at the bearing centre, cap held by 2 socket head screws from the cap side.

How the clamp works:
  * rod and cap MEET at the split (hard stop). The screws can be done up snug and the bearing never
    feels more than the crush ribs.
  * 4 short ribs at 45 deg to the rod hold the bearing. At 45 deg all four are squeezed the same, so the
    thin outer ring stays round (ribs in line with the screws would press it oval, 12 times worse).
  * the cap has two ears of different height that hug the rod's sides: they line it up across (Y), and it
    only closes one way round. The screws, a close fit in the cap's holes, line it up sideways (X).
  * a thin lip on the rod's flat side stops on the side of the bearing's outer ring: push the rod towards its
    flute until it stops, and it sits right on the bearing. Without it the rod could be clamped rubbing on
    the crank web. The lip faces the other rod of the same crankpin (1.5 mm of room; at the web 0.75). Its inner
    edge is a stair of 3 layers: a rod that comes down up to 0.4 mm off slides beside the bearing by itself.
  * is the cap home? On the bench, colour the rod's two joint faces with a red felt pen. In the engine look at the flute
    side, past the round end of the crank web: the joint runs between the points of the two triangles, and a cap that is
    only 0.2 mm open shows a red line there. The line above the ears is no sign: it always stays 0.15 mm open, so that the
    faces of the joint meet first. Straight from below neither can be seen.
For the test print:
  09U_nut  the runner-up: steel nuts in the rod instead of threads in the plastic. It takes the same cap and
           screws, and has engine #1's small end, so one print compares both ideas.
  T16      ladder: 5 widths of the thread hole and 3 bushing seats, in the rod's own thickness and layers, and a real
           big end with lip and ears: one cap 09C, a bearing and 2 screws go on it.

Local frame (spec.py): bearing centre at the origin, small end +Z, +X = flute = the side that prints facing
up and looks at the crank web. All 8 sets of rod + piston are the same: on bank B (front rods) the flute
looks forward, on bank A (rear rods) backward.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402  (also puts cad/ and the repo folder on the path)

import cadquery as cq  # noqa: E402
import trimesh  # noqa: E402
from common import C, box, crush_x, cyl_x, cyl_z, polar, safe_clean  # noqa: E402

# ---------------------------------------------------------------------------
# Numbers. Shared ones come from spec.py; the ones marked OWN differ from it (reason beside them)
# ---------------------------------------------------------------------------
L = S.ROD_L
LAYER, FIRST = C.LAYER["rod"], 0.20
LIP_R = (6.0, 6.2, 6.4)            # stop lip: inner radius of its 3 layers, from the bed up. Only over the bearing's outer ring (13
                                   # outside, about 11.7 inside). Steps of 0.2 a layer meet the ring's rounded corner on a slope: from
                                   # up to 0.4 mm off it slides home (one step of 0.32: 0.2 mm, and then it stood on top of the ring).
                                   # A top step of 6.6 would not touch the ring at all: the rod would stop on the next one, 0.12 off
LIP_T = FIRST + LAYER * (len(LIP_R) - 1)   # 0.44
BACK = -S.ROD_T / 2 - LIP_T        # -2.94: flat side = print bed. The lip lies on the bearing's side, as when the rod is pushed home:
                                   # 0.62 to the other rod. OWN: the rod is 5.36 thick (43 layers), the bearing 5.00
FRONT = BACK + FIRST + LAYER * 43  # +2.42: flute side, 0.08 behind the bearing's: 0.83 to the crank web
MID = (FRONT + BACK) / 2           # -0.26: screws and small-end bushing sit in the middle of the thickness
BED = 0.4                          # chamfer on every edge that prints on the bed (first-layer squish)
SEAT, BOTTOM = S.ROD_CAP_SEAT, S.ROD_CAP_BOTTOM
BOLT_Y = S.ROD_BOLT_Y              # 9.25: the walls between screw and bearing go from 0.6 to 1.1 mm (cap) and
                                   # 0.95 to 1.45 mm (rod), the neck beside the screw head from 1.0 to 1.5 mm

# big end: bearing seat
BORE_R = (S.BRG["od"] + S.HOLE + C.CRUSH_RELIEF) / 2   # free of the bearing between the ribs, as engine #1
RIB_R = C.CRUSH_RIB_R              # the same half-round ribs that printed well on engine #1
RIB_L = 1.2                        # rib length along the crank, in the middle: short = little screw force (about 50 N each)
RIB_SQUEEZE = 0.15                 # rib tips this much smaller than the bearing (diameter); engine #1's closed ring: 0.30
RIB_DEG = (45.0, -45.0)            # from the rod axis; the cap has the mirror pair

# sides of the rod and the cap's ears
SIDE_Y = 11.3                      # the rod's sides at the split, between the ears
EAR_T = 1.35                       # ear thickness (3 lines)
EAR_GAP = 0.18                     # ear to rod side: lines the cap up across. Printed about 0.08 is left: goes on by hand (0.12 left 0.02)
EAR_HI, EAR_LO = 3.0, 0.8          # ear heights: +Y (the marked side) and -Y. The wrong way round the cap stands 2.0 mm open
EAR_TOP = 0.15                     # room above the ears, so the split faces always meet first. Both faces of this gap grow the same way
                                   # when a print comes out fat, so it stays; 0.3 looked like a cap that is not home yet
OUT_Y = SIDE_Y + EAR_GAP + EAR_T   # half width of the big end
SHOULDER_Z = 5.0                   # full width up to here ...
NECK_Z, NECK_Y = 11.5, 5.8         # ... and slope into the shank here. Wider, and it comes closer than 0.6 mm to the edge of the
                                   # rod slot in engine #1's crankcase (288 deg after TDC)
HEAD_ROOM = 0.2                    # screw head to the cap's middle block, per side
BLOCK_Y = BOLT_Y - S.M25["head_d"] / 2 - HEAD_ROOM

# screw holes (lying holes, 2.7 mm above the bed)
SCREW_L = S.M25["l"]
TIP_Z = SEAT + SCREW_L             # 5.5
PILOT_W, PILOT_H = S.M25["pilot"], 2.5   # 2.2 across (Y), 2.5 high (X): room for the sagging roof, and the thread presses
                                   # left and right, along the layers, not up and down where it could split them
HOLE_DEEP = 0.7                    # hole deeper than the screw tip
MOUTH = 0.5                        # 45 deg mouth: room for the plastic the thread pushes up, or the faces would not meet
CLEAR_W, CLEAR_H = S.M25["clear"], 2.75  # cap holes: free across, close fit in height (this lines the cap up sideways)
NIB_W, NIB_R, NIB_Z = 2.3, 0.5, (-2.4, -1.2)   # two nibs in the LOW ear's hole leave this much room (2.16 to 2.31 printed): its screw,
                                   # 2.35 to 2.48 thick, is turned past them on the bench and rides in the cap. The tall ear's hole is
                                   # smooth: the cap slides down a 100 mm M2.5 threaded rod there (the handle), whose thread would
                                   # file the nibs away. Its screw goes in last, straight from the screwdriver

# small end
EYE_R = 5.4                        # as wide as the shank, 2.8 mm wall
EYE_GAP = 0.10                     # hole bigger than the bushing between the ribs (diameter, on top of HOLE)
EYE_RIBS, EYE_RIB_L = 3, 0.9       # 3 short ribs instead of engine #1's 8 long ones: the push stays at 20 to 30 N however
EYE_SQUEEZE = 0.12                 # the printer feels; the old seat went from loose to hammer within 0.02 mm
EYE_LEAD = 0.4

# shank, looks and marks
SHANK_Y = EYE_R                    # half width at the small end: a sideways push bends the rod most right there
FLUTE_D = 0.72                     # 6 layers
FLUTE_Z = (18.0, 48.0)             # only the middle of the shank: both ends need their full thickness
FLUTE_RIM = 2.1
MARK_D = 0.36                      # 3 layers
POINT_Y, POINT_W = 10.1, 1.0       # the two triangles on the flute side, half width: they point at the 1.8 mm of the joint that shows past
                                   # the round end of the crank web (r 9.5 about the pin)
LINE_D = 0.5                       # V groove down the outside of the tall ear and the rod above it

# the runner-up: M2.5 square nuts (DIN 562, 5 x 5 x 1.6) in windows through the rod
NUT = dict(af=5.0, t=1.6)
NUT_Z = 3.6                        # underside of the nut; the screw tip then stands 0.3 mm proud of it
NUT_ROOM = 0.2

# T16 ladder
LADDER_HOLE = (2.10, 2.15, 2.20, 2.25, 2.30)     # PILOT_W
LADDER_EYE = (0.06, 0.12, 0.18)                  # EYE_SQUEEZE


# ---------------------------------------------------------------------------
# helpers (piston2.py uses them too)
# ---------------------------------------------------------------------------
def prism(pts, x0, x1):
    """Outline of (y, z) points, extruded along X."""
    return cq.Workplane("YZ").workplane(offset=x0).polyline(pts).close().extrude(x1 - x0).val()


def edges_along(shape, axis, spots, tol=0.05):
    """Straight edges parallel to `axis` ('X' or 'Z') that pass through one of `spots` (their other two coordinates)."""
    out = []
    for e in shape.Edges():
        if e.geomType() != "LINE":
            continue
        a, b = e.startPoint(), e.endPoint()
        d = b - a
        along, p = (abs(d.x), (a.y, a.z)) if axis == "X" else (abs(d.z), (a.x, a.y))
        if along > 0.99 * d.Length and any(abs(p[0] - s[0]) < tol and abs(p[1] - s[1]) < tol for s in spots):
            out.append(e)
    assert out, f"no edge at {spots}"
    return out


def round_corners(shape, corners):
    """corners: (y, z, radius) of edges along X."""
    for y, z, r in corners:
        shape = shape.fillet(r, edges_along(shape, "X", [(y, z)]))
    return shape


def bed_chamfer(shape, axis, at, size=BED, where=lambda p: True):
    """Chamfer the edges that lie in the bed plane (axis 'x' or 'z'); where(middle of the edge) can leave some out."""
    e = []
    for k in shape.Edges():
        b = k.BoundingBox()
        if abs(getattr(b, axis + "min") - at) < 1e-4 and abs(getattr(b, axis + "max") - at) < 1e-4 and where(k.positionAt(0.5)):
            e.append(k)
    return shape.chamfer(size, None, e)


def rib_x(r_tip, deg, length, y=0.0, z=0.0, x=0.0):
    """Half-round crush rib along X, centred at x, whose tip is r_tip from the axis at (y, z)."""
    a, b = polar(r_tip + RIB_R, deg)
    return cyl_x(RIB_R, x - length / 2, x + length / 2, y + a, z + b)


def ring_x(d_in, d_out, w):
    return cyl_x(d_out / 2, -w / 2, w / 2).cut(cyl_x(d_in / 2, -w, w))


def bronze():
    """One 3 x 5 x 4 bushing, axis X, centred, with the small chamfers the real ones have."""
    b = ring_x(S.BUSH["id"], S.BUSH["od"], S.BUSH["l"])
    return b.chamfer(0.2, None, [e for e in b.Edges() if e.geomType() == "CIRCLE"])


def screw_z(d, l, head_d, head_h, key, x, y, seat):
    """Socket head screw standing head down: head below `seat`, tip up."""
    s = cyl_z(d / 2, seat - 0.1, seat + l, x, y).fuse(cyl_z(head_d / 2, seat - head_h, seat, x, y))
    hexagon = cq.Workplane("XY").workplane(offset=seat - head_h - 0.1).center(x, y).polygon(6, key / 0.8660254).extrude(head_h * 0.5 + 0.1).val()
    return s.cut(hexagon)


def save(shape, path):
    """STEP or STL. The meshes for the motion test (parts/local) are a little coarser: 0.03 mm, a third of the triangles."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    how = {} if path.endswith(".step") else dict(tolerance=0.02, angularTolerance=0.15)
    if os.path.dirname(path) == S.LOCAL:
        how = dict(tolerance=0.03, angularTolerance=0.3)
    cq.exporters.export(cq.Workplane().add(shape), path, **how)
    return path


def report(name, shape, path):
    """One line per part: what was built and what its STL is like."""
    m = trimesh.load(path, force="mesh")
    print(f"{name:14s} {shape.Volume() / 1000:6.2f} cm3  {m.extents[0]:6.2f} x {m.extents[1]:6.2f} x {m.extents[2]:6.2f} mm  "
          f"valid {shape.isValid()}, solids {len(shape.Solids())}, watertight {m.is_watertight}, pieces {len(m.split(only_watertight=False))}")
    assert shape.isValid() and len(shape.Solids()) == 1 and m.is_watertight, name


def write_registry(module, parts):
    os.makedirs(S.REG, exist_ok=True)
    with open(os.path.join(S.REG, module + ".json"), "w") as f:
        json.dump(dict(parts=parts), f, indent=1)


# ---------------------------------------------------------------------------
# 09U rod
# ---------------------------------------------------------------------------
def _half_width(z):
    """Half width of the shank between neck and small end."""
    return NECK_Y + (SHANK_Y - NECK_Y) * (z - NECK_Z) / (L - NECK_Z)


def _ear(s):
    return EAR_HI if s > 0 else EAR_LO


def _rod_body():
    """Outline with the notches for the cap's ears, bearing bore cut, no holes yet."""
    def side(s):
        top = _ear(s) + EAR_TOP
        return [(s * SIDE_Y, 0.0), (s * SIDE_Y, top), (s * OUT_Y, top), (s * OUT_Y, SHOULDER_Z), (s * NECK_Y, NECK_Z), (s * SHANK_Y, L)]
    body = safe_clean(prism(side(+1) + side(-1)[::-1], BACK, FRONT).fuse(cyl_x(EYE_R, BACK, FRONT, 0, L)))
    for s in (-1, 1):
        top = _ear(s) + EAR_TOP
        # (the corner above the ear stays sharp: rounded, it would make the line there look wider than it is)
        body = round_corners(body, [(s * NECK_Y, NECK_Z, 4.0), (s * OUT_Y, SHOULDER_Z, 1.5), (s * SIDE_Y, 0.0, 0.5), (s * SIDE_Y, top, 0.4)])
    return body.cut(cyl_x(BORE_R, BACK - 1, FRONT + 1))


def _thread_hole(y, w=PILOT_W):
    r, dx, top = w / 2, (PILOT_H - w) / 2, TIP_Z + HOLE_DEEP
    hole = cyl_z(r, -1.0, top, MID - dx, y).fuse(cyl_z(r, -1.0, top, MID + dx, y)).fuse(box(MID - dx, MID + dx, y - r, y + r, -1.0, top))
    m = PILOT_H / 2 + MOUTH
    return hole.fuse(cq.Solid.makeCone(m + 0.1, m - MOUTH - 0.1, MOUTH + 0.2, cq.Vector(MID, y, -0.1), cq.Vector(0, 0, 1)))


def _nut_window(y):
    """Window for a square nut, open to both faces. One small rib holds the nut until the screw is in."""
    s = 1 if y > 0 else -1
    a = NUT["af"] / 2 + NUT_ROOM / 2
    win = box(BACK - 1, FRONT + 1, y - a, y + a, NUT_Z, NUT_Z + NUT["t"] + NUT_ROOM)
    return win.cut(cyl_x(0.4, -1.0, 1.0, y + s * (a + 0.2), NUT_Z + (NUT["t"] + NUT_ROOM) / 2)).fuse(cyl_z(CLEAR_W / 2, -1.0, TIP_Z + HOLE_DEEP, MID, y))


def _eye(part, y, z, squeeze=EYE_SQUEEZE):
    """Bushing seat at (y, z): free hole, lead-in on both sides, 3 short ribs."""
    r = (S.BUSH["od"] + S.HOLE + EYE_GAP) / 2
    part = part.cut(cyl_x(r, BACK - 1, FRONT + 1, y, z))
    for x, way in ((BACK, 1), (FRONT, -1)):
        part = part.cut(cq.Solid.makeCone(r + EYE_LEAD, r, EYE_LEAD, cq.Vector(x, y, z), cq.Vector(way, 0, 0)))
    for i in range(EYE_RIBS):
        part = part.fuse(rib_x((S.BUSH["od"] - squeeze) / 2, 180.0 + i * 360.0 / EYE_RIBS, EYE_RIB_L, y, z, MID))
    return part


def _old_eye(part):
    """Engine #1's seat: 8 ribs, 3.4 mm long."""
    return part.cut(crush_x(S.BUSH["od"], BACK - 0.01, FRONT + 0.01, 0, L, "bushing_5", entry="both"))


def _flute(rod, text):
    """Shallow pocket in the front face: shows which side is the front. Number on its floor."""
    z0, z1 = FLUTE_Z
    w0, w1 = _half_width(z0) - FLUTE_RIM, _half_width(z1) - FLUTE_RIM
    pocket = prism([(-w0, z0), (w0, z0), (w1, z1), (-w1, z1)], FRONT - FLUTE_D, FRONT + 1)
    rod = rod.cut(round_corners(pocket, [(s * w, z, 0.95 * w) for s in (-1, 1) for w, z in ((w0, z0), (w1, z1))]))
    return _text(rod, text, 4.0, FRONT - FLUTE_D, 0, (z0 + z1) / 2, (0, 0, 1))


def _text(shape, text, size, x, y, z, right):
    """Text cut MARK_D deep into a face that looks to +X; right = reading direction."""
    pl = cq.Plane(origin=(x - MARK_D, y, z), xDir=right, normal=(1, 0, 0))
    return shape.cut(cq.Workplane(pl).text(text, size, MARK_D + 0.1, halign="center", valign="center", kind="bold").val())


def _marks(shape, tip_z, way):
    """Both parts carry the same two marks on the tall-ear side: a triangle in the flute face (points together: between them you
    see whether the joint is shut) and a line down the outside, the one you see from below: which way round, which rod."""
    b = tip_z + way * 1.9
    shape = shape.cut(prism([(POINT_Y, tip_z), (POINT_Y - POINT_W, b), (POINT_Y + POINT_W, b)], FRONT - MARK_D, FRONT + 1))
    w, y = LINE_D, OUT_Y
    groove = cq.Workplane("XY").workplane(offset=-15).polyline([(MID - w - 0.1, y + 0.1), (MID + w + 0.1, y + 0.1), (MID, y - w)]).close().extrude(30).val()
    return shape.cut(groove)


def _lip():
    """Half ring in the bed plane that the bearing's outer ring stops on, its inner edge a stair (one step per layer)."""
    ring = cyl_x(BORE_R + 0.5, BACK, BACK + LIP_T)
    for i, r in enumerate(LIP_R):
        x = BACK + (FIRST + LAYER * (i - 1) if i else -1.0)
        ring = ring.cut(cyl_x(r, x, FRONT))
    return ring.intersect(box(BACK - 1, FRONT, -9, 9, 1.0, 9))


def _big_end(nut=False):
    """Everything at the crank's end (lip, ribs, ears, screws, marks) on the plain outline."""
    r = bed_chamfer(_rod_body(), "x", BACK).fuse(_lip())
    for a in RIB_DEG:
        r = r.fuse(rib_x((S.BRG["od"] - RIB_SQUEEZE) / 2, a, RIB_L))
    for s in (-1, 1):
        r = r.cut((_nut_window if nut else _thread_hole)(s * BOLT_Y))
    return _marks(r, 0.9, +1)


def rod(nut=False):
    r = _big_end(nut)
    return safe_clean(_flute(_old_eye(r) if nut else _eye(r, 0, L), "09N" if nut else "09U"))


# ---------------------------------------------------------------------------
# 09C cap
# ---------------------------------------------------------------------------
def cap():
    y0 = SIDE_Y + EAR_GAP

    def side(s):
        return [(s * y0, 0.0), (s * y0, _ear(s)), (s * OUT_Y, _ear(s)), (s * OUT_Y, SEAT), (s * BLOCK_Y, SEAT), (s * BLOCK_Y, BOTTOM)]
    c = prism(side(+1) + side(-1)[::-1], BACK, FRONT)
    for s in (-1, 1):
        c = round_corners(c, [(s * BLOCK_Y, BOTTOM, 3.0), (s * BLOCK_Y, SEAT, 0.3), (s * OUT_Y, SEAT, 1.0), (s * y0, _ear(s), 0.6)])
    # only the edges that meet the rod or the bearing: chamfered on both sides, the ears would be too thin to print at the bed
    c = bed_chamfer(c.cut(cyl_x(BORE_R, BACK - 1, FRONT + 1)), "x", BACK,
                    where=lambda p: (p.z > -0.05 and abs(p.y) < OUT_Y - 0.05) or abs((p.y ** 2 + p.z ** 2) ** 0.5 - BORE_R) < 0.05)
    for a in RIB_DEG:
        c = c.fuse(rib_x((S.BRG["od"] - RIB_SQUEEZE) / 2, 180.0 + a, RIB_L))
    for s in (-1, 1):
        hole = cyl_z(CLEAR_W / 2, SEAT - 1, 1.0, MID, s * BOLT_Y)
        c = c.cut(hole.intersect(box(MID - CLEAR_H / 2, MID + CLEAR_H / 2, -20, 20, SEAT - 2, 2)))
        for side_y in (-1, 1) if s < 0 else ():
            c = c.fuse(cyl_z(NIB_R, *NIB_Z, MID, s * BOLT_Y + side_y * (NIB_W / 2 + NIB_R)))
    return safe_clean(_marks(c, -0.7, -1))


# ---------------------------------------------------------------------------
# T16 ladder
# ---------------------------------------------------------------------------
def ladder():
    """5 thread holes, each in a block as wide as the plastic round the real one, and 3 bushing seats. Numbers = hundredths of a mm:
    hole width 2.xx, and how much smaller than the bushing the rib tips are. Beside them the real big end, cut off above the neck:
    for one cap 09C, a bearing and 2 screws (stop lip, ears, nibs, torque)."""
    pitch, w, z0, z1 = 8.5, 5.0, 8.0, 17.0
    n = len(LADDER_HOLE)
    t = box(BACK, FRONT, -w / 2 - 1, (n - 1) * pitch + w / 2 + 1, z0, z1)
    eyes = [(6.0 + 11.0 * i, z1 + EYE_R - 1.0) for i in range(len(LADDER_EYE))]
    for i in range(n):
        t = t.fuse(box(BACK, FRONT, i * pitch - w / 2, i * pitch + w / 2, 0, z0 + 0.1))
    for y, z in eyes:
        t = t.fuse(cyl_x(EYE_R, BACK, FRONT, y, z))
    t = safe_clean(t)
    for i, v in enumerate(LADDER_HOLE):
        t = _text(t.cut(_thread_hole(i * pitch, v)), f"{round(100 * (v - 2)):02d}", 3.2, FRONT, i * pitch, z0 + 1.6, (0, 1, 0))
    for (y, z), v in zip(eyes, LADDER_EYE):
        t = _text(_eye(t, y, z, v), f"{round(100 * v):02d}", 3.2, FRONT, y, z0 + 6.2, (0, 1, 0))
    top, end = NECK_Z + 1.0, (n - 1) * pitch + w / 2 + 1       # top of the piece of rod, end of the bar
    y = end + 1.0 + OUT_Y
    big = _big_end().intersect(box(BACK - 1, FRONT + 1, -20, 20, -1, top)).translate(cq.Vector(0, y, 0))
    return safe_clean(t.fuse(big).fuse(box(BACK, FRONT, end - 1, y, top - 4, top)))


# ---------------------------------------------------------------------------
# bought parts (for pictures and the motion test)
# ---------------------------------------------------------------------------
def bearing():
    """686ZZ: the shields lie a little behind the rings."""
    b = S.BRG
    m = ring_x(b["id"], b["od"], b["w"])
    for s in (-1, 1):
        x0, x1 = sorted((s * (b["w"] / 2 - 0.25), s * (b["w"] / 2 + 1)))
        m = m.cut(cyl_x(b["od"] / 2 - 0.9, x0, x1).cut(cyl_x(C.BEARING_686_INNER_SHOULDER / 2, x0 - 1, x1 + 1)))
    return m


def bushing():
    return bronze().translate(cq.Vector(MID, 0, L))


def screw(s):
    m = S.M25
    return screw_z(m["d"], m["l"], m["head_d"], m["head_h"], 2.0, MID, s * BOLT_Y, SEAT)


def print_lying(s):
    """Flute side up."""
    s = s.rotate((0, 0, 0), (0, 1, 0), -90)
    return s.translate(cq.Vector(0, 0, -s.BoundingBox().zmin))


def main():
    parts = []
    printed = [("rod", rod(), "rod_upper.stl", "09U_rod", "09U", "rod (without its cap)", "flute side up; no brim; colour the 2 joint faces with a red felt pen: a red line in the engine = the cap is not home; "
                "never glue the small bushing, it has to find its own angle (too loose: the next step of ladder T16)"),
               ("rod_cap", cap(), "rod_cap.stl", "09C_rod_cap", "09C", "rod cap", "arrow side up; Outer brim only, 3 mm width, 0.2 mm brim-object gap (the edges that matter are chamfered, so its rest does no harm)"),
               ("rod_nut", rod(nut=True), None, "09U_nut_rod", "09U_nut", "rod for the test print: M2.5 square nuts instead of threads in plastic, engine #1 small end", "flute side up; test print only"),
               ("rod_ladder", ladder(), None, "T16_rod_ladder", "T16", "ladder: thread holes for M2.5, bushing seats, and a big end to try cap, lip and ears", "numbers up; no brim; test print only, print it with one cap 09C before the rods")]
    for name, shape, local, prn, no, title, note in printed:
        p = save(print_lying(shape), os.path.join(S.PRINT, prn + ".stl"))
        report(no, shape, p)
        e = dict(name=name, kind="rod" if local else "spare", partno=no, title=title, print=prn + ".stl", qty=8 if local else 1,
                 material="ASA", layer=C.LAYER["rod"], walls=4, infill=40, brim=3 if name == "rod_cap" else 0, supports="none", note=note, group="rod")
        if local:
            save(shape, os.path.join(S.LOCAL, local))
            save(shape, os.path.join(S.STEP, prn + ".step"))
            e["file"] = local
        parts.append(e)
    bought = [("bearing686", bearing(), "686ZZ bearing 6 x 13 x 5"), ("bush_small", bushing(), "bronze bushing 3 x 5 x 4 (small end; never glued)"),
              ("rod_screw_L", screw(-1), "M2.5 x 10 socket head screw with nylon patch"), ("rod_screw_R", screw(+1), "M2.5 x 10 socket head screw with nylon patch")]
    for name, shape, title in bought:
        save(shape, os.path.join(S.LOCAL, name + ".stl"))
        parts.append(dict(name=name, file=name + ".stl", kind="rod", partno="H", title=title, print=None, qty=8, group="steel"))
    write_registry("rod2", parts)
    # nothing on the big end may reach further from the crank axis than spec.ROD_SWEEP_MAX
    big = [v for s in (rod(), cap(), screw(-1), screw(+1)) for v in s.tessellate(0.02, 0.1)[0] if v.z < NECK_Z - 4]
    sweep, room, web = S.R + max((v.y ** 2 + v.z ** 2) ** 0.5 for v in big), 2 * (S.ROD_DX + BACK), S.THROW / 2 - S.ROD_DX - FRONT
    print(f"big end sweeps {sweep:.2f} mm from the crank axis (limit {S.ROD_SWEEP_MAX}); drawn room to the other rod {room:.2f}, to the crank web {web:.2f} (limit {S.MIN_GAP})")
    assert sweep <= S.ROD_SWEEP_MAX and min(room, web) >= S.MIN_GAP


if __name__ == "__main__":
    main()
