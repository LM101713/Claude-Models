"""Bug hunt: prints that fail, and parts that rub, bind, wobble or come loose. Reads only, changes nothing.

    python3.13 tools/hunt_fits.py prints                 # parts engine #1 still has to print: mid-air starts, ledges, ceilings, thin walls, bed grip
    python3.13 tools/hunt_fits.py prints inside          # the same for the printed parts (they get printed 50 more times) + the closed bank
    python3.13 tools/hunt_fits.py prints 31_valve_cover  # only these parts
    python3.13 tools/hunt_fits.py strands 31_valve_cover 23.2   # PrusaSlicer: strands laid over air in one layer
    python3.13 tools/hunt_fits.py plugs                  # is every plug really in its socket? do the magnets line up?
    python3.13 tools/hunt_fits.py stack                  # crank length, end float, rods against rails, bellhousing gap
    python3.13 tools/hunt_fits.py piston                 # how far can a piston twist, can it touch the bore?
    python3.13 tools/hunt_fits.py front                  # damper, static belt, front cover: gaps and magnet pull
    python3.13 tools/hunt_fits.py stand                  # weight, centre of gravity, tipping, bracket stress, what holds the plinth
    python3.13 tools/hunt_fits.py pan                    # holes and paper-thin skins in the oil pan's corners
    python3.13 tools/hunt_fits.py plates                 # do the plate files hold the parts as they are now?

Engine-frame meshes come from skin/core and skin/assembly, print-orientation STLs from tools/part_sources.py.
Numbers marked ASSUMED are not measured on a real part. Every command runs in under 90 s on 2 processes.

Written for the bug hunt of 2026-12-28 (D129). It prints what it measures on today's meshes; the comments and some
headings still describe the parts as they were before the fixes.
"""
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "cad")]

import numpy as np  # noqa: E402
import shapely  # noqa: E402
import shapely.affinity  # noqa: E402
import trimesh  # noqa: E402
from manifold3d import Manifold, Mesh  # noqa: E402
from shapely.geometry import LineString, Point, Polygon, box as sbox  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import config as C  # noqa: E402

LINE = 0.42                 # extrusion width of a 0.4 mm nozzle
CLOSED = os.path.join(ROOT, "stl", "production50", "03_cylinder_bank_CLOSED.stl")
OUTSIDE = """41_pan_floor_panel 31_valve_cover 31B_oil_cap 32_plug_boot 33_header_primary_A 34_header_plate_A 34B_header_plate_B
35_collector_A 35B_collector_B 36_intake_lid 36B_intake_base 36C_throttle_body 42_bellhousing 43_front_cover 44_damper
45_accessory_module 45B_alternator_body 46_stand_plate 47_bracket 47B_bracket_mirror 48_controls_plinth P2F_proto_main_shaft_front
P2P_proto_shaft_plug P4_proto_pulley_spacer""".split()
INSIDE = """01_crankcase 02_valley_beam 03_CLOSED 04_end_plate 05_crank_end_web 06_crank_segment_90
07_crank_segment_180 08_crank_segment_270 09_conrod 10_piston 30_cylinder_head_A 30B_cylinder_head_B 40_oil_pan""".split()
DOC_SUPPORT = ("36_", "36B", "36C", "45_")      # docs/ENGINE1_WHATS_LEFT.md: supports on these, "off" on everything else


# ------------------------------------------------------------------ mesh and slice helpers
def mani(m):
    return Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def asm(n):
    return trimesh.load(os.path.join(ROOT, "skin", "assembly", n + ".stl"), force="mesh")


def core(n):
    return trimesh.load(os.path.join(ROOT, "skin", "core", n + ".stl"), force="mesh")


def polys(g):
    return [g] if g.geom_type == "Polygon" and not g.is_empty else [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]


def cut(M, z):
    """Cross-section of a manifold at height z as a shapely shape."""
    out = []
    for c in M.slice(z).decompose():
        ps = [np.asarray(p) for p in c.to_polygons() if len(p) >= 3]
        if not ps:
            continue
        a = [np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) for p in ps]
        i = int(np.argmax(a))
        g = Polygon(ps[i], [p for k, p in enumerate(ps) if k != i])
        out.append(g if g.is_valid else g.buffer(0))
    return unary_union(out) if out else Polygon()


def load_print(name):
    import part_sources
    import printcheck
    path = CLOSED if name == "03_CLOSED" else part_sources.resolve(name)
    m = trimesh.load(path, force="mesh")
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m, printcheck.settings_for("03_" if name == "03_CLOSED" else name), path


def in_frame(m, x_axis, y_axis):
    """Mesh turned so that a cut at height z is a cut across the third axis (x_axis cross y_axis)."""
    x, y = np.array(x_axis, float), np.array(y_axis, float)
    T = np.eye(4)
    T[0, :3], T[1, :3], T[2, :3] = x, y, np.cross(x, y)
    q = m.copy()
    q.apply_transform(T)
    return q


