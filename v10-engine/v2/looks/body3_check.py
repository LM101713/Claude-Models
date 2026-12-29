"""Checks for the "body" set that v2/tools/check_looks.py cannot make. Reads what body3.py has written.

    python3.13 v2/looks/body3_check.py            # nothing inside block, bank and pan changed; engine #1; strength (1 min)
    python3.13 v2/looks/body3_check.py --slice    # hours, grams, warnings, islands and overhangs of every printed part
    python3.13 v2/looks/body3_check.py --slice 40C 42   # only these
    python3.13 v2/looks/body3_check.py --neighbours     # overlaps and small gaps to the front, headers and intake sets
    python3.13 v2/looks/body3_check.py --pan-down       # pan with all that hangs on it, 60 mm straight down past the new headers and front
    python3.13 v2/looks/body3_check.py --engine1-all    # official checker, all four sets on engine #1, with engine #1's own list for this set
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "tools")]
import spec as S  # noqa: E402

import numpy as np  # noqa: E402

import body3 as B  # noqa: E402
import body3_tools as T  # noqa: E402
import check_looks as CL  # noqa: E402  (read only: its lists of what stays on each engine)
import meshlib as ML  # noqa: E402
from skin.params import P  # noqa: E402

BAD = []


def say(good, text):
    BAD.append(not good)
    print(("  ok    " if good else "  FAIL  ") + text, flush=True)


def asm(name):
    return T.load(os.path.join(HERE, "asm", name + ".stl"))


def real(m, least=0.02):
    """Without the films of a few millionths of a mm that two STL files of the same shape leave between them."""
    return T.union([q for q in m.decompose() if q.volume() > least] or [T.box(0, 1e-3, 0, 1e-3, 60, 60.001)])


def where(m, least=0.05):
    return "; ".join(f"{q.volume():.1f} mm3 at x {b[0]:.0f}..{b[3]:.0f} y {b[1]:.0f}..{b[4]:.0f} z {b[2]:.0f}..{b[5]:.0f}"
                     for q in sorted(m.decompose(), key=lambda q: -q.volume())[:6] if q.volume() > least for b in [q.bounding_box()]) or "nothing"


# ---------------------------------------------------------------------------
# 1  nothing functional changed
# ---------------------------------------------------------------------------
def pan_same():
    print("pan 40C against v2/parts/asm/pan.stl (40B)")
    old, new = T.load(os.path.join(S.ASM, "pan.stl")), asm("pan")
    number = T.box(-44, -36, 18, 32, -40, -32)                                # engraved: 40C instead of 40B
    gone, more = old - new - number, new - old - number
    ribs = T.union([T.box(-105, 105, t * 65.5 - 1.7, t * 65.5 + 1.7, z - 2.2, z + 2.2) for z in (-70, -80, -90) for t in (-1, 1)])
    pock = B._pan_pockets()
    say((gone - ribs - pock).volume() < 0.3, f"taken away: the three plain level ribs on each side ({(gone ^ ribs).volume() / 1000:.1f} cm3) and 4 pockets in the front wall ({(gone ^ pock).volume() / 1000:.1f} cm3), nothing else ({(gone - ribs - pock).volume():.2f} mm3)")
    b = pock.bounding_box()
    inner = min(abs(v) for q in pock.decompose() for v in (q.bounding_box()[1], q.bounding_box()[4]))
    say(inner > 43.5 and b[0] > 114.3 + 2.0, f"front wall flat for |y| under {inner:.1f} (front cover, motor); the pockets leave {b[0] - 114.25:.1f} of its 4 mm")
    b = new.bounding_box()
    say(b[3] <= 118.26 and b[0] >= -118.26, f"nothing in front of x 118.25 or behind -118.25 ({b[0]:.2f}..{b[3]:.2f})")
    # the free space inside: what was air within the old walls, in the drawer's opening and in the motor slots must still be air
    y, z0, z1 = P.PAN["w"] / 2 - 3.55, -102.5, -31.0
    room = T.box(-114.7, 114.2, -y, y, -56.6, z1) + T.box(-114.7, 114.2, -60.45, 60.45, -95.8, z1) + T.box(-111.5, 111.5, -55.6, 55.6, z0, z1) + T.box(-119, 119, -47.9, 47.9, -95.8, z1)
    say((more ^ room).volume() < 0.3, f"nothing added inside: {(more ^ room).volume():.2f} mm3 (added outside: {more.volume() / 1000:.1f} cm3) {where(more ^ room)}")
    for name, plane in (("top face (block, bed)", ((0, 0, 1), -32.02)), ("front face", ((1, 0, 0), 118.2)), ("rear face (bellhousing)", ((-1, 0, 0), 118.2))):
        a, b = (q.trim_by_plane(*plane) for q in (old - pock, new))
        lost = (a - b).volume()
        r = P.PAN["r"]
        core = T.prism(T.rrect(-118.24, 118.24, -79.9, 79.9, r, 24), -59.9, -31) + T.prism(T.rrect(-118.24, 118.24, -63.9, 63.9, r, 24), -95.9, -31)
        grown = ((b - a) ^ core).volume()
        say(lost < 0.02 and grown < 0.3, f"{name}: lost {lost:.3f} mm3, added within the old edge {grown:.3f} mm3 {where((b - a) ^ core)}")
    v = [(i - 6) * 8.0 for i in range(13)]
    slot = T.union([T.box(x - 1.45, x + 1.45, *sorted((t * 67.6, t * 74.4)), -83.9, -57) for x in v for t in (-1, 1)])
    say((slot ^ new).volume() <= (slot ^ old).volume() + 0.3, "all 26 air slots open to the outside")


def bank_same():
    print("bank 03L against the closed bank 03C (v2/parts/asm/bank_A_closed.stl)")
    old = T.load(os.path.join(S.ASM, "bank_A_closed.stl")).rotate((P.bank_angle_A, 0, 0))
    new = asm("bank_A").rotate((P.bank_angle_A, 0, 0))
    number = T.box(-70, -52, 28, 35, 39, 41)                                  # engraved on the foot: 03L instead of 03C
    gone, more = old - new - number, new - old - number
    drill = B._drill(0.01)
    say((gone - drill).volume() < 0.5, f"taken away: {len(B.bank_pilots())} blind screw holes from outside, {gone.volume():.0f} mm3 in all; nothing else ({(gone - drill).volume():.2f} mm3)")
    core = T.box(B.XA, B.XB, P.BLOCK_Y_OUT, P.BLOCK_Y_VALLEY, P.FACE_DIST - 4, P.DECK_DIST)
    say((more ^ core).volume() < 0.3, f"nothing added inside the old outline: {(more ^ core).volume():.2f} mm3 (outside: {more.volume() / 1000:.1f} cm3)")
    grown = (B._drill(1.5) ^ T.box(B.XA + 0.01, B.XB - 0.01, P.BLOCK_Y_OUT + 0.01, 60, 30, 90)) - old
    say(grown.volume() < 0.5, f"the new screw holes keep 1.5 mm or more of plastic to every bore, slot and insert ({grown.volume():.2f} mm3 short)")
    ends = more ^ (T.box(-200, 200, -60, 60, 30, 40.6) + T.box(-200, 200, -60, 60, 87.4, 99))
    say(ends.volume() < 0.1, f"foot face (40) and deck / bed face (88) untouched: {ends.volume():.3f} mm3 added within 0.6 mm of them")
    b = real(more, 1.0).bounding_box()
    say(b[1] > P.BLOCK_Y_OUT - 6.3 and b[4] < P.BLOCK_Y_VALLEY, f"proud of the old faces: outboard {P.BLOCK_Y_OUT - b[1]:.1f}, rear end {B.XA - b[0]:.1f}, front end {b[3] - B.XB:.1f} mm")


def bell_same():
    print("bellhousing against engine #1's 42")
    old = T.load(os.path.join(S.ROOT, "skin", "assembly", "bellhousing.stl"))
    new = T.union([asm(n) for n in ("bell_ring", "bell_cover", "bell_bolts", "bell_flange_bolts")])
    x1, depth = -P.END_PLATE_OUTER_X, B.BELL["depth"]
    low = T.box(x1 - depth, x1, -100, 100, -100, -30.0)                       # where the drawer's door, pull tab, plugs and leads are
    cavity = B.rear(T.slab(B.bell_outline(P.BELL["wall"]), 0, depth))
    say(((new ^ cavity) ^ low).volume() < 0.5, f"free space inside below z -30 as before ({((new ^ cavity) ^ low).volume():.2f} mm3 in it, old one {((old ^ cavity) ^ low).volume():.2f}) {where((new ^ cavity) ^ low)}")
    print(f"        above that only the three magnet posts, now tied to the wall ({(new ^ cavity).volume() / 1000:.1f} cm3, old {(old ^ cavity).volume() / 1000:.1f})")


# ---------------------------------------------------------------------------
# 2  engine #1, service, the neighbours' border
# ---------------------------------------------------------------------------
def engine1():
    """The official checker, fed with engine #1's own list (tall mounts; its printed block, banks and pan stay)."""
    print("official check on engine #1 with engine #1's parts list")
    d = json.load(open(B.E1))
    CL.sets = lambda only: [("body", d)]
    keep, sys.argv = sys.argv, ["check_looks.py", "body", "--engine1"]
    say(CL.main() == 0, "check_looks.main() on engine #1")
    sys.argv = keep


