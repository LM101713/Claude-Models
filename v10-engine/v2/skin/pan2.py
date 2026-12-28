"""40B oil pan with a rear door, 41B floor panel with drawer rails, 41T board tray, 41H hall sensor holder.

    python3.13 v2/skin/pan2.py                # build, export, registry (about half a minute)

Same Blender code path as tools/skin/parts/pan.py; the outside of the pan is engine #1's. What is new:
  rear     behind the magnetic bellhousing the rear wall has a U-shaped opening. It is open at the pan's
           bottom edge, so nothing in it has to be bridged when the pan prints skin down
  drawer   the board sits on tray 41T. Its 45 deg ridges run in 45 deg grooves in two guide walls on the
           floor panel (flat on the bed, no overhang), USB end to the rear, held by ONE M3 x 8 screw
  floor    panel 41B: 4 screws instead of 6; its rear lip closes the bottom of the opening
  hall     the sensor rides in holder 41H, pushed up through the skin from inside the pan. A boss printed on
           the pan itself is not possible: the skin lies on the print bed
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec as S  # noqa: E402  (also puts tools/, cad/ and the repo folder on the path)

from skin import bpyutil as U, engrave as EN  # noqa: E402
from skin.params import P  # noqa: E402
from skin.parts import pan as P1  # noqa: E402  (engine #1's pan: shared outline numbers)

C = S.C
D = P1._d()
XR, XF = D["X0"], D["X1"]                              # pan rear and front faces
ZT, ZB, ZS, ZF = D["ZT"], D["ZB"], D["ZS"], D["ZF"]    # skin top, pan bottom, skin underside, top of the floor ring
IX0, IX1, IY1 = D["IX0"], D["IX1"], D["IY1"]           # inside of the rear, front and side walls
S45 = math.sqrt(0.5)

# ---------------------------------------------------------------------------
# This group's own numbers (every shared one comes from spec.py or skin/params.json)
# ---------------------------------------------------------------------------
# --- opening in the rear wall (half widths). The bellhousing leaves 57 mm free at the bottom, 48.9 at z -42
OPEN_LOW_HW, OPEN_HW = 48.0, 43.0      # down where the rails pass / above, where board, plugs and leads pass
OPEN_STEP_Z = -75.0                    # under this height the wide one, 45 deg between them
OPEN_TOP_Z = -45.0
OPEN_EDGE = 1.2                        # 45 deg edge inside: the leads bend round it
# --- drawer slide: a 45 deg ridge on the tray in a 45 deg groove (prints without supports both ways)
TRAY_Z0 = -87.7                        # tray underside: the bellhousing's floor is at -89, so the tray clears it by 1.3
TRAY_HW, TRAY_FLOOR, TRAY_WALL = 39.0, 2.2, 3.0
TRAY_TOP = -78.5                       # top of the tray's side walls
RIDGE, RIDGE_FLAT = 4.0, 0.6           # ridge depth (= half its height) and the flat on its tip
RIDGE_Z = TRAY_Z0 + 4.6                # ridge centre: starts 0.6 above the bed, clear of the first-layer squish
SLIDE = 0.35                           # gap between ridge and groove faces while it slides
SNUG = 0.10                            # ... in the last few mm: the closed drawer does not rattle
SNUG_L = 26.0                          # the groove tightens over this length at the front end
LEAD_IN = 1.0                          # the groove's mouth is this much wider, so the tray finds it
SIDE_GAP = 0.6                         # tray side to guide wall
RAIL_LIP, RAIL_WEB = 2.0, 3.2          # plastic above the groove / thickness of the guide wall under it
RAIL_OUT = TRAY_HW + SIDE_GAP + 6.0    # outside of the guide walls (floor opening: 49.5)
STOP_GAP = 0.5                         # ridge end to the closed groove end when the door is shut (second stop)
STOP_T = 3.0
# --- board (rev B: 90 x 70, holes 85 x 65), USB end to the rear
BOARD_X0 = XR + 1.25                   # board's rear edge, 1.25 inside the door
STANDOFF_H, STANDOFF_R = 5.0, 4.0      # 3 mm of solder joints + 2; with the floor just deep enough for an insert
BOARD_Z = TRAY_Z0 + TRAY_FLOOR + STANDOFF_H    # board underside
BOARD_T, PARTS_H = 1.6, 25.0           # room kept free above the board
USB_Y = C.PCB["h"] / 2 - (9.0 + 22.86 / 2)     # ESP32 centre line (tools/pcb/make_board.py: ESP_Y + ESP_ROW / 2)
USB_H = 13.4                           # window centre above the board. USB socket: 8.5 socket strip + 2.5 + 1.6 board + 1.3 = 13.9
USB_WIN = (16.0, 13.0)                 # window: a micro USB plug's body is up to 12 x 8.5; also fits without the 2.5 strip
# --- door (part of the tray)
DOOR_T, DOOR_LAP = 3.0, 3.0            # thickness, overlap on the pan's rear wall
DOOR_TOP_Z = -42.0
DOOR_SCREW_Z = -39.0                   # one M3 x 8, in a tab above the opening
DOOR_TAB = (8.0, -34.8)                # half width and top of that tab
DOOR_HOLE = 4.0                        # loose: the rails place the tray, the screw only holds it shut
GUSSET = 20.0                          # side walls rise to the door: a knock on the door's top edge does not snap it off
PULL = dict(y=-24.0, t=3.2, out=12.5, z1=-61.0, hole=9.0)   # fin to pull on, inside the bellhousing (19 mm deep)
# --- floor panel
PANEL_BACK = 0.3                       # its rear lip stays this far inside the pan's rear face: the bell must seat on the pan
LIP_GAP = 0.4                          # rear lip to tray above it and to the pan at its sides
PANEL_RIB = (3.2, 7.0)                 # the guide walls run on as low ribs to the front: a stiff panel
LOOM_X, LOOM_Y = (-100.5, -84.5), (-55.7, -47.5)   # hole for the leads from the controls, half in the pan's ledge, half in the panel
LOOM_EDGE = 1.2
# --- floor ring
FRONT_MID_HW, FRONT_MID_X = 23.0, 106.5            # shorter ledge under the motor (no room there for a fillet to carry it in print)
FRONT_MID_FILLET = 2.5                 # the motor comes down to z -93 with the 220 mm belt
# --- leads: they come up the rear corner post on the -Y side and run along the ceiling; from the eye over the
#     plugs they hang down with 130 mm free (motor 100), so the tray comes out 110 mm with everything plugged in.
#     Cut lengths: 12 V, knob, START and body ground 600, motor 350, hall 200
TIE_Z, TIE_R = (-85.5, -79.5), 3.7     # waist in that post for the first cable tie
EYES = [(-106.0, -24.0, "y"), (-86.0, 25.0, "x"), (20.0, 25.0, "x")]   # ceiling eyes: x, y, the way the lead runs (last two: motor)
EYE = dict(l=11.0, t=6.0, h=7.5, hole=(5.0, 2.4), bar=2.6)
# --- air: in through the floor panel, out through slots under the pan's shoulder (45 deg face, looks down)
VENT_W, VENT_PITCH, VENT_N, VENT_Y = 3.0, 8.0, 13, (67.5, 74.5)
# --- hall sensor (TO-92: 4.0 wide, 3.15 long, 1.52 thick), lying face up, legs to the front, then down
HALL_X = C.HALL_X - C.CRANK_DX + S.CRANK_DX        # under the middle of the rear end web
HALL_W, HALL_L, HALL_T = 4.0, 3.15, 1.52
HALL_SLOT_W, HALL_SLOT_H = 4.25, 1.75  # the slot it is pushed into
HALL_RIB = 0.2                         # one layer: two ribs press it up against the roof
HALL_ROOF = 1.0                        # plastic between sensor and magnet: it can never lift into the crank
HALL_STEM = (-3.7, 5.5, 6.0)           # stem: x from HALL_X, half width
HALL_LEGS = (8.6, -35.2)               # under this height the leg groove is wider: room for 3 soldered joints in heat-shrink
HALL_FIT = 0.3                         # stem to the hole in the skin, each side
HALL_PAD = 4.0                         # pad under the skin for the holder's screw
HALL_SCREW_DX = -11.5                  # its screw, towards the door: a hex key reaches it with the tray out
HALL_BASE_Z = ZS - 8.0                 # holder's underside: 4 mm of plastic under the screw head


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def prism_y(name, pts_xz, y0, y1):
    """Polygon in the XZ plane, extruded along Y."""
    return U.rot(U.prism(name, [(-x, z) for x, z in pts_xz], min(y0, y1), max(y0, y1)), 'Z', 90)


def add(a, b):
    return U.boolean(a, b, "UNION")


def cut(a, b):
    return U.boolean(a, b)


def _mirrored(pts):
    """Right half outline (y > 0, from the bottom up) -> closed symmetric outline."""
    return pts + [(-y, z) for y, z in reversed(pts)]


def _opening(off, z0):
    """Outline of the rear opening, `off` mm bigger all round, open at the bottom (z0)."""
    s = OPEN_LOW_HW - OPEN_HW
    k = off * (math.sqrt(2.0) - 1.0)                   # keeps the 45 deg step parallel
    return _mirrored([(OPEN_LOW_HW + off, z0), (OPEN_LOW_HW + off, OPEN_STEP_Z + k), (OPEN_HW + off, OPEN_STEP_Z + s + k), (OPEN_HW + off, OPEN_TOP_Z + off)])


def label(obj, text, p, n, right, size):
    """Text cut 0.5 mm into a flat face at p (n = outward normal, right = reading direction)."""
    return EN.engrave(obj, text, (p, n, right, size))


# ---------------------------------------------------------------------------
# 40B oil pan
# ---------------------------------------------------------------------------
def _outside():
    """Engine #1's outer shape (tools/skin/parts/pan.oil_pan, same numbers)."""
    PAN, r = D["PAN"], D["PAN"]["r"]
    Y1, SY1, ZSTEP = D["Y1"], D["SY1"], D["ZSTEP"]
    pan = P1._rbox("40B_oil_pan", XR, XF, -Y1, Y1, ZSTEP - 0.1, ZT, r)
    sump = P1._rbox("sump", XR, XF, -SY1, SY1, ZB, ZSTEP + 6.0, r)
    U.bevel_edges(sump, PAN["bottom_chamfer"], 1, lambda c, d: abs(c.z - ZB) < 0.3 and abs(d.z) < 0.1)
    add(pan, sump)
    for s in (-1, 1):
        yw, ys = s * Y1, s * SY1
        add(pan, U.prism("wedge", [(ys - s * 0.2, ZSTEP + 0.1), (yw, ZSTEP + 0.1), (ys - s * 0.2, ZSTEP - (Y1 - SY1))], XR + r + 1.0, XF - r - 1.0))
        lo, hi = sorted((yw - s * 0.2, yw + s * PAN["flange_out"]))
        fl = U.box("flange", XR + 8, XF - 8, lo, hi, ZT - PAN["flange_h"], ZT)
        U.bevel_edges(fl, 2.0, 1, lambda c, d: abs(d.y) > 0.9)
        add(pan, fl)
        yo = ys + s * PAN["rib_out"]
        lo, hi = sorted((ys - s * 0.3, yo))
        for z in PAN["rib_z"]:
            top = z + PAN["rib_h"] / 2
            rib = U.box("rib", XR + 14, XF - 14, lo, hi, z - PAN["rib_h"] / 2, top)
            U.bevel_edges(rib, PAN["rib_out"] * 0.7, 1, lambda c, d: abs(d.x) > 0.9 and abs(c.z - top) < 0.2 and abs(c.y - yo) < 0.2)
            for xb in P.STAND["bracket_x"]:
                g = P.STAND["bracket_w"] / 2 + 3.0
                cut(rib, U.box("rib_gap", xb - g, xb + g, -Y1 - 10, Y1 + 10, ZB - 1, ZT + 1))
            add(pan, rib)
    return pan


