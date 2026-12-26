"""The shot list. python -m sidestep.shots <stl_dir> <out_dir> <shot> [scale] [samples]"""
import json
import math
import random
import sys

import bpy
import numpy as np
from manifold3d import CrossSection, Manifold

from . import checks, printer
from . import scene as S
from .panel import V
from .params import P

CX = (P.can_l() + P.can_r()) / 2


def studio(backdrop="D4D5D7", fill=0.22, key=900, rim=420, top=560, side=380, sheen=520, front=0, floor=None):
    """Large soft sources placed so their reflections run along the rolled edges and grade the flat faces."""
    S.world(strength=fill)
    if backdrop:
        S.cyclorama(S.YF if floor is None else floor, backdrop)
    S.area("key", (-1200, 650, 800), (30, -90, 0), 520, key, size_y=900)
    S.area("rim L", (-760, 60, 190), (10, -90, 30), 110, rim, size_y=1200)
    S.area("rim R", (980, 120, 240), (90, -100, 30), 150, side, size_y=1200)
    S.area("top", (40, 1250, 300), (50, 0, 20), 1000, top, size_y=240)
    if sheen:
        S.area("sheen", (1000, 520, 1650), (50, -40, 30), 620, sheen, size_y=560)
    if front:
        S.area("front", (300, 500, 1700), (50, -80, 0), 900, front, size_y=500)


