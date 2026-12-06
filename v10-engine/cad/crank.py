"""Crankshaft parts.

The crank is BUILT UP, like a real roller-bearing racing crank, so that each
con-rod can carry a one-piece ball bearing on its big end:

  [main shaft]-[end web]-(pin 1)-[segment A]-(pin 2)-[segment B]-(pin 3)
               -[segment B]-(pin 4)-[segment A]-(pin 5)-[end web]-[main shaft]

* Crankpins are machined steel SPLIT pins: two 6 mm journals offset by 18 deg
  joined by a thin flying web. That offset is what makes a 90 deg V10 fire
  evenly every 72 deg (see docs/DESIGN_NOTES.md).
* Each pin end has a D-flat that keys it into a D-hole in the printed web, so
  the crank can only be assembled one way and every joint is rigid.
* Each pin end is pulled home by one M3x8 screw into its tapped end.
* Only two segment shapes exist (54 deg and 198 deg between their pins).

All builders return shapes in a LOCAL frame; the place_* helpers put them into
the engine frame (crank angle 0) and print_* helpers lay them on the bed.
"""

import math

import cadquery as cq
import numpy as np
from scipy.spatial import ConvexHull

from common import C, box, bridge_step, crush_d_x, crush_x, crush_z, cyl_x, move, polar, rot_x, rot_z, safe_clean

R = C.CRANK_R
RING_LAND = getattr(C, "RING_LAND", False)   # V8 option, decision D118
RING_POCKET = getattr(C, "RING_POCKET", False)   # V8 option, decision D119 (only with RING_LAND)


# ---------------------------------------------------------------------------
# 2D profile helpers (Y-Z plane, extruded along X)
# ---------------------------------------------------------------------------
def _circle_pts(cy, cz, r, n=96):
    return [(cy + r * math.cos(t), cz + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def _hull_prism(circles, x0, x1):
    """Convex hull of circles [(angle, radius_from_axis, circle_r)] extruded X0->X1."""
    pts = []
    for ang, rad, cr in circles:
        cy, cz = polar(rad, ang)
        pts += _circle_pts(cy, cz, cr)
    pts = np.array(pts)
    hull = ConvexHull(pts)
    poly = [tuple(pts[i]) for i in hull.vertices]
    return (cq.Workplane("YZ").workplane(offset=x0).polyline(poly).close()
            .extrude(x1 - x0).val())


def _sector_prism(center_deg, span_deg, radius, x0, x1, n=48):
    pts = [(0.0, 0.0)]
    for t in np.linspace(center_deg - span_deg / 2, center_deg + span_deg / 2, n):
        pts.append(polar(radius, t))
    return (cq.Workplane("YZ").workplane(offset=x0).polyline(pts).close()
            .extrude(x1 - x0).val())


def web_prism(pin_deg, x0, x1, extra_bosses=()):
    """Crank web: hub + pin boss (+ screw-channel bosses) + counterweight."""
    circles = [(0.0, 0.0, C.WEB_HUB_R), (pin_deg, R, C.WEB_PIN_BOSS_R)]
    circles += [(a, R, 5.8) for a in extra_bosses]
    body = _hull_prism(circles, x0, x1)
    cw = _sector_prism(pin_deg + 180.0, C.WEB_CW_SPAN, C.WEB_CW_R, x0, x1)
    web = safe_clean(body.fuse(cw))
    # round every corner of the profile (R3) - machined-billet look, no sharp tips
    face = cq.Workplane().add(web).faces("<X").val()
    wire = face.outerWire().offset2D(-3.0, "arc")[0].offset2D(3.0, "arc")[0]
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire), cq.Vector(x1 - x0, 0, 0))


# All crank parts print with -X up (segments front-face down, end webs
# flange-face down), see print_segment / print_end_web.
PRINT_UP = -1


def _pin_socket(pin_deg, face_x, direction, channel_to_x):
    """Cutter for one crankpin socket: D-hole (PIN_END_LEN + PIN_SOCKET_CLEAR
    deep from face_x into the part, direction=-1 means the part lies at
    x < face_x), M3 clearance through the floor, and a head channel out to
    channel_to_x. The pin's machined shoulder seats on the web face; the pin
    end never touches the socket floor."""
    y, z = polar(R, pin_deg)
    x_face = face_x
    x_bot = face_x + direction * (C.PIN_END_LEN + C.PIN_SOCKET_CLEAR)
    x_floor = x_bot + direction * C.PIN_SCREW_FLOOR
    lo, hi = sorted((x_face - direction * 0.2, x_bot))
    # D-hole with crush ribs: the pin's flat (facing radially out, pin_deg)
    # is pushed onto the hole's flat, so the joint has no rotational play
    dhole = crush_d_x(C.PIN_DIA, C.PIN_DFLAT, lo, hi, y, z, pin_deg,
                      entry="hi" if direction < 0 else "lo")
    lo, hi = sorted((x_bot, x_floor))
    r_clear = C.hole(C.M3_CLEAR) / 2
    cut = dhole.fuse(cyl_x(r_clear, lo - 0.1, hi + 0.1, y, z))
    lo, hi = sorted((x_floor, channel_to_x + direction * 0.2))
    channel = cyl_x(C.hole(C.SCREW_CHANNEL_D) / 2, lo, hi, y, z)
    cut = cut.fuse(channel)
    # whichever wide hole lies BELOW the floor on the printer gets a bridged
    # ceiling (the other one opens upwards and needs nothing)
    if direction == PRINT_UP:
        cut = cut.fuse(bridge_step(dhole, r_clear, (x_bot, y, z), "x", PRINT_UP, C.LAYER["crank"],
                                   slot_deg=pin_deg))
    else:
        cut = cut.fuse(bridge_step(channel, r_clear, (x_floor, y, z), "x", PRINT_UP, C.LAYER["crank"],
                                   slot_deg=pin_deg))
    return cut


