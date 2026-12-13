"""Builds the whole film in one Blender scene: models, rigs, cameras and every animation.

Timing comes from timeline.py. Cameras are baked a key per frame from the shot
functions below; everything else is keyed at its change points.
"""
import math

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from . import engine, geo, look, vehicle
from .palette import M
from .timeline import BUILD_STEPS, DESCENT_LEAD, DESCENT_MOVE, DESCENT_START_Z, DESCENT_STOPS, DESCENT_T0, \
    DURATION, FPS, F, SHOTS, descent_schedule

HERO = Vector((300.0, 0.0, 0.0))
ZC = 27.4             # mid-length of the vehicle (nozzle exit -0.85 to tip 55.6)
SPACE = Vector((0.0, 0.0, 3000.0))


# ------------------------------------------------------------------ easing

def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def smoother(x):
    x = clamp01(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, t0, t1, f=smooth):
    return f((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t1)


def lerp(a, b, u):
    return a + (b - a) * u


def lerpv(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def polar(angle_deg, dist, z):
    a = math.radians(angle_deg)
    return Vector((dist * math.cos(a), dist * math.sin(a), z))


# ------------------------------------------------------------------ keying helpers

def key(obj, path, frame, value=None, interp='BEZIER', index=-1):
    if value is not None:
        if index >= 0:
            getattr(obj, path)[index] = value
        else:
            setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)
    _set_interp(obj, path, frame, interp)


def _set_interp(obj, path, frame, interp):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.01:
                    kp.interpolation = interp


def _fcurves(ad):
    act = ad.action
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])) > 0:
        return list(act.fcurves)
    # Blender 4.4+ layered actions
    out = []
    slot = ad.action_slot
    for layer in act.layers:
        for strip in layer.strips:
            try:
                cb = strip.channelbag(slot)
            except Exception:
                cb = None
            if cb:
                out.extend(cb.fcurves)
    return out


def vis(objs, intervals):
    """Key hide_render so the objects render only inside the given (t0, t1) intervals."""
    for o in objs:
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=1)
        for t0, t1 in intervals:
            o.hide_render = False
            o.keyframe_insert('hide_render', frame=F(t0))
            o.hide_render = True
            o.keyframe_insert('hide_render', frame=F(t1))
        o.hide_render = False
        for fc in _fcurves(o.animation_data):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def set_parent(obj, parent):
    mw = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = mw


# ------------------------------------------------------------------ flow dashes (geometry nodes)

