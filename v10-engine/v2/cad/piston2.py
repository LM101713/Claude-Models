"""10 piston + 10K keeper: nothing is pressed, reamed or glued. One printed part with 2 screws holds everything.

    python3.13 v2/cad/piston2.py       # builds, exports STL + STEP, writes parts/reg/piston2.json

Outside as cad/rods_pistons.piston() (crown, grooves, valve reliefs, lug), but 43.0 mm instead of 44: the piston hangs on one
rail and may turn a little, and at 44 every third or fourth engine had one that could touch its bore. The bank and the rod of
engine #1 still fit. New inside, all of it open towards the skirt (= up on the printer):
  * wrist pin: drops into an open seat in each boss. One V-shaped rib per boss centres it; the keeper
    pushes it in until its pads lie flat on the bosses (hard stop), so the pin has no play.
  * lug: 4 loose bushings on a small shoulder; a rail through them lines them up. 4 and not 3, because the
    rod pushes 25.5 mm beside the rail: a guide shorter than half of that (12.75 mm) can jam like a drawer.
  * keeper: two thick pads (pin and screws), two thin arms, a thick bar and a thin end that reaches through a
    notch in the skirt. The thin parts are the spring that keeps the bushings together. Flat side down on
    the printer. Upside down the end hits the lug, so it only goes on one way.
  * two posts beside the notch catch the bar if somebody leans on the folded rod on the bench.

Local frame (spec.py): wrist pin along X through the origin, crown +Z, lug +Y. The rod always goes in the same
way round: its flute (number 09U) looks to -X, its flat side to +X. Seen from the skirt with the lug on top
that is: flute to the right. The arrow inside the piston says so too.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402

import cadquery as cq  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from common import C, box, bridge_step, cyl_x, cyl_z, safe_clean  # noqa: E402
from manifold3d import Manifold, Mesh  # noqa: E402
from rod2 import BACK, FRONT, bed_chamfer, bronze, edges_along, prism, report, save, screw_z, write_registry  # noqa: E402

# ---------------------------------------------------------------------------
# Numbers. The ones marked OWN differ from spec.py (reason beside them).
# Heights are on the printer's layers (first 0.20, then 0.16): a height between two layers would be
# rounded by the slicer and use up tolerance for nothing.
# ---------------------------------------------------------------------------
LAYER, FIRST = C.LAYER["piston"], 0.20
RP = S.PISTON_D / 2                # 21.5
TOP, BOT = S.CROWN_Z, S.SKIRT_Z
WALL = RP - (C.PISTON_DIA / 2 - C.PISTON_WALL_T)   # 1.5: the inside stays engine #1's (20.0), with everything that sits in it
CROWN = C.PISTON_CROWN_T
GROOVES = ((TOP - 2.5, 0.45), (TOP - 4.3, 0.30))   # ring grooves: height, depth. The upper one is cut into the crown; the lower one into
                                   # the wall, where 1.2 mm has to be left
EDGE, VALVE_RIM = 0.6, 0.8         # 45 deg edge of the crown; the valve pockets stay this far away from it (2 lines on the bed). At 44 mm
                                   # the big ones had 0.7, at 43 they are 0.6 smaller in radius


def on_layer(n):
    """Local z of the top of layer n + 1 (the piston prints crown down)."""
    return TOP - (FIRST + LAYER * n)


# wrist pin seat
BOSS_GAP = S.BOSS_GAP              # 0.37: rod to boss, each side. This is what stops the piston turning about its single
                                   # rail: at 0.5 the skirt can reach the bore when the prints are a bit off, at 0.37 hardly ever
BOSS_X = {-1: FRONT + BOSS_GAP, 1: -BACK + BOSS_GAP}   # inner faces, 2.79 and 3.31: the rod is not centred on its bearing
BOSS_Y = 4.5
BOSS_FACE = on_layer(83)           # -1.48: the keeper's pads lie here, so the pin's axis ends up at z = 0.02
PIN_ROOM = 0.35                    # pin end to end wall, per side (ISO 8734 pins are 19.5 to 20.5 long)
SLOT_W = S.PIN3["d"] + S.HOLE + 0.3   # the slot is wide open; only the ribs touch the pin
SEAT_RIB_X, SEAT_RIB_W = 7.0, 1.0  # one rib per boss, under the middle of the keeper's pad: the pin is not bent
SEAT_SQUEEZE = 0.20                # the keeper pushes the pin this far into the ribs (0.1 to 0.3 with print errors)
SEAT_BEHIND = 0.20                 # room between pin and boss beside the rib
SLOT_LEAD = 0.4
ROD_LEAD = 0.35                    # chamfer on the bosses' inner edges, so the rod drops in between them

# lug
SHOULDER = FIRST + LAYER * 5       # 1.00: shoulder at the crown end, the bushings stand on it
N_BUSH = S.LUG_BUSH_N              # 4 (engine #1: 2 pressed in, 13.4 mm of guide; 3 loose ones: 10.4; 4: 14.3)
LUG_END = on_layer(99)             # -4.04 = spec.LUG_BOTTOM, on a whole layer
LUG_HOLE = S.BUSH["od"] + S.HOLE + 0.10
LUG_MOUTH = 0.4
RAIL_GAP = S.MIN_GAP + 0.03        # only the bushings touch the rail (0.03: the mesh check sees flats, not arcs)
RAIL_R = S.RAIL_D / 2 + RAIL_GAP
STACK_TOP = TOP - SHOULDER
STACK_END = STACK_TOP - N_BUSH * S.BUSH["l"]   # -5.00 +- 0.4 (sintered bushings are 4.0 +- 0.1)

# keeper
K_PAD_T = FIRST + LAYER * 30       # 5.00: pads, from the bosses down
K_BOT = BOSS_FACE - K_PAD_T        # -6.48: the flat side, just inside the skirt, screw heads sunk into it
K_ARM_T = FIRST + LAYER * 12       # 2.12: the arms (spring)
K_ARM_TOP = K_BOT + K_ARM_T        # -4.36: the bushings stand 0.64 +- 0.4 proud of this, so the arms always push
K_IN = -BACK + 0.74                # 3.68: half width of the opening for the rod
K_PAD_X, K_PAD_Y = 18.4, 4.8       # pads on the bosses: 1.65 mm or more round the sunk screw heads
K_ARM_X = 9.4                      # arms reach from K_IN to here
K_BAR_Y = 14.0                     # the opening ends here, at a bar: on the bench the rod folds over 45 deg until it rests on it
K_BAR_T = FIRST + LAYER * 22       # 3.72: thick, so that leaning on the rod does not break it
K_R = RP - WALL - 0.6              # everything inside the skirt stays inside this circle
K_NECK = 3.9                       # half width where it passes the skirt
K_TIP_R = 4.2                      # round end about the rail axis (the lug is 4.5)
K_RAMP = 1.0                       # 45 deg ramps from the thin parts up to pads and bar (no sharp corners where it bends)
K_BED = 0.3                        # chamfer on the bed edges
NOTCH = K_NECK + 0.25              # half width of the notch: guides the keeper's end sideways
NOTCH_TOP = on_layer(98)           # -3.88
SCREW_HOLE = C.hole(C.M3_CLEAR)
SCREW_L = float(C.SCREW_LENGTHS[0])
HEAD_HOLE, HEAD_DEEP = C.hole(C.M3_CBORE), C.M3_HEAD_H + 0.2
SCREW_SEAT = K_BOT + HEAD_DEEP     # underside of the head: 1.8 mm of pad under it, 6.2 mm of screw in the boss
PILOT = C.M3_SELFTAP               # standing hole, proven on engine #1
PILOT_DEEP, MOUTH = 1.0, 0.5       # the mouth takes the plastic the thread pushes up

# posts beside the notch
POST_T, POST_Y = 2.4, 15.5
POST_END = K_BOT + K_BAR_T + 0.6   # 0.6 from the bar, which the bushings push away from them: no contact in normal use
SKIRT_LEAD = 0.6                   # skirt and lug go into the bore first (from the deck)
# what the 0.5 mm of wall took away in strength, given back where the piston is loaded hardest
WEB_X, WEB_R = S.LUG_OD / 2, 1.0   # half width of the web between skirt and lug: as wide as the lug (engine #1: 3.0), rounded into the skirt.
                                   # A piston stuck on a dry rail hangs on it. The slot in the bank is 5.3 there: 0.8 of room, as at the lug
RIM_X, RIM_T = 10.0, 0.5           # the wall opposite the lug is this much thicker inside: the folded rod is leaned on that edge on the bench
MARK_D = 0.4


# ---------------------------------------------------------------------------
# 10 piston
# ---------------------------------------------------------------------------
def _v(d):
    """Seat outline (y, z): straight sides down to a 90 deg V whose flanks are d from the pin axis; flat at the tip."""
    w, tip, k = SLOT_W / 2, 0.35, d * 2 ** 0.5           # flank: |y| + z = k
    return [(-w, BOSS_FACE - 1), (w, BOSS_FACE - 1), (w, k - w), (tip, k - tip), (-tip, k - tip), (-w, k - w)]


def pin_seat(s):
    """Cutter for one boss (s = +1 / -1)."""
    r, w = S.PIN3["d"] / 2, SLOT_W / 2
    x0, x1 = min(BOSS_X.values()) - 1.0, S.PIN3["l"] / 2 + PIN_ROOM
    a, b = SEAT_RIB_X - SEAT_RIB_W / 2, SEAT_RIB_X + SEAT_RIB_W / 2
    free = _v(r + SEAT_BEHIND)
    # the pads stop the pin's axis at BOSS_FACE + r; the bare rib would stop it SEAT_SQUEEZE earlier
    rib = _v(r + (BOSS_FACE + r - SEAT_SQUEEZE) * 0.5 ** 0.5)
    lead = [(-w - SLOT_LEAD - 1, BOSS_FACE - 1), (w + SLOT_LEAD + 1, BOSS_FACE - 1), (w, BOSS_FACE + SLOT_LEAD), (-w, BOSS_FACE + SLOT_LEAD)]
    cut = prism(free, x0, a).fuse(prism(free, b, x1)).fuse(prism(rib, a - 0.01, b + 0.01)).fuse(prism(lead, x0, x1))
    return cut if s > 0 else cut.mirror("YZ")


def _lug():
    """Engine #1's lug and web, longer at the skirt end, with a lead-in at both ends."""
    ro, y = S.LUG_OD / 2, S.RAIL_Y
    lug = cyl_z(ro, LUG_END, TOP, 0, y)
    for z, up in ((TOP, 1), (LUG_END, -1)):
        face = z - up * SKIRT_LEAD
        keep = cq.Solid.makeCone(ro, ro - 1.6, 1.6, cq.Vector(0, y, face), cq.Vector(0, 0, up))
        lug = lug.cut(cyl_z(ro + 1.0, *sorted((face, z + up)), 0, y).cut(keep))
    w, c = WEB_X, SKIRT_LEAD
    pts = [(-w, LUG_END + c), (-w + c, LUG_END), (w - c, LUG_END), (w, LUG_END + c), (w, TOP - c), (w - c, TOP), (-w + c, TOP), (-w, TOP - c)]
    y0 = RP - WALL + 0.5
    web = cq.Workplane("XZ").workplane(offset=-y0).polyline(pts).close().extrude(y0 - y).val()      # the XZ plane looks to -Y
    return lug.fuse(web)