def _hollow(pan):
    """Inside space, floor ring with its 45 deg fillets, seat for the floor panel."""
    PAN, W = D["PAN"], D["W"]
    Y1, SY1, ZSTEP, ri = D["Y1"], D["SY1"], D["ZSTEP"], max(1.0, D["PAN"]["r"] - D["W"])
    PX0, PX1, PY1 = D["PX0"], D["PX1"], D["PY1"]
    cut(pan, P1._rbox("int_rail", IX0, IX1, -Y1 + W, Y1 - W, ZSTEP + W, ZS, ri))
    cut(pan, P1._rbox("int_sump", IX0, IX1, -IY1, IY1, ZF, ZS, ri))
    for s in (-1, 1):
        ys, yw = s * (SY1 - W), s * (Y1 - W)
        cut(pan, U.prism("int_wedge", [(ys - s * 0.2, ZSTEP + W + 0.1), (yw, ZSTEP + W + 0.1), (ys - s * 0.2, ZSTEP + W - (Y1 - SY1))], IX0 + ri + 1.0, IX1 - ri - 1.0))
    # floor opening: engine #1's, but open to the rear between the corner posts, and a shorter ledge under the motor
    lw, m = OPEN_LOW_HW, FRONT_MID_HW
    half = [(XR - 1, lw), (PX0, lw), (PX0, PY1), (PX1, PY1), (PX1, m), (FRONT_MID_X, m)]
    cut(pan, U.prism_z("floor_open", [(x, -y) for x, y in half] + [(x, y) for x, y in reversed(half)], ZB - 1, ZF + 1))
    # 45 deg fillets carry the ledge when the pan prints skin down: long sides as engine #1, now the ends too
    led, e = PAN["ledge"], 0.01
    for s in (-1, 1):
        add(pan, U.prism("fillet_side", [(s * PY1, ZF - e), (s * (IY1 + e), ZF - e), (s * (IY1 + e), ZF + led)], IX0 - e, IX1 + e))
        add(pan, prism_y("fillet_front", [(PX1, ZF - e), (IX1 + e, ZF - e), (IX1 + e, ZF + led)], s * m, s * (IY1 + 0.5)))
        add(pan, prism_y("fillet_rear", [(PX0, ZF - e), (IX0 - e, ZF - e), (IX0 - e, ZF + led)], s * lw, s * (IY1 + 0.5)))
    f = FRONT_MID_FILLET
    add(pan, prism_y("fillet_mid", [(IX1 - f, ZF - e), (IX1 + e, ZF - e), (IX1 + e, ZF + f)], -m - 1, m + 1))
    c = P.CLEARANCE
    cut(pan, P1._rbox("rabbet", D["RX0"] - c, D["RX1"] + c, D["RY0"] - c, D["RY1"] + c, ZB - 1, ZB + PAN["panel_t"], 3.0 + c))