def ring_land(x_face, y, z, out_dir):
    """Raised land that stands in for a loose M06 ring (config RING_LAND, decision D118).
    Returns (solid to add, cutter for its bore). The land rises PIN_SHOULDER_L out of the face
    at x_face towards out_dir (+1 / -1 along X): a 45 deg cone, PIN_SHOULDER_D across at the tip
    (it may only touch the bearing's inner ring) and RING_LAND_FLARE wider per side at the face,
    so no thin wall stands alone. Its bore is round and a slip fit on the pin: the D-socket
    starts at the face below it, exactly where it starts without the land."""
    h = C.PIN_SHOULDER_L
    r_tip = C.PIN_SHOULDER_D / 2
    land = cq.Solid.makeCone(r_tip + C.RING_LAND_FLARE, r_tip, h, cq.Vector(x_face, y, z), cq.Vector(out_dir, 0, 0))
    lo, hi = sorted((x_face - out_dir * 0.01, x_face + out_dir * (h + 0.01)))
    bore = cyl_x(C.hole(C.PIN_DIA, "spigot") / 2, lo, hi, y, z)
    return land, bore


def ring_at(k, tag):
    """Does crankpin k (0 = front) still carry a loose ring at its front ('a') / rear ('b') end?
    With RING_LAND the front end of every pin and the rear end of the last pin meet a land."""
    if not RING_LAND:
        return True
    return tag == "b" and k < C.N_THROWS - 1


def ring_pocket(x_face, y, z):
    """RING_POCKET (decision D119): crush-rib pocket for the pressed-in ring M06P, cut into a
    face that prints on the bed (the part lies at x < x_face). 3 small ribs hold the steel ring
    while the crank is put together; once built, the ring is clamped between the pocket floor and
    the bearing like the loose ring was."""
    return crush_x(C.PIN_SHOULDER_D, x_face - C.RING_POCKET_DEPTH, x_face + 0.01, y, z, "ring_75", entry="hi")


def pressed_ring():
    """M06P: the thicker ring for RING_POCKET, local frame like spacer_ring (axis X, the bearing
    side at x = 0, the pocket side towards -x)."""
    t = C.PIN_SHOULDER_L + C.RING_POCKET_DEPTH
    return cyl_x(C.PIN_SHOULDER_D / 2, -C.RING_POCKET_DEPTH, C.PIN_SHOULDER_L).cut(
        cyl_x(C.PIN_DIA / 2 + C.RING_ID_CLEAR, -t, 2 * t))