# ------------------------------------------------------------------ 1. prints
def print_check(name):
    m, st, path = load_print(name)
    h, brim = st[1], st[6]
    M, H = mani(m), m.bounds[1][2]
    zs, z = [0.1], 0.2 + h / 2
    while z < H:
        zs.append(z)
        z += h
    S = [cut(M, z) for z in zs]
    isl, loops, ledges, roofs, thin = [], [], [], [], []
    for i in range(1, len(S)):
        cur, prev, z = S[i], S[i - 1], round(zs[i] - h / 2, 1)
        if cur.is_empty:
            continue
        shapely.prepare(prev)
        for g in polys(cur):
            if g.area > 1.0 and g.intersection(prev).area < 0.02 * g.area:
                isl.append((z, round(g.area, 1)))
            for k, r in enumerate([g.exterior, *g.interiors]):
                if r.length < 5:
                    continue
                n = max(12, int(r.length / 0.5))
                P = shapely.line_interpolate_point(LineString(r.coords), np.linspace(0, r.length, n, endpoint=False))
                d = shapely.distance(prev, P)
                f = d > LINE
                if f.all():
                    if d.max() > 1.2:
                        loops.append((z, "hole" if k else "outline", round(r.length), round(float(d.max()), 1)))
                elif f.any():
                    s = int(np.nonzero(~f)[0][0])
                    f2, d2 = np.roll(f, -s), np.roll(d, -s)
                    j = 0
                    while j < n:
                        if not f2[j]:
                            j += 1
                            continue
                        a = j
                        while j < n and f2[j]:
                            j += 1
                        L, reach = (j - a) * r.length / n, float(d2[a:j].max())
                        if reach > 1.9 and L > 8:
                            ledges.append((z, round(L), round(reach, 1)))
        for g in polys(cur.difference(prev.buffer(LINE, quad_segs=2))):
            if g.area < 40:
                continue
            c = shapely.maximum_inscribed_circle(g).length
            if c > 5:
                roofs.append((z, round(g.area), round(2 * c)))
    for i in range(1, len(S), 2):                               # every second layer is enough for a wall
        cur = S[i]
        op = cur.buffer(-0.195, join_style="mitre").buffer(0.205, join_style="mitre")
        for g in polys(cur.difference(op)):
            if g.area > 1.5 and g.length > 16:
                thin.append((round(zs[i], 1), round(2 * g.area / g.length, 2), round(g.length / 2)))
    foot = S[0]
    c = foot.centroid
    x0, y0, x1, y1 = foot.bounds
    s = max(0.2, (x1 - x0) / 150)
    X, Y = np.meshgrid(np.arange(x0 + s / 2, x1, s), np.arange(y0 + s / 2, y1, s))
    k = shapely.contains_xy(foot, X.ravel(), Y.ravel())
    q = np.c_[X.ravel()[k] - c.x, Y.ravel()[k] - c.y]
    e = np.vstack([np.asarray(g.exterior.coords) for g in polys(foot)]) - [c.x, c.y]
    peel = min(((q @ u) ** 2).sum() * s * s / np.abs(e @ u).max() for u in (np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, math.pi, 19)))
    com = Point(*m.center_mass[:2])
    inside = foot.convex_hull.exterior.distance(com) * (1 if foot.convex_hull.contains(com) else -1)
    return dict(name=name, path=os.path.relpath(path, ROOT), h=h, H=H, area=foot.area, peel=0.3 * peel / H, inside=inside, brim=brim,
                isl=isl, loops=loops, ledges=ledges, roofs=roofs, thin=thin)


def prints(names):
    print("bed = first-layer area; peel = sideways force at the top that lifts it off the bed (0.3 MPa grip, no brim; ASSUMED)")
    n = 0
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(print_check, INSIDE if names == ["inside"] else names or OUTSIDE):
            sup = r["name"].startswith(DOC_SUPPORT)
            bad = []
            if [t for t in r["isl"] if t[1] > 20]:
                bad.append(f"starts in mid-air: {[t for t in r['isl'] if t[1] > 20][:3]} (z, mm2)")
            if r["loops"]:
                bad.append(f"closed loops with nothing under them: {r['loops'][:5]} (z, kind, length, reach)")
            big = sorted(r["ledges"], key=lambda t: -t[1] * t[2])
            if big:
                bad.append(f"edges over air: {len(big)}, worst {big[:4]} (z, length, reach)")
            wide = sorted(r["roofs"], key=lambda t: -t[2])
            if wide:
                bad.append(f"ceilings: {wide[:3]} (z, mm2, width)")
            if r["thin"]:
                bad.append(f"walls under 0.4 mm: {len(r['thin'])}, e.g. {max(r['thin'], key=lambda t: t[2])} (z, width, length)")
            if r["inside"] < 0:
                bad.append(f"centre of mass {-r['inside']:.1f} mm OUTSIDE its footprint: only the bed's grip holds it up")
            n += bool(bad) and not sup
            print(f"{'look ' if bad and not sup else 'ok   '}{r['name']:28s} H {r['H']:5.1f}  bed {r['area']:6.0f} mm2  peel {r['peel']:6.1f} N  brim {r['brim']}"
                  f"  docs: supports {'ON' if sup else 'off'}" + "".join("\n        " + b for b in bad), flush=True)
    print(n, "parts without supports have something to look at")


def strands(name, layer_top):
    """Slice with the production settings; list the strands of one layer that run over air."""
    import part_sources
    import printcheck
    path = CLOSED if name == "03_CLOSED" else part_sources.resolve(name)
    _, h, per, fill, top, bot, brim = printcheck.settings_for("03_" if name == "03_CLOSED" else name)
    zt = float(layer_top)
    with tempfile.TemporaryDirectory() as td:
        g = os.path.join(td, "o.gcode")
        subprocess.run(["prusa-slicer", "--export-gcode", "--load", printcheck.PROFILE, "--layer-height", str(h), "--first-layer-height", "0.2",
                        "--perimeters", str(per), "--fill-density", f"{fill}%", "--fill-pattern", "gyroid", "--top-solid-layers", str(top),
                        "--bottom-solid-layers", str(bot), "--center", "160,160", "--output", g, path], capture_output=True, timeout=300)
        paths, typ, z, x, y, c = [], "", 0, 0, 0, None
        for line in open(g, errors="ignore"):
            if line.startswith(";TYPE:"):
                typ = line[6:].strip()
            elif line.startswith(";Z:"):
                z, c = float(line[3:]), None
            elif line.startswith("G1"):
                f = {k: float(v) for k, v in re.findall(r"([XYE])([-\d.]+)", line)}
                nx, ny = f.get("X", x), f.get("Y", y)
                if abs(z - zt) < 0.005 and f.get("E", 0) > 0 and ("X" in f or "Y" in f):
                    if c is None:
                        c = (typ, [(x, y)])
                        paths.append(c)
                    c[1].append((nx, ny))
                elif "X" in f or "Y" in f:
                    c = None
                x, y = nx, ny
    m, _, _ = load_print(name)
    b = m.bounds.mean(axis=0)
    prev = shapely.affinity.translate(cut(mani(m), zt - 1.5 * h - 0.01), 160 - b[0], 160 - b[1])
    pin = prev.buffer(0.1)
    out = []
    for typ, pts in paths:
        ls = LineString(pts)
        d = ls.difference(pin)
        for s in [q for q in ([d] if d.geom_type == "LineString" else getattr(d, "geoms", [])) if q.length > 1.5]:
            ends = sum(Point(s.coords[k]).distance(pin) < 0.02 for k in (0, -1))
            out.append((ends, round(s.length, 1), typ))
    print(f"{name}, layer that ends at z {zt}: {len(out)} strands over air, {sum(t[1] for t in out):.0f} mm in all")
    for k, t in ((2, "held at both ends"), (1, "held at one end"), (0, "held nowhere (closed loops)")):
        q = sorted((t2[1:] for t2 in out if t2[0] == k), reverse=True)
        if q:
            print(f"   {t}: {len(q)}, longest {q[:4]}")


