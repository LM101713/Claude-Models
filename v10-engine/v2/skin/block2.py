"""01B one-piece block: engine #1's crankcase 01 and valley beam 02 in one, deck closed, floor open.
With it: 01C centre cap, S1 centre strip, test slices 01T and 01M, D34 dummy round, T0 shrink gauge.

    python3.13 v2/skin/block2.py              # build, export, registry, checks (a minute or two)
    python3.13 v2/skin/block2.py --render     # the four pictures in v2/renders from the exported parts (slow)

Same Blender code path as tools/skin/parts/block.py. The outside is engine #1's to the hundredth (only the
ribs on bank B's side now line up with the bank), so banks, end plates, pan and covers still fit. New inside:
  deck    closed, 12 mm thick, 8 rod slots; each has a funnel with a ramp at the rail, so a drooping rod
          finds the slot by itself (nobody can see it down there). Put the rails in BEFORE the pistons
  floor   open: the crank goes in and a screwdriver reaches every rod cap from below
  ends    solid main webs that close down to a V over the shaft: upside down the crank lies in them like in
          two V-blocks, 1 mm off its running height, while the end plates go on (without them it drops 6 mm)
  middle  the centre catch: a rib with a V roof over the round middle of crank part 07 and, last thing before the pan, cap 01C
          screwed on under it. A main bearing that touches nothing while the engine runs: in a bump, a jam or a push on the hex key
          the crank can only move spec.MID_GAP before it is held (without it one hard bump bends it for good)
          With the cap on, the block no longer stands on its own floor: the cap hangs 10.5 mm below it, between |y| 37 and -37
Outside the block is the same turned end for end. Inside it is not: the rib lets the crank in only one way round. The floor says
FRONT, and A and B for the banks: the builder reads that while the block lies upside down, later the pan hides it.
S1 is a thin strip, 0.3 mm thick in its middle, 0.2 (one layer) at both ends. The block lies upside down, S1 across the rib's V, both ends
taped to the block's floor. The crank lies on it and so sits right while the end plates are screwed on. S1 stays in there until the last rod
cap is tight: it holds the crank against every push on a screw. Then the engine lies on both heads, S1 is pulled out by one end and 01C goes
on. It finds the middle by itself, between the rib's feet. Last, a thin end of S1 goes into the slot in 01C, once to the left, once to the
right, as far as the strip's shoulders let it: then there is air up to both ends of the cap.
Test prints: 01T, the front 47 mm of the block, with one of every new thing in it but the rib. 01M, 19 mm of block round the rib, to try
01C and S1 on D34, a loose piece of the crank's round middle with a hexagon to turn it by. T0, an L with two arms as long as the block: it
gives the shrinkage number of a new roll of plastic.
v2/tools/check_build.py tests the build order with the real rods, crank and pistons.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec as S  # noqa: E402  (also puts tools/, cad/ and the repo folder on the path)

from skin import bpyutil as U, engrave as EN, fitcut as F, measure as MS  # noqa: E402
from skin.params import P  # noqa: E402
from skin.parts import block as B1  # noqa: E402  (engine #1's block: cavity and bank transform)

C = S.C
NAME, PARTNO, SLICE = "01B_block", "01B", "01T_block_test_slice"
CAP, STRIP, GAUGE = "01C_centre_cap", "S1_centre_strip", "T0_shrink_L"
MSLICE, DUMMY = "01M_centre_slice", "D34_dummy_round"

# ---------------------------------------------------------------------------
# This part's own numbers (every shared one comes from spec.py or skin/params.json)
# ---------------------------------------------------------------------------
SLOT_R = 1.5            # corner radius of the rod slots
SLOT_LEAD = 2.5         # 45 deg funnel round each slot on the bank face
SLOT_RAMP = 9.0         # ... longer at the valley end, right up to the rail: with the bank lying level a loose rod droops
                        # that way; if the rail is in first, the rod's end slides down it, up this ramp and into the slot
SLOT_EXIT = 1.0         # 45 deg edge where a slot opens into the cavity (in print: a flat 1.4 mm bridge, not a knife edge)
FLOOR_LEAD = 3.0        # 45 deg edge of the wide floor opening: 6 deg more crank angle for the screwdriver, no sharp edge for hands
FLOOR_LEAD_END = 1.5    # ... of the narrow ends
FLOOR_R_OUT, FLOOR_R_IN = 3.0, 4.0   # corner radii of the opening (no crack starters; the crankpin screw heads pass the inner ones)
PIN_HEAD, FLANGE_HEAD = (15.75, 96.8), (12.75, 100.5)   # spec: the crank's screw heads stay inside these (radius, |x|); then all of it can
                        # move spec.CRANK_FLOAT to the rear until the front pulley is tight
NECK_X = 102.1          # main webs: from spec.SLOT_END_X to here a tunnel for shaft flange and screw heads,
                        # from here on a V over the shaft's shoulder
CRADLE_GAP = 0.8        # shoulder to that V when the crank runs
HEAD_R, HEAD_X = 16.6, 98.4   # recess in the web's inner face where the crankpin screw heads turn, open down to the floor
POCKET_X = 103.75       # the end plate's spigot sits in a pocket this deep (0.5 mm of air behind it)
POCKET_Z = -1.5         # top of that pocket at its back wall (the spigot ends at -3, and goes in 1 mm high while the
                        # crank still lies in the webs); from here it rises at 45 deg
BED = 0.5               # chamfer on the bed edges that meet another part (first-layer squish)
# holes in the bank faces print at 45 deg, as little stairs that stick into the hole: 0.2 mm smaller than drawn with a perfect
# printer, 0.3 with the usual 0.05 of spread per side (check() measures it). They only have to find the part, the screws hold it
PEG_D, PEG_LEAD = 6.6, 0.6   # pegs of the banks (6.0, print up to 6.1), 186 mm apart: needs room for a small length difference too
RAIL_D, RAIL_LEAD = 3.4, 0.8 # guide rails (3.0): no crush ribs any more, no reaming; the head holds the rail's top
RIBS_FOLLOW_BANK_B = True   # engine #1's skirt ribs on bank B's side stand 6.5 mm (one rib width) beside the bank's own ribs.
                        # True: moved in line, and the outside is the same turned end for end. False: exactly engine #1's
# --- centre catch: the rib in the block and the cap 01C under it, sized for 170 N (a short push) in every direction
MID_R = C.JOURNAL_R + S.MID_GAP   # the rib's V and the cap's arc, drawn this far from the crank's axis (the crank is 17.0 there). In print
                        # the V comes out as little 45 deg stairs, 0.07 to 0.11 nearer to the crank (check() measures it)
MID_SIDE = MID_R + 0.25 # half width of the rib below the V: room for S1 to slide out past the crank, also if that sits a bit off the
                        # middle. These sides guide the cap; the crank never touches them, sideways it meets the V and the cap
MID_LEAD = 3.0          # 45 deg lead-in at the rib's feet: the round middle finds its way in
MID_EDGE = 1.0          # 45 deg on the feet's other two bed edges: squashed first layers stay clear of the crank's webs
# next two: chosen with 6,000 simulated engines (print errors and warped walls as the printing checks found them). The cap goes in by hand in all
# of them and finds the middle by itself. Pushed hard to one side it still has 0.12 mm or more to the crank in 98 of 100; with a plain arc, in 53
CAP_AIR = 0.2           # 01C's guides to the rib's sides, each side
CAP_WIDE = 0.3          # the two halves of its arc are drawn this much further out, like the oval bore of a real main bearing: below the crank
                        # the gap is spec.MID_GAP, towards the ends of the arc it grows
CAP_GUIDE, CAP_FREE = 3.0, 0.5          # only these 3 mm just below the tips guide, the rest of the body has this much air. So the cap still
                        # goes in by hand if both parts print 0.1 mm fat on each side: then the guides just touch
CAP_NOSE = (0.9, 2.0)   # ... lead-in above the guides: width, height
CAP_TIP = 2.0           # the arc stops where its tips are still this thick (with the lead-in 1.1)
CAP_SCREW_Y = 32.0      # 2 x M3 x 8 with a washer, up into inserts in the floor
CAP_EAR = (26.5, 37.0, 4.5)     # ear: from |y|, to |y|, thickness. Only the ears touch the floor
CAP_RELIEF = 0.3        # ... the bar between them stays this far under it
CAP_FLAT = (28.2, 18.0, 10.5)   # from the first |y| (room for a 7 mm washer) the bar gets thicker, up to the second; its depth there
CAP_HOLE = (3.5, 4.7)   # screw holes: x, y. Long ones: the rib sets the cap, and the floor may spread a little on the printer
CAP_EDGE = 0.5
CAP_SLOT = (3.4, 1.8, 4.0)      # slot for the strip in the cap's upper face: depth (x), width, rounding at the arc. A 0.2 mm strip pushed in
                        # turns round 4.0 with about 0.4 N; round 2.0 it needs twice that and buckles in front of the slot if it rubs a bit more
STRIP_L, STRIP_W, STRIP_MID = 200.0, 5.0, 44.0     # strip S1: length, width, the thick middle (it lies in the V, 17.5 mm to each side are needed)
STRIP_T = 0.3           # ... its thickness: what is left of spec.MID_GAP in the printed rib, so the crank on it sits at its drawn height
STRIP_END_T, STRIP_END_W = 0.2, 3.0     # ... its thin ends: one layer, and narrow enough for the slot
STRIP_END_L = 47.0      # ... this long: when the shoulders stop at the cap, the tip is past the end of the arc
# --- shrink gauge
GAUGE_W, GAUGE_H, GAUGE_EDGE = 14.0, 12.0, 1.0     # 1 mm chamfer at the bed: brim rests and squashed layers do not count
SAMPLES = 32            # pictures only
SLICE_X = 61.5          # test slice 01T: from here to the front end (rod slots 1 and 2, rail feet, pegs, inserts, screw recess, plate seat)
MID_SLICE = (-6.0, 13.0, 41.0, 42.0)    # test slice 01M: from x, to x, half width, top. Rib, cavity walls, the cap's 2 inserts. No bank faces, no
                        # valley. Upside down it stands on its flat top; the 2.4 mm roof over the cavity ties its two legs together
DUMMY_W, DUMMY_EDGE = 12.0, 0.6         # D34: width of the round, 45 deg on both rims (squashed first layers stay inside)
DUMMY_GRIP = (20.0, 14.0)       # ... its hexagon: across flats, height
FLOOR_WORDS = (("FRONT", 84.0, 41.2, 7.0), ("B", 71.0, 41.2, 12.0), ("A", 71.0, -41.2, 12.0))   # text, x, y, size: on the block's floor
TIE_W = 0.9             # bridge to the eye of a letter on the bed face: 2 lines
WASHER = (7.0, 0.5)     # M3 washer: outside, thickness


# ---------------------------------------------------------------------------
# cutters
# ---------------------------------------------------------------------------
def _round(pts, radii, n=8):
    """Outline with corner i rounded to radii[i], always n + 1 points per corner (rings can be lofted)."""
    out = []
    for i, (q, r) in enumerate(zip(pts, radii)):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        u = _unit(a[0] - q[0], a[1] - q[1])
        v = _unit(b[0] - q[0], b[1] - q[1])            # square corners only: tangent length = radius
        c = (q[0] + r * (u[0] + v[0]), q[1] + r * (u[1] + v[1]))
        for k in range(n + 1):
            t = math.radians(90.0 * k / n)
            out.append((c[0] - r * (v[0] * math.cos(t) + u[0] * math.sin(t)), c[1] - r * (v[1] * math.cos(t) + u[1] * math.sin(t))))
    return out


def _unit(x, y):
    d = math.hypot(x, y)
    return x / d, y / d


def _floor_opening():
    """The hole in the floor, widened at 45 deg on the bed side. Through the necks it stops under their V;
    between them its rounded inside corners run on up past the crank and fade out."""
    x1, w, n, z0 = S.SLOT_END_X, S.SLOT_HALF_Y, S.SLOT_END_HALF_Y, P.CASE_FLOOR_Z

    def ring(f, z, x2, r_in=FLOOR_R_IN):
        a, b, c = x1 + f * FLOOR_LEAD, w + f * FLOOR_LEAD, n + f * FLOOR_LEAD_END
        q = [(x2, -c), (x2, c), (a, c), (a, b), (-a, b), (-a, c), (-x2, c), (-x2, -c), (-a, -c), (-a, -b), (a, -b), (a, -c)]
        o, i, e = FLOOR_R_OUT + f * FLOOR_LEAD, r_in - f * FLOOR_LEAD, 0.05
        return [(x, y, z) for x, y in _round(q, [e, e, i, o, o, i, e, e, i, o, o, i])]
    over, out = 1.0 / FLOOR_LEAD, P.CASE_HALF_LEN + 10.0   # over: carries the slope 1 mm below the bed
    low = U.loft("floor_open", [ring(1 + over, z0 - 1, out), ring(0, z0 + FLOOR_LEAD, out), ring(0, -9.0, out)])
    return U.boolean(low, U.loft("floor_corners", [ring(0, -10.0, NECK_X), ring(0, 0.0, NECK_X), ring(0, 4.0, NECK_X, 0.05)]), "UNION")


def _rod_slot(x):
    """One rod slot with its funnel, bank-local frame (z' along the bore)."""
    hx, hy, z1 = S.ROD_SLOT_X, S.ROD_SLOT_Y, P.FACE_DIST
    z_in = P.CASE_INTERIOR_R                              # the cavity's roof is flat here

    def ring(z, side, valley):
        y0, y1 = -hy - side, hy + valley
        return U.rrect_ring(x, (y0 + y1) / 2, 2 * (hx + side), y1 - y0, SLOT_R + side, z, segs_per_corner=8)
    e, o = SLOT_EXIT, 1.0
    return U.loft("rod_slot", [ring(z_in - 10, e, e), ring(z_in, e, e), ring(z_in + e, 0, 0), ring(z1 - SLOT_RAMP, 0, 0),
                               ring(z1 - SLOT_LEAD, 0, SLOT_RAMP - SLOT_LEAD), ring(z1, SLOT_LEAD, SLOT_RAMP), ring(z1 + o, SLOT_LEAD + o, SLOT_RAMP + o)])


def _spigot_pocket(sx):
    """Half-round seat for one end plate's lower spigot: engine #1's cavity radius, open to the end face."""
    r, h = P.CASE_INTERIOR_R, P.CASE_HALF_LEN + 1
    seat = U.cylinder("spigot_pocket", r, *sorted((sx * POCKET_X, sx * h)), 0, 0, "X")
    rise = h - POCKET_X
    roof = U.prism("pocket_roof", [(-sx * (POCKET_X - 1), POCKET_Z - 1), (-sx * (h + 1), POCKET_Z + rise + 1), (-sx * (h + 1), r + 1), (-sx * (POCKET_X - 1), r + 1)], -r - 1, r + 1)
    return U.boolean(seat, U.rot(roof, 'Z', 90))


def _tunnel(gap_r, x0, x1, n=S.SLOT_END_HALF_Y):
    """Passage straight up from the floor (half width n) with a 45 deg roof whose two planes are gap_r from the crank's axis."""
    top = gap_r * math.sqrt(2.0)
    return U.prism("tunnel", [(-n, P.CASE_FLOOR_Z - 1), (n, P.CASE_FLOOR_Z - 1), (n, top - n), (0.0, top), (-n, top - n)], x0, x1)


def _inside():
    """Cavity and open floor as one cutter, with the rib of the centre catch left standing in it. The rib grows out of the walls and
    the roof over its whole height (a free leg would snap across the layers) and stands on the bed."""
    c = U.boolean(B1._teardrop("cavity", P.CASE_INTERIOR_R, -S.SLOT_END_X, S.SLOT_END_X), _floor_opening(), "UNION")
    (x0, x1), z0, o = S.MID_X, P.CASE_FLOOR_Z, 1.0
    rib = U.box("rib", x0, x1, -60.0, 60.0, z0 - 5.0, 60.0)
    U.boolean(rib, _tunnel(MID_R, x0 - o, x1 + o, MID_SIDE))
    w = MID_SIDE + MID_LEAD
    U.boolean(rib, U.prism("rib_lead", [(-w - o, z0 - o), (w + o, z0 - o), (MID_SIDE, z0 + MID_LEAD), (-MID_SIDE, z0 + MID_LEAD)], x0 - o, x1 + o))
    for x, s in ((x0, 1), (x1, -1)):
        e = U.prism("rib_edge", [(-(x + s * (MID_EDGE + o)), z0 - o), (-(x - s * o), z0 - o), (-(x - s * o), z0 + MID_EDGE + o)], -61.0, 61.0)
        U.boolean(rib, U.rot(e, 'Z', 90))
    return U.boolean(c, rib)


def _bed_edge(sx):
    """Chamfer across one end face's bottom edge."""
    h, z, o = -sx * P.CASE_HALF_LEN, P.CASE_FLOOR_Z, 1.0
    cut = U.prism("bed_edge", [(h + sx * (BED + o), z - o), (h - sx * o, z - o), (h - sx * o, z + BED + o)], -70.0, 70.0)
    return U.rot(cut, 'Z', 90)                            # the prism's (y, z) section becomes (-x, z)


def bed_words(obj, text, p, n, right, size):
    """EN.engrave for a face that lies on the print bed. The closed eyes of O, R, A and B would be loose dots of plastic in the first
    layers: each one is tied to the plate by a bridge across the thinnest stroke beside it, as in a stencil."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    from mathutils import Matrix, Vector
    t = U.text_mesh("words", text, size, EN.DEPTH * 2)
    t.data.calc_loop_triangles()
    v = t.data.vertices
    flat = unary_union([Polygon([v[i].co[:2] for i in q.vertices]).buffer(1e-4) for q in t.data.loop_triangles if q.normal.z > 0.99])
    for g in getattr(flat, "geoms", [flat]):
        for eye in g.interiors:
            c = Polygon(eye).centroid
            ways = []
            for s in (-1, 1):
                q = LineString([(c.x, c.y), (c.x, c.y + s * 100.0)]).intersection(g)
                a = min(getattr(q, "geoms", [q]), key=lambda k: abs(k.centroid.y - c.y)).bounds    # the first stroke this way
                ways.append((a[3] - a[1], a[1] if s < 0 else c.y, a[3] if s > 0 else c.y))
            _, y0, y1 = min(ways)
            U.boolean(t, U.box("tie", c.x - TIE_W / 2, c.x + TIE_W / 2, y0 - 0.2, y1 + 0.2, -5.0, 5.0))
    z, x = Vector(n).normalized(), Vector(right).normalized()
    U.transform(t, Matrix.Translation(Vector(p)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4())
    return U.boolean(obj, t)


# ---------------------------------------------------------------------------
# 01B
# ---------------------------------------------------------------------------
def outside():
    """Engine #1's outer shape and cast look (tools/skin/parts/block.crankcase, same numbers)."""
    h = P.CASE_HALF_LEN
    prof = [tuple(p) for p in P.crankcase_outer_profile_yz]
    body = U.prism(NAME, prof, -h, h)
    cy, z_floor, z_top = max(abs(p[0]) for p in prof), P.CASE_FLOOR_Z, max(p[1] for p in prof if abs(p[0]) > 1)
    U.bevel_edges(body, 2.5, 3, lambda c, d: abs(d.x) > 0.9 and abs(c.z - z_floor) < 0.5 and abs(abs(c.y) - cy) < 0.5)
    for sgn in (-1, 1):
        yw = sgn * cy
        for x in list(P.bank_between_x) + [P.BANK_A_CYL_X[0] + 22.0, P.BANK_A_CYL_X[-1] - 22.0]:
            x = -x if sgn > 0 and RIBS_FOLLOW_BANK_B else x
            ring = lambda hw, y1, z: [(x - hw, yw - sgn * 0.3, z), (x + hw, yw - sgn * 0.3, z), (x + hw, yw + sgn * y1, z), (x - hw, yw + sgn * y1, z)]  # noqa: E731,B023
            U.boolean(body, U.loft("skirt_rib", [ring(3.0, 2.2, z_floor + 6.0), ring(2.2, 1.4, z_top - 3.0)]), "UNION")
        lip = U.box("rail_lip", -h + 6, h - 6, min(yw - sgn * 0.3, yw + sgn * 2.0), max(yw - sgn * 0.3, yw + sgn * 2.0), z_floor, z_floor + 5.0)
        U.bevel_edges(lip, 1.5, 2, lambda c, d: abs(d.x) > 0.9 and abs(c.z - (z_floor + 5.0)) < 0.3)
        U.bevel_edges(lip, BED, 1, lambda c, d: abs(d.x) > 0.9 and abs(c.z - z_floor) < 0.1 and abs(c.y) > cy + 1.0)
        U.boolean(body, lip, "UNION")
        # behind the lip engine #1 has a gap (the body's bevel), so the lip is a 2 mm wide, 204 mm long strip alone
        # on the bed for its first 2 mm. Filled here: nobody sees it, and it sticks
        U.boolean(body, U.box("lip_foot", -h + 6, h - 6, *sorted((yw - sgn * 3.0, yw + sgn * 1.0)), z_floor, z_floor + 2.6), "UNION")
    return body


def _bank_hole(b, M, name, r, depth, x, y, lead=0.0):
    """Round hole square to a bank face, with a 45 deg lead-in; noted in the engine frame so check() can measure it on the STL."""
    from mathutils import Vector
    z1 = P.FACE_DIST
    c = U.cylinder(name, r, z1 - depth, z1 + 1, x, y)
    c["fit_meta"] = ""
    U.boolean(b, U.transform(c, M))
    F.note(b, name, "bore", r, M @ Vector((x, y, 0)), M.to_3x3() @ Vector((0, 0, 1)), z1 - depth + 0.02, z1 - lead + 0.02 if lead else z1 + 0.5)
    if lead:
        U.boolean(b, U.transform(U.cylinder(name + "_lead", r, z1 - lead, z1 + 1, x, y, r2=r + lead + 1), M))


def block():
    from mathutils import Matrix
    h = P.CASE_HALF_LEN
    b = outside()
    # inside: cavity between the main webs with its open floor and the rib in the middle, the webs' tunnels, a seat for each end
    # plate's spigot
    U.boolean(b, _inside())
    U.boolean(b, _tunnel(HEAD_R, -HEAD_X, HEAD_X, HEAD_R))
    U.boolean(b, _tunnel(S.SLOT_END_HALF_Y, -NECK_X, NECK_X))
    U.boolean(b, _tunnel(P.SHAFT_SHOULDER_D / 2 + CRADLE_GAP, -h - 1, h + 1))
    for sx in (-1, 1):
        U.boolean(b, _spigot_pocket(sx))
        U.boolean(b, _bed_edge(sx))
    # both bank faces: rod slots, bank screw inserts, peg holes, rail feet
    z1 = P.FACE_DIST
    for bank in ("A", "B"):
        ang = P.bank_angle_A if bank == "A" else P.bank_angle_B
        M = Matrix.Rotation(math.radians(-ang), 4, 'X') @ (Matrix.Rotation(math.pi, 4, 'Z') if bank == "B" else Matrix.Identity(4))
        for x in P.BANK_A_CYL_X:
            U.boolean(b, U.transform(_rod_slot(x), M))
            _bank_hole(b, M, "rail", RAIL_D / 2, z1 - P.RAIL_BOTTOM, x, P.RAIL_OFFSET, RAIL_LEAD)
        for x, y in [(x, P.BLOCK_SCREW_VALLEY_Y) for x in P.bank_between_x] + [(x, P.BLOCK_SCREW_END_Y) for x in P.block_end_screws_x]:
            _bank_hole(b, M, "bank_ins", P.insert_hole / 2, P.INSERT_DEPTH, x, y)
        for x, y in P.locator_xy:
            _bank_hole(b, M, "peg", PEG_D / 2, P.LOCATOR_H + P.LOCATOR_DEPTH_CLEAR, x, y, PEG_LEAD)
    # end plates (6 each end), pan (4) and centre cap (2): the last two with a chamfer, they print on the bed
    for sx in (-1, 1):
        lo, hi = sorted((sx * (h - P.INSERT_DEPTH), sx * (h + 1)))
        for y, z in P.end_plate_screws:
            U.boolean(b, U.cylinder("end_ins", P.insert_hole / 2, lo, hi, y, z, "X"))
    z0, r = P.CASE_FLOOR_Z, P.insert_hole / 2
    for name, at in (("pan", P.base_inserts), ("cap", [(sum(S.MID_X) / 2, s * CAP_SCREW_Y) for s in (-1, 1)])):
        for x, y in at:
            U.boolean(b, U.cylinder(name + "_ins", r, z0 - 1, z0 + P.INSERT_DEPTH, x, y))
            U.boolean(b, U.cylinder(name + "_lead", r + BED + 1, z0 - 1, z0 + BED, x, y, r2=r))
    # words on the floor, read from below. The top of the letters points to the front
    for text, x, y, size in FLOOR_WORDS:
        bed_words(b, text, (x, y, z0), (0, 0, -1), (0, 1, 0), size)
    U.shade(b)
    return b


# ---------------------------------------------------------------------------
# 01C, S1, T0
# ---------------------------------------------------------------------------
def _cap_outline():
    """01C from the front, (y, z): round arc on top, two guides beside its tips, body between the rib's feet, bar across the opening to the
    two ears."""
    z0, yg, yb = P.CASE_FLOOR_Z, MID_SIDE - CAP_AIR, MID_SIDE - CAP_FREE
    ear0, ear1, ear_t = CAP_EAR
    y1, y2, deep = CAP_FLAT
    e, (nose, high) = CAP_EDGE, CAP_NOSE
    a0, a1 = (math.asin((y - CAP_WIDE) / MID_R) for y in (0.0, yg - CAP_TIP))       # the right half of the arc, round (CAP_WIDE, 0)
    k = MID_SIDE + z0 + MID_LEAD - CAP_FREE * math.sqrt(2.0)          # 45 deg shoulder beside the feet's lead-in, the same air as the body
    zr = z0 - CAP_RELIEF
    arc = [(CAP_WIDE + MID_R * math.sin(a0 + (a1 - a0) * i / 32), -MID_R * math.cos(a0 + (a1 - a0) * i / 32)) for i in range(33)]
    arc[0] = (0.0, arc[0][1])
    zt = arc[-1][1]
    right = arc + [(yg - nose, zt), (yg, zt - high), (yg, zt - high - CAP_GUIDE), (yb, zt - high - CAP_GUIDE - yg + yb), (yb, k - yb), (k - zr, zr),
                   (ear0, zr), (ear0, z0), (ear1 - e, z0), (ear1, z0 - e), (ear1, z0 - ear_t + e), (ear1 - e, z0 - ear_t), (y1, z0 - ear_t), (y2, z0 - deep)]
    return right + [(-y, z) for y, z in reversed(right[1:])]


def centre_cap():
    """Main cap under the middle of the crank. Prints lying flat (slot and writing up), so a bump loads it along its layers. The same
    turned round: the strip then runs along its other face."""
    x0, x1 = S.MID_X
    xm, z0 = (x0 + x1) / 2, P.CASE_FLOOR_Z
    c = U.prism_chamfered(CAP, _cap_outline(), x0, x1, CAP_EDGE)
    for s in (-1, 1):
        U.boolean(c, U.rrect_prism("cap_hole", xm, s * CAP_SCREW_Y, *CAP_HOLE, CAP_HOLE[0] / 2, z0 - CAP_EAR[2] - 1, z0 + 1))
    # a thin end of the strip goes in here: rounded where it turns off into the gap, left or right (tangent to slot and arc), wider at the mouth
    d, w, r = CAP_SLOT
    h, zb, f = w / 2, z0 - CAP_FLAT[2], math.asin((w / 2 + r - CAP_WIDE) / (MID_R + r))
    zc = -(MID_R + r) * math.cos(f)
    turn = [f + (math.pi / 2 - f) * i / 10 for i in range(11)]
    q = [(CAP_WIDE + MID_R * math.sin(f), zc + r + 2.0)] + [(h + r - r * math.sin(a), zc + r * math.cos(a)) for a in turn] + [(h, zb + 1.0), (h + 2.0, zb - 1.0)]
    U.boolean(c, U.prism("cap_slot", q + [(-y, z) for y, z in reversed(q)], x1 - d, x1 + 1))
    EN.engrave(c, "01C", ((x1, -9.0, z0 - 1.0), (1, 0, 0), (0, 1, 0), 5.0))
    U.shade(c)
    return c


def cap_screws():
    """The 2 bought screws with their washers, for the checks."""
    xm, z = sum(S.MID_X) / 2, P.CASE_FLOOR_Z - CAP_EAR[2]
    out = None
    for s in (-1, 1):
        o = U.cylinder("centre_cap_screws", WASHER[0] / 2, z - WASHER[1], z, xm, s * CAP_SCREW_Y)
        U.boolean(o, U.cylinder("head", P.M3_HEAD_D / 2, z - WASHER[1] - P.M3_HEAD_H, z - WASHER[1] + 0.01, xm, s * CAP_SCREW_Y), "UNION")
        U.boolean(o, U.cylinder("shank", 1.5, z - WASHER[1] - 0.01, z - WASHER[1] + 8.0, xm, s * CAP_SCREW_Y), "UNION")
        out = o if out is None else U.boolean(out, o, "UNION")
    return out


def centre_strip():
    """S1, lying flat. Thick only where the V roof holds the crank. Its thin ends have shoulders that stop at the cap."""
    a, b, w, e = STRIP_L / 2, STRIP_L / 2 - STRIP_END_L, STRIP_W / 2, STRIP_END_W / 2
    q = [(a, -e), (a, e), (b, e), (b, w), (-b, w), (-b, e), (-a, e), (-a, -e), (-b, -e), (-b, -w), (b, -w), (b, -e)]
    s = U.prism_z(STRIP, _round(q, [1.2, 1.2, 0.3, 0.3, 0.3, 0.3, 1.2, 1.2, 0.3, 0.3, 0.3, 0.3], 6), 0.0, STRIP_END_T)
    return U.boolean(s, U.box("thick", -STRIP_MID / 2, STRIP_MID / 2, -w, w, STRIP_END_T - 0.05, STRIP_T), "UNION")


def centre_slice(b):
    """01M, cut out of the finished block."""
    x0, x1, w, top = MID_SLICE
    return U.boolean(U.copy(b, MSLICE), U.box("keep", x0, x1, -w, w, P.CASE_FLOOR_Z - 5.0, top), "INTERSECT")


def dummy_round():
    """D34: the round middle of crank part 07 as a loose disc, with a hexagon to hold and turn it by. Prints axis up like part 07."""
    r, e, (af, h) = C.JOURNAL_R, DUMMY_EDGE, DUMMY_GRIP
    d = U.loft(DUMMY, [U.circle_ring(0, 0, q, z, 180) for q, z in ((r - e, 0.0), (r, e), (r, DUMMY_W - e), (r - e, DUMMY_W))])
    hexa = lambda q, z: U.circle_ring(0, 0, q / math.cos(math.pi / 6), z, 6)  # noqa: E731
    U.boolean(d, U.loft("grip", [hexa(af / 2, DUMMY_W - 1.0), hexa(af / 2, DUMMY_W + h - 1.0), hexa(af / 2 - 1.0, DUMMY_W + h)]), "UNION")
    EN.engrave(d, "D34", ((0.0, 0.0, DUMMY_W + h), (0, 0, 1), (1, 0, 0), 5.0))
    U.shade(d)
    return d


def shrink_gauge():
    """T0: a flat L, both arms exactly as long as the block. Measured cold: length / 216.5 = the slicer's shrinkage number."""
    n, w, h = 2 * P.CASE_HALF_LEN, GAUGE_W, GAUGE_H
    g = U.prism_z(GAUGE, [(0, 0), (n, 0), (n, w), (w, w), (w, n), (0, n)], 0, h)
    U.bevel_edges(g, GAUGE_EDGE, 1, lambda c, d: abs(c.z) < 0.01 and abs(d.z) < 0.1)
    for text, p, right in ((f"T0   X  {n:.1f} mm", (n / 2, w / 2, h), (1, 0, 0)), (f"Y  {n:.1f} mm", (w / 2, n / 2, h), (0, 1, 0))):
        EN.engrave(g, text, (p, (0, 0, 1), right, 8.0))
    U.shade(g)
    return g


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------
def _tm(obj):
    import numpy as np
    import trimesh
    me = obj.data
    return trimesh.Trimesh(np.array([v.co[:] for v in me.vertices]), [list(p.vertices) for p in me.polygons], process=True)


def _number(obj, label, face):
    spot = EN.find_spot(_tm(obj), (face,), (5.0, 3.5), 1.0, label)
    assert spot is not None, f"no room for {label}"
    EN.engrave(obj, label, spot)
    return spot[0]


def _line(name, path):
    import trimesh
    m = trimesh.load(path)
    print(f"{name}: {m.volume / 1000:.1f} cm3, {m.extents[0]:.2f} x {m.extents[1]:.2f} x {m.extents[2]:.2f} mm, lowest z {m.bounds[0][2]:.3f}, "
          f"watertight {m.is_watertight}, solids {len(m.split(only_watertight=False))}")


def _flat(obj, name):
    """Print file: centred, lowest point on the bed."""
    ok, msg = U.finalize(obj)
    assert ok, msg
    x0, x1, y0, y1, z0, _ = U.bbox(obj)
    U.move(obj, -(x0 + x1) / 2, -(y0 + y1) / 2, -z0)
    U.export_stl(obj, os.path.join(S.PRINT, name + ".stl"))
    _line(name, os.path.join(S.PRINT, name + ".stl"))


def export():
    """Meshes in the engine frame (parts/asm), print files (parts/print) and the registry."""
    U.reset_scene()
    F.FITS.clear()
    b = block()
    ok, msg = U.finalize(b)
    assert ok, msg
    _number(b, PARTNO, "+x")                              # on an end face, under the end plate
    U.export_stl(b, os.path.join(S.ASM, "block.stl"))
    t = U.boolean(U.copy(b, SLICE), U.box("rest", -200, SLICE_X, -90, 90, -60, 90))
    m = centre_slice(b)
    U.move(b, dz=-P.CASE_FLOOR_Z)
    U.export_stl(b, os.path.join(S.PRINT, NAME + ".stl"))
    _line(NAME, os.path.join(S.PRINT, NAME + ".stl"))
    U.finalize(t)
    _number(t, "01T", "-x")                               # on the cut face
    _flat(t, SLICE)
    U.finalize(m)
    _number(m, "01M", "-x")
    _flat(m, MSLICE)
    _flat(dummy_round(), DUMMY)
    c = centre_cap()
    ok, msg = U.finalize(c)
    assert ok, msg
    U.export_stl(c, os.path.join(S.ASM, "centre_cap.stl"))
    _flat(U.rot(c, 'Y', -90), CAP)                        # its rear face on the bed
    U.export_stl(cap_screws(), os.path.join(S.ASM, "centre_cap_screws.stl"))
    _flat(centre_strip(), STRIP)
    _flat(shrink_gauge(), GAUGE)
    A = dict(material="ASA", layer=0.2, walls=4, infill=15, supports="none")
    same, spare = dict(A, group="block", qty=1), dict(kind="spare", qty=1)
    reg = [dict(same, name="block", file="block.stl", kind="static", partno=PARTNO, title="one-piece block (crankcase + valley beam)", print=NAME + ".stl", brim=8,
                note="open floor on the bed; the word FRONT is on the bed side"),
           dict(same, name="centre_cap", file="centre_cap.stl", kind="static", partno="01C", title="centre cap under the middle of the crank", print=CAP + ".stl", infill=100, brim=3,
                note="flat side down, writing and slot up; solid (100 % infill)"),
           dict(name="centre_cap_screws", file="centre_cap_screws.stl", kind="static", partno="H", title="M3 x 8 socket head screw with nylon patch and a 7 mm washer (centre cap)", print=None, qty=2, group="steel"),
           dict(same, **dict(spare, name="block_test_slice", partno="01T", title="front 47 mm of the block, to test every new fit first", print=SLICE + ".stl", brim=0,
                             note="print before the first whole block; not in the engine")),
           dict(same, **dict(spare, name="shrink_gauge", partno="T0", title="shrink gauge: an L with two 216.5 mm arms", print=GAUGE + ".stl", brim=5, group="test",
                             note="one for every new roll; measure both arms the next day with a 300 mm caliper")),
           dict(same, **dict(spare, name="centre_slice", partno="01M", title="19 mm of the block round its middle rib", print=MSLICE + ".stl", brim=8, group="test",
                             note="print it with 01C, D34 and 2 x S1 before any block; drawn 74.0 mm high; not in the engine")),
           dict(same, **dict(spare, name="dummy_round", partno="D34", title="loose piece of the crank's round middle, with a hexagon to turn it by", print=DUMMY + ".stl", walls=5, infill=40, brim=0,
                             group="test", note="axis up like crank part 07, so the gap in 01M is the gap in the engine; drawn 34.0 mm; not in the engine")),
           dict(spare, name="centre_strip", partno="S1", title="centre strip: the crank lies on it until all rods are on", print=STRIP + ".stl", qty=2, material="PETG", layer=0.1, walls=2, infill=100,
                brim=0, supports="none", group="jig", note="first layer 0.2, then 0.1: the middle is 0.3 thick, the ends 0.2; bright colour, so nobody forgets it in the engine; 1 spare")]
    with open(os.path.join(S.REG, "block2.json"), "w") as f:
        json.dump(dict(parts=reg), f, indent=1)


def _bolt_y(ML):
    """Cap screws this far from the rod's axis: measured on the registered rod, else the spec's number."""
    for p in ML.registry():
        if p["name"].startswith("rod_screw") and p.get("file"):
            b = ML.solid(ML.part_path(p)).bounding_box()
            return abs(b[1] + b[4]) / 2
    return S.ROD_BOLT_Y


# ---------------------------------------------------------------------------
# checks on the exported mesh, against engine #1's meshes
# ---------------------------------------------------------------------------
def _as_printed(solid, q0, q1, h=0.2, swell=0.05):
    """The piece of a print file between the corners q0 and q1 the way the printer builds it: each layer is the file cut at its mid
    height, straight up for one layer, and every line spreads `swell` sideways."""
    from manifold3d import Manifold, OpType
    near, out = Manifold.cube(tuple(q1 - q0 + 2.0)).translate(tuple(q0 - 1.0)) ^ solid, []
    for k in range(int(q0[2] / h), int(q1[2] / h) + 1):
        c = near.slice((k + 0.5) * h).offset(swell)
        if not c.is_empty():
            out.append(Manifold.extrude(c, h).translate((0, 0, k * h)))
    return Manifold.batch_boolean(out, OpType.Add)


def _biggest_pin(solid, p, d, t0, t1, lo, hi):
    """Thickest straight pin along the axis p + t d (t0..t1) that fits into the hole as printed."""
    import numpy as np
    from manifold3d import Manifold
    p, d = np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d)
    a, b = p + d * t0, p + d * t1
    print_ = _as_printed(solid, np.minimum(a, b) - hi, np.maximum(a, b) + hi)
    m = np.c_[[1.0, 0.0, 0.0], np.cross(d, [1.0, 0.0, 0.0]), d, a]
    for _ in range(8):
        r = (lo + hi) / 2
        lo, hi = (r, hi) if (Manifold.cylinder(t1 - t0, r / 2, r / 2, 96).transform(m) ^ print_).volume() < 1e-3 else (lo, r)
    return lo