def _rear_door(pan):
    """The opening behind the bellhousing, and the insert for the door's one screw."""
    z0 = ZB - 2.0
    cut(pan, U.prism("door_open", _opening(0.0, z0), XR - 1, IX0 + 0.5))
    ring = lambda off, x: [(x, y, z) for y, z in _opening(off, TRAY_Z0)]  # noqa: E731
    cut(pan, U.loft("door_edge", [ring(0.0, IX0 - OPEN_EDGE), ring(OPEN_EDGE + 0.5, IX0 + 0.5)]))
    add(pan, U.box("door_boss", XR + 1, XR + P.INSERT_DEPTH + 1.5, -5.0, 5.0, DOOR_SCREW_Z - 4.5, ZS + 0.5))
    cut(pan, U.cylinder("door_ins", P.insert_hole / 2, XR - 1, XR + P.INSERT_DEPTH, 0.0, DOOR_SCREW_Z, "X"))


def panel_screws():
    """The 4 corners of engine #1's 6: the middle pair was there because the board hung on the panel."""
    xs = [x for x, _ in P.pan_panel_screws]
    return [(x, y) for x, y in P.pan_panel_screws if x in (min(xs), max(xs))]


def _posts(pan):
    """Corner posts with the floor panel's inserts, ties for the leads, pan screws, stand bracket bosses."""
    for x, y in panel_screws():
        add(pan, U.cylinder("pillar", 4.5, ZF - 0.3, ZS + 0.1, x, y))
        cut(pan, U.cylinder("pillar_ins", P.insert_hole / 2, ZB + D["PAN"]["panel_t"] - 0.5, ZF + 6.0, x, y))
        if x < 0 and y < 0:                                # a waist, so the cable tie stays at its height
            z0, z1 = TIE_Z
            ring = U.cylinder("tie_ring", 5.2, z0, z1, x, y)
            cut(ring, U.loft("tie_core", [U.circle_ring(x, y, r, z) for r, z in ((4.6, z0 - 1), (4.6, z0), (TIE_R, z0 + 0.9), (TIE_R, z1 - 0.9), (4.6, z1), (4.6, z1 + 1))]))
            cut(pan, ring)
    for x, y, way in EYES:
        q = EYE
        hx, hy = (q["l"] / 2, q["t"] / 2) if way == "x" else (q["t"] / 2, q["l"] / 2)
        add(pan, U.box("eye", x - hx, x + hx, y - hy, y + hy, ZS - q["h"], ZS + 0.5))
        z = ZS - q["h"] + q["bar"]
        w = q["hole"][0] / 2
        hx, hy = (w, 10.0) if way == "x" else (10.0, w)
        cut(pan, U.box("eye_hole", x - hx, x + hx, y - hy, y + hy, z, z + q["hole"][1]))
    for x, y in P.PAN_SCREWS:
        cut(pan, U.cylinder("pan_screw", P.hole["M3_CLEAR"] / 2, ZS - 1, ZT + 1, x, y))
        cut(pan, U.cylinder("pan_cbore", P.hole["M3_CBORE"] / 2, ZS - 1, ZT - 2.5, x, y))
    ST, SY1 = P.STAND, D["SY1"]
    for xb in ST["bracket_x"]:
        for s in (-1, 1):
            for dx in (-8.0, 8.0):
                add(pan, U.cylinder("br_boss", 4.5, *sorted((s * (SY1 - D["W"] + 0.1), s * (SY1 - 9.0))), xb + dx, ST["bracket_tab_z"], "Y"))
                cut(pan, U.cylinder("br_ins", P.insert_hole / 2, *sorted((s * (SY1 + 1), s * (SY1 - P.INSERT_DEPTH - 0.5))), xb + dx, ST["bracket_tab_z"], "Y"))