def flow_group():
    ng = bpy.data.node_groups.get('GN_flow')
    if ng:
        return ng
    ng = bpy.data.node_groups.new('GN_flow', 'GeometryNodeTree')
    itf = ng.interface
    itf.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    s_count = itf.new_socket('Count', in_out='INPUT', socket_type='NodeSocketInt')
    s_speed = itf.new_socket('Speed', in_out='INPUT', socket_type='NodeSocketFloat')
    s_rad = itf.new_socket('Radius', in_out='INPUT', socket_type='NodeSocketFloat')
    s_rad1 = itf.new_socket('Radius End', in_out='INPUT', socket_type='NodeSocketFloat')
    s_len = itf.new_socket('Length', in_out='INPUT', socket_type='NodeSocketFloat')
    s_rev = itf.new_socket('Reveal', in_out='INPUT', socket_type='NodeSocketFloat')
    s_mat = itf.new_socket('Material', in_out='INPUT', socket_type='NodeSocketMaterial')
    itf.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    s_count.default_value, s_speed.default_value = 40, 0.08
    s_rad.default_value, s_len.default_value, s_rev.default_value = 0.012, 0.05, 1.0
    N = ng.nodes
    Lk = ng.links.new
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    pts = N.new('GeometryNodePoints')
    idx = N.new('GeometryNodeInputIndex')
    tm = N.new('GeometryNodeInputSceneTime')

    def math_node(op, a=None, b=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                Lk(v, n.inputs[i])
        return n

    div = math_node('DIVIDE', idx.outputs[0], gi.outputs['Count'])
    mul = math_node('MULTIPLY', tm.outputs['Seconds'], gi.outputs['Speed'])
    add = math_node('ADD', div.outputs[0], mul.outputs[0])
    fr = math_node('FRACT', add.outputs[0])
    sel = math_node('LESS_THAN', fr.outputs[0], gi.outputs['Reveal'])
    sc = N.new('GeometryNodeSampleCurve')
    sc.mode = 'FACTOR'
    sc.use_all_curves = True
    Lk(gi.outputs['Geometry'], sc.inputs['Curves'])
    Lk(fr.outputs[0], sc.inputs['Factor'])
    Lk(gi.outputs['Count'], pts.inputs['Count'])
    Lk(sc.outputs['Position'], pts.inputs['Position'])
    al = N.new('FunctionNodeAlignRotationToVector')
    al.axis = 'Z'
    Lk(sc.outputs['Tangent'], al.inputs['Vector'])
    cyl = N.new('GeometryNodeMeshCylinder')
    cyl.inputs['Vertices'].default_value = 20
    cyl.inputs['Radius'].default_value = 1.0
    Lk(gi.outputs['Length'], cyl.inputs['Depth'])
    # radius ramps from Radius to Radius End along the path (quadratic, like the exhaust duct)
    f2 = math_node('MULTIPLY', fr.outputs[0], fr.outputs[0])
    mix = N.new('ShaderNodeMix')
    mix.data_type = 'FLOAT'
    Lk(f2.outputs[0], mix.inputs['Factor'])
    Lk(gi.outputs['Radius'], mix.inputs['A'])
    Lk(gi.outputs['Radius End'], mix.inputs['B'])
    cxyz = N.new('ShaderNodeCombineXYZ')
    Lk(mix.outputs['Result'], cxyz.inputs['X'])
    Lk(mix.outputs['Result'], cxyz.inputs['Y'])
    cxyz.inputs['Z'].default_value = 1.0
    smat = N.new('GeometryNodeSetMaterial')
    Lk(cyl.outputs['Mesh'], smat.inputs['Geometry'])
    Lk(gi.outputs['Material'], smat.inputs['Material'])
    iop = N.new('GeometryNodeInstanceOnPoints')
    Lk(pts.outputs['Points'], iop.inputs['Points'])
    Lk(sel.outputs[0], iop.inputs['Selection'])
    Lk(smat.outputs['Geometry'], iop.inputs['Instance'])
    Lk(al.outputs['Rotation'], iop.inputs['Rotation'])
    Lk(cxyz.outputs[0], iop.inputs['Scale'])
    real = N.new('GeometryNodeRealizeInstances')
    Lk(iop.outputs['Instances'], real.inputs['Geometry'])
    Lk(real.outputs['Geometry'], go.inputs[0])
    return ng


def flow_object(name, pts, col, mat, spacing, mps, radius=0.013, length=0.05, radius_end=None):
    pts = geo.path_points(pts, smooth=True, samples=10)
    plen = geo.polyline_length(pts)
    count = max(3, int(plen / spacing))
    speed = mps / plen
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q.x, q.y, q.z, 1.0)
    o = bpy.data.objects.new(name, cu)
    geo.link(o, col)
    m = o.modifiers.new('flow', 'NODES')
    m.node_group = flow_group()
    ids = {s.name: s.identifier for s in m.node_group.interface.items_tree if getattr(s, 'in_out', '') == 'INPUT'}
    ins = m.properties.inputs
    for k, v in (('Count', count), ('Speed', speed), ('Radius', radius), ('Length', length), ('Reveal', 0.0),
                 ('Material', mat), ('Radius End', radius if radius_end is None else radius_end)):
        getattr(ins, ids[k]).value = v
    o['reveal_id'] = ids['Reveal']
    return o


def key_reveal(o, frame, value, interp='BEZIER'):
    sock = getattr(o.modifiers['flow'].properties.inputs, o['reveal_id'])
    sock.value = value
    o.keyframe_insert(sock.path_from_id('value'), frame=frame)


# ------------------------------------------------------------------ build