# ---------------------------------------------------------------------------
# Printed parts
# ---------------------------------------------------------------------------
def segment(delta_deg):
    """Crank segment, local frame: front face at x=0 (holds pin B of the throw
    in front, at angle 0), rear face at x=-SEGMENT_LEN (holds pin A of the
    throw behind, at angle delta)."""
    L = C.SEGMENT_LEN
    wt = C.WEB_T
    front = web_prism(0.0, -wt, 0.0, extra_bosses=(delta_deg,))
    rear = web_prism(delta_deg, -L, -L + wt, extra_bosses=(0.0,))
    journal = cyl_x(C.JOURNAL_R, -L + wt - 0.01, -wt + 0.01)
    part = front.fuse(rear).fuse(journal)

    # 45 deg support cone under the rear web (it is the top web when printing
    # front-face-down), so the segment prints with no supports.
    cone_h = C.WEB_CW_R - C.JOURNAL_R
    x_under = -L + wt
    cone = cq.Solid.makeCone(C.JOURNAL_R, C.WEB_CW_R + 0.01, cone_h,
                             cq.Vector(x_under + cone_h, 0, 0), cq.Vector(-1, 0, 0))
    under = web_prism(delta_deg, x_under, x_under + cone_h, extra_bosses=(0.0,))
    part = part.fuse(cone.intersect(under))

    # decorative 45 deg groove round the journal (reads as two webs + journal)
    xm = (-L + wt + cone_h - wt) / 2
    g = (cq.Workplane("XY").polyline([(xm - 1.6, C.JOURNAL_R + 0.1), (xm + 1.6, C.JOURNAL_R + 0.1),
                                      (xm, C.JOURNAL_R - 1.5)]).close()
         .revolve(360, (0, 0, 0), (1, 0, 0)).val())
    part = part.cut(g)

    # sockets: front pin (angle 0) with screw channel out of the rear face,
    # rear pin (angle delta) with screw channel out of the front face
    bore = None
    if RING_LAND:      # rear face = the top face on the printer: land for the next pin's front end
        land, bore = ring_land(-L, *polar(R, delta_deg), -1)
        part = part.fuse(land)
    part = part.cut(_pin_socket(0.0, 0.0, -1, -L))
    part = part.cut(_pin_socket(delta_deg, -L, +1, 0.0))
    if bore is not None:
        part = part.cut(bore)
    if RING_POCKET:      # front face = the bed face: pocket for the pressed-in ring M06P
        part = part.cut(ring_pocket(0.0, *polar(R, 0.0)))
    # engraved type number on the rear face (top face when printing) so the
    # two segment types cannot be mixed up at assembly
    idx = min(range(len(C.SEGMENT_TYPES)), key=lambda i: abs(C.SEGMENT_TYPES[i] - delta_deg))
    partno = f"{6 + idx:02d}"
    label = (cq.Workplane("ZY").workplane(offset=L - 0.6)
             .text(f"{partno}-{delta_deg:.0f}", 4.5, 0.7, halign="center", valign="center", kind="bold"))
    part = part.cut(label.val())
    return safe_clean(part)


def end_web():
    """End web, local frame: throw face at x=0 (crankpin at angle 0, socket
    going +X), flange face at x=END_WEB_T (main shaft bolts on here)."""
    t = C.END_WEB_T
    part = web_prism(0.0, 0.0, t)
    bore = None
    if RING_LAND:      # throw face = the top face on the printer
        land, bore = ring_land(0.0, *polar(R, 0.0), -1)
        part = part.fuse(land)
    part = part.cut(_pin_socket(0.0, 0.0, +1, t))
    if bore is not None:
        part = part.cut(bore)
    # main shaft spigot and 3 heat-set inserts
    part = part.cut(cyl_x(C.hole(C.SHAFT_SPIGOT_D, "spigot") / 2, t - C.SHAFT_SPIGOT_L - 0.5, t + 1))
    for a in C.SHAFT_FLANGE_BOLT_ANGLES:
        y, z = polar(C.SHAFT_FLANGE_PCD / 2, a)
        part = part.cut(cyl_x(C.hole(C.INSERT_HOLE_DIA - C.HOLE_COMP, "insert_m3") / 2,
                              t - C.INSERT_DEPTH, t + 1, y, z))
    # hall-sensor magnet: radial pocket in the counterweight rim
    if C.HALL_MAGNET_IN_WEB:
        pocket = crush_z(C.MAGNET["d"], C.WEB_CW_R - C.MAGNET["h"] - C.MAGNET_DEPTH_CLEAR, C.WEB_CW_R + 0.5,
                         t / 2, 0, "magnet_6", entry="hi")
        part = part.cut(rot_x(pocket, C.HALL_MAGNET_WEB_ANGLE))   # built at angle 0, turned into place
    return safe_clean(part)


# ---------------------------------------------------------------------------
# Ring-land test coupons T14 (decision D118; built by tools/jigs/ring_land_coupon.py)
# ---------------------------------------------------------------------------
T14_R = 11.5              # puck radius: room for a 686 (13 mm) with its outer ring free
T14_ENGRAVE = 0.5         # label depth
T14_LABEL_IN = 3.0        # label centre in from the puck's edge


def ring_land_coupon():
    """T14-A: the middle of an end web's throw face with the real crankpin socket and the
    ring land on top, exactly as RING_LAND builds it. Same height as the end web (so the land
    ends on the same print layer) and printed the same way up. Print frame, on the bed."""
    t = C.END_WEB_T
    y, z = polar(R, 0.0)
    land, bore = ring_land(0.0, y, z, -1)
    puck = cyl_x(T14_R, 0.0, t, y, z).fuse(land).cut(_pin_socket(0.0, 0.0, +1, t)).cut(bore)
    puck = move(puck, 0.0, -y, -z).rotate((0, 0, 0), (0, 1, 0), 90)      # throw face up
    puck = puck.translate(cq.Vector(0, 0, -puck.BoundingBox().zmin))
    # the label sits on the web face, not on the land: measure down from the land's tip
    lab = (cq.Workplane("XY").workplane(offset=t - T14_ENGRAVE).center(0, -(T14_R - T14_LABEL_IN))
           .text("A", 3.4, 0.6, halign="center", valign="center", kind="bold"))
    return safe_clean(puck.cut(lab.val()))


