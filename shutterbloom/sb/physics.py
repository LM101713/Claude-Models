"""Mass, balance, stability and an estimated spin-down, from the exported meshes."""

import math

import numpy as np

from .params import RHO, R

G0 = 9.81


def mass_props(tris):
    """Volume (mm3), centroid (mm) and inertia tensor about the origin (mm5) of closed meshes."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    d = np.einsum("ij,ij->i", a, np.cross(b, c))
    vol = d.sum() / 6
    cen = ((a + b + c) * d[:, None]).sum(0) / 24 / vol
    s = a + b + c
    # integral of x_i x_j over each origin tetrahedron
    P = sum(np.einsum("i,ij,ik->jk", d, p, p) for p in (a, b, c, s)) / 120
    return vol, cen, np.trace(P) * np.eye(3) - P


def top_report(tris, reel_z):
    """tris: assembled top, tip at the origin. Solid PLA (100 % infill)."""
    vol, cen, J = mass_props(tris)
    m = vol * RHO * 1e-3                       # kg
    J = J * RHO * 1e-3 * 1e-6                  # kg m2, about the tip
    I3 = J[2, 2]
    I1 = 0.5 * (J[0, 0] + J[1, 1])
    lc = cen[2] * 1e-3
    w_crit = 2 * math.sqrt(I1 * m * G0 * lc) / I3
    # tilt of the principal axis (dynamic imbalance)
    tilt = math.degrees(math.hypot(J[0, 2], J[1, 2]) / abs(I3 - I1))
    return dict(mass_g=m * 1e3, com=[float(x) for x in cen], com_offset=float(math.hypot(cen[0], cen[1])),
                I3=float(I3), I1=float(I1), rpm_crit=w_crit * 60 / (2 * math.pi), axis_tilt_deg=tilt,
                wobble_deg_tip=math.degrees(math.atan2(math.hypot(cen[0], cen[1]), cen[2])),
                tip_over_deg=math.degrees(math.atan2(reel_z, R)))


def torque(w, m_kg, mu=0.20, contact=0.35e-3, rough=1.8):
    """Estimated drag torque (N m): dry friction on the tip's contact patch + laminar air drag on
    a free disc (von Karman, both faces) times a guessed roughness factor for the relief."""
    rho, nu, r = 1.2, 1.5e-5, R * 1e-3
    tip = 2 / 3 * mu * m_kg * G0 * contact
    re = max(w * r * r / nu, 1.0)
    air = rough * 0.5 * rho * w * w * r**5 * 3.87 / math.sqrt(re)
    return tip + air


def spin_down(rep, rpm0, rpm1, dt=0.01):
    """[(t, rpm)] from rpm0 until rpm1, using `torque`."""
    w, out, t = rpm0 * 2 * math.pi / 60, [], 0.0
    while w * 60 / (2 * math.pi) > rpm1:
        out.append((t, w * 60 / (2 * math.pi)))
        w -= torque(w, rep["mass_g"] * 1e-3) / rep["I3"] * dt
        t += dt
    return out
