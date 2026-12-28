"""Hunt: can every screw, heat-set insert and pulley grub screw of the V8 really be reached, and is it
the right length? Measures the meshes that get printed (skin/core, skin/assembly); changes nothing.

    python3.13 tools/hunt_screws.py fit       # 102 screws: head seat, tip, thread in the insert, head pocket
    python3.13 tools/hunt_screws.py access    # driver / screw path / L-key for every screw, in build order
    python3.13 tools/hunt_screws.py bench     # crank joints and wrist-pin lock screws (rods and pistons swing)
    python3.13 tools/hunt_screws.py inserts   # 74 inserts: soldering iron path, wall round the hole
    python3.13 tools/hunt_screws.py drive     # belt line, grub screws, motor travel against everything near it
    python3.13 tools/hunt_screws.py service   # finished engine: what is in the way of every screw
    python3.13 tools/hunt_screws.py jobs      # can the belt, motor, board, hall sensor come out again?
    python3.13 tools/hunt_screws.py stand     # floor panel and board against the stand plate
    python3.13 tools/hunt_screws.py bodies    # do the screws themselves touch anything, also while the crank turns
    python3.13 tools/hunt_screws.py window    # screw channels that are open at the side (a loose screw falls out)

Tools as asked for in the hunt: hex driver 2.5 mm = shaft 5 mm thick for the first 60 mm (measured from its
tip, 1.5 mm of it in the socket), then a handle 25 mm thick, 100 mm long. L-key 2.5 mm hex = legs of 20 and 56 mm.
Soldering iron = barrel 6 mm thick, 60 mm long, then a handle 20 mm thick.

Written for the bug hunt of 2026-12-28 (D129). It prints what it measures on today's meshes; the comments and some
headings still describe the parts as they were before the fixes.
"""
import math
import os
import sys

import numpy as np
import shapely
import shapely.ops
import trimesh
from manifold3d import CrossSection, FillRule, Manifold, Mesh
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "cad"), os.path.join(ROOT, "tools")]
import config as C  # noqa: E402

S = math.sqrt(0.5)
HEAD_R, HEAD_H, SCREW_L, SHANK_R = C.M3_HEAD_D / 2, C.M3_HEAD_H, 8.0, 1.5
SOCKET = 1.5                     # how deep the hex sits in the head
SHAFT_R, SHAFT_L, HANDLE_R, HANDLE_L = 2.5, 60.0, 12.5, 100.0
KEY_R, KEY_SHORT, KEY_LONG = 1.45, 20.0, 56.0          # 2.5 mm across flats = 2.89 across corners
IRON_R, IRON_L, IRON_HR, IRON_HL = 3.0, 60.0, 10.0, 100.0
INSERT_L, INSERT_R = 5.7, 2.3
TOUCH = 0.5                      # mm3: less overlap than this is two faces touching


# ------------------------------------------------------------------ meshes and tools
def _load(path):
    m = trimesh.load(path, force="mesh")
    return Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


_CACHE = {}


def part(name):
    if name not in _CACHE:
        for d in ("assembly", "core"):
            p = os.path.join(ROOT, "skin", d, name + ".stl")
            if os.path.exists(p):
                _CACHE[name] = _load(p)
                break
        else:
            raise KeyError(name)
    return _CACHE[name]


def names(*prefixes):
    out = []
    for d in ("core", "assembly"):
        for f in sorted(os.listdir(os.path.join(ROOT, "skin", d))):
            if f.endswith(".stl") and f.startswith(prefixes):
                out.append(f[:-4])
    return out


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(p, d):
    """Rotation (rows = local axes) of a frame at p whose +Z points along d (out of the head)."""
    z = unit(d)
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = unit(np.cross(a, z))
    y = np.cross(z, x)
    return np.array([x, y, z])


def to_local(man, p, d):
    R = frame(p, d)
    return man.transform(np.c_[R, -R @ np.asarray(p, float)])


def from_local(man, p, d):
    R = frame(p, d).T
    return man.transform(np.c_[R, np.asarray(p, float)])


def cyl(r, z0, z1, seg=48):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate((0, 0, z0))


def driver():
    """Local frame: z = 0 is the top of the screw head."""
    return cyl(SHAFT_R, 0.02, SHAFT_L - SOCKET) + cyl(HANDLE_R, SHAFT_L - SOCKET, SHAFT_L - SOCKET + HANDLE_L)


def iron():
    return cyl(IRON_R, 0.02, IRON_L) + cyl(IRON_HR, IRON_L, IRON_L + IRON_HL)


def overlap(a, b):
    A, B = a.bounding_box(), b.bounding_box()
    if any(A[i] > B[i + 3] or B[i] > A[i + 3] for i in range(3)):
        return 0.0
    return (a ^ b).volume()


def poly_of(cs):
    """CrossSection -> shapely. Contours are nested (wall, cavity, pillar standing in the cavity ...): even-odd."""
    cs = CrossSection(cs.to_polygons(), FillRule.Positive)
    g = Polygon()
    for r in sorted((Polygon(np.asarray(r)).buffer(0) for r in cs.to_polygons() if len(r) > 2), key=lambda q: -q.area):
        g = g.symmetric_difference(r)
    return g


def slab(man_local, z0, z1):
    """Shadow (shapely) of everything between two heights of a part in the screw's frame."""
    m = man_local.trim_by_plane((0, 0, 1), z0).trim_by_plane((0, 0, -1), -z1)
    if m.is_empty():
        return Polygon()
    return poly_of(m.project())


# ------------------------------------------------------------------ the 102 screws
class Screw:
    def __init__(self, group, tag, p, d, head_part, insert_part, note=""):
        self.group, self.tag, self.p, self.d = group, tag, np.asarray(p, float), unit(d)     # p = head seat on the axis
        self.head_part, self.insert_part, self.note = head_part, insert_part, note

    @property
    def name(self):
        return f"{self.group} {self.tag}"


def bank_pt(x, y, z, bank):
    """Bank-local point -> engine, for the 180 degree turned bank (part 03)."""
    if bank == "B":
        x, y = -x, -y
        return np.array([x, S * (y + z), S * (z - y)])
    return np.array([x, S * (y - z), S * (y + z)])


def bank_dir(v, bank):
    return bank_pt(*v, bank)


def mirror_pt(x, y, z, bank):
    """Bank-A-local point -> engine, for the parts that are mirrored on bank B (heads, flange plates)."""
    p = bank_pt(x, y, z, "A")
    return p if bank == "A" else np.array([p[0] + C.BANK_OFFSET, -p[1], p[2]])


def mirror_dir(v, bank):
    p = bank_pt(*v, "A")
    return p if bank == "A" else np.array([p[0], -p[1], p[2]])


def polar(r, deg):
    a = math.radians(deg)
    return r * math.sin(a), r * math.cos(a)


