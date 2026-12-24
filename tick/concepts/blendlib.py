"""Small Blender helpers for the TICK concept renders."""
import math

import bpy  # noqa: I001  (bpy must load before bmesh)
import bmesh
from mathutils import Matrix, Vector
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

COL = {"graphite": "34373C", "mid": "50545B", "green": "7CC427", "light": "9A9DA3", "spring": "F2A33A", "backdrop": "BDBDBB"}


def lin(h):
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, hexcol, rough=0.5, layer_axis="Z", round_r=0.22):
    """printed-plastic look: 0.2 mm layer lines, edges softened by a bevel shader"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexcol)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.42
    bev = N.new("ShaderNodeBevel")
    bev.samples = 3
    bev.inputs["Radius"].default_value = round_r
    if layer_axis:
        tc, sep = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ")
        mul, sin, bump = N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeBump")
        mul.operation, sin.operation = "MULTIPLY", "SINE"
        mul.inputs[1].default_value = 2 * math.pi / 0.2
        L.new(tc.outputs["Object"], sep.inputs[0])
        L.new(sep.outputs[layer_axis], mul.inputs[0])
        L.new(mul.outputs[0], sin.inputs[0])
        L.new(sin.outputs[0], bump.inputs["Height"])
        bump.inputs["Strength"].default_value = 0.07
        bump.inputs["Distance"].default_value = 0.03
        L.new(bev.outputs[0], bump.inputs["Normal"])
        L.new(bump.outputs[0], b.inputs["Normal"])
    else:
        L.new(bev.outputs[0], b.inputs["Normal"])
    return m


def outward(bm):
    """consistent, outward-facing normals (recalc alone can leave a mirrored solid inside-out)"""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)


def _loops(poly):
    p = orient(poly.simplify(0.004))
    for r in [p.exterior] + list(p.interiors):
        c = list(r.coords)[:-1]
        out = [c[0]]
        for q in c[1:]:
            if math.dist(q, out[-1]) > 0.012:
                out.append(q)
        yield out


def prism(name, poly, z0, z1, mat=None, b0=0.0, b1=0.0, seg=1, plan=False):
    """extrude shapely polygon(s); b0/b1 bevel the rims; plan=True maps (x, y, z) -> (x, z, y): product upright"""
    polys = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    bm = bmesh.new()
    for p in polys:
        if p.area < 0.05:
            continue
        edges = []
        for c in _loops(p):
            v = [bm.verts.new((x, y, z0)) for x, y in c]
            edges += [bm.edges.new((v[i], v[(i + 1) % len(v)])) for i in range(len(v))]
        r = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
        faces = [f for f in r["geom"] if isinstance(f, bmesh.types.BMFace)]
        ext = bmesh.ops.extrude_face_region(bm, geom=faces)
        bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for z, b in ((z0, b0), (z1, b1)):
        if b:
            rim = [e for e in bm.edges if all(abs(v.co.z - z) < 1e-6 for v in e.verts) and len(e.link_faces) == 2
                   and e.calc_face_angle(0) > 0.5]
            bmesh.ops.bevel(bm, geom=rim, offset=b, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=False)
    if plan:
        for v in bm.verts:
            x, y, z = v.co
            v.co = (x, z, y)
    outward(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return add(name, me, mat)


def add(name, me, mat=None, smooth=28):
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    for f in me.polygons:
        f.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    return ob


def lathe(name, prof, mat=None, seg=160, center=(0, 0), plan=False):
    """revolve [(r, z)...] (closed profile, r = 0 allowed at the ends) about z"""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r < 1e-6:
            rings.append([bm.verts.new((center[0], center[1], z))])
        else:
            rings.append([bm.verts.new((center[0] + r * math.cos(2 * math.pi * i / seg), center[1] + r * math.sin(2 * math.pi * i / seg), z))
                          for i in range(seg)])
    closed = prof[0][0] > 1e-6
    pairs = list(zip(rings[:-1], rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for i in range(seg):
            j = (i + 1) % seg
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            u = list(dict.fromkeys(q))
            if len(u) >= 3:
                bm.faces.new(u)
    if plan:
        for v in bm.verts:
            x, y, z = v.co
            v.co = (x, z, y)
    outward(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return add(name, me, mat)


def K_bad(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    n = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.free()
    return n


def boolean(a, b, op="DIFFERENCE"):
    md = a.modifiers.new("b", "BOOLEAN")
    md.operation, md.object, md.solver = op, b, "MANIFOLD"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
    a.modifiers.clear()
    old = a.data
    a.data = me
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(b)
    bad = K_bad(me)
    if bad:
        print('OPEN EDGES', a.name, bad)
    if not me.polygons:
        raise RuntimeError(f"boolean emptied {a.name}")
    for f in me.polygons:
        f.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(28))
    return a


def text(body, size, z0, z1, x, y, bold=True, mat=None, plan=False, flip=False, spacing=1.0):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = body, size, "CENTER", "CENTER"
    cu.space_character = spacing
    cu.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/Inter-Bold.otf")
    cu.extrude, cu.resolution_u = (z1 - z0) / 2, 6
    t = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(t)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t)
    for v in me.vertices:
        a, b, c = v.co
        a = -a if flip else a
        a, b, c = a + x, b + y, c + (z0 + z1) / 2
        v.co = (a, c, b) if plan else (a, b, c)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    outward(bm)
    bm.to_mesh(me)
    bm.free()
    return add("t", me, mat)


def look(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def light(loc, target, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA")
    l.size, l.energy, l.color = size, power, color
    o = bpy.data.objects.new("a", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look(o, target)


def studio(back=COL["backdrop"], y_wall=260.0):
    R, seg = 200.0, 24
    prof = [(-900.0, 0.0)] + [(y_wall + R * math.sin(math.pi / 2 * i / seg), R - R * math.cos(math.pi / 2 * i / seg)) for i in range(seg + 1)]
    prof.append((y_wall + R, 1400.0))
    v = [(x, y, z) for x in (-1500.0, 1500.0) for y, z in prof]
    n = len(prof)
    me = bpy.data.meshes.new("bg")
    me.from_pydata(v, [], [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)])
    m = bpy.data.materials.new("bg")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = lin(back)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.75
    add("bg", me, m)
    light((-170, -120, 230), (0, 0, 10), 130, 6.5e5)
    light((210, -60, 120), (0, 0, 10), 90, 1.6e5, (0.93, 0.96, 1))
    light((30, 220, 190), (0, 0, 15), 160, 4.0e5)


def render(path, loc, target, lens=85, ortho=None, res=(1600, 1000), samples=72, world=0.32, clear=False):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("c")
    cam.lens, cam.clip_end = lens, 6000
    if ortho:
        cam.type, cam.ortho_scale = "ORTHO", ortho
    o = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(o)
    o.location = loc
    look(o, target)
    sc.camera = o
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, True, 6
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold, sc.cycles.adaptive_min_samples = True, 0.06, 6
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = lin("DADAD8")
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = world
    sc.render.film_transparent = clear
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def volume(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    v = abs(bm.calc_volume())
    bm.free()
    return v


def move(obs, d):
    for o in obs:
        o.location = Vector(o.location) + Vector(d)
