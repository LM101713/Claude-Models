"""
SR10 parameters: every dimension the generator uses, in one place.

Frame (assembly / world): X forward, Y left, Z up, millimetres.
Origin: on the ground, at the mid-point of the wheelbase on the centre line.
Every number here is either LOCKED (given hardware, rule) or DESIGN (a choice made
in this generator, with the reason next to it). Edit, rerun `python sr10.py`, and all
geometry, fastener lengths, the BOM and every check are regenerated.
"""

import math

# ----------------------------------------------------------------------------------------
# Print and fit rules (LOCKED by the brief)
# ----------------------------------------------------------------------------------------
CLR_R = 0.20          # radial clearance of bolt pass-throughs (M3 -> 3.4): slip fit
FIT_PRESS = 0.15      # diametral allowance of bearing seats (light press in PAHT-CF; ream if tight)
FIT_SLIP = 0.25       # per-side allowance of slip pockets (battery, ESC, servo, receiver)
WALL_MIN = 3.0        # minimum wall around every M3/M4 hole (checked from geometry)
POCKET_WALL_MIN = 2.0 # minimum wall around nut pockets / head counterbores (DESIGN, reported)
BED = (256.0, 256.0)  # usable bed, every part must fit flat
BED_MARGIN = 3.0      # keep parts this far inside the bed edge (DESIGN)
OVERHANG_DEG = 45.0   # unsupported faces steeper than this from vertical count as overhang
SEG = 64              # circle tessellation

# ----------------------------------------------------------------------------------------
# Fasteners (LOCKED: socket-head cap screws + nylon-insert lock nuts, ISO 4762 / DIN 985)
# ----------------------------------------------------------------------------------------
FAST = {
    "M3": dict(d=3.0, head_d=5.5, head_h=3.0, nut_af=5.5, nut_h=4.0, pitch=0.5,
               lens=[6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 30, 35, 40, 45, 50, 55, 60]),
    "M4": dict(d=4.0, head_d=7.0, head_h=4.0, nut_af=7.0, nut_h=5.0, pitch=0.7,
               lens=[8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50]),
}
# Heat-set brass insert, M3 x 5.7 long, 4.6 knurl OD (CNC-Kitchen / Ruthex pattern). Pocket: 4.0 bore,
# 6.4 deep where blind (0.7 melt relief); through the 6 mm lugs. Supplier minimum wall is 1.8 mm.
INSERT_L = 5.7
INSERT_OD = 4.6
INSERT_HOLE = 4.0
INSERT_DEPTH = 6.4
INSERT_EYE_R = 5.2        # boss radius round an insert pocket: 3.2 mm wall
INSERT_MIN_ENGAGE = 4.5   # screw thread inside the insert (mm)
for _k, _f in FAST.items():
    _f["hole"] = _f["d"] + 2 * CLR_R             # 3.4 / 4.4 pass-through
    _f["cb_d"] = _f["head_d"] + 2 * 0.35          # head counterbore 6.2 / 7.7
    _f["cb_h"] = _f["head_h"] + 0.2               # 3.2 / 4.2 deep
    _f["pocket_af"] = _f["nut_af"] + 2 * CLR_R    # hex pocket across flats 5.9 / 7.4
    _f["boss_r"] = _f["hole"] / 2 + WALL_MIN      # smallest boss radius that meets the wall rule
FAST["INS"] = dict(hole=INSERT_HOLE)     # hole class for the wall check only
NUT_MIN_PROTRUDE = 1.0   # thread must pass fully through the nylon insert (>= 2 pitches)
NUT_MAX_PROTRUDE = 6.0   # longest acceptable stick-out past a nut (DESIGN)

# ----------------------------------------------------------------------------------------
# Bearings (LOCKED) : (bore, OD, width)
# ----------------------------------------------------------------------------------------
MR105 = (5.0, 10.0, 4.0)
B6700 = (10.0, 15.0, 4.0)
SEAT_MR105 = MR105[1] + FIT_PRESS    # 10.15
SEAT_6700 = B6700[1] + FIT_PRESS     # 15.15
SHOULDER_MR105 = 7.6                  # bore of the shoulder behind an MR105 (clears inner race)
SHOULDER_6700 = 13.0                  # lip bore outside a 6700 (outdrive passes through)

# ----------------------------------------------------------------------------------------
# Vehicle layout (DESIGN)
# ----------------------------------------------------------------------------------------
WB = 260.0                 # wheelbase: 1/10 touring standard is 257; +3 for straight-line stability
XF, XR = WB / 2, -WB / 2   # front / rear axle x
Z_AX = 34.0                # axle height = tyre radius (68/2); diffs, input shafts and centre shaft share it
YW = 82.0                  # wheel centre |y|: 190 mm over the tyres (1/10 touring maximum)
RIDE = 6.0                 # chassis underside height (smooth-surface speed run)
T_CH = 6.0                 # chassis plate thickness (PAHT-CF; 6 mm needed to recess socket heads)
Z_CH_TOP = RIDE + T_CH     # 12.0