def screws(motor_z=None):
    import block
    import pan_v8
    import stand_v8
    out = []
    F, D = C.SCREW_FLOOR, C.DECK_DIST
    # crank joints: end web / segment -> crankpin
    depth = C.PIN_END_LEN + C.PIN_SOCKET_CLEAR + C.PIN_SCREW_FLOOR
    for k in range(C.N_THROWS):
        y, z = polar(C.CRANK_R, C.THROW_ANGLE[k])
        fr = "end_web_front" if k == 0 else f"segment_{k}{k+1}"
        re = "end_web_rear" if k == C.N_THROWS - 1 else f"segment_{k+1}{k+2}"
        out.append(Screw("crankpin", f"{k+1} front", (C.THROW_X[k] + C.THROW_INNER / 2 + depth + C.CRANK_DX, y, z), (1, 0, 0), fr, f"crankpin_{k+1}"))
        out.append(Screw("crankpin", f"{k+1} rear", (C.THROW_X[k] - C.THROW_INNER / 2 - depth + C.CRANK_DX, y, z), (-1, 0, 0), re, f"crankpin_{k+1}"))
    for end, sgn in (("front", 1), ("rear", -1)):
        base = C.THROW_ANGLE[0] if sgn > 0 else C.THROW_ANGLE[-1]
        for a in C.SHAFT_FLANGE_BOLT_ANGLES:
            y, z = polar(C.SHAFT_FLANGE_PCD / 2, base + sgn * a)
            out.append(Screw(f"shaft {end}", f"{a:.0f}deg", (sgn * C.FLANGE_OUTER_X + C.CRANK_DX, y, z), (sgn, 0, 0), f"main_shaft_{end}", f"end_web_{end}"))
    # wrist-pin locks (position at crank angle 0, in the engine; on the bench: see bench())
    import rods_pistons as rp
    pl = C.PISTON_PIN_LOCK
    xs = C.WRIST_PIN["l"] / 2 + pl["float_each"] + C.M3_D / 2
    for c in range(1, C.N_CYL + 1):
        b = C.cyl_bank(c)
        _, s, _ = rp.slider(c, 0.0)
        a = C.bank_angle(b)
        wy, wz = polar(s, a)
        ax = np.array([0, *polar(1.0, a)])
        for sg in (-1, 1):
            out.append(Screw("pin lock", f"{c}{'+' if sg > 0 else '-'}", np.array([rp.cyl_x_pos(c) + sg * xs, wy, wz]) + ax * pl["seat_z"], -ax, f"piston_{c}", f"piston_{c}"))
    # end plates
    for end, sgn in (("front", 1), ("rear", -1)):
        for y, z in block.END_PLATE_SCREWS:
            into = "valley_beam" if (y, z) in block.BEAM_END_SCREWS else "crankcase"
            out.append(Screw(f"end plate {end}", f"y{sgn*y:+.0f} z{z:+.0f}", (sgn * (C.CASE_HALF_LEN + F), sgn * y, z), (sgn, 0, 0), f"end_plate_{end}", into))
    # banks and heads
    for b in "AB":
        for x in block.bank_between_x():
            out.append(Screw(f"bank {b}", f"valley x{(x if b == 'A' else -x):+.0f}", bank_pt(x, C.BLOCK_SCREW_VALLEY_Y, C.FACE_DIST + F, b), bank_dir((0, 0, 1), b), f"bank_{b}", "valley_beam"))
        for x in block.block_end_screws_x():
            out.append(Screw(f"bank {b}", f"end x{(x if b == 'A' else -x):+.0f}", bank_pt(x, C.BLOCK_SCREW_END_Y, C.FACE_DIST + F, b), bank_dir((0, 0, 1), b), f"bank_{b}", "crankcase"))
    for b in "AB":
        for x in block.bank_between_x():
            for y in C.HEAD_SCREW_Y:
                p = mirror_pt(x, y, D + F, b)
                out.append(Screw(f"head {b}", f"x{p[0]:+.0f} y'{y:+.0f}", p, mirror_dir((0, 0, 1), b), f"head_{b}", f"bank_{b}"))
    # motor, pan, panel, board
    mz = C.MOTOR_Z if motor_z is None else motor_z
    hp = C.MOTOR["hole_pitch"] / 2
    for dz in (hp, -hp):
        for dy in (-hp, hp):
            out.append(Screw("motor", f"{'top' if dz > 0 else 'bottom'} y{dy:+.0f}", (C.MOTOR_PLATE_X1, dy, mz + dz), (1, 0, 0), "pan", "motor"))
    for x, y in C.PAN_SCREWS:
        out.append(Screw("pan", f"x{x:+.0f} y{y:+.0f}", (x, y, C.CASE_FLOOR_Z - 2.5), (0, 0, -1), "pan", "crankcase"))
    zb = C.PAN["z_bot"]
    for x, y in pan_v8._board_holes():
        out.append(Screw("board", f"x{x:+.0f} y{y:+.0f}", (x, y, zb + C.PAN["panel_t"] + C.PCB["standoff"] + 1.6), (0, 0, 1), "elec_board", "pan_panel"))
    for x, y in pan_v8.panel_screws():
        out.append(Screw("panel", f"x{x:+.0f} y{y:+.0f}", (x, y, zb), (0, 0, -1), "pan_panel", "pan"))
    # header flange plates
    fp = C.EXH_FLANGE_PLATE
    x0, x1 = C.BLOCK_X_MIN + fp["end_inset"] + C.HEADER_SCREW_X_INSET, C.BLOCK_X_MAX - fp["end_inset"] - C.HEADER_SCREW_X_INSET
    for b in "AB":
        for x in (x1, x0):
            p = mirror_pt(x, C.BLOCK_Y_OUT - fp["t"] + (fp["t"] - F + 2.0), D + fp["z1"] - 5.0, b)
            out.append(Screw(f"flange plate {b}", f"x{p[0]:+.0f}", p, mirror_dir((0, -1, 0), b), f"header_plate_{b}", f"head_{b}"))
    # brackets
    ST = C.STAND
    for x, sg in stand_v8.bracket_positions():
        br = f"bracket_{'R' if sg < 0 else 'L'}{x:+.0f}"
        yw = C.PAN["w_sump"] / 2 + 0.2 + (ST["bracket_t"] - F + 1.5)
        for dx in (-8.0, 8.0):
            out.append(Screw("bracket-pan", f"{br[8:]} dx{dx:+.0f}", (x + dx, sg * yw, ST["bracket_tab_z"]), (0, sg, 0), br, "pan"))
    for x, sg in stand_v8.bracket_positions():
        br = f"bracket_{'R' if sg < 0 else 'L'}{x:+.0f}"
        for dx in (-8.0, 8.0):
            out.append(Screw("stand-bracket", f"{br[8:]} dx{dx:+.0f}", (x + dx, sg * ST["foot_y"], ST["z_top"] - F), (0, 0, -1), "stand_plate", br))
    return out


# ------------------------------------------------------------------ 2. length and seat
def seat_of(local):
    """Height (screw frame) where the head lands: the highest level under the head ring that carries it."""
    ring = Point(0, 0).buffer(HEAD_R, 64)
    carries = lambda z: poly_of(local.slice(z)).intersection(ring).area > 3.0
    for z in np.arange(1.2, -1.21, -0.2):
        if carries(float(z)):
            return round(_edge(carries, float(z), float(z) + 0.2), 3)
    return None


def _edge(inside, a, b, n=12):
    """Height between a (inside) and b (outside) where the answer flips."""
    for _ in range(n):
        m = (a + b) / 2
        a, b = (m, b) if inside(m) else (a, m)
    return (a + b) / 2


def hole_span(local, r_nom, lo, hi, step=0.25):
    """Heights over which the part has a hole of about r_nom round the axis: (bottom, mouth, measured radius)."""
    ring = LineString([((r_nom + 0.25) * math.cos(t), (r_nom + 0.25) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 73)])

    def is_hole(z):
        g = poly_of(local.slice(float(z)))
        return not g.is_empty and not g.contains(Point(0, 0)) and ring.intersection(g).length > 0.85 * ring.length
    zs = []
    for z in np.arange(hi, lo, -step):
        if is_hole(z):
            zs.append(float(z))
        elif zs:
            break
    if not zs:
        return None
    r = float(np.median([poly_of(local.slice(z)).distance(Point(0, 0)) for z in zs]))
    return round(_edge(is_hole, zs[-1], zs[-1] - step), 2), round(_edge(is_hole, zs[0], zs[0] + step), 2), r


