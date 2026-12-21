"""
The Blender project: a rig driven by the real linkage geometry, contents, studio, cameras,
animation and renders.

One control object, FL05_CONTROL, has four sliders (0..1): open_R, open_L, lid_R, lid_L.
Drivers turn them into arm angles, and each shell's position is computed from its arm angle
with the arm length. Nothing is animated independently of the mechanism.
"""

import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import geom as G
from . import kinematics as K
from . import parts as PT
from .params import D, P, wing_offset

COL = {"graphite": "2A2C30", "bone": "D8D3C8", "orange": "FF6A13", "desk": "DAD6CF", "steel": "A9ADB3",
       "black": "141518", "pei": "26262A"}
LID_OPEN = 103.0
C = {}


# =====================================================================================
# helpers
# =====================================================================================


def lin(h):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return tuple(f(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    C[name] = c
    return c


def plastic(name, hexcol, rough, bump=0.10):
    """Matte filament: 0.2 mm layer lines along the part's own Z, fine texture on flat faces."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexcol)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.4
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], sep.inputs[0])
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 2 * math.pi / 0.2
    l.new(sep.outputs["Z"], mul.inputs[0])
    sin = n.new("ShaderNodeMath")
    sin.operation = "SINE"
    l.new(mul.outputs[0], sin.inputs[0])
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.0
    noise.inputs["Detail"].default_value = 5.0
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    # flat faces (object-space normal along Z) get the bed/top texture, walls get layer lines
    sn = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Normal"], sn.inputs[0])
    ab = n.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    l.new(sn.outputs["Z"], ab.inputs[0])
    gt = n.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.98
    l.new(ab.outputs[0], gt.inputs[0])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    l.new(gt.outputs[0], mix.inputs["Factor"])
    l.new(sin.outputs[0], mix.inputs["A"])
    l.new(noise.outputs["Fac"], mix.inputs["B"])
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.03
    l.new(mix.outputs["Result"], bp.inputs["Height"])
    l.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def simple(name, hexcol, rough=0.5, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexcol)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    return m


def mesh_for(ob, mat, name=None, shift=None):
    me = ob.data.copy()
    me.name = name or ob.name
    if shift is not None:
        me.transform(Matrix.Translation(shift))
    me.materials.clear()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(28))
    return me


def obj(name, data, c, mat=None, parent=None):
    o = bpy.data.objects.new(name, data)
    c.objects.link(o)
    if mat is not None:
        o.matrix_world = Matrix(mat) if not isinstance(mat, Matrix) else mat
    if parent:
        o.parent = parent
    return o


def look(o, tgt):
    o.rotation_euler = (Vector(tgt) - o.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, loc, tgt, lens=70, ortho=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start, cd.clip_end = 1.0, 8000.0
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    o = obj(name, cd, C["FL05_Cameras"])
    o.location = loc
    look(o, tgt)
    return o


def area(name, loc, tgt, size, power, c="FL05_Studio"):
    lt = bpy.data.lights.new(name, "AREA")
    lt.shape = "RECTANGLE"
    lt.size, lt.size_y, lt.energy = size[0], size[1], power
    o = obj(name, lt, C[c])
    o.location = loc
    look(o, tgt)
    return o


# =====================================================================================
# rig
# =====================================================================================


def drive(o, path, idx, expr, ctrl, props):
    dr = (o.driver_add(path, idx) if idx is not None else o.driver_add(path)).driver
    dr.type = "SCRIPTED"
    for v, prop in props.items():
        x = dr.variables.new()
        x.name = v
        x.targets[0].id = ctrl
        x.targets[0].data_path = f'["{prop}"]'
    dr.expression = expr


def build_rig(meshes, c):
    ctrl = bpy.data.objects.new("FL05_CONTROL", None)
    ctrl.empty_display_type = "SINGLE_ARROW"
    ctrl.empty_display_size = 40
    ctrl.location = (0, 0, 90)
    c.objects.link(ctrl)
    for k in ("open_R", "open_L", "lid_R", "lid_L"):
        ctrl[k] = 0.0
        ctrl.id_properties_ui(k).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description={
            "open": "0 closed, 1 open: turns the arms from 135 to 45 degrees",
            "lid_": "0 shut, 1 against its stop (103 degrees)"}[k[:4]])
    out = {"ctrl": ctrl, "Base": obj("FL05_Base", meshes["Base"], c)}
    a0, da = math.radians(D.TH_CLOSED), math.radians(D.TH_CLOSED - D.TH_OPEN)
    th = f"({a0:.8f}-{da:.8f}*o)"
    for tag, sgn in (("R", 1), ("L", -1)):
        piv = bpy.data.objects.new(f"FL05_Half_{tag}", None)
        piv.empty_display_size = 15
        c.objects.link(piv)
        piv.rotation_euler = (0, 0, 0 if sgn > 0 else math.pi)
        drive(piv, "location", 0, f"{sgn * D.L:.8f}*(cos{th}-({math.cos(a0):.8f}))", ctrl, {"o": f"open_{tag}"})
        drive(piv, "location", 2, f"{D.L:.8f}*(sin{th}-{math.sin(a0):.8f})", ctrl, {"o": f"open_{tag}"})
        out[f"Half_{tag}"] = piv
        out[f"Shell_{tag}"] = obj(f"FL05_Shell_{tag}", meshes["Shell"], c, parent=piv)
        t = obj(f"FL05_Tray_{tag}", meshes["Tray_Grid" if tag == "R" else "Tray_Lanes"], c, parent=piv)
        t.location = (0, 0, -P.TRAY_REST)
        out[f"Tray_{tag}"] = t
        ld = obj(f"FL05_Lid_{tag}", meshes["Lid"], c, parent=piv)
        ld.location = (P.HX, 0, P.HZ)
        drive(ld, "rotation_euler", 1, f"{math.radians(LID_OPEN):.8f}*p", ctrl, {"p": f"lid_{tag}"})
        out[f"Lid_{tag}"] = ld
        for i, (xb, zb) in enumerate(D.BASE_PINS):
            for side, sn in ((1, "B"), (-1, "F")):
                nm = f"Arm_{tag}_{'Inner' if i == 0 else 'Outer'}_{sn}"
                a = obj("FL05_" + nm, meshes["Arm"], c)
                a.location = (sgn * xb, 0, zb)
                a.rotation_euler = (0 if side > 0 else math.pi, 0, 0 if sgn > 0 else math.pi)
                drive(a, "rotation_euler", 1, f"-{th}", ctrl, {"o": f"open_{tag}"})
                out[nm] = a
    return out


def pose(ctrl, oR, oL, lR=0.0, lL=0.0):
    ctrl["open_R"], ctrl["open_L"], ctrl["lid_R"], ctrl["lid_L"] = map(float, (oR, oL, lR, lL))
    ctrl.update_tag()
    bpy.context.view_layer.update()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)


def check_rig(rig):
    """The Blender drivers and the validated kinematics must put every part in the same place."""
    worst = 0.0
    for oR, oL, lR, lL in ((0, 0, 0, 0), (0.25, 0.5, 0.3, 0), (0.5, 1, 1, 0.6), (1, 1, 1, 1)):
        pose(rig["ctrl"], oR, oL, lR, lL)
        want = K.assembly(135 - 90 * oR, 135 - 90 * oL, LID_OPEN * lR, LID_OPEN * lL)
        for k, (part, m) in want.items():
            m = m.copy()
            if part == "Lid":
                m = m @ K.T(P.HX, 0, P.HZ)
            worst = max(worst, float(np.abs(np.array(rig[k].matrix_world) - m).max()))
    print(f"rig vs validated kinematics: largest difference {worst:.5f} mm over 4 poses, 13 bodies")
    if worst > 0.01:
        raise RuntimeError("the Blender rig does not match the validated mechanism")
    return worst


def animate(ctrl, sc):
    """240 frames at 30 fps: halves over, lids up, pause, lids down, halves home."""
    sc.frame_start, sc.frame_end, sc.render.fps = 1, 240, 30
    keys = {"open_R": ((1, 0), (18, 0), (60, 1), (182, 1), (224, 0), (240, 0)),
            "open_L": ((1, 0), (18, 0), (60, 1), (182, 1), (224, 0), (240, 0)),
            "lid_R": ((1, 0), (66, 0), (92, 1), (148, 1), (172, 0), (240, 0)),
            "lid_L": ((1, 0), (72, 0), (98, 1), (152, 1), (176, 0), (240, 0))}
    for k, ks in keys.items():
        for f, v in ks:
            ctrl[k] = float(v)
            ctrl.keyframe_insert(f'["{k}"]', frame=f)
    act = ctrl.animation_data.action
    try:
        curves = act.fcurves
    except AttributeError:
        curves = act.layers[0].strips[0].channelbag(ctrl.animation_data.action_slot).fcurves
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "SINE"
            kp.easing = "EASE_IN_OUT"


# =====================================================================================
# contents (props, not part of the product)
# =====================================================================================


def lathe(name, prof, seg=24):
    """Solid of revolution about Z from [(r, z), ...], bottom to top."""
    return G.loft(name, [(z, G.circle(0, 0, max(r, 0.01), seg)) for r, z in prof])


def prop_meshes(mats):
    def m(o, mat):
        me = mesh_for(o, mat, "prop_" + o.name)
        bpy.data.objects.remove(o)
        return me

    def screw(L):
        s = lathe("screw", [(1.2, 0), (1.45, 0.4), (1.45, L), (2.75, L + 0.01), (2.75, L + 2.7), (2.45, L + 3.0)])
        s = G.cut(s, G.prism("hex", G.circle(0, 0, 1.44, 6), L + 1.2, L + 4))
        s.data.transform(Matrix.Translation((0, 0, -L / 2 - 1)))
        return s

    nut = G.cut(G.prism("nut", G.circle(0, 0, 3.17, 6), -1.2, 1.2), G.prism("h", G.circle(0, 0, 1.5, 20), -2, 2))
    washer = G.cut(G.prism("washer", G.circle(0, 0, 3.5, 28), -0.3, 0.3), G.prism("h", G.circle(0, 0, 1.6, 20), -2, 2))
    led = lathe("led", [(2.9, 0), (2.9, 1.0), (2.5, 1.01), (2.5, 6.0), (2.2, 7.3), (1.4, 8.1), (0.4, 8.5)])
    cap = lathe("cap", [(2.4, 0), (2.5, 0.3), (2.5, 9.5), (2.3, 10)])
    for o, h in ((led, 4), (cap, 5)):
        o.data.transform(Matrix.Translation((0, 0, -h)))
    res = lathe("res", [(0.3, -7), (0.3, -3.2), (1.2, -3.1), (1.2, -2), (0.95, -1.8), (0.95, 1.8), (1.2, 2), (1.2, 3.1),
                        (0.3, 3.2), (0.3, 7)], 14)
    return {
        "screw8": m(screw(8), mats["steel"]), "screw12": m(screw(12), mats["dark"]),
        "nut": m(nut, mats["steel"]), "washer": m(washer, mats["steel"]),
        "led": m(led, mats["red"]), "cap": m(cap, mats["navy"]), "res": m(res, mats["tan"])}


def big_props(mats, c, parentR, parentL):
    def put(o, mat, loc, rot, name, parent=None):
        me = mesh_for(o, mat, "prop_" + name)
        bpy.data.objects.remove(o)
        q = obj("Prop_" + name, me, c, parent=parent)
        q.location = loc
        q.rotation_euler = rot
        return q

    z0 = P.FLOOR
    # full-length lane of the base: a 138 mm mechanical pencil and a hex key
    y_l = -D.Y_BASE_IN + P.LANE / 2
    pen = lathe("pencil", [(0.4, 0), (0.5, 3), (1.8, 4), (3.9, 16), (3.9, 118), (3.4, 119), (3.4, 130), (2.6, 130.5),
                           (2.6, 138)], 28)
    put(pen, mats["black"], (-68.5, y_l - 3.5, z0 + 4.0), (0, math.pi / 2, 0), "Pencil")
    hk = [Vector((0, 0, 0)), Vector((62, 0, 0)), Vector((66, 4, 0)), Vector((66, 12, 0))]
    cu = bpy.data.curves.new("key", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 1.5, 1
    sp = cu.splines.new("POLY")
    sp.points.add(3)
    for p_, q in zip(sp.points, hk):
        p_.co = (*q, 1)
    cu.materials.append(mats["dark"])
    k = obj("Prop_HexKey", cu, c)
    k.location, k.rotation_euler = (-6, y_l + 6.5, z0 + 1.7), (math.pi, 0, 0)
    # bins
    tape = G.cut(G.prism("tape", G.circle(0, 0, 24, 72), 0, 15), G.prism("h", G.circle(0, 0, 14, 72), -1, 20))
    put(tape, mats["tape"], (-37, 13, z0), (0, 0, 0), "Tape")
    meas = G.loft("measure", [(0, G.rrect(-21, 21, -20, 20, 8)), (1, G.rrect(-22, 22, -21, 21, 9)),
                              (21, G.rrect(-22, 22, -21, 21, 9)), (23, G.rrect(-20, 20, -19, 19, 7))])
    put(meas, mats["orange_s"], (32, 13, z0), (0, 0, 0.12), "Measure")
    btn = G.loft("btn", [(0, G.rrect(-7, 7, -7, 7, 6.9)), (0.8, G.rrect(-7, 7, -7, 7, 6.9))])
    put(btn, mats["black"], (32, 13, z0 + 23), (0, 0, 0.12), "Measure_label")
    # lanes tray (left half): eraser, USB sticks, chalk marker
    zt = P.TRAY_Z0 + P.TRAY_FLOOR - P.TRAY_REST
    er = G.loft("eraser", [(0, G.rrect(-8, 8, -13, 13, 2)), (11, G.rrect(-8, 8, -13, 13, 2))])
    put(er, mats["white"], (18, 31, zt), (0, 0, 0.06), "Eraser", parentL)
    sl = G.loft("sleeve", [(0, G.rrect(-8.3, 8.3, -10, 6, 1)), (11.4, G.rrect(-8.3, 8.3, -10, 6, 1))])
    put(sl, mats["navy"], (18.2, 28, zt), (0, 0, 0.06), "Eraser_sleeve", parentL)
    for i, (y, r) in enumerate(((-38, 0.10), (-26, -0.05))):
        us = G.loft("usb", [(0, G.rrect(-9, 9, -4.5, 4.5, 2)), (7, G.rrect(-9, 9, -4.5, 4.5, 2))])
        put(us, mats["black"], (15.5, y, zt), (0, 0, r), f"USB_{i}", parentL)
        pl = G.prism("plug", G.rrect(8, 18, -3.5, 3.5, 0.3), 2, 5)
        put(pl, mats["steel"], (15.5, y, zt), (0, 0, r), f"USB_plug_{i}", parentL)
    for i, x in enumerate((41, 52)):
        mk = lathe("marker", [(4.6, 0), (4.8, 1), (4.8, 32), (5.2, 32.2), (5.2, 60), (4.8, 62)], 32)
        put(mk, (mats["orange_s"], mats["navy"])[i], (x, -31 + 3 * i, zt + 5.2), (-math.pi / 2, 0, 0.02), f"Marker_{i}", parentL)


def fill_small(rig, props, c):
    """Drop the small parts into the six cells with rigid-body physics, then freeze them."""
    sc = bpy.context.scene
    rnd = random.Random(5)
    piv, tray = rig["Half_R"], rig["Tray_R"]
    pose(rig["ctrl"], 0, 0)
    bpy.ops.rigidbody.world_add()
    sc.gravity = (0, 0, -9800)
    rw = sc.rigidbody_world
    rw.substeps_per_frame, rw.solver_iterations = 20, 20
    rw.point_cache.frame_start, rw.point_cache.frame_end = 1, 90
    vl = bpy.context.view_layer

    def rb(o, kind, shape):
        for s in bpy.context.selected_objects:
            s.select_set(False)
        vl.objects.active = o
        o.select_set(True)
        bpy.ops.rigidbody.object_add(type=kind)
        o.rigid_body.collision_shape = shape
        o.rigid_body.use_margin = True
        o.rigid_body.collision_margin = 0.05
        o.rigid_body.friction = 0.6
        o.rigid_body.restitution = 0.1

    col = obj("tmp_tray", tray.data, c)
    col.matrix_world = tray.matrix_world.copy()
    rb(col, "PASSIVE", "MESH")
    w, dv = P.TRAY_WALL, P.DIV
    yi = D.Y_TRAY - w
    cy = (2 * yi - 2 * dv) / 3
    xm = (P.TRAY_X0 + P.TRAY_X1) / 2
    cx = ((P.TRAY_X0 + w + xm) / 2 + 2.5, (xm + P.TRAY_X1 - w) / 2 + 0.4)
    ys = (-yi + cy / 2, 0.0, yi - cy / 2)
    plan = {(0, 0): ("screw8", 28), (0, 1): ("nut", 30), (0, 2): ("led", 14),
            (1, 0): ("screw12", 24), (1, 1): ("washer", 30), (1, 2): ("res", 24)}
    items = []
    for (i, j), (kind, n) in plan.items():
        for k in range(n):
            o = obj(f"Prop_{kind}_{i}{j}_{k:02d}", props[kind], c)
            o.location = (cx[i] + rnd.uniform(-5, 5), ys[j] + rnd.uniform(-7, 7), 44 + 6.0 * (k // 2) + rnd.uniform(0, 2))
            o.rotation_euler = (rnd.uniform(1.2, 1.9), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))
            rb(o, "ACTIVE", "CONVEX_HULL")
            o.rigid_body.mass = 0.001
            items.append(o)
    for f in range(1, 91):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    done = {o: o.evaluated_get(dg).matrix_world.copy() for o in items}
    sc.frame_set(1)
    kept = 0
    for o, m in done.items():
        p = m.translation
        ok = P.TRAY_X0 < p.x < P.TRAY_X1 and abs(p.y) < 50 and P.TRAY_Z0 < p.z < P.TRAY_Z1 - 3
        for s in bpy.context.selected_objects:
            s.select_set(False)
        vl.objects.active = o
        o.select_set(True)
        bpy.ops.rigidbody.object_remove()
        if not ok:
            bpy.data.objects.remove(o)
            continue
        kept += 1
        o.parent = piv
        o.matrix_parent_inverse = Matrix()
        o.matrix_basis = m
    bpy.data.objects.remove(col)
    bpy.ops.rigidbody.world_remove()
    sc.gravity = (0, 0, -9.81)
    print(f"contents: {kept} of {len(items)} small parts settled in their cells")


# =====================================================================================
# scene
# =====================================================================================


def static(rig_like, meshes, c, inst, prefix, moves=None):
    """Loose copies of parts at given matrices (exploded view, plates, cutaway)."""
    for k, (part, m) in inst.items():
        mm = np.array(m, float)
        if moves and k in moves:
            mm = K.T(*moves[k]) @ mm
        if part == "Lid":
            mm = mm @ K.T(P.HX, 0, P.HZ)
        obj(f"{prefix}_{k}", meshes[part], c, Matrix(mm.tolist()))


def build(parts, out, render=False, film=False, samples=160, shots=()):
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.001
    sc.unit_settings.length_unit = "MILLIMETERS"
    for n in ("FL05_Product", "FL05_Contents", "FL05_Exploded", "FL05_Cutaway", "FL05_Print_Plates", "FL05_Studio",
              "FL05_Plate_Lights", "FL05_Cameras"):
        coll(n)
    mats = dict(
        graphite=plastic("Graphite_PLA", COL["graphite"], 0.52), bone=plastic("Bone_PLA", COL["bone"], 0.55),
        orange=plastic("Orange_PLA", COL["orange"], 0.45))
    pm = dict(
        steel=simple("prop_steel", COL["steel"], 0.28, 1.0), dark=simple("prop_dark_steel", "3A3B3F", 0.35, 0.9),
        red=simple("prop_red", "C8291E", 0.2), navy=simple("prop_navy", "24344F", 0.45),
        tan=simple("prop_tan", "C9A878", 0.5), black=simple("prop_black", COL["black"], 0.4),
        tape=simple("prop_tape", "C7B48C", 0.55), orange_s=simple("prop_orange", "E2601A", 0.4),
        white=simple("prop_white", "EDEBE6", 0.7))
    part_mat = {"Base": "bone", "Shell": "graphite", "Lid": "graphite", "Tray_Grid": "bone", "Tray_Lanes": "bone",
                "Arm": "orange", "Arm_Loose": "orange", "Arm_Snug": "orange", "Fit_Coupon": "graphite"}
    meshes = {k: mesh_for(o, mats[part_mat[k]], k, (-P.HX, 0, -P.HZ) if k == "Lid" else None) for k, o in parts.items()}

    rig = build_rig(meshes, C["FL05_Product"])
    check_rig(rig)
    small = prop_meshes(pm)
    big_props(pm, C["FL05_Contents"], rig["Half_R"], rig["Half_L"])
    fill_small(rig, small, C["FL05_Contents"])

    # exploded: every part along its real assembly direction
    inst = K.assembly(45, 45, 0, 0)
    mv = {}
    for tag, s in (("R", 1), ("L", -1)):
        mv[f"Shell_{tag}"] = (s * 62, 0, 0)
        mv[f"Tray_{tag}"] = (s * 62, 0, 62)
        mv[f"Lid_{tag}"] = (s * 62, 0, 112)
        for w in ("Inner", "Outer"):
            mv[f"Arm_{tag}_{w}_B"], mv[f"Arm_{tag}_{w}_F"] = (0, 34, 0), (0, -34, 0)
    static(None, meshes, C["FL05_Exploded"], inst, "Exploded", mv)

    # cutaway: front skirts removed so the arms show
    y_cut = -(D.Y_SKIRT - 0.02)
    for state, (tr, tl) in {"closed": (135, 135), "top": (90, 90), "open": (45, 45)}.items():
        cc = coll(f"FL05_Cutaway_{state}", C["FL05_Cutaway"])
        for k, (part, m) in K.assembly(tr, tl).items():
            mm = np.array(m, float)
            if part in ("Shell", "Lid"):
                o = parts[part].copy()
                o.data = parts[part].data.copy()
                G.COLL["_work"].objects.link(o)
                yy = y_cut if k.endswith("_R") else y_cut
                b = PT.box(-200, 200, yy, 200, -50, 200) if k.endswith("_R") else PT.box(-200, 200, -200, -yy, -50, 200)
                PT.intersect(o, b)
                obj(f"Cutaway_{state}_{k}", mesh_for(o, mats["graphite"], f"Cut_{k}"), cc, Matrix(mm.tolist()))
                bpy.data.objects.remove(o)
            else:
                obj(f"Cutaway_{state}_{k}", meshes[part], cc, Matrix(mm.tolist()))

    # print plates
    from the_flip import PLATES
    for i, (pname, items) in enumerate(PLATES.items()):
        cc = coll(pname.replace("FL05_", "FL05_Plate_"), C["FL05_Print_Plates"])
        ox, oy = (i % 2 - 0.5) * 280.0, (0.5 - i // 2) * 280.0
        for j, (p, x, y, r) in enumerate(items):
            m = Matrix.Translation((ox + x, oy + y, 0)) @ Matrix.Rotation(math.radians(r), 4, "Z") @ PT.on_bed(parts[p], p)
            if p == "Lid":
                m = m @ Matrix.Translation((P.HX, 0, P.HZ))
            obj(f"{pname}_{p}_{j + 1}", meshes[p], cc, m)
        me = bpy.data.meshes.new("Bed")
        q = [(ox + u * 128, oy + v * 128, z) for z in (-2.0, 0.0) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me.from_pydata(q, [], [(0, 3, 2, 1), (4, 5, 6, 7)] + [(a, (a + 1) % 4, (a + 1) % 4 + 4, a + 4) for a in range(4)])
        obj(f"Bed_256_{i + 1}", me, cc).data.materials.append(bpy.data.materials.get("prop_bed") or simple("prop_bed", COL["pei"], 0.6))

    studio(sc)
    animate(rig["ctrl"], sc)
    cams = cameras()

    # remove work geometry, embed the source
    for o in list(G.COLL["_work"].objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(G.COLL["_work"])
    for rel in ("the_flip.py", "fl/params.py", "fl/geom.py", "fl/parts.py", "fl/kinematics.py", "fl/export.py", "fl/scene.py"):
        with open(os.path.join(out, rel)) as fh:
            bpy.data.texts.new(rel).write(fh.read())
    bpy.data.texts.new("READ_ME_FL05").write(
        "ODD LAYER FL-05 THE FLIP\n\nPress play, or select FL05_CONTROL and drag open_R, open_L, lid_R, lid_L (0..1).\n"
        "Those sliders set the arm angles; every other position follows from the linkage.\n"
        "To pose by hand, first clear the animation on FL05_CONTROL.\n\nCollections\n"
        "  FL05_Product       the rigged assembly\n  FL05_Contents      props, not part of the product\n"
        "  FL05_Exploded      parts pulled apart along their assembly directions\n"
        "  FL05_Cutaway       front walls removed: closed, top of the arc, open\n"
        "  FL05_Print_Plates  parts as they print, on 256 mm beds\n\nUnits: millimetres. "
        "The motion is simulated. Nothing here has been printed or physically tested.\n")

    setup(sc, samples)
    show(["FL05_Product", "FL05_Contents", "FL05_Studio"])
    sc.camera = cams["hero"]
    sc.frame_set(1)
    path = os.path.join(out, "models", "FL05_The_Flip.blend")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("saved", path)
    if render:
        renders(sc, rig, cams, os.path.join(out, "renders"), shots)
    if film:
        film_frames(sc, rig, cams, os.path.join(out, "renders", "_film"))


def studio(sc):
    w = bpy.data.worlds.new("Studio_World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = lin("E6E3DE")
    bg.inputs["Strength"].default_value = 0.38
    # seamless sweep
    prof = [(-1500, 0), (420, 0)] + [(420 + 380 * math.sin(a), 380 - 380 * math.cos(a))
                                     for a in [math.pi / 2 * i / 16 for i in range(1, 17)]] + [(800, 1800)]
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y, z - 0.02)) for y, z in prof] for x in (-2500, 2500)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    me = bpy.data.meshes.new("Sweep")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(simple("Studio_Sweep", COL["desk"], 0.75, 0, 0.25))
    obj("Studio_Sweep", me, C["FL05_Studio"])
    area("Plate_Key", (-500, -300, 800), (0, 0, 0), (600, 600), 9.0e6, "FL05_Plate_Lights")
    area("Plate_Rim", (500, 600, 600), (0, 0, 0), (700, 300), 5.0e6, "FL05_Plate_Lights")
    area("Key", (-330, -260, 430), (0, 0, 30), (320, 320), 3.4e6)
    area("Rim", (260, 420, 330), (0, 0, 40), (420, 120), 2.6e6)
    area("Fill", (430, -330, 200), (0, 0, 30), (300, 300), 7.0e5)


def cameras():
    return dict(
        hero=camera("CAM_Hero", (95, -515, 480), (0, 4, 36), 66),
        closed=camera("CAM_Closed", (235, -430, 235), (0, 0, 28), 70),
        front=camera("CAM_Front", (0, -900, 48), (0, 0, 46), ortho=330),
        exploded=camera("CAM_Exploded", (260, -760, 450), (0, 0, 84), 64),
        plates=camera("CAM_Plates", (0, -640, 1050), (0, -18, 0), 62),
        film=camera("CAM_Film", (170, -600, 300), (0, 0, 46), 68),
        detail=camera("CAM_Detail", (-60, -330, 215), (66, -30, 34), 80),
        top=camera("CAM_Top", (0, -120, 700), (0, -2, 20), 62),
    )


def show(names):
    for n, c in C.items():
        if n == "FL05_Cameras":
            continue
        par = next((q for q in ("FL05_Cutaway", "FL05_Print_Plates") if n in C[q].children), None)
        chosen = par and any(x in C[par].children for x in names)
        on = n in names or (par in names and not chosen)
        c.hide_render = c.hide_viewport = not on


def setup(sc, samples):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.25
    sc.render.use_persistent_data = True


def shot(sc, cam, path, colls, res):
    show(colls)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", os.path.basename(path), flush=True)


FULL = ["FL05_Product", "FL05_Contents", "FL05_Studio"]


def renders(sc, rig, cams, R, only=()):
    k = float(os.environ.get("FL_SCALE", "1"))  # FL_SCALE=0.4 for drafts
    sc.render.resolution_percentage = int(100 * k)
    os.makedirs(R, exist_ok=True)
    ctrl = rig["ctrl"]
    ad = ctrl.animation_data.action
    ctrl.animation_data.action = None

    def want(n):
        return not only or any(n.startswith(k) for k in only)

    def go(name, cam, colls=FULL, res=(1600, 1200), p=(1, 1, 1, 1)):
        if want(name):
            pose(ctrl, *p)
            shot(sc, cams[cam], os.path.join(R, name + ".png"), colls, res)

    go("01_open", "hero")
    go("02_closed", "closed", p=(0, 0, 0, 0))
    go("03_one_side", "hero", p=(1, 0, 1, 0))
    go("04_base_only", "hero", p=(1, 1, 0, 0))
    go("05_top_view", "top", res=(1600, 1000))
    go("06_detail", "detail")
    for i, o in enumerate((0, 0.25, 0.5, 0.75, 1)):
        go(f"07_flip_{i + 1}", "film", res=(1000, 620), p=(o, o, 0, 0))
    go("08_exploded", "exploded", ["FL05_Exploded", "FL05_Studio"], (1600, 1300))
    for s in ("closed", "top", "open"):
        go(f"09_cutaway_{s}", "front", ["FL05_Cutaway", f"FL05_Cutaway_{s}", "FL05_Studio"], (1600, 560))
    go("10_print_plates", "plates", ["FL05_Print_Plates", "FL05_Plate_Lights"], (1600, 1300))
    ctrl.animation_data.action = ad


def film_frames(sc, rig, cams, folder):
    """Every frame of the opening half of the animation. tools/make_film.py plays it there and back."""
    os.makedirs(folder, exist_ok=True)
    sc.cycles.samples = 24
    show(FULL)
    sc.camera = cams["film"]
    sc.render.resolution_x, sc.render.resolution_y = 960, 600
    for f in range(16, 100):
        p = os.path.join(folder, f"f{f:04d}.png")
        if os.path.exists(p):
            continue
        sc.frame_set(f)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
