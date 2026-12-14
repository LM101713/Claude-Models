"""Engineering simulations, all computed from the same model the CAD is generated from.

These are first-principles models, not a commercial FEA run: every assumption is a named constant
below and is printed in the report next to the result it drives.

* torsion()    : 3D beam / grillage finite-element model of the chassis plate, the two gearbox
                 bulkheads, the motor mount, the four standoffs and the upper deck. Rear bulkhead
                 clamped, torque applied at the front bulkhead, stiffness = torque / twist.
* arm_loads()  : statics of the double wishbone under a square-edge bump at speed, then bending and
                 axial stress at stations along each arm from the real sliced cross-sections.
* drivetrain() : brushless motor (kV, winding resistance, no-load current), pack and ESC resistance,
                 aero drag, rolling resistance and drivetrain efficiency -> top speed, wheel and motor
                 rpm, current, losses and temperature rise; plus a traction- and current-limited launch.
"""

import math

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from . import geo as G
from . import kin
from . import params as K

# ----------------------------------------------------------------------------- material (PAHT-CF)
E_PAHT = 4120.0          # MPa flexural modulus, dry, XY (Bambu PAHT-CF data as listed by resellers: 4120 +- 290)
E_PAHT_WET = 2500.0      # MPa after moisture conditioning (nylon softens; value is an estimate, see report)
NU = 0.38
SIGMA_XY = 125.0         # MPa bending strength XY, dry (listed 140 +- 8; knocked down for print defects)
SIGMA_XY_WET = 80.0      # MPa estimate when conditioned
E_ALU = 69000.0
G_ALU = 26000.0


