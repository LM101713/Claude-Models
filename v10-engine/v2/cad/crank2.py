"""05F 05R 06 07 08 M01B M06B M02FB M02RB: the v2 crank. Built once on the bench, with only the bearings on it.

    python3.13 v2/cad/crank2.py            # parts, STEP, drawings, registry (parts/reg/crank2.json)
    python3.13 v2/cad/crank2.py --drawings # only the 4 drawings (docs/drawings)
    python3.13 v2/cad/crank2.py --numbers  # screws, end play, strength of the joints, length chain, floor opening

Same throws, webs, bolt pattern and shafts as cad/crank.py. What is new:
  * the pin (M01B): two flats 4.0 mm apart. Its rear end is thicker than its front end, so a pin, a segment
    or an end web that is the wrong way round simply does not go in.
  * no pressing: the first 4.6 mm of a socket are a free fit, so the pin drops in and stands straight by itself.
    Only the last 3 mm have crush ribs, and the pin's own M3 x 10 screw pulls the pin through them. That pull is
    exactly along the pin, so nothing gets bent.
  * a spring washer under each of these 8 screws: ASA grows more than steel, so one hot day in a truck squeezes the
    clamp out of a bare screw. The washer follows the plastic and keeps the joint tight.
  * the flats face sideways, not outwards as on engine #1. The slot points at the middle of the crank: a web can
    still move a little in every direction until its screw is tight. The crank bed (jigs/crank_jig.py) uses that
    to line the crank up.
  * no loose rings at the webs: a printed land in front of the front bearing, the pin's collar behind the rear one.

Frames as cad/crank.py: segment front face at x = 0, body to -X, front pin at angle 0; end webs throw face at x = 0,
flange face at x = 12. The writing on every piece faces the BACK of the engine.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402  (also puts cad/, tools/ and the repo folder on the path)

import cadquery as cq  # noqa: E402
import trimesh  # noqa: E402
import crank as E1  # noqa: E402  (engine #1's crank: only read)
from common import C, box, bridge_step, crush_z, cyl_x, move, polar, rot_x, rot_z, safe_clean  # noqa: E402

# ---------------------------------------------------------------------------
# Numbers. Shared ones come from spec.py; the ones marked OWN are only used by the crank
# ---------------------------------------------------------------------------
R, HALF = S.R, S.THROW / 2
LAYER, FIRST = C.LAYER["crank"], 0.20          # the crank prints at 0.16, first layer 0.20
SEG_L, WEB_T, END_T = C.SEGMENT_LEN, C.WEB_T, C.END_WEB_T

# M01B crankpin (steel)
JOURNAL_D, AF, END_L = S.PIN_D, S.PIN_AF, S.PIN_END
THICK_D = S.PIN_THICK_D            # 7.5, rear end. As thick as the collar's front, so it can never enter a front socket
SEAT_D, SEAT_RIM = S.PIN_SEAT_D, 0.2   # the collar widens from 7.5 (bearing side) to this (web side): almost 3x the area on
                                   # the plastic. The last 0.2 mm is straight, no knife edge
FLAT_EXTRA = 0.2                   # front flats start this far inside the land, so a low land never stops the pin
TIP_CHAMFER = 0.4                  # both ends: finds the socket, squeezes the ribs instead of shaving them
TAP_L, TAP_DEEP = 7.5, 9.0         # M3 full thread / drill depth: the screw's tip ends 5.6 to 6.9 mm deep (numbers())
SCREW_L = 10.0                     # crankpin screws M3 x 10. With its spring washer an M3 x 8 reaches only 0.7 mm into a pin that still
                                   # stands on its ribs (FREE_L), less than its own chamfer and the countersink: it cannot start to pull
SHAFT_SCREW_L = 8.0                # the 6 shaft screws stay M3 x 8, with a nylon patch and WITHOUT a washer: M3 x 10 with washers fits their
                                   # inserts, but puts the heads at |x| 101.5, where the block, and on the crank bed the shoes, need the
                                   # room. The heat hurts them less: only 3 mm of plastic is clamped, over about 60 mm2 a screw (5 MPa)

# sockets (all diameters and widths as drawn; the printer makes them about 0.1 smaller)
SOCKET_ROOM = C.PIN_SOCKET_CLEAR   # 0.3: the pin's end never touches the floor
FLOOR_T = 2.6                      # OWN (engine #1: 3.0) under the spring washer. It spans a 4.2 mm slot, not a 6.4 mm hole, so it is
                                   # as strong; the end screws' heads stop at |x| = 96.4 (the block has a recess for them)
FREE_L = 4.6                       # no ribs up to here: the pin stands straight, the screw has 2.7 mm of thread to start on
RIB_R, RIB_SQUEEZE = C.CRUSH_RIB_R, 0.15   # per rib. Measured on the sliced tool paths both sockets squeeze 0.13: this one and engine
                                   # #1's, the one that was firm and right in test T5 (0.05 less was wobbly)
# rib: distance of the ribs from the pin's middle; screw: hole under the head
SLOT_FRONT = dict(d=JOURNAL_D + 0.2, af=AF + 0.20, rib=1.55, screw=3.3)   # front end of the pin: close fit
SLOT_REAR = dict(d=THICK_D + 0.6, af=AF + 0.25, rib=2.40, screw=3.5)      # thick end: 0.25 mm of room each way for lining up
MOUTH = 0.4                        # relief at the mouth: squashed first layer, tool radius at the end of the flats
BED_EDGE = 0.5                     # chamfer on every other hole that something goes into from the bed side (first-layer squish): 05F's
                                   # shaft hole and inserts, and the screw channels of 05F 06 07 08

# lands. Their tips are drawn on a printed layer: 12.75 is only 0.01 mm away from being rounded the other way
FACE_05F = round(END_T - (FIRST + 73 * LAYER), 4)    # 0.12: throw face of 05F, set back to a whole layer so its land is as
                                   # high as the others (0.80 printed)
TIP_05F = round(END_T - (FIRST + 78 * LAYER), 4)     # -0.68
TIP_SEG = round(FIRST + 235 * LAYER - SEG_L, 4)      # 0.80

MAGNET_IN_FRONT = False            # engine #1 had two equal end webs, so both got a magnet. Only the rear one is ever read
TEXT_D = 0.6

# M02FB / M02RB: only the shoulders (and at the rear the start of the flat) differ from engine #1
FLOAT = S.CRANK_FLOAT              # 1.2 (engine #1: 0.6)
SHOULDER_F = C.BEARING_INNER_X - C.FLANGE_OUTER_X - S.CRANK_DX            # 12.25: touches the front 608
SHOULDER_R = C.BEARING_INNER_X - C.FLANGE_OUTER_X + S.CRANK_DX - FLOAT    # 11.05: all the float is at the rear

# P1B printed stand-in, lying on one flat (size 5 of engine #1's gauge: 5.95 drawn)
LIE_D, LIE_AXIS, LIE_AF = C.PRINT_PIN_D, 2.02, 4.04     # 4.04 = 0.20 + 24 x 0.16 (also a layer at 0.12)
LIE_TOP = 2.82                     # the round part stops at a whole layer, like engine #1's pin
LIE_EDGE, LIE_TAP = C.PRINT_PIN_EDGE, 9.0

ANGLES = C.THROW_PIN_A             # 45, 135, -45, -135
PARTNO = {90.0: "06", 180.0: "07", 270.0: "08"}


# ---------------------------------------------------------------------------
# joints. Built with the pin on the axis and the crank's centre below it (-Z), then turned and moved out
# ---------------------------------------------------------------------------
def at_pin(shape, deg):
    y, z = polar(R, deg)
    return move(rot_x(shape, deg), 0, y, z)


def _slot(d, af, x0, x1):
    lo, hi = sorted((x0, x1))
    return cyl_x(d / 2, lo, hi).intersect(box(lo - 1, hi + 1, -af / 2, af / 2, -d, d))


def _mouth(d, af, x, way):
    """45 deg relief round a slot in a bed face."""
    m = MOUTH
    cone = cq.Solid.makeCone(d / 2 + m + 0.1, d / 2, m + 0.1, cq.Vector(x - way * 0.1, 0, 0), cq.Vector(way, 0, 0))
    wedge = [(x - way * 0.1, af / 2 + m + 0.1), (x + way * m, af / 2), (x + way * m, -af / 2), (x - way * 0.1, -af / 2 - m - 0.1)]
    return cone.intersect(cq.Workplane("XY").workplane(offset=-20).polyline(wedge).close().extrude(40).val())


def _ribs(size, way, x0, x1):
    """4 ribs, 2 on each flat, near the edges where they hold best against twisting."""
    out = None
    c = AF / 2 - RIB_SQUEEZE + RIB_R
    for y in (-c, c):
        for z in (-size["rib"], size["rib"]):
            ramp = cq.Solid.makeCone(RIB_R - 0.4, RIB_R, 0.4, cq.Vector(x0, y, z), cq.Vector(way, 0, 0))
            rib = ramp.fuse(cyl_x(RIB_R, *sorted((x0 + way * 0.4, x1 + way * 0.2)), y, z))
            out = rib if out is None else out.fuse(rib)
    return out


def _skin(z):
    """Heights where the first solid layer over a ceiling drawn at z starts and ends."""
    n = math.ceil((z - FIRST) / LAYER - 0.5 + 1e-6)
    return FIRST + n * LAYER, FIRST + (n + 1) * LAYER


def bed_edge(r, x_bed, up, y=0.0, z=0.0, size=BED_EDGE):
    """45 deg chamfer round a hole of radius r where it opens on the bed (at x_bed; the part lies on the `up` side)."""
    return cq.Solid.makeCone(r + size + 0.1, r, size + 0.1, cq.Vector(x_bed - up * 0.1, y, z), cq.Vector(up, 0, 0))


def socket(deg, x_face, way, x_out, size, up, relief, skin=True):
    """Cutter for one end of a pin. way: the part lies on this side (+1 / -1) of its face at x_face; x_out: where the
    screw channel leaves the part; up: print direction along X; relief: 'bed' (chamfer) or 'land' (round bore).
    skin: the channel's ceiling stays closed by one layer (only where the channel opens on the bed)."""
    x_bot = x_face + way * (END_L + SOCKET_ROOM)
    x_floor = x_bot + way * FLOOR_T
    d, af = size["d"], size["af"]
    wide = _slot(d, af, x_face - way * 0.5, x_bot)
    cut = wide.cut(_ribs(size, way, x_face + way * FREE_L, x_bot))
    if relief == "bed":
        cut = cut.fuse(_mouth(d, af, x_face, way))
    r, rc = size["screw"] / 2, C.hole(C.SCREW_CHANNEL_D) / 2
    cut = cut.fuse(cyl_x(rc, *sorted((x_floor, x_out + way * 0.2))))
    if way == up:        # the socket has its floor above it on the printer: bridged ceiling, bridges run from flat to flat
        x_hole = x_floor + way * 0.1
        cut = cut.fuse(bridge_step(wide, r, (x_bot, 0, 0), "x", up, LAYER, slot_deg=90.0))
    else:                # here the washer's seat is the ceiling. One closed layer over it, which the screw pushes through, makes
        # it a full ring: 15 mm2 in the sliced file. Engine #1's bridged slot left two strips, 7 mm2, which may sink 0.3 mm in the heat
        x_hole = x_out - way * _skin(abs(x_out - x_floor))[1] if skin else x_floor + way * 0.1
        cut = cut.fuse(bed_edge(rc, x_out, up))
    return at_pin(cut.fuse(cyl_x(r, *sorted((x_bot - way * 0.1, x_hole)))), deg)