def check():
    import numpy as np
    import trimesh
    from manifold3d import CrossSection, Manifold
    sys.path.insert(0, os.path.join(S.V2, "tools"))
    import meshlib as ML
    import pose
    res = []

    def ck(good, text):
        res.append(bool(good))
        print(("  ok    " if good else "  FAIL  ") + text, flush=True)

    def far(part, way, limit, tol=2e-3, to=None):
        """How far a part can move along `way` before it touches the block (or `to`)."""
        lo, hi, w = 0.0, limit, np.asarray(way, float) / np.linalg.norm(way)
        for _ in range(12):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if (part.translate(tuple(w * mid)) ^ (to or blk)).volume() > tol else (mid, hi)
        return lo
    core = os.path.join(S.ROOT, "skin", "core")
    mesh, cmesh = trimesh.load(os.path.join(S.ASM, "block.stl")), trimesh.load(os.path.join(S.ASM, "centre_cap.stl"))
    blk, cap, screws = ML.solid(mesh), ML.solid(cmesh), ML.solid(os.path.join(S.ASM, "centre_cap_screws.stl"))
    old = ML.solid(os.path.join(S.ROOT, "skin", "assembly", "crankcase.stl")) + ML.solid(os.path.join(core, "valley_beam.stl"))
    ck(all(m.is_watertight and len(m.split(only_watertight=False)) == 1 for m in (mesh, cmesh)), "block and centre cap: one watertight solid each")
    ck(np.allclose(blk.bounding_box(), old.bounding_box(), atol=0.01), f"same size as engine #1's crankcase with its beam {np.round(mesh.extents, 2)}")
    # outside: nothing above the bank faces; the side walls with ribs and lips as engine #1's (its bank A side, twice)
    d45 = max(float((mesh.vertices @ np.array([0, s * math.sqrt(0.5), math.sqrt(0.5)])).max()) for s in (-1, 1))
    cy = max(abs(p[0]) for p in P.crankcase_outer_profile_yz) + 0.01
    wall = lambda m: m.trim_by_plane((0, -1, 0), cy)  # noqa: E731
    lost = new = 0.0
    for w in (blk, blk.rotate((0, 0, 180)) if RIBS_FOLLOW_BANK_B else blk.mirror((0, 1, 0))):
        lost, new = lost + (wall(old) - wall(w)).volume(), new + (wall(w) - wall(old)).volume()
    ck(d45 < P.FACE_DIST + 0.002 and new < 0.5 and lost < 1.2 * (2 * mesh.extents[0] * BED ** 2 / 2), f"outside as engine #1's: {new:.2f} mm3 more, {lost:.0f} mm3 less (the bed chamfer on the pan lips)")
    if RIBS_FOLLOW_BANK_B:
        t = blk.rotate((0, 0, 180))
        d, h, z0 = (blk - t) + (t - blk), P.CASE_HALF_LEN, P.CASE_FLOOR_Z
        zone = Manifold.cube((2 * max(S.MID_X) + 0.1, 2 * CAP_SCREW_Y + 6.0, 90.0), True).translate((0, 0, z0 + 44.0))
        skin = Manifold.cube((3 * h, 200.0, EN.DEPTH + 0.01), True).translate((0, 0, z0 + EN.DEPTH / 2)) + (Manifold.cube((3 * h, 200.0, 200.0), True) - Manifold.cube((2 * (h - EN.DEPTH) - 0.01, 200.0, 200.0), True))
        rib, words, rest = (d ^ zone).volume(), ((d - zone) ^ skin).volume(), (d - zone - skin).volume()
        ck(rib > 1000 and rest < 6.0, f"turned end for end: outside the same; inside only the rib and its 2 inserts differ ({rib:.0f} mm3), and the words cut into floor and end face ({words:.0f}); everything else together {rest:.1f} (rounding)")
    fits = MS.measure(mesh, F.FITS[NAME])
    want = dict(bank_ins=10, end_ins=12, pan_ins=4, cap_ins=2, peg=4, rail=8)
    n = {k: sum(1 for f in fits if f["label"].startswith(k) and f["n"] and f["dev"] < 0.02) for k in want}
    ck(n == want, f"holes measured on the mesh, size and place right: {n}")
    # the 45 deg holes as they really come out (0.2 mm layers, 0.05 mm of spread per side)
    prt, s45 = ML.solid(os.path.join(S.PRINT, NAME + ".stl")), math.sqrt(0.5)
    for what, need, holes, t0, lead in (("rail (3.00)", 3.05, [(x, P.RAIL_OFFSET) for x in P.BANK_A_CYL_X], P.RAIL_BOTTOM + 0.25, RAIL_LEAD),
                                        ("bank peg (6.0, prints up to 6.1)", 6.10, P.locator_xy, P.FACE_DIST - P.LOCATOR_H, PEG_LEAD)):
        got = []
        for x, y in holes:
            for sg in (1, -1):                            # bank A, bank B
                at = lambda z: np.array([sg * x, sg * s45 * (y - z), s45 * (y + z) - P.CASE_FLOOR_Z])  # noqa: E731,B023
                got.append(_biggest_pin(prt, at(0.0), at(1.0) - at(0.0), t0, P.FACE_DIST - lead - 0.05, need - 0.4, need + 0.6))
        ck(min(got) >= need, f"{len(got)} holes at 45 deg as printed: the biggest {what} that falls in is {min(got):.2f} to {max(got):.2f} mm, needed {need:.2f}")
    # crank: a solid of revolution as wide as the crank anywhere at each x, so this holds for every crank angle.
    # The registered v2 crank with its screws, and the room spec.py gives their heads
    parts = [ML.solid(ML.part_path(p)) for p in ML.registry() if p.get("kind") == "crank"]
    if not parts:
        parts = [ML.solid(os.path.join(core, f)).translate((S.CRANK_DX - C.CRANK_DX, 0, 0)) for f in sorted(os.listdir(core)) if f.startswith(("end_web", "segment", "main_shaft", "crankpin"))]
    seen = [q.bounding_box() for p in ML.registry() if p.get("kind") == "crank" and "screw" in p["name"] for q in ML.solid(ML.part_path(p)).decompose()]
    seen = [max([max(abs(q[0]), abs(q[3])) for q in seen if (math.hypot(q[1] + q[4], q[2] + q[5]) / 2 > 11.5) == k] or [0.0]) for k in (True, False)]
    print(f"        screw heads of the registered crank reach |x| {seen[0]:.2f} (crankpins) and {seen[1]:.2f} (flanges); the checks below use {PIN_HEAD[1]} and {FLANGE_HEAD[1]}")
    ck(seen[0] <= PIN_HEAD[1] and seen[1] <= FLANGE_HEAD[1] + 0.01, "... so they stay inside the room spec.py gives them")
    parts += [Manifold.cylinder(2 * x, r, r, 96, True).rotate((0, 90, 0)) for r, x in (PIN_HEAD, FLANGE_HEAD)]
    parts = [q.rotate((0, -90, 0)) for q in parts]
    span = [(p.bounding_box()[2], p.bounding_box()[5], p) for p in parts]
    prof = []
    for x in np.arange(-136.8, 156.0, 0.25):
        r = max([np.hypot(*np.asarray(q).T).max() for lo, hi, p in span if lo < x + 0.24 and hi > x for h in (x, x + 0.24) for q in p.slice(h).to_polygons()] or [0.0])
        if prof and abs(prof[-1][0] - r) < 0.01:
            prof[-1] = (prof[-1][0], x + 0.25)                 # same radius: one longer step
        else:
            prof += [(r, x), (r, x + 0.25)]
    crank = Manifold.revolve(CrossSection([[(0, prof[0][1])] + prof + [(0, prof[-1][1])]]), 128).rotate((0, 90, 0))
    x0, x1 = S.MID_X
    mid = crank.trim_by_plane((1, 0, 0), x0 - 1.0).trim_by_plane((-1, 0, 0), -(x1 + 1.0))           # the round middle, the only part that may come closer
    rest = crank.trim_by_plane((-1, 0, 0), -(x0 - 1.0)) + crank.trim_by_plane((1, 0, 0), x1 + 1.0)
    whole = blk + cap + screws
    hit = max((crank.translate((0, 0, -d)) ^ blk).volume() for d in np.r_[np.arange(0.0, 30.0, 1.0), np.arange(30.0, 80.0, 5.0)])
    way = min(rest.translate((0, 0, -d)).min_gap(blk, 5.0) for d in np.r_[np.arange(1.0, 30.0, 1.0), np.arange(30.0, 80.0, 5.0)])
    ck(hit < 1e-3 and way >= 0.3, f"crank (envelope of every angle) lifts straight in from below past the rib; its round middle has {mid.translate((0, 0, -20.0)).min_gap(blk, 5.0):.2f} mm on each side there, the rest {way:.2f}")
    gap, g_rib, g_cap = rest.min_gap(whole, 5.0), mid.min_gap(blk, 5.0), mid.min_gap(cap, 5.0)
    ck(gap >= S.MIN_GAP and abs(g_rib - S.MID_GAP) < 0.02 and abs(g_cap - S.MID_GAP) < 0.02,
       f"at its running place: {gap:.2f} mm free, in the centre catch {g_rib:.2f} to the rib and {g_cap:.2f} to the cap")
    back = [rest.translate((-d, 0, 0)).min_gap(whole, 5.0) for d in np.linspace(0.0, S.CRANK_FLOAT, 5)]
    ck(min(back) >= 0.3 and (crank.translate((-S.CRANK_FLOAT, 0, 0)) ^ whole).volume() < 1e-3, f"pushed {S.CRANK_FLOAT} mm to the rear (possible until the front pulley is tight): {min(back):.2f} mm free")
    drop, wrong = far(crank, (0, 0, 1), 8.0), crank.rotate((0, 0, 180))
    stop = max([d for d in np.arange(0.0, 45.0, 0.5) if (wrong.translate((0, 0, -d)) ^ blk).volume() > 1e-3] or [0.0])
    ck(drop < 1.5, f"upside down the bare crank lies {drop:.2f} mm off its running height")
    ck(stop > 5.0, f"the wrong way round the crank stops {stop:.1f} mm before it is home")
    # end plates
    for k, sx in (("front", 1), ("rear", -1)):
        plate = ML.solid(os.path.join(core, f"end_plate_{k}.stl"))
        play = [far(plate.translate((sx * 0.01, 0, 0)), w, 2.0) for w in ((0, 0, -1), (0, 1, 0), (0, -1, 0))]
        ck((plate ^ blk).volume() < 0.01 and max(play) < 0.3, f"{k} end plate seats; before its spigot touches it can move {play[0]:.2f} down, {play[1]:.2f} / {play[2]:.2f} mm sideways")
    # centre cap: home, straight in past the crank, either way round
    turned = cap.translate((-(x0 + x1) / 2, 0, 0)).rotate((0, 0, 180)).translate(((x0 + x1) / 2, 0, 0))
    ok = [max((c.translate((0, 0, -d)) ^ (blk + crank)).volume() for d in np.r_[0.02, np.arange(0.5, 40.0, 1.0)]) < 1e-2 and c.translate((0, 0, -0.05)).min_gap(blk, 1.0) < 0.06 for c in (cap, turned)]
    side = [min(far(c.translate((0, 0, -0.02)), (0, w, 0), 3.0, to=q) for c in (cap, turned) for w in (1, -1)) for q in (blk, crank)]
    stays = min(mid.min_gap(c.translate((0, s * side[0], 0)), 3.0) for c in (cap, turned) for s in (1, -1))
    ck(all(ok) and abs(side[0] - CAP_AIR) < 0.02 and stays > 0.2, f"centre cap goes straight on under the crank, both ways round; the rib stops it after {side[0]:.2f} mm to each side, then the crank still has {stays:.2f}")
    # both parts 0.1 mm fatter all round, as a printer may make them: the cap's section against the rib's, all the way in
    flat = lambda s: s.trim_by_plane((1, 0, 0), x0 + 1.5).trim_by_plane((-1, 0, 0), -x1 + 1.5).rotate((0, -90, 0)).project()  # noqa: E731
    c2, r2 = flat(cap).offset(0.1), flat(blk.trim_by_plane((0, 0, -1), -5.0)).offset(0.1)
    fat = max((c2.translate((d, 0)) ^ r2).area() for d in np.arange(0.5, 40.0, 0.5))
    ck(fat < 0.3, f"... and still by hand if both print 0.1 mm fat on each side (the guides then touch, {fat:.2f} mm2 of overlap)")
    bars = [Manifold.cylinder(120.0, S.DRIVER_M3 / 2, S.DRIVER_M3 / 2, 32).translate((sum(S.MID_X) / 2, s * CAP_SCREW_Y, P.CASE_FLOOR_Z - CAP_EAR[2] - WASHER[1] - P.M3_HEAD_H - 120.0)) for s in (-1, 1)]
    ck(all((q ^ (blk + cap + crank)).volume() < 1e-3 for q in bars), "a straight 5 mm driver reaches both screws of the centre cap")
    # strip S1 across the V, the crank on it: the rib's roof as the printer builds it
    dz, lie = -P.CASE_FLOOR_Z, []
    for swell in (0.0, 0.05):
        roof = _as_printed(prt, np.array([x0 + 0.3, -17.0, dz + 8.5]), np.array([x1 - 0.3, 17.0, dz + 26.0]), swell=swell)
        lo, hi = 16.0, 19.0
        for _ in range(12):                               # the thickest round bar in the crank's place that does not touch it
            r = (lo + hi) / 2
            lo, hi = (r, hi) if (Manifold.cylinder(5.0, r, r, 720).rotate((0, 90, 0)).translate((x0 + 0.5, 0, dz)) ^ roof).volume() < 1e-3 else (lo, r)
        lie.append(lo - C.JOURNAL_R)
    ck(STRIP_T + 0.05 < min(lie), f"the V as printed ({MID_R:.2f} drawn, 0 to 0.05 of spread) leaves {lie[0]:.2f} to {lie[1]:.2f} mm; the block's height shrinks and takes up to 0.1 more, so S1 ({STRIP_T}) fills it")
    sec = max(blk.rotate((0, -90, 0)).slice((x0 + x1) / 2).to_polygons(), key=len)       # cut across the rib: (-z, y)
    q = np.asarray(sec)
    q = q[(q[:, 1] > -0.01) & (q[:, 1] < MID_SIDE + 0.02) & (q[:, 0] > -MID_R * 1.42) & (q[:, 0] < dz - MID_LEAD + 0.01)]
    q = q[np.argsort(q[:, 0])]                             # from the bottom of the V down one side to the foot
    way = float(np.hypot(*np.diff(q, axis=0).T).sum()) + MID_LEAD * math.sqrt(2.0)
    ck(STRIP_MID / 2 > MID_R + 3.0 and STRIP_L / 2 - way > 25.0, f"S1 across the V: the crank touches it {MID_R:.1f} mm from the bottom of the V, it is thick up to {STRIP_MID / 2:.0f}; {STRIP_L / 2 - way:.0f} mm of each end lie on the block's floor for the tape")
    legs = blk.trim_by_plane((0, 0, 1), P.CASE_FLOOR_Z + MID_LEAD).trim_by_plane((0, 0, -1), -5.0)
    out = min(mid.translate((0, s * 0.3, 0)).min_gap(legs, 5.0) for s in (-1, 1))
    ck(out > STRIP_T + 0.15, f"S1 out by one end: {mid.min_gap(legs, 5.0):.2f} mm between crank and rib on both sides for its {STRIP_T} mm, still {out:.2f} with the crank 0.3 off the middle")
    # a thin end into 01C: up the slot, round, along the crank to the end of the arc
    from shapely.geometry import LineString, polygon
    d, w, _ = CAP_SLOT
    r1, zb = C.JOURNAL_R + S.MID_GAP / 2, P.CASE_FLOOR_Z - CAP_FLAT[2]
    tip = math.atan2(MID_SIDE - CAP_AIR - CAP_TIP, MID_R * math.cos(math.asin((MID_SIDE - CAP_AIR - CAP_TIP - CAP_WIDE) / MID_R)))
    best = (0.0, 0.0)
    for bend in np.arange(2.0, 9.0, 0.25):                # the strip's bend: straight up the far side of the slot, one arc, then round the crank
        a = w / 2 - STRIP_END_T / 2 - 0.05
        f = math.asin((bend - a) / (r1 + bend))
        zc = -(r1 + bend) * math.cos(f)
        line = [(-a, zb - 5.0)] + [(-a + bend * (1 - math.cos(u)), zc + bend * math.sin(u)) for u in np.linspace(0.0, math.pi / 2 - f, 24)] + [(r1 * math.sin(u), -r1 * math.cos(u)) for u in np.linspace(f, tip, 24)[1:]]
        band = polygon.orient(LineString(line).buffer(STRIP_END_T / 2, cap_style="flat"))
        one = Manifold.extrude(CrossSection([np.asarray(band.exterior.coords)[:-1]]), STRIP_END_W).transform(np.array([[0, 0, 1, x1 - d + 0.2], [1, 0, 0, 0], [0, 1, 0, 0]], float))
        assert one.volume() > 0.9 * STRIP_END_T * STRIP_END_W * LineString(line).length
        if max((k ^ (cap + mid)).volume() for k in (one, one.mirror((0, 1, 0)))) < 5e-3:
            best = (float(bend), LineString(line).length - 5.0)
    ck(best[0] >= 4.0 and best[1] < STRIP_END_L - 1.0, f"feeler test: a {STRIP_END_T} mm end of S1 has a free way up the slot and round to the end of the cap's arc, left and right, bent no tighter than r {best[0]:.1f}; that takes {best[1]:.1f} mm, the shoulders let {STRIP_END_L:.0f} in")
    # screwdriver to both cap screws of a rod, straight; block, centre cap and end plates in place (webs and neighbour rods: check_build.py)
    by, zh = _bolt_y(ML), S.ROD_CAP_SEAT - S.M25["head_h"]
    bar = [Manifold.cylinder(120.0, S.DRIVER_M25 / 2, S.DRIVER_M25 / 2, 32).translate((0, s * by, zh - 120.0)) for s in (-1, 1)]
    for c in (1, 2, 3, 4):
        ok = [phi for phi in range(0, 360, 3) if all((ML.moved(q, pose.rod(c, phi)) ^ whole).volume() < 1e-3 for q in bar)]
        ck(len(ok) >= 25, f"rod {c}: both cap screws (at +-{by:.2f}) in reach over {3 * len(ok)} deg of crank, centre cap in place")
    b = [ML.solid(ML.part_path(p)).bounding_box() for p in ML.registry() if p.get("kind") == "rod" and p["name"].startswith(("rod", "bearing"))]
    if b:
        half = max(max(-q[0], q[3]) for q in b)
        room = min(min(abs(S.rod_x(c) - half - x1), abs(S.rod_x(c) + half - x0)) for c in range(1, 9))
        ck(room > 5.0, f"rods, their caps, the driver and the thinner handle never come nearer than {min(room, room + half - S.DRIVER_M25 / 2):.1f} mm (along the crank) to rib, centre cap and S1, at any crank angle: S1 can come out and the cap can go on with all rods in")
    # test slice 01M and dummy D34, from their print files
    tm, td = (trimesh.load(os.path.join(S.PRINT, q + ".stl")) for q in (MSLICE, DUMMY))
    ck(all(m.is_watertight and len(m.split(only_watertight=False)) == 1 for m in (tm, td)), "01M and D34: one watertight solid each")
    a0, a1, w, top = MID_SLICE
    m = ML.solid(tm).translate(((a0 + a1) / 2, 0, P.CASE_FLOOR_Z))
    want = Manifold.cube((a1 - a0, 2 * w, top - P.CASE_FLOOR_Z)).translate((a0, -w, P.CASE_FLOOR_Z)) ^ blk
    ck((m - want).volume() < 0.5 and (want - m).volume() < 20.0, f"01M is the block between x {a0:.0f} and {a1:.0f}: {(m - want).volume():.2f} mm3 more, {(want - m).volume():.1f} less (its number); {tm.extents[2]:.2f} mm high")
    c = tm.center_mass
    up = tm.triangles_center[:, 2] > tm.bounds[1][2] - 1e-3
    y0, y1 = np.abs(tm.triangles[up][:, :, 1]).min(), np.abs(tm.triangles[up][:, :, 1]).max()
    low = tm.section((0, 0, 1), (0, 0, 0.1)).to_2D()[0]
    ck(y1 > 12.0 and low.area > 400.0, f"01M stands on {low.area:.0f} mm2 of floor, upside down on a flat top {2 * y1:.0f} x {a1 - a0:.0f} mm, its middle of mass {tm.bounds[1][2] - c[2]:.0f} mm above that")
    v = td.vertices[(td.vertices[:, 2] > DUMMY_EDGE - 1e-3) & (td.vertices[:, 2] < DUMMY_W - DUMMY_EDGE + 1e-3)]
    r = np.hypot(*(v[:, :2] - (td.vertices[td.vertices[:, 2] < 1e-3][:, :2].max(0) + td.vertices[td.vertices[:, 2] < 1e-3][:, :2].min(0)) / 2).T)
    r07 = max(np.hypot(*np.asarray(q).T).max() for lo, hi, p in span if lo < 3.0 < hi for q in p.slice(3.5).to_polygons())
    ck(abs(r[r > 15].max() - r07) < 0.005 and abs(r[r > 15].min() - r07) < 0.005, f"D34's round is r {r[r > 15].max():.3f} over {DUMMY_W - 2 * DUMMY_EDGE:.1f} mm, the crank's r {r07:.3f}")
    return all(res)