def _bulkhead(pan):
    """Motor slots in the front wall: engine #1's, both belt lengths."""
    za, zb = P.MOTOR_SLOT_BOTTOM, P.MOTOR_SLOT_TOP
    xa, xb = P.MOTOR_FACE_X - 1, XF + 1

    def slot(name, r, y, dz=0.0):
        s = U.cylinder(name, r, xa, xb, y, za + dz, "X")
        add(s, U.cylinder(name + "_b", r, xa, xb, y, zb + dz, "X"))
        return add(s, U.box(name + "_c", xa, xb, y - r, y + r, za + dz, zb + dz))
    rb = P.MOTOR["boss_d"] / 2 + P.MOTOR_BOSS_SLOT_CLEAR
    cut(pan, slot("boss_slot", rb, 0.0))
    cut(pan, U.prism("boss_arch", [(-rb * S45, za - rb * S45), (0.0, za - rb / S45), (rb * S45, za - rb * S45)], xa, xb))
    hp = P.MOTOR["hole_pitch"] / 2
    for dy in (-hp, hp):
        for dz in (-hp, hp):
            cut(pan, slot("bolt_slot", P.hole["M3_CLEAR"] / 2, dy, dz))


def _hall_seat(pan):
    """Hole in the skin for the sensor holder's stem, and a pad its screw cuts a thread into."""
    x0, x1, hw = HALL_X + HALL_STEM[0] - HALL_FIT, HALL_X + HALL_STEM[1] + HALL_FIT, HALL_STEM[2] + HALL_FIT
    xs = HALL_X + HALL_SCREW_DX
    add(pan, U.box("hall_pad", xs - 4.7, xs + 4.7, -HALL_STEM[2] - 0.2, HALL_STEM[2] + 0.2, ZS - HALL_PAD, ZS + 0.5))
    ring = lambda o, z: U.rrect_ring((x0 + x1) / 2, 0.0, x1 - x0 + 2 * o, 2 * (hw + o), 0.8 + o, z, segs_per_corner=6)  # noqa: E731
    cut(pan, U.loft("hall_hole", [ring(0, ZS - 1), ring(0, ZT - 0.5), ring(1.5, ZT + 1.0)]))   # wider on the bed side: first-layer squish
    cut(pan, U.cylinder("hall_pilot", C.M3_SELFTAP / 2, ZS - HALL_PAD - 1, ZT - 1.6, xs, 0.0))