# ============================================================================= 3D frame FE
class Frame:
    def __init__(self):
        self.nodes, self.els, self.idx = [], [], {}

    def node(self, p):
        k = tuple(round(float(c), 4) for c in p)
        if k not in self.idx:
            self.idx[k] = len(self.nodes)
            self.nodes.append(np.array(k))
        return self.idx[k]

    def beam(self, a, b, E, Gm, A, Iy, Iz, J, up=(0, 0, 1)):
        """Iy: bending about the local y axis (local z = `up` made perpendicular to the beam)."""
        i, j = self.node(a), self.node(b)
        if i != j:
            self.els.append((i, j, E, Gm, A, Iy, Iz, J, np.asarray(up, float)))

    def rigid(self, a, b):
        self.beam(a, b, 1e7, 1e7, 100.0, 1e5, 1e5, 1e5, up=(0.3, 0.5, 0.8))

    def solve(self, fixed, loads):
        n = len(self.nodes)
        Kg = np.zeros((6 * n, 6 * n))
        for i, j, E, Gm, A, Iy, Iz, J, up in self.els:
            d = self.nodes[j] - self.nodes[i]
            L = float(np.linalg.norm(d))
            ex = d / L
            if abs(np.dot(ex, up)) > 0.95:
                up = np.array([0.0, 1.0, 0.0]) if abs(ex[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
            ey = np.cross(up, ex)
            ey /= np.linalg.norm(ey)
            ez = np.cross(ex, ey)
            R = np.vstack([ex, ey, ez])
            k = np.zeros((12, 12))
            a = E * A / L
            t = Gm * J / L
            for (p, q, s) in ((0, 6, a), (3, 9, t)):
                k[p, p] = k[q, q] = s
                k[p, q] = k[q, p] = -s
            for (I, v, th, sg) in ((Iz, 1, 5, 1.0), (Iy, 2, 4, -1.0)):   # bending in local xy (about z) and xz (about y)
                c1, c2, c3, c4 = 12 * E * I / L ** 3, 6 * E * I / L ** 2, 4 * E * I / L, 2 * E * I / L
                v2, th2 = v + 6, th + 6
                k[v, v] = k[v2, v2] = c1
                k[v, v2] = k[v2, v] = -c1
                k[th, th] = k[th2, th2] = c3
                k[th, th2] = k[th2, th] = c4
                for (r, c, val) in ((v, th, c2), (v, th2, c2), (v2, th, -c2), (v2, th2, -c2)):
                    k[r, c] = k[c, r] = sg * val
            T = np.zeros((12, 12))
            for m in range(4):
                T[3 * m:3 * m + 3, 3 * m:3 * m + 3] = R
            kg = T.T @ k @ T
            dof = [6 * i + m for m in range(6)] + [6 * j + m for m in range(6)]
            Kg[np.ix_(dof, dof)] += kg
        F = np.zeros(6 * n)
        for p, vec in loads:
            i = self.node(p)
            F[6 * i:6 * i + 6] += np.asarray(vec, float)
        fix = []
        for p in fixed:
            i = self.node(p)
            fix += [6 * i + m for m in range(6)]
        free = np.setdiff1d(np.arange(6 * n), fix)
        u = np.zeros(6 * n)
        u[free] = np.linalg.solve(Kg[np.ix_(free, free)] + 1e-9 * np.eye(len(free)), F[free])
        return u


def _chassis_half_width(x):
    """Half width of the chassis plate at x, from the m1 outline (y >= 0 half)."""
    from .m1_chassis import HALF
    pts = sorted(HALF[1:-1], key=lambda p: p[0])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return float(np.interp(x, xs, ys))


def torsion(deck=True, mount_tie=True, E=E_PAHT, torque=1000.0):
    """Torsional stiffness between the gearbox bulkheads (N*m/deg and N*m/rad). torque in N*mm."""
    from .m1_chassis import deck_points
    from .m3_drivetrain import PLATE_Y, TAB_HOLE_X
    Gm = E / (2 * (1 + NU))
    t = K.T_CH
    zc = K.RIDE + t / 2
    xb = K.XF - K.GB_COLS[2][0]                 # inner through-bolt line: +-105
    fr = Frame()
    dx = 15.0
    xs = list(np.arange(-xb, xb + 1e-6, dx))
    ys = [-56.0, -28.0, 0.0, 28.0, 56.0]
    bw = 28.0
    present = lambda x, y: abs(y) <= _chassis_half_width(x) + 1e-6      # noqa: E731
    for y in ys:                                 # longitudinal strips
        for x0, x1 in zip(xs[:-1], xs[1:]):
            if present(x0, y) and present(x1, y):
                fr.beam((x0, y, zc), (x1, y, zc), E, Gm, bw * t, bw * t ** 3 / 12, t * bw ** 3 / 12, bw * t ** 3 / 6)
    for x in xs:                                 # transverse strips
        for y0, y1 in zip(ys[:-1], ys[1:]):
            if present(x, y0) and present(x, y1):
                fr.beam((x, y0, zc), (x, y1, zc), E, Gm, dx * t, dx * t ** 3 / 12, t * dx ** 3 / 12, dx * t ** 3 / 6)
    # gearbox bulkheads: rigid, clamp the plate across the gearbox width (|y| <= 28) on the bolt line
    zs = K.Z_AX + K.CAP_PAD_T                    # standoff base
    masters = {}
    for sgn in (1, -1):
        m = (sgn * xb, 0.0, zs)
        masters[sgn] = m
        for y in (-28.0, 0.0, 28.0):
            fr.rigid((sgn * xb, y, zc), m)
    if deck:
        zd = K.DECK_Z0 + K.DECK_T / 2
        soI = 5 * math.sqrt(3) / 144 * K.STANDOFF_AF ** 4 - math.pi * 3.0 ** 4 / 64
        soA = math.sqrt(3) / 2 * K.STANDOFF_AF ** 2 - math.pi * 1.5 ** 2
        for sgn in (1, -1):
            for y in (-14.0, 14.0):
                fr.rigid(masters[sgn], (sgn * xb, y, zs))
                fr.beam((sgn * xb, y, zs), (sgn * xb, y, zd), E_ALU, G_ALU, soA, soI, soI, 2 * soI)
                fr.rigid((sgn * xb, y, zd), (sgn * xb, 0.0, zd))
        # spine: section varies (waist, windows); in-plane bending is what resists the twist
        wx0, wx1, ww = K.DECK_WAIST
        td = K.DECK_T
        xd = sorted(set(list(np.arange(-xb, xb + 1e-6, 7.5)) + [K.XR + TAB_HOLE_X]))
        for x0, x1 in zip(xd[:-1], xd[1:]):
            xm = 0.5 * (x0 + x1)
            w = 2 * ww if wx0 <= xm <= wx1 else 2 * K.DECK_HALF_W
            win = (-70.0 <= xm <= -18.0) or (-8.0 <= xm <= 34.0)
            if win:                               # two rails beside a 14 mm window
                rail = (w - 14.0) / 2
                off = 7.0 + rail / 2
                A = 2 * rail * td
                Iv = 2 * rail * td ** 3 / 12
                Ih = 2 * (td * rail ** 3 / 12 + rail * td * off ** 2)
                J = 2 * rail * td ** 3 / 3
            else:
                A, Iv, Ih, J = w * td, w * td ** 3 / 12, td * w ** 3 / 12, w * td ** 3 / 3
            fr.beam((x0, 0.0, zd), (x1, 0.0, zd), E, Gm, A, Iv, Ih, J)
        if mount_tie:                             # motor mount: a 10 mm deep, ~60 mm wide framed plate standing on the chassis
            xm = K.XR + TAB_HOLE_X
            wy = PLATE_Y[1] - PLATE_Y[0]
            dm = K.MOTOR_PLATE_X0 + K.MOTOR_PLATE_T - K.MOTOR_FRAME_X0
            base = min(xs, key=lambda x: abs(x - xm))
            for y in (-28.0, 0.0, 28.0):
                fr.rigid((base, y, zc), (xm, 0.0, zc + 3.0))
            ztab = K.Z_AX + 22.0
            fr.beam((xm, 0.0, zc + 3.0), (xm, 0.0, ztab), E, Gm, wy * dm, wy * dm ** 3 / 12, dm * wy ** 3 / 12, wy * dm ** 3 / 3,
                    up=(1, 0, 0))
            wt = 14.0                             # the tab up to the deck
            fr.beam((xm, 0.0, ztab), (xm, 0.0, zd), E, Gm, wt * dm, wt * dm ** 3 / 12, dm * wt ** 3 / 12, wt * dm ** 3 / 3,
                    up=(1, 0, 0))
    u = fr.solve([masters[-1]], [(masters[1], (0, 0, 0, torque, 0, 0))])
    i = fr.node(masters[1])
    th = float(u[6 * i + 3])
    k_rad = torque / th / 1000.0                  # N*m / rad
    return dict(k_nm_per_rad=k_rad, k_nm_per_deg=k_rad * math.pi / 180.0, twist_deg_per_nm=math.degrees(1000.0 / (torque / th)),
                nodes=len(fr.nodes), elements=len(fr.els))


def torsion_table():
    rows = []
    for name, kw in (("Chassis plate only (before this pass)", dict(deck=False)),
                     ("+ upper deck on 4 standoffs", dict(deck=True, mount_tie=False)),
                     ("+ upper deck tied to the motor mount (as designed)", dict(deck=True, mount_tie=True)),
                     ("as designed, moisture-conditioned nylon", dict(deck=True, mount_tie=True, E=E_PAHT_WET))):
        r = torsion(**kw)
        r["case"] = name
        rows.append(r)
    base = rows[0]["k_nm_per_rad"]
    for r in rows:
        r["gain"] = r["k_nm_per_rad"] / base
    return rows


# ============================================================================= arm stresses
TYRE_RATE = 30.0         # N/mm radial rate of a 68 mm belted speed-run tyre (assumed stiff; measure yours)
BUMP_H = K.RIDE          # mm: the tallest square edge the chassis itself clears
CAR_MASS = 2.25          # kg ready to run (printed parts + listed hardware + body)
SCREW_ROOT_D = 2.39      # M3 thread root
SCREW_YIELD = {"12.9 alloy steel": 1100.0, "A2-70 stainless": 450.0}


def section_props(shape, origin, axis, ref):
    """Area and second moments of the cross-section of `shape` normal to `axis` at `origin`.
    Returns A, I_ref (about the in-plane axis `ref`), I_perp, and the extreme fibre distances."""
    F = G.frame(np.asarray(origin, float), np.asarray(ref, float), np.asarray(axis, float))
    cs = G.xf(shape, np.linalg.inv(F)).slice(0.0)
    polys = []
    for comp in cs.decompose():
        rings = [np.asarray(r, float) for r in comp.to_polygons()]
        if not rings:
            continue
        areas = [abs(0.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1])) for r in rings]
        o = int(np.argmax(areas))
        polys.append(Polygon(rings[o], [rings[k] for k in range(len(rings)) if k != o]).buffer(0))
    if not polys:
        return None
    sh = unary_union(polys)
    A = sh.area
    c = sh.centroid
    Ixx = Iyy = 0.0

    def ring_mom(r, sign):
        nonlocal Ixx, Iyy
        x, y = r[:, 0] - c.x, r[:, 1] - c.y
        x1, y1 = np.roll(x, -1), np.roll(y, -1)
        cr = x * y1 - x1 * y
        s = 1.0 if np.sum(cr) > 0 else -1.0
        Ixx += sign * s * np.sum(cr * (y * y + y * y1 + y1 * y1)) / 12.0
        Iyy += sign * s * np.sum(cr * (x * x + x * x1 + x1 * x1)) / 12.0

    for g in getattr(sh, "geoms", [sh]):
        ring_mom(np.asarray(g.exterior.coords)[:-1], 1.0)
        for h in g.interiors:
            ring_mom(np.asarray(h.coords)[:-1], -1.0)
    minx, miny, maxx, maxy = sh.bounds
    return dict(A=A, I_ref=Ixx, I_perp=Iyy, c_perp=max(maxy - c.y, c.y - miny), c_ref=max(maxx - c.x, c.x - minx))