# ------------------------------------------------------------------ 2. plugs and magnets
def bank_pt(b, x, y, z):
    t = math.radians(-C.BANK_A_ANGLE)
    Y, Z = y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)
    return np.array([x, Y, Z]) if b == "A" else np.array([x + C.BANK_OFFSET, -Y, Z])


def pockets(m, point, normal, depth):
    """Centres of the 6.4 mm round pockets in a cut parallel to a face."""
    R = trimesh.geometry.align_vectors(np.asarray(normal, float) / np.linalg.norm(normal), [0, 0, 1])
    q = m.copy()
    q.apply_transform(R)
    z = (R[:3, :3] @ np.asarray(point, float))[2] + depth
    out = []
    for g in polys(cut(mani(q), z)):
        for r in g.interiors:
            b = r.bounds
            if abs(b[2] - b[0] - 6.4) < 0.35 and abs(b[3] - b[1] - 6.4) < 0.35:
                out.append(np.linalg.inv(R[:3, :3]) @ np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, z]))
    return np.array(out)


def plugs():
    res = []

    def t(label, plug, sock, p):
        res.append((label, bool(plug.contains([p])[0]), not sock.contains([p])[0]))
    D, YO = C.DECK_DIST, C.BLOCK_Y_OUT
    for b in "AB":
        head, col, cap, cov = asm(f"head_{b}"), asm(f"collector_{b}"), asm(f"oil_cap_{b}"), asm(f"valve_cover_{b}")
        base = asm("intake_base")
        for i, x in enumerate(C.BANK_A_CYL_X):
            pipe = asm(f"header_{b}{i + 1}")
            t(f"header pipe {b}{i + 1} in the head", pipe, head, bank_pt(b, x, YO + 7, D + C.EXH_PORT_Z))
            e = pipe.vertices[pipe.vertices[:, 2] < pipe.vertices[:, 2].min() + 0.8].mean(axis=0)
            t(f"header pipe {b}{i + 1} in the collector", pipe, col, e + [0, 0, 1.0])
            t(f"plug boot {b}{i + 1} in the head", asm(f"boot_{b}{i + 1}"), head, bank_pt(b, x + C.PLUG_BOOT["dx"], YO + 6, D + C.PLUG_BOOT["z"]))
            t(f"intake runner {b}{i + 1} in the head", base, head, bank_pt(b, x, C.BLOCK_Y_VALLEY - 1.2, D + C.EXH_PORT_Z - 2))
        a = np.array([0, -1, 1]) / math.sqrt(2) if b == "A" else np.array([0, 1, 1]) / math.sqrt(2)
        pr = cap.vertices @ a
        t(f"oil cap {b} in its cover", cap, cov, cap.vertices[pr < pr.min() + 0.3].mean(axis=0) + a)
    alt = [p for p in C.ACCESSORY["pulleys"] if p[0] == "alt"][0]
    t("alternator in the accessory module", asm("alternator"), asm("accessory"), np.array([C.COVER_X1 + 2.8, alt[1], alt[2]]))
    t("front shaft in the damper", core("main_shaft_front"), asm("damper"), np.array([150.0, 0, 2.0]))
    it, tilt = C.INTAKE, math.radians(C.INTAKE["tb_tilt"])
    sec = it["sections"]
    f = 0.5 - 0.5 * math.cos(math.pi * (it["tb_z"] - sec[-2][0]) / (sec[-1][0] - sec[-2][0]))
    face = np.array([(sec[-2][2] + f * (sec[-1][2] - sec[-2][2])) / 2, 0, it["tb_z"]])
    t("throttle body plug in the intake lid", asm("throttle"), asm("intake_lid"), face - 4 * np.array([math.cos(tilt), 0, math.sin(tilt)]))
    bad = [r for r in res if not (r[1] and r[2])]
    print(f"{len(res) - len(bad)} of {len(res)} plugs are in their sockets")
    for r in bad:
        print("   BAD ", r[0], ": the plug is not there" if not r[1] else ": the socket is filled")
    m, _, _ = load_print("36C_throttle_body")
    old = trimesh.load(os.path.join(ROOT, "stl", "36C_throttle_body.stl"), force="mesh")
    print(f"   throttle body: printed file is {m.bounds[1][2]:.1f} mm tall, the old CAD one with its {it['tb_spigot_d']:.0f} mm plug {old.extents[2]:.1f} mm")
    s = math.sqrt(0.5)
    top = D + C.HEAD_H - 1.0
    acc = asm("accessory")
    acc.apply_translation([-0.3, 0, 0])
    for label, a, b, pt, nv in (("front cover / end plate", asm("front_cover"), core("end_plate_front"), (C.END_PLATE_OUTER_X, 0, 0), (1, 0, 0)),
                                ("bellhousing / end plate", asm("bellhousing"), core("end_plate_rear"), (-C.END_PLATE_OUTER_X, 0, 0), (-1, 0, 0)),
                                ("accessory module / front cover", acc, asm("front_cover"), (C.COVER_X1, 0, 0), (1, 0, 0)),
                                ("valve cover A / head A", asm("valve_cover_A"), asm("head_A"), (0, -s * top, s * top), (0, -s, s)),
                                ("valve cover B / head B", asm("valve_cover_B"), asm("head_B"), (0, s * top, s * top), (0, s, s)),
                                ("intake lid / base", asm("intake_lid"), asm("intake_base"), (0, 0, it["split_z"]), (0, 0, 1))):
        p, q = pockets(a, pt, nv, 1.5), pockets(b, pt, nv, -1.5)
        nv = np.asarray(nv, float)
        off = [min(np.linalg.norm((d := r - u) - (d @ nv) * nv) for r in q) for u in p]
        print(f"   magnets {label}: {len(p)} pairs, centres off by at most {max(off):.2f} mm")


