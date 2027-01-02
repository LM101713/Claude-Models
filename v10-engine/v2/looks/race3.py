"""The STOCK CAR top and front for the easy look (D142). Same few pieces, one colour each, no paint.

    python3.13 v2/looks/race3.py            # build: race/asm, race/print, race/race.json (headers and body still come from easy3.py)
    python3.13 v2/looks/race3.py --draft    # coarse castings, for a quick look
    python3.13 v2/looks/race3.py --check    # overlaps, turning gap and build order on engine #1

Top: the air goes in from above, in the middle. One cast intake with a square flange in the middle and 8 runners that
spread out to the heads, a throttle body with 4 round holes, and the big round air cleaner. One M3 x 16 screw under the
wing nut holds the whole air cleaner, as on the real thing.
Front: flat race cover, small toothed belts, oil pump low on the side with its three hoses.
Everything sits on the spots of the parts it replaces: heads' pockets, 3 magnets and 2 screw heads of the front cover,
D end of the main shaft. Lengths in mm, engine frame (+X front, +Z up).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path[:0] = [HERE]
import numpy as np  # noqa: E402

import easy3 as E  # noqa: E402

I, F, H, T = E.I, E.F, E.H, E.T
SILVER, BLACK, DARK, RED = E.SILVER, E.BLACK, E.DARK, "red"
E.MAT[RED] = "petg_red"
E.OUT = os.path.join(HERE, "race")
DRAFT = "--draft" in ARGS
R2 = I.R2
cyl, turned, join, box = I.cyl, I.turned, I.join, I.box
put, real = E.put, E.real


def put_as(*a, **k):
    """easy3.put, with this set's folder in the register."""
    put(*a, **k)
    E.PARTS[-1]["file"] = E.PARTS[-1]["file"].replace("/easy/", "/race/")


def real_as(*a, **k):
    real(*a, **k)
    E.PARTS[-1]["file"] = E.PARTS[-1]["file"].replace("/easy/", "/race/")


# ---------------------------------------------------------------------------
# top: numbers
# ---------------------------------------------------------------------------
Z_PAD = 147.0                          # top of the square flange = underside of the throttle body
PAD = (31.5, 30.0)                     # its half sizes
PAD_T = 5.0
PAD_BOLT = (26.0, 24.5)
PLEN = (27.0, 24.0, 9.0)               # plenum under it: half sizes, corner
PORTS = I.CYL["B"]                     # bank A is bank B turned half round about the middle: the same picture
# one runner: where it leaves the plenum, which way, how far it holds that way
START = {0: ((17.0, 10.0), (0.93, 0.37), 34.0), 1: ((8.5, 14.0), (0.42, 0.91), 12.0), 2: ((-8.5, 14.0), (-0.34, 0.94), 12.0), 3: ((-17.0, 10.0), (-0.93, 0.37), 31.0)}
PORT_Y = 47.0                          # the runner goes straight into the head from here ...
LEAD = {0: 27.0, 1: 16.0, 2: 16.0, 3: 27.0}                # ... and has turned this long before
RUN_Z = (129.5, 130.0, 122.5, 106.5)   # height of its middle (Bezier points)
RUN_A, RUN_B = (10.2, 13.2), (10.2, 9.8)                   # half width, half height: plenum, head
WEB = 3.4


def bez(c, t):
    c = np.asarray(c, float)
    t = t[:, None]
    return (1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1] + 3 * (1 - t) * t ** 2 * c[2] + t ** 3 * c[3]


