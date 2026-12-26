"""SIDESTEP design parameters (mm). Machine-side values come only from panel.py."""
from math import tan
from .panel import V

# The slit in the right half of the Bambu Lab mark falls 3.369 over 8.535 (21.54 deg).
# Every diagonal you can see on the product uses that slope.
SLOPE = 3.369 / 8.535


class P:
    wall = 2.4            # 6 x 0.4 lines
    floor = 2.4
    gap = 1.2             # shadow gap between hood and canister

    # spine: the plate that stays on the panel
    spine_z0, spine_z1 = 1.0, 6.0
    pad = 1.0             # spine stands this far off the paint
    spine_inset = 0.35    # clearance to the hood wall that wraps it

    # collar: enters the outlet and takes the twisting load
    collar_clear = 0.5
    collar_t = 1.8
    collar_in = 4.5
    outlet_z = 35.0       # front edge of the hood outlet, kept behind the rolled edge
    install_drop = 5.5    # travel when the hook keys drop home

    # hood
    hood_l, hood_r = -42.0, 35.0
    hood_t0 = 75.0        # top edge at x = 0; parallel to the bottom edge
    hood_b0 = -111.2      # bottom edge at x = 0; falls at SLOPE
    hood_z = 42.0
    hood_R = 5.0
    hood_edge = 9.0       # printable fillet: the arc starts at 45 deg on the bed

    # slide: 45 deg inner floor, y = ramp0 - x
    ramp0 = -86.0

    # canister
    can_w = 80.0
    can_z0, can_z1 = 6.6, 64.0
    can_top0 = -40.0      # outer top, at the left edge, cap included
    can_b = -280.0
    can_R, can_Rb = 11.0, 5.0
    can_edge = 4.8
    notch_step = 2.5      # canister inlet sits this far below the end of the slide
    notch_z = (9.0, 36.0)
    cap_t = 7.0           # vertical
    cap_edge = 4.8        # same rolled edge as the canister foot
    cap_gap = 0.8

    # cleats (canister) and keyholes (spine)
    cleat_w, cleat_flare, cleat_h, cleat_d = 24.0, 3.0, 11.0, 4.4
    cleat_y = (-104.0, -172.0)
    cleat_clear = 0.3
    lift = 12.5
    spine_tail = -196.0

    # hook keys
    key_w = 8.0
    key_clear = 0.2

    logo_h = 44.0
    logo_y = -150.0
    logo_depth = 1.0

    @classmethod
    def can_l(c): return c.hood_r + c.gap
    @classmethod
    def can_r(c): return c.can_l() + c.can_w
    @classmethod
    def hood_t(c, x): return c.hood_t0 - SLOPE * x
    @classmethod
    def hood_b(c, x): return c.hood_b0 - SLOPE * x
    @classmethod
    def can_t(c, x): return c.can_top0 - SLOPE * (x - c.can_l())


# Bambu Lab mark, exact path data (24-unit grid, y down), from the Simple Icons `bambulab` entry.
MARK = [
    [(12.662, 24), (12.662, 8.959), (21.197, 12.328), (21.197, 24)],
    [(2.803, 23.997), (2.803, 16.476), (11.337, 13.105), (11.336, 23.997)],
    [(2.803, 0), (11.336, 0), (11.337, 11.672), (2.803, 15.041)],
    [(12.662, 0), (21.197, 0), (21.197, 10.892), (12.662, 7.521)],
]


def mark_polys(height, cx, cy):
    s = height / 24.0
    return [[(cx + (x - 12.0) * s, cy - (y - 12.0) * s) for x, y in p] for p in MARK]
