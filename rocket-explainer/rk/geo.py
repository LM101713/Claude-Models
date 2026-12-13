"""Geometry and material helpers.

Everything is built from code: revolved profiles for the tanks, domes, skirts and
nozzles, swept tubes for the plumbing, and boxes for the brackets. Units are metres,
Z is up, the vehicle axis is the world Z axis.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = math.tau


# --------------------------------------------------------------------------- scene

def collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def link(obj, col):
    col.objects.link(obj)
    return obj


def empty(name, col, loc=(0, 0, 0), parent=None, size=0.3):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.location = loc
    link(e, col)
    if parent is not None:
        e.parent = parent
    return e


# ------------------------------------------------------------------------ materials

_MATS = {}


def mat(name, rgb, rough=0.55, metal=0.0, alpha=1.0):
    """Workbench reads diffuse_color, roughness and metallic straight off the material."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    if isinstance(rgb, str):
        rgb = hex_rgb(rgb)
    m.diffuse_color = (*rgb, alpha)
    m.roughness = rough
    m.metallic = metal
    _MATS[name] = m
    return m


def hex_rgb(h):
    """sRGB hex to the linear floats Blender stores."""
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def set_mat(obj, m):
    obj.data.materials.clear()
    obj.data.materials.append(m)
    return obj


# --------------------------------------------------------------------------- meshes

def _finish(name, bm, col, m=None, smooth=True, sharp_deg=32.0, loc=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    link(obj, col)
    if m is not None:
        set_mat(obj, m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(sharp_deg))
    if loc is not None:
        obj.location = loc
    return obj


def revolve(name, prof, col, m=None, segs=96, closed_profile=False, smooth=True,
            sharp_deg=32.0, loc=None, a0=0.0, a1=TAU):
    """Revolve a list of (r, z) points about Z.

    Points with r == 0 collapse to a single pole vertex, so a profile that starts and
    ends on the axis gives a closed, manifold solid.
    """
    bm = bmesh.new()
    full = abs((a1 - a0) - TAU) < 1e-6
    n = segs if full else segs + 1
    rings = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for (r, z) in prof:
            ring.append((r * ca, r * sa, z))
        rings.append(ring)
    # vertices, with shared poles
    vid = {}
    poles = {}
    for i, ring in enumerate(rings):
        for j, (x, y, z) in enumerate(ring):
            if prof[j][0] < 1e-7:
                if j not in poles:
                    poles[j] = bm.verts.new((0.0, 0.0, prof[j][1]))
                vid[(i, j)] = poles[j]
            else:
                vid[(i, j)] = bm.verts.new((x, y, z))
    np_ = len(prof)
    jr = range(np_) if closed_profile else range(np_ - 1)
    for i in range(segs):
        i2 = (i + 1) % n
        for j in jr:
            j2 = (j + 1) % np_
            quad = [vid[(i, j)], vid[(i2, j)], vid[(i2, j2)], vid[(i, j2)]]
            uniq = []
            for v in quad:
                if v not in uniq:
                    uniq.append(v)
            if len(uniq) >= 3:
                try:
                    bm.faces.new(uniq)
                except ValueError:
                    pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, col, m, smooth, sharp_deg, loc)


