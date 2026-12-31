"""Cycles renders. usage: render.py hero|front|exploded|plate out.png [samples]"""
import bpy, math, sys
from mathutils import Vector, Matrix
from common import *
shot, out = sys.argv[1], sys.argv[2]; samples = int(sys.argv[3]) if len(sys.argv) > 3 else 96
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene


def srgb(c): return [((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c] + [1]


def mat(name, col, rough, metal=0, sheen=0, layer=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m


MAT = {"GREEN": mat("green", COL["GREEN"], .42), "GOLD": mat("gold", (0xD9, 0xA2, 0x2C), .30, .75), "CREAM": mat("cream", (0xEC, 0xDC, 0xB4), .55), "BLACK": mat("black", COL["BLACK"], .4)}


def add(n, M):
    m = load(n); me = bpy.data.meshes.new(n); me.from_pydata(m.vertices.tolist(), [], m.faces.tolist()); me.update()
    o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); o.matrix_world = Matrix(np.asarray(M).tolist()); me.materials.append(MAT[colour(n)])
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=math.radians(28)); o.select_set(False); return o


asm, info = assembly(10, 9); zc = info["dial_centre"]
EX = {"08": -70, "15": -130, "09": -42, "10": -26, "11": -8, "07": 25, "12": 62, "06": 90, "04": 150, "05": 150, "01": 150, "02": 150, "03": 150, "13": 150, "14": 150}
EY = {"05": 120, "04": 40, "01": -40, "02": -85, "03": -125, "13": -160, "14": -180}
if shot == "plate":
    k = "PLATE_1_H3C_colour"; PL, bed = PLATES[k]
    for n, p in PL.items(): add(n, T([p[0] - bed[0] / 2, p[1] - bed[1] / 2, 0]) @ R(np.radians(p[2]), [0, 0, 1]))
else:
    for n, M in asm.items():
        if shot == "exploded": M = T([0, EY.get(n[:2], 0), EX.get(n[:2], 0)]) @ M
        elif n[:2] == "15": continue
        add(n, M)
    if shot != "exploded":       # nut cap from the movement kit
        bpy.ops.mesh.primitive_cylinder_add(radius=3, depth=14, location=(0, -(P.SHELL_D / 2 - P.GROOVE + 11), zc), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(MAT["BLACK"])
fl = -140 if shot == "exploded" else 0
desk = mat("desk", (0x8a, 0x84, 0x7c) if shot != "hero" else (0x5b, 0x46, 0x36), .55)
bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 0, fl)); bpy.context.object.data.materials.append(desk)
bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 1500, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(mat("wall", (0xcf, 0xcb, 0xc4), .9))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.85, .9, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .35


def area(loc, tgt, size, power):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = power; o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area((-700, -800, 1100), (0, 0, 250), 500, 3.2e7); area((900, -500, 600), (0, 0, 250), 700, 9e6); area((200, 700, 1200), (0, 0, 300), 400, 1.2e7)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
cam.clip_end = 20000; cam.sensor_width = 36; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
V = {"hero": ((-560, -1080, 640), (0, 0, 226), 92, (1200, 1600)), "front": ((0, -1500, 330), (0, 0, 330), 190, (1200, 1500)),
     "exploded": ((-1500, -1500, 700), (0, -20, 235), 76, (1300, 1700)), "plate": ((0, -420, 760), (0, -8, 0), 74, (1500, 1300))}[shot]
co.location = V[0]; co.rotation_euler = (Vector(V[1]) - Vector(V[0])).to_track_quat("-Z", "Y").to_euler(); cam.lens = V[2]; sc.render.resolution_x, sc.render.resolution_y = V[3]
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