def service():
    print("putting on and taking off")
    lane = T.box(B.XA, B.XB, 22.5, 28.5, B.TOP + 0.01, 200)                   # over the 8 oil holes the heads of the 50 will get
    cov = T.union([asm(n + "_A") for n in ("valve_cover", "cover_rail", "cover_bolts", "oil_cap")]).rotate((P.bank_angle_A, 0, 0))
    say((lane ^ cov).volume() == 0, f"oil holes at y' 25.5: a 6 mm lane is free over the whole length, cover ends at y' {cov.bounding_box()[4]:.1f}")
    for e1 in (False, True):
        st, _ = CL.base(e1, ["valve_cover", "oil_cap", "bracket", "bellhousing", "header", "collector", "boot", "stand", "plinth"] + ([] if e1 else ["pan", "bank_"]))
        if not e1:
            st.update({n: asm(n) for n in ("pan", "bank_A", "bank_B", "bank_bolts_A", "bank_bolts_B")})
        hit = []
        for b, t in (("A", -1), ("B", 1)):
            sk = asm(f"skirt_{b}") + asm("skirt_bolts") ^ T.box(-200, 200, *sorted((0, t * 200)), -200, 200)
            for d in list(np.arange(0, 40, 2.0)) + [60.0]:
                m = sk.translate((0, t * d, 0))
                hit += [(b, n, d) for n, q in st.items() if ML.overlap(m, q) > 0.3]
        say(not hit, f"skirts slide on sideways onto {'engine #1' if e1 else 'the v2 engine'} (before headers and hoses) {hit[:3] or ''}")
    # mount screws: straight driver from the side
    drv = T.union([T.frame(T.cyl(2.5, 4.0, 90), (x + dx, t * (B.MOUNT["pad"][1] + B.MOUNT["pad"][2]), P.STAND["bracket_tab_z"]), (0, t, 0)) for x, t in B.mount_places() for dx in (-8, 8)])
    own = T.union([asm(f"mount_{'L' if t > 0 else 'R'}{x:+.0f}") for x, t in B.mount_places()])
    say((drv ^ own).volume() < 0.01, "a 5 mm driver reaches all 8 mount screws straight from the side past the gusset")