def revolve_fluted(name, prof, col, m=None, flutes=120, amp=0.006, segs_per=4, smooth=True):
    """Revolve with the radius rippled around the circumference: a tube-wall nozzle."""
    segs = flutes * segs_per
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = TAU * i / segs
        k = abs(math.cos(math.pi * flutes * i / segs))
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(((r + amp * k) * ca, (r + amp * k) * sa, z)) for (r, z) in prof])
    for i in range(segs):
        i2 = (i + 1) % segs
        for j in range(len(prof) - 1):
            bm.faces.new([rings[i][j], rings[i2][j], rings[i2][j + 1], rings[i][j + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, col, m, smooth, sharp_deg=75)


def bolt_ring(name, R, z, n, col, m, r=0.008, h=0.014, loc=(0, 0, 0), axis_rot=None):
    objs = []
    for k in range(n):
        a = TAU * k / n
        objs.append(cylinder(name + f'_{k}', r, h, col, m, loc=(R * math.cos(a), R * math.sin(a), z),
                             segs=6))
    o = join(objs, name)
    o.location = loc
    if axis_rot is not None:
        o.rotation_euler = axis_rot
    return o


def flange(name, p, d, r_pipe, col, m):
    """A short collar on a pipe at point p, facing direction d."""
    o = torus(name, r_pipe + 0.004, 0.009, col, m, loc=p, segs=24, minor=8)
    o.rotation_euler = Vector(d).normalized().to_track_quat('Z', 'Y').to_euler()
    return o


def helix(name, center, r_coil, r_wire, z0, z1, turns, col, m):
    pts = []
    n = int(turns * 24)
    for k in range(n + 1):
        t = k / n
        a = TAU * turns * t
        pts.append((center[0] + r_coil * math.cos(a), center[1] + r_coil * math.sin(a), z0 + (z1 - z0) * t))
    return tube(name, pts, r_wire, col, m, sides=8, smooth=False)


def box(name, size, col, m=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    obj = _finish(name, bm, col, m, smooth=False)
    obj.location = loc
    obj.rotation_euler = rot
    if bevel > 0:
        b = obj.modifiers.new('bevel', 'BEVEL')
        b.width = bevel
        b.segments = 2
        b.limit_method = 'ANGLE'
    return obj


def cylinder(name, r, h, col, m=None, loc=(0, 0, 0), rot=(0, 0, 0), segs=48, z0=None):
    """Closed cylinder along local Z, base at z0 (default centred)."""
    zb = -h / 2 if z0 is None else z0
    prof = [(0, zb), (r, zb), (r, zb + h), (0, zb + h)]
    obj = revolve(name, prof, col, m, segs=segs)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def sphere(name, r, col, m=None, loc=(0, 0, 0), segs=48, rings=24):
    prof = [(r * math.sin(math.pi * k / rings), -r * math.cos(math.pi * k / rings))
            for k in range(rings + 1)]
    prof[0] = (0, -r)
    prof[-1] = (0, r)
    obj = revolve(name, prof, col, m, segs=segs)
    obj.location = loc
    return obj


def torus(name, R, r, col, m=None, loc=(0, 0, 0), segs=64, minor=16):
    prof = [(R + r * math.cos(TAU * k / minor), r * math.sin(TAU * k / minor)) for k in range(minor)]
    obj = revolve(name, prof, col, m, segs=segs, closed_profile=True, sharp_deg=80)
    obj.location = loc
    return obj


# ------------------------------------------------------------------------ profiles

def ellipse_dome(r, depth, z_base, up=True, n=20):
    """Points of an elliptical dome from the rim (r, z_base) to the pole."""
    s = 1 if up else -1
    pts = []
    for k in range(n + 1):
        t = (math.pi / 2) * k / n
        pts.append((r * math.cos(t), z_base + s * depth * math.sin(t)))
    pts[-1] = (0.0, z_base + s * depth)
    return pts


def dome_z(r_at, r, depth, z_base, up=True):
    """Height of an elliptical dome surface at radius r_at."""
    q = max(0.0, 1 - (r_at / r) ** 2)
    return z_base + (1 if up else -1) * depth * math.sqrt(q)


# --------------------------------------------------------------------------- tubes

def _catmull(points, samples=8):
    pts = [Vector(p) for p in points]
    if len(pts) < 3:
        return pts
    out = []
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def path_points(points, smooth=True, samples=8):
    return _catmull(points, samples) if smooth else [Vector(p) for p in points]


def tube(name, points, radius, col, m=None, sides=16, smooth=True, samples=8, caps=True,
         radius_fn=None):
    """Sweep a circle along a polyline (Catmull-Rom smoothed), parallel-transport frames."""
    pts = path_points(points, smooth, samples)
    # drop duplicates
    clean = [pts[0]]
    for p in pts[1:]:
        if (p - clean[-1]).length > 1e-5:
            clean.append(p)
    pts = clean
    bm = bmesh.new()
    tangents = []
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i - 1])
        tangents.append(t.normalized())
    up = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tangents[0].cross(up).normalized()
    rings = []
    total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)) or 1.0
    acc = 0.0
    for i, p in enumerate(pts):
        t = tangents[i]
        if i > 0:
            acc += (pts[i] - pts[i - 1]).length
            # parallel transport
            nrm = nrm - t * nrm.dot(t)
            if nrm.length < 1e-8:
                nrm = t.orthogonal()
            nrm.normalize()
        bin_ = t.cross(nrm).normalized()
        rr = radius if radius_fn is None else radius_fn(acc / total)
        ring = []
        for k in range(sides):
            a = TAU * k / sides
            ring.append(bm.verts.new(p + (nrm * math.cos(a) + bin_ * math.sin(a)) * rr))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    if caps:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, col, m, smooth=True, sharp_deg=60)


