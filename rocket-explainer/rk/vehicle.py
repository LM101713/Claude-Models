"""The launch vehicle: a generic two-stage kerosene / LOX rocket, 55.6 m tall, 3.66 m wide.

Every structural part is its own object, tagged with an assembly group (obj['grp']) so
the build chapter can fly them in one at a time. Object origins stay at the world
origin (engines at their gimbal points), so moving an object never changes its shape.
"""
import math

import bpy
from mathutils import Vector

from . import engine, geo
from .palette import M

R = 1.83          # outer radius
T = 0.025         # skin thickness (slightly thicker than real so the cut reads)
RI = R - T        # inner radius

# stations (z, metres from the bottom of the aft skirt)
Z = dict(
    gimbal1=1.90, heatshield=0.25, aft_top=3.6,
    rp1_top=12.4, it_top=15.0, lox_top=30.6, fwd_top=32.0,
    is_top=36.6, gimbal2=35.30, s2_cb=39.2, s2_top=42.6, s2_fwd_top=43.2,
    paf_top=44.2, fair_cyl0=44.0, fair_cyl1=50.0, tip=55.6,
)
RP1_DOME, LOX_DOME, S2_DOME = 1.0, 0.9, 0.8
RING_R = 1.15     # radius of the six outer engines


def _tag(obj, grp, cut=False, cutmat='cut'):
    obj['grp'] = grp
    obj['cut'] = cut
    obj['cutmat'] = cutmat
    return obj


def shell(name, prof, col, m, grp, t=T, cut=True, segs=128):
    o = geo.revolve(name, prof, col, m, segs=segs)
    geo.solidify(o, t, offset=-1.0)
    return _tag(o, grp, cut)


def barrel(name, z0, z1, col, m, grp, segs=128):
    return shell(name, [(R, z0), (R, z1)], col, m, grp, segs=segs)


def weld_land(name, z, col, grp):
    o = geo.revolve(name, [(R - 0.002, z - 0.035), (R + 0.006, z - 0.03), (R + 0.006, z + 0.03),
                           (R - 0.002, z + 0.035)], col, M['paint_dim'], segs=128,
                    closed_profile=True)
    return _tag(o, grp, True)


def dome(name, z_base, depth, up, col, m, grp, r=RI - 0.002):
    prof = geo.ellipse_dome(r, depth, z_base, up=up, n=24)
    if not up:
        prof = prof  # rim first, pole last; solidify direction handled by offset sign
    o = geo.revolve(name, prof, col, m, segs=96)
    geo.solidify(o, 0.02, offset=0.0)
    return _tag(o, grp, True)


def liquid(name, prof, col, m, grp):
    o = geo.revolve(name, prof, col, m, segs=96, closed_profile=prof[0][0] > 1e-6)
    return _tag(o, grp, True, cutmat=m.name)


def baffle(name, z, col, grp, r_in=1.42):
    o = geo.revolve(name, [(r_in, z - 0.012), (RI - 0.004, z - 0.012), (RI - 0.004, z + 0.012),
                           (r_in, z + 0.012)], col, M['alu_inner'], segs=96, closed_profile=True)
    return _tag(o, grp, True)