def piston():
    y = S.RAIL_Y
    body = cyl_z(RP, BOT, TOP).cut(cyl_z(RP - WALL, BOT - 0.1, TOP - CROWN))
    inside = cyl_z(RP - 0.5, BOT, TOP - 0.5)
    for s in (-1, 1):
        x = s * BOSS_X[s]
        boss = box(*sorted((x, s * RP)), -BOSS_Y, BOSS_Y, BOSS_FACE, TOP - CROWN + 0.1)
        boss = boss.chamfer(ROD_LEAD, None, [e for e in boss.Edges() if abs(e.Center().x - x) < 1e-6 and abs(e.Center().z - BOSS_FACE) < 1e-6])
        lo, hi = sorted((s * NOTCH, s * (NOTCH + POST_T)))
        post = box(lo, hi, POST_Y, RP, POST_END, TOP - CROWN + 0.1)
        body = body.fuse(boss.intersect(inside)).fuse(post.intersect(inside))
    rim = cyl_z(RP - 0.5, BOT, TOP - CROWN + 0.1).cut(cyl_z(RP - WALL - RIM_T, BOT - 1, TOP)).intersect(box(-RIM_X, RIM_X, -RP, -RP / 2, BOT, TOP))
    body = safe_clean(body.fuse(rim).fuse(_lug()))
    body = body.fillet(WEB_R, edges_along(body, "Z", [(sx * WEB_X, (RP ** 2 - WEB_X ** 2) ** 0.5) for sx in (-1, 1)]))
    # bushing hole with its shoulder, rail hole through the shoulder (chamfer: that edge prints on the bed, and the rail goes in there)
    body = body.cut(cyl_z(LUG_HOLE / 2, LUG_END - 1, STACK_TOP, 0, y)).cut(cyl_z(RAIL_R, LUG_END - 1, TOP + 1, 0, y))
    body = body.cut(cq.Solid.makeCone(LUG_HOLE / 2 + LUG_MOUTH, LUG_HOLE / 2, LUG_MOUTH, cq.Vector(0, y, LUG_END - 0.001), cq.Vector(0, 0, 1)))
    body = body.cut(cq.Solid.makeCone(RAIL_R + 0.4, RAIL_R, 0.4, cq.Vector(0, y, TOP + 0.001), cq.Vector(0, 0, -1)))
    # wrist pin seats and keeper screws
    for s in (-1, 1):
        x = s * S.KEEPER_SCREW_X
        body = body.cut(pin_seat(s)).cut(cyl_z(PILOT / 2, BOSS_FACE - 1, SCREW_SEAT + SCREW_L + PILOT_DEEP, x, 0))
        body = body.cut(cq.Solid.makeCone(PILOT / 2 + MOUTH, PILOT / 2, MOUTH, cq.Vector(x, 0, BOSS_FACE - 0.001), cq.Vector(0, 0, 1)))
    # notch for the keeper's end; 45 deg lead-in on the skirt
    body = body.cut(box(-NOTCH, NOTCH, POST_Y - 1, RP + 1.0, BOT - 1, NOTCH_TOP))
    body = body.cut(cyl_z(RP + 1, BOT - 1, BOT + SKIRT_LEAD).cut(
        cq.Solid.makeCone(RP - SKIRT_LEAD - 1, RP, SKIRT_LEAD + 1, cq.Vector(0, 0, BOT - 1), cq.Vector(0, 0, 1))))
    return safe_clean(_number(_crown(body)))