def land(deg, x_face, tip, way):
    """(solid, bore): ring that only touches the bearing's inner ring. The web lies on the `way` side of x_face."""
    h, rt = abs(tip - x_face), S.COLLAR_D / 2
    solid = cq.Solid.makeCone(rt + h - LAYER, rt, h - LAYER, cq.Vector(x_face, 0, 0), cq.Vector(-way, 0, 0))
    solid = solid.fuse(cyl_x(rt, *sorted((tip, tip + way * (LAYER + 0.01)))))     # top layer straight: 7.5 and not wider
    solid = solid.fuse(cyl_x(rt + h - LAYER, *sorted((x_face, x_face + way * 0.5))))     # rooted in the web
    bore = cyl_x(SLOT_FRONT["d"] / 2, *sorted((tip - way * 0.5, x_face + way * MOUTH)))
    return at_pin(solid, deg), at_pin(bore, deg)


def _text(lines, x, back, z0, sizes):
    """Writing cut into a face, read from the back (back=True: the face looks to -X) or from the front."""
    n, right = ((-1, 0, 0), (0, -1, 0)) if back else ((1, 0, 0), (0, 1, 0))
    out, z = None, z0
    for t, s in zip(lines, sizes):
        p = cq.Plane(origin=(x - n[0] * TEXT_D, 0, z), xDir=right, normal=n)
        w = cq.Workplane(p).text(t, s, TEXT_D + 0.5, halign="center", valign="center", kind="bold").val()
        out = w if out is None else out.fuse(w)
        z -= s * 1.35
    return out


# ---------------------------------------------------------------------------
# printed parts. for_print=False: the land ends exactly at the nominal 0.75 (engine frame, motion test);
# for_print=True: at the layer heights above
# ---------------------------------------------------------------------------
def segment(delta, for_print=False):
    """06 / 07 / 08. Prints standing on its front face. for_print also decides about the skin in the screw channel:
    in the engine the screw is through it."""
    L, wt = SEG_L, WEB_T
    part = E1.web_prism(0.0, -wt, 0.0, extra_bosses=(delta,)).fuse(E1.web_prism(delta, -L, -L + wt, extra_bosses=(0.0,)))
    part = part.fuse(cyl_x(C.JOURNAL_R, -L + wt - 0.01, -wt + 0.01))
    # 45 deg cone under the rear web (the top one on the printer): no supports
    h, x = C.WEB_CW_R - C.JOURNAL_R, -L + wt
    cone = cq.Solid.makeCone(C.JOURNAL_R, C.WEB_CW_R + 0.01, h, cq.Vector(x + h, 0, 0), cq.Vector(-1, 0, 0))
    part = part.fuse(cone.intersect(E1.web_prism(delta, x, x + h, extra_bosses=(0.0,))))
    # engine #1's groove round the journal is gone: it cut into the screw channels, and the journal is now the
    # surface the crank bed holds and the wobble gauge reads
    ring, bore = land(delta, -L, -L - (TIP_SEG if for_print else S.GAP), +1)
    part = part.fuse(ring).cut(bore)
    part = part.cut(socket(0.0, 0.0, -1, -L, SLOT_REAR, up=-1, relief="bed"))
    part = part.cut(socket(delta, -L, +1, 0.0, SLOT_FRONT, up=-1, relief="land", skin=for_print))
    part = part.cut(_text([f"{PARTNO[delta]}-{delta:.0f}", "v2"], -L, True, 1.0, (4.5, 3.0)))
    return safe_clean(part)


def _end_web(x_throw, magnet, flange_on_bed):
    part = E1.web_prism(0.0, x_throw, END_T)
    holes = [(C.hole(C.SHAFT_SPIGOT_D, "spigot") / 2, C.SHAFT_SPIGOT_L + 0.5, 0.0, 0.0)]
    holes += [(C.INSERT_HOLE_DIA / 2, C.INSERT_DEPTH, *polar(C.SHAFT_FLANGE_PCD / 2, a)) for a in C.SHAFT_FLANGE_BOLT_ANGLES]
    for r, deep, y, z in holes:
        part = part.cut(cyl_x(r, END_T - deep, END_T + 1, y, z))
        if flange_on_bed:       # else the steel shaft's nose stands on the squashed first layer and its flange does not lie flat
            part = part.cut(bed_edge(r, END_T, -1, y, z))
    if magnet:       # same pocket, same angle from the pin as engine #1: the firmware's timing depends on it
        pocket = crush_z(C.MAGNET["d"], C.WEB_CW_R - C.MAGNET["h"] - C.MAGNET_DEPTH_CLEAR, C.WEB_CW_R + 0.5, END_T / 2, 0, "magnet_6", entry="hi")
        part = part.cut(rot_x(pocket, C.HALL_MAGNET_WEB_ANGLE))
    return part


def web_front(for_print=False):
    """05F: carries the land in front of pin 1. Prints on its flange face."""
    ring, bore = land(0.0, FACE_05F, TIP_05F if for_print else -S.GAP, +1)
    part = _end_web(FACE_05F, MAGNET_IN_FRONT, True).fuse(ring).cut(bore)
    part = part.cut(socket(0.0, 0.0, +1, END_T, SLOT_FRONT, up=-1, relief="land", skin=for_print))
    return safe_clean(part.cut(_text(["05F v2"], FACE_05F, True, -13.0, (4.5,))))


def web_rear():
    """05R: plain throw face for the collar of pin 4. Prints on that face (engine #1: on the flange face), so the
    collar sits on the flat bed side like on the segments, and the inserts go in from the top."""
    part = _end_web(0.0, True, False)
    part = part.cut(socket(0.0, 0.0, +1, END_T, SLOT_REAR, up=+1, relief="bed"))
    return safe_clean(part.cut(_text(["05R v2"], END_T, False, -19.0, (4.0,))))