# ------------------------------------------------------------------ 3. crank length, float, rods against rails
def layered(H, h, first=0.2):
    """Height a flat top drawn at H really prints at: every layer whose middle is below H is printed."""
    top = first
    while top + h / 2 < H - 1e-9:
        top += h
    return top


def crank_stack(label, shrink, steel, plus=0.0, det=False, float_drawn=None, zshrink=(0, 0), N=100000, quiet=False):
    """Walk from the front 608 to the rear one. shrink: how much the case, beam and banks print short (they lie down);
    zshrink: the same for the crank pieces (they stand up). plus: every printed crank piece this much longer."""
    rng = np.random.default_rng(1)
    k = 0.0 if det else 1.0

    def G(s, n=1):
        return k * rng.normal(0, s, (N, n))

    def U(a, b, n=1):
        return np.full((N, n), (a + b) / 2) if det else rng.uniform(a, b, (N, n))
    s, zs = U(*shrink), U(*zshrink)
    seat = layered(10, C.LAYER["plate"]) - layered(C.BEARING_LIP_T, C.LAYER["plate"]) - C.BEARING_608["w"]
    front, rear = (C.CASE_HALF_LEN * (1 - s) + seat + G(.04) for _ in range(2))
    lay = C.LAYER["crank"]
    sh = C.SHAFT_FLANGE_T + C.SHAFT_SHOULDER_L
    shaft = [(sh if steel else layered(sh, lay) + plus) + G(.03) for _ in range(2)]
    if float_drawn:
        shaft[1] = shaft[1] - (float_drawn - C.AXIAL_FLOAT)
    web = [(layered(C.END_WEB_T, lay) + plus) * (1 - zs) + G(.03) for _ in range(2)]
    seg = (layered(C.SEGMENT_LEN, lay) + plus) * (1 - zs) + G(.03, 3)
    ring = C.PIN_SHOULDER_L if steel else layered(C.PIN_SHOULDER_L, lay)
    brg = 5.0 - (np.zeros((N, 8)) if det else rng.uniform(0, .06, (N, 8)))        # 686 width 5.00 at most
    col, gap = 2 * C.PIN_SHOULDER_L + G(.03, 4), np.abs(G(.03, 10))          # gap = joints not quite closed
    x = front - shaft[0] - gap[:, [8]] - web[0]
    e = []
    for t in range(4):
        x = x - gap[:, [2 * t]] - ring - brg[:, [2 * t]] / 2
        for c, bank in ((2 * t + 1, C.BANK_B_CYL_X), (2 * t + 2, C.BANK_A_CYL_X)):
            e.append(x - bank[t] * (1 - s) - G(.07))
            if bank is C.BANK_B_CYL_X:
                x = x - brg[:, [2 * t]] / 2 - col[:, [t]] - brg[:, [2 * t + 1]] / 2
        x = x - brg[:, [2 * t + 1]] / 2 - ring - gap[:, [2 * t + 1]] - (seg[:, [t]] if t < 3 else web[1])
    x = x - gap[:, [9]] - shaft[1]
    fl = x + rear
    bell = x - C.SHAFT_JOURNAL_L + (C.CASE_HALF_LEN * (1 - s) + C.END_PLATE_FLANGE_T + C.BELL["depth"] - C.BELL["wall"])
    e = np.hstack(e)
    if not quiet:
        r = f"{fl.mean():.2f}" if det else f"{fl.mean():.2f} ({np.percentile(fl, 5):.2f} to {np.percentile(fl, 95):.2f})"
        print(f"{label}\n   end float {r} mm, crank too long for the case in {100 * (fl < 0).mean():.0f} % ; rear shaft to bellhousing {bell.mean():.2f} mm, touches in {100 * (bell < 0).mean():.0f} %"
              f"\n   rod sits ahead of its piston, cylinder 1..8: {np.round(e.mean(0), 2)} mm (boss gap {C.PISTON_BOSS_GAP} each side; used up in {100 * (np.abs(e) > C.PISTON_BOSS_GAP).any(1).mean():.1f} % of engines)")
    return fl, e


def stack():
    print("What the layers do to the drawn heights: end web 12 ->", round(layered(12, .16), 2), ", shaft shoulder 15.95 ->", round(layered(15.95, .16), 2),
          ", ring 0.75 ->", round(layered(.75, .16), 2), ", bearing lip 1.5 ->", round(layered(1.5, .28), 2), "(end plate, 0.28 layers)")
    crank_stack("Drawn sizes, layers rounded, nothing else wrong (steel shafts, pins and rings)", (0, 0), True, det=True)
    crank_stack("The same, every printed crank piece 0.1 mm long", (0, 0), True, plus=.1, det=True)
    crank_stack("Engine #1, printed shafts and rings, every printed crank piece 0.1 mm long", (0, 0), False, plus=.1, det=True)
    crank_stack("Engine #1 as it prints: PLA case 0 to 0.3 % short (ASSUMED)", (0, .003), False)
    crank_stack("50 engines, ASA case 0.4 to 0.8 % short, crank pieces 0 to 0.3 % (published ASA shrinkage; no setting in the docs)", (.004, .008), True, zshrink=(0, .003))
    crank_stack("50 engines, slicer shrinkage set right to 0.1 %", (-.001, .001), True)
    crank_stack("50 engines, shrinkage set, rear shaft shoulder 0.6 mm shorter (float 1.2)", (-.001, .001), True, float_drawn=1.2)
    span = C.BANK_A_CYL_X[0] - C.BANK_A_CYL_X[-1]
    print(f"Header pipes: the head prints lying down, the collector standing up. In ASA the {span:.0f} mm between pipe 1 and pipe 4 comes out {span * .004:.1f} to {span * .008:.1f} mm "
          f"shorter in the head than in the collector (sockets are {-C.CRUSH['collector_14'][1]:.2f} mm loose)")
    tip = C.MOTOR_FACE_X + C.MOTOR["shaft_len"]
    print(f"Belt: both pulley hubs belong {C.PULLEY_GAP} mm in front of the wall behind them (x {C.PULLEY_HUB_X}); 20T hub face {C.PULLEY_HUB_X - C.MOTOR_FACE_X:.1f} mm from the motor face, "
          f"motor shaft tip {tip - C.PULLEY_HUB_X - C.PULLEY_SMALL['width']:.1f} mm past the pulley. 1 mm wrong = belt {math.degrees(1 / C.BELT_CENTRE):.1f} deg crooked")