class Film:
    pass


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    look.setup_render(sc)
    sc.frame_start, sc.frame_end = 1, F(DURATION) - 1
    sc.render.fps = FPS
    fm = Film()
    fm.sc = sc

    # --- vehicle and its hierarchy
    vcol = geo.collection('COL_vehicle')
    parts, anchors = vehicle.build(vcol)
    fm.parts = parts
    root = geo.empty('VEH_root', vcol)
    s1 = geo.empty('S1_root', vcol, parent=root)
    s2 = geo.empty('S2_root', vcol, parent=root)
    pay = geo.empty('PAY_root', vcol, parent=s2)
    S2_GROUPS = {'s2_tank', 's2_engine', 's2_liquids', 'payload', 'fairing'}
    hinges = {}
    bpy.context.view_layer.update()
    for name, o in parts.items():
        g = o.get('grp')
        if g == 'fairing':
            side = 1 if name.endswith('A') else -1
            h = geo.empty(f'HINGE_{name[-1]}', vcol, (side * vehicle.R, 0, vehicle.Z['s2_fwd_top']), parent=s2)
            bpy.context.view_layer.update()
            o.parent = h
            o.matrix_parent_inverse = Matrix.Translation(h.location).inverted()
            hinges[name[-1]] = h
        elif g == 'payload':
            o.parent = pay
        elif g in S2_GROUPS:
            o.parent = s2
        else:
            o.parent = s1
    fm.root, fm.s1, fm.s2, fm.pay, fm.hinges = root, s1, s2, pay, hinges

    # cutaway
    ccol = geo.collection('COL_cutters')
    cut_root, cutters = look.make_cutters(ccol)
    look.apply_cuts(parts.values(), cutters)
    look.finish_shading(parts.values())
    fm.cut_root = cut_root

    # --- label anchors
    acol = geo.collection('COL_anchors')
    anchors.update({
        'ax_eng': Vector((0, 0, 1.3)), 'ax_s1': Vector((0, 0, 16.0)), 'ax_is': Vector((0, 0, 34.3)),
        'ax_s2': Vector((0, 0, 40.0)), 'ax_fair': Vector((0, 0, 50.0)), 'ax_mid': Vector((0, 0, ZC)),
        'ax_dia': Vector((0, 0, 21.0)),
    })
    # descent anchors sit on the cut faces: y = 0 (right of frame) or x = 0 (left)
    anchors.update({
        'fairing': Vector((2.21, 0, 47.6)), 'payload': Vector((0.55, -0.74, 45.6)),
        'paf': Vector((0.62, -0.62, 43.9)),
        's2_lox': Vector((1.05, 0, 41.2)), 'common_bulkhead': Vector((1.0, 0, 38.53)),
        's2_rp1': Vector((0, -1.1, 37.6)),
        's2_engine': Vector((0.12, -0.24, 34.75)), 'nozzle_ext': Vector((0.55, -0.6, 33.0)),
        'interstage': Vector((1.80, 0, 33.6)), 'pusher': Vector((-1.15, -1.15, 36.25)),
        'lox_dome': Vector((1.0, 0, 31.35)), 'baffle': Vector((1.6, 0, 28.6)),
        's1_lox': Vector((0, -1.0, 27.0)), 'he_line': Vector((0, -1.72, 29.2)),
        'copv': Vector((0.22, -1.25, 13.95)), 'avionics': Vector((-1.25, -0.80, 13.55)),
        'intertank': Vector((1.81, 0, 13.0)),
        's1_rp1': Vector((1.0, 0, 9.0)), 'tunnel': Vector((0.24, 0, 7.1)), 'downcomer': Vector((0, -0.09, 10.2)),
        'thrust_structure': Vector((1.1, -1.1, 2.25)), 'feed_lines': Vector((1.05, 0, 2.95)),
        'engines': Vector((0.85, -1.05, 0.2)), 'heatshield': Vector((0.9, -1.25, 0.25)),
    })
    fm.anchor_objs = {}
    for name, p in anchors.items():
        par = s2 if p.z > vehicle.Z['is_top'] + 0.05 else s1
        if name in ('payload', 'paf'):
            par = pay
        e = geo.empty('A_' + name, acol, p, parent=par, size=0.1)
        fm.anchor_objs[name] = e

    # --- hero engine
    hcol = geo.collection('COL_hero')
    base = geo.empty('ENG_base', hcol, HERO)
    gim = geo.empty('ENG_gimbal', hcol, (0, 0, 0), parent=base)
    P, eanch, flows, acts, contour = engine.build(hcol, 'H_', hero=True)
    for o in P.values():
        o.parent = gim
    ecut = geo.box('CUT_engine', (6, 6, 8), hcol, M['cut'], loc=(-3, -3, -1))
    ecut_root = geo.empty('CUT_engine_root', hcol, (0, 0, 0), parent=base)
    ecut.parent = ecut_root
    ecut.hide_render = True
    ecut.display_type = 'WIRE'
    for key_ in ('liner', 'jacket', 'nozzle_tubes', 'injector', 'ch_flange', 'cooling_ribs', 'regen_manifold',
                 'exit_ring', 'hatband0', 'hatband1', 'hatband2', 'ch_bolts'):
        if key_ in P:
            geo.bool_cut(P[key_], ecut, 'MANIFOLD')
    look.finish_shading(P.values())
    fm.eng_base, fm.eng_gim, fm.ecut_root = base, gim, ecut_root
    hero_objs = list(P.values())
    # TVC actuators: housing tracks from the fixed structure to the moving engine
    for k, (lo, hi) in enumerate(acts):
        e_lo = geo.empty(f'ACT{k}_lo', hcol, lo, parent=gim, size=0.05)
        e_hi = geo.empty(f'ACT{k}_hi', hcol, hi, parent=base, size=0.05)
        body = geo.cylinder(f'H_act{k}_body', 0.046, 0.50, hcol, M['valve'], z0=0.0, segs=24)
        body.parent = e_hi
        rod = geo.cylinder(f'H_act{k}_rod', 0.022, 0.52, hcol, M['actuator'], z0=0.0, segs=16)
        rod.parent = e_lo
        for ob, tgt in ((body, e_lo), (rod, e_hi)):
            c = ob.constraints.new('DAMPED_TRACK')
            c.target = tgt
            c.track_axis = 'TRACK_Z'
        cap = geo.box(f'H_act{k}_mount', (0.09, 0.09, 0.06), hcol, M['dark_steel'])
        cap.parent = e_hi
        lug = geo.box(f'H_act{k}_lug', (0.07, 0.07, 0.05), hcol, M['dark_steel'])
        lug.parent = e_lo
        hero_objs += [body, rod, cap, lug]
    # a slice of the vehicle's thrust structure for the actuators to push against
    ts = geo.revolve('H_mount_ring', [(0.42, 0.14), (0.62, 0.14), (0.62, 0.24), (0.42, 0.24)], hcol,
                     M['alu'], segs=64, closed_profile=True)
    ts.parent = base
    hero_objs.append(ts)
    for k in range(4):
        a = math.tau * k / 4 + math.pi / 4
        b = geo.box(f'H_mount_beam{k}', (0.5, 0.06, 0.08), hcol, M['alu'],
                    loc=(0.30 * math.cos(a), 0.30 * math.sin(a), 0.19), rot=(0, 0, a))
        b.parent = base
        hero_objs.append(b)
    # flow paths
    fcol = geo.collection('COL_flows')
    fl = {}
    fmat = {'lox_in': 'flow_lox', 'lox_dis': 'flow_lox', 'gg_lox': 'flow_lox', 'fuel_in': 'flow_fuel',
            'fuel_dis': 'flow_fuel', 'gg_fuel': 'flow_fuel', 'gg_duct': 'flow_hot', 'exhaust': 'flow_hot'}
    for k, (pts, r0, r1) in flows.items():
        small = r0 < 0.02
        fl[k] = flow_object('FLOW_' + k, pts, fcol, M[fmat[k]], 0.06 if small else 0.14, 0.35,
                            r0 + (0.006 if small else 0.009), 0.03 if small else 0.06, r1 + 0.009)
    regen = []
    for k, a in enumerate((-20, -45, -68, -84)):
        ar = math.radians(a)
        pts = [((r + 0.032) * math.cos(ar), (r + 0.032) * math.sin(ar), z)
               for (r, z) in reversed(contour) if -1.45 <= z <= engine.Z_CH_TOP]
        regen.append(flow_object(f'FLOW_regen{k}', pts, fcol, M['flow_fuel'], 0.07, 0.25, 0.010, 0.045))
    fl['regen'] = regen
    for o in list(fl.values()):
        for ob in (o if isinstance(o, list) else [o]):
            ob.parent = gim
            hero_objs.append(ob)
    fm.flows = fl
    hero_anch = {('eng_' + k): v for k, v in eanch.items()}
    hero_anch.update({
        'eng_injector_face': Vector((-0.07, -0.05, engine.Z_CH_TOP - 0.012)),
        'eng_chamber_cut': Vector((-0.21, 0, -0.62)),
        'eng_channels': Vector((0, -(engine.R_CH + 0.012), -0.70)),
        'eng_throat': Vector((-0.115, 0, engine.Z_THROAT)),
        'eng_tubes': Vector((0.20, -0.36, -2.05)),
    })
    for name, p in hero_anch.items():
        fm.anchor_objs[name] = geo.empty('A_' + name, hcol, p, parent=gim, size=0.05)
    fm.hero_objs = hero_objs

    # --- flight props
    fm.flight = _flight_props(fm)

    # --- cameras
    fm.cam_p = _camera('CAM_persp', 'PERSP')
    fm.cam_o = _camera('CAM_ortho', 'ORTHO')

    animate(fm)
    return fm