def runner(gr, k):
    """Field of one runner: round on top, a 45 degree V underneath, a thin web down to the bed. So it prints without supports."""
    p0, d, ln = START[k]
    p3 = np.array([PORTS[k], PORT_Y])
    d = np.asarray(d) / np.hypot(*d)
    p = bez([p0, np.asarray(p0) + ln * d, p3 - (0, LEAD[k]), p3], np.linspace(0, 1, 260))
    z = bez([[v] for v in RUN_Z], np.linspace(0, 1, 260))[:, 0]
    s = np.linspace(0, 1, 260)
    g, gz = p[-1] - p[-2], z[-1] - z[-2]                                          # straight on, into the head
    e = np.linspace(0, 16.0, 30)[1:, None] / np.hypot(*g)
    p, z, s = np.vstack([p, p3 + e * g]), np.r_[z, z[-1] + e[:, 0] * gz], np.r_[s, np.ones(len(e))]
    tg = np.gradient(p, axis=0)
    tl = np.hypot(tg[:, 0], tg[:, 1])
    slope = np.gradient(z) / tl
    from scipy.spatial import cKDTree
    X, Y = np.meshgrid(gr.x[:, 0, 0], gr.y[0, :, 0], indexing="ij")
    w, i = cKDTree(p).query(np.c_[X.ravel(), Y.ravel()])
    i = i.reshape(X.shape)[:, :, None]
    w = w.reshape(X.shape)[:, :, None].astype(np.float32)
    a, b = np.interp(s[i], [0, 1], RUN_A).astype(np.float32), np.interp(s[i], [0, 1], RUN_B).astype(np.float32)
    c = np.cos(np.arctan(slope[i])).astype(np.float32)
    dz = (gr.z - z[i].astype(np.float32)) * c
    sec = I.rrect(w, dz, a, b, 8.0)
    vee = (w - a - dz - 1.0) * R2                                                  # narrows from 1 mm below the middle
    f = I.r_inter(sec, vee, 2.0)
    web = np.maximum(w - WEB, dz)
    return np.maximum(I.r_union(f, web, 2.0), gr.y - 62.0)


def flange_bolts():
    """(x, z') on one flange of bank B: one in every gap, one at each end."""
    x = PORTS
    return [(x[0] + 19.5, 98.5)] + [(v - 25.0, 113.5) for v in x[:3]] + [(x[3] - 19.5, 98.5)]


def half_casting(h):
    """Bank B's side of the intake with the plenum."""
    gr = I.Grid((-105, -6, I.BED - 3), (109, 72, Z_PAD + 2), h)
    x, y, z = gr.x, gr.y, gr.z
    zb, yb = (z + y) * R2, (z - y) * R2
    # plenum, its keel, the square flange with a 45 degree underside
    w = I.rrect(x, y, *PLEN)
    keel = np.maximum(np.abs(y) - np.maximum(z - 104.0, 0) - 9.0, np.abs(x) - np.maximum(z - 104.0, 0) - 14.0) * R2
    f = I.r_inter(w, keel, 4.0)
    for k in range(4):
        f = I.r_union(f, runner(gr, k), 4.5)
    pad = I.rrect(x, y, *PAD, 5.0)
    pad = np.maximum(pad + np.maximum(Z_PAD - PAD_T - z, 0) * 1.0, -(z - Z_PAD + 16.0))
    f = I.r_union(f, pad, 1.5)
    for sx in (-1, 1):                                                              # round bosses under the 4 screws
        b = np.sqrt((x - sx * PAD_BOLT[0]) ** 2 + (y - PAD_BOLT[1]) ** 2) - 5.2 + 0.6 * np.maximum(Z_PAD - 8.0 - z, 0)
        f = I.r_union(f, np.maximum(b, z - Z_PAD), 2.0)
    # the flange on the head: feet round the ports, a strip, ears for the bolts (as on the first intake)
    dx = I.nearest(x, PORTS)
    feet = I.rrect(dx, zb - 107.3, 18.2, 14.2, 6.5)
    strip = I.rrect(x - (PORTS[0] + PORTS[3]) / 2, zb - 92.0, (PORTS[0] - PORTS[3]) / 2 + 20.0, 10.5, 4.0)
    ears = np.minimum.reduce([I.disc(x - a, zb - b, 5.6) for a, b in flange_bolts()])
    out = I.r_union(I.r_union(feet, strip, 5.0), ears, 5.0)
    f = I.r_union(f, np.maximum(I.r_inter(out, yb - I.FL_Y, 0.9), 34.0 - yb), 3.5)
    boss = np.minimum.reduce([I.disc(x - a, zb - b, 4.3) for a, b in flange_bolts()])
    f = I.r_union(f, np.maximum(I.r_inter(boss, yb - I.FL_SCREW_H, 0.6), 38.0 - yb), 1.8)
    seat = np.maximum(I.r_inter(I.disc(dx, yb - I.INJ_Y, 6.4), zb - I.INJ_SEAT, 0.6), 108.0 - zb)
    f = I.r_union(f, seat, 4.0)
    return gr.solid(np.maximum(f, z - Z_PAD), 0.012) ^ box(-200, 200, 0, 200, 0, Z_PAD)