# ------------------------------------------------------------------ 4. pistons
def piston():
    R = trimesh.transformations.rotation_matrix(math.radians(C.BANK_A_ANGLE), [1, 0, 0])

    def L(m):
        m.apply_transform(R)
        return mani(m)
    bank, pis, rod = L(asm("bank_A")), L(core("piston_2")), L(core("rod_2"))
    x0 = C.BANK_A_CYL_X[0]

    def yaw(a):
        return pis.transform(trimesh.transformations.rotation_matrix(math.radians(a), [0, 0, 1], [x0, C.RAIL_OFFSET, 0])[:3, :4])

    def limit(other, sign):
        lo, hi = 0.0, 6.0
        while hi - lo > 0.01:
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if (yaw(sign * mid) ^ other).volume() < 0.01 else (lo, mid)
        return lo
    tb = limit(bank, 1), limit(bank, -1)
    tr = limit(rod, 1), limit(rod, -1)
    print(f"Real meshes, piston 2 turned about its rail: skirt meets the bore at +{tb[0]:.2f} / -{tb[1]:.2f} deg; the rod's small end meets a piston boss only at +{tr[0]:.2f} / -{tr[1]:.2f} deg")
    print("   so on one side the bore is reached first: the boss gap does not protect it, only the wrist pin staying parallel to the crankpin does")

    def tilt686(Pd, D=2.0, dm=9.5, B=0.08):       # Harris, free angle of misalignment; ball 2 mm, groove 52 % (ASSUMED)
        return 2 * math.degrees(math.acos(1 - Pd * (B - Pd / 4) / (2 * dm * (dm + B - Pd / 2))))
    print("Free play each way (deg): 686 bearing", ", ".join(f"{tilt686(p / 1000):.2f} at {p} um" for p in (2, 8, 13)),
          "; wrist pin in its bushing 0 to 0.14 (3.002-3.012 bore, 3.002-3.008 pin, 4 mm long); pin in the bosses 0 to 0.2; rail in the 2 lug bushings 0.07 (tilt only)")
    rng = np.random.default_rng(3)
    N = 100000

    def U(a, b):
        return rng.uniform(a, b, (N, 8))

    def G(s):
        return rng.normal(0, s, (N, 8))

    def run(label, e, square, washer=0.0, ring=.35):
        free = U(.2, .4) + U(0, .25) + U(0, .14) + U(0, .2)
        bias = G(square) + G(ring) + G(.2) + G(.15) + G(.1)       # bushing square in the rod, bearing on the pin, reamed boss, crankpin, lug
        ex, ey = (U(-.1, .1) + G(.07) + G(.07) + G(.07) for _ in range(2))     # bank pegs, rail hole, bore, lug
        c = np.sqrt((C.PISTON_RADIAL_CLEARANCE - U(.01, .06)) ** 2 - np.minimum(ey ** 2, .3))
        k = C.PISTON_BOSS_GAP / ((tr[0] + tr[1]) / 2)                # mm of boss gap used per degree
        hi, lo = np.minimum(bias + free, (C.PISTON_BOSS_GAP + e - washer) / k), np.maximum(bias - free, -(C.PISTON_BOSS_GAP - e) / k)
        rad = C.RAIL_OFFSET * math.pi / 180
        can = (hi * rad + ex > c) | (lo * rad + ex < -c)
        rest = np.clip(0, np.minimum(lo, hi), np.maximum(lo, hi)) * rad + ex      # it hangs from its rail, so it rests as near straight as it can
        over = np.maximum(np.abs(rest) - c, 0)
        kt = 1200 * 0.21 * 8.5 * 125 / 50                             # N mm/rad: PLA rod shank 8.5 x 5 x 50 mm twisting
        F = kt * over / C.RAIL_OFFSET ** 2
        print(f"   {label}: pressed on the bore in {100 * (over > 0).any(1).mean():.0f} % of engines ({np.percentile(F[over > 0], 95) if (over > 0).any() else 0:.1f} N), "
              f"could be pushed onto it by a finger in {100 * can.any(1).mean():.0f} %")
    _, e1 = crank_stack("", (0, .003), False, N=N, quiet=True)
    print("Engine #1, all errors together (hand-fit errors ASSUMED):")
    run("rod bushings square to 0.35 deg", e1, .35)
    run("rod bushings pressed in crooked (1 deg)", e1, 1.0)
    run("crooked, with 1.0 mm of washers on the rear side of the rod", e1, 1.0, washer=1.0)
    m = 0.0179
    print(f"   it hangs from the rail: straightening pull at the touch point {m * 9.81 * math.cos(math.radians(45)) * 24 * math.sin(math.radians(tb[0])) / C.RAIL_OFFSET * 1000:.1f} mN,"
          f" rod side push {0.35 * math.tan(math.asin(C.CRANK_R / C.ROD_LENGTH)) * 0.47 / C.RAIL_OFFSET * 1000:.1f} mN at most: it runs straight by itself")
    p, b = rng.uniform(3.002, 3.008, 10 ** 6), rng.uniform(3.002, 3.012, 10 ** 6)
    for n, q, face, sg in (("valley beam", core("valley_beam"), C.FACE_DIST, -1), ("head A", asm("head_A"), C.DECK_DIST, 1)):
        q.apply_transform(R)
        d = np.arange(.05, 14, .05)
        deep = d[np.argmax(q.contains(np.c_[np.full(len(d), x0), np.full(len(d), C.RAIL_OFFSET), face + sg * d]))]
        print(f"Rail hole in the {n}: {deep:.1f} mm deep and closed at the bottom. A 3 mm hand reamer (DIN 206, 31 mm flutes) is thinner than 3.0 over its first 6 mm or more: "
              f"full size reaches {max(0, deep - 6.2):.1f} mm at best, the rail needs {C.RAIL_HOLE_DEPTH_CASE if sg < 0 else C.RAIL_HEAD_ENGAGE:.0f}")
    print(f"Wrist pin (ISO 8734 m6, 3.002-3.008) in a 3 mm sintered bushing (G7 3.002-3.012 loose, H7 3.000-3.010 pressed): no clearance in {100 * (b < p).mean():.0f} % of pairs loose, "
          f"{100 * (b - .002 < p).mean():.0f} % pressed; with an h6 pin (2.994-3.000) in 0 %")