def pan_down():
    """Pan, skirts, mounts and everything screwed to them go straight down, the rest of the engine stays: headers, face plates,
    wires, intake and front cover on, bellhousing off (it pulls off by hand). Hits, and the smallest gap on the way."""
    print("pan with all that hangs on it, 60 mm straight down")
    hangs = ("pan", "skirt", "core_plug", "mount", "board_tray", "elec_board", "hall", "motor", "pulley_20T")
    inside = ("motor", "pulley_20T")                                          # the drive: its pulley and belt live inside the front cover
    gone, stay, move = [], {}, {}
    for k, d in CL.sets(["body", "front", "headers", "intake"]):
        gone += d["replaces"]
        for p in d["parts"]:
            if p.get("file") and not p["name"].startswith("bell_"):
                (move if k == "body" and p["name"].startswith(hangs) else stay)[p["name"]] = T.load(CL.looks_path(p))
    st, tu = CL.base(False, gone)
    for n, q in {**st, **tu}.items():
        if n.startswith(("stand", "plinth", "belt", "bearing", "rail")):      # stand below, belt slipped off, and nothing can reach these
            continue
        (move if n.startswith(hangs) else stay)[n] = q
    steps = [0.5] + list(range(1, 61))
    for title, names in (("pan, skirts, bolts, mounts, drawer and sensor", [n for n in move if not n.startswith(inside)]), ("motor and its pulley", [n for n in move if n.startswith(inside)])):
        hit, low = {}, {}
        for a in names:
            for b, q in stay.items():
                b0 = ML.overlap(move[a], q)
                for t in steps:
                    m = move[a].translate((0, 0, -float(t)))
                    if ML.boxes_apart(m, q, 2.0):
                        continue
                    if ML.overlap(m, q) - b0 > 0.02:
                        hit.setdefault((a, b), t)
                        break
                    if b.startswith(("header", "tail", "band", "screws_clamp", "exhaust", "flange", "plug", "loom", "wire", "cover_front")):
                        g = m.min_gap(q, 2.0)
                        if g < low.get(b, (2.0,))[0]:
                            low[b] = (g, a, t)
        if names[0].startswith(inside):
            print(f"        {title}: " + ("; ".join(f"{a} meets {b} after {t} mm" for (a, b), t in hit.items()) or "free"))
        else:
            say(not hit, f"{title} ({len(names)} parts) past {len(stay)} parts that stay: {hit or 'free for 60 mm'}")
            for b, (g, a, t) in sorted(low.items(), key=lambda kv: kv[1][0])[:5]:
                print(f"        smallest gap to {b}: {g:.2f} mm ({a}, {t} mm down)")


