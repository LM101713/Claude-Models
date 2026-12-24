"""TICK concept renders. usage: python scenes.py <shot> <out.png> [scale] [samples]"""
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import blendlib as K
import plan_b as PB
from params import B

TH = B.STROKE / (B.HINGE[0] - B.PAD_X)


# =============================================================================== concept B, CALIBRE
def calibre(pos="FREE", pressed=False, explain=False, phase=0.0, deck=True, face=None):
    """product upright: x along the thumb edge, z up to the thumb, movement side facing -y"""
    ax = "Y"
    g = K.material("B_frame", K.COL["graphite"] if not explain else "3A3D43", 0.52, ax)
    m = K.material("B_touch", K.COL["graphite"] if not explain else "8E939B", 0.45, ax)
    w_ = K.material("B_wheel", K.COL["green"], 0.40, ax)
    s_ = K.material("B_spring", K.COL["graphite"] if not explain else K.COL["spring"], 0.45, ax)
    ch, dk = PB.frame()
    parts = {}
    body = K.prism("frame", dk, 0.0, B.T, g, b0=1.2, b1=1.6, seg=4, plan=True)
    cav = dk.buffer(30).difference(ch)
    # cut only inside the outline, and straight out through the thumb edge
    zone = unary_union([dk.buffer(-0.5), box(B.X_ROOT, 0, B.X_KEY + 0.55, 30)])
    cut2 = K.prism("cut2", cav.intersection(zone).buffer(-0.02, join_style=2).buffer(0.02, join_style=2), -2.0, PB.Z_DECK, None, plan=True)
    K.boolean(body, cut2)
    parts["frame"] = [body]
    if deck:
        t = K.text("TICK", 5.2, B.T - 0.5, B.T + 1, 0, -12.6, plan=True, flip=True, spacing=1.12)
        K.boolean(body, t)
        for x, r in ((-29.3, .55), (-24.3, .85), (-19.5, 1.2)):
            K.boolean(body, K.prism("dot", Point(x, 5.6).buffer(r, 16), B.T - 0.5, B.T + 1, None, plan=True))
    hub = K.lathe("hub", [(0, 0.0), (4.3, 0.0), (4.6, 0.3), (3.4, 2.6), (3.4, 11.6), (4.8, 14.0), (4.8, 14.6), (0, 14.6)], g, plan=True)
    pin = K.lathe("pin", [(0, 0.0), (2.9, 0.0), (3.1, 0.3), (2.4, 1.6), (2.4, 12.0), (3.1, 14.0), (3.1, 14.6), (0, 14.6)], g, center=B.HINGE, plan=True)
    parts["frame"] += [hub, pin]
    # wheel: ratchet tier + scalloped rim tier
    rim, rat = PB.wheel_parts(phase)
    low = K.prism("ratchet", rat, 0.0, 6.4, w_, b0=0.25, plan=True)
    up = K.prism("rim", rim, 5.0, 13.8, w_, plan=True)
    cone = K.lathe("cone", [(0, 5.4), (10.1, 5.4), (12.3, 7.4), (12.3, 12.9), (11.4, 13.8), (0, 13.8)], None, plan=True)
    K.boolean(up, cone, "INTERSECT")
    for o in (low, up):
        bore = K.lathe("bore", [(0, -1), (4.95, -1), (4.95, 0.35), (3.8, 2.6), (3.8, 11.6), (5.4, 14.2), (5.4, 15), (0, 15)], None, plan=True)
        K.boolean(o, bore)
    # index mark on the rim and shallow dish on the ratchet face
    a = math.radians(99) + phase
    dot = K.prism("mark", Point(7.0 * math.cos(a), 7.0 * math.sin(a)).buffer(0.8, 16), -1, 0.6, None, plan=True)
    K.boolean(low, dot)
    parts["wheel"] = [low, up]
    # slider
    sl, slab = PB.slider(pos)
    top, mid, foot = sl
    tp = K.prism("pad", top, 0.0, PB.Z_SLAB, m, b0=0.5, b1=0.5, plan=True)
    xm = (top.bounds[0] + top.bounds[2]) / 2
    for i in (-1, 0, 1):          # three grip cuts across the thumb face
        c = K.prism("grip", box(xm + i * 2.4 - 0.45, B.Y1 + 1.0, xm + i * 2.4 + 0.45, B.Y1 + 4), 1.6, PB.Z_SLAB - 1.6, None, plan=True)
        K.boolean(tp, c)
    pocket = PB.rnd(mid.buffer(-2.0), 1.2)
    md = K.prism("mid", mid.difference(pocket), 0.0, PB.Z_SLAB, m, b0=0.3, plan=True)
    ft = K.prism("foot", foot, 0.0, PB.Z_SLAB, m, b0=0.3, plan=True)
    sb = K.prism("slab", slab, PB.Z_ARCH, PB.Z_SLAB, m, plan=True)
    parts["slider"] = [tp, md, ft, sb]
    # key
    th = TH if pressed else 0.0
    kb, kf = PB.key(th)
    parts["key"] = [K.prism("key", kb, 0.0, 13.8, m, b0=0.4, b1=0.4, plan=True)]
    parts["springs"] = [K.prism("finger", kf, 0.05, B.FINGER_H, s_, b0=0.15, plan=True),
                        K.prism("return", PB.key_spring(th), 0.05, B.J_H - 1.2, s_, b0=0.15, plan=True),
                        K.prism("leaf", PB.leaf_poly(pos), 0.05, B.LEAF_H, s_, b0=0.15, plan=True)]
    if face is not None:                          # face = gap in front of the movement
        f = K.prism("face", PB.face(), -1.8, -0.02, K.material("B_face", K.COL["graphite"], 0.55, None), b0=0.7, seg=2, plan=True)
        for x, r in ((-29.3, .55), (-24.3, .85), (-19.5, 1.2)):
            K.boolean(f, K.prism("dot", Point(x, 5.2).buffer(r, 16), -3, -1.3, None, plan=True))
        K.boolean(f, K.text("TICK", 4.6, -3, -1.3, -24.6, -12.8, plan=True, spacing=1.12))
        K.move([f], (0, -face, 0))
        parts["face"] = [f]
    return parts


