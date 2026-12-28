"""01B one-piece block: engine #1's crankcase 01 and valley beam 02 in one, deck closed, floor open.

    python3.13 v2/skin/block2.py              # build, export, registry, checks (half a minute)
    python3.13 v2/skin/block2.py --render     # the three pictures in v2/renders from the exported parts (slow)

Same Blender code path as tools/skin/parts/block.py. The outside is engine #1's to the hundredth (only the
ribs on bank B's side now line up with the bank), so banks, end plates, pan and covers still fit. New inside:
  deck    closed, 12 mm thick, 8 rod slots; each has a funnel with a ramp at the rail, so a drooping rod
          finds the slot by itself (nobody can see it down there). Put the rails in BEFORE the pistons
  floor   open: the crank goes in and a screwdriver reaches every rod cap from below
  ends    solid main webs that close down to a V over the shaft: upside down the crank lies in them like in
          two V-blocks, 1 mm off its running height, while the end plates go on (without them it drops 6 mm)
The part is the same turned end for end, so it cannot be put in the wrong way round.
Also writes 01T, the front 47 mm of the block: a short print with one of every new thing in it.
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
NECK_X = 102.0          # main webs: from spec.SLOT_END_X to here a tunnel for shaft flange and screw heads (they end at 100.5,
                        # + 0.6 float), from here on a V over the shaft's shoulder
CRADLE_GAP = 0.8        # shoulder to that V when the crank runs
HEAD_R, HEAD_X = 16.6, 97.2   # round recess in the web's inner face: the crankpin screw heads turn there (r 15.75, x 95.8, + 0.6 float)
POCKET_X = 103.75       # the end plate's spigot sits in a pocket this deep (0.5 mm of air behind it)
POCKET_Z = -1.5         # top of that pocket at its back wall (the spigot ends at -3, and goes in 1 mm high while the
                        # crank still lies in the webs); from here it rises at 45 deg
BED = 0.5               # chamfer on the bed edges that meet another part (first-layer squish)
PEG_LEAD = 0.6          # chamfer on the bank peg holes: they print at 45 deg here
RIBS_FOLLOW_BANK_B = True   # engine #1's skirt ribs on bank B's side stand 6.5 mm (one rib width) beside the bank's own ribs.
                        # True: moved in line, and the block is the same turned end for end. False: exactly engine #1's
SAMPLES = 32            # pictures only
SLICE_X = 61.5          # test slice 01T: from here to the front end (rod slots 1 and 2, rail feet, pegs, inserts, plate seat)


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


def _tunnel(gap_r, x0, x1):
    """Passage straight up from the floor with a 45 deg roof whose two planes are gap_r from the crank's axis."""
    n, top = S.SLOT_END_HALF_Y, gap_r * math.sqrt(2.0)
    return U.prism("tunnel", [(-n, P.CASE_FLOOR_Z - 1), (n, P.CASE_FLOOR_Z - 1), (n, top - n), (0.0, top), (-n, top - n)], x0, x1)


def _bed_edge(sx):
    """Chamfer across one end face's bottom edge."""
    h, z, o = -sx * P.CASE_HALF_LEN, P.CASE_FLOOR_Z, 1.0
    cut = U.prism("bed_edge", [(h + sx * (BED + o), z - o), (h - sx * o, z - o), (h - sx * o, z + BED + o)], -70.0, 70.0)
    return U.rot(cut, 'Z', 90)                            # the prism's (y, z) section becomes (-x, z)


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


def _bank_hole(b, M, name, r, depth, x, y):
    """Round hole square to a bank face; noted in the engine frame so check() can measure it on the STL."""
    from mathutils import Vector
    z1 = P.FACE_DIST
    c = U.cylinder(name, r, z1 - depth, z1 + 1, x, y)
    c["fit_meta"] = ""
    U.boolean(b, U.transform(c, M))
    F.note(b, name, "bore", r, M @ Vector((x, y, 0)), M.to_3x3() @ Vector((0, 0, 1)), z1 - depth + 0.02, z1 + 0.5)


