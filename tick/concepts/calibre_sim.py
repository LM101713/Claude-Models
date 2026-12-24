"""Feasibility check of concept B: does one press of the key advance the shared wheel exactly one tick,
in each slider position, and what force does the thumb feel?

Quasi-static, frictionless, 2D energy minimisation. Unknowns: pawl finger deflection w and wheel angle phi
(the key itself is a rigid lever on a hinge). Elastic parts: tick leaf (beam FE with a moving fulcrum),
pawl finger, key return leaf.
This is a concept check, not validation: no friction, no print error, no dynamics."""
import json
import math
import sys
from multiprocessing import Pool

import numpy as np
import shapely
from scipy.optimize import minimize
from shapely.geometry import Point

from params import B, E_PLA, life_cycles, life_strain, ratchet_poly, wheel_poly

W = wheel_poly()
from shapely.prepared import prep
WP, WB = prep(W), W.boundary


def sd(x, y):
    """signed distance to the wheel at phase 0 (negative inside)"""
    pt = Point(x, y)
    d = WB.distance(pt)
    return -d if WP.contains(pt) else d


PITCH = 2 * math.pi / B.N
Q = ratchet_poly()
_R = np.linspace(B.RR_ROOT - 1.5, B.RR_TIP + 4.0, 285)
_A = np.linspace(-PITCH / 2, PITCH / 2, 181)
_g = np.meshgrid(_R, _A, indexing="ij")
_X, _Y = _g[0] * np.cos(_g[1]), _g[0] * np.sin(_g[1])
SDF = shapely.distance(shapely.points(_X, _Y), Q.boundary)
SDF = np.where(shapely.contains_xy(Q, _X, _Y), -SDF, SDF)       # signed distance to the ratchet, one pitch


def sdf(x, y, phase):
    """bilinear signed distance to the ratchet turned by phase"""
    r = np.hypot(x, y)
    a = (np.arctan2(y, x) - phase + PITCH / 2) % PITCH
    i = np.clip((r - _R[0]) / (_R[1] - _R[0]), 0, len(_R) - 1.001)
    j = np.clip(a / (_A[1] - _A[0]), 0, len(_A) - 1.001)
    i0, j0 = i.astype(int), j.astype(int)
    fi, fj = i - i0, j - j0
    return ((1 - fi) * (1 - fj) * SDF[i0, j0] + fi * (1 - fj) * SDF[i0 + 1, j0]
            + (1 - fi) * fj * SDF[i0, j0 + 1] + fi * fj * SDF[i0 + 1, j0 + 1])


# ---------------------------------------------------------------- tick leaf
def nose_height():
    """centre distance R_c(phi) at which the nose circle just touches the wheel, over one pitch"""
    n = 181
    ph = np.linspace(-math.pi / B.N, math.pi / B.N, n)
    out = []
    for a in ph:
        lo, hi = B.RT - 2, B.RT + B.NOSE_R + 1
        for _ in range(40):
            m = (lo + hi) / 2
            if sd(m * math.cos(a), m * math.sin(a)) < B.NOSE_R:
                lo = m
            else:
                hi = m
        out.append(hi)
    return ph, np.array(out)


PH, RC = nose_height()
LIFT = RC - RC.min()                       # nose deflection from the seated position


def lift(phi):
    p = 2 * math.pi / B.N
    a = (phi + p / 2) % p - p / 2
    return np.interp(a, PH, LIFT)


def leaf_t(x):
    xs, ts = zip(*B.LEAF_PROFILE)
    return np.interp(x, xs, ts)


def beam(a, y_foot, P, n=70):
    """cantilever of varying thickness, roller at distance a held at y_foot, load P down at the tip"""
    L = B.LEAF_L
    x = np.unique(np.append(np.linspace(0, L, n + 1), a))
    N_ = len(x)
    K, f = np.zeros((2 * N_, 2 * N_)), np.zeros(2 * N_)
    EIs = []
    for i in range(N_ - 1):
        l = x[i + 1] - x[i]
        EI = E_PLA * B.LEAF_H * leaf_t((x[i] + x[i + 1]) / 2) ** 3 / 12
        EIs.append(EI)
        k = EI / l ** 3 * np.array([[12, 6 * l, -12, 6 * l], [6 * l, 4 * l * l, -6 * l, 2 * l * l],
                                    [-12, -6 * l, 12, -6 * l], [6 * l, 2 * l * l, -6 * l, 4 * l * l]])
        K[2 * i:2 * i + 4, 2 * i:2 * i + 4] += k
    f[2 * N_ - 2] = -P
    j = 2 * int(np.argmin(abs(x - a)))
    pres = {0: 0.0, 1: 0.0, j: y_foot}
    fr = [i for i in range(2 * N_) if i not in pres]
    u = np.zeros(2 * N_)
    for i, v in pres.items():
        u[i] = v
    u[fr] = np.linalg.solve(K[np.ix_(fr, fr)], f[fr] - K[np.ix_(fr, list(pres))] @ np.array(list(pres.values())))
    eps = 0
    for i, EI in enumerate(EIs):
        l = x[i + 1] - x[i]
        w0, t0, w1, t1 = u[2 * i:2 * i + 4]
        for m in ((-6 * w0 - 4 * l * t0 + 6 * w1 - 2 * l * t1) / l ** 2, (6 * w0 + 2 * l * t0 - 6 * w1 + 4 * l * t1) / l ** 2):
            eps = max(eps, abs(m) * leaf_t(x[i]) / 2)
    return u[2 * N_ - 2], eps, x, u[::2]


