"""A gas-generator-cycle kerosene / liquid-oxygen engine.

Local frame: the gimbal pivot is the origin and the engine hangs down -Z. The
proportions follow a typical ~800 kN sea-level engine: a 0.38 m chamber, 0.20 m
throat, a 0.92 m exit and an expansion ratio of about 21.
"""
import math

from mathutils import Vector

from . import geo
from .palette import M

# Key stations (metres, engine frame)
Z_INJ_TOP = -0.30
Z_CH_TOP = -0.40
Z_CH_BOT = -0.80
Z_THROAT = -0.98
R_CH = 0.19
R_TH = 0.10
TP_X = 0.44          # turbopump shaft position


def bell(r_t, z_t, r_e, z_e, th_n=32.0, th_e=9.0, n=28):
    """Rao-style bell: quadratic Bezier from the throat to the exit, (r, z) points."""
    L = z_t - z_e
    tn, te = math.tan(math.radians(th_n)), math.tan(math.radians(th_e))
    x1 = (r_e - r_t - L * te) / (tn - te)
    p0, p1, p2 = (0.0, r_t), (x1, r_t + x1 * tn), (L, r_e)
    pts = []
    for k in range(n + 1):
        t = k / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        r = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((r, z_t - x))
    return pts


def chamber_contour(r_exit=0.46, z_exit=-2.75):
    """Inner gas-side contour from the injector face to the nozzle exit."""
    pts = [(R_CH, Z_CH_TOP), (R_CH, Z_CH_BOT)]
    for k in range(1, 9):
        t = k / 8
        s = 0.5 - 0.5 * math.cos(math.pi * t)
        pts.append((R_CH + (R_TH - R_CH) * s, Z_CH_BOT + (Z_THROAT - Z_CH_BOT) * t))
    pts += bell(R_TH, Z_THROAT, r_exit, z_exit)[1:]
    return pts


def r_at(contour, z):
    """Radius of a (r, z) contour (z decreasing) at height z."""
    for (r0, z0), (r1, z1) in zip(contour, contour[1:]):
        if z1 <= z <= z0 or z0 <= z <= z1:
            t = 0 if z1 == z0 else (z - z0) / (z1 - z0)
            return r0 + (r1 - r0) * t
    return contour[-1][0]