# ------------------------------------------------------------------ 5. front of the engine
def _disc(h, s, R, radial):
    from scipy.special import j1
    q = np.concatenate([np.linspace(1e-6, 60, 60001), np.linspace(60, 1500, 60001)[1:]])
    w = np.gradient(q)
    f = j1(q) ** 2 / q * np.exp(-q * h / R) * (j1(q * s / R) if radial else 1.0)
    return float((f * w).sum())


def magnet(gap, side=None, R=3.0, t=3.0, Br=1.45):
    """Pull (or, with side, the sideways centring force) between two 6 x 3 N52 discs, N. Charged-disc model x 0.8:
    the same model gives 13.4 N for a 6.35 x 3.2 N42 disc that is sold as 2.3 lb (10.2 N)."""
    pre = 0.8 * math.pi * Br ** 2 / (4e-7 * math.pi) * (R * 1e-3) ** 2
    rad = side is not None
    return pre * (_disc(gap, side or 0, R, rad) - 2 * _disc(gap + t, side or 0, R, rad) + _disc(gap + 2 * t, side or 0, R, rad))


def pocket_walls(name, top):
    """Thinnest and typical wall round the magnet pockets of a printed part, 1.5 mm inside the mouth."""
    m, _, _ = load_print(name)
    g = cut(mani(m), m.bounds[1][2] - 1.5 if top else 1.5)
    out = []
    for q in polys(g):
        for r in q.interiors:
            b = r.bounds
            if abs(b[2] - b[0] - 6.4) > 0.35 or abs(b[3] - b[1] - 6.4) > 0.35:
                continue
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            w = []
            for a in np.radians(np.arange(0, 360, 3)):
                d = LineString([(cx + 2 * math.cos(a), cy + 2 * math.sin(a)), (cx + 14 * math.cos(a), cy + 14 * math.sin(a))]).intersection(g)
                seg = [t for t in ([d] if d.geom_type == "LineString" else getattr(d, "geoms", [])) if t.length]
                w.append(min(seg, key=lambda t: t.distance(Point(cx, cy))).length if seg else 0.0)
            out.append((min(w), float(np.mean(np.array(w) < 1.0))))
    return out


def grams():
    r = json.load(open(os.path.join(ROOT, "docs", "print_results.json")))
    return {k: v["grams"] for k, v in r.items()}


def front():
    dam, fc, acc, alt = asm("damper"), asm("front_cover"), asm("accessory"), asm("alternator")
    sh, shr, p60, bell = core("main_shaft_front"), core("main_shaft_rear"), core("pulley_60T"), asm("bellhousing")
    M = {k: mani(v) for k, v in dict(dam=dam, fc=fc, acc=acc, sh=sh, shr=shr, p60=p60, bell=bell).items()}

    def gap(a, b):
        return M[a].min_gap(M[b], 10)
    band = gap("dam", "acc")
    print("Gaps to what turns: damper to front cover %.2f, damper to the static belt %.2f (config says %.2f), shaft in the cover hole %.2f, 60T pulley to the cover %.2f, rear shaft to bellhousing %.2f mm"
          % (gap("dam", "fc"), band, C.ACCESSORY["band_gap"], gap("sh", "fc"), gap("p60", "fc"), gap("shr", "bell")))
    end, face, back, cov = sh.bounds[1][0], dam.bounds[1][0], dam.bounds[0][0], fc.bounds[1][0]
    print(f"Damper: nothing stops it. In place, the shaft end sits {face - end:.2f} mm inside the hub; pushed on until flush it is {cov - (back - (face - end)):.2f} mm INTO the front cover")
    sys.path.insert(0, ROOT)
    from common import crush_params
    n, _, rr, rc = crush_params(C.SHAFT_D, "dpin_6")
    n2, _, rr2, rc2 = crush_params(C.PIN_DIA, "dpin_6")
    long1, long2 = C.DAMPER["t"] + C.DAMPER["hub_h"] - 2 * C.CRUSH_LEAD, C.PIN_END_LEN - C.CRUSH_LEAD
    print(f"   grip: {n} ribs {C.SHAFT_D / 2 - (rc - rr):.2f} mm too tight, {long1:.1f} mm long; a crankpin joint has the same ribs ({C.PIN_DIA / 2 - (rc2 - rr2):.2f}) {long2:.1f} mm long and already needs a firm push or a clamp: "
          f"about {long1 / long2:.1f} x that push, through the pulley grub screws and the front bearing's seat (the crank can slide back by its end float)")
    print(f"   the front cover's hole is {2 * (C.SHAFT_D / 2 + C.FRONT_COVER['shaft_clear']):.0f} mm, the damper {C.DAMPER['d']:.0f} mm: the cover cannot come off with the damper on (MAINTENANCE.md says pull it off, yearly)")
    m, _, _ = load_print("45_accessory_module")
    A = mani(m)
    z0 = C.ACCESSORY["band_x0"] - 0.3
    lo, hi = cut(A, z0 - 0.05), cut(A, z0 + 0.05)
    strap = [g for g in polys(hi) if g.interiors and g.bounds[2] - g.bounds[0] > 100][0]
    print(f"Static belt: {C.ACCESSORY['band_t'] + 0.5:.1f} mm thick, joined to its 3 pulleys by a lip {strap.intersection(lo).area:.0f} mm2 in all, 0.5 mm wide (its inner face is 0.5 mm off the groove floors)")
    g = grams()
    F6, F0 = magnet(0.6), magnet(0.0)
    side = {s: magnet(0.6, s) for s in (0.25, 0.5, 1.0)}
    print(f"One magnet pair: {F0:.0f} N touching, {F6:.1f} N with both magnets 0.3 below the face (pockets 3.3 deep); sideways it pulls back only " + ", ".join(f"{v:.1f} N at {k} mm" for k, v in side.items()))
    w = {"valve cover + cap (4)": g["31_valve_cover"] + g["31B_oil_cap"], "intake lid + throttle body (4)": g["36_intake_lid"] + g["36C_throttle_body"],
         "front cover + module + alternator (3)": g["43_front_cover"] + g["45_accessory_module"] + g["45B_alternator_body"],
         "module + alternator (3)": g["45_accessory_module"] + g["45B_alternator_body"], "bellhousing (3)": g["42_bellhousing"]}
    for k, v in w.items():
        n = int(k[-2])
        print(f"   {k}: {n * F6:.0f} N holds {v * 9.81e-3 * 1.16:.2f} N (PLA) = {n * F6 / (v * 9.81e-3 * 1.16):.0f} x its weight")

    for n, top in (("43_front_cover", True), ("42_bellhousing", True), ("31_valve_cover", True), ("36_intake_lid", False), ("45_accessory_module", False)):
        w = pocket_walls(n, top)
        print(f"   wall round the {len(w)} magnet pockets of {n}: {min(t[0] for t in w):.2f} mm at the thinnest, under 1 mm for {100 * max(t[1] for t in w):.0f} % of the way round (coupon T5b that passed: 5.9 mm or more)")

    def stick(mu):                      # how far off centre a cover can sit without the magnets pulling it straight
        s = 0.05
        while s < 3 and magnet(0.6, s) < mu * F6:
            s += 0.05
        return s
    a, b = stick(.2), stick(.3)
    rng = np.random.default_rng(5)
    N = 200000

    def disc(r):
        q, t = r * np.sqrt(rng.random(N)), rng.random(N) * 2 * math.pi
        return np.c_[q * np.cos(t), q * np.sin(t)]
    th = np.radians(np.arange(210, 331, 5))
    u = np.c_[np.cos(th), np.sin(th)]                       # the belt runs round the bottom of the damper
    for r, mu in ((a, .2), (b, .3)):
        off = disc(r) + disc(r) + rng.normal(0, .15, (N, 2))
        rub = ((-off @ u.T).max(1) > band - 0.15).mean()
        print(f"   nothing but magnets centres the cover and the module: with friction {mu} each can sit {r:.1f} mm off and stay there -> the turning damper rubs the belt in {100 * rub:.0f} % of tries (runout 0.15 ASSUMED)")