def manifold():
    m = half_casting(0.9 if DRAFT else 0.5)
    m += m.rotate((0, 0, 180))
    m -= box(-200, 200, -100, 100, 0, I.BED)
    m -= I.head_room()
    m += I.plugs()
    e = (I.BED - I.FL_Y / R2) + (I.FL_T + I.GAP) / R2 - 0.7                           # 0.6 mm step at the feet: first-layer squish cannot lift it
    m -= join([box(-200, 200, e, e + 9, I.BED - 1, I.BED + 0.6), box(-200, 200, -e - 9, -e, I.BED - 1, I.BED + 0.6)]) - I.plugs()
    cut = [cyl(I.PILOT / 2, Z_PAD - 9.0, Z_PAD + 1, sx * PAD_BOLT[0], sy * PAD_BOLT[1], seg=32) for sx in (-1, 1) for sy in (-1, 1)]
    r, up = I.INJ_NOSE / 2 + 0.2, lambda x, y, z: I.frame((x, y, z), (1, 0, 0), (0, 0, -1), (0, 1, 0))
    hole = turned([(0, -I.INJ_L - 0.8), (r, -I.INJ_L - 0.8), (r, -I.INJ_CONE - 0.1), (r + I.INJ_CONE + 0.1, 0), (6.3, 0), (6.3, 16.0), (0, 16.0)], 64)
    heads = []
    for s in "AB":
        cut += [I.on_bank(hole.translate((x, I.INJ_Y, I.INJ_SEAT)), s) for x in I.CYL[s]]
        for x, z in flange_bolts():
            b = I.screw(3.0, 3.0) + cyl(1.9, -3.0, 0.3)
            b = I.on_bank(b.transform(up(x, I.FL_SCREW_H, z)), "B")
            heads.append(b if s == "B" else b.rotate((0, 0, 180)))
    return m - join(cut) + join(heads)


