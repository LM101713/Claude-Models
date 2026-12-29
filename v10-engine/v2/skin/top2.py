"""03C closed cylinder bank, 30C / 30D cylinder heads of the 50 engines, and the test pieces 03T and 30T.

    python3.13 v2/skin/top2.py                # build, export, registry, checks (a few minutes)

Engine #1's banks and heads are printed and stay as they are. The 50 get their own, from the same Blender code
(tools/skin/parts/block.cylinder_bank() without windows, tools/skin/parts/heads.cylinder_head()), and then these cuts:
  decks    a 0.6 mm chamfer round the outer edge of both decks. Long ASA parts curl up a little at their ends and the first layer is
           squashed: with the chamfer the joint is a clean dark line on purpose, not a crack that opens at the corners
  oil      a hole straight down to every rail, with a small cup on top: one drop a year with a needle, nothing has to come off.
           The rail is thicker than the hole, so the head still holds it down
  LEDs     there are none in the 50 (D77): their grooves in the heads' decks are not cut, or the chamfer would leave a 1 mm lip there
  marks    a big A and "2 4 6 8" (30C), a big B and "1 3 5 7" (30D) on the top, under the valve cover: both heads fit on both banks
Everything else is engine #1's, so outside parts, magnets and screws stay the same.
03T and 30T are slices of bank and head with bore 1: with the front slice 01T of the block they make a one-cylinder test engine.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec as S  # noqa: E402  (also puts tools/, cad/ and the repo folder on the path)

from skin import bpyutil as U, engrave as EN, params  # noqa: E402
from skin.params import P  # noqa: E402
from skin.parts import block as B1, heads as H1  # noqa: E402  (engine #1's bank and head)

C = S.C
BANK, HEAD = "03C_cylinder_bank", {"A": "30C_cylinder_head_A", "B": "30D_cylinder_head_B"}
NO = {"A": "30C", "B": "30D"}
CYL = {"A": "2 4 6 8", "B": "1 3 5 7"}

# ---------------------------------------------------------------------------
# This group's own numbers (bank-local frame: x along the crank, y to the valley, z along the bore)
# ---------------------------------------------------------------------------
DECK, TOP = P.DECK_DIST, P.DECK_DIST + P.HEAD_H
DECK_EDGE = 0.6                        # chamfer on the outer edge of both decks
OIL_D = 2.4                            # a 1.5 mm needle finds it; the 3 mm rail does not go in
OIL_CUP = (4.8, 1.2)                   # cone on top that catches the drop: width, depth
BIG, BIG_AT = 20.0, (21.75, -8.0)      # the letter A or B on the head's top: size, place (free of screws and magnets)
SMALL, SMALL_AT = 7.0, (-28.25, -6.0)  # the cylinder numbers beside it
NO_AT = (-28.25, -18.0)                # ... and the part number
SLICE_L = 59.25                        # 03T and 30T: the end with bore 1 and its screws
SLICE_H = 9.0                          # 30T: only the lowest part of the head, enough for rail pocket and screw seats


# ---------------------------------------------------------------------------
# cutters
# ---------------------------------------------------------------------------
def _deck_edge(way, lip=False):
    """Everything outside a 45 deg slope round the deck's outline. way: the part lies on this side of the deck (-1 bank, +1 head)."""
    e, o = DECK_EDGE, 1.0
    X0, X1, YO, YV = P.BLOCK_X_MIN, P.BLOCK_X_MAX, P.BLOCK_Y_OUT, P.BLOCK_Y_VALLEY
    lo, hi = DECK + way * e, DECK - way * o                              # inset 0 at lo, growing past the deck

    def rings(ring):
        return [ring(-0.3, lo + way * 0.3), ring(e + o, hi)]
    cut = U.box("deck_edge", X0 - 6, X1 + 6, YO - 6, YV + 6, *sorted((lo, hi - way * 0.01)))
    U.boolean(cut, U.loft("body", rings(lambda i, z: U.rrect_ring((X0 + X1) / 2, (YO + YV) / 2, X1 - X0 - 2 * i, YV - YO - 2 * i, 3.0 - i * 0.6, z))))
    if lip:                                                              # the bank's deck has a lip on the outside wall
        x0, x1, y = X0 + 6.0, X1 - 6.0, YO - 1.5
        U.boolean(cut, U.loft("lip", rings(lambda i, z: [(x0 + i, y + i, z), (x1 - i, y + i, z), (x1 - i, YO + 6, z), (x0 + i, YO + 6, z)])))
    return cut