# =============================================================================== concept A, HALO
def squircle(a, b, n=3.4, k=160):
    f = lambda c, e: math.copysign(abs(c) ** e, c)
    return Polygon([(a * f(math.cos(t), 2 / n), b * f(math.sin(t), 2 / n)) for t in (2 * math.pi * i / k for i in range(k))])


def scallop(r, n, depth, land):
    p = 2 * math.pi / n
    hc = r * math.sin((p - land / r) / 2)
    rho = (hc * hc + depth * depth) / (2 * depth)
    dc = r * math.cos((p - land / r) / 2) - depth + rho
    w = Point(0, 0).buffer(r, 128)
    w = w.difference(unary_union([Point(dc * math.cos(i * p), dc * math.sin(i * p)).buffer(rho, 24) for i in range(n)]))
    return w.buffer(-0.25, 8).buffer(0.25, 8)


def spiral_spring(ro=15.5, ri=5.0, arms=2, w=3.0, turns=0.72):
    s = [Point(0, 0).buffer(ri, 48), Point(0, 0).buffer(ro + 2.2, 64).difference(Point(0, 0).buffer(ro - 0.4, 64))]
    for i in range(arms):
        a0 = 2 * math.pi * i / arms
        pts = []
        for j in range(61):
            f = j / 60
            r = ri - 1 + (ro + 1 - ri) * (0.12 + 0.88 * f if 0 < f < 1 else f)
            a = a0 + 2 * math.pi * turns * f
            pts.append((r * math.cos(a), r * math.sin(a)))
        s.append(LineString(pts).buffer(w / 2, 8))
    return unary_union(s)