def engine1_all():
    """The official checker on engine #1 with all four sets, this set with engine #1's own list."""
    real_sets = CL.sets
    CL.sets = lambda only: [("body", json.load(open(B.E1)))] + [q for q in real_sets(None) if q[0] != "body"]
    sys.argv = ["check_looks.py", "--engine1"]
    say(CL.main() == 0, "check_looks.main(), all four sets on engine #1")


def neighbours():
    """My parts against the parts of the other three sets as they are now: overlap, and the smallest gap under 1.5 mm."""
    print("against the other looks sets")
    mine = {p["name"]: T.load(CL.looks_path(p)) for p in json.load(open(os.path.join(HERE, "reg", "body.json")))["parts"]}
    for k, d in CL.sets(["front", "headers", "intake"]):
        hit, near = [], []
        for p in d["parts"]:
            if not p.get("file"):
                continue
            q = T.load(CL.looks_path(p))
            for n, m in mine.items():
                if ML.boxes_apart(m, q, 1.5):
                    continue
                v = ML.overlap(m, q)
                if v > 0.3:
                    hit.append(f"{n} x {p['name']} {v:.1f} mm3")
                else:
                    g = m.min_gap(q, 1.5)
                    if g < 1.5:
                        near.append((round(g, 2), n, p["name"]))
        say(not hit, f"{k}: {len(d['parts'])} parts, overlaps: {hit or 'none'}")
        for g, a, b in sorted(near)[:8]:
            print(f"        {g:.2f} mm between {a} and {b}")


# ---------------------------------------------------------------------------
# 3  strength of the mounts (hand calculation on the real sections)
# ---------------------------------------------------------------------------
def strength():
    print("stand mounts: bending on the real cross-sections, printed standing (load pulls the layers apart)")
    kg, g, n = 5.0, 9.81, 4
    push, h = 50.0, 0.30                                                      # a careless 50 N shove at the top of the engine, 0.30 m above the plate
    for name, z in (("47E (50)", S.STAND_Z_TOP), ("47F (engine #1)", -148.0)):
        m = T.load(os.path.join(HERE, "print", ("47E_stand_mount" if z == S.STAND_Z_TOP else "47F_stand_mount_engine1") + ".stl"))
        full = B.mount(z)
        worst = (0.0, 0.0)
        for zc in np.arange(z + B.MOUNT["foot"][2] + 0.6, B.MOUNT["pad"][3] - 22.0, 1.0):
            pts = full.slice(zc).to_polygons()
            from shapely.geometry import Polygon
            from shapely.ops import unary_union
            poly = unary_union([Polygon(p).buffer(0) for p in pts])
            y0, y1 = poly.bounds[1], poly.bounds[3]
            yy = np.linspace(y0, y1, 400)
            from shapely.geometry import LineString
            wd = np.array([poly.intersection(LineString([(-50, v), (50, v)])).length for v in yy])
            dy = yy[1] - yy[0]
            area = wd.sum() * dy
            yc = (wd * yy).sum() * dy / area
            inertia = (wd * (yy - yc) ** 2).sum() * dy
            f1 = kg * g / n                                                   # N per mount, engine standing still
            f2 = f1 + push * h / (2 * 2 * 0.066)                              # the shove tips it: a couple between the two sides (pads 132 mm apart), 2 mounts each
            lever = abs(yc - (B.MOUNT["pad"][1]))                             # load enters at the pan's wall
            sig = f2 * lever * max(yc - y0, y1 - yc) / inertia + f2 / area
            # sideways along the crank: the same shove on 4 mounts
            if sig > worst[0]:
                worst = (sig, f1 * lever * max(yc - y0, y1 - yc) / inertia + f1 / area, zc, area, f2)
        solid_share = 0.55                                                    # 4 walls + 25 % infill: share of the section that carries (estimate)
        s_layer = 15.0                                                        # MPa, ASA pulled across its layers (careful value from data sheets, 15 to 30)
        say(worst[0] / solid_share < s_layer / 2, f"{name}: standing {worst[1] / solid_share:.2f} MPa, with a 50 N shove at the top {worst[0] / solid_share:.2f} MPa "
            f"({worst[4]:.0f} N on the mount, weakest section {worst[3]:.0f} mm2 at z {worst[2]:.0f}); allowed about {s_layer:.0f}: safety {s_layer * solid_share / worst[0]:.0f}")
        del m
    print("        two M3 screws per mount into heat-set inserts carry it on the pan: 12 N each at rest, an M3 insert in ASA holds several hundred N")