def _camera(name, kind):
    cd = bpy.data.cameras.new(name)
    cd.type = kind
    cd.clip_start, cd.clip_end = 0.05, 20000
    cd.sensor_fit = 'HORIZONTAL'
    cd.sensor_width = 36
    o = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(o)
    return o


def _flight_props(fm):
    col = geo.collection('COL_flight')
    out = {}
    # plumes: translucent layers, made in vehicle coordinates and parented to their stage
    def plume(name, prof, rgba, parent):
        m = bpy.data.materials.new('MAT_' + name)
        m.diffuse_color = rgba
        m.surface_render_method = 'BLENDED'
        m.roughness = 1.0
        o = geo.revolve(name, prof, col, m, segs=64)
        o.parent = parent
        return o
    zx = -0.85
    # nested translucent shells read as a soft gradient: bright core, faint outer glow
    p1 = [plume('PLUME1_outer', [(1.6, zx), (2.4, zx - 8), (3.6, zx - 24), (4.6, zx - 40), (0, zx - 50)],
                (1.0, 0.86, 0.64, 0.10), fm.s1),
          plume('PLUME1_mid', [(1.45, zx), (1.9, zx - 6), (2.5, zx - 18), (2.6, zx - 28), (0, zx - 36)],
                (1.0, 0.82, 0.55, 0.20), fm.s1),
          plume('PLUME1_inner', [(1.3, zx), (1.55, zx - 5), (1.7, zx - 12), (0, zx - 22)],
                (1.0, 0.88, 0.66, 0.32), fm.s1)]
    for k, (x, y) in enumerate(vehicle._engine_xy()):
        c = plume(f'PLUME1_core{k}', [(0.40, zx), (0.36, zx - 2.0), (0.0, zx - 5.0)], (1.0, 0.96, 0.88, 0.75), fm.s1)
        c.location = (x, y, 0)
        p1.append(c)
    out['plume1'] = p1
    z2 = vehicle.Z['gimbal2'] - 3.57
    def spindle(r0, rmax, length, peak, n=28):
        # smooth profile: widens from the nozzle lip, then closes in a rounded tail
        pts = []
        for i in range(n + 1):
            s = i / n
            if s <= peak:
                u = s / peak
                r = r0 + (rmax - r0) * (u * u * (3 - 2 * u)) ** 0.8
            else:
                u = (s - peak) / (1 - peak)
                r = rmax * max(0.0, 1 - u * u) ** 0.5
            pts.append((r, z2 - s * length))
        pts[-1] = (0.0, z2 - length)
        return pts
    p2 = [plume('PLUME2_outer', spindle(1.12, 3.6, 21, 0.55), (0.86, 0.89, 1.0, 0.035), fm.s2),
          plume('PLUME2_mid', spindle(1.10, 2.1, 13, 0.45), (0.92, 0.92, 1.0, 0.07), fm.s2),
          plume('PLUME2_core', [(0.95, z2), (0.85, z2 - 2.5), (0.5, z2 - 6), (0, z2 - 9)],
                (1.0, 0.93, 0.82, 0.30), fm.s2),
          plume('PLUME2_throat', [(0.13, z2 + 1.95), (0.45, z2 + 1.0), (0.85, z2), (0, z2 - 1.0)],
                (1.0, 0.95, 0.85, 0.55), fm.s2)]
    out['plume2'] = p2
    # ground and launch mount (abstract)
    g = [geo.cylinder('GROUND', 400, 0.2, col, M['ground'], loc=(0, 0, -6.1), segs=96)]
    for k, (x, y) in enumerate(((-3.2, -3.2), (3.2, -3.2), (-3.2, 3.2), (3.2, 3.2))):
        g.append(geo.box(f'MOUNT_leg{k}', (1.2, 1.2, 5.2), col, M['graphite'], loc=(x, y, -3.5)))
    g.append(geo.box('MOUNT_deck_a', (9.0, 2.2, 0.8), col, M['graphite'], loc=(0, -3.2, -1.3)))
    g.append(geo.box('MOUNT_deck_b', (9.0, 2.2, 0.8), col, M['graphite'], loc=(0, 3.2, -1.3)))
    tower = [geo.box('TOWER_core', (3.0, 3.0, 62), col, M['graphite'], loc=(-10.5, 0, 25))]
    for k in range(12):
        z = -3 + k * 5.2
        tower.append(geo.box(f'TOWER_floor{k}', (3.6, 3.6, 0.35), col, M['stringer'], loc=(-10.5, 0, z)))
    tower.append(geo.box('TOWER_arm', (6.0, 1.0, 0.8), col, M['stringer'], loc=(-6.2, 0, 50)))
    g += tower
    out['ground'] = g
    # Earth for the space shots
    earth_c = SPACE + Vector((0, 260, -2600))
    e = [geo.sphere('EARTH', 2400, col, M['earth'], loc=earth_c, segs=192, rings=96)]
    am = bpy.data.materials.new('MAT_atmo')
    am.diffuse_color = (0.30, 0.48, 0.75, 0.22)
    am.surface_render_method = 'BLENDED'
    a = geo.sphere('ATMO', 2440, col, am, loc=earth_c, segs=192, rings=96)
    e.append(a)
    out['space'] = e
    return out