def _air_and_leads(pan):
    """Air out under the shoulder; the pan's half of the hole for the leads from the controls."""
    for s in (-1, 1):
        for i in range(VENT_N):
            x = (i - (VENT_N - 1) / 2) * VENT_PITCH
            cut(pan, U.box("vent", x - VENT_W / 2, x + VENT_W / 2, *sorted((s * VENT_Y[0], s * VENT_Y[1])), -84.0, -48.0))
    (x0, x1), (y0, _) = LOOM_X, LOOM_Y
    cut(pan, U.box("loom", x0, x1, y0, -D["PY1"] + 1.0, ZB - 1, ZF + 12.0))
    # the two edges where this cut meets the 45 deg fillet are square: break them, wires lie on them
    a = LOOM_EDGE * math.sqrt(2.0)
    for x in (x0, x1):
        bar = U.box("loom_edge", -a / 2, a / 2, -a / 2, a / 2, -14.0, 14.0)
        U.rot(bar, 'Z', 45)
        U.rot(bar, 'X', 45)                                # its axis now runs along the fillet, up and outwards (-Y)
        U.move(bar, x, -D["PY1"] - 3.0, ZF + 3.0)
        cut(pan, bar)


def oil_pan():
    pan = _outside()
    _hollow(pan)
    _posts(pan)
    _rear_door(pan)
    _bulkhead(pan)
    _hall_seat(pan)
    _air_and_leads(pan)
    U.shade(pan)
    return pan


# ---------------------------------------------------------------------------
# 41B floor panel with the drawer's guide walls
# ---------------------------------------------------------------------------
def _apex(gap):
    """y where the two 45 deg faces of the groove would meet, for this gap to the ridge."""
    return TRAY_HW + RIDGE + gap * math.sqrt(2.0)


def tray_x1():
    """Front end of the tray."""
    return BOARD_X0 + C.PCB["w"] + 3.0


def floor_panel():
    t, xr = D["PAN"]["panel_t"], XR + PANEL_BACK
    z1 = ZB + t
    p = P1._rbox("41B_floor_panel", D["RX0"], D["RX1"], D["RY0"], D["RY1"], ZB, z1, 3.0)
    U.bevel_edges(p, 0.5, 1, lambda c, d: abs(c.z - ZB) < 0.01 and abs(d.z) < 0.1)       # first-layer squish must not jam it in its seat
    # rear lip: carries the pan's chamfer and rear face across the opening
    ch, w, hw = D["PAN"]["bottom_chamfer"], D["W"], OPEN_LOW_HW - LIP_GAP
    top = TRAY_Z0 - LIP_GAP
    add(p, prism_y("lip", [(D["RX0"] + 8, ZB), (xr + ch, ZB), (xr, ZB + ch), (xr, top), (xr + w, top), (xr + w, z1 + 6.0), (xr + w + 6.0, z1), (D["RX0"] + 8, z1)], -hw, hw))
    # guide walls
    inn, web, h = TRAY_HW + SIDE_GAP, RAIL_OUT - RAIL_WEB, _apex(SLIDE) - TRAY_HW - SIDE_GAP
    low = RIDGE_Z - h - 1.6                                # underside of the lower lip, at its tip
    x_end = tray_x1() + STOP_GAP
    prof = [(RAIL_OUT, z1 - 0.1), (RAIL_OUT, RIDGE_Z + h + RAIL_LIP), (inn, RIDGE_Z + h + RAIL_LIP), (inn, low), (web, low - (web - inn)), (web, z1 - 0.1)]

    def groove(x, gap):
        yf, yi = TRAY_HW + RIDGE - RIDGE_FLAT + max(0.4, gap * math.sqrt(2.0)), inn - 1.0
        return [(yi, RIDGE_Z - _apex(gap) + yi), (yf, RIDGE_Z - _apex(gap) + yf), (yf, RIDGE_Z + _apex(gap) - yf), (yi, RIDGE_Z + _apex(gap) - yi)], x
    stations = [groove(xr - 1.0, SLIDE + LEAD_IN * S45), groove(xr + 6.0, SLIDE), groove(x_end - SNUG_L, SLIDE), groove(x_end, SNUG)]
    for s in (-1, 1):
        add(p, U.prism("guide", [(s * y, z) for y, z in prof], xr, x_end + STOP_T))
        cut(p, U.loft("groove", [[(x, s * y, z) for y, z in pts] for pts, x in stations]))
        lo, hi = sorted((s * web, s * RAIL_OUT))
        add(p, U.box("rib", x_end, D["PX1"] - 6.0, lo, hi, z1 - 0.1, z1 + PANEL_RIB[1]))
    add(p, U.box("cross_rib", x_end, x_end + STOP_T, -web - 0.5, web + 0.5, z1 - 0.1, z1 + PANEL_RIB[1]))
    cut(p, prism_y("chamfer", [(xr - 4, ZB + ch + 4), (xr + ch + 4, ZB - 4), (xr - 4, ZB - 4)], -hw - 1, hw + 1))      # feet of the guide walls
    for x, y in panel_screws():                            # captive, as engine #1
        cut(p, U.cylinder("cap_clear", P.hole["M3_CLEAR"] / 2, ZB - 1, z1 - P.CAPTIVE_LIP_T, x, y))
        cut(p, U.cylinder("cap_lip", P.CAPTIVE_LIP_D / 2, ZB - 1, z1 + 1, x, y))
    # air in: under the motor (engine #1's, less the last pair: it cut the panel's edge) and under the driver
    for xs in ([P.MOTOR_FACE_X - 36 + i * 4.5 for i in range(7)], [-62.0 + i * 4.5 for i in range(7)]):
        for x in xs:
            for yc in (-20.0, 20.0):
                cut(p, U.box("vent", x - 1.2, x + 1.2, yc - 12, yc + 12, ZB - 1, z1 + 1))
    # the panel's half of the hole for the leads: open at the edge, so the panel drops away past them
    (x0, x1), (_, y1) = LOOM_X, LOOM_Y
    ring = lambda o, z: [(x0 - o, -62.0, z), (x1 + o, -62.0, z), (x1 + o, y1 + o, z), (x0 - o, y1 + o, z)]  # noqa: E731
    e = LOOM_EDGE
    cut(p, U.loft("loom", [ring(e + 0.5, ZB - 0.5), ring(0, ZB + e), ring(0, z1 - e), ring(e + 0.5, z1 + 0.5)]))
    U.shade(p)
    return p