# ---------------------------------------------------------------------------
# pictures
# ---------------------------------------------------------------------------
def _engine(ML, pose, phi, cyls):
    """Crank and rods + pistons of `cyls` at crank angle phi: the registered v2 parts, else engine #1's crank and a plain rod."""
    core = os.path.join(S.ROOT, "skin", "core")
    reg = ML.registry()
    out = [("crank", ML.moved(ML.solid(ML.part_path(p)), pose.crank(phi))) for p in reg if p.get("kind") == "crank"]
    if not out:
        out = [("crank", ML.moved(ML.solid(os.path.join(core, f)).translate((-C.CRANK_DX, 0, 0)), pose.crank(phi)))
               for f in sorted(os.listdir(core)) if f.startswith(("end_web", "segment", "main_shaft", "crankpin"))]
    for kind, at in (("rod", pose.rod), ("piston", pose.piston)):
        for p in reg:
            if p.get("kind") == kind:
                s = ML.solid(ML.part_path(p))
                for c in cyls:
                    out.append(("cap" if "cap" in p["name"] else kind if p["name"].startswith(kind) else "steel", ML.moved(s, at(c, phi))))
    return out


def render():
    import tempfile
    import numpy as np
    from manifold3d import Manifold
    from PIL import Image
    sys.path.insert(0, os.path.join(S.V2, "tools"))
    import meshlib as ML
    import pose
    from skin import materials as MT, studio as ST
    look = {"block": MT.satin_alu, "bank": MT.matte_black, "crank": MT.dark_steel, "rod": MT.painted_header, "piston": MT.brushed_plate,
            "steel": MT.stainless, "plate": MT.painted_header, "driver": lambda: MT._principled("driver", (0.02, 0.12, 0.55), roughness=0.3),
            "cap": lambda: MT._principled("cap", (0.75, 0.22, 0.02), roughness=0.5)}
    tmp = tempfile.mkdtemp()
    blk = ML.solid(os.path.join(S.ASM, "block.stl"))
    banks = [("bank", ML.solid(os.path.join(S.ASM, f"bank_{b}_closed.stl"))) for b in "AB"]
    plates = [("plate", ML.solid(os.path.join(S.ROOT, "skin", "core", f"end_plate_{k}.stl"))) for k in ("front", "rear")]
    flip = np.diag([1.0, -1.0, -1.0, 1.0])

    def shot(items, turn, view, name, zoom=1.0, size=(1100, 860), focus=None):
        """items: (look, solid) in the engine frame; turn: how the engine lies on the bench."""
        U.reset_scene()
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for i, (k, s) in enumerate(items):
            o = ML.moved(s, turn).to_mesh()
            v = np.asarray(o.vert_properties)[:, :3]
            me = U.bpy.data.meshes.new(f"m{i}")
            me.from_pydata(v.tolist(), [], np.asarray(o.tri_verts).tolist())
            ob = U.bpy.data.objects.new(f"o{i}", me)
            U.collection("COL_skin").objects.link(ob)
            U.set_material(U.shade(ob, 25.0), look[k]())
            lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
        bb = (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
        ST.build(bb, float(lo[2]))
        for o in U.bpy.data.objects:                       # the studio's lamps are set for the whole engine
            if o.type == "LIGHT":
                o.data.energy *= (max(hi - lo) / 330.0) ** 2
        ST.camera(view, bb, zoom, target=None if focus is None else (np.asarray(turn) @ np.r_[focus, 1.0])[:3].tolist())
        U.bpy.context.scene.render.threads_mode, U.bpy.context.scene.render.threads = "FIXED", 2
        return ST.render(os.path.join(tmp, name + ".png"), size=size, samples=SAMPLES)

    def side_by_side(files, name):
        ims = [Image.open(q).convert("RGB") for q in files]
        g = Image.new("RGB", (sum(i.width + 12 for i in ims) - 12, ims[0].height), (255, 255, 255))
        x = 0
        for i in ims:
            g.paste(i, (x, 0))
            x += i.width + 12
        g.save(os.path.join(S.V2, "renders", name))
    # 1 from above
    one = shot([("block", blk)], np.eye(4), (0.62, -1.0, 0.85), "top", 0.85, (1456, 1000))
    os.replace(one, os.path.join(S.V2, "renders", "block2_top.png"))
    # 2 upside down: the bare block, and the crank going in (banks on, crank lowered in, end plates next, then the centre cap)
    crank = _engine(ML, pose, 0, ())
    a = shot([("block", blk)], flip, (0.55, -1.0, 0.95), "under", 0.92)
    mid = [("cap", ML.solid(os.path.join(S.ASM, "centre_cap.stl"))), ("steel", ML.solid(os.path.join(S.ASM, "centre_cap_screws.stl")))]
    b = shot([("block", blk)] + banks + [(k, s.translate((0, 0, -48.0))) for k, s in crank] + [(k, s.translate((x, 0, 0))) for (k, s), x in zip(plates, (55.0, -55.0))]
             + [(k, s.translate((0, 0, -95.0 - 12.0 * i))) for i, (k, s) in enumerate(mid)], flip, (0.6, -1.0, 0.8), "step5", 1.25)
    # ... and a cut through the front end plate's spigot: the two arcs of the block it sits on
    x = P.CASE_HALF_LEN - 1.5
    c = shot([(k, s.trim_by_plane((-1, 0, 0), -x)) for k, s in [("block", blk), ("cap", plates[0][1])]], np.eye(4), (1.0, 0.0, 0.0), "seat", 1.5, (860, 860))
    side_by_side((a, b, c), "block2_bottom.png")
    # ... and the centre catch: cut through rib, crank and cap, and the same from below, cap on
    x = sum(S.MID_X) / 2 + 1.0
    c = [(k, s.trim_by_plane((-1, 0, 0), -x)) for k, s in [("block", blk)] + crank + mid]
    c = shot([(k, s) for k, s in c if not s.is_empty()], np.eye(4), (1.0, 0.0, 0.0), "middle", 1.5, (860, 860))
    b = shot([("block", blk)] + crank + plates + mid, flip, (0.45, -0.75, 1.0), "capped", 1.9, focus=(8.0, 0.0, -25.0))
    side_by_side((b, c), "block2_centre_catch.png")
    # 3 build step 6: standing on bank B's deck, bank A level, this rod's crankpin at the top: both cap screws look out
    c, phi = 2, 186.0
    bar = [("driver", ML.moved(Manifold.cylinder(120.0, S.DRIVER_M25 / 2, S.DRIVER_M25 / 2, 48).translate((0, s * _bolt_y(ML), S.ROD_CAP_SEAT - S.M25["head_h"] - 120.0)), pose.rod(c, phi)))
           for s in (-1, 1)]
    t = math.radians(225.0)                               # bank B's axis straight down, bank A's level
    level = np.array([[1, 0, 0, 0], [0, math.cos(t), -math.sin(t), 0], [0, math.sin(t), math.cos(t), 0], [0, 0, 0, 1.0]])
    stuff = [("block", blk)] + banks + plates + mid + _engine(ML, pose, phi, (2, 4, 6, 8))
    a = shot(stuff + bar[:1], level, (0.4, -1.0, 0.85), "step6", 1.35, focus=(30.0, 10.0, -15.0))
    x = S.rod_x(c)
    cut = [(k, s.trim_by_plane((-1, 0, 0), -x)) for k, s in stuff + bar]
    b = shot([(k, s) for k, s in cut if not s.is_empty()], level, (1.0, 0.0, 0.0), "section", 1.55, focus=(x, 5.0, 0.0))
    side_by_side((a, b), "block2_rod_access.png")


if __name__ == "__main__":
    if "--render" in sys.argv:
        render()
    else:
        export()
        sys.exit(0 if check() else 1)