def wad(seed, x, y, z, r=6.0, turns=4.0, color="D8D5CC"):
    """A purge wad: one strand wound on itself."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    pts = []
    n = int(18 * turns)
    for i in range(n):
        t = i / n * turns * 2 * math.pi
        a = r * (0.75 + 0.35 * math.sin(0.37 * t + ph[0]))
        pts.append((x + a * math.cos(t + ph[1]), y + 0.55 * r * math.sin(1.31 * t + ph[2]) + 0.25 * r * math.cos(.43 * t + ph[3]), z + a * math.sin(t * 0.93 + ph[4])))
    return S.tube(f"wad{seed}", pts, 0.95, S.material(f"wad{seed}", color, 0.42, bevel=0))


def frame(cam, obs, w, h, margin=0.08, dx=0.0):
    """Centre the objects in the frame with lens shift and zoom, without touching the viewpoint."""
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    q = np.array([(inv @ (o.matrix_world @ v.co))[:] for o in obs for v in o.data.vertices])
    u, v = q[:, 0] / -q[:, 2], q[:, 1] / -q[:, 2]
    a = max(w, h)
    c = cam.data
    c.lens = c.sensor_width * min((1 - 2 * margin) * w / a / (u.max() - u.min()), (1 - 2 * margin) * h / a / (v.max() - v.min()))
    k = c.lens / c.sensor_width
    c.shift_x, c.shift_y = k * (u.max() + u.min()) / 2 - dx, k * (v.max() + v.min()) / 2


ANCHORS = {}          # name -> (x, y, z) in the panel frame; written out as image fractions for the call-outs


def anchors(**kw):
    ANCHORS.update(kw)


# ------------------------------------------------------------------ shots
def hero(d):
    S.build_printer(cord=True); S.add_product(d)
    studio()
    S.camera((-800, 250, 1750), (84, -36, -40), lens=66, fstop=11, focus=(40, -90, 45))
    return 1920, 1280, 0.85


def hero_tight(d):
    S.build_printer(cord=True); S.add_product(d)
    studio()
    S.camera((-430, 70, 1060), (42, -98, 20), lens=80, fstop=8, focus=(40, -100, 50))
    return 1600, 1600, 0.85


def product(d):
    obs = S.add_product(d)
    studio("D9DADB", fill=0.16, key=560, rim=360, side=330, top=420, sheen=420, floor=P.can_b)
    c = S.camera((-560, 95, 1080), (36, -98, 25), lens=92, fstop=11, focus=(40, -110, 50))
    frame(c, obs.values(), 1600, 1800, 0.12)
    return 1600, 1800, 0.65


def logo(d):
    S.add_product(d)
    S.world(strength=0.10)
    S.cyclorama(S.YF, "A9ABAE", back=-900)
    S.area("rake", (-330, 150, 118), (CX, -150, 64), 60, 62, size_y=300)          # nearly along the face: lights the far edges of the recess
    S.area("sweep", (360, 60, 420), (CX, -150, 64), 200, 70, size_y=420)
    S.area("top", (60, 420, 170), (CX, -120, 50), 420, 110, size_y=90)
    S.area("back", (400, 200, -300), (400, -150, -900), 700, 160)
    S.camera((-40, -100, 330), (CX - 6, -147, 62), lens=104, fstop=5, focus=(CX - 6, -150, 64))
    return 1800, 1350, 1.35


def exploded(d):
    off = dict(key_L=(0, 0, -70), key_R=(0, 0, -70), spine=(0, 0, 0), hood=(0, 0, 130), canister=(14, 0, 250), cap=(14, 62, 250))
    obs = S.add_product(d, offs=off)
    at = lambda n, x, y, z: tuple(a + b for a, b in zip((x, y, z), off[n]))
    anchors(key=at("key_L", -31, -66, 3), spine=at("spine", -30, 78, 6), collar=at("spine", 21, 20, -3), keyhole=at("spine", CX - 8, -168, 6), hood=at("hood", -10, 70, 42),
            canister=at("canister", 100, -230, 64), cap=at("cap", 100, -66, 50), inlet=at("canister", 36, -80, 22))
    S.world(strength=0.75)
    S.cyclorama(-560, "E3E4E5", back=-1400)
    S.area("key", (-1000, 800, 900), (60, -60, 100), 520, 620, size_y=800)
    S.area("rim", (900, 200, 0), (80, -100, 120), 160, 420, size_y=1100)
    S.area("rimL", (-900, 0, 350), (0, -100, 120), 120, 300, size_y=1100)
    S.area("sheen", (900, 500, 1500), (50, -60, 100), 600, 420, size_y=560)
    c = S.camera((-1060, 330, 880), (30, -96, 92), lens=86)
    frame(c, obs.values(), 1920, 1280, 0.15, dx=0.045)
    return 1920, 1280, 0.25


def removal(d):
    S.build_printer(cord=True)
    S.add_product(d, offs=dict(canister=(0, P.lift, 78), cap=(0, P.lift, 78)))
    studio()
    S.camera((-600, 250, 960), (58, -112, 45), lens=74, fstop=10, focus=(40, -110, 60))
    return 1700, 1500, 0.85


def dock(d):
    S.build_printer(cord=True)
    S.add_product(d, parts=("spine", "hood", "key_L", "key_R"))
    studio(front=120)
    S.camera((420, 120, 760), (62, -110, 0), lens=78, fstop=9, focus=(70, -130, 5))
    return 1500, 1500, 0.85


def straight_on():
    studio(front=260)
    anchors(gl0=(V["gl_l"], V["gl_b"], 0), gl1=(V["gl_r"], V["gl_t"], 0), gr0=(V["gr_l"], V["gr_b"], 0), gr1=(V["gr_r"], V["gr_t"], 0),
            hat0=(V["hat_l"], V["hat_b"], 0), hat1=(V["hat_r"], V["hat_t"], 0), sw0=(V["sw_l"], V["sw_b"], 0), sw1=(V["sw_r"], V["sw_t"], 0),
            out0=(-V["outlet_w"] / 2, -V["outlet_h"] / 2, 0), out1=(V["outlet_w"] / 2, V["outlet_h"] / 2, 0),
            can0=(P.can_l(), P.can_b, 0), can1=(P.can_r(), P.can_top0, 0), hood_low=(P.hood_r, P.hood_b(P.hood_r), 0), hood_lowl=(P.hood_l, P.hood_b(P.hood_l), 0))
    S.camera((80, -96, 2400), (80, -96, 0), ortho=560)
    return 1920, 1440, 0.8


def vents(d):
    S.build_printer(cord=True); S.add_product(d)
    return straight_on()


def panel(d):
    S.build_printer(cord=True)
    return straight_on()


def section(d):
    """Front half of the hood and canister cut away at the middle of the passage."""
    S.build_printer(cord=False)
    keep = printer.ex(CrossSection.square((800, 800), True), -20, 21.5)
    ms = checks.load(d)
    S.MAT["cut"] = S.material("cut", "28292B", 0.5, bevel=0.2)
    for n in ("spine", "key_L", "key_R"):
        S.add_stl(n, f"{d}/{n}.stl", S.MAT["key" if n[0] == "k" else "spine"])
    for n in ("hood", "canister", "cap"):
        S.add_manifold(n, ms[n] ^ keep, S.MAT[n])
        face = ms[n].slice(21.45)
        S.add_manifold(n + " cut", printer.ex(face, 21.4, 21.62), S.material("face " + n, "C9CBCE", 0.6, bevel=0))
    studio(front=260)
    cols = ("E4E1D8", "9FA6AD", "5E646B", "C9C3B4")
    k = 0
    for x, y in ((2, 8), (-12, -58), (14, -86)):
        wad(k, x, y, 17, 6.2, 4, cols[k % 4]); k += 1
    rnd = random.Random(5)
    for row in range(5):
        for i in range(5):
            wad(k, 47 + i * 14.4 + rnd.uniform(-2.5, 2.5) + (row % 2) * 2, -268 + row * 11.5 + rnd.uniform(-2.5, 2.5) - abs(i - 1) * 1.6 * (row > 2), 20 + rnd.uniform(-3, 1), rnd.uniform(5.4, 7), 4, cols[rnd.randrange(4)]); k += 1
    anchors(outlet=(20, 30, 0), slide=(0, P.ramp0, 20), inlet=(P.hood_r, -95, 20), step=(P.hood_r, P.ramp0 - P.hood_r, 20), cap=(100, -68, 20), waste=(100, -240, 20), grille=(-20, -160, 0))
    S.camera((37, -100, 2400), (37, -100, 0), ortho=430)
    return 1300, 1560, 0.8


def direction(k):
    def shot(d):
        from . import directions as D
        q = D.ALL[k]()
        S.build_printer(upper=False, cord=True)
        S.add_manifold("clay " + k, q["m"], S.material("clay", "ECEAE5", 0.62, bevel=0.8))
        studio(floor=S.YF - q.get("lift", 0) - (4 if q.get("lift") else 0))
        S.camera((-620, 230, 1750), (62, -60, -20), lens=74)
        return 900, 1080, 0.7
    shot.__name__ = "direction_" + k
    return shot


SHOTS = {f.__name__: f for f in (hero, hero_tight, product, logo, exploded, removal, dock, vents, panel, section, *(direction(k) for k in "ABCDE"))}


def main(d, out, name, scale=1.0, samples=160):
    S.reset(); S.materials(); S.product_materials(name == "logo")      # layer lines only where the pixels can resolve them
    w, h, ev = SHOTS[name](d)
    if ANCHORS:
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = w, h
        bpy.context.view_layer.update()
        q = {k: world_to_camera_view(bpy.context.scene, bpy.context.scene.camera, S.wp(*p)) for k, p in ANCHORS.items()}
        json.dump({k: (round(v.x, 5), round(1 - v.y, 5)) for k, v in q.items()}, open(f"{out}/{name}.json", "w"), indent=1)
    S.render(f"{out}/{name}.png", int(w * scale), int(h * scale), samples, exposure=ev)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], a[3], float(a[4]) if len(a) > 4 else 1.0, int(a[5]) if len(a) > 5 else 160)