# ------------------------------------------------------------------ 6. the stand
def stand():
    g = grams()
    name = {"bank_A": "03_cylinder_bank", "bank_B": "03_cylinder_bank", "head_A": "30_cylinder_head_A", "head_B": "30B_cylinder_head_B", "throttle": "36C_throttle_body",
            "accessory": "45_accessory_module", "alternator": "45B_alternator_body", "pan": "40_oil_pan", "pan_panel": "41_pan_floor_panel", "plinth": "48_controls_plinth",
            "end_web_front": "05_crank_end_web", "end_web_rear": "05_crank_end_web", "end_plate_front": "04_end_plate", "end_plate_rear": "04_end_plate",
            "segment_12": "06_crank_segment_90", "segment_23": "07_crank_segment_180", "segment_34": "08_crank_segment_270", "valley_beam": "02_valley_beam"}
    hw = {"motor": 280, "pulley_60T": 36, "pulley_20T": 6, "belt": 3, "elec_board": 70, "spacer_M04": 1, "bearing608": 12, "bearing686": 2.6, "bush": 0.4,
          "rail": 3.3, "crankpin": 1.0, "main_shaft": 7}                # grams; motor 280 g = 17HS4401S data sheet, the rest ASSUMED
    items = [("screws, inserts, magnets", 141, np.array([0, 0, 20.0]), 1.0), ("controls + leads", 90, asm("plinth").center_mass, 1.0)]
    for f in sorted(glob.glob(os.path.join(ROOT, "skin", "*", "*.stl"))):
        d, n = os.path.basename(os.path.dirname(f)), os.path.basename(f)[:-4]
        if d not in ("core", "assembly"):
            continue
        cm = trimesh.load(f, force="mesh").center_mass
        k = [h for h in hw if n.startswith(h)]
        if d == "core" and k:
            items.append((n, hw[k[0]], cm, 1.0))
            continue
        p = name.get(n) or ("33_header_primary_A" if re.match(r"header_[AB]\d", n) else "32_plug_boot" if n.startswith("boot") else "47_bracket" if n.startswith("bracket")
                            else "10_piston" if n.startswith("piston") else "09_conrod" if n.startswith("rod") else ([q for q in g if q.split("_", 1)[1] == n] or [q for q in sorted(g) if q.split("_", 1)[1].startswith(n.rsplit("_", 1)[0])])[0])
        items.append((n, g[p], cm, 1.24 / 1.07))                       # sliced as ASA; engine #1 is PLA
    ST = C.STAND
    W = sum(a * k for _, a, _, k in items)
    c = sum(a * k * p for _, a, p, k in items) / W
    table = ST["z_top"] - ST["t"] - 4.0
    h, fx, fy = c[2] - table, ST["l"] / 2 - ST["feet_inset"], ST["w"] / 2 - ST["feet_inset"]
    d = {"forward": ST["x_offset"] + fx - c[0], "backward": c[0] - ST["x_offset"] + fx, "sideways": fy - abs(c[1])}
    top = asm("intake_lid").bounds[1][2] - table
    print(f"Engine #1 on its stand: {W / 1000:.1f} kg (PLA), centre of gravity x {c[0]:.0f} y {c[1]:.0f}, {h:.0f} mm above the table")
    for k, v in d.items():
        print(f"   tips {k} at {math.degrees(math.atan2(v, h)):.0f} deg; a push at the top of the intake ({top:.0f} mm up) starts it at {W * 9.81e-3 * v / top:.0f} N")
    up = [(a * k, p) for n, a, p, k in items if not n.startswith(("bracket", "stand_plate", "plinth", "controls"))]
    We = sum(a for a, _ in up)
    ce = sum(a * p for a, p in up) / We
    xb = max(ST["bracket_x"])
    load = We * 9.81e-3 * (xb + abs(ce[0])) / (2 * xb) / 2
    arm = ST["foot_y"] - C.PAN["w_sump"] / 2 - ST["bracket_t"] / 2
    Z = ST["bracket_w"] * ST["bracket_t"] ** 2 / 6
    for f, t in ((1, "lifted slowly by the stand plate"), (3, "snatched up or set down hard (3 g)")):
        print(f"   {t}: {load * f:.0f} N on the worst bracket, bending {load * f * arm / Z:.1f} MPa (PLA breaks near 50), {load * f * arm / (ST['bracket_tab_h'] / 2) / 2:.0f} N pull per tab insert (300 holds)")
    pl, sp, fp = mani(asm("plinth")), mani(asm("stand_plate")), mani(asm("pan_panel"))

    def holes(M, z):
        s = cut(M, z)
        return polys(unary_union([Polygon(q.exterior) for q in polys(s)]).difference(s))
    b = asm("plinth").bounds
    under = [q for q in holes(sp, ST["z_top"] - 1.0) if q.intersects(sbox(b[0][0], b[0][1], b[1][0], b[1][1]))]
    print(f"Controls plinth: {len(under)} opening(s) under it in the stand plate, {[round(q.area) for q in under]} mm2 = the wire hole. No screw holes, no bosses inside: nothing fixes it to the stand")
    q = holes(sp, ST["z_top"] - ST["t"] + 3.0)
    big = max(q, key=lambda s: s.area)
    groove = max((s for s in q if s is not big), key=lambda s: s.area)
    print(f"Wire path: the groove under the plate runs y {groove.bounds[1]:.0f} to {groove.bounds[3]:.0f}, the cut-out y {big.bounds[1]:.0f} to {big.bounds[3]:.0f}: {groove.distance(big):.0f} mm of plastic between them")
    wide = max(2 * shapely.maximum_inscribed_circle(s).length for s in holes(fp, -101.0) if s.area > 20)
    print(f"   floor panel: widest opening {wide:.1f} mm (the vents). The 12 mm hole for the control wires in docs/V8_STAND_CONTROLS.md is not in the part")
    face = in_frame(asm("plinth"), (0, 1, 0), (0, 0, 1))                 # seen from the front: right = +Y, up = +Z
    lab = [s for s in holes(mani(face), face.bounds[1][2] - 0.25) if s.area < 5]
    print(f"   plinth labels: {len(lab)} slits, the biggest {max(s.bounds[2] - s.bounds[0] for s in lab):.1f} x {max(s.bounds[3] - s.bounds[1] for s in lab):.1f} mm: the words are cut edge-on and cannot be read")