# ------------------------------------------------------------------ camera paths

def aim_quat(loc, tgt, roll_deg=0.0):
    q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
    return q @ Quaternion((0, 0, 1), math.radians(roll_deg))


def cam_at(fm, t):
    """Returns (camera object, location, target, lens or ortho scale, roll)."""
    for name, t0, t1 in SHOTS:
        if t0 <= t < t1 or (name == SHOTS[-1][0] and t >= t0):
            u = (t - t0) / (t1 - t0)
            return name, globals()['shot_' + name](fm, t, u)
    return SHOTS[-1][0], shot_end(fm, t, 1.0)


def shot_skin(fm, t, u):
    w = smooth(u)
    zc = lerp(9.0, 15.5, u * 0.8 + w * 0.2)
    loc = polar(lerp(-118, -100, w), lerp(4.6, 4.0, w), zc)
    tgt = Vector((0, 0, 44.0))
    return fm.cam_p, loc, tgt, 24.0, -4.0


def shot_elev1(fm, t, u):
    ang = lerp(-75, -35, u)
    zc = ZC
    loc = polar(ang, 120, zc)
    return fm.cam_o, loc, Vector((0, 0, zc)), lerp(64.0, 62.5, smooth(u)), 90.0


def shot_elev2(fm, t, u):
    ang = lerp(-35, -5, u)
    w = ramp(t, 46.6, 50.5)
    zc = lerp(ZC, 23.4, w)
    loc = polar(ang, 120, zc)
    return fm.cam_o, loc, Vector((0, 0, zc)), lerp(62.5, 73.0, w), 90.0