# ---------------------------------------------------------------------------
# machined parts
# ---------------------------------------------------------------------------
def _cone_x(r0, r1, x0, x1):
    way = 1 if x1 > x0 else -1
    return cq.Solid.makeCone(r0, r1, abs(x1 - x0), cq.Vector(x0, 0, 0), cq.Vector(way, 0, 0))


def _end_bar(d, x_in, x_tip, c=TIP_CHAMFER):
    """Round bar with a chamfered free end."""
    way = 1 if x_tip > x_in else -1
    return cyl_x(d / 2, *sorted((x_in, x_tip - way * c))).fuse(_cone_x(d / 2, d / 2 - c, x_tip - way * c, x_tip))


def _collar():
    x0, x1 = -HALF, -HALF + S.GAP
    return cyl_x(SEAT_D / 2, x0, x0 + SEAT_RIM).fuse(_cone_x(SEAT_D / 2, S.COLLAR_D / 2, x0 + SEAT_RIM, x1))


def crankpin():
    """M01B on its own axis, throw centre at x = 0, front end at +X. Flats face +-Y."""
    x_seat, x_ring, tip = -HALF, -HALF + S.GAP, HALF + END_L
    pin = _end_bar(JOURNAL_D, x_ring - 0.1, tip).fuse(_end_bar(THICK_D, x_seat + 0.1, -tip))
    pin = pin.fuse(_collar())
    keep = box(HALF - FLAT_EXTRA, tip + 1, -AF / 2, AF / 2, -9, 9).fuse(box(-tip - 1, x_seat, -AF / 2, AF / 2, -9, 9))
    pin = pin.intersect(keep.fuse(cyl_x(9, x_seat, HALF - FLAT_EXTRA)))
    # end faces get the same small chamfer on the flats
    for s in (-1, 1):
        w = [(s * tip, AF / 2 - TIP_CHAMFER), (s * (tip - TIP_CHAMFER), AF / 2), (s * (tip - TIP_CHAMFER), 9), (s * (tip + 1), 9), (s * (tip + 1), AF / 2 - TIP_CHAMFER)]
        for m in (-1, 1):
            pin = pin.cut(cq.Workplane("XY").workplane(offset=-9).polyline([(x, m * y) for x, y in w]).close().extrude(18).val())
        pin = pin.cut(cyl_x(C.M3_TAP / 2, *sorted((s * (tip - TAP_DEEP), s * (tip + 1)))))
        pin = pin.cut(_cone_x(C.M3_TAP / 2 + 0.35, C.M3_TAP / 2, s * tip, s * (tip - 0.35)))
    return safe_clean(pin)


def pin_spacer(printed=False):
    """M06B between the two bearings of a pin, centred at x = 0. Printed: 1.48 = whole layers."""
    t = FIRST + 8 * LAYER if printed else S.SPACER_T
    r_in = C.hole(JOURNAL_D, "spigot") / 2 if printed else JOURNAL_D / 2 + C.RING_ID_CLEAR
    return cyl_x(S.COLLAR_D / 2, -t / 2, t / 2).cut(cyl_x(r_in, -t, t))


def _flat_from(shoulder):
    """The flat starts 1 mm behind the 608, this far from the shoulder. At the rear the shoulder stands FLOAT in front of its bearing."""
    return C.BEARING_608["w"] + 1.0 + (SHOULDER_F - shoulder)


def main_shaft(shoulder, journal):
    """M02FB / M02RB: cad/crank.main_shaft() with its own shoulder length. Flange face at x = 0, shaft to +X."""
    ft = C.SHAFT_FLANGE_T
    x = ft + shoulder
    s = cyl_x(C.SHAFT_SPIGOT_D / 2, -C.SHAFT_SPIGOT_L, 0.01).fuse(cyl_x(C.SHAFT_FLANGE_D / 2, 0, ft))
    s = s.fuse(cyl_x(C.SHAFT_SHOULDER_D / 2, ft - 0.01, x)).fuse(_end_bar(C.SHAFT_D, x - 0.01, x + journal, 0.5))
    s = s.cut(box(x + _flat_from(shoulder), x + journal + 1, -5, 5, C.SHAFT_D / 2 - C.SHAFT_FLAT_DEPTH, 10))
    for a in C.SHAFT_FLANGE_BOLT_ANGLES:
        y, z = polar(C.SHAFT_FLANGE_PCD / 2, a)
        s = s.cut(cyl_x(C.M3_CLEAR / 2, -1, ft + 1, y, z))
    w = C.SHAFT_ACCESS_HOLE_D / 2
    return safe_clean(s.cut(cyl_x(w, -1, ft + 1, 0, R)).cut(box(-1, ft + 1, -w, w, R, 30)))


def screw(deg, x_seat, way, r=R, l=SHAFT_SCREW_L):
    """M3 socket head screw, l long, under-head face at x_seat, tip towards `way`."""
    y, z = polar(r, deg)
    s = cyl_x(1.5, *sorted((x_seat, x_seat + way * l)), y, z).fuse(cyl_x(C.M3_HEAD_D / 2, *sorted((x_seat - way * C.M3_HEAD_H, x_seat)), y, z))
    return s.cut(cyl_x(1.4, *sorted((x_seat - way * (C.M3_HEAD_H + 1), x_seat - way * 1.5)), y, z))


def washer(deg, x_seat, way, r=R):
    """Spring washer DIN 7980 for M3, pressed flat, lying on the plastic at x_seat. way: as the screw's."""
    y, z = polar(r, deg)
    w = S.LOCK_WASHER
    return cyl_x(w["od"] / 2, *sorted((x_seat, x_seat - way * w["t"])), y, z).cut(cyl_x(1.55, x_seat - 2, x_seat + 2, y, z))


# ---------------------------------------------------------------------------
# printed stand-ins (first trial, before any steel is ordered)
# ---------------------------------------------------------------------------
def _relieve(shape, r, x0, x1):
    """Cut the two bed edges of a lying round back at 45 deg, so squashed first layers stay inside it."""
    y0 = math.sqrt(r * r - LIE_AXIS ** 2) - LIE_EDGE
    for s in (-1, 1):
        tri = [(s * y0, -0.01), (s * (y0 + 10), -0.01), (s * (y0 + 10), 10.0)]
        shape = shape.cut(cq.Workplane("YZ").workplane(offset=x0 - 0.5).polyline(tri).close().extrude(x1 - x0 + 1.0).val())
    return shape


def proto_pin():
    """P1B, as it lies on the bed: axis at z = LIE_AXIS, front end +X, flats up and down."""
    zc, tip, cut = LIE_AXIS, HALF + END_L, 20.0
    front = move(_end_bar(LIE_D, -HALF, tip), 0, 0, zc).cut(box(-cut, cut, -9, 9, zc + LIE_TOP, 20))
    front = _relieve(front.cut(box(HALF - FLAT_EXTRA, cut, -9, 9, LIE_AF, 20)), LIE_D / 2, -HALF, tip)
    rear = _relieve(move(_end_bar(THICK_D, -HALF, -tip), 0, 0, zc).cut(box(-cut, cut, -9, 9, LIE_AF, 20)), THICK_D / 2, -tip, -HALF)
    col = _relieve(move(_collar(), 0, 0, zc), SEAT_D / 2, -HALF, -HALF + S.GAP)
    for x, s in ((-HALF, 1), (-HALF + S.GAP, -1)):       # ... and on the collar's two faces
        tri = [(x + s * LIE_EDGE, -0.01), (x - s * 5, -0.01), (x - s * 5, 5 + LIE_EDGE)]
        col = col.cut(cq.Workplane("XZ").workplane(offset=-9).polyline(tri).close().extrude(18).val())
    pin = front.fuse(rear).fuse(col).cut(box(-cut, cut, -9, 9, -9, 0))
    r = C.M3_SELFTAP_LYING / 2
    for s in (-1, 1):
        pin = pin.cut(move(cyl_x(r, *sorted((s * (tip - LIE_TAP), s * (tip + 1)))), 0, 0, zc))
        pin = pin.cut(move(_cone_x(r + 0.4, r, s * (tip + 0.001), s * (tip - 0.4)), 0, 0, zc))
    return safe_clean(pin)