# ------------------------------------------------------------------ 7. oil pan corners
def pan():
    m = asm("pan")
    X = C.END_PLATE_OUTER_X
    y, z = np.meshgrid(np.arange(60, 80, .25), np.arange(-75, -55, .25))
    for end, sx in (("rear", -1), ("front", 1)):
        for sy in (1, -1):
            O = np.c_[np.full(y.size, sx * (X + 20)), sy * y.ravel(), z.ravel()]
            loc, ray, _ = m.ray.intersects_location(O, np.tile([-sx * 1.0, 0, 0], (len(O), 1)), multiple_hits=False)
            hit = np.full(len(O), np.nan)
            hit[ray] = loc[:, 0]
            P = O.copy()
            P[:, 0] = sx * (X - 13)                                  # a point just inside the end wall
            inside = m.ray.intersects_any(P, np.tile([0, 0, 1.0], (len(P), 1))) & m.ray.intersects_any(P, np.tile([0, sy * 1.0, 0], (len(P), 1)))
            n = (inside & (sx * hit < X - 18)).sum() * .0625
            print(f"{end} corner, {'+' if sy > 0 else '-'}Y side: " + (f"open hole {n:.0f} mm2 straight into the pan" if n > 1 else "closed"))
    q, _, _ = load_print("40_oil_pan")
    M = mani(q)
    t = []
    for z in np.arange(27.9, 36, .2):
        s = cut(M, z)
        op = s.buffer(-.395, join_style="mitre").buffer(.405, join_style="mitre")
        t += [(2 * g.area / g.length, z) for g in polys(s.difference(op)) if g.area > 1.0 and abs(abs(g.centroid.y) - 68) < 6]
    print(f"front corners: skin only {min(t)[0]:.2f} to {max(t)[0]:.2f} mm thick from print height {min(a[1] for a in t):.1f} to {max(a[1] for a in t):.1f} mm")


# ------------------------------------------------------------------ 8. plate files
def plates():
    import part_sources
    n = bad = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "stl", "plates", "*.3mf")) + glob.glob(os.path.join(ROOT, "PRINT_THIS_FIRST", "NEXT_*.3mf"))):
        if re.search(r"C\d_|M2h", os.path.basename(f)):                 # coupons, bench helpers, gauge kit: built elsewhere
            continue
        sc = trimesh.load(f)
        for node in sc.graph.nodes_geometry:
            T, g = sc.graph[node]
            q = sc.geometry[g].copy()
            q.apply_transform(T)
            m = trimesh.load(part_sources.resolve(g.split("#")[0]), force="mesh")
            n += 1
            if abs(q.volume - m.volume) > .5 or not np.allclose(np.sort(q.extents[:2]), np.sort(m.extents[:2]), atol=.02) or abs(q.extents[2] - m.extents[2]) > .02:
                bad += 1
                print("   OLD", os.path.relpath(f, ROOT), g)
    print(f"{n} parts on the plates, {bad} differ from the current part files")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "prints":
        prints(sys.argv[2:])
    elif what == "strands":
        strands(sys.argv[2], sys.argv[3])
    elif what in ("plugs", "stack", "piston", "front", "stand", "pan", "plates"):
        globals()[what]()
    else:
        print(__doc__)
