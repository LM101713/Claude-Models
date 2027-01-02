"""The EASY version of the new look, for engine #1: few pieces, few screws, no paint.

    python3.13 v2/looks/easy3.py            # build: easy/asm, easy/print, easy/easy.json (needs the full sets' modules, not their files)
    python3.13 v2/looks/easy3.py --check    # overlaps, turning gap and build order on engine #1

Same shapes as intake3 / headers3 / front3 / body3, but what was screwed or glued on there is printed in here: bolt heads, injectors with
their rail, belt with all pulleys, the header flanges with their plate, oil caps, core plugs. A real screw stays only where it holds something.
Left out: hoses, plug wires, distributor, throttle motor and sensor, clamps, magnets of the intake (it sits in the heads' pockets by its weight).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "tools")]
import numpy as np  # noqa: E402

import body3 as B  # noqa: E402
import front3 as F  # noqa: E402
import headers3 as H  # noqa: E402
import intake3 as I  # noqa: E402

T = B.T
OUT = os.path.join(HERE, "easy")
SILVER, BLACK, DARK = "silver", "black", "dark"            # the three rolls
MAT = {SILVER: "pla_silver", BLACK: "pla_black", DARK: "pla_dark"}
X_BACK = 146.75                        # bed side of the belt drive
GAP_R = (26.4, 27.8)                   # turning hub inside, standing rim outside
h = math.sqrt(0.5)
PARTS = []


def one(m):
    for q in m.decompose():
        if -40.0 < q.volume() < 0:                                                  # a closed bubble inside (old letter, end of a hole)
            m += q.hull()
    b = sorted(m.decompose(), key=lambda q: -abs(q.volume()))
    if sum(abs(q.volume()) for q in b[1:]) > 3.0:
        raise ValueError([round(q.volume(), 1) for q in b[:6]])
    return b[0]


def store(m, path, spin=False):
    for a in (0, 7, 13, 29) if spin else ():                                        # turned a little on the bed: the file's rounding falls elsewhere and the mesh stays closed
        try:
            return T.save(m.rotate((0, 0, a)) if a else m, path)
        except ValueError:
            pass
    for tol in (0, 0.003, 0.01, 0.02):                                              # merged castings can leave slivers: a hair of simplification closes them
        try:
            return T.save(m.simplify(tol) if tol else m, path)
        except ValueError:
            pass
    return I.save(m, path)                                                          # last way: weld the corners first, then close it again


def put(name, m, colour, no, title, up, qty=1, order=10, way=(1, 0, 0), layer=0.2, walls=3, infill=15, brim=0, note="", press=None, turns=False, file=None):
    m = one(m)
    store(m, os.path.join(OUT, "asm", name + ".stl"))
    p = dict(name=name, file=f"v2/looks/easy/asm/{name}.stl", mat=MAT[colour], colour=colour, partno=no, title=title, qty=qty, order=order, way=list(way), press=press or {}, layer=layer,
             walls=walls, infill=infill, brim=brim, note=note, print=None)
    if turns:
        p["turns"] = True
    if qty:
        p["print"] = f"{no}_{file or name}.stl"
        store(H.lay(m, np.array(up, float)), os.path.join(OUT, "print", p["print"]), True)
    PARTS.append(p)
    print(f"  {no:4s} {name:18s} {m.volume() / 1000:6.1f} cm3", flush=True)


def real(name, m, title, n, order, way, press=None):
    store(m, os.path.join(OUT, "asm", name + ".stl"))
    PARTS.append(dict(name=name, file=f"v2/looks/easy/asm/{name}.stl", mat="steel", title=title, qty=n, order=order, way=list(way), press=press or {}, print=None))


def intake():
    up = (0, 0, 1)
    vc = I.valley_cover() + I.join([I.cyl(2.0, I.VC_Z - 8.4, I.VC_Z, x, y) for x, y in I.VC_SCREWS + I.neck_screws()])
    put("valley_cover", vc, BLACK, "E1", "valley cover", (0, 0, -1), order=10, way=up, note="lies loose in the V")
    scr = I.real_screws()
    f = lambda x, y, z: I.frame((x, y, z), (1, 0, 0), (0, 0, -1), (0, 1, 0))  # noqa: E731
    fill = I.join([I.on_bank(I.cyl(1.7, I.FACE + I.GAP + 0.05 - I.FL_SCREW_H, 0.4).transform(f(x, I.FL_SCREW_H, z)), s) for s in "AB" for x, z in I.flange_screws(s)])
    put("manifold", I.body(0.55) + scr["flange_screws"] + fill, SILVER, "E2", "intake with 8 pipes", up, order=20, way=up, infill=10, brim=4, note="as it sits on the engine")
    inj = I.injector()
    for s in "AB":
        c = I.join([inj.translate((x, I.INJ_Y, I.INJ_SEAT + 0.05)) for x in I.CYL[s]] +
                   [I.cyl(I.RAIL_D / 2, *I.RAIL_X, seg=96).rotate((0, 90, 0)).translate((0, I.INJ_Y, I.RAIL_Z))] +
                   [I.cyl(4.4, x - 3.9, x + 3.9, seg=96).rotate((0, 90, 0)).translate((0, I.INJ_Y, I.RAIL_Z)) for x in I.CYL[s]])
        c ^= I.box(-200, 200, -100, I.INJ_Y + 2.6, 0, 300)                          # flat on the side nobody sees: the bed side
        sg = -1 if s == "A" else 1
        put(f"fuel_rail_{s}", I.on_bank(c, s), BLACK, "E3" + s, "fuel rail with 4 injectors", (0, sg * h, -h), order=21, way=(0, sg * h, h), infill=30, brim=3,
            note="lies on its flat side", press={"manifold": 5.0})
    put("plenum_lid", I.lid(), SILVER, "E4", "intake lid", up, order=22, way=up, note="flat side down, ironing on")
    real("lid_screws", scr["lid_screws"], "M3 x 8", 6, 23, up, {"manifold": 38.0})
    fw = (1, 0, 0)
    g = I.plate(I.TB_SQ, I.TB_SQ, 8.0, 0.03, 0.97, 0.1) - I.tb_holes(I.CLEAR, -1, 9)
    d = I.TB_SHAFT                                                                  # closed throttle: disc and shaft on the gasket
    g += I.cyl(I.TB_BORE / 2 - 0.4, 0.5, d - 1.0, seg=160)
    g += I.cyl(1.6, -20.4, 20.4, seg=48).rotate((0, 90, 0)).translate((0, 0, d - 0.6)) ^ I.cyl(I.TB_BORE / 2 - 0.4, 0, 30, seg=160)
    put("throttle_plate", g.transform(I.frame((I.X_PAD, 0, I.TB_Z), (0, 1, 0), (0, 0, 1), fw)), BLACK, "E5", "gasket with throttle plate", fw, order=24, note="square side down")
    b = I.throttle_body()
    plug = I.cyl(1.9, -I.TB_FLAT, I.TB_FLAT, seg=40).rotate((0, 90, 0)).translate((0, 0, d)) - I.cyl(I.TB_BORE / 2, -5, 40, seg=160)
    plug += I.join([I.cyl(1.4, -7.2, 0, seg=24).rotate((0, sx * 90, 0)).translate((sx * I.TB_FLAT, y, d - sx * a)) for sx in (-1, 1) for a, y in I.UNIT_SCREWS])
    put("throttle_body", (b + plug).transform(I.TB), SILVER, "E6", "throttle body", fw, order=25, note="square flange down")
    real("throttle_screws", scr["throttle_screws"], "M3 x 8", 4, 26, fw, {"manifold": 20.0})


def boot():
    """Straight plug boot, glued into the header on the bench. It does not go into the head: nothing to press."""
    w = H.FACE_W
    m = H.turned([(0, 0.4), (4.1, 0.4), (4.5, 0.9), (4.5, w), (5.7, w + 0.05), (5.7, w + 1.6), (4.9, w + 2.4), (4.9, w + 5), (4.5, w + 5.5), (4.9, w + 6), (4.9, w + 8), (4.5, w + 8.5), (4.9, w + 9),
                  (4.9, w + 11), (4.5, w + 11.5), (4.5, w + 16.5), (3.7, w + 17.5), (0, w + 17.5)])
    return m.translate((*H.BOOT_UV, 0))


def headers():
    thru = lambda k, i: (k == 0 and i == 0) or (k == 3 and i == 1)  # noqa: E731
    seam = H.slab(H.flange_shape(-1.2), H.FACE_W - 0.4, H.FACE_W + 0.4)
    r = H.COL_R                                                                     # collar on the tail pipe: slides 4 mm over the collector's mouth, so it sits straight
    ring = H.turned([(r + 0.35, -4.5), (r + 1.85, -4.5), (r + 1.85, -3.1), (r + 3.05, -1.9), (r + 3.05, 1.9), (r + 0.4, 4.7), (r + 0.35, 4.7)])
    fill = H.frame(H.turned([(r - 1.0, -3.0), (r + 0.6, -3.0), (r + 0.6, 4.2), (r - 1.0, 4.2)]), H.OUTLET, H.F, H.CLAMP_EAR)
    collar = H.frame(ring, H.OUTLET, H.F, H.CLAMP_EAR) + fill.trim_by_plane(tuple(-H.UP_BUNDLE), float(-H.OUTLET @ H.UP_BUNDLE))
    for bank in "AB":
        f = (lambda m: m) if bank == "A" else H.other_bank
        sg = -1 if bank == "A" else 1
        off, order = (0, sg * h, -h), 10
        m, holes, s16 = [H.face_plate(bank)], [], []                               # flat in the plate's own frame, turned into place at the end
        for k in range(4):
            at = lambda q: q.translate((H.XA[k], 0, 0))  # noqa: B023,E731
            m += [at(H.elbow(bank)), at(seam)]
            holes.append(at(H.cyl(4.82, -1, H.FACE_W + 1, *H.BOOT_UV)))
            for i, (u, v) in enumerate(H.BOLTS):
                if thru(k, i):
                    s16.append(H.port(H.screw(16.0).translate((u, v, H.OUT_W)), k))
                    holes.append(at(H.cyl(2.07, -1, H.OUT_W + 1, u, v)))
                else:
                    m.append(at(H.screw(8.0).translate((u, v, H.OUT_W)) + H.cyl(2.1, 0.6, H.OUT_W + 0.4, u, v)))
        m = one(H.add(*m) - H.add(*holes)).simplify(0.002).transform(np.c_[H.U_, H.V_, H.N_, H.P0])
        put(f"header_flange_{bank}", f(m), DARK, "E7" + bank, f"header flange, 4 bends, bank {bank}", off, order=order, way=off, layer=0.16, note="flat back down")
        put(f"header_pipes_{bank}", f(H.bundle(bank)[0]), DARK, "E8" + bank, f"4 pipes in one piece, bank {bank}", np.array([1, sg * -1, 1]) * H.UP_BUNDLE, order=order, way=off, layer=0.16,
            infill=10, brim=8, note="stands on its round mouth, 211 mm tall", press={"header_flange": 1.0})
        t = H.add(H.tail(), collar)
        x = H.tail_path()[1]
        put(f"tail_pipe_{bank}", f(t), DARK, "E9" + bank, f"tail pipe, bank {bank}", np.array([1, sg * -1, 1]) * -x, order=order, way=off, layer=0.16, walls=4, infill=0, brim=4,
            note="stands on its open end")
        for k in range(4):
            put(f"plug_boot_{bank}{k + 1}", f(H.port(boot(), k)), BLACK, "E10", "spark plug boot", off, qty=8 if bank + str(k) == "A0" else 0, order=order, way=off, infill=30, brim=3, file="plug_boot",
                note="thin end up")
        real(f"header_screws_{bank}", f(H.add(*s16)), "M3 x 16", 2, order + 1, off, {"header_flange": 1.0, "head_": 1.0})


def front():
    X = (1, 0, 0)
    hw = F.hardware()
    m = F.cover() + hw["front_m3"] + F.union([F.rod(1.9, t - 8.7, t + 0.3, y, z) for y, z, t in F.FLANGE_BOLTS + F.FACE_BOLTS])
    n2 = np.asarray(F.FILL_DIR) / np.linalg.norm(F.FILL_DIR)
    m += hw["front_plug"] + F.rod_dir(3.0, np.asarray(F.FILL_AT) + n2 * 2.0, n2, 11)
    m += F.rod(34.6, 141.0, X_BACK - 0.05, seg=200) - F.rod(28.2, 140, 150, seg=200)          # the standing rim is glued on this ring
    put("front_cover_e", m, SILVER, "E11", "front cover with pump", X, brim=4, infill=10, note="flat back down; tree supports from the bed only, in the hollow at the back", press={"front_magnets": 1.0})
    real("front_magnets", hw["front_magnets"], "magnet 6 x 3", 3, 10, X, {"front_cover_e": 1.0})
    real("front_pegs", hw["front_pegs"], "M3 x 8, from behind", 2, 10, X)
    put("pump_neck", F.neck_placed(F.neck()), SILVER, "E12", "pump neck", np.asarray(F.NECK_DIR) * -1.0, brim=3, note="open end down")
    y, z = F.ALT[:2]
    a = F.stator().trim_by_plane((1, 0, 0), F.X_ALT1 + 0.05) + F.windings() + (F.rod(22.0, 134.0, 135.2, y, z) - F.rod(12.6, 133, 136, y, z))
    put("alternator_inside", a, BLACK, "E13", "alternator, black inside", X, note="flat back down")
    lug = [F.polar(F.ALT, F.ALT_LUG_R, k) for k in F.ALT_LUGS]
    a = F.alternator_front() + hw["front_alt_screws"].trim_by_plane((1, 0, 0), F.X_ALT2 + 0.05) + F.union([F.rod(1.95, F.X_ALT2, F.X_ALT2 + 7.3, *q) for q in lug])
    put("alternator_front", a, SILVER, "E14", "alternator, front", X, note="flat edge down")
    # belt, 4 pulleys and the damper's rim: one piece that stands still. Only the hub in the middle turns
    d = F.damper()
    m = [(d - F.rod(GAP_R[1], 100, 200, seg=200)).trim_by_plane((1, 0, 0), X_BACK)]
    for p, g in ((F.ALT, True), (F.IDLER_R, True), (F.PUMP, False), (F.IDLER_L, False)):
        m += [F.at(F.pulley(g), p), F.rod(7.7, F.X_NOSE + 0.1, F.X_BELT + 2.6, p[0], p[1])]
    m.append(hw["front_m6"].trim_by_plane((1, 0, 0), F.X_BELT + 2.4))
    band = F.belt_line(1.1)[3] - F.belt_line(-1.1)[3]
    m.append(F.slab(band, X_BACK, F.X_BELT + F.BELT_W / 2) - F.rod(GAP_R[1], 100, 200))
    put("belt_drive", F.union(m), BLACK, "E15", "belt, pulleys and rim in one piece", X, order=12, brim=3, walls=4, note="flat back down; stands still")
    hub = (d ^ F.rod(GAP_R[0], 100, 200, seg=200)) + F.hex_bolt6(F.X_HUB, 10, 18) + F.rod(3.0, F.X_HUB - 8.5, F.X_HUB + 0.5)
    flat = F.P.SHAFT_D / 2 - F.P.SHAFT_FLAT_DEPTH + 0.15                            # plain D hole, no ribs (D140): printed about 0.3 too small it is a hand fit
    hub -= F.rod(4.25, F.XD - 1, F.X_SHAFT, seg=128) - F.box(F.XD - 2, F.X_SHAFT + 1, -9, 9, flat, 9)
    put("turning_hub", hub.rotate((-F.P.THROW_PIN_A[0], 0, 0)), BLACK, "E16", "hub that turns", X, order=20, turns=True, walls=4, press={"main_shaft": 14.0}, note="flat back down")


def body():
    v = B.VC
    c = B.valve_cover() + B.cover_screws() + T.union([T.cyl(1.9, v["z0"], v["seat"] + 0.4, x, y) for x, y in B.cover_bolts()])
    c += B.oil_cap() + T.cyl(6.5, v["z1"] - 1, v["z1"] + 1.4 + B.PEG[1] + 0.2, *B.CAP_AT)
    c = c.trim_by_plane((0, 0, 1), v["z0"])                                          # the bolts end flush: it stands flat on the bed
    for b, sg in (("A", -1), ("B", 1)):
        w = (0, sg * h, h)
        put(f"cover_rail_{b}", B.bank(B.cover_rail(), b), SILVER, "E17", "cover rail", [-q for q in w], qty=2 if b == "A" else 0, order=20, way=w, file="cover_rail", note="4 magnet holes up")
        put(f"valve_cover_{b}", B.bank(c, b), BLACK, "E18" + b, f"valve cover, bank {b}", w, order=20, way=w, note="flat side down")
    k = B.skirt() + T.union([T.frame(T.screw(8.0) + T.cyl(1.9, -8.7, 0.4), (x, B.SK["seat"], B.SK["bolt_z"]), (0, 1, 0)) for x in B.SKIRT_BOLTS])
    k += T.union([T.frame(B.core_plug() + T.cyl(7.3, 0, 1.6), (x, B.PLUG["floor"], B.PLUG["z"]), (0, 1, 0)) for x in B.PLUGS])
    for x in B.SKIRT_BOLTS:                                                          # a 45 degree wedge under each head: nothing starts in mid-air
        at = lambda q: T.frame(q, (x, B.SK["seat"], B.SK["bolt_z"]), (0, 1, 0))  # noqa: B023,E731
        w = at(T.cyl(2.6, 0, 2.7)) + at(T.cyl(2.6, -0.3, 0.05)).translate((0, 0, -2.7))
        k += w.hull().trim_by_plane((0, 0, -1), -(B.SK["bolt_z"] - 1.7))
    for b in "AB":
        m = k if b == "B" else k.rotate((0, 0, 180))
        put(f"side_cover_{b}", m, BLACK, "E19", "side cover", (0, 0, 1), qty=2 if b == "A" else 0, order=5, way=(0, -1 if b == "A" else 1, 0), file="side_cover", note="foot down; both sides are the same part")
    a, e = B.bell_screws()
    q, w0, back = B.BELL, B.BELL["depth"], (-1, 0, 0)
    r = B.bell_ring() + e + T.union([T.cyl(1.9, 0, q["ear_seat"] + 0.4, x, y) for x, y in B.bell_ears()])
    put("bell_ring", B.rear(r), SILVER, "E20", "back cover, ring", back, order=31, way=back, note="flange down")
    m = B.bell_cover() + a + T.union([T.cyl(1.9, w0, w0 + q["seat"] + 0.4, x, y) for x, y in B.bell_bolts()])
    m += T.cyl(q["open_r"] + 0.8, w0, w0 + 4.4, n=128) + T.cyl(11.0, w0 + 4, w0 + 6.0, n=96)
    m += T.union([T.screw(3.0).translate((16.6 * math.cos(t), 16.6 * math.sin(t), w0 + 4.4)) for t in np.radians(np.arange(0, 360, 60))])
    m -= T.cyl(7.0, w0 - 1, w0 + 2.6, n=64)                                         # room for the end of the crank
    m = m.trim_by_plane((0, 0, 1), w0)
    put("bell_cover", B.rear(m), SILVER, "E21", "back cover, plate", back, order=31, way=back, note="flat side down")


def work(step):
    globals()[step]()
    return PARTS


def check():
    import check_looks as CL
    d = json.load(open(os.path.join(OUT, "easy.json")))
    CL.sets = lambda only: [("easy", d)]
    sys.argv = ["check_looks.py", "--engine1"]
    return CL.main()


if __name__ == "__main__":
    if "--check" in ARGS:
        sys.exit(check())
    for d in ("asm", "print"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
        for f in os.listdir(os.path.join(OUT, d)):
            os.remove(os.path.join(OUT, d, f))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:                                              # four sets, four cores
        for got in ex.map(work, ("intake", "headers", "front", "body")):
            PARTS.extend(got)
    gone = ["intake_lid", "intake_base", "throttle", "header_", "collector", "boot", "front_cover", "damper", "accessory", "alternator", "valve_cover", "oil_cap", "bellhousing"]
    with open(os.path.join(OUT, "easy.json"), "w") as f:
        json.dump(dict(replaces=gone, parts=PARTS), f, indent=1)
    print(sum(p["qty"] for p in PARTS if p["print"]), "printed pieces,", sum(p["qty"] for p in PARTS if p["mat"] == "steel"), "bought pieces")