def proto_shaft(shoulder, journal, core):
    """P2FB / P2RB: printed main shafts for the first trial, as engine #1's P2 (loose plug P2P instead of the spigot)."""
    s = main_shaft(shoulder, journal).cut(cyl_x(C.SHAFT_FLANGE_D, -C.SHAFT_SPIGOT_L * 2, 0.0))
    r = C.hole(C.SHAFT_SPIGOT_D) / 2
    s = s.cut(cyl_x(r, -C.SHAFT_SPIGOT_L, C.PROTO_PLUG_IN_SHAFT)).cut(bed_edge(r, 0.0, +1))
    if core:         # a spare 3 x 60 rail glued down the middle carries the belt's pull
        s = s.cut(cyl_x(C.hole(C.RAIL_DIA + 0.1) / 2, C.PROTO_PLUG_IN_SHAFT - 0.01, 400.0))
    return safe_clean(s)


# T15: both ends of one pin joint, cut out of the crank, each with an arm to twist it by
T15_R, T15_ARM_T = 11.5, 6.0
T15_REACH = 58.0                   # a full 1 litre bottle hung here = 0.57 N m = twice the worst jam


def joint_test(which):
    """'A' = middle of 05F (land, front socket). 'B' = front face of a segment (flat face, thick socket). Print frame.

    The test, with one pin (P1B or steel), 2 bearings, 1 spacer, 2 screws M3 x 10 with their spring washers:
      0. Push a screw through the thin skin (one layer) in the screw hole of A, shake the small disc out.
      1. Front end into A by hand: 4.6 mm without force, then it stops and stands straight. The thick end must not go in.
      2. Screw: catches the pin and pulls it home with two fingers on the hex key, until its washer lies flat. Both
         bearings must spin freely, touching nothing.
      3. Gap between the two pieces 13.0 to 13.1 mm on both sides of the pin (caliper).
      4. Twist A against B by hand: no play. Then hold A in a vise, B's arm level, and hang a 1 litre bottle on its hole:
         nothing turns. Steel pin: a FULL bottle, twice the worst jam. Printed pin: HALF full, exactly the worst jam. A
         full one may snap a printed pin (it only holds about 1.8 times the jam), and that says nothing about the joint.
    Loose: RIB_SQUEEZE + 0.05. The screw cannot pull it home: RIB_SQUEEZE - 0.05."""
    a = which == "A"
    x0, x1 = (FACE_05F, END_T) if a else (-END_T, 0.0)
    ax0, ax1 = (END_T - T15_ARM_T, END_T) if a else (-T15_ARM_T, 0.0)       # the arm lies on the bed
    body = cyl_x(T15_R, x0, x1)
    arm = cq.Workplane("YZ").workplane(offset=ax0).polyline([(-9.0, 0), (9.0, 0), (6.0, T15_REACH), (-6.0, T15_REACH)]).close().extrude(ax1 - ax0).val()
    body = body.fuse(arm).fuse(cyl_x(6.0, ax0, ax1, 0, T15_REACH)).cut(cyl_x(2.3, ax0 - 1, ax1 + 1, 0, T15_REACH))
    body = move(body, 0, 0, R)
    if a:
        ring, bore = land(0.0, FACE_05F, TIP_05F, +1)
        body = body.fuse(ring).cut(bore).cut(socket(0.0, 0.0, +1, END_T, SLOT_FRONT, up=-1, relief="land"))
    else:
        body = body.cut(socket(0.0, 0.0, -1, -END_T, SLOT_REAR, up=-1, relief="bed"))
    body = body.cut(_text([f"T15 {which}"], ax0, True, R + 33.0, (5.0,)))
    return safe_clean(on_bed(body, -1))


# ---------------------------------------------------------------------------
# the crank in the engine, crank angle 0
# ---------------------------------------------------------------------------
def to_rear(shape):
    """A front-end part, turned round for the rear end (as cad/crank.placed_parts)."""
    return rot_x(rot_z(shape, 180), ANGLES[-1])


def placed():
    """[(name, shape)] in the engine frame."""
    out = [("crank_web_front", move(rot_x(web_front(), ANGLES[0]), C.WEB_FACE_X)),
           ("crank_web_rear", move(to_rear(web_rear()), -C.WEB_FACE_X))]
    for k, d in enumerate(C.SEGMENT_DELTA):
        out.append((f"crank_seg_{k + 1}{k + 2}", move(rot_x(segment(d), ANGLES[k]), C.THROW_X[k] - HALF)))
    pin, ring = crankpin(), pin_spacer()
    for k, a in enumerate(ANGLES):
        out.append((f"crankpin_{k + 1}", move(at_pin(pin, a), C.THROW_X[k])))
        out.append((f"pin_spacer_{k + 1}", move(at_pin(ring, a), C.THROW_X[k])))
    out.append(("main_shaft_front", move(rot_x(main_shaft(SHOULDER_F, C.SHAFT_JOURNAL_L_FRONT), ANGLES[0]), C.END_WEB_OUTER_X)))
    out.append(("main_shaft_rear", move(to_rear(main_shaft(SHOULDER_R, C.SHAFT_JOURNAL_L)), -C.END_WEB_OUTER_X)))
    return [(n, move(s, S.CRANK_DX)) for n, s in out]


def placed_screws():
    """{name: one shape}: the 8 pin screws, their spring washers, the 6 shaft screws."""
    pins, washers, shafts = [], [], []
    deep, t = END_L + SOCKET_ROOM + FLOOR_T, S.LOCK_WASHER["t"]
    for k, a in enumerate(ANGLES):
        for s in (-1, 1):          # s: which end of the pin
            x = C.THROW_X[k] + s * (HALF + deep)
            pins.append(screw(a, x + s * t, -s, l=SCREW_L))
            washers.append(washer(a, x, -s))
    x = C.END_WEB_OUTER_X + C.SHAFT_FLANGE_T
    for b in C.SHAFT_FLANGE_BOLT_ANGLES:
        shafts.append(screw(ANGLES[0] + b, x, -1, C.SHAFT_FLANGE_PCD / 2))
        shafts.append(screw(ANGLES[-1] - b, -x, +1, C.SHAFT_FLANGE_PCD / 2))
    return {n: cq.Compound.makeCompound(q) for n, q in (("crank_screws", pins), ("crank_washers", washers), ("crank_flange_screws", shafts))}


def placed_magnet():
    m = cq.Solid.makeCylinder(C.MAGNET["d"] / 2, C.MAGNET["h"], cq.Vector(END_T / 2, 0, C.WEB_CW_R - C.MAGNET["h"] - 0.15), cq.Vector(0, 0, 1))
    return move(to_rear(rot_x(m, C.HALL_MAGNET_WEB_ANGLE)), -C.WEB_FACE_X)


# ---------------------------------------------------------------------------
# drawings M01B, M06B, M02FB, M02RB (style and helpers of tools/drawings.py)
# ---------------------------------------------------------------------------
DRAW_DIR = os.path.join(S.V2, "docs", "drawings")
STEEL_NOTE = "stainless 303 or 416 (or 1144, black oxide)"


def _sheet(no, name, qty, notes, weight):
    import drawings as D
    fig = D.plt.figure(figsize=(11.7, 8.3))
    fig.text(0.03, 0.950, f"{no}  {name}", fontsize=15, weight="bold", color=D.INK)
    fig.text(0.03, 0.922, f"Material: {STEEL_NOTE}    Qty: {qty} per engine / {qty * 50} for 50 engines    Weight: {weight:.1f} g    Units: mm    "
             f"V8 display engine v2    STEP file: v2/parts/step/{no}_*.step", fontsize=8, color=D.INK)
    fig.text(0.97, 0.945, "DRAFT - NOT ORDERED", fontsize=13, weight="bold", color="#c02020", ha="right")
    for i, n in enumerate(notes):
        fig.text(0.03, 0.035 + 0.0235 * (len(notes) - 1 - i), "- " + n, fontsize=7.6, color=D.INK)
    return D, fig


def _axes(D, fig, rect, title, xlim, ylim):
    ax = fig.add_axes(rect)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=9, loc="left", color=D.INK)
    return ax


def _dh(D, ax, x0, x1, y, text, frm):
    """Horizontal dimension from x0 to x1 at height y, with thin lines up from `frm`."""
    k = (ax.get_xlim()[1] - ax.get_xlim()[0]) / 60.0
    ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", color=D.DIM, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=7))
    for x in (x0, x1):
        ax.plot([x, x], [frm, y + (0.3 * k if y > frm else -0.3 * k)], color=D.DIM, lw=0.4)
    ax.text((x0 + x1) / 2, y + 0.45 * k, text, color=D.DIM, ha="center", va="bottom", fontsize=7.5)


def _note(D, ax, text, at, to, ha="left"):
    ax.annotate(text, xy=at, xytext=to, fontsize=7.5, color=D.DIM, ha=ha, va="center",
                arrowprops=dict(arrowstyle="-|>", color=D.DIM, lw=0.6, mutation_scale=7))


def _save_sheet(D, fig, pdf, no, name):
    fig.savefig(os.path.join(DRAW_DIR, f"{no}_{name}.png"), dpi=150)
    pdf.savefig(fig)
    D.plt.close(fig)