def leaf(mode):
    """tip stiffness, foot lift and peak strain with the fulcrum at a"""
    if mode == "FREE":
        return dict(k=0.0, pre=0.0, foot_lift=0.0, eps=0.0, eps_parked=0.0)
    a = B.FOOT[mode]
    seat = B.RT + B.NOSE_R - RC.min()      # engagement depth of the seated nose below the tips
    rise = B.NOSE_CLEAR + seat + B.PRELOAD[mode]
    ya = rise / beam(a, 1.0, 0.0)[0]
    k = -1 / beam(a, 0.0, 1.0)[0]
    P0, P = k * B.PRELOAD[mode], k * (B.PRELOAD[mode] + LIFT.max())
    return dict(k=k, pre=B.PRELOAD[mode], foot_lift=ya, eps=beam(a, ya, P)[1], eps_parked=beam(a, ya, P0)[1],
                P=P, rise=rise)


# ---------------------------------------------------------------- key + pawl
KC = 150.0                                  # contact penalty per outline point, N/mm


def pawl_circles():
    """pawl outline as a chain of small circles, relative to its lower inner corner"""
    r = B.PAWL_R
    al = math.radians(B.PAWL_BACK)
    pts = [(r + x, r) for x in np.arange(0, 2.0, 0.05)]                       # flat underside
    pts += [(r + d * math.tan(al), r + d) for d in np.arange(0.05, 2.6, 0.05)]   # sloped back
    return np.array(pts)


PC = pawl_circles()


def press(mode, n=221):
    """press the pad through STROKE and let it return; unknowns: pawl finger deflection w, wheel angle phi"""
    lf = leaf(mode)
    kd, pre = lf["k"], lf["pre"]
    k_f = 3 * E_PLA * B.FINGER_H * B.FINGER_T ** 3 / 12 / B.FINGER_L ** 3
    k_j = E_PLA * B.J_H * B.J_T ** 3 / 12 / B.J_L                 # N mm / rad, leaf in near-pure bending
    arm = B.HINGE[0] - B.PAD_X
    rx, ry = B.PAWL[0] - B.HINGE[0] + PC[:, 0], B.PAWL[1] - B.HINGE[1] + PC[:, 1]

    def energy(q, s, full=False):
        w, phi = q[0], q[1] / 10
        th = s / arm
        c, si = math.cos(th), math.sin(th)
        tx, ty = B.HINGE[0] + rx * c - ry * si + w, B.HINGE[1] + rx * si + ry * c
        g = sdf(tx, ty, phi) - B.PAWL_R
        pen = np.minimum(g, 0)
        E = 0.5 * k_f * w * w + 0.5 * k_j * th * th + 0.5 * kd * ((pre + lift(phi)) ** 2 - pre ** 2) \
            + 0.5 * KC * float((pen ** 2).sum())
        return (E, (tx[0], ty[0]), float(g.min())) if full else E

    q = np.zeros(2)
    S = np.concatenate([np.linspace(0, B.STROKE, n), np.linspace(B.STROKE, 0, n)[1:]])
    rows = []
    for s in S:
        r = minimize(energy, q, args=(s,), method="Nelder-Mead",
                     options=dict(xatol=1e-5, fatol=1e-9, maxiter=400,
                                  initial_simplex=[q, q + [.02, 0], q + [0, -.02]]))
        q = r.x
        E, tip, g = energy(q, s, True)
        h = 1e-4
        F = (energy(q, s + h) - energy(q, s - h)) / (2 * h)
        rows.append((s, F, math.degrees(q[1] / 10), tip[0], tip[1], q[0], g))
    r = np.array(rows)
    lf["eps_finger"] = 1.5 * B.FINGER_T * abs(r[:, 5]).max() / B.FINGER_L ** 2
    lf["eps_j"] = B.J_T / 2 * (B.STROKE / arm) / B.J_L
    lf["k_f"] = k_f
    return r, lf


def spin(mode):
    """tangential thumb force at the rim against wheel angle"""
    lf = leaf(mode)
    a = np.linspace(-math.pi / B.N, math.pi / B.N, 361)
    v = np.array([lift(x) for x in a])
    F = lf["k"] * (lf["pre"] + v) * np.gradient(v, a) / B.RT
    return np.degrees(a), F


if __name__ == "__main__":
    out = {"allowable_strain_%": {f"{n:.0e}": round(100 * life_strain(n), 3) for n in (1e3, 1e4, 1e5, 1e6)}}
    out["tick_lift_mm"] = round(float(LIFT.max()), 3)
    modes = ("FREE", "SOFT", "HARD")
    with Pool(3) as pool:
        runs = pool.map(press, modes)
    for mode, (r, lf) in zip(modes, runs):
        np.save(f"press_{mode}.npy", r) if "--save" in sys.argv else None
        _, Fs = spin(mode)
        nd = len(r) // 2
        out[mode] = dict(
            wheel_advance_ticks=round(-r[-1, 2] / (360 / B.N), 3),
            advance_at_full_press=round(-r[nd, 2] / (360 / B.N), 3),
            peak_press_N=round(float(r[: nd + 1, 1].max()), 2),
            min_return_N=round(float(r[nd:, 1].min()), 2),
            spin_peak_N=round(float(Fs.max()), 2),
            leaf_strain_pct=round(100 * lf["eps"], 3), leaf_parked_pct=round(100 * lf["eps_parked"], 3), leaf_k=round(lf["k"], 2),
            foot_lift=round(lf["foot_lift"], 2),
            finger_strain_pct=round(100 * lf["eps_finger"], 3), key_spring_strain_pct=round(100 * lf["eps_j"], 3),
            worst_overlap=round(float(-r[:, 6].min()), 3))
    print(json.dumps(out, indent=1))
