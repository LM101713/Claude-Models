"""SKYHOOK SH-05 - every dimension in one place (mm, degrees).

Global frame: desk at z = 0, rocket axis on z, the hook points along +X,
the engraved name faces -Y (the "front" when the hook points right).

Three printed parts, all printed in their assembled orientation:
  PAD   launch pad, with a threaded spigot          (z  0   .. PAD_H + spigot)
  CORE  rocket body + 3 fins + headphone hook       (z PAD_H .. PAD_H + CORE_H)
  NOSE  ogive nose cone, threaded into the core top (z PAD_H + CORE_H .. tip)
"""
import math

# ----------------------------------------------------------------- rocket body
BODY_D = 50.0                      # body tube diameter
R = BODY_D / 2.0
CORE_H = 246.0                     # core part height (fits a 256 mm printer with margin)
SEAM_AZ = 180.0                    # where the B-rep seam sits (away from fins, hook and name)
BED_CHAMFER = 0.6                  # 45 deg chamfer on bed-contact edges (elephant foot)
# engine bell at the foot of the body (the threaded socket is inside it)
BELL_R = 23.5                      # bell mouth radius (sits on the pad)
THROAT_R = 21.0                    # narrowest point
THROAT_Z = 12.0                    # throat height above the pad
# stage-separation line (decorative groove)
GROOVES = (160.0,)                 # core-local z
GROOVE_W = 1.4
GROOVE_DEPTH = 0.6

# ----------------------------------------------------------------- launch pad
PAD_D = 150.0
PAD_H = 14.0
PAD_TOP_ROUND = 5.0                # radius on the pad's top outer edge
PAD_RING = False

# ----------------------------------------------------------------- fins (landing-leg fins)
FIN_AZ = (0.0, 120.0, 240.0)       # fin 0 sits directly under the hook (keeps earcups clear)
FIN_T = 7.0                        # thickness
FIN_TIP_R = 68.0                   # outer edge of the foot, from the axis (pad flat top ends at 70)
FIN_FOOT = 6.0                     # flat foot that stands on the pad
FIN_TIP_H = 34.0                   # height of the outer edge
FIN_TIP_RAKE = 3.0                 # outer edge leans in by this much at its top
FIN_UNDER_ANG = 50.0               # underside angle from horizontal (>45 = support-free)
FIN_LE_TOP = 150.0                 # leading edge reaches the body here (core-local z)
FIN_LE_CTRL = ((52.0, 46.0), (30.0, 100.0))   # Bezier controls of the swept leading edge (r, z)
FIN_EDGE_R = 3.2                   # rounding of the free edges
FIN_ROOT_FILLET = 5.0              # fin-to-body blend

# ----------------------------------------------------------------- hook: a swept J-arm
# Section (across the arm): crowned saddle on top, short flanks, 45 deg keel underneath, so
# the arm prints without supports whichever way its centre line turns in the XZ plane.
HOOK_AZ = 0.0
HOOK_W = 32.0                      # saddle width across the headband
HOOK_TOP = 6.0                     # flank top above the centre line
HOOK_CROWN = 1.4                   # extra height of the crown at the middle
HOOK_FLANK = 3.0                   # flank bottom below the centre line
HOOK_KEEL_R = 3.0                  # keel tip radius
HOOK_CORNER_R = 7.0                # saddle corner radius
HOOK_CROWN_R = 60.0
HOOK_SADDLE_Z = 226.0              # crown top at x = R + 20, core-local (global +PAD_H)
HOOK_SLOPE = 4.0                   # arm rises outward, so the headband settles toward the body
HOOK_BEND_X = 70.0                 # centre line turns up here (from the axis)
HOOK_BEND_R = 15.0                 # centre-line bend radius
HOOK_LIP_LEN = 7.5                 # straight lip above the bend
HOOK_LIP_FILLET = 6.0              # rounding of the lip top
HOOK_ROOT_FILLET = 7.0             # arm-to-body blend
# spine: fin 0 does not end at the body. It runs up the body as a 7 mm rib and sweeps out
# under the arm at 47 deg, so every layer of the arm has material under it (no supports).
SPINE = True
SPINE_ANG = 47.0                   # underside angle from horizontal (>45 = support-free)
SPINE_DEPTH = 21.0                 # rib bottom below the arm centre line, around the bend
SPINE_INNER = 8.0                  # rib top below the arm centre line (hidden inside the arm)
SPINE_FADE_ANG = 0.0               # rib tapers from the tangent point to here (angle round the bend)
SPINE_FADE_R = 32.0                # ...where its bottom is back inside the arm's keel (keel tip at 32.8)
SPINE_WAIST = 3.5                  # how far the rib stands off the body at its narrowest
SPINE_BLEND = 40.0                 # radius of the turn from the waist into the 47 deg line
SPINE_LE_PULL = 46.0               # lower Bezier handle of the rib's leading edge
GROOVE_SKIP = 9.0                  # the stage groove stops this far either side of the rib

# ----------------------------------------------------------------- nose cone
NOSE_L = 90.0                      # tangent ogive, 1.8 calibres
NOSE_TIP_R = 1.8                   # spherical blunt tip (safe, prints cleanly)
NOSE_LAND = 1.2                    # flat seating land on the core top (3 lines wide)
SEAT_CLEAR = 0.30                  # normal clearance on the 45 deg seat cone (UNVERIFIED)