def _crown(body):
    """Engine #1's crown: 45 deg edge, 2 ring grooves, 4 valve reliefs. Edge and grooves now stop at the lug's web:
    on engine #1 the grooves cut through it into the bushing hole."""
    x = WEB_X + WEB_R
    web = box(-x, x, 0, RP + 3, TOP - 6, TOP + 2)
    keep = cq.Solid.makeCone(RP, RP - EDGE - 1.0, EDGE + 1.0, cq.Vector(0, 0, TOP - EDGE), cq.Vector(0, 0, 1))
    body = body.cut(cyl_z(RP + 1.0, TOP - EDGE, TOP + 1.0).cut(keep).cut(web))
    for zg, deep in GROOVES:
        body = body.cut(cyl_z(RP + 1, zg - 0.4, zg + 0.4).cut(cyl_z(RP - deep, zg - 0.5, zg + 0.5)).cut(web))
    vr = C.VALVE_RELIEF_D / 2
    for x in (-9.5, 9.5):
        for y, r in ((9.0, vr + 0.6), (-9.0, vr - 0.4)):
            r = min(r, RP - EDGE - VALVE_RIM - (x * x + y * y) ** 0.5)
            body = body.cut(cyl_z(r, TOP - C.VALVE_RELIEF_DEPTH, TOP + 1, x, y))
    return body