def block():
    from mathutils import Matrix
    h = P.CASE_HALF_LEN
    b = outside()
    # inside: cavity between the main webs, their tunnels, a seat for each end plate's spigot, the floor
    U.boolean(b, B1._teardrop("cavity", P.CASE_INTERIOR_R, -S.SLOT_END_X, S.SLOT_END_X))
    U.boolean(b, B1._teardrop("head_room", HEAD_R, -HEAD_X, HEAD_X))
    U.boolean(b, _tunnel(S.SLOT_END_HALF_Y, -NECK_X, NECK_X))
    U.boolean(b, _tunnel(P.SHAFT_SHOULDER_D / 2 + CRADLE_GAP, -h - 1, h + 1))
    for sx in (-1, 1):
        U.boolean(b, _spigot_pocket(sx))
        U.boolean(b, _bed_edge(sx))
    U.boolean(b, _floor_opening())
    # both bank faces: rod slots, bank screw inserts, peg holes, rail feet
    z1 = P.FACE_DIST
    for bank in ("A", "B"):
        ang = P.bank_angle_A if bank == "A" else P.bank_angle_B
        M = Matrix.Rotation(math.radians(-ang), 4, 'X') @ (Matrix.Rotation(math.pi, 4, 'Z') if bank == "B" else Matrix.Identity(4))
        for x in P.BANK_A_CYL_X:
            U.boolean(b, U.transform(_rod_slot(x), M))
            F.cut_crush_M(b, "rail_3", P.RAIL_BOTTOM, z1 + 0.01, M @ Matrix.Translation((x, P.RAIL_OFFSET, 0)))
        for x, y in [(x, P.BLOCK_SCREW_VALLEY_Y) for x in P.bank_between_x] + [(x, P.BLOCK_SCREW_END_Y) for x in P.block_end_screws_x]:
            _bank_hole(b, M, "bank_ins", P.insert_hole / 2, P.INSERT_DEPTH, x, y)
        r_peg = (P.LOCATOR_D + P.HOLE_COMP + P.FIT["spigot"]) / 2
        for x, y in P.locator_xy:
            _bank_hole(b, M, "peg", r_peg, P.LOCATOR_H + P.LOCATOR_DEPTH_CLEAR, x, y)
            U.boolean(b, U.transform(U.cylinder("peg_lead", r_peg, z1 - PEG_LEAD, z1 + 1, x, y, r2=r_peg + PEG_LEAD + 1), M))
    # end plates (6 each end) and pan (4, with a chamfer: they print on the bed)
    for sx in (-1, 1):
        lo, hi = sorted((sx * (h - P.INSERT_DEPTH), sx * (h + 1)))
        for y, z in P.end_plate_screws:
            U.boolean(b, U.cylinder("end_ins", P.insert_hole / 2, lo, hi, y, z, "X"))
    z0, r = P.CASE_FLOOR_Z, P.insert_hole / 2
    for x, y in P.base_inserts:
        U.boolean(b, U.cylinder("pan_ins", r, z0 - 1, z0 + P.INSERT_DEPTH, x, y))
        U.boolean(b, U.cylinder("pan_lead", r + BED + 1, z0 - 1, z0 + BED, x, y, r2=r))
    U.shade(b)
    return b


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