def build(col):
    parts, anchors = {}, {}

    def add(o):
        parts[o.name] = o
        return o

    # ------------------------------------------------------------ STAGE 1: aft section
    add(barrel('S1_aft_skirt', 0.0, Z['aft_top'], col, M['paint_dim'], 's1_aft'))
    # heat shield with seven engine openings
    hs = geo.cylinder('S1_heatshield_raw', RI - 0.005, 0.06, col, M['heatshield'],
                      loc=(0, 0, Z['heatshield']), segs=96)
    holes = []
    for (x, y) in _engine_xy():
        h = geo.cylinder('hole', 0.37, 0.4, col, None, loc=(x, y, Z['heatshield']), segs=48)
        holes.append(h)
    for h in holes:
        geo.bool_cut(hs, h, 'EXACT')
    hs_j = geo.join([hs], 'S1_heatshield')
    for h in holes:
        bpy.data.objects.remove(h)
    add(_tag(hs_j, 's1_thrust', False))

    # thrust structure: hub, radial beams, outer ring, engine pads
    zt0, zt1 = Z['gimbal1'] + 0.06, Z['gimbal1'] + 0.50
    ts = [geo.cylinder('ts_hub', 0.32, zt1 - zt0, col, M['alu'], loc=(0, 0, (zt0 + zt1) / 2), segs=48)]
    ts.append(geo.revolve('ts_ring', [(RI - 0.14, zt0), (RI - 0.005, zt0), (RI - 0.005, zt1),
                                      (RI - 0.14, zt1)], col, M['alu'], segs=96, closed_profile=True))
    for k in range(6):
        a = math.tau * (k + 0.5) / 6
        mid = (RI + 0.3) / 2
        ts.append(geo.box('ts_beam', (RI - 0.3, 0.07, zt1 - zt0), col, M['alu'],
                          loc=(mid * math.cos(a), mid * math.sin(a), (zt0 + zt1) / 2), rot=(0, 0, a)))
    for (x, y) in _engine_xy():
        ts.append(geo.cylinder('ts_pad', 0.17, 0.10, col, M['dark_steel'],
                               loc=(x, y, Z['gimbal1'] + 0.08), segs=32))
    add(_tag(geo.join(ts, 'S1_thrust_structure'), 's1_thrust', False))

    # engines: one joined sea-level engine mesh, seven linked copies
    ecol = geo.collection('COL_engine_parts_tmp')
    P, eanch, _, _, _ = engine.build(ecol, 'e1_', vacuum=False, hero=False)
    e_mesh_obj = geo.join(list(P.values()), 'E1_mesh_src')
    engines = []
    for i, ((x, y), rot) in enumerate(zip(_engine_xy(), _engine_rot())):
        o = bpy.data.objects.new(f'S1_engine_{i}', e_mesh_obj.data)
        geo.link(o, col)
        o.location = (x, y, Z['gimbal1'])
        o.rotation_euler = (0, 0, rot)
        engines.append(add(_tag(o, 's1_engines', False)))
    bpy.data.objects.remove(e_mesh_obj)
    bpy.data.collections.remove(ecol)

    # ------------------------------------------------------------ STAGE 1: RP-1 tank
    zb, zt = Z['aft_top'], Z['rp1_top']
    n = 4
    for k in range(n):
        z0 = zb + (zt - zb) * k / n
        z1 = zb + (zt - zb) * (k + 1) / n
        add(barrel(f'S1_rp1_barrel_{k}', z0, z1, col, M['paint'], 's1_rp1_barrels'))
        if k > 0:
            add(weld_land(f'S1_rp1_weld_{k}', z0, col, 's1_rp1_barrels'))
    add(dome('S1_rp1_aft_dome', zb, RP1_DOME, False, col, M['alu'], 's1_rp1_domes'))
    add(dome('S1_rp1_fwd_dome', zt, RP1_DOME, True, col, M['alu'], 's1_rp1_domes'))
    # LOX tunnel through the fuel tank, and the downcomer inside it
    add(shell('S1_lox_tunnel', [(0.24, zb - RP1_DOME + 0.01), (0.24, zt + RP1_DOME - 0.01)], col,
              M['alu_inner'], 's1_internals', t=0.015, segs=48))
    for k, z in enumerate((6.4, 9.4)):
        add(baffle(f'S1_rp1_baffle_{k}', z, col, 's1_internals'))
    # propellant: an annulus of RP-1 around the tunnel, filled to 11.6 m
    rl = RI - 0.022
    rp1_prof = [(0.255, zb - RP1_DOME * math.sqrt(max(0, 1 - (0.255 / rl) ** 2)) + 0.03)]
    for (r, z) in reversed(geo.ellipse_dome(rl, RP1_DOME - 0.025, zb, up=False, n=24)):
        if r > 0.255:
            rp1_prof.append((r, z))
    rp1_prof += [(rl, 11.6), (0.255, 11.6)]
    add(liquid('S1_rp1_liquid', rp1_prof, col, M['rp1'], 's1_liquids'))

    # ------------------------------------------------------------ STAGE 1: intertank
    it0, it1 = Z['rp1_top'], Z['it_top']
    it = [geo.revolve('it_skin', [(R, it0), (R, it1)], col, M['stringer'], segs=128)]
    geo.solidify(it[0], T, offset=-1.0)
    for k in range(60):
        a = math.tau * k / 60
        it.append(geo.box('it_str', (0.05, 0.035, it1 - it0 - 0.06), col, M['stringer'],
                          loc=((R + 0.012) * math.cos(a), (R + 0.012) * math.sin(a), (it0 + it1) / 2),
                          rot=(0, 0, a)))
    for z in (it0 + 0.03, it1 - 0.03):
        it.append(geo.revolve('it_ring', [(R - 0.002, z - 0.03), (R + 0.03, z - 0.03), (R + 0.03, z + 0.03),
                                          (R - 0.002, z + 0.03)], col, M['stringer'], segs=128,
                              closed_profile=True))
    add(_tag(geo.join(it, 'S1_intertank'), 's1_intertank', True))
    # helium bottles (composite-overwrapped pressure vessels) and avionics
    zc = 13.78
    for k, a in enumerate((math.radians(150), math.radians(30), math.radians(270))):
        add(_tag(geo.sphere(f'S1_copv_{k}', 0.33, col, M['copv'],
                            loc=(1.18 * math.cos(a), 1.18 * math.sin(a), zc)), 's1_intertank_eq'))
    for k, a in enumerate((math.radians(100), math.radians(200), math.radians(-150))):
        add(_tag(geo.box(f'S1_avionics_{k}', (0.42, 0.20, 0.34), col, M['avionics'],
                         loc=(1.55 * math.cos(a), 1.55 * math.sin(a), 13.55), rot=(0, 0, a + math.pi / 2),
                         bevel=0.01), 's1_intertank_eq'))
    anchors['copv'] = Vector((1.18 * math.cos(math.radians(30)), 1.18 * math.sin(math.radians(30)), zc))

    # ------------------------------------------------------------ STAGE 1: LOX tank
    zb, zt = Z['it_top'], Z['lox_top']
    n = 6
    for k in range(n):
        z0 = zb + (zt - zb) * k / n
        z1 = zb + (zt - zb) * (k + 1) / n
        add(barrel(f'S1_lox_barrel_{k}', z0, z1, col, M['paint'], 's1_lox_barrels'))
        if k > 0:
            add(weld_land(f'S1_lox_weld_{k}', z0, col, 's1_lox_barrels'))
    add(dome('S1_lox_aft_dome', zb, LOX_DOME, False, col, M['alu'], 's1_lox_domes'))
    add(dome('S1_lox_fwd_dome', zt, LOX_DOME, True, col, M['alu'], 's1_lox_domes'))
    for k, z in enumerate((18.6, 22.0, 25.4, 28.6)):
        add(baffle(f'S1_lox_baffle_{k}', z, col, 's1_internals'))
    lox_prof = [(r, z) for (r, z) in reversed(geo.ellipse_dome(rl, LOX_DOME - 0.025, zb, up=False, n=24))]
    lox_prof[0] = (0.0, lox_prof[0][1])
    lox_prof += [(rl, 29.7), (0.0, 29.7)]
    # leave room for the downcomer through the bottom
    add(liquid('S1_lox_liquid', lox_prof, col, M['lox'], 's1_liquids'))
    # downcomer: LOX aft dome down the tunnel to the engine manifold
    z_dc_top = Z['it_top'] - LOX_DOME + 0.02
    add(_tag(geo.tube('S1_downcomer', [(0, 0, z_dc_top + 0.15), (0, 0, z_dc_top), (0, 0, 2.75)],
                      0.17, col, M['line_lox'], smooth=False, sides=32), 's1_internals', True))
    # pressurisation line from the helium bottles to the top of the LOX tank
    a = math.radians(150)
    he = [(1.18 * math.cos(a), 1.18 * math.sin(a), zc + 0.33), (1.60 * math.cos(a), 1.60 * math.sin(a), 14.6),
          (1.72 * math.cos(a), 1.72 * math.sin(a), 16.0), (1.72 * math.cos(a), 1.72 * math.sin(a), 30.1),
          (0.9 * math.cos(a), 0.9 * math.sin(a), 31.25)]
    add(_tag(geo.tube('S1_he_line', he, 0.035, col, M['line_he'], sides=12), 's1_internals', True))
    # forward skirt
    add(barrel('S1_fwd_skirt', Z['lox_top'], Z['fwd_top'], col, M['paint'], 's1_fwd'))

    # feed system in the engine bay
    feed = []
    lox_man_z, fuel_man_z = 2.78, 2.95
    feed.append(geo.torus('lox_manifold', 0.62, 0.09, col, M['line_lox'], loc=(0, 0, lox_man_z)))
    feed.append(geo.tube('lox_spoke_a', [(0, 0, lox_man_z), (0.62, 0, lox_man_z)], 0.08, col,
                         M['line_lox'], smooth=False))
    feed.append(geo.tube('lox_spoke_b', [(0, 0, lox_man_z), (-0.62, 0, lox_man_z)], 0.08, col,
                         M['line_lox'], smooth=False))
    feed.append(geo.torus('fuel_manifold', 1.05, 0.07, col, M['line_fuel'], loc=(0, 0, fuel_man_z)))
    for k in range(2):
        a = math.pi / 2 + math.pi * k
        rr = 0.7
        zd = geo.dome_z(rr, RI, RP1_DOME, Z['aft_top'], up=False)
        feed.append(geo.tube(f'fuel_out{k}', [(rr * math.cos(a), rr * math.sin(a), zd),
                                               (1.05 * math.cos(a), 1.05 * math.sin(a), fuel_man_z)],
                             0.075, col, M['line_fuel']))
    for (x, y), rot in zip(_engine_xy(), _engine_rot()):
        ca, sa = math.cos(rot), math.sin(rot)
        lin = Vector((x + 0.44 * ca, y + 0.44 * sa, Z['gimbal1'] + 0.18))
        fin = Vector((x + 0.54 * ca - 0.22 * sa, y + 0.54 * sa + 0.22 * ca, Z['gimbal1'] + 0.18))
        rad = Vector((x, y, 0)).length
        if rad < 0.1:
            lm = Vector((0.62, 0, lox_man_z))
            fm = Vector((1.05 * math.cos(1.2), 1.05 * math.sin(1.2), fuel_man_z))
        else:
            d = Vector((x, y, 0)).normalized()
            lm = Vector((d.x * 0.62, d.y * 0.62, lox_man_z))
            fm = Vector((d.x * 1.05, d.y * 1.05, fuel_man_z))
        feed.append(geo.tube('lox_feed', [lm, (lm + lin) / 2 + Vector((0, 0, 0.25)), lin], 0.055, col,
                             M['line_lox']))
        feed.append(geo.tube('fuel_feed', [fm, (fm + fin) / 2 + Vector((0, 0, 0.2)), fin], 0.045, col,
                             M['line_fuel']))
    add(_tag(geo.join(feed, 'S1_feed_lines'), 's1_feed', True))

    # raceway (cable and pressurisation tunnel) on the outside
    ra = math.radians(-125)
    add(_tag(geo.box('S1_raceway', (0.10, 0.24, Z['lox_top'] - Z['aft_top'] - 0.4), col, M['paint_dim'],
                     loc=((R + 0.045) * math.cos(ra), (R + 0.045) * math.sin(ra),
                          (Z['aft_top'] + Z['lox_top']) / 2), rot=(0, 0, ra), bevel=0.02), 's1_fwd'))

    # ------------------------------------------------------------ interstage
    is0, is1 = Z['fwd_top'], Z['is_top']
    ist = [geo.revolve('is_skin', [(R, is0), (R, is1)], col, M['graphite'], segs=128)]
    geo.solidify(ist[0], 0.04, offset=-1.0)
    for z in (is0 + 0.8, is0 + 1.9, is0 + 3.0, is1 - 0.2):
        ist.append(geo.revolve('is_frame', [(R - 0.03, z - 0.03), (R - 0.03, z + 0.03), (R - 0.13, z + 0.03),
                                            (R - 0.13, z - 0.03)], col, M['graphite'], segs=128,
                               closed_profile=True))
    add(_tag(geo.join(ist, 'S1_interstage'), 'interstage', True))
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        add(_tag(geo.cylinder(f'IS_pusher_{k}', 0.06, 0.45, col, M['actuator'],
                              loc=(1.62 * math.cos(a), 1.62 * math.sin(a), is1 - 0.35), segs=20),
                 'interstage', False))
    anchors['pusher'] = Vector((1.62 * math.cos(math.tau * 3.5 / 4), 1.62 * math.sin(math.tau * 3.5 / 4),
                                is1 - 0.35))

    # ------------------------------------------------------------ STAGE 2
    s2b, s2cb, s2t = Z['is_top'], Z['s2_cb'], Z['s2_top']
    for k in range(3):
        z0 = s2b + (s2t - s2b) * k / 3
        z1 = s2b + (s2t - s2b) * (k + 1) / 3
        add(barrel(f'S2_barrel_{k}', z0, z1, col, M['paint'], 's2_tank'))
        if k > 0:
            add(weld_land(f'S2_weld_{k}', z0, col, 's2_tank'))
    add(dome('S2_aft_dome', s2b, S2_DOME, False, col, M['alu'], 's2_tank'))
    add(dome('S2_common_bulkhead', s2cb, S2_DOME, False, col, M['alu'], 's2_tank'))
    add(dome('S2_fwd_dome', s2t, LOX_DOME, True, col, M['alu'], 's2_tank'))
    add(baffle('S2_lox_baffle', 40.6, col, 's2_tank'))
    # liquids: RP-1 fills the aft tank (up to the bulkhead), LOX the forward tank
    rp = [(r, z) for (r, z) in reversed(geo.ellipse_dome(rl, S2_DOME - 0.025, s2b, up=False, n=24))]
    rp[0] = (0.0, rp[0][1])
    top = [(r, z - 0.03) for (r, z) in geo.ellipse_dome(rl, S2_DOME, s2cb, up=False, n=24)]
    rp += [(rl, s2cb - 0.05)] + top
    rp[-1] = (0.0, rp[-1][1])
    add(liquid('S2_rp1_liquid', rp, col, M['rp1'], 's2_liquids'))
    lx = [(r, z + 0.03) for (r, z) in reversed(geo.ellipse_dome(rl, S2_DOME, s2cb, up=False, n=24))]
    lx[0] = (0.0, lx[0][1])
    lx += [(rl, 42.05), (0.0, 42.05)]
    add(liquid('S2_lox_liquid', lx, col, M['lox'], 's2_liquids'))
    add(_tag(geo.tube('S2_lox_feed', [(0, 0, s2cb - S2_DOME + 0.02), (0, 0, s2b - S2_DOME - 0.05),
                                      (0.0, 0, Z['gimbal2'] + 0.30), (0.44, 0, Z['gimbal2'] + 0.18)],
                      0.08, col, M['line_lox']), 's2_tank', True))
    add(barrel('S2_fwd_skirt', s2t, Z['s2_fwd_top'], col, M['paint'], 's2_tank'))
    add(_tag(geo.box('S2_raceway', (0.09, 0.22, s2t - s2b - 0.3), col, M['paint_dim'],
                     loc=((R + 0.04) * math.cos(ra), (R + 0.04) * math.sin(ra), (s2b + s2t) / 2),
                     rot=(0, 0, ra), bevel=0.02), 's2_tank'))
    # S2 thrust cone and engine
    tc = geo.revolve('S2_thrust_cone', [(RI - 0.01, s2b + 0.02), (0.36, Z['gimbal2'] + 0.10)], col,
                     M['graphite'], segs=96)
    geo.solidify(tc, 0.03, offset=0.0)
    add(_tag(tc, 's2_engine', True))
    for k, a in enumerate((math.radians(60), math.radians(200))):
        add(_tag(geo.sphere(f'S2_copv_{k}', 0.24, col, M['copv'],
                            loc=(1.25 * math.cos(a), 1.25 * math.sin(a), 35.95)), 's2_engine'))
    ecol = geo.collection('COL_engine_parts_tmp2')
    P2, _, _, _, _ = engine.build(ecol, 'e2_', vacuum=True, hero=False)
    e2 = geo.join(list(P2.values()), 'S2_engine')
    col.objects.link(e2)
    for c in list(e2.users_collection):
        if c != col:
            c.objects.unlink(e2)
    bpy.data.collections.remove(ecol)
    e2.location = (0, 0, Z['gimbal2'])
    add(_tag(e2, 's2_engine', False))
    anchors['mvac'] = Vector((0, -1.0, Z['gimbal2'] - 2.8))

    # ------------------------------------------------------------ payload
    paf = geo.revolve('PAF', [(1.72, Z['s2_fwd_top'] - 0.02), (0.82, Z['paf_top'])], col, M['graphite'],
                      segs=96)
    geo.solidify(paf, 0.03, offset=0.0)
    paf_ring = geo.torus('PAF_ring', 0.82, 0.04, col, M['steel'], loc=(0, 0, Z['paf_top']))
    add(_tag(geo.join([paf, paf_ring], 'Payload_adapter'), 'payload', False))
    sat = _satellite(col, Z['paf_top'])
    for o in sat:
        add(_tag(o, 'payload', False))

    # ------------------------------------------------------------ fairing
    for k, (a0, a1) in enumerate(((-math.pi / 2, math.pi / 2), (math.pi / 2, 3 * math.pi / 2))):
        o = geo.revolve(f'Fairing_{"AB"[k]}', _fairing_profile(), col, M['paint'], segs=72, a0=a0, a1=a1)
        geo.solidify(o, 0.035, offset=-1.0)
        add(_tag(o, 'fairing', True))

    # ------------------------------------------------------------ label anchors (world)
    anchors.update({
        'fairing': Vector((1.6, -1.6, 51.5)),
        'payload': Vector((0.5, -0.75, 45.3)),
        'paf': Vector((1.0, -0.9, 43.75)),
        's2_lox': Vector((1.0, -1.0, 41.0)),
        's2_rp1': Vector((1.0, -1.0, 37.9)),
        'common_bulkhead': Vector((0.95, -0.95, 38.85)),
        'interstage': Vector((R * 0.71, -R * 0.71, 33.2)),
        's1_lox': Vector((1.1, -1.1, 24.0)),
        'baffle': Vector((1.30, -1.15, 22.0)),
        'downcomer': Vector((0.12, -0.12, 9.0)),
        'tunnel': Vector((0.17, -0.17, 7.6)),
        's1_rp1': Vector((1.1, -1.1, 8.0)),
        'intertank': Vector((R * 0.71, -R * 0.71, 13.6)),
        'thrust_structure': Vector((1.25, -0.9, 2.2)),
        'engines': Vector((RING_R * math.cos(math.radians(-60)), RING_R * math.sin(math.radians(-60)), 0.3)),
        'he_line': Vector(he[3]) * 1.0,
        'raceway': Vector(((R + 0.09) * math.cos(ra), (R + 0.09) * math.sin(ra), 20.0)),
        'fwd_skirt': Vector((R * 0.71, -R * 0.71, 31.3)),
        'heatshield': Vector((1.2, -0.95, Z['heatshield'])),
        'aft_skirt': Vector((R * 0.71, -R * 0.71, 2.8)),
        'feed_lines': Vector((0.8, -0.5, 2.9)),
        's2_engine': Vector((0.3, -0.3, Z['gimbal2'] - 0.6)),
        'nozzle_ext': Vector((0.85, -0.85, 32.5)),
        'lox_dome': Vector((0.7, -0.7, 31.25)),
        'weld': Vector((R * 0.71, -R * 0.71, 20.2)),
        'top': Vector((0, 0, Z['tip'])),
        'bottom': Vector((0, 0, -0.85)),
    })
    return parts, anchors