def shot_cutreveal(fm, t, u):
    w = smooth(u)
    d = lerp(78, 66, w)
    loc = polar(-48, d, ZC + 12)
    return fm.cam_p, loc, Vector((0, 0, ZC - 0.5)), 36.0, 90.0


def descent_z(t):
    sched = descent_schedule()
    z = DESCENT_START_Z
    prev_end = DESCENT_T0 + DESCENT_LEAD
    for (i, h0, h1) in sched:
        zt = DESCENT_STOPS[i][0]
        if t < h0:
            return lerp(z, zt, smoother((t - prev_end) / DESCENT_MOVE)) if t > prev_end else z
        if t < h1:
            return zt
        z, prev_end = zt, h1
    return z


def shot_descent(fm, t, u):
    zt = descent_z(t)
    ang = lerp(-52, -38, u)
    d = 10.8 if zt > 43 else 9.6
    loc = polar(ang, d, zt + 1.7)
    tgt = Vector((0.15, -0.15, zt))
    return fm.cam_p, loc, tgt, 35.0, 0.0


def shot_eng_turn(fm, t, u):
    w = smooth(u)
    loc = HERO + polar(lerp(-150, -100, w), lerp(5.4, 4.9, w), 0.2)
    return fm.cam_p, loc, HERO + Vector((0.12, 0, -1.2)), 35.0, 0.0


def shot_eng_flow(fm, t, u):
    w = smooth(u)
    loc = HERO + polar(lerp(-104, -84, w), 4.6, lerp(0.1, -0.1, w))
    return fm.cam_p, loc, HERO + Vector((0.16, 0, -1.05)), 35.0, 0.0


def shot_eng_cut(fm, t, u):
    w = smooth(u)
    loc = HERO + polar(lerp(-128, -140, w), lerp(3.3, 2.7, w), lerp(-0.25, -0.45, w))
    return fm.cam_p, loc, HERO + Vector((-0.02, 0, lerp(-1.05, -0.95, w))), 35.0, 0.0


def shot_eng_gimbal(fm, t, u):
    w = smooth(u)
    loc = HERO + polar(lerp(-140, -125, w), 5.6, 0.6)
    return fm.cam_p, loc, HERO + Vector((0.05, 0, -1.15)), 35.0, 0.0


def shot_build(fm, t, u):
    grow = ramp(t, 199.0, 226.0)
    d = lerp(54.0, 84.0, grow)
    zc = lerp(16.0, ZC, grow)
    fin = ramp(t, 229.0, 238.0)
    ang = lerp(-42, -62, fin) + 6 * math.sin(u * math.pi)
    loc = polar(ang, d, zc + lerp(14, 8, fin))
    return fm.cam_p, loc, Vector((0, 0, zc)), 40.0, 90.0


def liftoff_z(t):
    tt = max(0.0, t - 239.0)
    return 0.5 * 5.3 * tt * tt


def shot_liftoff(fm, t, u):
    zr = liftoff_z(t)
    follow = lerp(25.0, zr + 26.0, ramp(t, 240.5, 246.0))
    loc = Vector((34, -82, 0.5))
    lens = lerp(30.0, 58.0, ramp(t, 241, 247))
    return fm.cam_p, loc, Vector((0, 0, follow)), lens, 0.0


def stack_point(pitch_deg, z_local):
    p = math.radians(pitch_deg)
    return SPACE + Vector((math.sin(p), 0, math.cos(p))) * z_local


def shot_staging(fm, t, u):
    c = stack_point(72, 33.0)
    loc = c + Vector((lerp(-14, -8, u), lerp(-62, -58, u), lerp(9, 11, u)))
    return fm.cam_p, loc, c + Vector((0, 0, -2.0)), 35.0, 0.0


def shot_orbit(fm, t, u):
    c = stack_point(90, 41.0)
    w = smooth(u)
    loc = c + Vector((lerp(-16, -8, w), lerp(-30, -27, w), lerp(9, 7, w)))
    return fm.cam_p, loc, c + Vector((3.0, 0, -1.5)), 35.0, 0.0


def shot_end(fm, t, u):
    return shot_orbit(fm, 269.9, 1.0)


# ------------------------------------------------------------------ animation