def _number(body):
    """Inside the crown, readable from the skirt with the lug on top: 10, and an arrow where the rod's 09U side goes."""
    z = TOP - CROWN
    for text, x, y, size in (("10", 0.0, -9.0, 4.0), ("09U", 2.5, -14.2, 4.0)):
        pl = cq.Plane(origin=(x, y, z + MARK_D), xDir=(-1, 0, 0), normal=(0, 0, -1))
        body = body.cut(cq.Workplane(pl).text(text, size, MARK_D + 0.1, halign="center", valign="center", kind="bold").val())
    arrow = cq.Workplane("XY").workplane(offset=z - 0.1).polyline([(-4.6, -12.4), (-4.6, -16.0), (-7.8, -14.2)]).close().extrude(MARK_D + 0.1).val()
    return body.cut(arrow)


# ---------------------------------------------------------------------------
# 10K keeper
# ---------------------------------------------------------------------------
def keeper():
    z0, za, z1 = K_BOT, K_ARM_TOP, BOSS_FACE
    corners = [(sx * K_PAD_X, sy * K_PAD_Y) for sx in (-1, 1) for sy in (-1, 1)]

    def pads(lo, hi):
        p = box(-K_PAD_X, K_PAD_X, -K_PAD_Y, K_PAD_Y, lo, hi)
        return p.fillet(2.0, edges_along(p, "Z", corners))
    # the thin layer: pads, arms and the end under the lug
    flat = pads(z0, za).fuse(box(-K_ARM_X, K_ARM_X, 0, RP, z0, za).intersect(cyl_z(K_R, z0 - 1, z1 + 1)))
    flat = safe_clean(flat.fuse(box(-K_NECK, K_NECK, K_BAR_Y, S.RAIL_Y, z0, za)).fuse(cyl_z(K_TIP_R, z0, za, 0, S.RAIL_Y)))
    flat = flat.fillet(2.0, edges_along(flat, "Z", [(K_ARM_X, K_PAD_Y), (-K_ARM_X, K_PAD_Y)]))
    bar = box(-K_ARM_X, K_ARM_X, K_BAR_Y, RP, z0, z0 + K_BAR_T).intersect(cyl_z(K_R, z0 - 1, z1 + 1))

    def ramp(y, way, x):                                 # rises towards y + way from the thin layer's top
        return prism([(y + way * 0.1, za - 0.1), (y - way * (K_RAMP + 0.1), za - 0.1), (y + way * 0.1, za + K_RAMP + 0.1)], -x, x)
    way = box(-K_IN, K_IN, -K_PAD_Y - 1, K_BAR_Y, z0 - 1, z1 + 1)      # the rod's way
    way = way.fillet(2.5, edges_along(way, "Z", [(K_IN, K_BAR_Y), (-K_IN, K_BAR_Y)]))
    # rail slot: longer than wide, so the arms push left and right of the rail, level with the bushing's middle
    slot = box(-RAIL_R, RAIL_R, S.RAIL_Y - 1.6, S.RAIL_Y + 0.4, z0 - 1, z1 + 1)
    for y in (S.RAIL_Y - 1.6, S.RAIL_Y + 0.4):
        slot = slot.fuse(cyl_z(RAIL_R, z0 - 1, z1 + 1, 0, y))
    k = flat.fuse(pads(za - 0.01, z1)).fuse(bar).fuse(ramp(K_PAD_Y, -1, K_ARM_X)).fuse(ramp(K_BAR_Y, 1, K_ARM_X)).fuse(ramp(K_R - 0.6, -1, K_NECK))
    k = safe_clean(k.cut(way).cut(slot))
    k = bed_chamfer(k, "z", z0, K_BED)
    for s in (-1, 1):
        x = s * S.KEEPER_SCREW_X
        head = cyl_z(HEAD_HOLE / 2, z0 - 1, SCREW_SEAT, x, 0)
        k = k.cut(cyl_z(SCREW_HOLE / 2, z0 - 1, z1 + 1, x, 0)).cut(head)
        k = k.cut(cq.Solid.makeCone(HEAD_HOLE / 2 + K_BED + 0.1, HEAD_HOLE / 2, K_BED + 0.1, cq.Vector(x, 0, z0 - 0.1), cq.Vector(0, 0, 1)))
        k = k.cut(bridge_step(head, SCREW_HOLE / 2, (x, 0, SCREW_SEAT), "z", 1, LAYER))     # the head's seat is a ceiling on the printer
    pl = cq.Plane(origin=(0, 16.6, z0 + K_BAR_T - 0.32), xDir=(1, 0, 0), normal=(0, 0, 1))
    return safe_clean(k.cut(cq.Workplane(pl).text("10K", 3.6, 0.4, halign="center", valign="center", kind="bold").val()))