CAMBER_F = 1.5             # deg negative, front (LOCKED)
CAMBER_R = 1.0             # deg negative, rear (DESIGN: brief does not set it; touring baseline)
TOE_R = 2.0                # deg toe-in per side, rear (LOCKED)
CASTER = 4.0               # deg, front kingpin top rearward (DESIGN: straight-line self-centring)
STEER_MAX = 30.0           # deg inside-wheel lock checked each way
BUMP = 6.0                 # mm wheel travel up = bottom-out (chassis underside on the ground)
DROOP = 6.0                # mm wheel travel down = full droop (70 mm shock fully extended)

# ----------------------------------------------------------------------------------------
# Locked purchased parts
# ----------------------------------------------------------------------------------------
TIRE_OD, TIRE_W = 68.0, 26.0
RIM_OD, RIM_ID = 52.0, 46.0           # typical 1/10 touring wheel (envelope; inner cavity r = 23)
HEX_AF, HEX_L = 12.0, 5.0             # 12 mm hex hub
WHEEL_FACE_Y = 3.0                    # inner face of the hex hub, from the wheel centre plane, outward
AXLE_D = 5.0                          # CVD / axle journal in MR105

MOTOR_D, MOTOR_L = 36.0, 50.0         # 3650
MOTOR_SHAFT_D, MOTOR_SHAFT_L = 3.175, 15.0   # Hobbywing 3650: 3.175 x 15 from the can face
MOTOR_HOLE_PCD = 25.0                 # 2 x M3 on a 25 mm pattern (used as a vertical pair)
MOTOR_BOSS_D = 13.0                   # front-face bearing boss clearance (measure yours)

GEAR_MOD = 25.4 / 32                  # 32P = 0.79375 module; Mod 0.8 also covered by the slot
SPUR_T = 54
SPUR_OD = (SPUR_T + 2) * GEAR_MOD     # 44.45
SPUR_FACE = 6.0
PINION_T = (16, 28)
PINION_FACE = 8.0
PINION_BOSS = (5.0, 11.0)             # set-screw boss length, OD (boss faces the motor)
DIFF_RATIO = 2.8


def centre_distance(n_pinion, module):
    return (SPUR_T + n_pinion) * module / 2


CD_MIN = centre_distance(16, GEAR_MOD)          # 27.78 (32P 16T)
CD_MAX = centre_distance(28, 0.8)               # 32.80 (Mod0.8 28T)
SLOT_CD = (CD_MIN - 0.5, CD_MAX + 0.6)          # 27.28 .. 33.40 motor-axis travel

BATT = (140.0, 48.0, 38.5)            # tray pocket 140 x 48 (LOCKED); height = tallest 3S 5000 hard case found (139 x 47 x 38.5)
BATT_CLR = 0.5
STRAP_W = 20.0
ESC_BAY = (55.0, 45.0)
ESC_ENV = (53.0, 40.0, 38.5)          # Hobbywing QuicRun WP 10BL120 G2 is 52.8 x 39.8 x 38.2 (largest of the class)
ESC_AIR = 10.0                        # free air above the fan
RX_ENV = (36.0, 24.0, 14.0)           # covers Futaba R304SB-E 35.1 x 23.2 x 12.5
SERVO = (40.0, 20.0, 40.5)            # standard 20 kg servo (DS3218 class): case L x W x H
SERVO_EAR_L = 54.5                    # over the ears
SERVO_EAR_PITCH = (49.5, 10.0)        # 4 x M3 holes
SERVO_EAR_Z = 27.5                    # ear underside above case bottom
SERVO_EAR_T = 2.5
SERVO_OUT_FROM_END = 10.0             # output spline centre from the case end
SERVO_SPLINE_H = 4.0
HORN_R = 16.0                         # servo horn ball radius (a standard 25T alloy horn hole)
HORN_T = 4.0                          # horn arm thickness (alloy horn, M3 tapped)
HORN_BALL_DZ = HORN_T + 5.5                    # horn ball centre above the spline top
SHOCK_EYE_EYE = 70.0                  # LOCKED: fully extended
SHOCK_STROKE = 15.0                   # typical 70 mm touring/buggy shock
SHOCK_STATIC = 65.0                   # DESIGN: static length
SHOCK_BODY_D, SHOCK_SPRING_D = 14.0, 17.0
SHOCK_EYE_W, SHOCK_EYE_OD = 6.0, 9.0

