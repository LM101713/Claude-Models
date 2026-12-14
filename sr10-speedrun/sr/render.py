"""Blender (bpy) renders of the assembled car and the print plates. Cycles on the CPU, so it runs headless.

The renders are a sanity check for a human eye only; every fit claim comes from sr/checks.py."""

import math
import os

import numpy as np

from . import assemble as A
from . import geo as G
from . import params as K
from .export import HW_RGB, MODULE_RGB, TPU_RGB, pack_plates

PRINTED_RGB = {1: (58, 61, 68), 2: (70, 75, 86), 3: (50, 56, 62), 4: (44, 46, 52)}
MAT = {  # colour key -> (roughness, metallic)
    "steel": (0.30, 1.0), "alu": (0.35, 0.9), "tyre": (0.85, 0.0), "wheel": (0.30, 0.8), "motor": (0.35, 0.8),
    "battery": (0.5, 0.0), "strap": (0.9, 0.0), "esc": (0.45, 0.0), "servo": (0.45, 0.0), "shock": (0.3, 0.6),
    "screw": (0.35, 1.0), "brass": (0.35, 1.0), "tpu": (0.6, 0.0), "pa": (0.62, 0.0),
}
S = 0.001          # mm -> m


def _lin(rgb):
    c = np.asarray(rgb, float) / 255.0
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


def _reset(bpy):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    w = bpy.data.worlds.new("world")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.78, 0.80, 0.84, 1.0)
    bg.inputs[1].default_value = 0.55
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.2
    sun.data.angle = math.radians(6)
    sun.rotation_euler = (math.radians(38), math.radians(8), math.radians(-35))
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
    fill.data.energy = 0.9
    fill.data.angle = math.radians(30)
    fill.rotation_euler = (math.radians(60), 0, math.radians(150))
    sc.collection.objects.link(fill)
    return sc


def _material(bpy, name, rgb, kind):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = _lin(rgb)
    r, met = MAT.get(kind, (0.5, 0.0))
    p.inputs["Roughness"].default_value = r
    p.inputs["Metallic"].default_value = met
    return m


def _add_mesh(bpy, sc, name, verts, tris, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata((verts * S).tolist(), [], tris.tolist())
    me.update()
    try:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(32))
    except Exception:
        pass
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    sc.collection.objects.link(ob)
    return ob


def _group_add(bpy, sc, groups):
    """groups: key -> (rgb, kind, [shapes]); one Blender object per colour keeps the scene light."""
    obs = []
    for key, (rgb, kind, shapes) in groups.items():
        vs, ts, off = [], [], 0
        for s in shapes:
            v, t = G.mesh_arrays(s)
            if len(t) == 0:
                continue
            vs.append(v)
            ts.append(t + off)
            off += len(v)
        if not vs:
            continue
        obs.append(_add_mesh(bpy, sc, key, np.vstack(vs), np.vstack(ts), _material(bpy, key, rgb, kind)))
    return obs


def _scene_items(bpy, sc, items, car, hide=()):
    groups = {}
    for it in items:
        if it.color == "air" or any(h in it.color for h in hide) or any(h in it.name for h in hide):
            continue
        if it.kind == "part":
            p = car.parts[it.key]
            if "TPU" in p.material:
                key, rgb, kind = "TPU", TPU_RGB, "tpu"
            else:
                key, rgb, kind = f"PA_M{p.module}", PRINTED_RGB[p.module], "pa"
        else:
            key, rgb, kind = f"HW_{it.color}", HW_RGB.get(it.color, (150, 150, 150)), it.color
        groups.setdefault(key, (rgb, kind, []))[2].append(it.shape)
    return _group_add(bpy, sc, groups)


