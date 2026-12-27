"""Every dimension of SB-05 SHUTTERBLOOM, in millimetres, degrees and seconds."""

import math

GOLDEN = 180.0 * (3.0 - math.sqrt(5.0))  # 137.50776... degrees

# --- the camera the reels are designed for ------------------------------------------
FPS = 30.0
SPIN = -1  # -1 = clockwise seen from above (a right-handed finger flick)

# --- reel blank -----------------------------------------------------------------------
R = 36.0            # reel radius
LAYER = 0.2
T_DISC = 3.0        # flat reels: disc thickness (15 layers), first colour
T_RELIEF = 0.8      # flat reels: raised figures (4 layers), second colour
CH_BED = 0.5        # bottom edge chamfer
CH_TOP = 0.6        # top edge chamfer

STEM_R = 3.0
STEM_FLUTES = 12
STEM_FLUTE_D = 0.35
STEM_ABOVE = 15.5   # free stem above the hub

# --- foot joint: two-start rounded thread + 45 degree centring cone --------------------
THR_R = 4.8         # mean radius of the foot's thread
THR_A = 0.5         # radial amplitude (thread depth = 2 x A)
THR_LEAD = 7.0      # two starts, so the profile repeats every 3.5 mm (flanks print at 43 deg)
THR_LEN = 4.4       # threaded length of the foot
THR_CLR = 0.22      # radial clearance added to the socket
SEAT = 2.0          # radial width and height of the 45 degree seat
SOCK_FLOOR = 0.6    # free space above the foot's plug
ROOF = 1.8          # solid plastic above the socket (bridged once, 11 mm)
HUB_H = SEAT + THR_LEN + SOCK_FLOOR + ROOF  # 8.8

FOOT_R = THR_R + THR_A + SEAT  # 7.3
FOOT_GRIP = 2.6     # height of the fluted grip band
TIP_H = 10.0        # tip to underside of the reel
TIP_R = 1.4         # ball radius of the tip

# --- materials ---------------------------------------------------------------------------
RHO = 1.24e-3       # PLA, g/mm3
COL = {"charcoal": "2B2D31", "orange": "FF6A13", "bone": "F2EEE4"}


def rpm_for(angle_per_frame, fps=FPS):
    """Spin speed at which the reel turns angle_per_frame degrees between two frames."""
    return angle_per_frame / 360.0 * fps * 60.0


RPM_BLOOM = rpm_for(GOLDEN)              # 687.5
RPM_REVERSE = rpm_for(360.0 - GOLDEN)    # 1112.5