def export():
    """parts/asm/block.stl (engine frame), parts/print/ (floor on the bed) and the registry."""
    U.reset_scene()
    F.FITS.clear()
    b = block()
    ok, msg = U.finalize(b)
    assert ok, msg
    _number(b, PARTNO, "+x")                              # on an end face, under the end plate
    U.export_stl(b, os.path.join(S.ASM, "block.stl"))
    t = U.boolean(U.copy(b, SLICE), U.box("rest", -200, SLICE_X, -90, 90, -60, 90))
    U.move(b, dz=-P.CASE_FLOOR_Z)
    U.export_stl(b, os.path.join(S.PRINT, NAME + ".stl"))
    U.finalize(t)
    _number(t, "01T", "-x")                               # on the cut face
    U.move(t, dx=-(SLICE_X + P.CASE_HALF_LEN) / 2, dz=-P.CASE_FLOOR_Z)
    U.export_stl(t, os.path.join(S.PRINT, SLICE + ".stl"))
    same = dict(group="block", material="ASA", layer=0.2, walls=4, infill=15, supports="none")
    reg = [dict(name="block", file="block.stl", kind="static", partno=PARTNO, title="one-piece block (crankcase + valley beam)", print=NAME + ".stl", qty=1,
                brim=5, note="open floor on the bed; brim outside only; either end can be the front", **same),
           dict(name="block_test_slice", kind="spare", partno="01T", title="front 47 mm of the block, to test every new fit first", print=SLICE + ".stl", qty=1,
                brim=0, note="print before the first whole block; not in the engine", **same)]
    with open(os.path.join(S.REG, "block2.json"), "w") as f:
        json.dump(dict(parts=reg), f, indent=1)
    _line(NAME, os.path.join(S.PRINT, NAME + ".stl"))
    _line(SLICE, os.path.join(S.PRINT, SLICE + ".stl"))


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

    def far(part, way, limit, tol=2e-3):
        """How far a part can move along `way` before it touches the block."""
        lo, hi, w = 0.0, limit, np.asarray(way, float) / np.linalg.norm(way)
        for _ in range(12):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if (part.translate(tuple(w * mid)) ^ blk).volume() > tol else (mid, hi)
        return lo
    core = os.path.join(S.ROOT, "skin", "core")
    mesh = trimesh.load(os.path.join(S.ASM, "block.stl"))
    blk = ML.solid(mesh)
    old = ML.solid(os.path.join(S.ROOT, "skin", "assembly", "crankcase.stl")) + ML.solid(os.path.join(core, "valley_beam.stl"))
    ck(mesh.is_watertight and len(mesh.split(only_watertight=False)) == 1, "one watertight solid")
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
        d = (blk - t).volume() + (t - blk).volume()
        ck(d < 40.0, f"the same turned end for end ({d:.0f} mm3 differ: the engraved number)")
    fits = MS.measure(mesh, F.FITS[NAME])
    n = {k: sum(1 for f in fits if f["label"].startswith(k) and f["n"] and f["dev"] < 0.02) for k in ("bank_ins", "end_ins", "pan_ins", "peg", "rail_3 bore", "rail_3 rib")}
    ck(list(n.values()) == [10, 12, 4, 4, 8, 8], f"holes measured on the mesh, size and place right: {n}")
    # crank: a solid of revolution as wide as the crank anywhere at each x, so this holds for every crank angle.
    # The registered v2 crank with its screws, else engine #1's (its meshes have no screw heads: added here)
    parts = [ML.solid(ML.part_path(p)) for p in ML.registry() if p.get("kind") == "crank"]
    if not parts:
        parts = [ML.solid(os.path.join(core, f)).translate((S.CRANK_DX - C.CRANK_DX, 0, 0)) for f in sorted(os.listdir(core)) if f.startswith(("end_web", "segment", "main_shaft", "crankpin"))]
        parts += [Manifold.cylinder(2 * x, r, r, 96, True).rotate((0, 90, 0)) for r, x in ((C.CRANK_R + C.M3_HEAD_D / 2, 95.8), ((C.SHAFT_FLANGE_PCD + C.M3_HEAD_D) / 2, 100.5))]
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
    way = [(crank.translate((0, 0, -d)), d) for d in np.r_[np.arange(0.0, 30.0, 1.0), np.arange(30.0, 80.0, 5.0)]]
    hit, gap = max((m ^ blk).volume() for m, _ in way), crank.min_gap(blk, 5.0)
    ck(hit < 1e-3 and gap >= S.MIN_GAP, f"crank (envelope of every angle) lifts straight in from below, {gap:.2f} mm free when it is in, {min(m.min_gap(blk, 5.0) for m, d in way if d >= 1):.2f} on the way")
    ck(min(crank.translate((s * 0.6, 0, 0)).min_gap(blk, 5.0) for s in (-1, 1)) >= S.MIN_GAP, "still free with the crank pushed 0.6 mm to the front or rear")
    drop = far(crank, (0, 0, 1), 8.0)
    ck(drop < 1.5, f"upside down the crank lies {drop:.2f} mm off its running height (end plate screws nearly line up)")
    # end plates
    for k, sx in (("front", 1), ("rear", -1)):
        plate = ML.solid(os.path.join(core, f"end_plate_{k}.stl"))
        play = [far(plate.translate((sx * 0.01, 0, 0)), w, 2.0) for w in ((0, 0, -1), (0, 1, 0), (0, -1, 0))]
        ck((plate ^ blk).volume() < 0.01 and max(play) < 0.3, f"{k} end plate seats; before its spigot touches it can move {play[0]:.2f} down, {play[1]:.2f} / {play[2]:.2f} mm sideways")
    # screwdriver to both cap screws, straight, block only (webs and neighbour rods: check_build.py)
    by, zh = _bolt_y(ML), S.ROD_CAP_SEAT - S.M25["head_h"]
    bar = [Manifold.cylinder(120.0, S.DRIVER_M25 / 2, S.DRIVER_M25 / 2, 32).translate((0, s * by, zh - 120.0)) for s in (-1, 1)]
    for c in (1, 2):
        ok = [phi for phi in range(0, 360, 3) if all((ML.moved(q, pose.rod(c, phi)) ^ blk).volume() < 1e-3 for q in bar)]
        ck(len(ok) >= 25, f"rods of bank {C.cyl_bank(c)}: both cap screws (at +-{by:.2f}) in reach over {3 * len(ok)} deg of crank")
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
    # 2 upside down: the bare block, and build step 5 (banks on, crank lowered in, end plates next)
    crank = _engine(ML, pose, 0, ())
    a = shot([("block", blk)], flip, (0.55, -1.0, 0.95), "under", 0.92)
    b = shot([("block", blk)] + banks + [(k, s.translate((0, 0, -48.0))) for k, s in crank] + [(k, s.translate((x, 0, 0))) for (k, s), x in zip(plates, (55.0, -55.0))],
             flip, (0.6, -1.0, 0.8), "step5", 1.25)
    # ... and a cut through the front end plate's spigot: the two arcs of the block it sits on
    x = P.CASE_HALF_LEN - 1.5
    c = shot([(k, s.trim_by_plane((-1, 0, 0), -x)) for k, s in [("block", blk), ("cap", plates[0][1])]], np.eye(4), (1.0, 0.0, 0.0), "seat", 1.5, (860, 860))
    side_by_side((a, b, c), "block2_bottom.png")
    # 3 build step 6: standing on bank B's deck, bank A level, this rod's crankpin at the top: both cap screws look out
    c, phi = 2, 186.0
    bar = [("driver", ML.moved(Manifold.cylinder(120.0, S.DRIVER_M25 / 2, S.DRIVER_M25 / 2, 48).translate((0, s * _bolt_y(ML), S.ROD_CAP_SEAT - S.M25["head_h"] - 120.0)), pose.rod(c, phi)))
           for s in (-1, 1)]
    t = math.radians(225.0)                               # bank B's axis straight down, bank A's level
    level = np.array([[1, 0, 0, 0], [0, math.cos(t), -math.sin(t), 0], [0, math.sin(t), math.cos(t), 0], [0, 0, 0, 1.0]])
    stuff = [("block", blk)] + banks + plates + _engine(ML, pose, phi, (2, 4, 6, 8))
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