# ---------------------------------------------------------------------------
# parts, bank-local frame
# ---------------------------------------------------------------------------
def _engine1(make, **other):
    """Build an engine #1 part with some of its numbers changed, for this call only."""
    cfg = params.data()["config"]
    was = {k: cfg[k] for k in other}
    cfg.update(other)
    try:
        return make()
    finally:
        cfg.update(was)


def bank():
    """03C: engine #1's cylinder bank without windows, chamfered deck. Both banks are the same part."""
    b = _engine1(B1.cylinder_bank, WINDOWS=False)
    b.name = BANK
    U.boolean(b, _deck_edge(-1, lip=True))
    U.shade(b)
    return b


def head(which):
    """30C (bank A's own local frame) or 30D: its mirror image, as engine #1's 30B (x forward, y to the OUTSIDE)."""
    h = _engine1(H1.cylinder_head, LED_GROOVE=dict(P.LED_GROOVE, d=-0.5), LED_WIRE_GROOVE=dict(P.LED_WIRE_GROOVE, d=-0.5))      # not cut
    U.boolean(h, _deck_edge(+1))
    for x in P.BANK_A_CYL_X:
        U.boolean(h, U.cylinder("oil_hole", OIL_D / 2, DECK + P.RAIL_HEAD_ENGAGE, TOP + 1, x, P.RAIL_OFFSET))
        r, d = OIL_CUP[0] / 2, OIL_CUP[1]
        k = (r - OIL_D / 2) / d
        U.boolean(h, U.cylinder("oil_cup", OIL_D / 2, TOP - d, TOP + 1, x, P.RAIL_OFFSET, r2=r + k))
    s = 1 if which == "A" else -1
    if which == "B":
        m = U.mirror_y(h, HEAD["B"])
        U.delete(h)
        h = m
    h.name = HEAD[which]
    # read from beside the engine, the valley at the top. In the 1 mm deep seat of the valve cover
    for text, (x, y), size in ((which, BIG_AT, BIG), (CYL[which], SMALL_AT, SMALL), (NO[which], NO_AT, 5.0)):
        EN.engrave(h, text, ((x, s * y, TOP - 1.0), (0, 0, 1), (s, 0, 0), size))
    U.shade(h)
    return h


def to_engine(o, kind, side):
    """Bank-local -> engine frame. Bank: turned round for B. Head B: the mirror image is already in the part, only tilt and shift."""
    if kind == "bank" or side == "A":
        return U.to_bank(o, side, P.bank_angle_A, P.bank_angle_B)
    return U.move(U.rot(o, 'X', -P.bank_angle_B), P.BANK_OFFSET, 0, 0)


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------
def _tm(obj):
    import numpy as np
    import trimesh
    me = obj.data
    return trimesh.Trimesh(np.array([v.co[:] for v in me.vertices]), [list(p.vertices) for p in me.polygons], process=True)


def _print(obj, name, label, flip):
    """Print position (deck down, lowest point on the bed), with a part number on a hidden top face if it has none yet; the part comes
    back in the frame it came in."""
    if flip:
        U.rot(obj, 'X', 180)
    b = U.bbox(obj)
    d = (-(b[0] + b[1]) / 2, -(b[2] + b[3]) / 2, -b[4])
    U.move(obj, *d)
    ok, msg = U.finalize(obj)
    assert ok, msg
    if label:
        spot = EN.find_spot(_tm(obj), ("+z",), (5.0, 3.5, 2.5), 40.0, label)
        assert spot is not None, f"no room for {label}"
        EN.engrave(obj, label, spot)
    path = os.path.join(S.PRINT, name + ".stl")
    U.export_stl(obj, path)
    m = _tm(obj)
    print(f"{name}: {m.volume / 1000:.1f} cm3, {m.extents[0]:.2f} x {m.extents[1]:.2f} x {m.extents[2]:.2f} mm, lowest z {m.bounds[0][2]:.3f}, watertight {m.is_watertight}, "
          f"solids {len(m.split(only_watertight=False))}", flush=True)
    U.move(obj, *(-v for v in d))
    return U.rot(obj, 'X', 180) if flip else obj