def _draw_pin(pdf):
    D, fig = _sheet("M01B", "Crankpin (one thick end)", 4, [
        "Diameter 6 g6 (-0.004 / -0.012) from the collar to the front end, Ra 0.4: two 686 bearings slide on from the front. Corner at the collar R 0.15 max (or a small undercut).",
        "Collar: its FRONT face may only touch a bearing's inner ring, so never over 7.5 there. Both collar faces run true to the diameter 6 within 0.01 (this keeps the crank straight).",
        "Thick end 7.5 on purpose: it stops the pin from going in the wrong way round. It carries no bearing.",
        "Flats: 4.00 0/-0.03 across, at BOTH ends, centred on the axis within 0.02; the flats of the two ends are in line with each other within 0.25\u00b0.",
        "Rear flats run right up to the collar. Nothing may stand proud of the collar's rear face; the cutter may go up to 0.05 into it. Tool radius at the end of any flat 0.3 max.",
        f"M3 x {TAP_L:g} minimum full thread in both ends, drill 2.5 x {TAP_DEEP:g} deep at most, countersunk 0.35.",
        "Only 0.5 mm of wall is left between the thread and each flat: use a cutting tap, or tap before milling the flats (a forming tap would push the flats out past 4.00).",
        "Both ends 0.4 x 45\u00b0 all round, flats included. Break the other edges 0.1 to 0.2. No burrs on the collar faces. General tolerance \u00b10.05.",
        "Made from 10 mm bar: the collar's outside is the bar. No heat treatment."], crankpin().Volume() * 0.0079)
    P, Ln = D.Polygon, dict(color=D.INK, lw=0.9)
    x_seat, x_ring, tip, x_fl = -HALF, -HALF + S.GAP, HALF + END_L, HALF - FLAT_EXTRA
    c, h = TIP_CHAMFER, AF / 2

    def outline(edge_on):
        """Upper outline of the pin: flats seen edge-on, or seen flat."""
        rf, rr = (h, h) if edge_on else (JOURNAL_D / 2, THICK_D / 2)
        up = [(-tip, rr - c), (-tip + c, rr), (x_seat, rr), (x_seat, SEAT_D / 2), (x_seat + SEAT_RIM, SEAT_D / 2), (x_ring, S.COLLAR_D / 2), (x_ring, JOURNAL_D / 2),
              (x_fl, JOURNAL_D / 2), (x_fl, rf), (tip - c, rf), (tip, rf - c)]
        return up + [(x, -y) for x, y in up[::-1]]
    ax = _axes(D, fig, [0.03, 0.56, 0.66, 0.33], "SIDE VIEW, flats seen edge-on (front end of the engine to the right)", (-21, 23), (-10.5, 13.5))
    ax.add_patch(P(outline(True), fc="#d9dde3", ec=D.INK, lw=0.9))
    for s in (-1, 1):
        ax.add_patch(D.Rectangle((s * tip if s < 0 else tip - TAP_L, -1.5), TAP_L, 3.0, fill=False, ec=D.INK, lw=0.6, ls="--"))
        ax.add_patch(D.Rectangle((s * tip if s < 0 else tip - TAP_DEEP, -1.25), TAP_DEEP, 2.5, fill=False, ec=D.INK, lw=0.5, ls=":"))
    ax.plot([-tip - 2, tip + 2], [0, 0], color=D.INK, lw=0.4, ls=(0, (6, 2, 1, 2)))
    _dh(D, ax, -tip, x_seat, 6.6, "8.00", h)
    _dh(D, ax, x_seat, x_ring, 8.8, "0.75 \u00b10.02", 5.0)
    _dh(D, ax, x_ring, tip, 6.6, "20.25", 3.0)
    _dh(D, ax, -tip, tip, 11.2, "29.00 overall", h)
    _dh(D, ax, x_fl, tip, -6.0, "8.2 +0.2/0 flats", -h)
    for x, y0, t in ((-tip - 1.6, h, "4.00 0/-0.03"), (tip + 1.6, h, "4.00 0/-0.03")):
        ax.annotate("", xy=(x, -y0), xytext=(x, y0), arrowprops=dict(arrowstyle="<->", color=D.DIM, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=7))
        ax.text(x + (-0.5 if x < 0 else 0.5), 0, t, color=D.DIM, rotation=90, ha="right" if x < 0 else "left", va="center", fontsize=7.5)
    _note(D, ax, f"M3 x {TAP_L:g} min, both ends", (-tip + 3, -1.5), (-14.5, -6.0))
    ax = _axes(D, fig, [0.03, 0.27, 0.66, 0.28], "SIDE VIEW turned 90\u00b0, flats seen flat", (-21, 23), (-10.0, 9.5))
    ax.add_patch(P(outline(False), fc="#d9dde3", ec=D.INK, lw=0.9))
    ax.plot([-tip - 2, tip + 2], [0, 0], color=D.INK, lw=0.4, ls=(0, (6, 2, 1, 2)))
    ax.plot([x_fl, x_fl], [-math.sqrt(9 - h * h), math.sqrt(9 - h * h)], **Ln)
    _note(D, ax, "dia 6 g6, Ra 0.4", (0.5, 3.0), (2.0, 6.8))
    _note(D, ax, "dia 7.5 0/-0.05", (-11.0, 3.75), (-18.5, 7.3))
    _note(D, ax, "collar dia 10 0/-0.1,\nrim 0.2 wide", (x_seat + 0.1, 5.0), (-4.0, 8.0))
    _note(D, ax, "cone to dia 7.5 0/-0.1\nat the bearing side", (x_ring - 0.05, -3.8), (-3.0, -7.2))
    _note(D, ax, "SEAT: true to dia 6\nwithin 0.01", (x_seat, -4.5), (-14.5, -7.2))
    for i, (r, t, x) in enumerate(((JOURNAL_D / 2, "FRONT END (bearings slide on here)", 0.71), (THICK_D / 2, "REAR END (thick)", 0.71))):
        ax = _axes(D, fig, [x, 0.60 - 0.31 * i, 0.27, 0.28], t, (-7.5, 7.5), (-6.2, 6.8))
        ax.add_patch(D.Circle((0, 0), SEAT_D / 2, fc="#c5cad2", ec=D.INK, lw=0.7))
        a = math.degrees(math.acos(h / r))
        from matplotlib.patches import Arc
        import numpy as np
        pts = [(r * math.sin(math.radians(q)), r * math.cos(math.radians(q))) for q in np.concatenate([np.linspace(a, 180 - a, 40), np.linspace(180 + a, 360 - a, 40)])]
        ax.add_patch(P(pts, fc="#d9dde3", ec=D.INK, lw=0.9))
        ax.add_patch(D.Circle((0, 0), 1.25, fc="white", ec=D.INK, lw=0.7))
        ax.add_patch(Arc((0, 0), 3.0, 3.0, theta1=20, theta2=290, ec=D.INK, lw=0.5))
        w = math.sqrt(r * r - h * h)
        ax.annotate("", xy=(5.9, -h), xytext=(5.9, h), arrowprops=dict(arrowstyle="<->", color=D.DIM, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=7))
        for y in (-h, h):
            ax.plot([w, 6.1], [y, y], color=D.DIM, lw=0.4)
        ax.text(6.2, 0, "4.00", color=D.DIM, rotation=90, va="center", fontsize=7.5)
        ax.text(0, -5.9, f"dia {2 * r:g}", color=D.DIM, ha="center", fontsize=7.5)
    _save_sheet(D, fig, pdf, "M01B", "crankpin")


