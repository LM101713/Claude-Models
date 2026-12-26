"""Blender (bpy / Cycles) scene: the H3C rear, the product, studio lighting and the shots."""
import math
import os
import sys

import bpy
import numpy as np
import trimesh
from mathutils import Matrix, Vector

from . import labels, printer
from .panel import V
from .params import P, mark_polys

K = 0.01                                    # 1 Blender unit = 100 mm
M = Matrix(((K, 0, 0, 0), (0, 0, -K, 0), (0, K, 0, 0), (0, 0, 0, 1)))     # panel frame -> world
CACHE = os.environ.get("SIDESTEP_CACHE", "/tmp/sidestep")


def wp(x, y, z):
    return M @ Vector((x, y, z))


# ---------------------------------------------------------------- materials
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1,)


def material(name, color, rough=0.5, metal=0.0, bump=None, layers=None, bevel=0.35, coat=0.0, spec=0.5, trans=0.0, alpha=1.0, rough_var=0.0):
    """bump=(scale_mm, strength_mm); layers=(axis 'y'|'z'|None, pitch_mm, strength_mm)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.12
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Alpha"].default_value = alpha
    last = None
    if bevel:
        bv = nt.nodes.new("ShaderNodeBevel")
        bv.samples = 6
        bv.inputs["Radius"].default_value = bevel * K
        last = bv.outputs[0]
    geo = nt.nodes.new("ShaderNodeTexCoord")
    if layers:
        ax, pitch, amp = layers
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Object"], sep.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 2 * math.pi / pitch
        nt.links.new(sep.outputs[{"x": 0, "y": 1, "z": 2}[ax]], mul.inputs[0])
        sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"
        nt.links.new(mul.outputs[0], sn.inputs[0])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 1.0
        bp.inputs["Distance"].default_value = amp * K
        nt.links.new(sn.outputs[0], bp.inputs["Height"])
        if last:
            nt.links.new(last, bp.inputs["Normal"])
        last = bp.outputs[0]
    if bump:
        sc, amp = bump
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 1.0 / sc
        n.inputs["Detail"].default_value = 2.5
        nt.links.new(geo.outputs["Object"], n.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 1.0
        bp.inputs["Distance"].default_value = amp * K
        nt.links.new(n.outputs[0], bp.inputs["Height"])
        if last:
            nt.links.new(last, bp.inputs["Normal"])
        last = bp.outputs[0]
        if rough_var:
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = rough - rough_var
            mr.inputs["To Max"].default_value = rough + rough_var
            nt.links.new(n.outputs[0], mr.inputs["Value"])
            nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    if last:
        nt.links.new(last, b.inputs["Normal"])
    return m


def image_material(name, path, rough=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return m


# ---------------------------------------------------------------- objects
def add_mesh(name, v, f, mat, smooth=32):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v, float).tolist(), [], [tuple(int(i) for i in q) for q in f])
    me.validate()
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(smooth))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = M
    return ob


def add_manifold(name, m, mat, smooth=32):
    q = m.to_mesh()
    return add_mesh(name, np.asarray(q.vert_properties)[:, :3], q.tri_verts, mat, smooth)


def add_stl(name, path, mat, smooth=28):
    t = trimesh.load(path)
    t.merge_vertices(digits_vertex=4)
    return add_mesh(name, t.vertices, t.faces, mat, smooth)


def add_quad(name, l, r, b, t, z, mat):
    ob = add_mesh(name, [(l, b, z), (r, b, z), (r, t, z), (l, t, z)], [(0, 1, 2, 3)], mat)
    uv = ob.data.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    return ob


def tube(name, pts, r, mat, flat=1.0):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r * K
    cu.bevel_resolution = 6
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for q, p in zip(sp.bezier_points, pts):
        q.co = wp(*p)
        q.handle_left_type = q.handle_right_type = "AUTO"
    cu.resolution_u = 24
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def rings(name, rows, mat, n=24):
    """Loft of rounded rectangles: rows of (y, w, z_rear, z_front, R)."""
    vs, fs = [], []
    cnt = 4 * (n + 1)
    for y, w, z1, z0, R in rows:
        for cx, cz, a in ((w / 2 - R, z1 - R, 0), (-w / 2 + R, z1 - R, 90), (-w / 2 + R, z0 + R, 180), (w / 2 - R, z0 + R, 270)):
            for i in range(n + 1):
                t = math.radians(a + 90 * i / n)
                vs.append((printer.CX + cx + R * math.cos(t), y, cz + R * math.sin(t)))
    for k in range(len(rows) - 1):
        for i in range(cnt):
            j = (i + 1) % cnt
            fs.append((k * cnt + i, (k + 1) * cnt + i, (k + 1) * cnt + j, k * cnt + j))
    fs.append(tuple(range(cnt)))
    fs.append(tuple(reversed(range((len(rows) - 1) * cnt, len(rows) * cnt))))
    return add_mesh(name, vs, fs, mat, 25)


def spline_rows(rows, n=10):
    from scipy.interpolate import PchipInterpolator
    a = np.array(rows, float)
    t = np.linspace(a[0, 0], a[-1, 0], n * (len(rows) - 1) + 1)
    return [tuple([y] + [float(PchipInterpolator(a[:, 0], a[:, i])(y)) for i in range(1, 5)]) for y in t]


# ---------------------------------------------------------------- scene pieces
MAT = {}


def materials(detail=1.0):
    MAT.update(
        panel=material("panel powdercoat", "2C2D2F", 0.56, bump=(0.9, 0.05), bevel=0.3, rough_var=0.05),
        body=material("body silver", "BDBEC0", 0.40, 0.25, bump=(0.6, 0.012), bevel=0.4),
        black=material("black plastic", "101011", 0.38, bevel=0.3),
        soft=material("soft black", "17181A", 0.55, bevel=0.4),
        riser=material("riser", "1D1E20", 0.50, bump=(0.7, 0.02), bevel=0.5),
        chute=material("chute gloss", "08090A", 0.42, bevel=0.3),
        dark=material("void", "030303", 0.9, bevel=0),
        screw=material("screw", "0E0E0F", 0.34, 0.6, bevel=0.15),
        bracket=material("bracket", "3D3E41", 0.45, 0.2, bevel=0.4),
        steel=material("pins", "B9B3A4", 0.25, 1.0, bevel=0.1),
        glass=material("side glass", "060607", 0.06, coat=1.0, bevel=0.6),
        white=material("rocker mark", "D8D8D6", 0.5, bevel=0),
        cable=material("cable", "0D0D0E", 0.42, bevel=0),
    )


def product_materials(layers=True):
    lay = (lambda ax, a: (ax, 0.2, a)) if layers else (lambda ax, a: None)
    col = "1D1E20"
    MAT.update(
        canister=material("canister", col, 0.44, layers=lay("y", 0.009), bump=(0.35, 0.006), bevel=0.35),
        hood=material("hood", col, 0.46, bump=(0.55, 0.030), bevel=0.35, rough_var=0.05),
        cap=material("cap", col, 0.46, bump=(0.55, 0.030), bevel=0.35, rough_var=0.05),
        spine=material("spine", "18191B", 0.55, bump=(0.55, 0.026), bevel=0.3),
        key=material("key", "3A3B3E", 0.5, layers=lay("x", 0.012), bevel=0.25),
        mark=material("mark floor", col, 0.44, layers=lay("y", 0.009), bump=(0.35, 0.006), bevel=0.0),
    )


def build_printer(upper=True, cord=True, ams=False):
    g = printer.build()
    use = dict(panel="panel", louvre="panel", chute="chute", dark="dark", connector="dark", module="black", rocker="soft", pins="steel",
               clips="soft", screws="screw", bracket="bracket", body="body", lip="soft", glass="glass")
    obs = {k: add_manifold("H3C " + k, m, MAT[use[k]]) for k, m in g.items()}
    os.makedirs(CACHE, exist_ok=True)
    labels.rating(CACHE + "/rating.png")
    labels.warning(CACHE + "/warning.png")
    add_quad("H3C rating label", V["lab_l"], V["lab_r"], V["lab_b"], V["lab_t"], 0.10, image_material("rating", CACHE + "/rating.png"))
    add_quad("H3C warning label", V["warn_l"], V["warn_r"], V["warn_b"], V["warn_t"], 0.12, image_material("warning", CACHE + "/warning.png"))
    mx = (V["sw_l"] + V["sw_r"]) / 2
    yt = V["sw_t"]
    # rocker legends
    add_quad("rocker I", mx - 6.6, mx - 5.9, yt - 16, yt - 10, 2.5, MAT["white"]).hide_render = True
    if upper:
        rings("H3C riser", spline_rows(printer.riser_rings()), MAT["riser"])
        riser_vent()
    if cord:
        y = V["sw_b"] + 13
        plug = printer.rr(mx - 11.6, mx + 11.6, y - 8.5, y + 8.5, 4)
        from manifold3d import Manifold
        a = printer.ex(plug, -5, 22) + Manifold.cylinder(16, 6.2, 4.4, 40).translate((mx, y, 22))
        add_manifold("C13 plug", a, MAT["cable"])
        floor = YF + 3.6
        tube("power cord", [(mx, y, 36), (mx - 2, y - 6, 58), (mx - 14, floor, 92), (mx - 70, floor, 120), (mx - 190, floor, 70), (mx - 330, floor, -40)], 3.6, MAT["cable"])
    return obs


def riser_vent():
    from manifold3d import Manifold
    rr, ex = printer.rr, printer.ex
    x0, x1, y0, y1 = 15.7, 156.0, 300.0, 452.0
    z = -13
    fr = ex(rr(x0, x1, y0, y1, 12), z - 6, z + 16) - ex(rr(x0 + 13, x1 - 13, y0 + 13, y1 - 13, 5), z - 5, z + 30)
    add_manifold("H3C riser vent", fr, MAT["black"])
    bars = Manifold()
    n = 6
    h = (y1 - y0 - 30) / n
    fr2 = ex(rr(x0 + 14, x1 - 14, y0 + 14, y1 - 14, 5), z + 2, z + 12)
    for i in range(n):
        yy = y0 + 15 + i * h
        fr2 = fr2 - ex(rr(x0 + 20, x1 - 20, yy + 3.5, yy + h - 3.5, 2), z - 9, z + 40)
    add_manifold("H3C riser louvre", fr2, MAT["bracket"])
    add_quad("H3C riser void", x0 + 14, x1 - 14, y0 + 14, y1 - 14, z + 2.2, MAT["dark"])
    for x in (x0 + 8, x1 - 8):
        for y in (y0 + 8, y1 - 8):
            add_manifold("riser screw", printer.cyl(x, y, 2.6, z + 15, z + 16.5), MAT["screw"])


YF = V["pan_b"] - 21.0        # desk level


def add_product(stl_dir, parts=("spine", "hood", "canister", "cap", "key_L", "key_R"), offs=None):
    offs = offs or {}
    obs = {}
    for n in parts:
        mat = MAT["key"] if n.startswith("key") else MAT[n]
        ob = add_stl(n, f"{stl_dir}/{n}.stl", mat)
        d = offs.get(n, (0, 0, 0))
        ob.matrix_world = Matrix.Translation(wp(*d)) @ M
        obs[n] = ob
        if n == "canister":          # floor of the recessed mark, so it can carry its own sheen
            z = P.can_z1 - P.logo_depth
            for i, p in enumerate(mark_polys(P.logo_h, (P.can_l() + P.can_r()) / 2, P.logo_y)):
                mk = add_manifold(f"mark{i}", printer.ex(printer.pg(p), z - 0.05, z + 0.02), MAT["mark"])
                mk.matrix_world = ob.matrix_world
                obs[f"mark{i}"] = mk
    return obs


# ---------------------------------------------------------------- studio
def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None, spread=None):
    l = bpy.data.lights.new(name, "AREA")
    l.shape = "RECTANGLE"
    l.size, l.size_y = size * K, (size_y or size) * K
    l.energy = power
    l.color = color
    if spread:
        l.spread = math.radians(spread)
    o = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(o)
    o.location = wp(*loc)
    o.rotation_euler = (wp(*target) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


def world(color=(1, 1, 1), strength=0.35):
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    w.use_nodes = True
    b = w.node_tree.nodes["Background"]
    b.inputs[0].default_value = (*color, 1)
    b.inputs[1].default_value = strength


def cyclorama(floor_y, color="D9DADB", back=-1400, front=2600, half=5000, R=600, rough=0.6):
    """Seamless backdrop. In the panel frame the wall stands behind the printer (negative z)."""
    n = 32
    prof = [(front, floor_y), (back + R, floor_y)]
    for i in range(1, n + 1):
        t = math.pi / 2 * i / n
        prof.append((back + R - R * math.sin(t), floor_y + R - R * math.cos(t)))
    prof.append((back, floor_y + 5000))
    v = [(x, y, z) for z, y in prof for x in (-half, half)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]
    return add_mesh("cyclorama", v, f, material("backdrop", color, rough, bevel=0), 60)


def camera(loc, target, lens=70, fstop=None, focus=None, ortho=None, shift=(0, 0)):
    c = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", c)
    bpy.context.scene.collection.objects.link(o)
    o.location = wp(*loc)
    o.rotation_euler = (wp(*target) - o.location).to_track_quat("-Z", "Y").to_euler()
    c.lens = lens
    c.clip_start, c.clip_end = 0.01, 500
    c.shift_x, c.shift_y = shift
    if ortho:
        c.type = "ORTHO"
        c.ortho_scale = ortho * K
    if fstop:
        c.dof.use_dof = True
        c.dof.focus_distance = (wp(*(focus or target)) - o.location).length
        c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o
    return o


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MAT.clear()


def render(path, w, h, samples, exposure=0.0, look="AgX - Medium High Contrast", transparent=False):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 8, 4, 4, 6
    c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.film_transparent = transparent
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path, flush=True)