# ----------------------------------------------------------------------------------------
# Reference drivetrain (NOT in the locked list: sized as a generic 1/10 shaft-drive set,
# check against the diffs / shafts you buy and edit here). See BOM "sourced to spec".
# ----------------------------------------------------------------------------------------
DIFF_BRG_Y = 20.0          # 6700 centres at +-20 -> outer faces +-22
DIFF_CASE_D = 24.0
RING_OD = 35.6             # 42T bevel ring, module 0.8 (2.8:1 with 15T pinion)
RING_Y = (3.5, 11.0)       # ring gear occupies this y band (one side of centre)
PINION_R_PITCH = 6.0       # 15T x 0.8 / 2 ; bevel pinion sits at x = ring pitch radius
BEVEL_PINION_OD = 14.0
BEVEL_PINION_X = (12.5, 20.5)
OUTDRIVE_D, OUTDRIVE_Y = 12.0, (22.0, 30.0)
CVD_SHAFT_D = 6.0
CVD_JOINT_D = 13.0
CUP_D, CUP_L = 12.0, 10.0  # input / centre-shaft cups (universal or dogbone)
CENTER_SHAFT_D = 5.0

# ----------------------------------------------------------------------------------------
# Gearbox (GB) local frame: origin at the diff centre (world z = Z_AX), +x toward the car
# centre, y lateral. Front GB = Rz(180) about the front axle; rear GB = identity.
# ----------------------------------------------------------------------------------------
GB_X = (-23.0, 23.0)       # box body
GB_Y = 24.0                # half width (diff walls)
GB_ZBOT = Z_CH_TOP - Z_AX  # -22.0 : sits on the chassis
GB_ZTOP = 22.5             # flat cap top (prints top-down)
GB_CAV_R = 19.5            # diff chamber (clears the 35.6 ring gear by 1.7)
GB_CHAMFER = 6.0
NOSE_R = 10.5
BRG1_X = (23.0, 27.0)      # first input-shaft MR105
BRG2_X_F = (37.0, 41.0)    # front: second MR105 in the long nose
NOSE_END_F = 42.5
NOSE_END_R = 28.5          # rear: short nose, second bearing lives in the motor mount
CUP_X_F = (44.0, 54.0)
SPUR_X = 33.5              # rear spur centre (local x)
SPUR_HUB = (29.0, 37.5, 16.0)   # x0, x1, OD of the spur adapter hub (sourced)
MOTOR_PLATE_T = 5.0            # web under the motor: capped by the 15 mm motor shaft (see README)
MOTOR_PLATE_X0 = 43.0          # pinion-side face of the web (local); motor face at X0 + T
MOTOR_FRAME_X0 = 38.0          # stiffening frame on the pinion side runs from here to X0 (10 mm deep section)
ALU_PLATE_T = 3.0              # optional CNC 6061 plate replacing the motor-side 3 mm of the web
BRG2_X_R = (MOTOR_FRAME_X0 + 1.5, MOTOR_FRAME_X0 + 1.5 + 4.0)   # second input-shaft MR105, in the motor-mount frame
CUP_X_R = (MOTOR_PLATE_X0 + MOTOR_PLATE_T + 1.0, MOTOR_PLATE_X0 + MOTOR_PLATE_T + 11.0)
GB_COLS = [(-28.0, 12.0), (-28.0, -12.0), (25.0, 14.0), (25.0, -14.0)]  # through-bolts (outer pair also clamps the tower)
GB_COL_R = 5.0
CAP_PAD_T = 7.0            # cap pad thickness above the split, at the columns
LUG_W = 6.0                # hinge lug thickness along x
LUG_GAP = 0.2              # axial clearance arm <-> lug
LA_BLOCK = 12.0            # lower-arm hinge block half length (x)
UA_BLOCK = 6.0             # upper-arm hinge block half length
OUT_BOSS = 6.0             # outer arm boss half length (between upright fork lugs)

# Suspension hard points, world, front-left (rear-left = Rz180 of front-right)
Y_LI, Z_LI = 26.0, 18.3    # lower arm inner hinge axis
Y_UI = 32.0                # upper arm inner hinge axis (z = upper outer pivot z: level arm)
KP_Y = -17.0              # kingpin crosses the axle this far inboard of the wheel centre (wheel frame); clears the rim with the kingpin screw head
UPR_PIV_Y = -28.0          # upright arm pivots (wheel frame y): 11 mm from the kingpin so ear, boss and arm eye clear
UPR_PIV_Z = 17.0           # +- (wheel frame z)
KN_BOSS_S = (8.0, 15.8)    # knuckle kingpin bosses, distance along the kingpin (nut pocket in the inner end)
CH_EAR_S = (16.0, 21.5)    # C-hub ears along the kingpin (screw head on the outer face)
KN_HOUSING = (-12.0, 2.5)  # knuckle / carrier bearing housing, wheel-frame y
BRG_W_OUT = (-1.5, 2.5)
BRG_W_IN = (-12.0, -8.0)