def bump_force():
    """Square-edge bump of height BUMP_H taken at speed: the contact force acts along the tyre radius
    through the wheel centre and is bounded by tyre rate x bump height (the wheel has not moved yet)."""
    R = K.TIRE_OD / 2
    a = math.acos((R - BUMP_H) / R)
    Fz = TYRE_RATE * BUMP_H + CAR_MASS * 9.81 / 4
    return dict(Fz=Fz, Fx=Fz * math.tan(a), angle=math.degrees(a))


def arm_loads(car, corners):
    """Front-left corner under the bump load: joint forces, shock force and arm stresses."""
    cr = corners["FL"]
    bf = bump_force()
    Fz, Fx = bf["Fz"], bf["Fx"]
    A_, B_, C_, D_, W_ = cr.A, cr.B, cr.C, cr.D, cr.W
    eu = (D_ - B_)[1:] / np.linalg.norm((D_ - B_)[1:])               # upper arm line (yz)
    # moments about C in the yz plane: (W-C) x (0,Fz) + (D-C) x (Tu*eu) = 0
    rW, rD = (W_ - C_)[1:], (D_ - C_)[1:]
    Tu = -(rW[0] * Fz) / (rD[0] * eu[1] - rD[1] * eu[0])
    Cyz = -(np.array([0.0, Fz]) + Tu * eu)                           # force on the upright at C; arm sees the opposite
    Cx = Fx * (D_[2] - W_[2]) / (D_[2] - C_[2])
    Dx = Fx - Cx
    Fc = np.array([Cx, -Cyz[0], -Cyz[1]])                            # on the lower arm at C (rearward +, y, z)
    # shock: moment about the hinge axis (x through A)
    es = (cr.shock_up - cr.shock_lo)
    es = es / np.linalg.norm(es)
    rC, rS = C_ - A_, cr.shock_lo - A_
    Mx_C = rC[1] * Fc[2] - rC[2] * Fc[1]
    Fs = -Mx_C / (rS[1] * es[2] - rS[2] * es[1])
    out = dict(bump=bf, upper_axial=float(Tu), lower_C=[float(v) for v in Fc], upper_Dx=float(Dx), shock=float(Fs), stations=[])
    # ---- lower arm stations (arm axis A -> C)
    u = np.array([0.0, rC[1], rC[2]])
    L = float(np.linalg.norm(u))
    u /= L
    w = np.cross([1.0, 0, 0], u)
    la = car.parts["LA_A"].shape
    us = float(np.dot(rS, u))
    Fs_vec = Fs * es
    worst = {}
    for part, shape, P0, Lp, loads in (
            ("LA_A", la, A_, L, [(L, Fc), (us, Fs_vec)]),
            ("UA", car.parts["UA"].shape, B_, float(np.linalg.norm((D_ - B_)[1:])), [(None, None)])):
        if part == "UA":
            uu = np.array([0.0, (D_ - B_)[1], (D_ - B_)[2]])
            uu /= np.linalg.norm(uu)
            ww = np.cross([1.0, 0, 0], uu)
            loads = [(Lp, np.array([Dx, 0, 0]) + Tu * np.array([0.0, eu[0], eu[1]]) * -1.0)]
        else:
            uu, ww = u, w
        for s in np.linspace(5.5, Lp - 5.5, 12):
            sp = section_props(shape, P0 + uu * s, uu, [1.0, 0, 0])
            if sp is None or sp["A"] < 1.0:
                continue
            Mw = Mxp = N = 0.0                       # Mw: vertical bending (about x), Mxp: plan bending (about w)
            for sl, Fv in loads:
                if sl is None or sl <= s:
                    continue
                arm = sl - s
                Mw += arm * float(np.dot(Fv, ww))
                Mxp += arm * float(Fv[0])
                N += float(np.dot(Fv, uu))
            # section frame: local x = car x (ref), local y = w
            sig = abs(Mw) * sp["c_perp"] / sp["I_ref"] + abs(Mxp) * sp["c_ref"] / sp["I_perp"] + abs(N) / sp["A"]
            row = dict(part=part, s=float(s), A=sp["A"], M_vert=Mw, M_plan=Mxp, N=N, sigma=float(sig))
            out["stations"].append(row)
            if part not in worst or sig > worst[part]["sigma"]:
                worst[part] = row
    out["worst"] = worst
    # ---- pins and lugs
    e = K.SHOCK_EYE_W / 2 + K.LUG_GAP                                # eye centre to the lug face
    Zs = math.pi * SCREW_ROOT_D ** 3 / 32
    out["shock_pin_bending"] = Fs * e / Zs
    out["shock_pin_shear"] = Fs / (math.pi * SCREW_ROOT_D ** 2 / 4)
    out["shock_lug_bearing"] = Fs / (K.INSERT_OD * K.INSERT_L)
    Cmag = float(np.linalg.norm(Fc))
    out["outer_pivot_bearing"] = Cmag / (2 * 3.0 * K.LUG_W)
    out["outer_pivot_pin_shear"] = Cmag / (2 * math.pi * SCREW_ROOT_D ** 2 / 4)
    # shock tower: the shock force acts 3 + 7.3 mm in front of the 5 mm plate -> out-of-plane bending at the tab
    tw = car.parts["TOWER"]
    ecc = (K.SHOCK_X - K.TOWER_X[1]) + (K.TOWER_X[1] - K.TOWER_X[0]) / 2
    Zt = 40.0 * (K.TOWER_X[1] - K.TOWER_X[0]) ** 2 / 6 + 6.0 * 16.0 ** 2 / 6     # 40 mm root + the 6 mm gusset
    out["tower_root"] = 2 * Fs * abs(es[2]) * ecc / Zt                # both shocks bottoming together
    out["allow_dry"], out["allow_wet"] = SIGMA_XY, SIGMA_XY_WET
    return out