def ring_pocket_coupon():
    """T14-B: the middle of a segment's FRONT face (it prints on the bed) with the real crankpin
    socket and the RING_POCKET pocket for the pressed-in ring M06P (decision D119). Printed the
    same way up as the segment. Print frame, on the bed, pocket down."""
    t = C.END_WEB_T
    y, z = polar(R, 0.0)
    puck = cyl_x(T14_R, -t, 0.0, y, z).cut(_pin_socket(0.0, 0.0, -1, -t)).cut(ring_pocket(0.0, y, z))
    puck = move(puck, 0.0, -y, -z).rotate((0, 0, 0), (0, 1, 0), 90)      # bed face (x = 0) down
    puck = puck.translate(cq.Vector(0, 0, -puck.BoundingBox().zmin))
    lab = (cq.Workplane("XY").workplane(offset=t - T14_ENGRAVE).center(0, -(T14_R - T14_LABEL_IN))
           .text("B", 3.4, 0.6, halign="center", valign="center", kind="bold"))
    return safe_clean(puck.cut(lab.val()))


def print_pressed_ring():
    """Printed stand-in for M06P (shape test of puck B only; the real ring is steel). Lies flat."""
    ring = cyl_x(C.PIN_SHOULDER_D / 2, 0, C.PIN_SHOULDER_L + C.RING_POCKET_DEPTH).cut(
        cyl_x(C.hole(C.PIN_DIA, "spigot") / 2, -1, 1 + C.PIN_SHOULDER_L + C.RING_POCKET_DEPTH))
    return ring.rotate((0, 0, 0), (0, 1, 0), -90)


# ---------------------------------------------------------------------------
# Machined parts (also exported as printable prototypes)
# ---------------------------------------------------------------------------
def split_crankpin(journal_shrink=0.0, flat_ramp=False, tap_d=None):
    """Split crankpin, local frame: centred on x=0, journal A (front, +X) axis
    at crank angle 0 radius R, journal B (rear) at angle SPLIT_ANGLE.

    Shoulders only on the INSIDE of each journal (next to the flying web): the
    686 bearing slides on over the end, then an M06 spacer ring, then the end
    goes into the web. The ring clamps the bearing inner ring against the
    shoulder and keeps the rod 0.75 mm off the web face."""
    s = C.SPLIT_ANGLE
    ya, za = polar(R, 0.0)
    yb, zb = polar(R, s)
    half_web = C.PIN_FLYWEB_T / 2
    sl = C.PIN_SHOULDER_L
    bw = C.BEARING_686["w"]
    rp = C.PIN_DIA / 2
    rs = C.PIN_SHOULDER_D / 2
    x_j0 = half_web + sl               # journal start
    x_j1 = x_j0 + bw                   # journal end
    x_e0 = x_j1 + sl                   # end (in web) start
    x_e1 = x_e0 + C.PIN_END_LEN

    def one_side(y, z, sign, flat_deg):
        def seg(r, a, b):
            lo, hi = sorted((sign * a, sign * b))
            return cyl_x(r, lo, hi, y, z)
        p = seg(rs, half_web - 0.01, x_j0)
        # journal + spacer-ring seat, one diameter (printed pins: a little under, so the 686
        # slides on by hand; the ring clamps its inner ring against the shoulder)
        p = p.fuse(seg(rp - journal_shrink / 2, x_j0 - 0.01, x_e0 + 0.01))
        end = seg(rp, x_e0 - 0.01, x_e1)
        # D-flat, facing radially away from the crank axis
        lo, hi = sorted((sign * x_e0, sign * (x_e1 + 1)))
        flat = box(lo, hi, -5, 5, rp - C.PIN_DFLAT, rp + 5)
        if flat_ramp:
            # printed pins stand on end: the flat starts with a 45 deg ramp instead of a step,
            # so the round journal above it is never printed over air (2026-11-26)
            d = C.PIN_DFLAT
            x0, x1 = sign * x_e0, sign * (x_e0 + d)
            wedge = (cq.Workplane("XZ").polyline([(x0, rp + 5), (x0, rp), (x1, rp - d), (x1, rp + 5)])
                     .close().extrude(5, both=True).val())
            lo2, hi2 = sorted((sign * (x_e0 + d), sign * (x_e1 + 1)))
            flat = box(lo2, hi2, -5, 5, rp - d, rp + 5).fuse(wedge)
        flat = move(rot_x(flat, flat_deg), 0, y, z)
        end = end.cut(flat)
        tap_lo, tap_hi = sorted((sign * (x_e1 - C.PIN_TAP_DEPTH), sign * (x_e1 + 1)))
        end = end.cut(cyl_x((tap_d or C.M3_TAP) / 2, tap_lo, tap_hi, y, z))   # machined: tap drill; printed: self-tap pilot
        return p.fuse(end)

    a_side = one_side(ya, za, +1, 0.0)
    b_side = one_side(yb, zb, -1, s)
    if half_web < 1e-6:                     # straight pin (V8): the two inner shoulders meet
        return safe_clean(a_side.fuse(b_side))
    web = _hull_prism([(0.0, R, rs), (s, R, rs)], -half_web, half_web)
    return safe_clean(a_side.fuse(b_side).fuse(web))