def _ground(bpy, sc, z=0.0, size=4.0, rgb=(226, 228, 232)):
    me = bpy.data.meshes.new("ground")
    h = size / 2
    me.from_pydata([(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", me)
    ob.data.materials.append(_material(bpy, "ground", rgb, "pa"))
    sc.collection.objects.link(ob)
    return ob


def _bounds(obs):
    pts = []
    for ob in obs:
        v = np.empty(len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", v)
        pts.append(v.reshape(-1, 3))
    p = np.vstack(pts)
    return p.min(axis=0), p.max(axis=0)


def _camera(bpy, sc, obs, direction, lens=55.0, ortho=False, margin=1.12, target=None):
    lo, hi = _bounds(obs)
    c = (lo + hi) / 2 if target is None else np.asarray(target) * S
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_start, cam.data.clip_end = 0.005, 50
    # view basis
    up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.99 else np.array([0, 1.0, 0])
    right = np.cross(-d, up)
    right /= np.linalg.norm(right)
    up2 = np.cross(right, -d)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - c
    u, v = corners @ right, corners @ up2
    aspect = sc.render.resolution_x / sc.render.resolution_y
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = margin * max(2 * np.abs(u).max(), 2 * np.abs(v).max() * aspect)
        dist = 3.0
    else:
        cam.data.lens = lens
        fov = 2 * math.atan(36.0 / 2 / lens)          # horizontal, 36 mm sensor
        need = max(np.abs(u).max(), np.abs(v).max() * aspect) * margin
        dist = need / math.tan(fov / 2) + np.abs(corners @ d).max()
    pos = c + d * dist
    cam.location = pos.tolist()
    m = np.eye(3)
    m[:, 0], m[:, 1], m[:, 2] = right, up2, d
    from mathutils import Matrix
    cam.rotation_euler = Matrix(m.tolist()).to_euler()
    return cam


def _render(bpy, sc, path, log):
    import time
    t = time.time()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    log(f"  {os.path.basename(path)} ({time.time() - t:.0f}s)")


def render_all(car, corners, outdir, log=print):
    import bpy
    os.makedirs(outdir, exist_ok=True)
    poses = A.poses()
    static = A.place(car, corners, poses[0])
    views = [
        ("01_hero.png", static, (), (0.62, 0.78, 0.42), 50.0, False),
        ("02_rear_three_quarter.png", static, (), (-0.70, -0.62, 0.45), 50.0, False),
        ("03_top.png", static, (), (0.0, 0.0, 1.0), 0, True),
        ("04_side.png", static, (), (0.0, 1.0, 0.0), 0, True),
        ("05_bare_chassis.png", static, ("tyre", "wheel", "battery", "strap", "esc", "Tyre", "Wheel"), (0.55, 0.70, 0.55), 50.0, False),
    ]
    for fname, items, hide, d, lens, ortho in views:
        sc = _reset(bpy)
        obs = _scene_items(bpy, sc, items, car, hide)
        _ground(bpy, sc)
        _camera(bpy, sc, obs, d, lens or 50.0, ortho, margin=1.06 if ortho else 0.86)
        _render(bpy, sc, os.path.join(outdir, fname), log)
    # front corner at full lock + bump, wheel hidden so the knuckle, C-hub and linkage show
    ps = poses[5]
    items = A.place(car, corners, ps)
    sc = _reset(bpy)
    obs = _scene_items(bpy, sc, items, car, ("Tyre FL", "Wheel FL", "Tyre FR", "Wheel FR", "battery", "strap", "esc"))
    _ground(bpy, sc)
    tgt = np.array([K.XF - 8, 40.0, 38.0])
    _camera(bpy, sc, obs, (0.55, 0.62, 0.56), 50.0, False, target=tgt)
    cam = sc.camera
    cam.location = (tgt * S + np.array([0.55, 0.62, 0.56]) / np.linalg.norm([0.55, 0.62, 0.56]) * 0.36).tolist()
    _render(bpy, sc, os.path.join(outdir, "06_steering_lock_bump.png"), log)
    # the engineering-pass parts: upper deck on its standoffs, motor mount with its deck tab, spur dust cover
    sc = _reset(bpy)
    obs = _scene_items(bpy, sc, static, car, ("Tyre", "Wheel", "battery", "strap", "esc", "WING", "Wing"))
    _ground(bpy, sc)
    tgt = np.array([K.XR + 60.0, 5.0, 45.0])
    d = np.array([-0.35, 0.72, 0.60])
    _camera(bpy, sc, obs, tuple(d), 50.0, False, target=tgt)
    sc.camera.location = (tgt * S + d / np.linalg.norm(d) * 0.52).tolist()
    _render(bpy, sc, os.path.join(outdir, "08_upper_deck_motor_mount.png"), log)
    render_plates(car, outdir, log)


def render_plates(car, outdir, log=print):
    """Every packed plate side by side, as the 3MF files lay them out."""
    import bpy
    sc = _reset(bpy)
    sc.render.resolution_x, sc.render.resolution_y = 2000, 760
    groups = {}
    plates = pack_plates(car)
    gap = 40.0
    beds = []
    for n, (mat, placed) in enumerate(plates):
        ox = n * (K.BED[0] + gap)
        beds.append(ox)
        for p, i, s in placed:
            if "TPU" in mat:
                key, rgb, kind = "TPU", TPU_RGB, "tpu"
            else:
                key, rgb, kind = f"PA_M{p.module}", PRINTED_RGB[p.module], "pa"
            groups.setdefault(key, (rgb, kind, []))[2].append(s.translate([ox, 0, 0.6]))
    obs = _group_add(bpy, sc, groups)
    bed_shapes = [G.box(ox, ox + K.BED[0], 0, K.BED[1], 0, 0.6) for ox in beds]
    obs += _group_add(bpy, sc, {"bed": ((30, 30, 34), "pa", bed_shapes)})
    _ground(bpy, sc, z=-0.0005, size=8.0)
    _camera(bpy, sc, obs, (0.0, -0.75, 1.0), 60.0, False, margin=1.04)
    _render(bpy, sc, os.path.join(outdir, "07_print_plates.png"), log)