def _draw_spacer(pdf):
    t, od, bore = S.SPACER_T, S.COLLAR_D, JOURNAL_D + 2 * C.RING_ID_CLEAR
    D, fig = _sheet("M06B", "Spacer between the two bearings of a crankpin", 4, [
        "Slides on the 6 mm crankpin between two 686 bearings and touches only their inner rings: outside diameter never over 7.5.",
        "Faces flat, and parallel within 0.01. A wedge here bends the crank. Deburr both sides (a burr tilts the bearing).",
        "Thickness 1.50 \u00b10.02. Replaces all eight loose 0.75 rings (M06) of engine #1.",
        "Parted off 8 mm bar, or cut from 7.5 mm tube. Bag them in fours."], pin_spacer().Volume() * 0.0079)
    k = 6.0
    ax = _axes(D, fig, [0.05, 0.30, 0.42, 0.55], "SECTION (drawn 6 times bigger)", (-26, 34), (-34, 36))
    for s in (-1, 1):
        y0, y1 = sorted((s * bore / 2 * k, s * od / 2 * k))
        ax.add_patch(D.Rectangle((0, y0), t * k, y1 - y0, fc="#d9dde3", ec=D.INK, lw=0.9, hatch="////"))
    ax.plot([-6, t * k + 6], [0, 0], color=D.INK, lw=0.4, ls=(0, (6, 2, 1, 2)))
    _dh(D, ax, 0, t * k, od / 2 * k + 5, "1.50 \u00b10.02", od / 2 * k)
    _note(D, ax, "faces parallel\nwithin 0.01", (t * k, 20.5), (t * k + 7, 12))
    ax = _axes(D, fig, [0.52, 0.30, 0.42, 0.55], "FACE", (-7.5, 7.5), (-7.5, 7.5))
    ax.add_patch(D.Circle((0, 0), od / 2, fc="#d9dde3", ec=D.INK, lw=0.9))
    ax.add_patch(D.Circle((0, 0), bore / 2, fc="white", ec=D.INK, lw=0.9))
    ax.text(0, -5.2, "outside 7.40 to 7.45        bore 6.03 to 6.08", color=D.DIM, ha="center", fontsize=8)
    _save_sheet(D, fig, pdf, "M06B", "pin_spacer")


def _draw_shaft(pdf, no, name, shoulder, journal, where, old):
    ft, sp = C.SHAFT_FLANGE_T, C.SHAFT_SPIGOT_L
    D, fig = _sheet(no, f"Main shaft, {name}", 1, [
        f"The length that matters: flange seat to shoulder {ft + shoulder:.2f} \u00b10.03. {where}",
        "Diameter 8 h6 (0 / -0.009), Ra 0.8: 608 bearing, pulley. The shoulder (diameter 10 and its face) runs true to the diameter 8 within 0.02.",
        "Flange seat true to the diameter 8 within 0.02; the spigot finds the hole in the printed web.",
        "3 clearance holes, NOT evenly spaced, plus the notch: the shaft only fits one way. The notch lets a crankpin screw head through.",
        "Flat for the pulley's grub screws in line with the notch. Break edges 0.2, end of the shaft 0.5 x 45\u00b0. General tolerance \u00b10.05, overall length \u00b10.1.",
        f"Same as engine #1's {old} except the shoulder ({shoulder:.2f}, was {C.SHAFT_SHOULDER_L:.2f})" + ("" if shoulder == SHOULDER_F else " and where the flat starts")
        + ". The two versions look alike: mark this one with its number on the flange edge."],
        main_shaft(shoulder, journal).Volume() * 0.0079)
    xs = [-sp, 0.0, ft, ft + shoulder, ft + shoulder + journal]
    ds = [C.SHAFT_SPIGOT_D, C.SHAFT_FLANGE_D, C.SHAFT_SHOULDER_D, C.SHAFT_D]
    ax = _axes(D, fig, [0.03, 0.30, 0.64, 0.58], "SIDE VIEW (notch and flat on top)", (-7, 70), (-24, 32))
    for i, d in enumerate(ds):
        ax.add_patch(D.Rectangle((xs[i], -d / 2), xs[i + 1] - xs[i], d, fc="#d9dde3", ec=D.INK, lw=0.9))
    ax.add_patch(D.Rectangle((0, R - 3.5), ft, C.SHAFT_FLANGE_D / 2 - R + 3.5, fc="white", ec=D.INK, lw=0.6, ls="--"))
    ax.plot([-sp - 2, xs[-1] + 2], [0, 0], color=D.INK, lw=0.4, ls=(0, (6, 2, 1, 2)))
    xf = xs[3] + _flat_from(shoulder)
    ax.plot([xf, xf, xs[-1]], [4.0, 3.5, 3.5], color=D.INK, lw=0.9)
    _dh(D, ax, 0, xs[3], 17.5, f"{ft + shoulder:.2f} \u00b10.03", 14)
    _dh(D, ax, xs[3], xs[4], 17.5, f"{journal:.2f}", 5)
    _dh(D, ax, -sp, xs[4], 25.0, f"{xs[4] + sp:.2f} overall", 5)
    _dh(D, ax, 0, ft, -17.0, "4.00", -14)
    _dh(D, ax, -sp, 0, -20.5, "2.00", -5)
    _dh(D, ax, ft, xs[3], -17.0, f"{shoulder:.2f}", -5)
    _dh(D, ax, xs[3], xf, -8.5, f"{xf - xs[3]:.1f}", -4)
    _note(D, ax, "flat 0.5 deep, to the end", ((xf + xs[4]) / 2, 3.5), ((xf + xs[4]) / 2 - 4, 9.5))
    _note(D, ax, "dia 8 h6", (xs[3] + 11, -4), (xs[3] + 14, -13))
    _note(D, ax, "dia 10", (ft + 5, -5), (ft + 3, -11))
    _note(D, ax, "dia 28", (0.5, 12.5), (-5.0, 21.5), ha="center")
    _note(D, ax, "spigot dia\n9.95 to 9.98", (-1.0, -5.0), (-2.6, -10.5), ha="right")
    ax = _axes(D, fig, [0.68, 0.36, 0.30, 0.48], "FLANGE, seen from the long end", (-19, 19), (-22, 20))
    RF, w = C.SHAFT_FLANGE_D / 2, C.SHAFT_ACCESS_HOLE_D / 2
    ax.add_patch(D.Circle((0, 0), RF, fc="#d9dde3", ec=D.INK, lw=0.9))
    ax.add_patch(D.Circle((0, 0), C.SHAFT_FLANGE_PCD / 2, fill=False, ec=D.DIM, lw=0.5, ls="--"))
    ax.add_patch(D.Circle((0, 0), C.SHAFT_SHOULDER_D / 2, fc="#c5cad2", ec=D.INK, lw=0.7))
    ax.add_patch(D.Circle((0, 0), C.SHAFT_D / 2, fc="#b9bec6", ec=D.INK, lw=0.7))
    ax.plot([-1.94, 1.94], [3.5, 3.5], color=D.INK, lw=0.9)
    for a in C.SHAFT_FLANGE_BOLT_ANGLES:
        t = math.radians(a)
        q = (C.SHAFT_FLANGE_PCD / 2 * math.sin(t), C.SHAFT_FLANGE_PCD / 2 * math.cos(t))
        ax.add_patch(D.Circle(q, C.M3_CLEAR / 2, fc="white", ec=D.INK, lw=0.8))
        ax.plot([0, 1.55 * q[0]], [0, 1.55 * q[1]], color=D.DIM, lw=0.4)
        ax.text(1.72 * q[0], 1.72 * q[1], f"{a:g}\u00b0", color=D.DIM, fontsize=7.5, ha="center", va="center")
    ax.add_patch(D.Rectangle((-w, R), 2 * w, 3.0, fc="white", ec="white"))
    ax.add_patch(D.Circle((0, R), w, fc="white", ec=D.INK, lw=0.8))
    ax.add_patch(D.Rectangle((-w - 0.2, R + 0.25), 2 * w + 0.4, 4.0, fc="white", ec="white"))
    ax.text(0, 17.0, "notch 7 wide, R 3.5 end 13 from the centre", ha="center", fontsize=7.5, color=D.DIM)
    ax.text(0, -20.5, "3 x dia 3.4 through on dia 20, angles from the notch", ha="center", fontsize=7.5, color=D.DIM)
    _save_sheet(D, fig, pdf, no, "main_shaft_" + name.split()[0].strip(","))


def drawings_all():
    import drawings as D
    os.makedirs(DRAW_DIR, exist_ok=True)
    with D.PdfPages(os.path.join(DRAW_DIR, "crank_machined_parts_DRAFT.pdf")) as pdf:
        _draw_pin(pdf)
        _draw_spacer(pdf)
        _draw_shaft(pdf, "M02FB", "front (long)", SHOULDER_F, C.SHAFT_JOURNAL_L_FRONT, "It puts the crank exactly under the cylinders: the shoulder rests on the front bearing.", "M02F")
        _draw_shaft(pdf, "M02RB", "rear (short)", SHOULDER_R, C.SHAFT_JOURNAL_L, f"It leaves the crank {FLOAT:.1f} mm of end play at the rear bearing.", "M02R")
    print("4 drawings in", os.path.relpath(DRAW_DIR, S.ROOT))


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------
def on_bed(shape, up):
    """Print orientation of a part whose print direction is `up` along X."""
    s = shape.rotate((0, 0, 0), (0, 1, 0), 90 if up < 0 else -90)
    b = s.BoundingBox()
    return s.translate(cq.Vector(-b.center.x, -b.center.y, -b.zmin))