def build(col, prefix, vacuum=False, hero=False):
    """Build one engine. Returns (parts dict, anchors dict, flow paths dict).

    hero=True keeps every part separate and adds the cooling-channel ribs and the
    injector elements; otherwise the caller usually joins the parts into one mesh.
    """
    P = {}
    z_exit = -1.62 if vacuum else -2.75
    contour = chamber_contour()
    if vacuum:
        contour = [p for p in contour if p[1] >= z_exit - 1e-6]
        if contour[-1][1] > z_exit:
            contour.append((r_at(chamber_contour(), z_exit), z_exit))
    r_end = contour[-1][0]

    # --- regeneratively cooled chamber + nozzle: liner and jacket
    wall = 0.018
    liner = geo.revolve(prefix + 'chamber_liner', contour, col, M['copper'], segs=96)
    geo.solidify(liner, 0.006, offset=1.0)
    split = Z_THROAT - 0.12
    jacket_prof = [(r + wall, z) for (r, z) in contour if z >= split - 1e-6]
    jacket_prof.append((r_at(contour, split) + wall, split))
    jacket = geo.revolve(prefix + 'chamber_jacket', jacket_prof, col, M['nozzle'], segs=96)
    geo.solidify(jacket, 0.008, offset=1.0)
    tubes_prof = [(r_at(contour, split) + wall, split)] + [(r + wall, z) for (r, z) in contour if z < split]
    tw = geo.revolve_fluted(prefix + 'nozzle_tubes', tubes_prof, col, M['nozzle'],
                            flutes=144 if hero else 96, amp=0.007, segs_per=4 if hero else 2)
    geo.solidify(tw, 0.008, offset=1.0)
    P['liner'], P['jacket'], P['nozzle_tubes'] = liner, jacket, tw
    # chamber flange and bolt circle where the injector head meets the chamber
    P['ch_flange'] = geo.revolve(prefix + 'ch_flange', [(R_CH + wall, Z_CH_TOP - 0.03), (R_CH + wall + 0.035, Z_CH_TOP - 0.03),
                                                        (R_CH + wall + 0.035, Z_CH_TOP - 0.06), (R_CH + wall, Z_CH_TOP - 0.06)],
                                 col, M['steel'], segs=96, closed_profile=True)
    P['ch_bolts'] = geo.bolt_ring(prefix + 'ch_bolts', R_CH + wall + 0.022, Z_CH_TOP - 0.025, 24, col,
                                  M['dark_steel'], r=0.007, h=0.016)

    # injector head: a squat dome over the chamber
    inj = [(0.0, Z_INJ_TOP + 0.02), (0.10, Z_INJ_TOP + 0.01), (0.17, Z_INJ_TOP - 0.03),
           (R_CH + wall + 0.012, Z_CH_TOP + 0.01), (R_CH + wall + 0.012, Z_CH_TOP - 0.03),
           (R_CH, Z_CH_TOP - 0.03), (R_CH - 0.002, Z_CH_TOP - 0.005), (0.0, Z_CH_TOP - 0.005)]
    P['injector'] = geo.revolve(prefix + 'injector', inj, col, M['steel'], segs=64)

    # manifold rings: regen inlet manifold on the nozzle, exit stiffener, hat bands
    z_man = -1.45 if not vacuum else -1.50
    P['regen_manifold'] = geo.torus(prefix + 'regen_manifold', r_at(contour, z_man) + wall + 0.035,
                                    0.032, col, M['steel'], loc=(0, 0, z_man))
    P['exit_ring'] = geo.torus(prefix + 'exit_ring', r_end + wall + 0.006, 0.012, col,
                               M['nozzle'], loc=(0, 0, z_exit + 0.012))
    for k, z in enumerate([-1.15, -1.8, -2.3] if not vacuum else [-1.15]):
        if z > z_exit + 0.05:
            P[f'hatband{k}'] = geo.torus(prefix + f'hatband{k}', r_at(contour, z) + wall + 0.008,
                                         0.009, col, M['nozzle'], loc=(0, 0, z), minor=8)

    # --- gimbal block and thrust frame
    P['gimbal'] = geo.cylinder(prefix + 'gimbal', 0.07, 0.12, col, M['dark_steel'], segs=32)
    P['gimbal_x'] = geo.cylinder(prefix + 'gimbal_pin', 0.035, 0.22, col, M['steel'],
                                 rot=(0, math.pi / 2, 0), segs=24)
    struts = []
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        p_lo = (0.17 * math.cos(a), 0.17 * math.sin(a), Z_INJ_TOP - 0.02)
        struts.append(geo.tube(prefix + f'strut{k}', [(0, 0, -0.04), p_lo], 0.022, col,
                               M['dark_steel'], smooth=False, sides=10))
    P['thrust_frame'] = geo.join(struts, prefix + 'thrust_frame')

    # --- turbopump on a common shaft: LOX pump, fuel pump, turbine (top to bottom)
    tx = TP_X
    P['lox_pump'] = geo.revolve(prefix + 'lox_pump', [(0, -0.20), (0.07, -0.20), (0.12, -0.25),
                                                      (0.12, -0.33), (0.09, -0.37), (0, -0.37)],
                                col, M['pump'], loc=(tx, 0, 0), segs=48)
    P['lox_volute'] = geo.torus(prefix + 'lox_volute', 0.125, 0.045, col, M['pump'],
                                loc=(tx, 0, -0.295), segs=48, minor=12)
    P['fuel_pump'] = geo.revolve(prefix + 'fuel_pump', [(0, -0.40), (0.06, -0.40), (0.10, -0.44),
                                                        (0.10, -0.53), (0.07, -0.57), (0, -0.57)],
                                 col, M['pump'], loc=(tx, 0, 0), segs=48)
    P['fuel_volute'] = geo.torus(prefix + 'fuel_volute', 0.105, 0.04, col, M['pump'],
                                 loc=(tx, 0, -0.49), segs=48, minor=12)
    P['pump_bolts_a'] = geo.bolt_ring(prefix + 'pump_bolts_a', 0.105, -0.205, 16, col, M['dark_steel'],
                                      loc=(tx, 0, 0))
    P['pump_bolts_b'] = geo.bolt_ring(prefix + 'pump_bolts_b', 0.085, -0.405, 14, col, M['dark_steel'],
                                      loc=(tx, 0, 0))
    P['turb_bolts'] = geo.bolt_ring(prefix + 'turb_bolts', 0.135, -0.625, 18, col, M['dark_steel'],
                                    loc=(tx, 0, 0))
    P['shaft_housing'] = geo.cylinder(prefix + 'shaft_housing', 0.05, 0.75, col, M['dark_steel'],
                                      loc=(tx, 0, -0.50), segs=24)
    P['turbine'] = geo.revolve(prefix + 'turbine', [(0, -0.62), (0.08, -0.62), (0.15, -0.66),
                                                    (0.15, -0.76), (0.10, -0.80), (0, -0.80)],
                               col, M['turbine'], loc=(tx, 0, 0), segs=48)
    # turbine exhaust duct runs down the side of the bell and dumps overboard
    ex_end_z = -2.05 if not vacuum else -1.35
    ex_pts = [(tx, 0, -0.78), (tx + 0.06, 0, -0.92), (tx + 0.10, 0, -1.25),
              (r_at(chamber_contour(), ex_end_z) + 0.20, 0, ex_end_z)]
    P['exhaust'] = geo.tube(prefix + 'exhaust', ex_pts, 0.055, col, M['turbine'],
                            radius_fn=lambda t: 0.055 + 0.03 * t * t)
    # gas generator: a small combustor that burns a little fuel-rich propellant to spin the turbine
    gg_c = Vector((tx - 0.13, 0.20, -0.72))
    P['gas_generator'] = geo.revolve(prefix + 'gas_generator',
                                     [(0, 0.10), (0.035, 0.10), (0.05, 0.06), (0.05, -0.08),
                                      (0.03, -0.11), (0, -0.11)], col, M['gg'],
                                     loc=gg_c, segs=32)
    gg_duct = [gg_c + Vector((0, 0, -0.10)), (tx - 0.10, 0.12, -0.80), (tx - 0.06, 0.05, -0.74)]
    P['gg_duct'] = geo.tube(prefix + 'gg_duct', gg_duct, 0.025, col, M['gg'])

    # --- valves and lines
    mov_c = Vector((0.22, -0.13, -0.20))
    mfv_c = Vector((0.36, -0.22, -0.78))
    P['mov'] = geo.cylinder(prefix + 'mov', 0.055, 0.11, col, M['valve'], loc=mov_c,
                            rot=(math.pi / 2, 0, 0.6), segs=24)
    P['mov_act'] = geo.box(prefix + 'mov_act', (0.07, 0.06, 0.08), col, M['dark_steel'],
                           loc=mov_c + Vector((0, 0, 0.07)))
    P['mfv'] = geo.cylinder(prefix + 'mfv', 0.05, 0.10, col, M['valve'], loc=mfv_c,
                            rot=(0, 0, 0), segs=24)
    P['mfv_act'] = geo.box(prefix + 'mfv_act', (0.06, 0.07, 0.07), col, M['dark_steel'],
                           loc=mfv_c + Vector((0.06, -0.03, 0)))

    lox_in = [(tx, 0, 0.18), (tx, 0, 0.02), (tx, 0, -0.20)]
    fuel_in = [(tx + 0.10, 0.22, 0.18), (tx + 0.10, 0.22, -0.20), (tx + 0.10, 0.12, -0.46),
               (tx + 0.06, 0.04, -0.48)]
    lox_dis = [(tx - 0.06, -0.11, -0.295), mov_c + Vector((0.04, 0.02, 0)), mov_c,
               mov_c + Vector((-0.08, 0.04, -0.01)), (0.05, -0.03, Z_INJ_TOP + 0.03)]
    rman_z = z_man
    rman_r = r_at(contour, rman_z) + wall + 0.035
    fuel_dis = [(tx - 0.05, -0.10, -0.49), (tx - 0.04, -0.20, -0.60), mfv_c + Vector((0, 0, 0.06)),
                mfv_c, mfv_c + Vector((0, 0, -0.06)), (0.33, -0.25, -1.10),
                (rman_r * 0.70, -rman_r * 0.72, rman_z + 0.02)]
    P['lox_inlet'] = geo.tube(prefix + 'lox_inlet', lox_in, 0.06, col, M['line_lox'], smooth=False)
    P['fuel_inlet'] = geo.tube(prefix + 'fuel_inlet', fuel_in, 0.05, col, M['line_fuel'])
    P['lox_discharge'] = geo.tube(prefix + 'lox_discharge', lox_dis, 0.038, col, M['line_lox'])
    P['fuel_discharge'] = geo.tube(prefix + 'fuel_discharge', fuel_dis, 0.034, col, M['line_fuel'])
    # gas-generator feeds tapped off both pump discharges
    gg_lox = [(tx - 0.05, 0.10, -0.30), (tx - 0.15, 0.20, -0.45), gg_c + Vector((0, 0, 0.10))]
    gg_fuel = [(tx - 0.02, 0.09, -0.50), (tx - 0.08, 0.17, -0.55), gg_c + Vector((0.02, 0, 0.09))]
    P['gg_lox'] = geo.tube(prefix + 'gg_lox_line', gg_lox, 0.014, col, M['line_lox'])
    P['gg_fuel'] = geo.tube(prefix + 'gg_fuel_line', gg_fuel, 0.014, col, M['line_fuel'])

    # --- thrust vector control actuators (static here; the story rigs the hero ones)
    act_pairs = []
    for k, a in enumerate((-math.pi / 2, math.pi)):
        lo = Vector((0.24 * math.cos(a), 0.24 * math.sin(a), -0.62))
        hi = Vector((0.50 * math.cos(a), 0.50 * math.sin(a), 0.18))
        act_pairs.append((lo, hi))
        if not hero:
            P[f'tvc{k}'] = geo.tube(prefix + f'tvc{k}', [lo, hi], 0.032, col, M['actuator'],
                                    smooth=False, sides=14)
            P[f'tvc{k}_lug'] = geo.box(prefix + f'tvc{k}_lug', (0.07, 0.07, 0.05), col,
                                       M['dark_steel'], loc=lo)

    if hero:
        P['hx_coil'] = geo.helix(prefix + 'hx_coil', (tx + 0.075, 0), 0.085, 0.009, -1.05, -1.25, 4.5, col,
                                 M['line_he'])
        fl = []
        for name_, pts, rp in (('lox_in', lox_in, 0.06), ('fuel_in', fuel_in, 0.05),
                               ('lox_dis', lox_dis, 0.038), ('fuel_dis', fuel_dis, 0.034)):
            p0, p1 = Vector(pts[0]), Vector(pts[1])
            q0, q1 = Vector(pts[-1]), Vector(pts[-2])
            fl.append(geo.flange(prefix + name_ + '_f0', p0 + (p1 - p0).normalized() * 0.03, p1 - p0, rp, col,
                                 M['steel']))
            fl.append(geo.flange(prefix + name_ + '_f1', q0 + (q1 - q0).normalized() * 0.03, q1 - q0, rp, col,
                                 M['steel']))
        P['flanges'] = geo.join(fl, prefix + 'flanges')
        wires = []
        for k, (a, b) in enumerate((((0.20, 0.16, Z_INJ_TOP), (tx - 0.1, 0.18, -0.25)),
                                    ((-0.15, 0.12, Z_CH_TOP - 0.1), (-0.06, 0.30, -0.05)),
                                    ((tx, 0.13, -0.70), (tx - 0.05, 0.26, -0.20)))):
            mid = (Vector(a) + Vector(b)) / 2 + Vector((0, 0.08, 0))
            wires.append(geo.tube(prefix + f'wire{k}', [a, mid, b], 0.006, col, M['dark_steel'], sides=6))
        P['wires'] = geo.join(wires, prefix + 'wires')

    if vacuum:
        # radiatively cooled niobium-style nozzle extension
        ext = bell(r_end + wall, z_exit, 1.15, z_exit - 1.95, th_n=22, th_e=6, n=24)
        e = geo.revolve(prefix + 'nozzle_ext', ext, col, M['niobium'], segs=128)
        geo.solidify(e, 0.006, offset=1.0)
        P['nozzle_ext'] = e
        P['ext_flange'] = geo.torus(prefix + 'ext_flange', r_end + wall + 0.012, 0.016, col,
                                    M['steel'], loc=(0, 0, z_exit))

    if hero:
        # cooling channels between liner and jacket: thin radial ribs following the contour
        rib_contour = [p for p in contour if p[1] >= -1.55]
        ribs = []
        n_ribs = 72
        for k in range(n_ribs):
            a = math.tau * k / n_ribs
            pts = [((r + 0.012) * math.cos(a), (r + 0.012) * math.sin(a), z)
                   for r, z in rib_contour]
            ribs.append(geo.tube(prefix + f'rib{k}', pts, 0.0035, col, M['copper'], sides=4,
                                 smooth=False))
        P['cooling_ribs'] = geo.join(ribs, prefix + 'cooling_ribs')
        # injector face: a coaxial element pattern
        elems = []
        for ring_r, n in ((0.0, 1), (0.05, 8), (0.10, 14), (0.15, 20)):
            for k in range(n):
                a = math.tau * k / n + ring_r * 7
                elems.append(geo.cylinder(prefix + f'el{ring_r}_{k}', 0.008, 0.012, col,
                                          M['dark_steel'],
                                          loc=(ring_r * math.cos(a), ring_r * math.sin(a),
                                               Z_CH_TOP - 0.008), segs=10))
        P['injector_elements'] = geo.join(elems, prefix + 'injector_elements')

    anchors = {
        'gimbal': Vector((0, 0, 0)),
        'turbopump': Vector((tx, 0.0, -0.45)),
        'lox_pump': Vector((tx + 0.12, -0.05, -0.29)),
        'fuel_pump': Vector((tx + 0.10, -0.05, -0.49)),
        'turbine': Vector((tx + 0.15, -0.02, -0.72)),
        'gas_generator': Vector((gg_c.x, gg_c.y + 0.05, gg_c.z)),
        'exhaust': Vector(ex_pts[-1]) + Vector((0.03, 0, 0)),
        'injector': Vector((0.12, -0.10, Z_INJ_TOP - 0.02)),
        'chamber': Vector((0.0, -(R_CH + wall), -0.62)),
        'throat': Vector((0.0, -(R_TH + wall), Z_THROAT)),
        'nozzle': Vector((0.0, -(r_at(contour, -2.1) + wall), -2.1)),
        'regen_manifold': Vector((rman_r * 0.70, -rman_r * 0.72, rman_z)),
        'mov': mov_c, 'mfv': mfv_c,
        'tvc': (act_pairs[0][0] + act_pairs[0][1]) / 2,
    }
    # flow paths with the radius of the pipe each one runs along (start, end)
    flows = {
        'lox_in': (lox_in, 0.06, 0.06), 'lox_dis': (lox_dis, 0.038, 0.038),
        'fuel_in': (fuel_in, 0.05, 0.05), 'fuel_dis': (fuel_dis, 0.034, 0.034),
        'gg_lox': (gg_lox, 0.014, 0.014), 'gg_fuel': (gg_fuel, 0.014, 0.014),
        'gg_duct': (gg_duct, 0.025, 0.025), 'exhaust': (ex_pts, 0.055, 0.085),
    }
    return P, anchors, flows, act_pairs, contour