def spacer_ring():
    """M06 bearing spacer ring, local frame: axis X, x from 0 to PIN_SHOULDER_L."""
    return cyl_x(C.PIN_SHOULDER_D / 2, 0, C.PIN_SHOULDER_L).cut(cyl_x(C.PIN_DIA / 2 + C.RING_ID_CLEAR, -1, 1 + C.PIN_SHOULDER_L))


def print_ring():
    """Printed stand-in for the M06 ring (motion test only, part P1R): same OD and
    thickness, bore opened to a printed slip fit over the printed P1 crankpin.
    Lies flat on the bed as built (axis X -> Z)."""
    ring = cyl_x(C.PIN_SHOULDER_D / 2, 0, C.PIN_SHOULDER_L).cut(
        cyl_x(C.hole(C.PIN_DIA, "spigot") / 2, -1, 1 + C.PIN_SHOULDER_L))
    return ring.rotate((0, 0, 0), (0, 1, 0), -90)


def pin_rings(ring=None):
    """The two spacer rings of one crankpin, in the pin's local frame (ring: shape to use for
    both, default the M06 ring; its bearing-side face is at local x = 0 for ring 'a')."""
    sl, bw = C.PIN_SHOULDER_L, C.BEARING_686["w"]
    x_j1 = C.PIN_FLYWEB_T / 2 + sl + bw
    ya, za = polar(R, 0.0)
    yb, zb = polar(R, C.SPLIT_ANGLE)
    ring = spacer_ring() if ring is None else ring
    return move(ring, x_j1, ya, za), move(ring, -x_j1 - sl, yb, zb)


def main_shaft(journal_l=None):
    """Main shaft, local frame: flange face that seats on the end web at x=0,
    spigot into the web at x<0, shaft running to +X. Crankpin access notch
    at angle 0. journal_l: override the journal length (V8 front shaft)."""
    journal_l = C.SHAFT_JOURNAL_L if journal_l is None else journal_l
    x = 0.0
    part = cyl_x(C.SHAFT_SPIGOT_D / 2, -C.SHAFT_SPIGOT_L, 0.01)
    part = part.fuse(cyl_x(C.SHAFT_FLANGE_D / 2, 0.0, C.SHAFT_FLANGE_T))
    x = C.SHAFT_FLANGE_T
    part = part.fuse(cyl_x(C.SHAFT_SHOULDER_D / 2, x - 0.01, x + C.SHAFT_SHOULDER_L))
    x += C.SHAFT_SHOULDER_L
    part = part.fuse(cyl_x(C.SHAFT_D / 2, x - 0.01, x + journal_l))
    # flat for pulley grub screws on the outboard part, at angle 0
    x_flat0 = x + C.BEARING_608["w"] + 1.0
    flat = box(x_flat0, x + journal_l + 1, -5, 5, C.SHAFT_D / 2 - C.SHAFT_FLAT_DEPTH, 10)
    part = part.cut(flat)
    for a in C.SHAFT_FLANGE_BOLT_ANGLES:
        y, z = polar(C.SHAFT_FLANGE_PCD / 2, a)
        part = part.cut(cyl_x(C.M3_CLEAR / 2, -1, C.SHAFT_FLANGE_T + 1, y, z))
    y, z = polar(R, 0.0)
    part = part.cut(cyl_x(C.SHAFT_ACCESS_HOLE_D / 2, -1, C.SHAFT_FLANGE_T + 1, y, z))
    part = part.cut(box(-1, C.SHAFT_FLANGE_T + 1, -C.SHAFT_ACCESS_HOLE_D / 2, C.SHAFT_ACCESS_HOLE_D / 2, R, 30))
    return safe_clean(part)


def proto_shaft(journal_l=None, steel_core=False):
    """Printed stand-in for a main shaft (P2 / P2F). Same as main_shaft() except the
    spigot: it becomes a blind socket for the loose plug P2P, so the flange's seating
    face lies flat on the bed and the part prints with no supports (the integral
    spigot left the whole flange hanging 2 mm above the bed)."""
    s = main_shaft(journal_l)
    s = s.cut(cyl_x(C.SHAFT_FLANGE_D, -C.SHAFT_SPIGOT_L * 2, 0.0))                        # spigot off
    # snug socket (hole compensation only, no slip allowance): the plug stays with the shaft and
    # works as its spigot, so the centring still goes through ONE slip fit (plug in the web)
    s = s.cut(cyl_x(C.hole(C.SHAFT_SPIGOT_D) / 2, -C.SHAFT_SPIGOT_L, C.PROTO_PLUG_IN_SHAFT))
    if steel_core:
        # 3 mm steel rod (a spare 3 x 60 rail) glued down the centre: the printed shaft stands on
        # its flange, so belt tension bends it ACROSS its layers; the rod carries that (D98)
        s = s.cut(cyl_x(C.hole(C.RAIL_DIA + 0.1) / 2, C.PROTO_PLUG_IN_SHAFT - 0.01, 400.0))
    return safe_clean(s)