def fit():
    print("SCREW LENGTH AND SEAT (mm; measured on the meshes, M3 x 8 socket head)")
    print(f"{'screw':34} {'floor':>5} {'gap':>5} {'thread':>6} {'spare':>6} {'pocket':>6} {'proud':>6} {'land mm2 at -0.15/0.75/1.3':>19}")
    rows = []
    for s in screws():
        head = to_local(part(s.head_part), s.p, s.d)
        z_seat = seat_of(head)
        r_thread = {"crankpin": C.M3_TAP / 2, "pin lock": C.M3_SELFTAP / 2, "motor": None}.get(s.group, C.INSERT_HOLE_DIA / 2)
        area = [round(poly_of(head.slice(z_seat - t)).intersection(Point(0, 0).buffer(HEAD_R, 64)).area, 1) for t in (0.15, 0.75, 1.3)]
        # head pocket: how deep the head sits below the surface round it
        rim = Point(0, 0).buffer(3.6).difference(Point(0, 0).buffer(3.3))
        walled = lambda z: poly_of(head.slice(float(z))).intersection(rim).area > 0.5
        zs = [z for z in np.r_[0.1, 0.4, np.arange(1.0, 60.0, 1.0)] if walled(z)]
        pocket = _edge(walled, max(zs), max(zs) + 1.0) - z_seat if zs else 0.0
        pocket_r = min((poly_of(head.slice(float(z))).distance(Point(0, 0)) for z in np.linspace(0.3, min(pocket, 2.9), 4)), default=9) if pocket > 0.5 else None
        tip = z_seat - SCREW_L
        if s.group == "motor":
            eng, spare, gap = tip * -1 - C.MOTOR_PLATE_T, 4.5 - (-tip - C.MOTOR_PLATE_T), 0.0
        elif s.group == "pin lock":                 # self-tapped into the piston boss; the wrist-pin bore crosses it
            tgt = to_local(part(s.insert_part), s.p, s.d)
            ring = Point(0, 0).buffer(r_thread + 0.35).boundary
            eng = spare = 0.0
            for z in np.arange(z_seat - 0.05, z_seat - 12.0, -0.1):
                g = poly_of(tgt.slice(float(z)))
                if g.contains(Point(0, 0)):
                    spare = tip - z
                    break
                eng += 0.1 * (ring.intersection(g).length / ring.length) if z > tip else 0.0
            gap = 0.0
        else:
            tgt = to_local(part(s.insert_part), s.p, s.d)
            sp = hole_span(tgt, r_thread, -20.0, 0.0)
            if sp is None:
                rows.append((s, None))
                print(f"{s.name:34}  NO HOLE FOUND in {s.insert_part}")
                continue
            bot, mouth, r = sp
            ins_bot = mouth - INSERT_L if s.group != "crankpin" else bot
            eng = mouth - max(tip, ins_bot)
            spare = tip - bot
            gap = z_seat - mouth
        proud = HEAD_H - pocket
        rows.append((s, dict(eng=eng, spare=spare, proud=proud, area=area)))
        print(f"{s.name:34} {gap if s.group != 'motor' else C.MOTOR_PLATE_T:5.2f} {z_seat:5.2f} {eng:6.2f} {spare:6.2f} {pocket:6.1f} {proud:6.1f} {str(area):>19}"
              + (f"  pocket r {pocket_r:.2f}" if pocket_r else ""))
    m = [q for q in screws() if q.group == "motor"][0]
    g = poly_of(to_local(part("pan"), m.p, m.d).slice(-0.5))
    print(f"motor screws: plastic under the bare head {g.intersection(Point(0, 0).buffer(HEAD_R, 64)).area:.1f} mm2 through the whole 4 mm wall (slot); under a 7 mm washer {g.intersection(Point(0, 0).buffer(3.5, 64)).area:.1f} mm2; under a 9 mm washer {g.intersection(Point(0, 0).buffer(4.5, 64)).area:.1f} mm2")
    print("floor = plastic under the head; gap = seat against the drawing; thread = mm of screw inside the 5.7 mm insert (or the threaded pin);")
    print("spare = room left below the tip; pocket = depth of the head recess; proud = head above the surface (minus = below); land = plastic under the 5.5 mm head just below the seat and deeper (23.8 = all of it)")
    return rows


# ------------------------------------------------------------------ 1. access in build order
CRANK = ("crankpin", "segment", "end_web", "main_shaft", "bearing", "bush", "rod_", "piston_")


def order():
    """docs/ASSEMBLY.md stages C to F: (label, parts that go on now, screw groups turned now, only these parts are there)."""
    A, B = names("header_A", "collector_A"), names("header_B", "collector_B")
    br = names("bracket_")
    pipes = [n for n in A + B if "plate" not in n]
    return [
        ("C4 end plates", names(*CRANK) + ["crankcase", "valley_beam", "end_plate_front", "end_plate_rear"], ("end plate front", "end plate rear"), None),
        ("D1 bank A", ["bank_A"], ("bank A",), None),
        ("D2-3 rails + head A", ["rail_2", "rail_4", "rail_6", "rail_8", "head_A"], ("head A",), None),
        ("D4 bank B", ["bank_B"], ("bank B",), None),
        ("D4 rails + head B", ["rail_1", "rail_3", "rail_5", "rail_7", "head_B"], ("head B",), None),
        ("E1 motor in the loose pan", [], ("motor",), ["pan", "motor", "pulley_20T"]),
        ("E2 pan onto the case", ["pan", "motor", "pulley_20T"], ("pan",), None),
        ("E4 motor again, belt on", ["spacer_M04", "belt", "pulley_60T"], ("motor",), None),
        ("G1 board on the loose panel", [], ("board",), ["pan_panel", "elec_board"]),
        ("F floor panel", ["pan_panel", "elec_board"], ("panel",), None),
        ("F front parts, bell", ["front_cover", "accessory", "alternator", "damper", "bellhousing"], (), None),
        ("F flange plates", ["header_plate_A", "header_plate_B"], ("flange plate A", "flange plate B"), None),
        ("F brackets to the pan", pipes + br, ("bracket-pan",), None),
        ("F stand plate", ["stand_plate"], ("stand-bracket",), None),
        ("F plinth, boots, covers, intake", ["plinth"] + names("boot_", "valve_cover", "oil_cap", "intake", "throttle"), (), None),
    ]


def near(a, bb, pad=0.0):
    b = a.bounding_box()
    return not any(bb[i] > b[i + 3] + pad or b[i] > bb[i + 3] + pad for i in range(3))


def blockers(tool, on, skip=()):
    """{part: mm3} the tool cuts into."""
    bb, hits = tool.bounding_box(), {}
    for n in on:
        if n in skip or not near(part(n), bb):
            continue
        v = (tool ^ part(n)).volume()
        if v > TOUCH:
            hits[n] = round(v, 1)
    return hits


def closest(tool, on, own, reach=8.0):
    bb, best = tool.bounding_box(), (reach, "-")
    for n in on:
        if n == own or not near(part(n), bb, reach):
            continue
        g = tool.min_gap(part(n), reach)
        if g < best[0]:
            best = (round(g, 1), n)
    return best