def animate(fm):
    sc = fm.sc
    n_frames = F(DURATION) - 1
    # cameras: bake every frame
    last_cam = None
    for f in range(1, n_frames + 1):
        t = (f - 1) / FPS
        name, (cam, loc, tgt, lens, roll) = cam_at(fm, t)
        cam.location = loc
        cam.rotation_mode = 'QUATERNION'
        cam.rotation_quaternion = aim_quat(loc, tgt, roll)
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_quaternion', frame=f)
        if cam.data.type == 'ORTHO':
            cam.data.ortho_scale = lens
            cam.data.keyframe_insert('ortho_scale', frame=f)
        else:
            cam.data.lens = lens
            cam.data.keyframe_insert('lens', frame=f)
        if cam is not last_cam:
            mk = sc.timeline_markers.new(f'cam_{f}', frame=f)
            mk.camera = cam
            last_cam = cam
    for cam in (fm.cam_p, fm.cam_o):
        for ad in (cam.animation_data, cam.data.animation_data):
            if ad:
                for fc in _fcurves(ad):
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
    sc.camera = fm.cam_o

    parts = fm.parts
    veh = list(parts.values())
    liquids = [o for o in veh if o.get('grp') in ('s1_liquids', 's2_liquids')]
    solid = [o for o in veh if o not in liquids]

    # visibility
    s1_solid = [o for o in solid if o.parent is fm.s1]
    s2_solid = [o for o in solid if o not in s1_solid]
    vis(s1_solid, [(0.0, 114.0), (170.0, 261.0)])
    vis(s2_solid, [(0.0, 114.0), (170.0, 270.0)])
    vis(liquids, [(0.0, 114.0)])
    vis(fm.hero_objs, [(114.0, 170.0)])
    vis(fm.flight['ground'], [(238.0, 247.0)])
    vis(fm.flight['space'], [(247.0, 270.0)])
    vis(fm.flight['plume1'], [(239.0, 248.6)])
    vis(fm.flight['plume2'], [(252.2, 262.4)])

    # the cut
    cr = fm.cut_root

    def cut(t, amount, interp='BEZIER'):
        look.set_cut_open(cr, amount)
        key(cr, 'location', F(t), interp=interp)
    cut(0.0, 0.0, 'CONSTANT')
    cut(60.6, 0.0)
    cut(65.0, 1.0)
    cut(114.0, 1.0, 'CONSTANT')
    cut(170.0, 1.0)
    cut(228.6, 1.0)
    cut(233.4, 0.0, 'CONSTANT')

    # chapter 2: stage separation in elevation
    s1 = fm.s1
    key(s1, 'location', F(47.2), (0, 0, 0))
    key(s1, 'location', F(52.2), (0, 0, -8.0))
    key(s1, 'location', F(59.9), (0, 0, -8.0), interp='CONSTANT')
    key(s1, 'location', F(60.0), (0, 0, 0), interp='CONSTANT')

    # chapter 4: flows, engine cut, gimbal
    fl = fm.flows
    singles = [v for k, v in fl.items() if k != 'regen']
    for o in singles + fl['regen']:
        key_reveal(o, 1, 0.0)
    for k, t0, dur in (('lox_in', 126.0, 1.2), ('lox_dis', 127.2, 1.4), ('fuel_in', 127.0, 1.2),
                       ('fuel_dis', 128.2, 1.6), ('gg_lox', 136.0, 0.8), ('gg_fuel', 136.2, 0.8),
                       ('gg_duct', 137.0, 0.8), ('exhaust', 137.8, 1.6)):
        key_reveal(fl[k], F(t0), 0.0)
        key_reveal(fl[k], F(t0 + dur), 1.0)
    for k, o in enumerate(fl['regen']):
        key_reveal(o, F(129.6 + 0.2 * k), 0.0)
        key_reveal(o, F(131.6 + 0.2 * k), 1.0)
    ecr = fm.ecut_root
    off = 4.0
    key(ecr, 'location', 1, (-off, -off, 0), interp='CONSTANT')
    key(ecr, 'location', F(145.8), (-off, -off, 0))
    key(ecr, 'location', F(149.4), (0, 0, 0))
    key(ecr, 'location', F(158.9), (0, 0, 0), interp='CONSTANT')
    key(ecr, 'location', F(159.0), (-off, -off, 0), interp='CONSTANT')
    g = fm.eng_gim
    g.rotation_mode = 'XYZ'
    d5 = math.radians(5.0)
    seq = [(159.0, 0, 0), (160.6, 0, 0), (161.8, d5, 0), (163.2, -d5, 0), (164.2, 0, 0),
           (165.2, 0, d5), (166.4, 0, -d5), (167.4, 0, 0)]
    for t, rx, ry in seq:
        key(g, 'rotation_euler', F(t), (rx, ry, 0))
    # circle at the end
    for k in range(13):
        t = 167.4 + k * 0.18
        a = math.tau * k / 12
        key(g, 'rotation_euler', F(t), (d5 * 0.7 * math.sin(a), d5 * 0.7 * (1 - math.cos(a)) * 0.5, 0))
    key(g, 'rotation_euler', F(169.9), (0, 0, 0))

    _animate_build(fm)
    _animate_flight(fm)


# build-chapter choreography: (step index, groups or names, direction, stagger)
BUILD = [
    (0, ['s1_rp1_barrels'], 'up', 0.45),
    (1, ['s1_rp1_domes'], 'up', 0.6),
    (2, ['s1_lox_barrels', 's1_lox_domes'], 'up', 0.28),
    (3, ['s1_internals'], 'axial+', 0.25),
    (4, ['s1_intertank', 's1_intertank_eq'], 'up', 0.3),
    (5, ['s1_aft', 's1_thrust', 's1_feed'], 'axial-', 0.5),
    (6, ['s1_engines'], 'axial-', 0.4),
    (7, ['s1_fwd', 'interstage'], 'up', 0.3),
    (8, ['s2_tank', 's2_engine'], 'axial+', 0.0),
    (9, ['payload'], 'axial+', 0.0),
    (9, ['fairing'], 'side', 0.0),
]