def proto_shaft_plug():
    """Loose locating plug P2P: sits half in the end web's spigot hole and half in the
    printed shaft's socket, in place of the spigot. Stops short of both floors.
    Lies flat on the bed as built (axis X -> Z)."""
    length = C.SHAFT_SPIGOT_L + C.PROTO_PLUG_IN_SHAFT - C.CLEARANCE
    plug = cq.Workplane().add(cyl_x(C.SHAFT_SPIGOT_D / 2, 0, length)).edges().chamfer(0.3).val()
    return plug.rotate((0, 0, 0), (0, 1, 0), -90)


# ---------------------------------------------------------------------------
# Placement in the engine (crank angle phi, degrees)
# ---------------------------------------------------------------------------
def placed_parts(parts, phi=0.0):
    """Return a list of (name, shape) for the whole crank at crank angle phi.
    parts: dict with 'segA', 'segB', 'end', 'pin', 'shaft' local shapes."""
    out = []
    for k in range(C.N_THROWS):
        pin = rot_x(parts["pin"], C.THROW_PIN_A[k] + phi)
        out.append((f"crankpin_{k+1}", move(pin, C.THROW_X[k])))
        for tag, ring in zip("ab", parts["rings"]):
            if not ring_at(k, tag):
                continue                    # RING_LAND: a land on the crank piece does this ring's job
            if RING_POCKET and tag == "b":
                ring = parts["ring_b_pressed"]   # pressed into the segment behind (RING_POCKET)
            out.append((f"crankpin_ring_{k+1}{tag}", move(rot_x(ring, C.THROW_PIN_A[k] + phi), C.THROW_X[k])))
    for k in range(C.N_THROWS - 1):
        d = C.SEGMENT_DELTA[k]
        idx = min(range(len(C.SEGMENT_TYPES)), key=lambda i: abs(C.SEGMENT_TYPES[i] - d))
        key = "segA" if idx == 0 else ("segB" if idx == 1 else f"seg{idx}")
        s = rot_x(parts[key], C.THROW_PIN_B[k] + phi)
        out.append((f"segment_{k+1}{k+2}", move(s, C.THROW_X[k] - C.THROW_INNER / 2)))
    # front end web + shaft
    ew = rot_x(parts["end"], C.THROW_PIN_A[0] + phi)
    out.append(("end_web_front", move(ew, C.WEB_FACE_X)))
    sh = rot_x(parts.get("shaft_front", parts["shaft"]), C.THROW_PIN_A[0] + phi)
    out.append(("main_shaft_front", move(sh, C.END_WEB_OUTER_X)))
    # rear: mirror by 180 deg about Z (angle psi -> -psi), then set the angle
    ew_r = rot_x(rot_z(parts["end"], 180), C.THROW_PIN_B[-1] + phi)
    out.append(("end_web_rear", move(ew_r, -C.WEB_FACE_X)))
    sh_r = rot_x(rot_z(parts["shaft"], 180), C.THROW_PIN_B[-1] + phi)
    out.append(("main_shaft_rear", move(sh_r, -C.END_WEB_OUTER_X)))
    # assembled position: the front clamp pulls the crank forward by CRANK_DX
    return [(n, move(s, C.CRANK_DX)) for n, s in out]


def build_all():
    segs = {("segA" if i == 0 else ("segB" if i == 1 else f"seg{i}")): segment(t) for i, t in enumerate(C.SEGMENT_TYPES)}
    return {
        **segs,
        "end": end_web(),
        "pin": split_crankpin(),
        "rings": pin_rings(),
        **({"ring_pressed": pressed_ring(), "ring_b_pressed": pin_rings(pressed_ring())[1]} if RING_POCKET else {}),
        "ring": spacer_ring(),
        "shaft": main_shaft(),
        **({"shaft_front": main_shaft(C.SHAFT_JOURNAL_L_FRONT)} if hasattr(C, "SHAFT_JOURNAL_L_FRONT") else {}),
    }


# print orientations (flat face down, axis vertical)
def print_segment(s):
    return s.rotate((0, 0, 0), (0, 1, 0), 90)      # front face (x=0) onto the bed


def print_end_web(s):
    return s.rotate((0, 0, 0), (0, 1, 0), 90)      # flange face (x = END_WEB_T) down: flat shaft seat