def key_arc(p, d, on, leg_in, leg_out, r=KEY_R, sock=SOCKET, z_head=HEAD_H, step=5):
    """Longest swing (degrees) of an L-key: leg_in goes into the head, leg_out turns round. 360 = all the way round."""
    zb = z_head - sock + leg_in
    disc = from_local(cyl(leg_out + r, zb - r, zb + r, 64), p, d)
    bb = disc.bounding_box()
    solid, who = [], []
    for n in on:
        if near(part(n), bb):
            g = slab(to_local(part(n), p, d), zb - r, zb + r).intersection(Point(0, 0).buffer(leg_out + r))
            if g.area > 0.05:
                solid.append(g)
                who.append(n)
    if not solid:
        return 360, who
    g = unary_union(solid)
    free = []
    for a in range(0, 360, step):
        t = math.radians(a)
        bar = LineString([(0, 0), (leg_out * math.cos(t), leg_out * math.sin(t))]).buffer(r, cap_style="square")
        free.append(bar.intersection(g).area < 0.3)
    if all(free):
        return 360, who
    best = run = 0
    for f in free + free:
        run = run + 1 if f else 0
        best = max(best, run)
    return min(best, len(free)) * step - step if best else 0, who


def leg_clear(p, d, on, leg_in, r=KEY_R, sock=SOCKET, z_head=HEAD_H):
    return not blockers(from_local(cyl(r, z_head + 0.02, z_head - sock + leg_in + r), p, d), on)


def driver_needed(s, on):
    """For a blocked driver: how long the 5 mm shaft must be, and how thin a handle still goes in with the 60 mm shaft."""
    top = s.p + s.d * HEAD_H
    long_ = next((L for L in range(int(SHAFT_L), 201) if not blockers(from_local(cyl(SHAFT_R, 0.02, L - SOCKET) + cyl(HANDLE_R, L - SOCKET, L + HANDLE_L), top, s.d), on)), None)
    thin = next((2 * r for r in np.arange(HANDLE_R, 3.0, -0.25) if not blockers(from_local(cyl(SHAFT_R, 0.02, SHAFT_L - SOCKET) + cyl(r, SHAFT_L - SOCKET, SHAFT_L + HANDLE_L), top, s.d), on)), None)
    return f"needs a shaft of {long_} mm, or a handle no thicker than {thin} mm"


def check_access(s, on):
    """One screw with these parts in place."""
    head_top = s.p + s.d * HEAD_H
    drv = from_local(driver(), head_top, s.d)
    path = from_local(cyl(HEAD_R, 0.05, 220.0), s.p, s.d)
    b_drv, b_path = blockers(drv, on), blockers(path, on)
    arcs = {}
    for nm, a, b in (("short leg in", KEY_SHORT, KEY_LONG), ("long leg in", KEY_LONG, KEY_SHORT)):
        arcs[nm] = key_arc(s.p, s.d, on, a, b)[0] if leg_clear(s.p, s.d, on, a) else -1
    gap = closest(drv, on, s.head_part) if not b_drv else (0.0, "-")
    return dict(driver=b_drv, path=b_path, arcs=arcs, gap=gap)


def access(only=None):
    print("ACCESS IN BUILD ORDER (docs/ASSEMBLY.md C to F). driver = straight 5 mm x 60 shaft + 25 mm handle; key = L-key swing in degrees (60 is enough)")
    todo = screws()
    on = []
    for label, add, groups, alone in order():
        on += add
        here = alone if alone else on
        for s in todo:
            if s.group not in groups or (only and only not in s.group):
                continue
            r = check_access(s, here)
            ok = not r["driver"] and not r["path"]
            print(f"  {'ok  ' if ok else 'BAD '} {label:28} {s.name:26} driver {'free, ' + str(r['gap'][0]) + ' mm to ' + r['gap'][1] if not r['driver'] else 'HITS ' + str(r['driver'])}"
                  f"{'' if not r['path'] else '  screw path HITS ' + str(r['path'])}  key short-in {r['arcs']['short leg in']}, long-in {r['arcs']['long leg in']}"
                  + ("" if ok else "  " + driver_needed(s, here)), flush=True)


# ------------------------------------------------------------------ 1b. bench work: rods and pistons still swing
def turn_x(man, y, z, deg):
    """Turn a part by deg about an X axis through (y, z), + = +Y towards +Z."""
    return man.translate((0, -y, -z)).rotate((deg, 0, 0)).translate((0, y, z))


def pin_yz(k):
    y, z = polar(C.CRANK_R, C.THROW_ANGLE[k])
    return y, z


def swing(tool, moving, k, fixed, step=10):
    """Swing (degrees, longest run) a rod has round crankpin k (0..3) with the tool in place and nothing touching."""
    y, z = pin_yz(k)
    free = []
    for a in range(0, 360, step):
        m = [turn_x(x, y, z, a) for x in moving]
        free.append(all(overlap(x, tool) < TOUCH for x in m) and all(overlap(x, f) < 3.0 for x in m for f in fixed))
    if all(free):
        return 360
    best = run = 0
    for f in free + free:
        run = run + 1 if f else 0
        best = max(best, run)
    return min(best, len(free)) * step


def joints():
    """docs/BUILD_ALL_8.md part 1: one joint at a time, bare rods. (screw, crank parts there, rods there)"""
    ring = lambda k: [f"crankpin_ring_{k}a", f"crankpin_ring_{k}b"]
    return [
        ("1 front", ["end_web_front", "crankpin_1"] + ring(1), (1, 2)),
        ("2 front", ["segment_12", "crankpin_2"] + ring(2), (3, 4)),
        ("3 front", ["segment_23", "crankpin_3"] + ring(3), (5, 6)),
        ("4 front", ["segment_34", "crankpin_4"] + ring(4), (7, 8)),
        ("1 rear", ["end_web_front", "crankpin_1", "segment_12", "crankpin_2"] + ring(1) + ring(2), (1, 2, 3, 4)),
        ("2 rear", ["end_web_front", "crankpin_1", "segment_12", "crankpin_2", "segment_23", "crankpin_3"] + ring(2) + ring(3), (1, 2, 3, 4, 5, 6)),
        ("3 rear", ["segment_12", "crankpin_2", "segment_23", "crankpin_3", "segment_34", "crankpin_4"] + ring(3) + ring(4), (3, 4, 5, 6, 7, 8)),
        ("4 rear", ["segment_34", "crankpin_4", "end_web_rear"] + ring(4), (5, 6, 7, 8)),
    ]


def bench():
    todo = {s.tag: s for s in screws() if s.group == "crankpin"}
    print("CRANK JOINTS on the bench (docs/BUILD_ALL_8.md part 1): straight driver, and the swing the rods still have beside it")
    for tag, there, rods in joints():
        s = todo[tag]
        drv = from_local(driver(), s.p + s.d * HEAD_H, s.d)
        hits = blockers(drv, there)
        path = blockers(from_local(cyl(HEAD_R, 0.05, 150.0), s.p, s.d), there)
        near_rods = []
        for c in rods:
            sw = swing(drv, [part(f"rod_{c}")], C.cyl_throw(c), [part(n) for n in there if n.startswith(("end_web", "segment"))])
            if sw < 360:
                near_rods.append(f"rod {c}: {sw}")
        arc = {n: (key_arc(s.p, s.d, there, a, b)[0] if leg_clear(s.p, s.d, there, a) else -1) for n, a, b in (("short", KEY_SHORT, KEY_LONG), ("long", KEY_LONG, KEY_SHORT))}
        print(f"  {'ok  ' if not hits and not path else 'BAD '} crankpin {tag:8} driver {'free' if not hits else hits}  path {'free' if not path else path}"
              f"  rods with a smaller swing: {near_rods if near_rods else 'none'}  key short-in {arc['short']}, long-in {arc['long']}", flush=True)
    print("MAIN SHAFT SCREWS (3 each), whole crank on the bench")
    crank = names("crankpin", "segment", "end_web", "main_shaft")
    for s in screws():
        if s.group.startswith("shaft"):
            r = check_access(s, crank)
            print(f"  {'ok  ' if not r['driver'] and not r['path'] else 'BAD '} {s.name:20} driver {'free, ' + str(r['gap'][0]) + ' mm to ' + r['gap'][1] if not r['driver'] else r['driver']}  key short-in {r['arcs']['short leg in']}, long-in {r['arcs']['long leg in']}")
    locks(crank)


