"""
Geometry helpers: 2D outlines, bmesh solids, exact booleans, mesh statistics.

All solids are built as closed bmesh lofts of polygon rings and combined with Blender's Manifold
boolean solver (Blender 4.5 or newer), so every part comes out as one closed shell.
"""

import math

import bpy  # noqa: F401  (bpy must be imported before bmesh/mathutils)
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

COLL = {}


# =====================================================================================
# 2D outlines (lists of (a, b) tuples, counter-clockwise)
# =====================================================================================


def area2d(pts):
    s = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        s += x0 * y1 - x1 * y0
    return s / 2


def ccw(pts):
    return pts if area2d(pts) > 0 else list(reversed(pts))


def circle(cx, cy, r, seg=64, start=0.0):
    return [(cx + r * math.cos(start + 2 * math.pi * i / seg),
             cy + r * math.sin(start + 2 * math.pi * i / seg)) for i in range(seg)]


def arc(cx, cy, r, a0, a1, n):
    """n+1 points from angle a0 to a1 (radians, any direction)."""
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def rrect(x0, x1, y0, y1, r, seg=8):
    r = min(r, (x1 - x0) / 2 - 1e-4, (y1 - y0) / 2 - 1e-4)
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180),
                       (x1 - r, y0 + r, 270)):
        pts += arc(cx, cy, r, math.radians(a0), math.radians(a0 + 90), seg)
    return pts


# =====================================================================================
# Solids
# =====================================================================================


def collection(name, parent=None):
    if name in bpy.data.collections:
        c = bpy.data.collections[name]
    else:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    COLL[name] = c
    return c


def obj_from_bm(name, bm, coll=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    (coll or COLL["_work"]).objects.link(ob)
    return ob


def loft(name, rings, coll=None):
    """Solid from stacked rings [(z, [(x, y), ...]), ...]; all rings the same count."""
    rings = [(z, ccw(list(poly))) for z, poly in rings]
    bm = bmesh.new()
    vr = [[bm.verts.new((x, y, z)) for (x, y) in poly] for z, poly in rings]
    n = len(vr[0])
    for a, b in zip(vr[:-1], vr[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(vr[0])))
    bm.faces.new(vr[-1])
    return obj_from_bm(name, bm, coll)


def prism(name, poly, z0, z1, coll=None):
    return loft(name, [(z0, poly), (z1, poly)], coll)


SWAP_YZ = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def loft_y(name, rings, coll=None):
    """Solid from rings in the XZ plane stacked along Y: [(y, [(x, z), ...]), ...]."""
    ob = loft(name, rings, coll)
    ob.data.transform(SWAP_YZ)
    ob.data.flip_normals()
    ob.data.update()
    return ob


def prism_y(name, poly_xz, y0, y1, coll=None):
    return loft_y(name, [(min(y0, y1), poly_xz), (max(y0, y1), poly_xz)], coll)


SWAP_XZ = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))


def prism_x(name, poly_zy, x0, x1, coll=None):
    """Prism along X of a profile given as (z, y) points."""
    ob = prism(name, poly_zy, min(x0, x1), max(x0, x1), coll)
    # built as (x=z_prof, y=y, z=x_extrude); swap X and Z
    ob.data.transform(SWAP_XZ)
    ob.data.flip_normals()
    ob.data.update()
    return ob


def apply_bool(target, cutter, op, delete_cutter=True):
    m = target.modifiers.new("b", "BOOLEAN")
    m.operation = op
    m.solver = "MANIFOLD"
    m.object = cutter
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    target.modifiers.clear()
    old = target.data
    target.data = me
    me.name = target.name
    bpy.data.meshes.remove(old)
    if delete_cutter:
        cm = cutter.data
        bpy.data.objects.remove(cutter)
        if cm.users == 0:
            bpy.data.meshes.remove(cm)
    return target


def union(target, *others):
    for o in others:
        apply_bool(target, o, "UNION")
    return target