def print_pin(s):
    """Stands on one end. That end gets a 0.4 mm x 45 deg chamfer so first-layer squish
    (elephant's foot) cannot leave a lip that jams the 686 bearing (2026-11-25)."""
    s = s.rotate((0, 0, 0), (0, 1, 0), -90)
    try:
        return cq.Workplane().add(s).faces("<Z").edges().chamfer(0.4).val()
    except Exception:        # odd edge set: print without the chamfer rather than fail
        return s


def print_pin_lying(s):
    """Printed crankpin lying on its side (2026-11-26). Standing on end it spaghettied
    (tall, thin) and snapped across its layers (3 pins broke). Here the two D-flats, which
    face the same way, are joined by one flat along the whole pin (journals and collar too),
    and the pin prints lying on that flat: layers run along the pin = strong in bending,
    and a 29 mm-long flat footprint cannot tip over. The flat still keys the D-holes; the
    686s ride on the rest of the journal (slide fit, clamped by the rings)."""
    bb = s.BoundingBox()
    axis_z = bb.zmin + C.PIN_SHOULDER_D / 2            # the collar is the widest part
    cut_z = axis_z + C.PIN_DIA / 2 - C.PIN_DFLAT         # the D-flat plane
    s = s.cut(box(bb.xmin - 1, bb.xmax + 1, bb.ymin - 1, bb.ymax + 1, cut_z, bb.zmax + 1))
    return s.rotate((0, 0, 0), (1, 0, 0), 180)          # flat face down


# ---------------------------------------------------------------------------
# Printed crankpin, version 3 (D113): built directly in its print position
# ---------------------------------------------------------------------------
def _bed_relief(shape, r, x0, x1):
    """Cut the two bed edges of a lying round (radius r, axis at z = PRINT_PIN_FLAT) back to a
    45 deg facet that starts PRINT_PIN_EDGE inside the flat's edge."""
    zc = C.PRINT_PIN_FLAT
    y0 = math.sqrt(r * r - zc * zc) - C.PRINT_PIN_EDGE
    for sgn in (-1, 1):
        tri = [(sgn * y0, -0.01), (sgn * (y0 + 10.0), -0.01), (sgn * (y0 + 10.0), 10.0)]
        wedge = (cq.Workplane("YZ").workplane(offset=x0 - 0.5).polyline(tri).close().extrude(x1 - x0 + 1.0).val())
        shape = shape.cut(wedge)
    return shape


def _pin_bar(d, x0, x1, top=True, lead=(True, True)):
    """Lying round bar along X (axis at z = PRINT_PIN_FLAT): bed flat with relieved edges,
    45 deg lead-in on the end faces, optional top flat."""
    zc = C.PRINT_PIN_FLAT
    r = d / 2
    bar = cyl_x(r, x0, x1, 0, zc)
    for on, xf, sgn in ((lead[0], x0, 1), (lead[1], x1, -1)):
        if on:        # keep-in cone = a 45 deg chamfer on that end face
            keep = cq.Solid.makeCone(r - C.PRINT_PIN_LEAD, r + 20.0 - C.PRINT_PIN_LEAD, 20.0,
                                     cq.Vector(xf, 0, zc), cq.Vector(sgn, 0, 0))
            bar = bar.intersect(keep.fuse(cyl_x(r + 1, *sorted((xf + sgn * C.PRINT_PIN_LEAD, xf + sgn * 60.0)), 0, zc)))
    bar = bar.cut(box(x0 - 1, x1 + 1, -d, d, -d, 0))
    bar = _bed_relief(bar, r, x0, x1)
    if top:
        bar = bar.cut(box(x0 - 1, x1 + 1, -d, d, zc + C.PRINT_PIN_TOP, zc + d))
    return bar


def _pin_collar(x0, x1):
    """The crankpin's middle collar, lying: bed flat, 45 deg relief on its bed edges (round sides
    and both faces), so nothing near the bed holds a bearing off the collar face."""
    zc = C.PRINT_PIN_FLAT
    rs = C.PIN_SHOULDER_D / 2
    col = cyl_x(rs, x0, x1, 0, zc).cut(box(x0 - 1, x1 + 1, -9, 9, -9, 0))
    col = _bed_relief(col, rs, x0, x1)
    e = C.PRINT_PIN_EDGE
    for xf, sgn in ((x0, 1), (x1, -1)):
        tri = [(xf + sgn * e, -0.01), (xf - sgn * 10.0, -0.01), (xf - sgn * 10.0, 10.0 + e)]
        col = col.cut(cq.Workplane("XZ").workplane(offset=-9).polyline(tri).close().extrude(18).val())
    return col