# ----------------------------------------------------------------- threads (UNVERIFIED fits)
# One thread size for both joints (pad->core, core->nose), so one test coupon covers both.
THREAD_P = 4.0                     # pitch
THREAD_DEPTH = 1.4                 # radial depth of the male ridge
THREAD_MALE_ROOT_R = 13.6          # male core radius  -> male major diameter 30.0
THREAD_APEX_W = 0.6                # male crest flat (45 deg flanks give root width 3.4)
THREAD_CLEAR_R = 0.35              # radial clearance, per side (UNVERIFIED)
THREAD_CLEAR_A = 0.30              # axial clearance on each flank (UNVERIFIED)
MALE_THREAD_LEN = 10.5             # threaded length on each male spigot (~2.6 turns)
SPIGOT_LEN = 12.0                  # pad spigot height above the pad top
SOCKET_DEPTH = 14.0                # female socket depth (2 mm deeper than the spigot)
MOUTH_CHAMFER = 1.2                # 45 deg lead-in at each socket mouth

# derived thread radii
THREAD_MALE_APEX_R = THREAD_MALE_ROOT_R + THREAD_DEPTH                  # 15.00
THREAD_ROOT_W = THREAD_APEX_W + 2 * THREAD_DEPTH                        # 45 deg flanks
THREAD_FEM_ROOT_R = THREAD_MALE_APEX_R + THREAD_CLEAR_R                 # 15.35 (socket bore)
THREAD_FEM_APEX_R = THREAD_MALE_ROOT_R + THREAD_CLEAR_R                 # 13.95 (female crest)


def _male_half_w(r):
    return THREAD_ROOT_W / 2 - (r - THREAD_MALE_ROOT_R)


THREAD_FEM_ROOT_W = 2 * (THREAD_P / 2 - _male_half_w(THREAD_FEM_ROOT_R) - THREAD_CLEAR_A)
THREAD_FEM_APEX_W = 2 * (THREAD_P / 2 - _male_half_w(THREAD_FEM_APEX_R) - THREAD_CLEAR_A)

# ----------------------------------------------------------------- name engraving
TEXT = "SKYHOOK"
TEXT_FONT = "assets/InterDisplay-Bold.otf"
TEXT_SIZE = 8.6                    # font size (cap height ~ 0.73 x size)
TEXT_TRACK = 2.6                   # extra space between letters
TEXT_AZ = 270.0                    # faces -Y
TEXT_Z_CENTER = 200.0              # core-local height of the word's middle
TEXT_DEPTH = 0.6                   # deboss depth
TEXT_SIDES = (270.0,)              # add 90.0 to engrave the back too

# ----------------------------------------------------------------- printers (build volumes)
PRINTERS = {
    # Bambu Lab H2C, single-nozzle 305 x 320 x 325; 300 x 320 x 325 in dual-nozzle mode
    # (Bambu blog spec). The conservative figure is used.
    "Bambu Lab H2C": (300.0, 320.0, 325.0),
    "Bambu Lab X1C / P1S / P2S / A1 (256 class)": (256.0, 256.0, 256.0),
    "Bambu Lab A1 mini": (180.0, 180.0, 180.0),
}

# ----------------------------------------------------------------- headphone envelopes
# Generic over-ear shapes used for the clearance check and the renders. These are
# representative assumptions, not measurements of any particular model.
#   height: top of the headband's inner surface -> bottom of the earcups (hanging)
#   gap: distance between the two ear-pad faces at rest
HEADPHONES = {
    "S compact":  dict(height=178.0, band_w=30.0, band_t=12.0, gap=110.0, cup_h=86.0,  cup_w=70.0, cup_t=38.0, mass=0.22),
    "M typical":  dict(height=198.0, band_w=38.0, band_t=15.0, gap=120.0, cup_h=98.0,  cup_w=80.0, cup_t=44.0, mass=0.30),
    "L studio":   dict(height=225.0, band_w=50.0, band_t=20.0, gap=130.0, cup_h=110.0, cup_w=92.0, cup_t=54.0, mass=0.45),
}

# ----------------------------------------------------------------- materials (for estimates)
PLA_DENSITY = 1.24                 # g/cm3
PETG_DENSITY = 1.27


def ogive_rho():
    """Radius of the tangent-ogive arc."""
    return (R * R + NOSE_L * NOSE_L) / (2 * R)


def z_core0():
    return PAD_H


def z_nose0():
    return PAD_H + CORE_H


def hook_section():
    """Arm cross-section polygon (w across the band, h up from the centre line) + radii."""
    hk = HOOK_FLANK + HOOK_W / 2
    pts = [(0.0, -hk), (HOOK_W / 2, -HOOK_FLANK), (HOOK_W / 2, HOOK_TOP), (0.0, HOOK_TOP + HOOK_CROWN),
           (-HOOK_W / 2, HOOK_TOP), (-HOOK_W / 2, -HOOK_FLANK)]
    radii = [HOOK_KEEL_R, 2.0, HOOK_CORNER_R, HOOK_CROWN_R, HOOK_CORNER_R, 2.0]
    return pts, radii


def hook_path_z(x):
    """Centre-line height (core-local) of the straight part of the arm at radius x."""
    s = math.tan(math.radians(HOOK_SLOPE))
    return HOOK_SADDLE_Z - (HOOK_TOP + HOOK_CROWN) + (x - (R + 20.0)) * s


def hook_outer_x():
    """Approximate outermost point of the arm, from the axis (design guide only; the report
    uses the measured mesh, 101.7 mm at the current settings)."""
    return HOOK_BEND_X + HOOK_BEND_R + HOOK_FLANK + HOOK_W / 2


HOOK_REACH = hook_outer_x() - R    # body surface -> outer face of the lip
