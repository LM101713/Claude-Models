"""v2/spec.py - every number the v2 parts share (the redesign for the 50 engines).

Engine #1 is NOT touched by anything in this folder: v2 reads the old config and fits, and never
writes them. A number that two v2 parts share lives here and nowhere else. Tolerances follow
the same idea as fits.py: change one number, rebuild.

Frames (same as engine #1): X = along the crank, +X = front (belt end); +Z up; crank angles from +Z
towards +Y. Bank A = -Y side (cylinders 2 4 6 8), bank B = +Y side (1 3 5 7).
Rod local frame: big-end centre at the origin, small end at +Z, thickness along X, +X = flute side (towards the
crank web next to it: front on bank B, rear on bank A), -X = flat side with the stop lip (towards the other rod).
Piston local frame: wrist-pin axis along X through the origin, crown at +Z, guide lug at +Y.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(ROOT, "v2")
for p in (os.path.join(ROOT, "tools"), os.path.join(ROOT, "cad"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import config as C  # noqa: E402,F401  (engine #1's numbers: read only)

LOCAL = os.path.join(V2, "parts", "local")     # moving parts, local frame, STL
ASM = os.path.join(V2, "parts", "asm")         # static parts, engine frame, STL
PRINT = os.path.join(V2, "parts", "print")     # print orientation, STL (what gets sliced)
STEP = os.path.join(V2, "parts", "step")
REG = os.path.join(V2, "parts", "reg")         # one json per module: see DESIGN.md "Part registry"

# ---------------------------------------------------------------------------
# Kept from engine #1 (interfaces: banks, heads, end plates, covers and shafts still fit)
# ---------------------------------------------------------------------------
R = C.CRANK_R                     # 13
ROD_L = C.ROD_LENGTH              # 62
BRG = C.BEARING_686               # 6 x 13 x 5
BUSH = C.BUSHING                  # 3 x 5 x 4 bronze
PIN3 = C.WRIST_PIN                # 3 x 20 dowel
RAIL_D = C.RAIL_DIA               # 3, stock 3 x 60 rods
RAIL_Y = C.RAIL_OFFSET            # 25.5 from the cylinder axis, valley side
HOLE = C.HOLE_COMP                # 0.10 on every printed round hole
CAVITY_R = C.CASE_INTERIOR_R      # 28
CRANK_DX = 0.0                    # v2: the crank sits centred under the bores (engine #1: 0.3 forward). The front
                                  # shaft's shoulder touches its 608 at the nominal position; all float is at the rear.

# ---------------------------------------------------------------------------
# M2.5 screws for the rod caps (new size in the engine; hex key 2.0 mm)
# ---------------------------------------------------------------------------
M25 = dict(d=2.5, head_d=4.5, head_h=2.5, l=10.0, clear=2.9, pilot=2.2)   # pilot: thread formed in plastic, hole printed lying
DRIVER_M25 = 4.4                  # shaft diameter of a 2.0 mm hex driver, with room
DRIVER_M3 = 5.0

# ---------------------------------------------------------------------------
# 1. ROD WITH A CAP (parts 09U + 09C)
# ---------------------------------------------------------------------------
ROD_T = BRG["w"]                  # 5.0: the bearing. The rod itself is 5.36: +2.42 flute side, -2.94 flat side (0.44 stop lip)
ROD_BOLT_Y = 9.25                 # screw axes this far each side of the rod axis (8.75 left only 0.6 mm of wall in the cap)
ROD_CAP_SEAT = -4.5               # screw heads sit on the cap at this height
ROD_CAP_BOTTOM = -9.3             # cap bottom under the bearing
ROD_SWEEP_MAX = 26.7              # nothing on the rod's big end may reach further from the crank axis than this
# ---------------------------------------------------------------------------
# 2. PISTON WITH AN OPEN PIN SLOT AND ONE KEEPER PLATE (parts 10 + 10K)
# ---------------------------------------------------------------------------
PISTON_D = 43.0                   # engine #1: 44. Closed banks hide the 1.3 mm of air, and even a badly printed engine never touches its bore
CROWN_Z = C.PISTON_PIN_TO_CROWN   # +12
SKIRT_Z = -C.PISTON_PIN_TO_SKIRT  # -7
BOSS_GAP = 0.37                   # rod small end to each piston boss (engine #1: 1.0). Less gap = less piston yaw; 0.3 to 0.4 is best
LUG_OD = C.LUG_OD                 # 9: the lug still runs in engine #1's bank slots
LUG_TOP, LUG_BOTTOM = C.LUG_TOP, -4.04             # engine #1: -2. Longer, for
LUG_BUSH_N = 4                    # 4 loose bushings (engine #1: 2 pressed in): 14.3 mm of guide on the rail, so it cannot jam like a drawer
KEEPER_SCREW_X = 13.5             # keeper screws (M3 x 8, thread formed in the bosses), outside the pin's ends

# ---------------------------------------------------------------------------
# 3. CRANK (05F, 05R, 06, 07, 08, M01B, M06B)
# ---------------------------------------------------------------------------
PIN_D = C.PIN_DIA                 # 6
PIN_AF = 4.0                      # two flats, this far apart (engine #1: one flat, 0.5 deep)
PIN_END = C.PIN_END_LEN           # 8 mm of pin inside each web
COLLAR_D = C.PIN_SHOULDER_D       # 7.5: only touches the bearing's inner ring
PIN_THICK_D = 7.5                 # the pin's REAR end is thicker than its front end (6), flats the same: a pin, segment or web the wrong way round does not go in
PIN_SEAT_D = 10.0                 # the collar widens to this on the web side: 27 mm2 on the plastic instead of 10
GAP = C.PIN_SHOULDER_L            # 0.75: rod to web
SPACER_T = 2 * GAP                # 1.5: loose spacer between the two bearings of a pin
CRANK_FLOAT = 1.2                 # room at the rear 608 (engine #1: 0.6, spread over both ends): the lying block shrinks more than the
                                  # standing crank pieces, and 0.6 was not enough. The crank does not wander: the pulley and its spacer
                                  # M04 hold the front shaft's shoulder against the front 608
LOCK_WASHER = dict(od=5.6, t=1.0) # spring washer DIN 7980 for M3, one under each of the 8 crankpin screws (M3 x 10 then): one hot day in a truck
                                  # takes the clamp out of a bare screw in plastic
# along one throw, from the front web face (+THROW/2) to the rear web face (-THROW/2):
#   printed land 0.75 (on the web) | bearing 5 | spacer 1.5 | bearing 5 | collar 0.75 (part of the pin)
THROW = C.THROW_INNER             # 13
ROD_DX = C.ROD_X_OFFSET           # 3.25: front rod +, rear rod -

# ---------------------------------------------------------------------------
# 4. ONE-PIECE BLOCK (part 01B = crankcase + valley beam), open underneath
# ---------------------------------------------------------------------------
FLOOR_Z = C.CASE_FLOOR_Z          # -32
SLOT_HALF_Y = 25.5                # half width of the opening in the floor (crank and screwdriver go in here)
SLOT_END_X = 96.0                 # beyond this |x| the opening narrows ...
SLOT_END_HALF_Y = 15.5            # ... to this (the shaft flange still passes), so the end plates still sit on a round seat
ROD_SLOT_Y = C.CASE_SLOT_HALF     # 15: rod slots in the bank faces, half length across the bank
ROD_SLOT_X = 4.75                 # ... half width along the crank
# the block's end webs hold the crank while it is built, so the crank keeps to these: pin screw heads inside r 15.75 and
# |x| 96.8 (with their spring washers), flange screw heads inside |x| 100.5, and a plain round 10 mm shaft from |x| 102 to
# 108.25. All of them can move CRANK_FLOAT to the rear until the front pulley is tight
# the centre catch: a rib in the block above the round middle of part 07 and a cap (01C) screwed on under it, like a main
# bearing that touches nothing while the engine runs. In a bump, a jam or a push on the hex key the crank can only move MID_GAP
# before they hold it. Sums: a 40 g bump then leaves 0.4 to 0.65 mm of wobble (0.75 in a hot truck) instead of ruining it;
# rods start to knock above about 0.8. Smaller than 0.4 rubs in too many engines, bigger lets it bend more
MID_X = (0.5, 6.5)                # along the crank. Part 07 is round (r 17) from x 8.5 to -1.5; behind that its 45 deg cone starts
MID_GAP = 0.55                    # all round, as drawn. Layer stairs, plastic spread and height eat 0.15 to 0.2 of it (tool paths and 1,000
                                  # simulated engines), so 0.35 to 0.4 is left in the real part: the number the sums above are made for

# ---------------------------------------------------------------------------
# 5. PAN WITH A BOARD TRAY (40B, 41B, 41T)
# ---------------------------------------------------------------------------
HALL_TOP_Z = -29.0                # the hall sensor's face, in holder 41H pushed up through the pan skin (web rim sweeps to -24)
HALL_KEEP_OUT = dict(x=(-91.2, -82.0), y=6.0, z=-28.0)   # that holder: nothing else in here above the pan skin
STAND_Z_TOP = -132.0              # top of the stand plate. Engine #1 needs -148 to get its board out from below; the drawer does not

# Minimum running gap between anything that turns or slides and anything else (except designed contacts)
MIN_GAP = 0.6


def rod_x(c):
    """Engine x of cylinder c's rod, bore and piston."""
    k = C.cyl_throw(c)
    return (C.BANK_A_CYL_X if C.cyl_bank(c) == "A" else C.BANK_B_CYL_X)[k]