# ---------------------------------------------------------------------------
# 41T board tray with its door
# ---------------------------------------------------------------------------
def board_holes():
    b = C.PCB
    cx = BOARD_X0 + b["w"] / 2
    return [(cx + sx * (b["w"] / 2 - b["inset"]), sy * (b["h"] / 2 - b["inset"])) for sx in (-1, 1) for sy in (-1, 1)]


def board_tray():
    assert BOARD_Z + BOARD_T + PARTS_H < min(OPEN_TOP_Z, ZS - EYE["h"]) - 5.0, "no room for the leads above the parts"
    z0, zf, hw, wi = TRAY_Z0, TRAY_Z0 + TRAY_FLOOR, TRAY_HW, TRAY_HW - TRAY_WALL
    x0, x1, xd = XR, tray_x1(), XR - DOOR_T
    bed = 0.5                                              # broken bed edges: first-layer squish must not rub
    t = U.prism("41T_board_tray", _mirrored([(hw - bed, z0), (hw, z0 + bed), (hw, TRAY_TOP), (wi, TRAY_TOP), (wi, zf)]), x0 - 0.5, x1)
    add(t, U.box("front_lip", x1 - 2.4, x1, -wi - 0.5, wi + 0.5, z0 + 0.5, BOARD_Z - 1.0))
    r = 1.6                                                # ramp: the tray climbs over the panel's rear lip by itself
    cut(t, prism_y("ramp", [(x1 - r, z0 - 0.01), (x1 + 0.01, z0 - 0.01), (x1 + 0.01, z0 + r)], -hw - 1, hw + 1))
    for s in (-1, 1):
        ring = lambda x, d: [(x, s * (hw - 0.5), RIDGE_Z - d - 0.5), (x, s * (hw + d - RIDGE_FLAT), RIDGE_Z - RIDGE_FLAT),  # noqa: E731,B023
                             (x, s * (hw + d - RIDGE_FLAT), RIDGE_Z + RIDGE_FLAT), (x, s * (hw - 0.5), RIDGE_Z + d + 0.5)]
        add(t, U.loft("ridge", [ring(x0 - 0.5, RIDGE), ring(x1 - 3.0, RIDGE), ring(x1, RIDGE - 1.6)]))   # pointed nose
        add(t, prism_y("gusset", [(x0 - 0.5, TRAY_TOP - 1), (x0 - 0.5, TRAY_TOP + GUSSET), (x0 + 0.5, TRAY_TOP + GUSSET), (x0 + GUSSET + 1.5, TRAY_TOP - 1)], s * wi, s * hw))
    # door: laps over the pan's rear wall, one tab for the screw
    lap = _opening(DOOR_LAP, z0)
    half = [(y, z) for y, z in lap[:3]] + [(OPEN_HW + DOOR_LAP, DOOR_TOP_Z), (DOOR_TAB[0], DOOR_TOP_Z), (DOOR_TAB[0], DOOR_TAB[1])]
    door = U.prism("door", _mirrored(half), xd, x0)
    U.bevel_edges(door, 0.8, 1, lambda c, d: abs(c.x - xd) < 0.01 and abs(d.x) < 0.1)
    add(t, door)
    cut(t, U.cylinder("door_clear", DOOR_HOLE / 2, xd - 1, x0 + 1, 0.0, DOOR_SCREW_Z, "X"))
    # USB window, wider on the outside
    zc = BOARD_Z + BOARD_T + USB_H
    ring = lambda o, x: [(x, y, z) for y, z, _ in U.rrect_ring(USB_Y, zc, USB_WIN[0] + 2 * o, USB_WIN[1] + 2 * o, 2.0 + o, 0, segs_per_corner=8)]  # noqa: E731
    cut(t, U.loft("usb", [ring(1.5, xd - 0.5), ring(0.0, xd + 1.0), ring(0.0, x0 + 1.0)]))
    # pull: a fin from the bed up, two fingers or a hook
    q = PULL
    xo = xd - q["out"]
    fin = prism_y("pull", [(xd + 0.5, z0), (xo + 3, z0), (xo, z0 + 3), (xo, q["z1"] - 6), (xo + 6, q["z1"]), (xd + 0.5, q["z1"])], q["y"] - q["t"] / 2, q["y"] + q["t"] / 2)
    U.bevel_edges(fin, 0.8, 1, lambda c, d: abs(d.y) < 0.1 and c.x < xd - 0.1 and c.z > z0 + 0.1)
    add(t, fin)
    cut(t, U.cylinder("pull_hole", q["hole"] / 2, q["y"] - 5, q["y"] + 5, xo + 6.3, q["z1"] - 9.5, "Y"))
    # board on 4 standoffs with inserts, holes right through: the screw tips are free
    for x, y in board_holes():
        add(t, U.cylinder("standoff", STANDOFF_R, zf - 0.3, BOARD_Z, x, y))
        cut(t, U.cylinder("standoff_ins", P.insert_hole / 2, z0 - 1, BOARD_Z + 1, x, y))
    # windows in the floor: air for the driver, and a finger can push the board up
    for i in range(3):
        xc = BOARD_X0 + 45.0 + (i - 1) * 24.0
        for s in (-1, 1):
            cut(t, U.rrect_prism("window", xc, s * 15.5, 18.0, 21.0, 3.0, z0 - 1, zf + 1))
    label(t, "12V OFF FIRST", (xd, 0.0, -49.5), (-1, 0, 0), (0, -1, 0), 5.0)
    label(t, "USB", (xd, USB_Y, zc + 10.0), (-1, 0, 0), (0, -1, 0), 4.0)
    label(t, "USB END", (x0 + 7.0, 0.0, zf), (0, 0, 1), (0, -1, 0), 5.0)       # the board also fits turned round: this says which way
    U.shade(t)
    return t