# ============================================================================= drivetrain
RHO_AIR = 1.20
CDA = 0.0080             # m^2: 190 x 115 mm body, Cd ~0.37 plus wing and open wheels
CRR = 0.030
ETA_DRIVE = 0.85         # spur + two bevel diffs + four CVDs
R_PACK = 0.009           # ohm: 3 cells x 3 mohm (5000 mAh 50C hard case)
R_WIRE = 0.003           # ohm: XT60, 12 AWG leads, solder joints
R_ESC = 0.001            # ohm: 120 A class
V_PACK = 11.1            # V under load (3S nominal); 12.6 V fully charged is also reported
MOTORS = {               # 3650-class sensorless 4-pole (Hobbywing 3652SL 4000 kV listing: 6.0 mohm, 5.2 A no-load)
    3900: dict(R=0.0062, I0=5.0),
    4300: dict(R=0.0055, I0=5.6),
}
MOTOR_HEAT_CAP = 95.0    # J/K: 200 g can, copper + steel + aluminium
MOTOR_T_MAX = 85.0       # degC can temperature kept below (magnets / bearings)
AMBIENT = 25.0
ESC_CONT_A = 120.0
MU_TYRE = 0.9


def _drag(v):
    return 0.5 * RHO_AIR * CDA * v * v + CRR * CAR_MASS * 9.81


