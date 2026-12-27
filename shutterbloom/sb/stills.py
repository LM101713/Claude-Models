"""The Blender stills."""

import math

import bpy
from mathutils import Matrix

from . import geom as G
from . import scene as SC
from .bands import split
from .params import COL, R

LEAN = math.degrees(math.atan2(G.reel_z(), R))


def hero(reels, fp):
    SC.add_top("Bloom", reels["bloom"], G.REELS["bloom"]["swaps"], fp, (0, -34), spin=20, lean=2.0, lean_dir=60)
    SC.add_top("Colony", reels["colony"], G.REELS["colony"]["swaps"], fp, (-57, 44), spin=12, lean=LEAN, lean_dir=-80)
    SC.add_top("Extinction", reels["extinction"], G.REELS["extinction"]["swaps"], fp, (57, 42), spin=-20, lean=LEAN, lean_dir=-105)
    SC.camera((0, -312, 262), (0, 5, 4), 73)


def bloom(reels, fp):
    SC.add_top("Bloom", reels["bloom"], G.REELS["bloom"]["swaps"], fp, spin=8)
    SC.camera((38, -150, 92), (0, 0, 14), 85, fstop=5.6, focus=150)


def colony(reels, fp):
    SC.add_top("Colony", reels["colony"], G.REELS["colony"]["swaps"], fp, spin=4)
    SC.camera((0, -120, 168), (0, -1, 10), 85)


def extinction(reels, fp):
    SC.add_top("Extinction", reels["extinction"], G.REELS["extinction"]["swaps"], fp, spin=0)
    SC.camera((0, -120, 168), (0, -1, 10), 85)


def joint(reels, fp):
    """Underside: the socket, the engraving and the foot on its way in."""
    r = G.REELS["extinction"]
    e = SC.add_top("Reel", reels["extinction"], r["swaps"], fp, foot=False)
    # turned over, leaning on the stem and the rim
    flip = Matrix.Translation((0, 0, 26.5)) @ Matrix.Rotation(math.radians(168), 4, "X")
    e.matrix_world = flip @ Matrix.Translation((0, 0, -G.reel_z()))
    f = SC.add_top("Foot", reels["extinction"], r["swaps"], fp)
    for o in list(f.children):
        if int(o.name.split("_")[1]) < len(r["swaps"]):
            bpy.data.objects.remove(o)
    f.matrix_world = flip @ Matrix.Translation((0, 0, -26 - G.reel_z()))
    SC.camera((0, -205, 170), (0, 2, 32), 82)


def plate(reels, fp):
    bpy.data.materials["Table"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = SC.lin("3A3C40")
    r = G.REELS["colony"]
    for i, (c, p) in enumerate(split(reels["colony"], r["swaps"])):
        SC.mesh_object(f"reel{i}", p.translate((0, 8, 0)), SC.MATS.setdefault(c, SC.material("P" + c, COL[c])))
    for i, (c, p) in enumerate(split(fp, r["swaps"])):
        SC.mesh_object(f"foot{i}", p.translate((0, -46, 0)), SC.MATS[c])
    SC.camera((-60, -190, 150), (0, -8, 6), 75)


SHOTS = {"01_hero": (hero, 1600, 1200), "02_bloom": (bloom, 1600, 1200), "03_colony": (colony, 1400, 1200),
         "04_extinction": (extinction, 1400, 1200), "05_foot_and_socket": (joint, 1400, 1200),
         "06_print_plate": (plate, 1400, 1050)}


def render_all(folder, reels, foot_print, only=None, samples=72, scale=1.0):
    for name, (fn, w, h) in SHOTS.items():
        if only and name not in only:
            continue
        SC.reset(int(w * scale), int(h * scale), samples)
        fn(reels, foot_print)
        SC.render(folder / f"{name}.png")