def bent(path):
    """The keeper as it sits in the engine: its end pushed down by the bushings (shape of a plain spring, clamped at the pads)."""
    m = trimesh.load(path, force="mesh")
    m.merge_vertices()
    s = Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))).refine_to_length(3.0)
    y0, y1 = K_PAD_Y, S.RAIL_Y

    def move(v):
        t = np.maximum(v[:, 1] - y0, 0.0) / (y1 - y0)
        bend = np.where(t <= 1, t * t * (3 - t) / 2, 1 + 1.5 * (t - 1))
        out = v.copy()
        out[:, 2] -= (K_ARM_TOP - STACK_END) * bend
        return out
    g = s.warp_batch(move).to_mesh()
    trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False).export(path)


# ---------------------------------------------------------------------------
# bought parts (for pictures and the motion test)
# ---------------------------------------------------------------------------
def wrist_pin():
    h, r, z = S.PIN3["l"] / 2, S.PIN3["d"] / 2, BOSS_FACE + S.PIN3["d"] / 2
    p = cyl_x(r, -h, h, 0, z)
    return p.chamfer(0.4, None, [e for e in p.Edges() if e.geomType() == "CIRCLE"])


def lug_bushing(i):
    return bronze().rotate((0, 0, 0), (0, 1, 0), 90).translate(cq.Vector(0, S.RAIL_Y, STACK_TOP - (i + 0.5) * S.BUSH["l"]))


