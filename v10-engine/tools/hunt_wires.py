"""Bug hunt: the wires, the controller board and the controls (engine #1).

Follows every lead from end to end through the real meshes (skin/assembly + skin/core, written by
tools/pipeline_v8.py) and says what fits (ok) and what does not (BAD). It only measures, it changes nothing.
Written for the bug hunt of 2026-12-28 (D129) and brought up to date after the fixes: it must print 0 BAD lines.

    python3.13 tools/hunt_wires.py             # everything but the flood fill, about a minute
    python3.13 tools/hunt_wires.py ball        # the flood fill: how big a ball gets into the closed pan (half a minute)
    python3.13 tools/hunt_wires.py openings    # one or more sections:
                                               # openings plinth lengths board moving heat service ball

Engine frame: +X = front, +Z = up, mm. The controls plinth is front-right (-Y).
Sizes of bought parts that are not in the repo are in BOUGHT, each with where it comes from.
"""
import math
import os
import re
import sys
import time

import numpy as np
import shapely
import trimesh
from manifold3d import Manifold, Mesh
from scipy import ndimage as ndi
from shapely import affinity
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry import box as rect

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]
import config as C  # noqa: E402

# ---------------------------------------------------------------------------------------------
# bought parts
# ---------------------------------------------------------------------------------------------
PLUG = {"2-pin": (7.4, 5.8), "3-pin": (9.8, 5.8), "4-pin": (12.3, 5.8)}      # JST XHP housings, width x thickness
XH_MATED = 9.8              # plug on its header, height over the board (JST XH data sheet: "mounting height 9.8 mm")
HALL_LEG = 15.3             # DRV5033 in TI's LPG0003A package: legs 15.1 to 15.5 long, 1.27 apart, body 4.0 x 3.15 x 1.52
USB = {"USB-C plug": (12.4, 6.5), "micro-USB plug": (11.0, 8.5)}             # biggest plug bodies the USB specs allow, rounded up
BOUGHT = {
    # START: whole length with contacts 34 to 36 mm in three shop listings of 16 mm ring-LED buttons (JacobsParts 36,
    # Pssopp 36, Ulincos U16F2B 34), 31 mm without the lugs in SparkFun's. Head 18 mm. How far the plug-on socket and
    # the bend of its wires stick out behind the contacts is my estimate: 8 + 5 mm at the very least. MEASURE THE REAL ONE.
    "START": dict(depth=(31.0, 36.0), head=2.0, socket=8.0, bend=5.0, front_d=18.0, back_d=16.0),
    "jack": dict(total=18.0, front_d=15.0, thread=11.5),       # DC-099 type listing "18 x 15 mm (L x max D)"; thread measured, D82
    "rocker": dict(total=25.4, front_d=23.0, body=19.5),       # DaierTek 20 mm round: 2.3 x 2.3 x 2.54 cm; body measured, D82
    "pot": dict(body_d=17.0, lug=12.5, front_d=20.0),          # 16 mm pot; lug reach from the shaft centre is an estimate; 20 mm knob
}
FEET = 4.0                  # rubber feet, 3 to 5 mm (BOM H11)
Z_PLATE = C.STAND["z_top"]
TABLE_Z = Z_PLATE - C.STAND["t"] - FEET
problems = []


def say(ok, text):
    """One result line. ok: True / False / None (just information)."""
    ok = None if ok is None else bool(ok)
    print(("  ok   " if ok else "  BAD  " if ok is False else "       ") + text, flush=True)
    if ok is False:
        problems.append(text)


def head(t):
    print("\n== " + t, flush=True)


# ---------------------------------------------------------------------------------------------
# geometry helpers
# ---------------------------------------------------------------------------------------------
_cache = {}


def part(name):
    if name not in _cache:
        for d in ("assembly", "core"):
            p = os.path.join(ROOT, "skin", d, name + ".stl")
            if os.path.exists(p):
                m = trimesh.load(p)
                _cache[name] = Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
                break
        else:
            raise SystemExit("no mesh for " + name)
    return _cache[name]


def everything():
    out = {}
    for d in ("core", "assembly"):
        for f in sorted(os.listdir(os.path.join(ROOT, "skin", d))):
            if f.endswith(".stl") and f[:-4] not in ("elec_board", "edition_plate"):
                out[f[:-4]] = part(f[:-4])
    return out


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rod(a, b, r):
    """A straight piece of wire (or a screwdriver) from a to b with round ends."""
    s = Manifold.sphere(r, 16)
    return Manifold.batch_hull([s.translate(list(map(float, a))), s.translate(list(map(float, b)))])