# ---------------------------------------------------------------------------
# 41H hall sensor holder
# ---------------------------------------------------------------------------
def hall_holder(engine1=False):
    """Stem goes up through the skin; the sensor is pushed in from the front under a closed roof, its legs bend
    down into a groove that the edge of the hole then closes. One screw. Nothing can lift out into the crank.
    engine1: flat top, for this pan on engine #1, whose sensor lies in a pocket in the crankcase floor."""
    x0, x1, hw = HALL_X + HALL_STEM[0], HALL_X + HALL_STEM[1], HALL_STEM[2]
    face, zb = S.HALL_TOP_Z, HALL_BASE_Z
    xs, ear = HALL_X + HALL_SCREW_DX, ZS - HALL_PAD
    top = ZT - 0.1 if engine1 else face + HALL_ROOF
    h = U.box("41H1_hall_plug_engine1" if engine1 else "41H_hall_holder", x0, x1, -hw, hw, zb, top)
    U.bevel_edges(h, 0.4, 1, lambda c, d: abs(c.z - top) < 0.01 and abs(d.z) < 0.1)
    add(h, U.box("base", x0 - 2.2, x1 + 2.4, -hw - 1.2, hw + 1.2, zb, ZS - 0.3))
    add(h, U.box("ear", xs - 4.5, x0, -hw, hw, zb, ear))
    # arm: the lead is tied to it, so a tug never reaches the sensor's legs
    add(h, U.box("arm", x0 - 1.0, x0 + 6.0, -17.0, -6.0, zb, zb + 5.2))
    for x in (x0 - 1.0, x0 + 6.0):
        cut(h, U.box("arm_waist", x - 1.0, x + 1.0, -13.8, -10.2, zb - 1, zb + 6))
    # slot for the body, open to the front; the legs turn down into a groove that widens for the soldered joints
    xl = HALL_X + HALL_L / 2 + 2.0
    w2, (wj, zj) = HALL_SLOT_W / 2, HALL_LEGS
    cut(h, U.box("leg_groove", xl, x1 + 1, -w2, w2, zb - 1, face))
    if not engine1:
        zs = face - HALL_SLOT_H
        cut(h, U.box("body_slot", HALL_X - HALL_L / 2 - 0.12, x1 + 1, -w2, w2, zs, face))
        cut(h, prism_y("leg_bend", [(xl + 0.1, zs + 0.1), (xl - 1.0, zs + 0.1), (xl + 0.1, zs - 1.0)], -w2, w2))
        for s in (-1, 1):
            add(h, U.box("press_rib", HALL_X - HALL_L / 2 - 0.3, HALL_X + HALL_L / 2 - 0.4, s * 1.2 - 0.35, s * 1.2 + 0.35, zs - 0.3, zs + HALL_RIB))
    ring = lambda w, x, z: [(x, -w, z), (x1 + 5, -w, z), (x1 + 5, w, z), (x, w, z)]  # noqa: E731
    k = wj / 2 - w2
    cut(h, U.loft("joint_groove", [ring(wj / 2, xl - 1.0, zb - 1), ring(wj / 2, xl - 1.0, zj), ring(w2, xl, zj + k)]))
    cut(h, U.cylinder("ear_clear", P.hole["M3_CLEAR"] / 2, zb - 1, ear + 1, xs, 0.0))
    U.shade(h)
    return h


def slide_test(panel, tray):
    """Test piece: the front 28 mm of the drawer, cut from the real parts. Tells the slide fit and the stop in half an hour."""
    x1 = tray_x1() + STOP_GAP + STOP_T
    out = []
    for name, part in (("T41_rail", panel), ("T41_tray", tray)):
        c = U.copy(part, name)
        U.boolean(c, U.box("slice", x1 - 28.0 - STOP_T, x1, -60.0, 60.0, ZB - 1, -60.0), "INTERSECT")
        out.append(c)
    return out


def hall_sensor():
    """The bought sensor's body, for the clearance checks."""
    f = S.HALL_TOP_Z
    return U.box("hall_sensor", HALL_X - HALL_L / 2, HALL_X + HALL_L / 2, -HALL_W / 2, HALL_W / 2, f - HALL_T, f)


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------
def _tm(obj):
    import numpy as np
    import trimesh
    me = obj.data
    return trimesh.Trimesh(np.array([v.co[:] for v in me.vertices]), [list(p.vertices) for p in me.polygons], process=True)


def _say(name, obj):
    m = _tm(obj)
    n = len(m.split(only_watertight=False))
    print(f"{name}: {m.volume / 1000:.1f} cm3, {m.extents[0]:.1f} x {m.extents[1]:.1f} x {m.extents[2]:.1f} mm, solids {n}, "
          f"valid {m.is_winding_consistent and m.volume > 0}, watertight {m.is_watertight}", flush=True)