def halo(explode=0.0):
    g, m, gr = K.material("A_g", K.COL["graphite"], 0.52), K.material("A_m", K.COL["mid"], 0.45), K.material("A_gr", K.COL["green"], 0.4)
    o = squircle(30, 22.5)
    base = K.prism("base", o, 0, 12.0, g, b0=1.6, b1=2.6, seg=6)
    K.boolean(base, K.lathe("w", [(0, 2.0), (20.2, 2.0), (20.2, 20), (0, 20)]))
    slot = Polygon([(0, 0)] + [(40 * math.sin(a), -40 * math.cos(a)) for a in np.linspace(-0.62, 0.62, 25)])
    K.boolean(base, K.prism("slot", slot, 4.2, 8.4))
    if explode:      # detent leaves inside the base
        for a in (0.0, math.pi):
            arc = LineString([(17.6 * math.cos(a + t), 17.6 * math.sin(a + t)) for t in np.linspace(0, 1.25, 30)]).buffer(0.5)
            post = Point(17.6 * math.cos(a), 17.6 * math.sin(a)).buffer(1.6)
            nose = Point(18.4 * math.cos(a + 1.22), 18.4 * math.sin(a + 1.22)).buffer(0.9)
            K.prism("leaf", unary_union([arc, post, nose]), 2.0, 9.0, g)
        K.lathe("boss", [(0, 2), (4.2, 2), (4.2, 5.5), (0, 5.5)], g)
    # sweep lever: ring with a tab through the front slot
    a = np.linspace(-0.23, 0.23, 15) + 0.24
    tab = Polygon([(17 * math.sin(t), -17 * math.cos(t)) for t in a] + [(26.4 * math.sin(t), -26.4 * math.cos(t)) for t in a[::-1]])
    tab = PB.rnd(tab, 0.8)
    lever = K.prism("lever", unary_union([Point(0, 0).buffer(19.6, 64).difference(Point(0, 0).buffer(15.4, 64)), tab]), 4.6, 8.0, gr, b0=0.5, b1=0.5)
    # detent ring
    rp = scallop(19.4, 32, 0.55, 1.5)
    ring = K.prism("ring", rp.difference(Point(0, 0).buffer(10.4, 64)), 8.6, 14.8, m)
    K.boolean(ring, K.lathe("c", [(0, 8.6), (19.5, 8.6), (19.5, 13.6), (18.4, 14.8), (12.4, 13.8), (0, 13.8)]), "INTERSECT")
    spring = K.prism("spring", spiral_spring(9.4 + 5.6, 5.0), 9.0, 10.2, gr) if explode else None
    dish = [(0, 11.0), (9.9, 11.0), (9.9, 14.6), (9.4, 15.2)] + [(9.0 * (1 - i / 10), 15.2 - 1.0 * (1 - (1 - i / 10) ** 2)) for i in range(11)]
    btn = K.lathe("button", dish, gr)
    if explode:
        K.move([lever], (0, 0, explode))
        K.move([spring], (0, 0, 2.0 * explode))
        K.move([ring], (0, 0, 3.2 * explode))
        K.move([btn], (0, 0, 4.4 * explode))
    return [x for x in bpy.data.objects if x.type == "MESH" and x.name != "bg"]


# =============================================================================== concept C, GATE
GATE_PTS = [(-19, 8.5), (-19, 0), (19, 0), (19, -8.5)]


def gate(explode=0.0, at=(19, 0)):
    g, m, gr = K.material("C_g", K.COL["graphite"], 0.52), K.material("C_m", K.COL["mid"], 0.45), K.material("C_gr", K.COL["green"], 0.4)
    o = box(-24, -10, 24, 10).buffer(9, 24)
    path = LineString(GATE_PTS)
    slot = path.buffer(4.0, 24)
    tray = K.prism("tray", o, 0, 4.4, g, b0=1.4, seg=4)
    K.boolean(tray, K.prism("p", path.buffer(6.8, 24), 1.8, 9))
    # gate plate: the track walls are cut into spring fingers
    fingers, slits = [], []
    core = o.buffer(-1.6)
    for i, x in enumerate((-10.5, 0.0, 10.5)):
        for s in (1, -1):
            tip = (x, s * 3.25)
            fingers.append(Point(tip[0], s * 4.35).buffer(1.15, 16))
            slits.append(LineString([(x + 2.2, s * 3.4), (x + 2.2, s * 6.4), (x - 9.0, s * 6.4)]).buffer(0.55, 8))
    plate = unary_union([core.difference(slot)] + fingers).difference(unary_union(slits))
    plate = K.prism("plate", plate, 4.6, 9.0, gr)
    lid = K.prism("lid", o, 9.2, 12.4, g, b1=2.0, seg=6)
    K.boolean(lid, K.prism("s", slot, 5, 20))
    K.boolean(lid, K.prism("s2", path.buffer(4.0 + 0.9, 24), 11.7, 20))
    if not explode:
        seam = K.prism("mid", o, 4.3, 9.0, g)
        K.boolean(seam, K.prism("s", slot, 0, 20))
    x, y = at
    kn = affinity.translate(scallop(8.0, 8, 0.75, 2.6), x, y)
    knob = K.prism("knob", kn, 12.9, 18.4, m)
    prof = [(0, 12.9), (7.3, 12.9), (8.0, 13.6), (8.0, 17.4), (7.0, 18.4)] + [(6.4 * (1 - i / 10), 18.4 - 1.1 * (1 - (1 - i / 10) ** 2)) for i in range(11)]
    K.boolean(knob, K.lathe("c", prof, center=at), "INTERSECT")
    post = K.lathe("post", [(0, 2.2), (6.2, 2.2), (6.2, 4.2), (3.0, 4.2), (3.0, 13.2), (0, 13.2)], m, center=at)
    if explode:
        K.move([plate], (0, 0, explode))
        K.move([lid], (0, 0, 2.1 * explode))
        K.move([knob, post], (0, 0, 3.4 * explode))
    return