def cut(target, *others):
    for o in others:
        apply_bool(target, o, "DIFFERENCE")
    return target


def join_cutters(name, objs):
    """Merge several (disjoint) cutter solids into one object: one boolean instead of many."""
    bm = bmesh.new()
    for o in objs:
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bpy.data.objects.remove(o)
    return obj_from_bm(name, bm)


def text_solid(name, body, size, z0, z1, cx=0.0, cy=0.0, mirror_x=False, spacing=1.0, rot=0.0):
    cu = bpy.data.curves.new(name + "_curve", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_character = spacing
    cu.extrude = (z1 - z0) / 2
    cu.resolution_u = 4
    try:
        cu.font = bpy.data.fonts.load("<builtin>") if "Bfont" not in bpy.data.fonts else \
            bpy.data.fonts["Bfont"]
    except RuntimeError:
        pass
    ob = bpy.data.objects.new(name + "_txt", cu)
    COLL["_work"].objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    sx = -1 if mirror_x else 1
    me.transform(Matrix.Translation((cx, cy, (z0 + z1) / 2)) @ Matrix.Rotation(rot, 4, "Z")
                 @ Matrix.Diagonal((sx, 1, 1, 1)))
    if mirror_x:
        me.flip_normals()
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    return obj_from_bm(name, bm)


# =====================================================================================
# Measurement
# =====================================================================================


def mesh_stats(ob, mat=None):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform((mat or Matrix()) @ ob.matrix_world)
    vol = bm.calc_volume(signed=True)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    seen, shells = set(), 0
    for v in bm.verts:
        if v.index in seen:
            continue
        shells += 1
        stack = [v]
        seen.add(v.index)
        while stack:
            w = stack.pop()
            for e in w.link_edges:
                o = e.other_vert(w)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
    co = [v.co for v in bm.verts]
    bb = [min(c.x for c in co), min(c.y for c in co), min(c.z for c in co),
          max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)]
    area = sum(f.calc_area() for f in bm.faces)
    nf = len(bm.faces)
    bm.free()
    return dict(volume_mm3=vol, nonmanifold_edges=nonman, shells=shells, bbox=bb,
                area_mm2=area, faces=nf)


def world_tris(ob, mat=None):
    me = ob.data
    me.calc_loop_triangles()
    M = (mat or Matrix()) @ ob.matrix_world
    verts = [M @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    return verts, tris


def overhang_scan(verts, tris, limit_deg=45.0, z_bed=0.0):
    """Down-facing area steeper than the limit, in print orientation, bed face excluded.
    Returns (flat, steep) lists of (area, centre)."""
    lim = -math.cos(math.radians(90 - limit_deg)) - 0.01
    flat, steep = [], []
    for t in tris:
        a, b, c = (verts[i] for i in t)
        n = (b - a).cross(c - a)
        area = n.length / 2
        if area < 1e-9:
            continue
        n.normalize()
        zc = (a.z + b.z + c.z) / 3
        if zc < z_bed + 0.05:
            continue
        if n.z < -0.999:
            flat.append((area, (a + b + c) / 3))
        elif n.z < lim:
            steep.append((area, (a + b + c) / 3))
    return flat, steep


def cluster(items, cell=2.5):
    groups = []
    for area, c in items:
        for g in groups:
            if abs(g["z"] - c.z) < 0.3 and g["lo"][0] - cell <= c.x <= g["hi"][0] + cell and \
                    g["lo"][1] - cell <= c.y <= g["hi"][1] + cell:
                g["area"] += area
                g["lo"] = [min(g["lo"][i], c[i]) for i in range(3)]
                g["hi"] = [max(g["hi"][i], c[i]) for i in range(3)]
                break
        else:
            groups.append(dict(area=area, z=c.z, lo=list(c), hi=list(c)))
    return sorted(groups, key=lambda g: -g["area"])


def V(*a):
    return Vector(a)