# Shock geometry (local GB x for the shock plane; world y,z)
SHOCK_X = -28.0            # shock plane, GB-local x (outboard of the axle)
SHOCK_LO = (47.5, 23.7)    # lower eye (y, z) on the lower arm at static
SHOCK_UP_Y = 28.0          # upper eye y on the tower; z solved for SHOCK_STATIC
TOWER_X = (-43.5, -38.5)   # tower plate, GB-local x
TOWER_TAB_Z = (CAP_PAD_T, CAP_PAD_T + 5.0)   # tab on the cap pads, GB-local z

# Steering (world, front-left; right side mirrored)
SERVO_POS = (33.0, 26.0)        # servo case rear-end x, centre y (long axis along x)
SERVO_Z0 = Z_CH_TOP + 1.0       # case bottom
BC_PIVOT = (96.0, 36.0)         # bellcrank pivot posts (tie-rod arm along x -> ball moves laterally, like a rack)
BC_Z = (45.36, 49.36)            # bellcrank plate z
TR_ARM = (111.0, 37.8)           # bellcrank tie-rod ball (x, y): placed with KN_ARM for near-zero bump steer and >= 30 deg
                                # between tie rod and knuckle arm at full lock (the first layout was 14 deg from toggle)
DL_ARM = (86.0, 36.0)           # bellcrank drag-link pivot (x, y): parallelogram
DL_BALL = (86.0, 0.0)           # servo-link ball on the middle of the drag link (insert boss)
DL_BOSS_T = 6.2                 # drag-link thickness at the ball (takes a 5.7 insert)
KN_ARM = (-20.0, -20.0, 5.8455)   # knuckle steering ball, wheel frame: mid-height, arm nearly straight back from the kingpin
TR_DZ = 0.54                    # bellcrank ball sits this much above the knuckle ball (tie rod aims at the instant centre)

# ----------------------------------------------------------------------------------------
# Chassis plan (DESIGN)
# ----------------------------------------------------------------------------------------
CH_X = (-186.0, 186.0)
CH_JOINT_X = 0.0
CH_HALF_W_MID = 70.0       # between the wheels
CH_HALF_W_AXLE = 20.5      # under the gearboxes, inside the arm hinges
BATT_X0 = -76.0            # battery rear end (tray clears the motor plate by 2.5)
STRAP_X = (-50.0, 30.0)    # strap centres along x
ESC_X0, ESC_Y0 = -27.0, 11.5   # bay corner; the 55 mm side runs across the car (y), 45 mm along x
RX_POS = (36.0, 39.0)      # receiver pad corner (x0, y0); receiver long side along x, beside the servo
JOINT_BOLT_X = 16.0        # splice bolts at +-this from the joint

# ----------------------------------------------------------------------------------------
# Aero / bumpers (DESIGN)
# ----------------------------------------------------------------------------------------
SPLITTER_X = (172.0, 214.0)
SPLITTER_HALF_W = 86.0
SPLITTER_T = 4.0
BUMPER_F_X = (172.0, 198.0)
BUMPER_R_X = (-198.0, -172.0)
BUMPER_H = 18.0
WING_SPAN = 196.0
WING_CHORD = 52.0
WING_Z = 122.0             # flat (upper) face of the wing
WING_X_TE = -192.0         # trailing edge x
WING_AOA = 6.0             # deg, leading edge down (downforce)

# Speed estimate (for the README / BOM table only)
VOLT_3S = 11.1
LOAD_FACTOR = 0.85


def wheel_circ():
    return math.pi * TIRE_OD


# ----------------------------------------------------------------------------------------
# Upper deck (centre spine) and M3 standoffs (DESIGN)
# ----------------------------------------------------------------------------------------
STANDOFF_L = 30.0          # M3 female-female hex standoff, 5.5 AF, on the inner gearbox through-bolts
STANDOFF_AF = 5.5
DECK_T = 5.0
DECK_Z0 = Z_AX + CAP_PAD_T + STANDOFF_L      # 71.0 : underside of the spine
DECK_HALF_W = 17.0         # spine half width
DECK_WAIST = (55.0, 93.0, 12.0)   # x0, x1, half width: clears the servo-horn rod end