def polyline_length(pts):
    return sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))


# ------------------------------------------------------------------------ modifiers

def auto_smooth_group(angle_deg=35.0):
    """Geometry-nodes 'smooth by angle' that runs after solidify / boolean modifiers."""
    name = f'GN_autosmooth_{int(angle_deg)}'
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput')
    go = ng.nodes.new('NodeGroupOutput')
    f = ng.nodes.new('GeometryNodeSetShadeSmooth')
    f.domain = 'FACE'
    f.inputs['Shade Smooth'].default_value = True
    e = ng.nodes.new('GeometryNodeSetShadeSmooth')
    e.domain = 'EDGE'
    ang = ng.nodes.new('GeometryNodeInputMeshEdgeAngle')
    cmp_ = ng.nodes.new('FunctionNodeCompare')
    cmp_.data_type = 'FLOAT'
    cmp_.operation = 'LESS_THAN'
    cmp_.inputs[1].default_value = math.radians(angle_deg)
    L = ng.links.new
    L(gi.outputs[0], f.inputs['Geometry'])
    L(f.outputs[0], e.inputs['Geometry'])
    L(ang.outputs['Unsigned Angle'], cmp_.inputs[0])
    L(cmp_.outputs[0], e.inputs['Shade Smooth'])
    L(e.outputs[0], go.inputs[0])
    return ng


def add_autosmooth(obj, angle_deg=35.0):
    if obj.type != 'MESH':
        return
    m = obj.modifiers.new('autosmooth', 'NODES')
    m.node_group = auto_smooth_group(angle_deg)
    return m


def solidify(obj, t, offset=-1.0):
    s = obj.modifiers.new('solid', 'SOLIDIFY')
    s.thickness = t
    s.offset = offset
    s.use_even_offset = True
    s.use_quality_normals = True
    return s


def bool_cut(obj, cutter, solver='MANIFOLD'):
    b = obj.modifiers.new('cut', 'BOOLEAN')
    b.operation = 'DIFFERENCE'
    b.object = cutter
    b.solver = solver
    return b


def array_polar(obj, count, axis_obj=None):
    """Radial array about the object's own origin Z (uses an empty)."""
    col = obj.users_collection[0]
    e = axis_obj or empty(obj.name + '_ax', col, obj.location)
    e.rotation_euler = (0, 0, TAU / count)
    a = obj.modifiers.new('polar', 'ARRAY')
    a.use_relative_offset = False
    a.use_object_offset = True
    a.offset_object = e
    a.count = count
    return a


def join(objs, name):
    """Apply modifiers and join meshes into one object (kept in the first one's collection)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev)
        me.transform(o.matrix_world)
        for m in me.materials:
            if m not in mats:
                mats.append(m)
        remap = [mats.index(m) for m in me.materials] if me.materials else [0]
        tmp = bmesh.new()
        tmp.from_mesh(me)
        for f in tmp.faces:
            f.material_index = remap[f.material_index] if f.material_index < len(remap) else 0
        tme = bpy.data.meshes.new('tmp')
        tmp.to_mesh(tme)
        tmp.free()
        bm.from_mesh(tme)
        bpy.data.meshes.remove(tme)
        bpy.data.meshes.remove(me)
    col = objs[0].users_collection[0]
    for o in objs:
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    link(obj, col)
    return obj