def save(shape, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    how = {} if path.endswith(".step") else dict(tolerance=0.02, angularTolerance=0.15)
    cq.exporters.export(cq.Workplane().add(shape), path, **how)
    return path


def report(name, shape, path):
    m = trimesh.load(path, force="mesh")
    print(f"{name:18s} {shape.Volume() / 1000:6.2f} cm3  {m.extents[0]:6.2f} x {m.extents[1]:6.2f} x {m.extents[2]:6.2f} mm  "
          f"valid {shape.isValid()}, solids {len(shape.Solids())}, watertight {m.is_watertight}", flush=True)
    assert shape.isValid() and m.is_watertight, name


PRINTED = dict(material="ASA", layer=LAYER, walls=5, infill=40, brim=0, supports="none", group="crank")
PETG = dict(material="PETG", layer=LAYER, walls=4, infill=100, brim=0, supports="none", group="crank")


LAND = ("; slicer: scarf seam on. Afterwards 3 light rubs of the ring on 400 paper on glass, until it shines all round (its seam lump would tilt the bearing). "
        "An old bank card under the far side of the web keeps the piece level: it is as thick as the ring is high")
SKIN = "; one layer closes the screw hole on purpose: push an M3 x 10 through it and shake the small disc out before a pin goes in"


def print_files():
    """(asm name or None, partno, title, file, shape in print position, settings)"""
    up = "writing up; no brim"
    seg = [(f"crank_seg_{k + 1}{k + 2}", PARTNO[d], f"crank segment, {d:.0f} deg", f"{PARTNO[d]}_crank_segment_{d:.0f}", on_bed(segment(d, True), -1),
            dict(PRINTED, note=up + ", flat front face on the bed" + SKIN + LAND)) for k, d in enumerate(C.SEGMENT_DELTA)]
    return [("crank_web_front", "05F", "crank end web, front", "05F_crank_end_web_front", on_bed(web_front(True), -1),
             dict(PRINTED, note=up + "; 3 heat inserts from below: flush or up to 0.1 under, never proud, or the shaft stands crooked" + SKIN + LAND)),
            ("crank_web_rear", "05R", "crank end web, rear", "05R_crank_end_web_rear", on_bed(web_rear(), +1),
             dict(PRINTED, note=up + "; 3 heat inserts from the top: flush or up to 0.1 under, never proud, or the shaft stands crooked; magnet in the rim"))] + seg + [
        (None, "P1B", "printed crankpin (first trial only, steel M01B in the real engines)", "P1B_proto_crankpin", proto_pin(), dict(PETG, brim=3, qty=4, note="lies on its flat; Outer brim only, 3 mm width, 0.2 mm brim-object gap; same printer and roll as engine #1's size 5 pins")),
        (None, "P6B", "printed pin spacer (first trial only, steel M06B in the real engines)", "P6B_proto_pin_spacer", on_bed(pin_spacer(printed=True), -1), dict(PETG, qty=6, note="no brim; 6 = 2 spare, they are tiny")),
        (None, "P2FB", "printed front main shaft (first trial only)", "P2FB_proto_main_shaft_front", on_bed(proto_shaft(SHOULDER_F, C.SHAFT_JOURNAL_L_FRONT, True), +1), dict(PETG, note="flange down; no brim; plug P2P from engine #1; glue a 3 x 60 rail down the middle")),
        (None, "P2RB", "printed rear main shaft (first trial only)", "P2RB_proto_main_shaft_rear", on_bed(proto_shaft(SHOULDER_R, C.SHAFT_JOURNAL_L, False), +1), dict(PETG, note="flange down; no brim; plug P2P from engine #1")),
        (None, "T15A", "joint test: land + front socket", "T15A_joint_test_land", joint_test("A"), dict(PRINTED, note=up + "; print this and T15B before a whole crank" + SKIN + LAND)),
        (None, "T15B", "joint test: flat face + thick socket", "T15B_joint_test_flat", joint_test("B"), dict(PRINTED, note=up))]


STEEL = {"crankpin": ("M01B", "crankpin, steel", "M01B_crankpin"), "pin_spacer": ("M06B", "spacer between the 2 bearings of a pin, steel", "M06B_pin_spacer"),
         "main_shaft_front": ("M02FB", "main shaft, front (long), steel", "M02FB_main_shaft_front"),
         "main_shaft_rear": ("M02RB", "main shaft, rear (short), steel", "M02RB_main_shaft_rear")}


def main():
    reg, prints = [], {}
    for asm, no, title, f, shape, how in print_files():
        report(no, shape, save(shape, os.path.join(S.PRINT, f + ".stl")))
        save(shape, os.path.join(S.STEP, f + ".step"))
        prints[asm or no] = dict(partno=no, title=title, print=f + ".stl", step=f + ".step", qty=how.pop("qty", 1), **how)
    for shape, key in ((crankpin(), "crankpin"), (pin_spacer(), "pin_spacer"), (main_shaft(SHOULDER_F, C.SHAFT_JOURNAL_L_FRONT), "main_shaft_front"),
                       (main_shaft(SHOULDER_R, C.SHAFT_JOURNAL_L), "main_shaft_rear")):
        save(shape, os.path.join(S.STEP, STEEL[key][2] + ".step"))
    seen = set()
    for n, shape in placed():
        path = save(shape, os.path.join(S.ASM, n + ".stl"))
        e = dict(name=n, file=n + ".stl", kind="crank")
        if n in prints:
            e.update(prints.pop(n))
            assert trimesh.load(path, force="mesh").is_watertight, n
        else:
            no, title, step = STEEL[n.rstrip("0123456789").rstrip("_")]
            e.update(partno=no, title=title, print=None, step=step + ".step", qty=1, group="steel")
            if no not in seen:
                report(no, shape, path)
                seen.add(no)
        reg.append(e)
    screws = placed_screws()
    reach = {n: max(abs(q.BoundingBox().xmin), abs(q.BoundingBox().xmax)) for n, q in screws.items()}
    print(f"heads of the crankpin screws reach |x| {reach['crank_screws']:.2f} (block: 96.8), of the shaft screws {reach['crank_flange_screws']:.2f} (block: 100.5)")
    assert reach["crank_screws"] <= 96.8 and reach["crank_flange_screws"] <= 100.501       # spec.py section 4
    for n, shape, title, qty in (("crank_screws", screws["crank_screws"], f"M3 x {SCREW_L:.0f} socket head screw (both ends of the 4 crankpins)", 8),
                                 ("crank_washers", screws["crank_washers"], "spring washer DIN 7980 M3, 5.6 outside, one under each crankpin screw", 8),
                                 ("crank_flange_screws", screws["crank_flange_screws"], f"M3 x {SHAFT_SCREW_L:.0f} socket head screw with nylon patch, no washer (2 shafts)", 6),
                                 ("crank_magnet", placed_magnet(), "6 x 3 magnet for the hall sensor (rear end web only)", 1)):
        save(shape, os.path.join(S.ASM, n + ".stl"))
        reg.append(dict(name=n, file=n + ".stl", kind="crank", partno="H", title=title, print=None, qty=qty, group="steel"))
    reg += [dict(name=no.lower(), kind="spare", **p) for no, p in prints.items()]
    with open(os.path.join(S.REG, "crank2.json"), "w") as f:
        json.dump(dict(parts=reg), f, indent=1)


# ---------------------------------------------------------------------------
# the sums behind it:  python3.13 v2/cad/crank2.py --numbers
# ---------------------------------------------------------------------------
JAM = 282.0                        # N mm at the crank when the motor stalls (docs/STRESS_TEST.md L1)
RUN = 50.0                         # N mm, guessed drag of a run-in engine
SQUASH, YEARS = 45.0, 12.0         # MPa printed ASA / PETG takes for seconds (as the stress test) / for years without creeping away


def _layered(h):
    """Height a slicer really prints for a flat top drawn at h."""
    return FIRST + LAYER * math.floor((h - FIRST) / LAYER + 0.5)


def chain():
    """Lengths from the front shaft's shoulder backwards: (name, drawn, printed or made, tolerance)."""
    out = [("front shaft, shoulder to flange seat", C.SHAFT_FLANGE_T + SHOULDER_F, C.SHAFT_FLANGE_T + SHOULDER_F, 0.03),
           ("05F to the tip of its land", END_T + S.GAP, _layered(END_T - TIP_05F), 0.08)]
    for k in range(C.N_THROWS):
        out += [(f"pin {k + 1} front bearing", 5.0, 4.98, 0.03), ("spacer", S.SPACER_T, S.SPACER_T, 0.02), (f"pin {k + 1} rear bearing", 5.0, 4.98, 0.03),
                ("collar", S.GAP, S.GAP, 0.02)]
        if k < C.N_THROWS - 1:
            out.append(("segment to the tip of its land", SEG_L + S.GAP, _layered(SEG_L + TIP_SEG), 0.08))
    return out + [("05R", END_T, _layered(END_T), 0.08), ("rear shaft, flange seat to shoulder", C.SHAFT_FLANGE_T + SHOULDER_R, C.SHAFT_FLANGE_T + SHOULDER_R, 0.03)]


def end_play(rear_shoulder, block, n=200000, seed=7):
    """Room at the rear bearing of n random engines (the printer hunter's method, 2026-12-29). block: shortest and longest block that
    is used. Printed as sliced: lip behind each 608 1.60 thick (drawn 1.50), crank pieces at whole layers. Guessed: crank pieces
    (standing) shrink 0 to 0.3 %, bearings 0 to 0.06 thin, every joint about 0.02 open, 0.03 per printed length."""
    import numpy as np
    g = np.random.default_rng(seed)
    z, thin, open_ = 1 - g.uniform(0, 0.003, n), lambda: g.uniform(0, 0.06, n), lambda: np.abs(g.normal(0, 0.03, n))
    room = g.uniform(*block, n) + 2 * (10.0 - 1.60) + g.normal(0, 0.03 * 2 ** 0.5, n) - 2 * C.BEARING_608["w"] + thin() + thin()
    used = 2 * C.SHAFT_FLANGE_T + SHOULDER_F + rear_shoulder + g.normal(0, 0.015 * 2 ** 0.5, n) + open_() + open_()
    for h in [_layered(END_T - TIP_05F)] + [_layered(SEG_L + TIP_SEG)] * 3 + [_layered(END_T)]:
        used = used + h * z + g.normal(0, 0.03, n)
    for _ in range(C.N_THROWS):
        used = used + 10.0 - thin() - thin() + S.SPACER_T + S.GAP + g.normal(0, 0.014, n) + open_() + open_()
    return room - used


def screw_reach():
    """How deep the crankpin screws sit in the pins, from the pin's end face, as printed."""
    up = _layered(END_L + SOCKET_ROOM + FLOOR_T) - END_L                                    # rear end: the seat is a floor
    bearings = 2 * 4.98 + S.SPACER_T
    down = SEG_L - _skin(SEG_L - END_L - SOCKET_ROOM - FLOOR_T)[0] - (END_L + S.GAP + 2 * 5.0 + S.SPACER_T - bearings - TIP_SEG)   # front end: it is a ceiling
    t = S.LOCK_WASHER["t"]
    print(f"CRANKPIN SCREWS M3 x {SCREW_L:g} with spring washer: tip {SCREW_L - t - up:.2f} (rear end) / {SCREW_L - t - down:.2f} mm (front end) inside the pin")
    short, long_ = SCREW_L - 0.29 - 1.1 - max(up, down) - 0.08, SCREW_L + 0.29 - 0.9 - min(up, down) + 0.08 + 0.2 + 0.05
    print(f"  worst: {short:.2f} (screw 0.29 short, washer 1.1 thick, seat 0.08 off), less the countersink {short - 0.35:.2f} mm of thread; deepest {long_:.2f}, thread is cut to {TAP_L:g}")
    wait = END_L - FREE_L + max(up, down)
    for l in (8.0, SCREW_L):
        print(f"  pin still on its ribs: an M3 x {l:g} stands {l - t - wait:.1f} mm inside its end with the washer pressed flat, {l - 2.2 - wait:.1f} before"
              f"{'' if l - 2.2 - wait > 0.8 else ': it cannot catch the thread'}")


def numbers():
    screw_reach()
    print("END PLAY at the rear bearing, 200,000 random engines (guessed spreads, see end_play())")
    for lab, block in (("block 216.2 to 216.8 (the pass mark)", (216.2, 216.8)), ("block 0.15 to 0.35 % short (half corrected)", (215.74, 216.18)), ("block 0.3 to 0.7 % short (shrinkage forgotten)", (214.98, 215.85))):
        for sh, now in ((SHOULDER_R + FLOAT - 0.6, "before"), (SHOULDER_R, "now")):
            e = end_play(sh, block)
            e.sort()
            print(f"  {lab:48s} rear shoulder {sh:.2f} ({now}): {e[len(e) // 2]:+.2f} mm ({e[len(e) // 40]:+.2f} to {e[-len(e) // 40]:+.2f}), no room left (under 0.03) in {100 * (e < 0.03).mean():.2f} %")

    def press(half, flats, t):       # each half flat carries a triangle of pressure; one flat alone needs twice as much
        return 12.0 * t / flats / (END_L * (2 * half) ** 2)
    print(f"PIN JOINTS, {JAM / 1000:.2f} N m, flats alone (no ribs, no friction). ASA / PETG squashes at {SQUASH:.0f} MPa, holds {YEARS:.0f} for years")
    e1 = math.sqrt(9 - 2.5 ** 2)
    for n, half, flats in (("engine #1: one flat, 0.5 deep", e1, 1), ("M01B front end, 6 mm, 2 flats", math.sqrt(9 - 4), 2), ("M01B thick end, 7.5 mm, 2 flats", math.sqrt(THICK_D ** 2 / 4 - 4), 2)):
        p = press(half, flats, JAM)
        print(f"  {n:34s} flat {2 * half:.1f} wide: {p:5.1f} MPa in a jam, safety factor {SQUASH / p:4.1f}; running all day {press(half, flats, RUN):.1f} MPa")
    b = 2 * math.sqrt(RIB_R ** 2 - (RIB_R - RIB_SQUEEZE - 0.03) ** 2)
    grip = END_L - FREE_L - 0.5      # the ramp of the rib and the chamfer of the pin do not hold (2.9 measured on the meshes)
    rib = b * grip * SQUASH
    print(f"  ribs: 4 x {rib:.0f} N; the screw has to pull about {4 * rib * 0.3 + 25:.0f} N (engine #1 had to be pressed in with about 280 N)")
    # the jam also bends the crank: a rod holds one pin while the two 608s hold the ends. Worst at throw 2 or 3
    half = C.BEARING_INNER_X + C.BEARING_608["w"] / 2
    x = abs(C.THROW_X[1])
    bend = JAM / R * (half - x) * (half + x) / (2 * half)
    r0, r1 = SLOT_FRONT["d"] / 2, S.COLLAR_D / 2
    seat = (r1 ** 2 - r0 ** 2) * SQUASH * (r0 + r1) / 2          # the land, crushed on one half
    ribs = 2 * rib * (END_L - 0.25 - grip / 2)                   # two ribs let go, two push back
    walls = SQUASH * 2 * math.sqrt(9 - 4) * END_L ** 2 / 4       # after that the flats themselves lie against the socket
    print(f"  bending in the same jam: {bend / 1000:.1f} N m at throw 2. Nothing moves up to {(ribs + seat) / 1000:.1f} N m (ribs {ribs / 1000:.1f}, land {seat / 1000:.1f}) = {(ribs + seat) / bend:.1f} x; "
          f"the plastic gives at {walls / 1000:.1f} N m = {walls / bend:.1f} x")
    print("LENGTH CHAIN from the front bearing (+ = further back than drawn)")
    x, worst, sq, k = 0.0, 0.0, 0.0, 0
    for n, drawn, made, tol in chain():
        if "bearing" in n:
            k += 1
            e, w = x + (made - drawn) / 2, worst + tol / 2
            print(f"  rod {k}: {e:+.2f} mm, likely within {math.sqrt(sq + (tol / 2) ** 2):.2f} of that, worst case {w:.2f}")
        x, worst, sq = x + made - drawn, worst + tol, sq + tol ** 2
    print(f"  end play at the rear bearing: {FLOAT - x:.2f} mm, likely within {math.sqrt(sq):.2f}; if everything is long at once {FLOAT - x - worst:+.2f}")
    print("  one land 0.08 high or low: moves everything behind it by 0.08, nothing else")
    import numpy as np
    r_mid = r_end = 0.0
    for n, _ in placed():
        v = trimesh.load(os.path.join(S.ASM, n + ".stl"), force="mesh").vertices
        r = np.hypot(v[:, 1], v[:, 2])
        mid = np.abs(v[:, 0]) <= S.SLOT_END_X
        r_mid, r_end = max(r_mid, r[mid].max(initial=0)), max(r_end, r[~mid].max(initial=0))
    print(f"FLOOR OPENING: the crank sweeps {r_mid:.2f} (opening {S.SLOT_HALF_Y}), beyond x = {S.SLOT_END_X:.0f} it sweeps {r_end:.2f} (opening {S.SLOT_END_HALF_Y})")


if __name__ == "__main__":
    if "--numbers" in sys.argv:
        numbers()
    else:
        if "--drawings" not in sys.argv:
            main()
        drawings_all()