def locks(crank):
    """The 16 wrist-pin lock screws with the piston on a rod on the finished bare crank: try rod and piston angles."""
    import rods_pistons as rp
    print("WRIST-PIN LOCK SCREWS, piston on the finished crank (docs/BUILD_ALL_8.md part 2): rod pointing straight away from the crank, piston tipped")
    pl = C.PISTON_PIN_LOCK
    xs = C.WRIST_PIN["l"] / 2 + pl["float_each"] + C.M3_D / 2
    fixed = [part(n) for n in crank]
    for c in range(1, C.N_CYL + 1):
        k = C.cyl_throw(c)
        b = C.cyl_bank(c)
        _, s0, rod_ang = rp.slider(c, 0.0)
        a0 = C.bank_angle(b)
        wy, wz = polar(s0, a0)
        py, pz = pin_yz(k)
        out = C.THROW_ANGLE[k]                              # crank-angle convention: from +Z towards +Y
        xc = rp.cyl_x_pos(c)
        good = []
        # rod straight out of the crank: turn it by (rod_ang - out) in the +Y -> +Z sense
        rod = turn_x(part(f"rod_{c}"), py, pz, rod_ang - out)
        wy2, wz2 = py + polar(C.ROD_LENGTH, out)[0], pz + polar(C.ROD_LENGTH, out)[1]
        for tilt in range(-75, 76, 15):
            pis = turn_x(part(f"piston_{c}"), wy, wz, a0 - (out + tilt)).translate((0, wy2 - wy, wz2 - wz))
            ax = np.array([0, *polar(1.0, out + tilt)])
            if overlap(pis, rod) > 30.0:                    # the wrist-pin bushing area touches by design
                continue
            res = []
            for sg in (-1, 1):
                p = np.array([xc + sg * xs, wy2, wz2]) + ax * pl["seat_z"]
                drv = from_local(driver(), p - ax * HEAD_H, -ax)
                res.append(all(overlap(drv, f) < TOUCH for f in fixed + [rod, pis]))
            if all(res):
                good.append(tilt)
        print(f"  {'ok  ' if good else 'BAD '} cylinder {c}: straight driver with the 25 mm handle reaches both screws at piston tilt {good} deg", flush=True)


# ------------------------------------------------------------------ 3. inserts
def walls(local, mouth, r_hole, depth=INSERT_L, step=0.3):
    """Thinnest plastic (mm) between the insert (4.6 mm) and the next open space, over the insert's length."""
    best = (99.0, 0.0, 0.0)
    for t in np.arange(0.15, depth, step):
        g = poly_of(local.slice(float(mouth - t)))
        void = Point(0, 0).buffer(14, 64).difference(g)
        for v in getattr(void, "geoms", [void]):
            if v.distance(Point(0, 0)) < r_hole - 0.3:            # the hole itself
                far = v.difference(Point(0, 0).buffer(r_hole + 0.35, 64))
                if far.area < 0.05:
                    continue
                v = far                                             # the hole is broken into something
            q = shapely.ops.nearest_points(Point(0, 0), v)[1]
            d = q.distance(Point(0, 0)) - INSERT_R
            if d < best[0]:
                best = (d, float(t), math.degrees(math.atan2(q.y, q.x)))
    return best


def inserts():
    print("HEAT-SET INSERTS: iron = 6 mm barrel 60 mm + 20 mm handle, straight along the hole, part on its own. wall = plastic left beside the 4.6 mm insert")
    n = 0
    seen = {}
    for s in screws():
        if s.group in ("crankpin", "pin lock", "motor"):
            continue
        n += 1
        loc = to_local(part(s.insert_part), s.p, s.d)
        sp = hole_span(loc, C.INSERT_HOLE_DIA / 2, -20.0, 0.5)
        if sp is None:
            print("  BAD ", s.name, "no insert hole")
            continue
        bot, mouth, r = sp
        tool = from_local(iron().translate((0, 0, mouth)), s.p, s.d)
        v = (tool ^ part(s.insert_part)).volume()
        around = [q for q in (poly_of(loc.slice(float(z))) for z in np.arange(mouth + 0.2, mouth + 59, 1.0)) if not q.is_empty]
        side = min((q.distance(Point(0, 0)) - IRON_R for q in around), default=99.0)
        w, t, a = walls(loc, mouth, r)
        solid_below = 0.0
        for z in np.arange(bot - 0.15, bot - 8.0, -0.2):
            if not poly_of(loc.slice(float(z))).contains(Point(0, 0)):
                break
            solid_below = bot - z
        # which way does the screw pull? The insert goes in from the mouth, the screw comes from the same side
        flat = poly_of(to_local(part(s.head_part), s.p, s.d).slice(mouth + 0.3)).distance(Point(0, 0))
        caps = "held in by the clamped part" if flat < INSERT_R - 0.15 else f"NOT covered (hole r {flat:.2f})"
        bad = v > TOUCH or w < 1.5
        # the printed insert guide J3 is a 12 mm tower: does it stand flat on this hole?
        above = max(poly_of(loc.slice(float(mouth + h))).intersection(Point(0, 0).buffer(5.9, 64)).area for h in (0.2, 1.0, 2.0, 4.0))
        guide = "guide J3 fits" if above < 0.5 else "guide J3 does NOT fit"
        print(f"  {'BAD ' if bad else 'ok  '} {s.insert_part:14} for {s.name:26} iron {'free' if v <= TOUCH else 'HITS %.0f mm3' % v}, side gap {('%.1f' % side) if side < 9 else 'wide':>4}  hole r {r:.2f} depth {mouth - bot:4.1f}"
              f"  wall {w:4.2f} at {t:.1f} deep  floor {solid_below:3.1f}  {caps}  {guide}", flush=True)
        seen.setdefault(s.insert_part, []).append(w)
    on = []
    for label, add, _, alone in order():
        if label.startswith("E1"):
            break
        on += add if not alone else []
    late = [s for s in screws() if s.group == "pan" or s.group.startswith("flange plate")]
    hit = [s.name for s in late if blockers(from_local(iron().translate((0, 0, hole_span(to_local(part(s.insert_part), s.p, s.d), C.INSERT_HOLE_DIA / 2, -20.0, 0.5)[1])), s.p, s.d), on)]
    print(f"{len(late)} inserts that docs/BUILD_ALL_8.md part 0 does not list (4 crankcase floor, 4 in the heads), put in later on the built engine: iron {'free' if not hit else 'blocked at ' + str(hit)}")
    print(f"{n} inserts. Thinnest wall per part: " + ", ".join(f"{k} {min(v):.2f}" for k, v in seen.items()))


# ------------------------------------------------------------------ 4. pulleys, belt, motor travel
def belt_loop(c, d1, d2):
    """Belt length round two circles at centre distance c."""
    return 2 * c + math.pi * (d1 + d2) / 2 + (d1 - d2) ** 2 / (4 * c)