def _engine_xy():
    pts = [(0.0, 0.0)]
    for k in range(6):
        a = math.tau * k / 6
        pts.append((RING_R * math.cos(a), RING_R * math.sin(a)))
    return pts


def _engine_rot():
    # outer engines turn their turbopumps outward; the centre one points between two
    return [math.radians(30)] + [math.tau * k / 6 for k in range(6)]


def _fairing_profile():
    zb, zc0, zc1, zt = Z['s2_fwd_top'], Z['fair_cyl0'], Z['fair_cyl1'], Z['tip']
    Rf = 2.25
    prof = [(R, zb), (R + 0.02, zb + 0.05), (Rf, zc0), (Rf, zc1)]
    L = zt - zc1
    rho = (Rf ** 2 + L ** 2) / (2 * Rf)
    n = 22
    for k in range(1, n):
        x = L * k / n
        r = math.sqrt(rho ** 2 - (L - x) ** 2) + Rf - rho
        prof.append((max(r, 0.0), zc1 + x))
    # small blunt tip
    prof.append((0.12, zt - 0.03))
    prof.append((0.0, zt))
    return prof


def _satellite(col, z0):
    objs = []
    bus = geo.box('Sat_bus', (1.45, 1.45, 2.0), col, M['gold'], loc=(0, 0, z0 + 1.05), bevel=0.03)
    objs.append(bus)
    objs.append(geo.box('Sat_deck', (1.5, 1.5, 0.06), col, M['white_mli'], loc=(0, 0, z0 + 2.08)))
    objs.append(geo.cylinder('Sat_iface', 0.80, 0.08, col, M['steel'], loc=(0, 0, z0 + 0.04), segs=64))
    for s in (-1, 1):
        objs.append(geo.box(f'Sat_array_{s}', (1.2, 0.14, 1.75), col, M['solar'],
                            loc=(0, s * 0.83, z0 + 1.05), bevel=0.01))
        for k in range(4):
            objs.append(geo.box(f'Sat_array_gap_{s}_{k}', (1.22, 0.145, 0.012), col, M['steel'],
                                loc=(0, s * 0.83, z0 + 0.35 + k * 0.45)))
    dish = geo.revolve('Sat_dish', geo.ellipse_dome(0.62, 0.16, z0 + 2.48, up=False, n=14)[::-1], col,
                       M['white_mli'], segs=64)
    geo.solidify(dish, 0.02, offset=0.0)
    objs.append(dish)
    objs.append(geo.cylinder('Sat_mast', 0.05, 0.38, col, M['steel'], loc=(0, 0, z0 + 2.27), segs=16))
    objs.append(geo.cylinder('Sat_feed', 0.06, 0.12, col, M['white_mli'], loc=(0, 0.05, z0 + 2.75), segs=16))
    return objs