# =============================================================================== shots
def upright_to_floor():
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name != "bg":
            o.location.z += -B.Y0


def shot(name, out, scale=1.0, samples=72):
    K.reset()
    R = lambda w, h: (int(w * scale), int(h * scale))
    if name == "A_hero":
        halo()
        K.studio()
        K.render(out, (75, -190, 150), (0, 0, 5), 95, res=R(1600, 1000), samples=samples)
    elif name == "A_exploded":
        halo(explode=13.0)
        K.studio()
        K.render(out, (90, -230, 135), (0, 0, 33), 88, res=R(1600, 1250), samples=samples)
    elif name == "C_hero":
        gate(at=(6.0, 0))
        K.studio()
        K.render(out, (75, -190, 150), (0, 0, 5), 90, res=R(1600, 1000), samples=samples)
    elif name == "C_exploded":
        gate(explode=17.0, at=(-19, 0))
        K.studio()
        K.render(out, (90, -250, 150), (0, 0, 36.5), 84, res=R(1600, 1250), samples=samples)
    elif name in ("B_hero", "B_open"):
        calibre("SOFT", face=0.0 if name == "B_hero" else None)
        upright_to_floor()
        K.studio()
        K.light((-30, -260, 60), (0, 0, 14), 120, 1.6e5)
        K.render(out, (72, -205, 112), (-1, 6, 14.0), 98, res=R(1600, 1000), samples=samples)
    elif name == "B_exploded":
        calibre("SOFT", face=34.0)
        upright_to_floor()
        K.studio()
        K.light((-30, -260, 60), (0, 0, 14), 120, 1.6e5)
        K.render(out, (175, -215, 120), (0, -10, 13.5), 92, res=R(1600, 1000), samples=samples)
    elif name == "B_back":
        calibre("HARD", face=0.0)
        upright_to_floor()
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0, -8, 0)) @ o.matrix_world
        K.studio()
        K.light((-30, -260, 60), (0, 0, 14), 120, 1.6e5)
        K.render(out, (72, -205, 112), (0, 0, 14.0), 98, res=R(1600, 1000), samples=samples)
    elif name.startswith("B_plan"):
        _, pos, st = name.split("-")
        calibre(pos, pressed=st == "down", explain=True, phase=-math.radians(360 / B.N) if st == "down" else 0.0)
        K.studio()
        bpy.data.objects.remove(bpy.data.objects["bg"])
        K.light((-60, -260, 160), (0, 0, 0), 200, 7e5)
        K.render(out, (0, -300, -4.0), (0, 0, -4.0), ortho=84, res=R(1680, 740), samples=min(samples, 24), world=0.9, clear=True)
    elif name == "lineup":
        halo()
        a = [o for o in bpy.data.objects]
        K.move(a, (-76, 6, 0))
        done = set(bpy.data.objects)
        calibre("SOFT", face=0.0)
        b = [o for o in bpy.data.objects if o not in done]
        for o in b:
            o.location.z += -B.Y0
        done = set(bpy.data.objects)
        gate(at=(6, 0))
        c = [o for o in bpy.data.objects if o not in done]
        K.move(c, (78, 6, 0))
        K.studio()
        K.light((-30, -260, 60), (0, 0, 14), 120, 1.2e5)
        K.render(out, (0, -400, 215), (1, 2, 11), 60, res=R(1800, 620), samples=samples)
    vols = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name != "bg":
            vols[o.name] = round(K.volume(o))
    print("VOL", name, sum(vols.values()), vols)


if __name__ == "__main__":
    a = sys.argv
    shot(a[1], a[2], float(a[3]) if len(a) > 3 else 1.0, int(a[4]) if len(a) > 4 else 72)