def drive():
    on = []
    for label, add, _, alone in order():
        if not alone:
            on += add
        if label.startswith("E4"):
            break
    print("BELT LINE (x, mm, from the meshes)")
    b = part("belt").bounding_box()
    print(f"  belt {b[0]:.2f} .. {b[3]:.2f} (middle {(b[0] + b[3]) / 2:.2f})")
    for n, z, od in (("pulley_60T", 0.0, C.PULLEY_BIG["od"]), ("pulley_20T", C.MOTOR_Z, C.PULLEY_SMALL["od"])):
        m = part(n)
        bb = m.bounding_box()
        # flanges = where the pulley is wider than its toothed drum
        xs = [x for x in np.arange(bb[0] + 0.05, bb[3], 0.05)
              if max(abs(v) for v in _yz_bounds(m, x, z)) > od / 2 + 0.8]
        hub_end = C.PULLEY_HUB_X + (C.PULLEY_BIG if "60" in n else C.PULLEY_SMALL)["hub_len"]
        front = [x for x in xs if x > hub_end + 2]
        back = [x for x in xs if hub_end - 0.2 < x <= hub_end + 2]
        print(f"  {n}: hub face {bb[0]:.2f}, drum between the flanges {max(back) + 0.05:.2f} .. {min(front) - 0.05:.2f} (middle {(max(back) + min(front)) / 2:.2f}), end {bb[3]:.2f}")
    print("GETTING THE BELT ON: loop length needed (mm)")
    c_top = -C.MOTOR_SLOT_TOP
    d1, d2 = C.PITCH_D_BIG, C.PITCH_D_SMALL
    ride = 2 * (0.75 + 0.254)            # GT2: tooth height 0.75 + pitch line 0.254 above the tooth root, when the tooth tips ride on a flange
    f1, f2 = C.PULLEY_BIG["od"] + 5.4 + ride, C.PULLEY_SMALL["od"] + 3.0 + ride
    for label, c in (("motor pushed right up", c_top), ("motor at its running height", C.BELT_CENTRE)):
        print(f"  {label} (centres {c:.2f}): sitting on both drums {belt_loop(c, d1, d2):.1f}; lifted over the front flange of the SMALL pulley {belt_loop(c, d1, f2):.1f}; over the BIG pulley's flange {belt_loop(c, f1, d2):.1f}; the belt is {C.BELT_LEN:.0f}")

    print("GRUB SCREWS, belt and pan on, front cover off: 1.5 mm L-key, legs 14 and 45 mm (DIN 911); angle 0 = +Y (right), 90 = up")
    x = C.PULLEY_HUB_X + C.PULLEY_BIG["hub_len"] / 2
    for n, z, hr in (("pulley_60T", 0.0, C.PULLEY_BIG["hub_d"] / 2), ("pulley_20T", C.MOTOR_Z, C.PULLEY_SMALL["hub_d"] / 2)):
        others = [q for q in on if q != n]
        good, straight = [], []
        for a in range(0, 360, 15):
            t = math.radians(a)
            d = np.array([0, math.cos(t), math.sin(t)])
            p = np.array([x, 0, z]) + d * hr
            res = {}
            for nm, la, lb in (("short in", 14.0, 45.0), ("long in", 45.0, 14.0)):
                res[nm] = key_arc(p, d, on, la, lb, r=0.87, sock=1.0, z_head=0.0)[0] if leg_clear(p, d, others, la, r=0.87, sock=1.0, z_head=0.0) else -1
            good.append((a, res["short in"], res["long in"]))
            # straight 1.5 mm driver, 4 mm shaft
            drv = from_local(cyl(2.0, 0.02, 60.0) + cyl(9.0, 60.0, 150.0), p, d)
            if not blockers(drv, on):
                straight.append(a)
        print(f"  {n}: hub x {C.PULLEY_HUB_X:.2f}..{C.PULLEY_HUB_X + 7:.2f}, grub at x {x:.2f}, hub r {hr}")
        print("    angle: (short leg in, long leg in) swing " + "  ".join(f"{a}:({s_},{l_})" for a, s_, l_ in good))
        print(f"    straight 1.5 mm driver (4 mm shaft, 18 mm handle) free at {straight}")
    travel()


def _yz_bounds(m, x, z0):
    g = poly_of(m.transform(np.array([[0, 1, 0, 0], [0, 0, 1, -z0], [1, 0, 0, 0]], float)).slice(float(x)))
    return g.bounds if not g.is_empty else (0, 0, 0, 0)


def travel(step=0.25):
    print("MOTOR TRAVEL: motor + 20T pulley + its 4 screw heads slid through the slots, everything else in place")
    top, bot = C.MOTOR_SLOT_TOP, C.MOTOR_SLOT_BOTTOM
    hp = C.MOTOR["hole_pitch"] / 2
    pan_heads = [Manifold.cylinder(HEAD_H, HEAD_R, HEAD_R, 32).translate((x, y, C.CASE_FLOOR_Z - 2.5 - HEAD_H)) for x, y in C.PAN_SCREWS]
    env = {n: part(n) for n in ["pan", "pan_panel", "elec_board", "crankcase", "end_plate_front", "front_cover", "stand_plate", "plinth", "accessory", "damper"] + names("bracket_")}
    env["pan screw heads"] = pan_heads[0] + pan_heads[1] + pan_heads[2] + pan_heads[3]
    print(f"  slot: motor axis z {top:.2f} .. {bot:.2f}; 210 mm belt runs at {C.MOTOR_Z:.2f}, 220 mm belt at {C.MOTOR_Z_ALT:.2f}")
    for wash in (0.0, 0.5):
        first = {}
        gaps = {}
        for dz in np.arange(0.0, top - bot + 1e-6, step):
            z = top - dz
            mv = {"motor": part("motor").translate((0, 0, z - C.MOTOR_Z)), "pulley_20T": part("pulley_20T").translate((0, 0, z - C.MOTOR_Z))}
            heads = Manifold()
            for sy in (-hp, hp):
                for sz in (-hp, hp):
                    h = from_local(cyl(HEAD_R, wash, wash + HEAD_H, 32) + (cyl(3.5, 0.0, wash, 32) if wash else Manifold()), (C.MOTOR_PLATE_X1 + 0.01, sy, z + sz), (1, 0, 0))
                    heads = heads + h
            mv["motor screw heads"] = heads
            for a, ma in mv.items():
                for n, mb in env.items():
                    if n == "pan" and a in ("motor", "motor screw heads"):
                        lim = 20.0                                   # the faces touch by design (float rounding over 1700 mm2)
                    else:
                        lim = TOUCH
                    v = overlap(ma, mb)
                    if v > lim and (a, n) not in first:
                        first[(a, n)] = (z, v)
                    if abs(z - C.MOTOR_Z) < step / 2 and a == "motor screw heads" and n == "front_cover":
                        gaps["now"] = ma.min_gap(mb, 10.0)
        print(f"  washers {'none' if not wash else '0.5 mm thick, 7 mm'}: " + ("nothing touches" if not first else "; ".join(f"{a} hits {n} from motor z {z:.2f} ({C.MOTOR_Z - z:+.2f} mm below the 210 mm belt position), {v:.0f} mm3" for (a, n), (z, v) in first.items())))
        if gaps:
            print(f"    gap screw heads to the front cover at the 210 mm belt position: {gaps['now']:.2f} mm")


# ------------------------------------------------------------------ service on the finished engine
def all_parts():
    on = []
    for _, add, _, alone in order():
        if not alone:
            on += add
    return on + ["bearing608_front", "bearing608_rear"]


def service():
    on = sorted(set(all_parts()))
    print(f"FINISHED ENGINE ({len(on)} parts on): what is in the way of every screw")
    group = {}
    for s in screws():
        if s.group in ("crankpin", "pin lock") or s.group.startswith("shaft"):
            continue
        r = check_access(s, on)
        need = sorted(set(r["driver"]) | set(r["path"]))
        key = (s.group, tuple(need), max(r["arcs"].values()) >= 60)
        group.setdefault(key, []).append((s.tag, r["arcs"]))
    for (g, need, k), lst in group.items():
        print(f"  {g:16} x{len(lst):<2} {'free' if not need else 'behind ' + ', '.join(need)}   L-key {'can turn' if k else 'cannot turn'} {[(t, a['short leg in'], a['long leg in']) for t, a in lst][:3]}")