def steady(kv, pinion, volts=V_PACK):
    m = MOTORS[kv]
    fdr = K.SPUR_T / pinion * K.DIFF_RATIO
    r = K.TIRE_OD / 2000.0
    kt = 60.0 / (2 * math.pi * kv)
    rt = m["R"] + R_PACK + R_WIRE + R_ESC

    def resid(v):
        w_m = v / r * fdr                                   # rad/s
        i = _drag(v) * r / (fdr * ETA_DRIVE) / kt + m["I0"]
        return volts - i * rt - w_m * 60 / (2 * math.pi) / kv, i

    lo, hi = 0.0, 80.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if resid(mid)[0] > 0:
            lo = mid
        else:
            hi = mid
    v = 0.5 * (lo + hi)
    i = resid(v)[1]
    wheel_rpm = v / r * 60 / (2 * math.pi)
    p_cu = i * i * m["R"]
    p_fe = m["I0"] * (volts - i * rt)
    p_esc = i * i * R_ESC + 0.01 * volts * i
    return dict(kv=kv, pinion=pinion, fdr=fdr, volts=volts, mph=v * 2.23694, ms=v, wheel_rpm=wheel_rpm, motor_rpm=wheel_rpm * fdr,
                amps=i, watts_in=volts * i, motor_loss=p_cu + p_fe, esc_loss=p_esc, drag_n=_drag(v),
                motor_K_per_s=(p_cu + p_fe) / MOTOR_HEAT_CAP)