def keeper_screw(s):
    return screw_z(C.M3_D, SCREW_L, C.M3_HEAD_D, C.M3_HEAD_H, 2.5, s * S.KEEPER_SCREW_X, 0, SCREW_SEAT)


def print_crown_down(s):
    return s.rotate((0, 0, 0), (1, 0, 0), 180).translate(cq.Vector(0, 0, TOP))


def main():
    parts = []
    printed = [("piston", piston(), "piston.stl", "10_piston", "10", "piston", print_crown_down, "crown down; no brim; 0.16 mm layers (seat heights are on them)"),
               ("keeper", keeper(), "keeper.stl", "10K_keeper", "10K", "keeper: holds wrist pin and lug bushings", lambda s: s.translate(cq.Vector(0, 0, -K_BOT)),
                "flat side down; no brim; solid (100 % infill), it is a spring")]
    for name, shape, local, prn, no, title, turn, note in printed:
        p = save(turn(shape), os.path.join(S.PRINT, prn + ".stl"))
        report(no, shape, p)
        q = save(shape, os.path.join(S.LOCAL, local))
        if name == "keeper":
            bent(q)
        save(shape, os.path.join(S.STEP, prn + ".step"))
        parts.append(dict(name=name, file=local, kind="piston", partno=no, title=title, print=prn + ".stl", qty=8, material="ASA", layer=LAYER, walls=4,
                          infill=25 if name == "piston" else 100, brim=0, supports="none", note=note, group="piston"))
    bought = [("wrist_pin", wrist_pin(), "steel dowel pin 3 x 20 (ISO 8734)")]
    bought += [(f"lug_bush_{i + 1}", lug_bushing(i), "bronze bushing 3 x 5 x 4 (lug)") for i in range(N_BUSH)]
    bought += [("keeper_screw_L", keeper_screw(-1), "M3 x 8 socket head screw with nylon patch"), ("keeper_screw_R", keeper_screw(+1), "M3 x 8 socket head screw with nylon patch")]
    for name, shape, title in bought:
        save(shape, os.path.join(S.LOCAL, name + ".stl"))
        parts.append(dict(name=name, file=name + ".stl", kind="piston", partno="H", title=title, print=None, qty=8, group="steel"))
    write_registry("piston2", parts)
    print(f"bushings stand {K_ARM_TOP - STACK_END:.2f} mm proud of the arms, pin axis at z {BOSS_FACE + S.PIN3['d'] / 2:.2f}, keeper ends at z {K_BOT:.2f} (skirt {BOT}), "
          f"wall {WALL:.2f}, behind the lower ring groove {WALL - GROOVES[1][1]:.2f}")
    assert WALL - GROOVES[1][1] >= 1.2 - 1e-9


if __name__ == "__main__":
    main()