# ---------------------------------------------------------------------------
# 4  the printer
# ---------------------------------------------------------------------------
def slice_all(only):
    os.chdir(S.ROOT)
    sys.path[:0] = [os.path.join(S.ROOT, "tools"), os.path.join(S.ROOT, "cad"), S.ROOT]
    import check_islands as CI
    import part_sources
    import printcheck as PC
    regs = {}
    for f in (os.path.join(HERE, "reg", "body.json"), B.E1):
        for p in json.load(open(f))["parts"]:
            if p.get("print") and p.get("layer"):
                regs[p["print"][:-4]] = p
    how = lambda n: regs.get(n) or regs.get({"31F": "31S_valve_cover", "31S": "31S_valve_cover"}.get(n[:3], ""), {})  # noqa: E731
    PC.settings_for = lambda n: ("ASA", how(n)["layer"], how(n)["walls"], how(n)["infill"], 5, 4, how(n)["brim"])
    PC.combine_for = lambda n: 2
    part_sources.resolve = lambda n: os.path.join(HERE, "print", n + ".stl")
    path = os.path.join(HERE, "print", "body_slices.json")
    res = json.load(open(path)) if os.path.exists(path) else {}
    for f in sorted(os.listdir(os.path.join(HERE, "print"))):
        n = f[:-4]
        if not f.endswith(".stl") or not how(n) or (only and not n.startswith(tuple(only))):
            continue
        r = PC.slice_part(os.path.join(HERE, "print", f), n)
        mc, *_ = PC.mesh_check(os.path.join(HERE, "print", f))
        _, isl, wide = CI.islands(n)
        res[n] = dict(hours=round(r["hours"] or 0, 2), grams=round(r["grams"] or 0, 1), warning=r["slicer_warning"], islands=[i for i in isl if i[1] > 1.0],
                      bridges=[(b["span"], b["area"], b["z"]) for b in mc["bridge_regions"][:4]], overhangs=[(o["area"], o["worst_deg"], o["z"]) for o in mc["overhang_regions"][:4]], wide=wide[:4])
        print(f"{n:28s} {res[n]['hours']:5.2f} h {res[n]['grams']:6.1f} g | {r['slicer_warning'] or 'no warning'} | islands {len(res[n]['islands'])} {[(i[1], i[0]) for i in res[n]['islands'][:4]]} | "
              f"bridges (span, mm2, z) {res[n]['bridges'][:3]} | steeper than 45 (mm2, deg, z) {res[n]['overhangs'][:3]}", flush=True)
        with open(path, "w") as g:
            json.dump(res, g, indent=1)


if __name__ == "__main__":
    if "--neighbours" in sys.argv:
        neighbours()
    elif "--pan-down" in sys.argv:
        pan_down()
    elif "--engine1-all" in sys.argv:
        engine1_all()
    elif "--slice" in sys.argv:
        slice_all([a for a in sys.argv[1:] if not a.startswith("-")])
    else:
        pan_same(), bank_same(), bell_same(), service(), strength(), engine1()
        print("ALL CLEAR" if not any(BAD) else f"{sum(BAD)} problems")
        sys.exit(1 if any(BAD) else 0)
