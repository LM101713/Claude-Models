"""TICK concept study: shared parameters (mm, N, MPa). Concept-level numbers, nothing printed yet."""
import math

# --- material (PLA, printed flat, solid perimeters). ASSUMED datasheet-level values. ---------------
E_PLA = 2800.0      # MPa, printed, in-plane
UTS_PLA = 45.0      # MPa, printed flat
SF_N, SF_K, SF_FRAC = 2.0e6, 5.5, 0.10   # Ezeh & Susmel design curve: 10 % UTS at 2e6 cycles, slope 5.5


def life_strain(n):
    """Allowable peak strain for n cycles on the published PLA design curve (>90 % survival)."""
    return SF_FRAC * UTS_PLA * (SF_N / n) ** (1 / SF_K) / E_PLA


def life_cycles(eps):
    return SF_N * (SF_FRAC * UTS_PLA / (E_PLA * eps)) ** SF_K


# --- concept B, CALIBRE -------------------------------------------------------------------------------
class B:
    # frame: wheel centre = (0,0); thumb edge = +Y; print axis = Z
    T = 16.0                      # thickness = print height = width of the thumb edge
    X0, X1 = -39.0, 36.0          # body
    Y0, Y1 = -19.5, 9.0
    R_CORNER = 8.0
    X_ROOT = -35.0                # tick-leaf root
    Y_LEAF = -13.3                # tick-leaf top face
    RAIL = (1.6, 4.2)             # slider rail, y range
    # wheel, upper tier: scalloped rim = thumb grip and detent track
    N = 20
    RT = 12.0                     # tip radius: stands 3 mm proud of the thumb edge
    RHO = 1.75                    # scallop radius
    CREST = 0.80                  # crest land
    R_CREST = 0.25
    # wheel, lower tier: saw-tooth ratchet the key drives
    RR_TIP, RR_ROOT = 10.2, 8.9
    RR_PHASE = 14.0               # degrees: first drive face above the 3 o'clock line, wheel seated in a tick
    # tick leaf: root at left, nose at 6 o'clock
    LEAF_L = 35.0
    LEAF_H = 12.0
    LEAF_PROFILE = ((0, 1.5), (8, 0.95), (14, 1.5), (21, 1.8), (35, 1.15))   # (from root, thickness); optimise_leaf.py
    NOSE_R = 2.2
    NOSE_CLEAR = 0.35             # printed / FREE: nose tip to wheel tips
    # slider foot = moving fulcrum; distance from the leaf root
    FOOT = dict(FREE=12.0, SOFT=17.0, HARD=21.8)
    PRELOAD = dict(SOFT=0.12, HARD=0.10)
    # key: lever on a vertical-axis hinge, returned by a long J-leaf, pawl on its own soft finger
    HINGE = (31.0, 3.5)
    X_KEY = 28.4                  # right end of the pad
    PAD_X = 20.5                  # where the thumb presses
    PAWL = (9.15, 4.75)          # pawl lower inner corner at rest
    PAWL_BACK = 24.0              # slope of the pawl's back, degrees from vertical
    PAWL_R = 0.25
    FINGER_L, FINGER_T, FINGER_H = 16.0, 0.8, 7.0
    STROKE = 2.35                 # at PAD_X
    J_T, J_H, J_L = 0.8, 15.0, 32.0


def wheel_poly(p=B, phase=0.0, seg=24):
    from shapely.geometry import Point
    from shapely import affinity
    w = Point(0, 0).buffer(p.RT, 256)
    pitch = 2 * math.pi / p.N
    half = (pitch - p.CREST / p.RT) / 2           # half-angle of a scallop mouth
    hc = p.RT * math.sin(half)                    # half chord
    dc = p.RT * math.cos(half) + math.sqrt(p.RHO ** 2 - hc ** 2)
    for i in range(p.N):
        a = i * pitch
        w = w.difference(Point(dc * math.cos(a), dc * math.sin(a)).buffer(p.RHO, seg))
    w = w.buffer(-p.R_CREST, 12).buffer(p.R_CREST, 12)
    return affinity.rotate(w, math.degrees(phase), origin=(0, 0))


def ratchet_poly(p=B, phase=0.0):
    """drive faces are radial and face counter-clockwise; the key pushes them clockwise"""
    from shapely.geometry import Polygon
    pitch, pts = 2 * math.pi / p.N, []
    for k in range(p.N):
        a = math.radians(p.RR_PHASE) + k * pitch + phase
        for j in range(13):
            f = j / 12
            r = p.RR_ROOT + (p.RR_TIP - p.RR_ROOT) * f
            b = a - pitch * (1 - f)
            pts.append((r * math.cos(b), r * math.sin(b)))
    return Polygon(pts).buffer(-0.12, 8).buffer(0.12, 8)