# ------------------------------------------------------------------ 6. floor panel and stand plate
def round_fit(ring):
    """Diameter of the biggest round thing that goes through a hole."""
    q = Polygon(ring)
    lo, hi = 0.0, 80.0
    for _ in range(24):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if q.buffer(-m).is_empty else (m, hi)
    return round(2 * lo, 1)


def holes_of(g, least=1.5):
    out = [(round_fit(r), [round(v, 1) for v in Polygon(r).bounds]) for q in getattr(g, "geoms", [g]) for r in q.interiors]
    return sorted((h for h in out if h[0] >= least), reverse=True)


def stand(cw=None, cd=None):
    """With two numbers (stand 222 114): try a cut-out of that size (x, y) instead of the one in the mesh."""
    zt, zb = C.STAND["z_top"], C.PAN["z_bot"]
    plate = part("stand_plate")
    if cw:
        cw, cd = float(cw), float(cd)
        plate = plate - Manifold.cube((cw, cd, 40.0), True).translate((0, 0, zt - 5))
    hole = max((Polygon(r) for g in [poly_of(plate.slice(zt - 5.0))] for q in getattr(g, "geoms", [g]) for r in q.interiors), key=lambda q: q.area)
    pan_out = poly_of(part("pan_panel").slice(zb + 1.0))
    print("FLOOR PANEL AGAINST THE STAND PLATE (mm)" + (f", TRIAL cut-out {cw:.0f} x {cd:.0f}" if cw else ""))
    print(f"  cut-out in the plate: x {hole.bounds[0]:.1f} .. {hole.bounds[2]:.1f}, y {hole.bounds[1]:.1f} .. {hole.bounds[3]:.1f}")
    print(f"  panel outline:        x {pan_out.bounds[0]:.1f} .. {pan_out.bounds[2]:.1f}, y {pan_out.bounds[1]:.1f} .. {pan_out.bounds[3]:.1f}")
    print(f"  panel that lies over solid plate: {Polygon(pan_out.exterior).difference(hole).area:.0f} of {Polygon(pan_out.exterior).area:.0f} mm2")
    for s in screws():
        if s.group == "panel":
            q = Point(s.p[0], s.p[1])
            v = (from_local(driver(), s.p + s.d * HEAD_H, s.d) ^ plate).volume()
            print(f"    {s.name}: {'inside the cut-out' if hole.contains(q) else 'under the plate, %.1f mm outside the cut-out' % hole.distance(q)}, straight driver {'free' if v < TOUCH else 'blocked'}")
    b = (part("pan_panel") + part("elec_board")).bounding_box()
    worst = max(((part("pan_panel") + part("elec_board")).translate((0, 0, -z)) ^ plate).volume() for z in range(28, 90, 2))
    print(f"  gap pan bottom to plate top {zb - zt:.1f}; panel with the board on it is {b[5] - b[2]:.1f} tall; dropped straight down it {'passes' if worst < TOUCH else 'hits the plate (%.0f mm3)' % worst}")
    print("WAYS INTO THE CLOSED PAN for the plinth's 4 leads (biggest round thing that fits; a 3-pin JST XH plug is 9.8 x 5.7, a 4-pin one 2.5 longer)")
    print(f"  through the floor panel: {holes_of(poly_of(part('pan_panel').project()))[:3]}")
    turn = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)
    print(f"  through the rear wall (inside the bellhousing): {holes_of(poly_of(part('pan').transform(turn).slice(-116.5)))}")
    print(f"  through the front wall (behind the front cover): {holes_of(poly_of(part('pan').transform(turn).slice(116.0)))}")
    print(f"  through the top skin (under the crankcase): {holes_of(poly_of(part('pan').slice(-34.0)))}")
    bell = poly_of(part("bellhousing").transform(turn).slice(-119.0))
    print(f"  bellhousing rim: one closed ring = {len(getattr(bell, 'geoms', [bell])) >= 1 and any(Polygon(r).contains(Point(28, -46)) for q in getattr(bell, 'geoms', [bell]) for r in q.interiors)}")
    foot = [n for n in names("stand_plate", "plinth")]
    print(f"  plinth: touches the stand plate, overlap {overlap(part(foot[0]), part(foot[1])):.1f} mm3 (no peg, screw or magnet between them)")
    zs = sorted(((part(n).bounding_box()[5], n) for n in names("head_", "accessory", "alternator", "header", "front_cover", "bellhousing", "damper")), reverse=True)[:4]
    print("  upside down before the covers go on, it stands on: " + ", ".join(f"{n} {z:.1f}" for z, n in zs))
    zs = sorted(((part(n).bounding_box()[5], n) for n in all_parts()), reverse=True)[:4]
    print("  upside down when finished: " + ", ".join(f"{n} {z:.1f}" for z, n in zs))
    ys = sorted(((max(-part(n).bounding_box()[1], part(n).bounding_box()[4]), n) for n in all_parts()), reverse=True)
    print("  on its side: widest points |y| " + ", ".join(f"{n} {y:.1f}" for y, n in ys[:4]) + f"; stand plate {C.STAND['w'] / 2:.0f}")


# ------------------------------------------------------------------ screw channels open at the side
def window():
    print("SCREW CHANNELS: can a loose screw fall out sideways before it reaches its hole? (opening wide enough for the 5.5 head / the 3 mm shank)")
    for s in screws():
        if not s.group.startswith(("bank", "head", "crankpin")):
            continue
        loc = to_local(part(s.head_part), s.p, s.d)
        head_open, shank_open = [], []
        for z in np.arange(0.5, 60.0, 1.0):
            g = poly_of(loc.slice(float(z)))
            if g.is_empty:
                break
            free = Point(0, 0).buffer(30, 64).difference(g)
            for r, lst in ((HEAD_R - 0.02, head_open), (SHANK_R, shank_open)):
                room = free.buffer(-r)
                room = [q for q in getattr(room, "geoms", [room]) if q.distance(Point(0, 0)) < 0.2]
                if room and max(Point(0, 0).hausdorff_distance(q) for q in room) > 4.0:
                    lst.append(z)
        if len(shank_open) >= 3:
            print(f"  {s.name:24} channel open to the next space: shank fits out over {len(shank_open)} mm ({min(shank_open):.1f} .. {max(shank_open):.1f} above the seat), head fits out over {len(head_open)} mm"
                  + (f" ({min(head_open):.1f} .. {max(head_open):.1f})" if head_open else ""))


# ------------------------------------------------------------------ taking things out again
def slide(move, legs, on, tol=1.0, step=2.0):
    """Move parts along (dx, dy, dz) legs one after the other. Returns the worst {(part, obstacle): (mm3, travelled)} above what overlaps at the start."""
    hits, off, gone = {}, np.zeros(3), 0.0
    base = {(a, b): overlap(part(a), part(b)) for a in move for b in on}
    for leg in legs:
        leg = np.asarray(leg, float)
        n = max(1, int(np.linalg.norm(leg) / step))
        for i in range(1, n + 1):
            o = off + leg * i / n
            for a in move:
                m = part(a).translate(tuple(o))
                bb = m.bounding_box()
                for b in on:
                    if not near(part(b), bb):
                        continue
                    v = (m ^ part(b)).volume() - base[(a, b)]
                    if v > tol and v > hits.get((a, b), (0, 0))[0]:
                        hits[(a, b)] = (round(v), round(gone + np.linalg.norm(leg) * i / n))
        off, gone = off + leg, gone + np.linalg.norm(leg)
    return hits