def proto_crankpin(d=None):
    """Printed stand-in for the straight crankpin M01 (P1), lying on the bed as built.

    What changed against the D96-D111 pins, and why:
    * journals AND ends are one drawn diameter d (gauge T13 picks it): the 686 passes over the
      end, so the end can never be fatter than the journal;
    * the ends are full size again and their flat sits level with the socket flat, so the two
      socket ribs clamp them (the 5.58 mm ends of D111 fell through the ribs: loose joints);
    * every bed edge is cut back 0.3 mm: first-layer squish and brim burrs can't reach the bore;
    * a top flat at a whole-layer height: the last layer can't print above the round;
    * the pilot runs 13 mm deep, so a longer screw (M3 x 12 / 16) can cross the socket mouth as
      a steel core; an M3 x 8 still works and can no longer bottom out."""
    assert C.PIN_FLYWEB_T == 0 and C.SPLIT_ANGLE == 0, "lying printed pin: straight (V8) crankpin only"
    d = C.PRINT_PIN_D if d is None else d
    zc = C.PRINT_PIN_FLAT
    half = C.PIN_LEN / 2
    sl = C.PIN_SHOULDER_L
    pin = _pin_bar(d, -half, half)
    pin = pin.fuse(_pin_collar(-sl, sl))
    r = C.M3_SELFTAP_LYING / 2
    for sgn in (-1, 1):
        lo, hi = sorted((sgn * (half - C.PRINT_PIN_TAP_DEPTH), sgn * (half + 1)))
        pin = pin.cut(cyl_x(r, lo, hi, 0, zc))
        pin = pin.cut(cq.Solid.makeCone(r + 0.4, r, 0.4, cq.Vector(sgn * (half + 0.001), 0, zc), cq.Vector(-sgn, 0, 0)))
    return safe_clean(pin)


def proto_pin_gauge(ladder=None, first=1):
    """Gauge T13: a star of short crankpin fingers, one per PRINT_PIN_LADDER size, numbered
    1 (thinnest) up. Each finger = collar + journal + D-end, printed lying exactly like the pin.
    Try a rod's 686 on each finger and each finger's end in a crank socket; the star shape
    keeps the other fingers out of the way of the rod and of the web face."""
    zc = C.PRINT_PIN_FLAT
    sl, bw = C.PIN_SHOULDER_L, C.BEARING_686["w"]
    hub_r = 14.0
    reach = hub_r + 2 * sl + bw + sl + C.PIN_END_LEN     # collar, journal, ring seat, end
    ladder = C.PRINT_PIN_LADDER if ladder is None else ladder
    n = len(ladder)
    hub_h = zc + C.PRINT_PIN_TOP
    star = cq.Workplane("XY").circle(hub_r).extrude(hub_h).val()
    for i, d in enumerate(ladder):
        ang = 360.0 * i / n
        finger = _pin_bar(d, hub_r - 1.0, reach, lead=(False, True))
        finger = finger.fuse(_pin_collar(hub_r - 1.0, hub_r + 2 * sl))
        star = star.fuse(finger.rotate((0, 0, 0), (0, 0, 1), ang))
    star = safe_clean(star)
    for i in range(n):
        ang = 360.0 * i / n
        lab = (cq.Workplane("XY").workplane(offset=hub_h - 0.7).center(hub_r - 5.5, 0)
               .transformed(rotate=(0, 0, -90)).text(str(i + first), 6.0 if i + first < 10 else 4.6, 0.8, kind="bold").val())
        star = star.cut(lab.rotate((0, 0, 0), (0, 0, 1), ang))
    return star


def proto_ring_card(n=12):
    """Printed rings P1R on a card: each ring hangs on a thin break-off tab, so they can't get
    lost before they are needed (engine #1 lost most of its loose rings). Flat on the bed."""
    t = C.PIN_SHOULDER_L
    ro = C.PIN_SHOULDER_D / 2
    ri = C.hole(C.PIN_DIA, "spigot") / 2
    tw, tt = C.RING_CARD_TAB
    pitch, gap = 2 * ro + 2.0, 1.2
    per = (n + 1) // 2
    sw = 7.0
    length = per * pitch + 2.0
    card = cq.Workplane("XY").box(length, sw, 1.0, centered=(False, True, False)).val()
    card = card.cut(cq.Workplane("XY").workplane(offset=0.5).center(length / 2, 0)
                    .text("RINGS  snap off", 3.4, 0.6, kind="bold").val())
    for k in range(n):
        x = 1.0 + pitch / 2 + (k // 2) * pitch
        sgn = 1 if k % 2 == 0 else -1
        yc = sgn * (sw / 2 + gap + ro)
        ring = (cq.Workplane("XY").center(x, yc).circle(ro).circle(ri).extrude(t).val())
        y0, y1 = sorted((sgn * (sw / 2 - 0.2), sgn * (sw / 2 + gap + 0.25)))
        tab = box(x - tw / 2, x + tw / 2, y0, y1, 0, tt)
        card = card.fuse(ring).fuse(tab)
    return safe_clean(card)


def print_shaft(s):
    return s.rotate((0, 0, 0), (0, 1, 0), -90)     # flange down