def _slice(obj, name, x0, x1, z1):
    c = U.copy(obj, name)
    U.boolean(c, U.box("slice", x0, x1, -80.0, 80.0, 0.0, z1), "INTERSECT")
    return c


def export():
    U.reset_scene()
    X0, X1 = P.BLOCK_X_MIN, P.BLOCK_X_MAX
    b = bank()
    _print(_slice(b, "03T_bank_slice", X0, X0 + SLICE_L, TOP), "03T_bank_slice", "03T", True)
    b = _print(b, BANK, "03C", True)
    for k in "AB":
        U.export_stl(to_engine(U.copy(b, f"bank_{k}"), "bank", k), os.path.join(S.ASM, f"bank_{k}_closed.stl"))
    for k in "AB":
        h = head(k)
        if k == "B":                                                     # cylinder 1 is at the front of bank B
            _print(_slice(h, "30T_head_slice", X1 - SLICE_L, X1, DECK + SLICE_H), "30T_head_slice", "30T", False)
        h = _print(h, HEAD[k], None, False)
        U.export_stl(to_engine(h, "head", k), os.path.join(S.ASM, f"head_{k}.stl"))
    how = dict(material="ASA", layer=0.2, walls=4, infill=15, supports="none")
    reg = [dict(how, name=f"bank_{k}", file=f"bank_{k}_closed.stl", kind="static", partno="03C", title="cylinder bank, closed", print=BANK + ".stl", qty=1, brim=8,
                note="deck (the face with the 4 big bores and no pegs) on the bed", group="block") for k in "AB"]
    reg += [dict(how, name=f"head_{k}", file=f"head_{k}.stl", kind="static", partno=NO[k], title=f"cylinder head {k} (cylinders {CYL[k]})", print=HEAD[k] + ".stl", qty=1, brim=8,
                 note=f"deck on the bed, the letter {k} up", group="block") for k in "AB"]
    T = dict(how, kind="spare", qty=1, brim=0, group="test")
    reg += [dict(T, name="bank_test_slice", partno="03T", title="end of a bank with bore 1, for the one-cylinder test engine", print="03T_bank_slice.stl",
                 note="deck on the bed; sits on the side B of the block slice 01T"),
            dict(T, name="head_test_slice", partno="30T", title="lowest 9 mm of head B, holds the rail of the one-cylinder test engine", print="30T_head_slice.stl",
                 note="deck on the bed; 2 screws M3 x 8 into 03T")]
    with open(os.path.join(S.REG, "top2.json"), "w") as f:
        json.dump(dict(parts=reg), f, indent=1)