def jobs():
    everything = set(all_parts())
    say = lambda label, h: print(f"  {'ok  ' if not h else 'BAD '} {label}: " + ("free" if not h else str(dict(sorted(h.items(), key=lambda t: -t[1][0])[:3]))), flush=True)
    print("TAKING THINGS OFF THE FINISHED ENGINE, straight pulls {(part, hits): (mm3, after mm)}")
    acc = ["accessory", "alternator"]
    say("accessory module + alternator forward, damper still on", slide(acc, [(60, 0, 0)], everything - set(acc)))
    say("front cover forward, damper still on the shaft", slide(["front_cover"], [(30, 0, 0)], everything - {"front_cover"} - set(acc)))
    say("damper forward (press fit: only the ribs overlap)", slide(["damper"], [(40, 0, 0)], everything - {"damper"} - set(acc), tol=5))
    v = overlap(part("damper"), part("main_shaft_front"))
    print(f"       damper x main shaft at rest: {v:.1f} mm3 of crush-rib overlap, engaged {part('damper').bounding_box()[3] - part('damper').bounding_box()[0]:.1f} mm; a crankpin end in its socket: "
          f"{overlap(part('crankpin_1'), part('segment_12')):.1f} mm3 over {C.PIN_END_LEN:.0f} mm")
    say("front cover forward, damper off", slide(["front_cover"], [(40, 0, 0)], everything - {"front_cover", "damper"} - set(acc)))
    off = everything - {"front_cover", "damper", "belt", "stand_plate", "plinth", "pan_panel", "elec_board"} - set(acc)
    say("motor + 20T pulley back 36 and down 90 through the pan floor (floor panel off)", slide(["motor", "pulley_20T"], [(-36, 0, 0), (0, 0, -90)], off - {"motor", "pulley_20T"}))
    br = names("bracket_")
    say("pan + brackets straight down past the collectors (hall sensor)", slide(["pan"] + br, [(0, 0, -100)], off - {"pan", "motor", "pulley_20T", "bellhousing"} - set(br), tol=0.3))
    g = min((round(part("pan").translate((0, 0, -z)).min_gap(part(c), 5.0), 2), z, c) for z in range(0, 60, 4) for c in ("collector_A", "collector_B"))
    print(f"       closest the pan comes to a collector on the way: {g[0]} mm ({g[2]}, after {g[1]} mm)")
    say("floor panel + board straight down 30 with the stand plate on", slide(["pan_panel", "elec_board"], [(0, 0, -30)], everything - {"pan_panel", "elec_board"}))
    drop = 27.0
    say("floor panel + board down 27, then sideways 60 to the left", slide(["pan_panel", "elec_board"], [(0, 0, -drop), (0, -60, 0)], everything - {"pan_panel", "elec_board"}))
    say("floor panel + board down 27, then back 60", slide(["pan_panel", "elec_board"], [(0, 0, -drop), (-60, 0, 0)], everything - {"pan_panel", "elec_board"}))
    say("floor panel + board straight down 60 once the stand plate is off", slide(["pan_panel", "elec_board"], [(0, 0, -60)], everything - {"pan_panel", "elec_board", "stand_plate", "plinth"}))
    heads = ["head_A"]
    a = [n for n in everything if n.startswith(("header_A", "header_plate_A", "boot_A", "collector_A"))]
    gone = {"valve_cover_A", "oil_cap_A", "intake_base", "intake_lid", "throttle"}
    say("head A with its pipes, boots and collector lifted 30 along the bank (rails)", slide(heads + a, [(0, -30 * S, 30 * S)], everything - set(heads + a) - gone, tol=2))
    # plastic over the rail tops (docs/MAINTENANCE.md: oil 'on top of each rail where it enters the head')
    x = C.BANK_A_CYL_X[1]
    top = bank_pt(x, C.RAIL_OFFSET, C.RAIL_TOP, "A")
    loc = to_local(part("head_A"), top, bank_dir((0, 0, 1), "A"))
    zs = [z for z in np.arange(0.05, 60, 0.25) if poly_of(loc.slice(float(z))).buffer(0.01).contains(Point(0, 0))]
    print(f"  oil: solid head above each rail top from {min(zs):.1f} to {max(zs):.1f} mm: no hole to put oil in")


# ------------------------------------------------------------------ screw bodies against everything else
def body(s):
    return from_local(cyl(HEAD_R, 0.02, HEAD_H, 32) + cyl(SHANK_R, -SCREW_L, 0.05, 24), s.p, s.d)


def bodies():
    print("SCREW BODIES (head + shank) against every other part of the finished engine, crank at 0 deg")
    on = all_parts()
    bad = 0
    todo = screws()
    for s in todo:
        h = blockers(body(s), on, skip=(s.head_part, s.insert_part))
        h = {k: v for k, v in h.items() if not (s.group == "crankpin" and k.startswith("main_shaft") and v < 1)}
        if h:
            bad += 1
            print(f"  BAD  {s.name}: {h}")
    print(f"  {len(todo) - bad} of {len(todo)} touch nothing but their own two parts")
    # what turns or slides: the shaft flange screws sweep a ring, the pin-lock heads go down to the crank webs
    for end, sgn in (("front", 1), ("rear", -1)):
        x0 = sgn * C.FLANGE_OUTER_X + C.CRANK_DX
        a, b = sorted((x0, x0 + sgn * HEAD_H))
        ring = from_local(cyl(10.0 + HEAD_R, a, b, 96) - cyl(10.0 - HEAD_R, a - 1, b + 1, 96), (0, 0, 0), (1, 0, 0))
        g = {n: round(ring.min_gap(part(n), 9.0), 2) for n in (f"end_plate_{end}", f"bearing608_{end}", "crankcase", "valley_beam")}
        print(f"  shaft {end} screw heads turning with the crank: nearest part {min(g.items(), key=lambda t: t[1])}")
    import rods_pistons as rp
    pl = C.PISTON_PIN_LOCK
    xs = C.WRIST_PIN["l"] / 2 + pl["float_each"] + C.M3_D / 2
    webs = [n for n in names("segment", "end_web", "crankpin")]
    worst = (99.0, "", 0)
    for phi in range(0, 360, 15):
        turned = {n: part(n).rotate((-phi, 0, 0)) for n in webs}
        for c in range(1, C.N_CYL + 1):
            _, w, rod_ang = rp.slider(c, float(phi))
            a = C.bank_angle(C.cyl_bank(c))
            wy, wz = polar(w, a)
            ax = np.array([0, *polar(1.0, a)])
            _, _, rod0 = rp.slider(c, 0.0)
            py0, pz0 = pin_yz(C.cyl_throw(c))
            py, pz = polar(C.CRANK_R, C.PIN_ANGLE[c] + phi)
            rod = turn_x(part(f"rod_{c}"), py0, pz0, rod0 - rod_ang).translate((0, py - py0, pz - pz0))
            for sg in (-1, 1):
                q = np.array([rp.cyl_x_pos(c) + sg * xs, wy, wz]) + ax * pl["seat_z"]
                hd = from_local(cyl(HEAD_R, 0.0, HEAD_H, 32), q, -ax)
                for n, m in list(turned.items()) + [(f"rod_{c}", rod)]:
                    A, B = hd.bounding_box(), m.bounding_box()
                    if any(A[i] > B[i + 3] + 4 or B[i] > A[i + 3] + 4 for i in range(3)):
                        continue
                    g = hd.min_gap(m, 4.0)
                    if g < worst[0]:
                        worst = (round(g, 2), f"cylinder {c} lock screw head to {n}", phi)
    print(f"  pin-lock screw heads over a full turn (15 deg steps): closest {worst if worst[0] < 99 else 'more than 4 mm from everything'}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "fit"
    globals()[what](*sys.argv[2:])