def launch(kv, pinion, volts=V_PACK, dt=0.002, t_end=30.0):
    """Full-throttle run from rest: ESC current limit, tyre traction limit (AWD), back-EMF."""
    m = MOTORS[kv]
    fdr = K.SPUR_T / pinion * K.DIFF_RATIO
    r = K.TIRE_OD / 2000.0
    kt = 60.0 / (2 * math.pi * kv)
    rt = m["R"] + R_PACK + R_WIRE + R_ESC
    j_eq = CAR_MASS + 4 * 0.5 * 0.045 + 3.0e-6 * fdr ** 2 / r ** 2 * 1.0     # wheels + rotor inertia reflected
    v = t = heat = dist = 0.0
    peak_i = peak_shaft = 0.0
    t50 = t_top = None
    v_top = steady(kv, pinion, volts)["ms"]
    while t < t_end:
        w_m = v / r * fdr
        emf = w_m * 60 / (2 * math.pi) / kv
        i = min((volts - emf) / rt, ESC_CONT_A)
        tq = max(i - m["I0"], 0.0) * kt
        f = tq * fdr * ETA_DRIVE / r
        f_lim = MU_TYRE * CAR_MASS * 9.81
        if f > f_lim:                                       # wheelspin limited: the ESC only delivers what the tyres take
            f = f_lim
            tq = f * r / (fdr * ETA_DRIVE)
            i = tq / kt + m["I0"]
        a = (f - _drag(v)) / j_eq
        v += a * dt
        dist += v * dt
        heat += (i * i * m["R"] + m["I0"] * emf) * dt
        peak_i = max(peak_i, i)
        peak_shaft = max(peak_shaft, tq * K.SPUR_T / pinion)
        t += dt
        if t50 is None and v * 2.23694 >= 50.0:
            t50 = t
        if t_top is None and v >= 0.98 * v_top:
            t_top = t
            d_top, h_top = dist, heat
            break
    else:
        d_top, h_top = dist, heat
    return dict(t_50mph=t50, t_98pct=t_top, dist_98pct=d_top, heat_J=h_top, dT_motor=h_top / MOTOR_HEAT_CAP, peak_amps=peak_i,
                peak_spur_torque=peak_shaft, peak_tooth_force=peak_shaft / (K.SPUR_T * K.GEAR_MOD / 2000.0),
                centre_shaft_torque=peak_shaft / 2)