def valley():
    """Flat black cover that lies in the V."""
    hw = I.VC_Z - I.V0 - 0.3
    m = I.CrossSection([[(-hw, I.VC_Z), (-(hw - I.VC_T), I.VC_Z - I.VC_T), (hw - I.VC_T, I.VC_Z - I.VC_T), (hw, I.VC_Z)]])
    x0, x1 = I.VC_X
    m = m.extrude(x1 - x0).transform(I.frame((x0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    zt = I.V0 + 4.6
    ht = zt - I.V0 - 0.5
    w = I.CrossSection([[(-hw + 0.5, I.VC_Z - 0.5), (-ht, zt), (ht, zt), (hw - 0.5, I.VC_Z - 0.5)]]).extrude(2.6)
    return m + w.transform(I.frame((x1 - 2.6, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))


# ---------------------------------------------------------------------------
# throttle body, 4 holes; origin = middle of the square flange
# ---------------------------------------------------------------------------
BORE, BORE_AT = 8.9, (12.0, 11.2)
Z_SHOULDER = 16.0                      # the air cleaner's base sits here
NECK_R, NECK_H = 26.9, 5.0
POST_R = 4.6
SCREW_M = [(sx * PAD_BOLT[0], sy * PAD_BOLT[1]) for sx in (-1, 1) for sy in (-1, 1)]
BASE_T, FILT_H, AIR_R = 2.4, 28.0, 70.0
LID_Z = Z_SHOULDER + BASE_T + FILT_H   # underside of the lid


def throttle_body():
    m = I.plate(2 * PAD[0] - 1.0, 2 * PAD[1] - 1.0, 5.0, 0.05, 4.2, 0.7)
    m += I.plate(46.0, 43.0, 5.0, 2.0, Z_SHOULDER, 0.1)
    for sx in (-1, 1):                                                              # two bowls front and rear: round ribs on the block
        m += I.plate(8.0, 30.0, 3.0, 2.0, Z_SHOULDER - 3.0, 1.0).translate((sx * 23.0, 0, 0))
    m += cyl(18.0, 8.0, Z_SHOULDER - 1.0, r2=25.0) + cyl(29.0, Z_SHOULDER - 2.0, Z_SHOULDER, seg=160)          # round shelf for the air cleaner
    m += I.Manifold.batch_hull([cyl(20.5, 5.0, 5.5, seg=160), cyl(29.0, Z_SHOULDER - 2.0, Z_SHOULDER - 1.9, seg=160)])
    m += turned([(0, Z_SHOULDER - 1), (NECK_R, Z_SHOULDER - 1), (NECK_R, Z_SHOULDER + NECK_H - 0.8), (NECK_R - 0.8, Z_SHOULDER + NECK_H), (0, Z_SHOULDER + NECK_H)], 160)
    m -= turned([(0, Z_SHOULDER - 1.0), (NECK_R - 4.5, Z_SHOULDER - 1.0), (NECK_R - 2.4, Z_SHOULDER + NECK_H + 0.1), (0, Z_SHOULDER + NECK_H + 0.1)], 160)
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = (sx * BORE_AT[0], sy * BORE_AT[1])
            m -= turned([(0, 4.0), (BORE, 4.0), (BORE, Z_SHOULDER - 3.5), (BORE + 1.2, Z_SHOULDER - 1.4), (BORE + 1.6, Z_SHOULDER - 0.9), (0, Z_SHOULDER - 0.9)], 96).translate((*a, 0))
            m += cyl(BORE - 0.5, 3.8, 4.6, *a)                                      # closed throttle plates
    for sx in (-1, 1):                                                              # their shafts
        m += (cyl(1.5, -24.0, 24.0, seg=32).rotate((90, 0, 0)).translate((sx * BORE_AT[0], 0, 4.8)))
    m += cyl(POST_R, 3.5, LID_Z - 0.8, seg=64)                                      # middle post: the wing nut's screw ends in it
    m -= cyl(I.PILOT / 2, LID_Z - 14.0, LID_Z + 1, seg=32)
    # left: throttle lever on its shaft. right: the position sensor
    lever = I.Manifold.batch_hull([cyl(6.5, 0, 3.0, 0, 9.5, seg=64), cyl(3.0, 0, 3.0, 9.5, 4.0, seg=48), box(-6.0, 6.0, 2.0, 3.0, 0, 3.0)])
    lever += cyl(2.6, 0, 4.8, 0, 9.5, seg=48) + cyl(1.6, 0, 4.6, 9.2, 4.4, seg=32)
    m += lever.transform(I.frame((BORE_AT[0], 21.0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    sens = I.plate(15.0, 7.0, 1.6, 2.0, 13.0, 1.0) + box(-3.5, 3.5, -5.6, 0, 2.0, 9.0)
    m += sens.translate((BORE_AT[0], -24.2, 0))
    for x, y in SCREW_M:                                                            # room for the 4 heads, 3.5 mm of metal under them
        m -= cyl(3.5, 3.5, 9.5, x, y, seg=48) + cyl(I.CLEAR / 2, -1, 9, x, y, seg=40)
        m -= I.Manifold.batch_hull([cyl(3.5, 3.5, 9.5, x + d * np.sign(x), y + d * np.sign(y), seg=48) for d in (0, 9)])
    return m


def air_base():
    """Black dish: sits on the throttle body's shelf, its ring keeps the filter in the middle."""
    t, r = BASE_T, AIR_R
    i = NECK_R + 0.35
    return turned([(i, 0), (r - 1.2, 0), (r, 1.2), (r, 4.6), (r - 0.5, 5.1), (r - 1.1, 5.1), (r - 1.6, 4.6), (r - 1.6, t + 0.6), (r - 2.2, t),
                   (FILT_I - 0.4, t), (FILT_I - 0.4, t + 2.4), (FILT_I - 0.9, t + 2.9), (FILT_I - 2.0, t + 2.9), (FILT_I - 2.0, t), (i + 2.0, t), (i + 2.0, t + 0.9), (i, t + 0.9)], 240)


FILT_I, FILT_O = 56.5, 65.0


def air_filter():
    """Red pleated ring between two smooth edges; a low rib on top finds the groove in the lid."""
    n, hh = 90, FILT_H
    a = np.linspace(0, 2 * np.pi, n * 2, endpoint=False)
    r = np.where(np.arange(n * 2) % 2 == 0, FILT_O - 0.6, FILT_O - 3.4)
    pleat = I.CrossSection([np.c_[r * np.cos(a), r * np.sin(a)]]).extrude(hh - 2.0).translate((0, 0, 1.0))
    e = FILT_O
    rim = turned([(0, 0), (e, 0), (e, 2.6), (e - 3.6, 6.2), (0, 6.2)], 240) + turned([(0, hh - 6.2), (e - 3.6, hh - 6.2), (e, hh - 2.6), (e, hh), (0, hh)], 240)
    rib = turned([(FILT_I + 1.6, hh - 0.5), (FILT_I + 4.0, hh - 0.5), (FILT_I + 4.0, hh + 1.0), (FILT_I + 1.6, hh + 1.0)], 240)
    return pleat + rim + rib - cyl(FILT_I, -1, hh + 5, seg=240)


def air_lid():
    """Silver lid: flat rings with 45 degree steps (no stairs on a dome), groove underneath for the filter's rib."""
    r = AIR_R + 0.5
    m = turned([(0, 0), (r - 0.8, 0), (r, 0.8), (r, 2.0), (r - 1.2, 3.2), (r - 11.0, 3.2), (r - 12.6, 4.8), (27.0, 4.8), (25.4, 3.2), (11.0, 3.2), (9.4, 4.8), (0, 4.8)], 240)
    m -= turned([(FILT_I + 1.2, -1), (FILT_I + 4.4, -1), (FILT_I + 4.4, 1.4), (FILT_I + 1.2, 1.4)], 240)
    for q in (35.0, 51.0):                                                          # two fine turned lines
        m -= turned([(q - 0.4, 5.0), (q, 4.2), (q + 0.4, 5.0)], 240)
    return m - cyl(I.CLEAR / 2, -1, 9, seg=40)


def wing_nut():
    m = turned([(0, 0), (6.4, 0), (6.4, 1.4), (4.9, 3.0), (4.5, 8.0), (4.0, 8.6), (0, 8.6)], 64)
    for s in (-1, 1):
        m += I.Manifold.batch_hull([cyl(1.5, -1.4, 1.4, s * 3.0, 2.0, seg=40), cyl(1.5, -1.4, 1.4, s * 3.0, 6.5, seg=40), cyl(2.6, -1.3, 1.3, s * 9.2, 9.6, seg=48)]).rotate((90, 0, 0))
    m = m.trim_by_plane((0, 0, 1), 0)
    return m - cyl(I.CLEAR / 2, -1, 20, seg=40) - cyl(2.95, 4.0, 20, seg=48)


def top():
    up = (0, 0, 1)
    E.PARTS.clear()
    put_as("valley_cover", valley(), BLACK, "E1", "valley cover", (0, 0, -1), order=10, way=up, note="lies loose in the V")
    put_as("manifold", manifold(), SILVER, "R2", "intake with 8 pipes", up, order=20, way=up, infill=10, brim=4, note="as it sits on the engine")
    at = lambda m, z=0.0: m.translate((0, 0, Z_PAD + z))  # noqa: E731
    put_as("throttle_body4", at(throttle_body()), SILVER, "R3", "throttle body, 4 holes", up, order=22, way=up, note="square flange down")
    real_as("throttle_screws", join([at(I.screw(3.0, 8.0).translate((x, y, 3.52))) for x, y in SCREW_M]), "M3 x 8", 4, 23, up, {"manifold": 30.0})
    put_as("air_base", at(air_base(), Z_SHOULDER + 0.03), BLACK, "R4", "air cleaner, bottom", up, order=24, way=up, note="flat side down")
    put_as("air_filter", at(air_filter(), Z_SHOULDER + BASE_T + 0.06), RED, "R5", "air cleaner, red filter", up, order=25, way=up, walls=3, infill=10, note="the thin rib is on top")
    put_as("air_lid", at(air_lid(), LID_Z + 0.09), SILVER, "R6", "air cleaner, lid", up, order=26, way=up, note="flat side down, ironing on")
    put_as("wing_nut", at(wing_nut(), LID_Z + 4.9), BLACK, "R7", "wing nut", up, order=27, way=up, walls=4, infill=40, brim=3, note="flat side down")
    real_as("wing_screw", at(I.screw(3.0, 16.0).translate((0, 0, LID_Z + 4.9 + 4.02))), "M3 x 16", 1, 28, up, {"throttle_body4": 20.0})
    inj = I.injector()
    for s in "AB":
        c = join([inj.translate((x, I.INJ_Y, I.INJ_SEAT + 0.05)) for x in I.CYL[s]] +
                 [cyl(I.RAIL_D / 2, *I.RAIL_X, seg=96).rotate((0, 90, 0)).translate((0, I.INJ_Y, I.RAIL_Z))] +
                 [cyl(4.4, x - 3.9, x + 3.9, seg=96).rotate((0, 90, 0)).translate((0, I.INJ_Y, I.RAIL_Z)) for x in I.CYL[s]])
        c ^= box(-200, 200, -100, I.INJ_Y + 2.6, 0, 300)
        sg = -1 if s == "A" else 1
        put_as(f"fuel_rail_{s}", I.on_bank(c, s), BLACK, "E3" + s, "fuel rail with 4 injectors", (0, sg * R2, -R2), order=21, way=(0, sg * R2, R2), infill=30, brim=3,
               note="lies on its flat side", press={"manifold": 5.0})
    return list(E.PARTS)


def nose():
    import race3_front as N
    E.PARTS.clear()
    N.build(put_as, real_as, E, DRAFT)
    return list(E.PARTS)


def work(k):
    return dict(top=top, nose=nose)[k]()


REST = ("E7", "E8", "E9", "E10", "E17", "E18", "E19", "E20", "E21")                      # headers, valve covers, side and back covers: the easy set's parts


def check(only_race=False):
    """Overlaps, gaps to what turns, and the way on, on engine #1."""
    import check_looks as CL
    d = json.load(open(os.path.join(E.OUT, "race.json")))
    CL.sets = lambda only: [("race", d)]
    sys.argv = ["check_looks.py", "--engine1"]
    return CL.main()


if __name__ == "__main__":
    if "--check" in ARGS:
        sys.exit(check())
    easy = json.load(open(os.path.join(HERE, "easy", "easy.json")))                      # build easy3.py first
    for d in ("asm", "print"):
        os.makedirs(os.path.join(E.OUT, d), exist_ok=True)
        for f in os.listdir(os.path.join(E.OUT, d)):
            os.remove(os.path.join(E.OUT, d, f))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as ex:
        got = [p for g in ex.map(work, ("top", "nose")) for p in g]
    keep = [p for p in easy["parts"] if p.get("partno", "").rstrip("AB") in REST or p["name"].startswith("header_screws")]
    for p in keep:
        p["from_easy"] = True
    with open(os.path.join(E.OUT, "race.json"), "w") as f:
        json.dump(dict(replaces=easy["replaces"], parts=got + keep), f, indent=1)
    print(sum(p["qty"] for p in got if p["print"]), "new printed pieces,", sum(p["qty"] for p in got if p["mat"] == "steel"), "bought pieces; with headers and covers",
          sum(p["qty"] for p in got + keep if p["print"]), "printed,", sum(p["qty"] for p in got + keep if p["mat"] == "steel"), "bought")