def overlap(a, b):
    A, B = a.bounding_box(), b.bounding_box()
    if any(A[i] > B[i + 3] or B[i] > A[i + 3] for i in range(3)):
        return 0.0
    return (a ^ b).volume()


def section(man, axis, v):
    """Cut a part at axis = v. Returns a shapely shape in the other two axes: x -> (y, z), y -> (z, x), z -> (x, y)."""
    if axis == "x":
        man = man.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float))
    elif axis == "y":
        man = man.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    g = Polygon()
    for q in sorted((Polygon(p).buffer(0) for p in man.slice(float(v)).to_polygons() if len(p) > 2), key=lambda q: -q.area):
        g = g.symmetric_difference(q)
    return g


def pieces(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def holes(g, smallest=0.5):
    gs = g.geoms if isinstance(g, MultiPolygon) else [g]
    return sorted((Polygon(r) for q in gs for r in q.interiors if Polygon(r).area > smallest), key=lambda h: -h.area)


def ball(g):
    """Diameter of the biggest circle that goes into a hole."""
    return 2 * shapely.maximum_inscribed_circle(g, tolerance=0.01).length


def room(hole, w, t):
    """Air left on each side when a w x t plug goes through a (convex) hole, turned the best way. Negative = does not go."""
    best = -9.9
    for a in range(0, 180, 3):
        h = affinity.rotate(hole, a, origin=(0, 0))
        lo, hi = -8.0, 60.0
        for _ in range(24):
            m = (lo + hi) / 2
            x, y = w / 2 + m, t / 2 + m
            if x <= 0 or y <= 0:
                lo = m
                continue
            g = h
            for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                g = g.intersection(affinity.translate(h, sx * x, sy * y))
            lo, hi = (m, hi) if g.area > 1e-6 else (lo, m)
        best = max(best, lo)
    return best


def size(h):
    b = h.bounds
    return f"{b[2] - b[0]:.1f} x {b[3] - b[1]:.1f}"


# ---------------------------------------------------------------------------------------------
# the board in the engine: KiCad (kx right 0..90, ky down 0..70), components up on the 4 standoffs
# ---------------------------------------------------------------------------------------------
PANEL_TOP = C.PAN["z_bot"] + C.PAN["panel_t"]
BOARD_TOP = PANEL_TOP + C.PCB["standoff"] + 1.6
CX = -C.END_PLATE_OUTER_X + C.PAN["wall"] + C.PAN["ledge"] + 8.0 + C.PCB["w"] / 2      # as cad/pan_v8._board_centre
JACKS = {"J1 12V IN": (75.25, 63.0, "2-pin"), "J2 MOTOR": (84.5, 24.25, "4-pin"), "J3 HALL": (11.5, 63.0, "3-pin"),
         "J6 KNOB": (24.5, 63.0, "3-pin"), "J7 START": (38.75, 63.0, "4-pin"), "J8 BODY GND": (50.25, 63.0, "2-pin")}   # tools/pcb/make_board.py
USB_K = (2.0, 20.43)        # USB end of the ESP32 board, middle of its two pin rows
WAYS = {"A": "USB end to the REAR", "B": "USB end to the FRONT"}
DRIVER_H = 24.0             # TMC2209 on its sockets with the heatsink, over the board


def kxy(kx, ky, way):
    x, y = kx - 45.0, 35.0 - ky
    return (CX + x, y) if way == "A" else (CX - x, -y)


def board(way):
    """The board and its tall parts as boxes. Heights: female header 8.5 + pin strip 2.5 + module."""
    out = {}

    def b(name, k0, k1, l0, l1, z0, z1):
        a, c = kxy(k0, l0, way), kxy(k1, l1, way)
        out[name] = box(min(a[0], c[0]), max(a[0], c[0]), min(a[1], c[1]), max(a[1], c[1]), BOARD_TOP + z0, BOARD_TOP + z1)
    b("board", 0, 90, 0, 70, -1.6, 0)
    b("ESP32", 3.5, 57.9, 7.75, 33.1, 0, 17)
    b("driver + heatsink", 60.7, 81.1, 4.7, 20.0, 0, DRIVER_H)
    b("C1", 59.5, 69.5, 21.5, 31.5, 0, 13)
    b("C2", 79, 87, 39, 47, 0, 12.5)
    for n, (kx, ky, p) in JACKS.items():
        w, t = PLUG[p] if n != "J2 MOTOR" else PLUG[p][::-1]
        b(n, kx - w / 2, kx + w / 2, ky - t / 2, ky + t / 2, 0, XH_MATED)
    return out


def plug_top(j, way):
    x, y = kxy(JACKS[j][0], JACKS[j][1], way)
    return (x, y, BOARD_TOP + XH_MATED + 2.5)


# ---------------------------------------------------------------------------------------------
def openings():
    head("1. OPENINGS: can the white plugs get from the controls into the pan?")
    panel, pan, plate, pl = part("pan_panel"), part("pan"), part("stand_plate"), part("plinth")
    ph = [h for h in holes(section(panel, "z", C.PAN["z_bot"] + 1.5)) if h.area > 20]
    skin = min(holes(section(pan, "z", C.CASE_FLOOR_Z - 2.0)), key=lambda h: abs(h.centroid.y))
    rear = holes(section(pan, "x", -C.END_PLATE_OUTER_X + 1.75))
    up = [h for h in holes(section(plate, "z", Z_PLATE - 1.0)) if 50 < h.area < 5000]
    back = [h for h in pieces(rect(-115, Z_PLATE, -5, Z_PLATE + 27).difference(section(pl, "x", C.PLINTH["x0"] + 1.5))) if h.area > 50 and ball(h) > 4]
    rows = [("biggest opening in the floor panel (41)", ph[0]), ("rear wall of the pan, inside the closed bellhousing", rear[0]),
            ("slot in the pan skin for the hall sensor", skin)]
    rows += [("hole in the stand plate under the plinth", up[0])] if up else []
    rows += [("opening in the back of the plinth", max(back, key=lambda h: h.area).minimum_rotated_rectangle)] if back else []
    print(f"       {'air on each side of the plug (minus = does not go)':52s} {'size':>12s} " + " ".join(f"{p:>7s}" for p in PLUG))
    for n, h in rows:
        print(f"       {n:52s} {size(h):>12s} " + " ".join(f"{room(h, *PLUG[p]):7.1f}" for p in PLUG))
    say(room(ph[0], *PLUG["4-pin"]) > 0.3, f"floor panel: {len(ph)} openings bigger than a screw hole, the biggest {size(ph[0])} mm; the START, KNOB and 12V plugs need 12.3 x 5.8 mm to get in")
    say(room(skin, *PLUG["3-pin"]) > 0.3, f"hall lead: its 3-pin plug (9.8 x 5.8) must go through the {size(skin)} mm slot in the pan skin")
    ways_out = [h for _, h in rows[3:]]
    say(any(room(h, *PLUG["4-pin"]) > 0.3 for h in ways_out), "plinth: a way out for the 4-pin START plug (12.3 x 5.8): "
        + (", ".join(size(h) for h in ways_out) or "none"))
    print(f"       the other ends of those leads: knob pot {BOUGHT['pot']['body_d']:.0f} mm, jack {BOUGHT['jack']['front_d']:.0f}, "
          f"rocker {BOUGHT['rocker']['front_d']:.0f}, START socket about {BOUGHT['START']['back_d']:.0f}")
    low = holes(section(plate, "z", Z_PLATE - C.STAND["t"] + 0.5), 5)
    cut, chan = low[0], [h for h in low if h.bounds[2] - h.bounds[0] > 100 and h.bounds[3] - h.bounds[1] < 20]
    if chan:
        d = cut.distance(chan[0])
        say(d < 0.5, f"stand plate: the wire channel ({size(chan[0])}, ends at x {chan[0].bounds[0]:.0f}) must reach the cut-out ({size(cut)}): {d:.1f} mm of solid plate between them")
        ties = [h for h in low if 10 < h.area < 14]
        if ties:
            zs = [z for z in np.arange(0.5, C.STAND["t"], 0.25)
                  if any(h.area < 14 and h.distance(ties[0].centroid) < 0.5 for h in holes(section(plate, "z", Z_PLATE - C.STAND["t"] + z), 5))]
            say(max(zs) > C.STAND["t"] - 0.6, f"cable-tie slots: {len(ties)} pockets {size(ties[0])}, {max(zs):.1f} deep in a {C.STAND['t']:.0f} mm plate, "
                f"{ties[0].distance(chan[0]):.1f} mm beside the channel; a tie needs a way round the wires")
    x0, x1 = C.PLINTH["x0"], C.PLINTH["x0"] + C.PLINTH["depth"]
    screws = [h for h in holes(section(plate, "z", Z_PLATE - 1.0)) if h.area < 50 and x0 - 12 < h.centroid.x < x1 and h.centroid.y < 5]
    say(len(screws) >= 2, f"plinth: {len(screws)} screw holes for it in the stand plate, no pegs or magnets in either part")
    for s in (-1, 1):
        w = Polygon([(s * 64.0, -60.1), (s * 79.9, -60.1), (s * 64.0, -76.0)])
        g = max(pieces(w.difference(section(pan, "x", -109.2))), key=lambda q: q.area)
        say(g.area < 5, f"pan (40), rear corner under the rail at x -109, y {s * 68:+d}, z -64: open triangle {size(g)}, {g.area:.0f} mm2, biggest ball {ball(g):.1f} mm")
    side = sum(1 for y in (-62.2, 62.2) for h in holes(section(pan, "y", y), 1.0) if h.area < 400 and abs(h.area - math.pi * 4) > 2)
    say(None, f"pan side walls: {side} vents or wire holes (only the bracket inserts)")


# ---------------------------------------------------------------------------------------------
def _fill(polys, X, Y, out):
    nx, ny, h = len(X), len(Y), X[1] - X[0]
    tog = np.zeros((nx + 1, ny), np.int32)
    for q in polys:
        q = np.asarray(q)
        for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
            if y0 == y1:
                continue
            j0, j1 = (max(0, min(ny, int(math.ceil((v - Y[0]) / h)))) for v in sorted((y0, y1)))
            if j1 > j0:
                js = np.arange(j0, j1)
                i = np.clip(np.ceil((x0 + (Y[js] - y0) * (x1 - x0) / (y1 - y0) - X[0]) / h).astype(int), 0, nx)
                np.add.at(tog, (i, js), 1)
    out |= (np.cumsum(tog, 0)[:nx] & 1).astype(bool)


def clearance_field(parts, dom, h, table=None):
    ax = [np.arange(dom[2 * i] + h / 2, dom[2 * i + 1], h) for i in range(3)]
    S = np.zeros([len(a) for a in ax], bool)
    for m in parts:
        bb = m.bounding_box()
        for k, z in enumerate(ax[2]):
            if bb[2] <= z <= bb[5]:
                _fill(m.slice(float(z)).to_polygons(), ax[0], ax[1], S[:, :, k])
    if table is not None:
        S[:, :, ax[2] < table] = True
    return ax, ndi.distance_transform_edt(~S).astype(np.float32) * h


def ball_test():
    head("1b. FLOOD FILL: the biggest ball that can travel from the plinth into the closed pan (0.5 mm grid)")
    names = ["pan", "pan_panel", "stand_plate", "plinth", "bracket_L+70", "bracket_R+70", "bracket_L-70", "bracket_R-70",
             "bellhousing", "front_cover", "crankcase", "motor", "pulley_20T", "end_plate_front", "end_plate_rear"]
    solid = [part(n) for n in names]
    corner = [box(-110.5, -109.0, -81.0, -64.0, -77.5, -59.5)]
    for label, extra in (("as designed", []), ("with the open rear corner of the pan closed", corner)):
        ax, D = clearance_field(solid + extra, (-122, 152, -90, 62, Z_PLATE - C.STAND["t"] - 6, -28), 0.5, TABLE_Z)     # the +Y corner is the mirror image

        def at(p):
            return tuple(int(round((p[i] - ax[i][0]) / 0.5)) for i in range(3))
        a, b = at((140, -60, Z_PLATE + 14)), at((30, 0, -60))
        sizes = [x / 2 for x in range(2, 15)]                    # 1.0 .. 7.0 mm
        lo, hi = 0, len(sizes) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lab, _ = ndi.label(D >= sizes[m] / 2)
            lo, hi = (m, hi) if lab[a] and lab[a] == lab[b] else (lo, m)
        say(sizes[lo] >= 5.8 if not extra else None, f"{label}: a {sizes[lo]:.1f} mm ball gets in, a {sizes[hi]:.1f} mm one does not (+-0.5); every white plug is 5.8 mm thick")


# ---------------------------------------------------------------------------------------------
def plinth():
    head("2. ROOM in the plinth")
    pl = part("plinth")
    zc = Z_PLATE + C.PLINTH["controls_z"]
    x_front = C.PLINTH["x0"] + C.PLINTH["depth"]
    air = rect(100, -112, x_front + 1, -8).difference(section(pl, "z", Z_PLATE + 4.0))      # free space at the height of the lower half of the controls
    y = dict(C.PLINTH["controls"])

    def free_back(yc, r):
        """From the front of the front wall back to the first plastic, over the width of a part of radius r."""
        x = [q.bounds[0] for q in pieces(air.intersection(rect(100, yc - r, x_front - C.PLINTH["face_t"] - 0.01, yc + r))) if q.bounds[2] > x_front - 5]
        return x_front - min(x) if x else 0.0
    lo, hi = Z_PLATE + 25.5, Z_PLATE + C.PLINTH["h"] - 0.1                                   # above the control holes
    for _ in range(12):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if section(pl, "z", m).contains(shapely.Point((C.PLINTH["x0"] + x_front) / 2, -60)) else (m, hi)
    front = {min(C.PLINTH["controls"], key=lambda c: abs(c[1] - h.centroid.x))[0]: h for h in holes(section(pl, "x", x_front - 1.0), 20)}
    have = free_back(y["start"], 8)
    print(f"       front wall {C.PLINTH['face_t']:.1f} thick, {have:.1f} from its front face back to the first plastic, {lo - Z_PLATE:.1f} high inside; "
          f"control centres {C.PLINTH['controls_z']:.0f} over the stand plate, {lo - zc:.1f} under the roof")
    s = BOUGHT["START"]
    a, b = (d - s["head"] for d in s["depth"])
    more = s["socket"] + s["bend"]
    say(have >= b + more, f"START button: {a:.0f} to {b:.0f} mm behind the front face, at least {a + more:.0f} to {b + more:.0f} with its red socket and the wire bend; {min(have, 99):.0f} available")
    for n, k in (("jack", "dc_jack"), ("rocker", "power")):
        t = BOUGHT[n]["total"]
        say(free_back(y[k], 7) - t > 6, f"{n}: {t:.1f} mm over everything, so at least {min(free_back(y[k], 7), 99) - t:.1f} left for soldered wires"
            + (" (push-on terminals need about 14 more: solder, or flag terminals)" if n == "rocker" else ""))
    fits = {"dc_jack": BOUGHT["jack"]["thread"], "power": BOUGHT["rocker"]["body"], "speed": 6.8, "start": 16.0}
    say(all(ball(front[n]) > d + 0.2 for n, d in fits.items()), "holes against the parts: " + ", ".join(f"{n} {ball(front[n]):.1f} for {d}" for n, d in fits.items()))
    fr = {"dc_jack": BOUGHT["jack"]["front_d"], "power": BOUGHT["rocker"]["front_d"], "speed": BOUGHT["pot"]["front_d"], "start": BOUGHT["START"]["front_d"]}
    names = [n for n, _ in C.PLINTH["controls"]]
    gaps = {f"{p} to {q}": y[q] - y[p] - fr[p] / 2 - fr[q] / 2 for p, q in zip(names, names[1:])}
    say(min(gaps.values()) > 1, "in front, edge to edge: " + ", ".join(f"{k} {v:.1f}" for k, v in gaps.items())
        + f"; pot lugs pointing down end {C.PLINTH['controls_z'] - BOUGHT['pot']['lug']:.1f} over the stand plate")
    top = Z_PLATE + C.PLINTH["h"]                                                             # the names are cut into the top face
    void = rect(x_front - 16, -115, x_front - 2, -5).difference(section(pl, "z", top - 0.25))
    for n, yc in C.PLINTH["controls"]:
        q = np.array([g.bounds for g in pieces(void) if abs(g.centroid.y - yc) < 12 and 0.2 < g.area < 60] or [(0, 0, 0, 0)])
        w, h = q[:, 3].max() - q[:, 1].min(), q[:, 2].max() - q[:, 0].min()
        say(w > 12 and 2.5 < h < 8, f"name over {n}: {w:.1f} wide x {h:.1f} high" + ("" if w > 12 else " (not a word: the letters are cut edge-on)"))


# ---------------------------------------------------------------------------------------------
SLIDE = 140.0               # floor panel pulled this far out at the back: the whole board is then clear of the bellhousing
SLOT = (19.0, -25.0)        # middle of the wire hole in the floor panel (tools/skin/parts/pan.py WIRE_HOLE)


def documented():
    """Lead lengths from the docs, mm."""
    t = open(os.path.join(ROOT, "docs", "jobs", "JOB_3_HARNESSES.md")).read()
    d = {k.lower(): int(v) for k, v in re.findall(r"\|\s*\*\*(Power|Motor|Hall|Knob|START)\*\*\s*\|\s*\d\s*\|\s*\**(\d+) mm", t)}
    return d


def _route(pts, solids, r=1.3):
    L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    hit = sorted({n for a, b in zip(pts, pts[1:]) for n, m in solids.items() if overlap(rod(a, b, r), m) > 0.05})
    return L, hit


def lengths():
    head("3. LENGTH of every lead along a route that is clear of all parts, pulled tight, in place")
    doc = documented()
    solids = {n: part(n) for n in ("pan", "stand_plate", "plinth", "bracket_R+70", "bracket_R-70", "bellhousing", "front_cover", "motor")}
    solids["pan_panel"] = part("pan_panel")
    solids["table"] = box(-160, 170, -130, 130, TABLE_Z - 5, TABLE_Z)
    dz = Z_PLATE + 132.0                                    # the points below were noted with the plate top at -132
    end = {"power, from the jack": ((136.0, -100.0, -112.0 + dz), "J1 12V IN", "power"), "power, from the rocker": ((134.0, -80.0, -117.0 + dz), "J1 12V IN", "power"),
           "knob": ((146.0, -48.0, -127.0 + dz), "J6 KNOB", "knob"), "START, from its socket": ((127.0, -22.0, -117.0 + dz), "J7 START", "start")}
    print(f"       up through the hole in the floor panel at x {SLOT[0]:.0f}, y {SLOT[1]:.0f}. Board way A = {WAYS['A']}, B = {WAYS['B']}")
    up = {"A": [(SLOT[0], SLOT[1], -104), (SLOT[0], SLOT[1], -90)], "B": [(SLOT[0], SLOT[1], -104), (SLOT[0] - 2, SLOT[1] + 6, -68)]}
    longest = 0.0
    for n, (p, j, key) in end.items():
        row = []
        for way in "AB":
            top = plug_top(j, way)
            over = [(-2.0, -33.0, -71.0), (top[0], top[1], -71.0)] if way == "A" else [(top[0], top[1], -66.0)]     # up and over the other parts
            straight = [(118.0, max(-98.0, min(-18.0, p[1] * 0.75 - 9)), -127.0 + dz)]
            if "jack" in n:                                 # round the screw pillar behind the jack
                straight.insert(0, (136.0, -85.0, -115.0 + dz))
            L, hit = _route([p] + straight + up[way] + over + [top], dict(solids, **board(way)))
            row.append((L, hit))
            longest = max(longest, L if way == "A" else 0)
        say(doc.get(key, 0) >= row[0][0] + SLIDE and not row[0][1], f"{n:24s} to {j}: {row[0][0]:.0f} (A) / {row[1][0]:.0f} (B), + {SLIDE:.0f} to slide the panel out; docs {doc.get(key)}"
            + (f" (touches {row[0][1]})" if row[0][1] else ""))
    say(None, f"longest control lead with the floor panel slid out at the back: {longest + SLIDE:.0f}")
    leg_end = (C.HALL_X + C.HALL_LEAD_SLOT["dx"], 0.0, C.CASE_FLOOR_Z - (HALL_LEG - 1.5 - 0.9))
    for n, p, j, key in (("hall, from the leg ends", leg_end, "J3 HALL", "hall"), ("motor, cable at the side", (80.0, -23.5, -63.7), "J2 MOTOR", "motor")):
        row = []
        for way in "AB":
            a, top = (p[0], p[1], p[2] - 1.0), plug_top(j, way)
            via = [(-20.0, -10.0, -60.0), (top[0], top[1], -60.0)] if (key == "motor" and way == "B") else []
            L, hit = _route([a] + via + [top], dict({k: solids[k] for k in ("pan", "pan_panel")}, **board(way)))
            jx, jy, jz = top                                # floor panel turned over like a book, beside the pan on the plug side: over the rim to the plug
            s = -1 if way == "A" else 1
            rim, far = ((p[0] + jx) / 2, s * 56.0, C.PAN["z_bot"] - 2), (jx, s * (66.0 + 55.5 - s * jy), C.PAN["z_bot"] - 13)
            row.append((L, hit, math.dist(a, rim) + math.dist(rim, far), math.dist(a, (jx - SLIDE, jy, jz - 43))))
        say(doc.get(key, 0) >= row[0][3] + 20 and not row[0][1], f"{n:24s} to {j}: in place {row[0][0]:.0f} (A) / {row[1][0]:.0f} (B), floor panel opened like a book beside the pan "
            f"{row[0][2]:.0f} / {row[1][2]:.0f}, slid out at the back {row[0][3]:.0f} / {row[1][3]:.0f}; docs {doc.get(key)}")


# ---------------------------------------------------------------------------------------------
def board_check():
    head("4. THE BOARD on its 4 standoffs")
    xy = np.array([[h.centroid.x, h.centroid.y] for h in holes(section(part("pan_panel"), "z", PANEL_TOP + 5)) if ball(h) < 5])
    span = np.ptp(xy, 0)
    say(None, f"standoffs {span[0]:.0f} x {span[1]:.0f} around x {xy[:, 0].mean():.1f}, y {xy[:, 1].mean():.1f}: the board fits both ways round")
    say(C.PCB["standoff"] > 5, f"{C.PCB['standoff']:.0f} mm of air under the board for the solder joints, {C.CASE_FLOOR_Z - C.PAN['skin'] - BOARD_TOP:.0f} mm over it to the pan skin (tallest part {DRIVER_H:.0f})")
    pan, motor = part("pan"), part("motor")
    for way in "AB":
        g = {n: min(pan.min_gap(m, 60), motor.min_gap(m, 60)) for n, m in board(way).items()}
        n = min(g, key=g.get)
        x, y = kxy(*USB_K, way)
        z, s = BOARD_TOP + 8.5 + 2.5 + 1.6 + 1.7, -1 if way == "A" else 1
        free = next((d for d in range(1, 120) if overlap(box(min(x, x + s * d), max(x, x + s * d), y - 6.2, y + 6.2, z - 4, z + 4), pan + motor) > 1), 120) - 1
        say(g[n] > 3, f"way {way} ({WAYS[way]}): closest {g[n]:.1f} mm ({n} to the pan); {free} mm free in front of the USB socket (a straight plug needs 25 to 35); "
            f"MOTOR plug at x {plug_top('J2 MOTOR', way)[0]:.0f}, control plugs at y {plug_top('J7 START', way)[1]:+.0f}")
    b = section(motor, "x", 90).bounds
    say(None, f"motor: {C.CASE_FLOOR_Z - C.PAN['skin'] - b[3]:.1f} mm to the pan skin above, {b[1] - PANEL_TOP:.1f} to the floor panel, "
        f"{C.PAN['w_sump'] / 2 - C.PAN['wall'] - b[2]:.0f} at each side: turn it so the cable comes out at a side")


# ---------------------------------------------------------------------------------------------
def moving():
    head("5. MOVING PARTS and the leads")
    movers = ["belt", "pulley_20T", "pulley_60T", "damper", "main_shaft_front", "main_shaft_rear", "end_web_front", "end_web_rear"]
    wires = {"control leads, plinth to the floor panel": [(127, -22, Z_PLATE + 15), (118, -26, Z_PLATE + 5), (14, -38, -104)],
             "motor lead (cable at the side)": [(80, -23.5, -63.7), plug_top("J2 MOTOR", "A")],
             "hall lead": [(C.HALL_X + 3.3, 0, -45), plug_top("J3 HALL", "A")]}
    for n, pts in wires.items():
        d, m = min(((part(m).min_gap(rod(a, b, 1.3), 80), m) for a, b in zip(pts, pts[1:]) for m in movers), key=lambda t: t[0])
        say(d > 10, f"{n}: nearest moving part {m} at {d:.0f} mm, with the pan or a cover in between")
    wall, face = section(part("pan"), "x", C.MOTOR_FACE_X + 0.15), section(part("motor"), "x", C.MOTOR_FACE_X - 0.2)
    left = [ball(q) for h in holes(wall) for q in pieces(h.difference(face)) if q.area > 0.5]
    say(max(left) < 5.8, f"front wall with the motor in: {len(left)} gaps beside the motor, biggest ball {max(left):.1f} mm; the belt runs {C.BELT_X - 3 - C.END_PLATE_OUTER_X:.1f} mm in front of the wall")


# ---------------------------------------------------------------------------------------------
def heat():
    head("6. HEAT (hand estimate: natural convection + radiation, 9 W/m2K inside and outside; +-40 %)")
    k_wall, A_pan = 0.13, 0.075                     # PLA W/mK; m2: 2 long sides 0.036, floor 0.024, half of the 2 covered ends + floor ring 0.015
    G_pan = A_pan / (1 / 9 + 0.0035 / k_wall + 1 / 9)
    G_mot = 10 * (4 * 0.0423 * 0.040 + 0.0423 ** 2) + 0.008      # the motor's own sides and back, plus a little through the front wall
    vents = [h for h in holes(section(part("pan_panel"), "z", C.PAN["z_bot"] + 1.5)) if h.area > 20 and h.bounds[2] < 103.3]
    say(None, f"air path: {len(vents)} openings, {sum(h.area for h in vents) / 100:.1f} cm2, all in the floor and none up high: treat the pan as a closed box")
    say(None, f"pan to room {G_pan:.2f} W/K, motor to pan air {G_mot:.3f} W/K; coils 2.3 ohm (measured 2.6 with the meter leads, COUPON_RESULTS 2026-11-24)")
    rest = 0.35 + 0.05 + 0.07                       # ESP32 with WiFi off, regulator, D1
    for ma in (400, 500, 600, 900):
        i = ma / 1000.0
        mot, drv = 2 * i * i * 2.3 + 0.4, 2 * i * i * 0.34 + 0.1      # copper + iron at 360 rpm (iron: estimate); driver
        air = (mot + drv + rest) / G_pan
        case = air + mot / G_mot
        say(25 + case < 50 if ma == 400 else None, f"{ma} mA: {mot + drv + rest:.1f} W in all (motor {mot:.1f}) -> pan air +{air:.0f} C, motor case +{case:.0f} C: {25 + case:.0f} C in a 25 C room, "
            f"{32 + case:.0f} C in a 32 C room" + ("" if 25 + case < 50 else "  (too warm for a PLA pan, it softens near 55)"))


# ---------------------------------------------------------------------------------------------
def service():
    head("7. SERVICE: getting to the board with everything on")
    P = everything()
    cut = holes(section(P["stand_plate"], "z", Z_PLATE - 1), 5000)[0].bounds
    scr = [h.centroid for h in holes(section(P["pan_panel"], "z", C.PAN["z_bot"] + 0.5)) if 8 < h.area < 11]
    hid = [c for c in scr if not (cut[0] < c.x < cut[2] and cut[1] < c.y < cut[3])]
    gap = C.PAN["z_bot"] - Z_PLATE
    say(None, f"floor panel screws at x {sorted({round(c.x) for c in scr})}, y {sorted({round(c.y, 1) for c in scr})}; stand cut-out x {cut[0]:.0f}..{cut[2]:.0f}, y {cut[1]:.0f}..{cut[3]:.0f}: "
        f"{len(hid)} of {len(scr)} are over solid plate, {gap - 3:.0f} mm free under a screw head (a 2.5 mm L-key's short arm is 18)")
    tray = dict(board("A"), panel=P["pan_panel"])
    fixed = {n: m for n, m in P.items() if n != "pan_panel"}
    base = {(a, b): overlap(m, fixed[b]) for a, m in tray.items() for b in fixed}

    def hits(v):
        return sorted({b for a, m in tray.items() for b in fixed if overlap(m.translate(list(map(float, v))), fixed[b]) - base[(a, b)] > 1})

    def slide(d, z):
        return next((s for s in range(4, 260, 4) if hits((d[0] * s, d[1] * s, z))), None)
    drop = next(s for s in range(1, 100) if hits((0, 0, -s))) - 1
    tall = C.PAN["panel_t"] + C.PCB["standoff"] + 1.6 + DRIVER_H
    stop = {n: slide(d, -(drop - 0.1)) for d, n in (((-1, 0), "rear"), ((1, 0), "front"), ((0, -1), "right"), ((0, 1), "left"))}
    say(any(v is None for v in stop.values()), f"floor panel with the board ({tall:.0f} mm tall) with the stand on: drops {drop} mm onto the stand plate, then stops after "
        + ", ".join(f"{v} mm to the {n}" if v else f"nothing to the {n} (comes out)" for n, v in stop.items()))
    bad = sum(any(overlap(rod((xb + dx, sy * 78.0, C.STAND["bracket_tab_z"]), (xb + dx, sy * 180.0, C.STAND["bracket_tab_z"]), 6.0), m) > 1 for m in P.values())
              for xb in C.STAND["bracket_x"] for sy in (-1, 1) for dx in (-8, 8))
    say(bad == 0, f"8 bracket screws in the pan's sides: a 12 mm thick straight driver reaches {8 - bad} of 8 from the side with headers and collectors on")
    st = [n for n in P if n.startswith(("stand", "plinth", "bracket"))]
    rest = {n: m for n, m in P.items() if n not in st}
    b0 = {(a, b): overlap(P[a], m) for a in st for b, m in rest.items()}
    blk = {b for s in range(2, 80, 6) for a in st for b, m in rest.items() if overlap(P[a].translate([0, 0, -float(s)]), m) - b0[(a, b)] > 1}
    say(not blk, "engine lifted straight up off the stand: " + ("free" if not blk else str(blk)))
    tops = sorted(((m.bounding_box()[5], n) for n, m in P.items()), reverse=True)[:4]
    say(None, "highest parts (what it would stand on upside down): " + ", ".join(f"{n} z {z:.0f}" for z, n in tops))


SECTIONS = dict(openings=openings, ball=ball_test, plinth=plinth, lengths=lengths, board=board_check, moving=moving, heat=heat, service=service)

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a in SECTIONS] or [w for w in SECTIONS if w != "ball"]
    t0 = time.time()
    for w in want:
        SECTIONS[w]()
    print(f"\n{len(problems)} BAD lines ({time.time() - t0:.0f} s)")