def _out(obj, asm, prn, flip=False):
    """Engine frame -> parts/asm, print orientation (lowest point on z = 0) -> parts/print."""
    ok, msg = U.finalize(obj)
    assert ok, msg
    if asm:
        U.export_stl(obj, os.path.join(S.ASM, asm))
    if prn:
        if flip:
            U.rot(obj, 'X', 180)
        b = U.bbox(obj)
        U.move(obj, -(b[0] + b[1]) / 2, -(b[2] + b[3]) / 2, -b[4])
        U.export_stl(obj, os.path.join(S.PRINT, prn))
    _say((prn or asm)[:-4], obj)


def _elec_board():
    """Engine #1's board envelope (board + 22 mm of parts), moved to its place on the tray."""
    import trimesh
    m = trimesh.load(os.path.join(S.ROOT, "skin", "core", "elec_board.stl"))
    m.apply_translation((BOARD_X0 - m.bounds[0][0], 0, BOARD_Z - m.bounds[0][2]))
    m.export(os.path.join(S.ASM, "elec_board.stl"))


def export():
    U.reset_scene()
    pan, panel, tray, holder = oil_pan(), floor_panel(), board_tray(), hall_holder()
    tests = slide_test(panel, tray)
    label(pan, "40B", (-40.0, 25.0, ZS), (0, 0, -1), (0, 1, 0), 6.0)
    label(panel, "41B", (30.0, 0.0, ZB + D["PAN"]["panel_t"]), (0, 0, 1), (0, 1, 0), 6.0)
    label(tray, "41T", (tray_x1() - 7.5, 0.0, TRAY_Z0 + TRAY_FLOOR), (0, 0, 1), (0, 1, 0), 5.0)
    _out(pan, "pan.stl", "40B_oil_pan.stl", flip=True)
    _out(panel, "pan_panel.stl", "41B_floor_panel.stl")
    _out(tray, "board_tray.stl", "41T_board_tray.stl")
    _out(holder, "hall_holder.stl", "41H_hall_holder.stl")
    _out(hall_sensor(), "hall_sensor.stl", None)
    for t in tests + [hall_holder(engine1=True)]:
        _out(t, None, t.name + ".stl")
    _elec_board()
    E = dict(kind="static", qty=1)
    A = dict(E, material="ASA", brim=0, supports="none", group="pan")
    core = "skin/core/"
    reg = [
        dict(A, name="pan", file="pan.stl", partno="40B", title="oil pan with rear door", print="40B_oil_pan.stl", layer=0.2, walls=4, infill=15, note="skin on the bed, open floor up"),
        dict(A, name="pan_panel", file="pan_panel.stl", partno="41B", title="floor panel with the drawer rails", print="41B_floor_panel.stl", layer=0.2, walls=3, infill=15,
             note="flat on the bed; 4 captive M3 x 8"),
        dict(A, name="board_tray", file="board_tray.stl", partno="41T", title="board tray with rear door", print="41T_board_tray.stl", layer=0.2, walls=3, infill=20,
             note="floor on the bed; 4 inserts, 1 screw M3 x 8"),
        dict(A, name="hall_holder", file="hall_holder.stl", partno="41H", title="hall sensor holder", print="41H_hall_holder.stl", layer=0.12, walls=4, infill=40,
             note="base on the bed; 1 screw M3 x 8 cuts its own thread"),
        dict(E, name="hall_sensor", file="hall_sensor.stl", partno="E", title="hall sensor DRV5033 (body)", print=None, group="electronics"),
        dict(E, name="elec_board", file="elec_board.stl", partno="E", title="controller board rev B with its parts (envelope)", print=None, group="electronics"),
        dict(E, name="motor", file=core + "motor.stl", partno="H", title="NEMA17 motor", print=None, group="drive"),
        dict(E, name="belt", file=core + "belt.stl", partno="H", title="GT2 belt 210 mm", print=None, group="drive"),
        dict(E, name="pulley_20T", file=core + "pulley_20T.stl", partno="H", title="GT2 pulley 20T", print=None, group="drive"),
        dict(E, name="pulley_60T", file=core + "pulley_60T.stl", partno="H", title="GT2 pulley 60T", print=None, group="drive"),
        dict(E, name="spacer_M04", file=core + "spacer_M04.stl", partno="M04", title="pulley spacer", print=None, group="drive"),
    ]
    T = dict(kind="spare", partno="T41", material="ASA", layer=0.2, walls=3, infill=15, brim=0, supports="none", qty=1, group="test")
    reg += [dict(T, name="test_slide_rail", title="slide test: guide walls", print="T41_rail.stl", note="as the panel; the tray piece must slide in by hand and go snug at the end"),
            dict(T, name="test_slide_tray", title="slide test: tray", print="T41_tray.stl", note="as the tray"),
            dict(T, name="hall_plug_engine1", partno="41H1", title="hall holder with a flat top", print="41H1_hall_plug_engine1.stl", layer=0.12, walls=4, infill=40, group="pan",
                 note="only when this pan goes on engine #1: holds its sensor up in the pocket of its crankcase floor")]
    with open(os.path.join(S.REG, "pan2.json"), "w") as f:
        json.dump(dict(parts=reg), f, indent=1)


if __name__ == "__main__":
    export()