def _animate_build(fm):
    T0 = 170.0
    # screen-up direction of the build camera, as a world vector
    _, (cam, loc, tgt, lens, roll) = cam_at(fm, T0 + 0.1)
    q = aim_quat(loc, tgt, roll)
    up = (q @ Vector((0, 1, 0)))
    up.z = 0
    up.normalize()
    side = (q @ Vector((0, 0, 1)))
    side.z = 0
    side.normalize()
    dirs = {'up': up * 42.0, 'axial+': Vector((0, 0, 70.0)), 'axial-': Vector((0, 0, -40.0)),
            'side': side * 30.0}
    dirs['axial+'] = Vector((0, 0, 75.0))
    by_grp = {}
    for o in fm.parts.values():
        by_grp.setdefault(o.get('grp'), []).append(o)
    for step, groups, dname, stagger in BUILD:
        t_step = BUILD_STEPS[step][0]
        objs = []
        for gname in groups:
            objs += sorted(by_grp.get(gname, []), key=lambda o: _sort_key(o))
        if groups == ['fairing']:
            t_step += 2.6
        for k, o in enumerate(objs):
            d = dirs[dname]
            if groups == ['fairing']:
                d = (Vector((1, 0, 0)) if o.name.endswith('A') else Vector((-1, 0, 0))) * 48.0
            if groups == ['s1_engines']:
                d = d + up * 6.0
            t0 = t_step + 0.2 + k * stagger
            rest = o.location.copy()
            key(o, 'location', F(T0) - 1, rest, interp='CONSTANT')
            key(o, 'location', F(T0), rest + d, interp='CONSTANT')
            key(o, 'location', F(t0), rest + d)
            key(o, 'location', F(t0 + 1.7), rest)


def _sort_key(o):
    # bottom-up order, using the object's bounding box centre in z
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return sum(v.z for v in bb) / 8


def _animate_flight(fm):
    root, s1, s2, pay = fm.root, fm.s1, fm.s2, fm.pay
    # lift-off: rocket on the pad, rising with ~0.54 g net acceleration
    key(root, 'location', 1, (0, 0, 0), interp='CONSTANT')
    for k in range(0, 30):
        t = 238.0 + k * 0.3
        key(root, 'location', F(t), (0, 0, liftoff_z(t)), interp='LINEAR')
    # staging shot: the stack is moved to space, pitched over
    key(root, 'location', F(247.0), SPACE, interp='CONSTANT')
    root.rotation_mode = 'XYZ'
    key(root, 'rotation_euler', 1, (0, 0, 0), interp='CONSTANT')
    key(root, 'rotation_euler', F(247.0), (0, math.radians(72), 0), interp='CONSTANT')
    # s1 drops back after separation at 249.4 and tumbles slowly
    key(s1, 'location', F(249.4), (0, 0, 0), interp='CONSTANT')
    for k in range(1, 30):
        t = 249.4 + k * 0.4
        tt = t - 249.4
        key(s1, 'location', F(t), (0.04 * tt * tt, 0, -2.4 * tt - 1.5 * tt * tt), interp='LINEAR')
    s1.rotation_mode = 'XYZ'
    key(s1, 'rotation_euler', F(249.4), (0, 0, 0))
    key(s1, 'rotation_euler', F(261.0), (math.radians(4), math.radians(-14), 0))
    key(s1, 'location', F(261.0), (0, 0, 0), interp='CONSTANT')
    key(s1, 'rotation_euler', F(261.0), (0, 0, 0), interp='CONSTANT')
    # fairing halves swing open about their base hinges, then fall away
    for name, sgn in (('A', 1), ('B', -1)):
        h = fm.hinges[name]
        h.rotation_mode = 'XYZ'
        base = h.location.copy()
        key(h, 'rotation_euler', F(255.2), (0, 0, 0))
        key(h, 'rotation_euler', F(256.6), (0, sgn * math.radians(28), 0))
        key(h, 'rotation_euler', F(261.0), (0, sgn * math.radians(64), 0))
        key(h, 'location', F(255.9), base)
        key(h, 'location', F(261.0), base + Vector((sgn * 9.0, 0, -12.0)))
        key(h, 'location', F(261.05), base + Vector((sgn * 400.0, 0, -12.0)), interp='CONSTANT')
    # orbit shot: horizontal, payload released at 265.2
    key(root, 'rotation_euler', F(261.0), (0, math.radians(90), 0), interp='CONSTANT')
    key(pay, 'location', F(265.2), (0, 0, 0))
    key(pay, 'location', F(269.9), (0, 0, 2.6))