def drivetrain():
    rows = []
    for kv in MOTORS:
        for n in range(20, K.PINION_T[1] + 1, 2):
            s = steady(kv, n)
            s["full_pack_mph"] = steady(kv, n, 12.6)["mph"]
            s["in_band"] = 50.0 <= s["mph"] <= 56.0
            rows.append(s)
    pick = [r for r in rows if r["in_band"]]
    best = min(pick, key=lambda r: abs(r["mph"] - 54.0)) if pick else max(rows, key=lambda r: r["mph"])
    la = launch(best["kv"], best["pinion"])
    hold = max((MOTOR_T_MAX - AMBIENT - la["dT_motor"]) / best["motor_K_per_s"], 0.0)
    return dict(rows=rows, pick=best, launch=la, hold_seconds=hold,
                esc_margin=ESC_CONT_A / max(la["peak_amps"], best["amps"]),
                assumptions=dict(CdA=CDA, Crr=CRR, eta=ETA_DRIVE, mass=CAR_MASS, R_pack=R_PACK, R_wire=R_WIRE, R_esc=R_ESC,
                                 V=V_PACK, motors=MOTORS, heat_cap=MOTOR_HEAT_CAP, T_max=MOTOR_T_MAX, mu=MU_TYRE))


def cvd_angles(corners, poses):
    """Largest joint angle at each end of every CVD over the given poses (deg)."""
    from .assemble import body_transforms
    out = {}
    for ps in poses:
        B, _ = body_transforms(corners, ps)
        for c in kin.CORNERS:
            cr = corners[c]
            o = G.P(B["KN_" + c], cr.cvd_out)
            sh = o - cr.cvd_in
            sh = sh / np.linalg.norm(sh)
            ax = G.V(B["KN_" + c], cr.spin)
            ax = ax / np.linalg.norm(ax)
            side = np.array([0.0, 1.0 if cr.left else -1.0, 0.0])
            outer = math.degrees(math.acos(min(1.0, abs(float(np.dot(sh, ax))))))
            inner = math.degrees(math.acos(min(1.0, abs(float(np.dot(sh, side))))))
            r = out.setdefault(c, dict(outer=0.0, inner=0.0, pose_outer="", pose_inner=""))
            if outer > r["outer"]:
                r["outer"], r["pose_outer"] = outer, ps.name
            if inner > r["inner"]:
                r["inner"], r["pose_inner"] = inner, ps.name
    return out