# ---------------------------------------------------------------------------
# checks on the exported meshes
# ---------------------------------------------------------------------------
def check():
    import numpy as np
    import shapely
    import trimesh
    from manifold3d import Manifold, OpType
    sys.path.insert(0, os.path.join(S.V2, "tools"))
    import meshlib as ML
    res = []

    def ck(good, text):
        res.append(bool(good))
        print(("  ok    " if good else "  FAIL  ") + text, flush=True)
    E1, ASM1 = os.path.join(S.ROOT, "skin"), os.path.join(S.ROOT, "skin", "assembly")
    new = {n: trimesh.load(os.path.join(S.PRINT, n + ".stl")) for n in (BANK, HEAD["A"], HEAD["B"], "03T_bank_slice", "30T_head_slice")}
    ck(all(m.is_watertight and len(m.split(only_watertight=False)) == 1 and abs(m.bounds[0][2]) < 1e-3 for m in new.values()), "5 print files: one watertight solid each, on the bed")
    old = {BANK: os.path.join(S.ROOT, "stl", "production50", "03_cylinder_bank_CLOSED.stl"), HEAD["A"]: os.path.join(E1, "30_cylinder_head_A.stl"), HEAD["B"]: os.path.join(E1, "30B_cylinder_head_B.stl")}
    for n, f in old.items():                                             # print frame: both are centred on the bed the same way
        a, b = ML.solid(f), ML.solid(new[n])
        less, more = a - b, b - a
        low = Manifold.cube((400.0, 400.0, P.LED_WIRE_GROOVE["d"] + 0.1), True).translate((0, 0, P.LED_WIRE_GROOVE["d"] / 2))
        led, more = (0.0, more.volume()) if n == BANK else ((more ^ low).volume(), (more - low).volume())
        edge = Manifold.cube((400.0, 400.0, DECK_EDGE + 0.02), True).translate((0, 0, (DECK_EDGE + 0.02) / 2 - 0.01))
        rim, other = (less ^ edge).volume(), less - edge
        if n == BANK:
            words = other.volume()
            txt = f"part number {words:.0f}"
            ok = words < 25
        else:
            top = Manifold.cube((400.0, 400.0, EN.DEPTH + 0.02), True).translate((0, 0, P.HEAD_H - 1.0 - EN.DEPTH / 2))
            words, oil = (other ^ top).volume(), (other - top).volume()
            want = 4 * (math.pi * OIL_D ** 2 / 4 * (P.HEAD_H - P.RAIL_HEAD_ENGAGE - P.RAIL_POCKET_EXTRA) + math.pi * OIL_CUP[1] / 3 * (OIL_CUP[0] ** 2 / 4 + OIL_CUP[0] * OIL_D / 4 - 2 * OIL_D ** 2 / 4))
            txt = f"letters {words:.0f}, 4 oil holes {oil:.0f} (drawn {want:.0f})"
            ok = abs(oil - want) < 0.06 * want and words > 50
        ck(ok and more < 12 and 20 < rim < 160 and np.allclose(new[n].extents, trimesh.load(f).extents, atol=0.01), f"{n}: the old shape and size; taken off: deck edges {rim:.0f} mm3, {txt}; put on: "
           + (f"LED grooves {led:.0f}, " if led else "") + f"the old part number {more:.0f}")
        rings = sorted(ML.solid(new[n]).slice(0.05).to_polygons(), key=lambda q: -abs(shapely.Polygon(q).area))
        inner = min(shapely.LinearRing(rings[0]).distance(shapely.Polygon(q)) for q in rings[1:])
        ck(inner > 4.0, f"{n}: {inner:.1f} mm or more of flat deck stay between the chamfer and every bore, slot and pocket")
    for k in "AB":
        for n, f in ((f"bank_{k}_closed", f"bank_{k}"), (f"head_{k}", f"head_{k}")):
            m, was = trimesh.load(os.path.join(S.ASM, n + ".stl")), ML.solid(os.path.join(ASM1, f + ".stl"))
            gone = (was - ML.solid(m)).volume()                          # only the cuts above
            ck(m.is_watertight and gone < (130 if n.startswith("bank") else 800), f"{n} fills the place of engine #1's ({gone:.0f} of its {was.volume():.0f} mm3 are missing: the cuts)")
    # bores: closed round walls at the height of the old windows (as tools/closed_banks.py)
    b, bad = trimesh.load(os.path.join(S.ASM, "bank_A_closed.stl")), 0
    b.apply_transform(trimesh.transformations.rotation_matrix(math.radians(P.bank_angle_A), (1, 0, 0)))
    for x in P.BANK_A_CYL_X:
        for z in np.linspace(P.WINDOW_BOTTOM, P.WINDOW_TOP, 6):
            a = np.radians(np.arange(180, 361, 10))                      # outboard half (the lug slot is on the valley side)
            d, o = np.c_[np.cos(a), np.sin(a), 0 * a], np.tile([x, 0.0, z], (len(a), 1))
            loc, ray, _ = b.ray.intersects_location(o, d, multiple_hits=False)
            bad += len(a) - len(ray) + int((abs(np.linalg.norm(loc - o[ray], axis=1) - P.BORE_DIA / 2) > 0.06).sum())
    ck(bad == 0, f"4 bores are full round walls, {P.BORE_DIA:g} mm, no window")
    # oil: a 1.5 mm needle straight along each rail from 60 mm above the head down to the rail, everything on
    core = os.path.join(S.ROOT, "skin", "core")
    heads = {k: ML.solid(os.path.join(S.ASM, f"head_{k}.stl")) for k in "AB"}
    outer = {f[:-4]: ML.solid(os.path.join(ASM1, f)) for f in sorted(os.listdir(ASM1)) if f.startswith(("valve_cover", "oil_cap", "intake", "throttle", "header", "boot", "front_cover", "bellhousing", "accessory", "alternator"))}
    s45, hit, held = math.sqrt(0.5), {}, []
    for c in range(1, 9):
        k = C.cyl_bank(c)
        v, w = (1, -1) if k == "A" else (-1, 1)                          # valley side and up, in y
        at = lambda y, z: (S.rod_x(c), s45 * (v * y + w * z), s45 * (y + z))  # noqa: E731,B023
        bar = lambda r, z0, z1: Manifold.cylinder(z1 - z0, r, r, 48).rotate((-w * 45.0, 0, 0)).translate(at(P.RAIL_OFFSET, z0))  # noqa: E731,B023
        for n, s in [(f"head_{k}", heads[k])] + list(outer.items()):
            q = ML.overlap(bar(0.75, P.RAIL_TOP + 0.02, TOP + 60.0), s)
            if q > 0.01:
                hit[n] = max(hit.get(n, 0.0), round(q, 1))
        rail = ML.solid(os.path.join(core, f"rail_{c}.stl"))
        up = (0, w * s45, s45)
        held.append((ML.overlap(rail.translate(tuple(0.4 * q for q in up)), heads[k]), ML.overlap(rail.translate(tuple(1.0 * q for q in up)), heads[k])))
    ck(not hit, f"a 1.5 mm needle goes straight down to all 8 rails with valve covers, intake and everything else on {hit or ''}")
    base = [q[0] for q in held]
    ck(min(q[1] - q[0] for q in held) > 0.5, f"the rails cannot come up through the oil holes: 1 mm too high each one stands {min(q[1] for q in held):.1f} mm3 or more in the pocket's shoulder ({max(base):.1f} at 0.4 mm)")
    # the marks: under the valve cover, so nobody sees them on the finished engine
    vc, cx, cy = P.VC, (P.BLOCK_X_MIN + P.BLOCK_X_MAX) / 2, (P.BLOCK_Y_OUT + P.BLOCK_Y_VALLEY) / 2
    for k in "AB":
        sg = 1 if k == "A" else -1
        slab = Manifold.cube((400.0, 400.0, 0.4), True).translate((0, 0, P.HEAD_H - 1.0 - 0.21))
        words = ((ML.solid(old[HEAD[k]]) - ML.solid(new[HEAD[k]])) ^ slab)
        under = Manifold.cube((P.BLOCK_X_MAX - P.BLOCK_X_MIN - 2 * (vc["x_inset"] + vc["wall"]), vc["y1"] - vc["y0"] - 2 * vc["wall"], 10.0), True).translate((0, sg * ((vc["y0"] + vc["y1"]) / 2 - cy), P.HEAD_H - 1.0))
        oil = Manifold.batch_boolean([Manifold.cylinder(3.0, 3.0, 3.0, 24, True).translate((x - cx, sg * (P.RAIL_OFFSET - cy), P.HEAD_H - 1.0)) for x in P.BANK_A_CYL_X], OpType.Add)
        a, b = (words ^ under).volume(), (words - under - oil).volume()
        ck(a > 30 and b < 0.5, f"head {k}: letter, cylinder numbers and part number all lie under the valve cover ({a:.0f} mm3 there, {b:.2f} beside it)")
    # nothing hits: against every other registered part, and the outside parts no harder than engine #1's heads
    fixed = [(p["name"], ML.solid(ML.part_path(p))) for p in ML.registry() if p.get("kind") in ("static", "crank") and not p["name"].startswith(("bank_", "head_"))]
    hits = []
    for k in "AB":
        for n, me, was in ((f"bank_{k}", ML.solid(os.path.join(S.ASM, f"bank_{k}_closed.stl")), None), (f"head_{k}", heads[k], ML.solid(os.path.join(ASM1, f"head_{k}.stl")))):
            for m, s in fixed + list(outer.items()) + [(f"head_{k}" if n.startswith("bank") else f"bank_{k}", heads[k] if n.startswith("bank") else ML.solid(os.path.join(S.ASM, f"bank_{k}_closed.stl")))]:
                v0 = ML.overlap(me, s)
                if v0 > 0.3 and (was is None or v0 > ML.overlap(was, s) + 0.3):
                    hits.append((n, m, round(v0, 1)))
    ck(not hits, f"no collision with any other part {hits or ''}")
    return all(res)


if __name__ == "__main__":
    export()
    sys.exit(0 if check() else 1)
