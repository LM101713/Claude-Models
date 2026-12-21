"""
Where every part is for a given state of the mechanism. Plain numpy, no Blender: the Blender
rig, the validation and the renders all use these same transforms.

State: th_R, th_L  arm angle of each half (135 = closed, 45 = open)
       lid_R, lid_L  lid angle (0 = shut)
"""

import math

import numpy as np

from .params import D, P, wing_offset


def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def Ry(deg):
    a = math.radians(deg)
    m = np.eye(4)
    m[0, 0] = m[2, 2] = math.cos(a)
    m[0, 2], m[2, 0] = math.sin(a), -math.sin(a)
    return m


RX180 = np.diag([1.0, -1.0, -1.0, 1.0])
RZ180 = np.diag([-1.0, -1.0, 1.0, 1.0])


def arm_matrix(pin, side, theta):
    """Right-half arm. side +1 = back, -1 = front (the same part, rolled over)."""
    xb, zb = pin
    m = T(xb, 0, zb) @ Ry(-theta)
    return m if side > 0 else m @ RX180


def lid_matrix(phi):
    """Lid opened by phi degrees about its hinge (right half, relative to the shell)."""
    return T(P.HX, 0, P.HZ) @ Ry(phi) @ T(-P.HX, 0, -P.HZ)


def half(theta, phi, tag, tray="Tray_Grid", wing=None):
    """{instance name: (part, matrix)} of one half, in right-half coordinates."""
    if wing is None:
        dx, dz = wing_offset(theta)
        wing = T(dx, 0, dz)
    out = {f"Shell_{tag}": ("Shell", wing), f"Tray_{tag}": (tray, wing @ T(0, 0, -P.TRAY_REST)),
           f"Lid_{tag}": ("Lid", wing @ lid_matrix(phi))}
    for i, pin in enumerate(D.BASE_PINS):
        for side, sn in ((1, "B"), (-1, "F")):
            out[f"Arm_{tag}_{'Inner' if i == 0 else 'Outer'}_{sn}"] = ("Arm", arm_matrix(pin, side, theta))
    return out


def assembly(th_R=135.0, th_L=135.0, lid_R=0.0, lid_L=0.0):
    out = {"Base": ("Base", np.eye(4))}
    out.update(half(th_R, lid_R, "R", "Tray_Grid"))
    for k, (p, m) in half(th_L, lid_L, "L", "Tray_Lanes").items():
        out[k] = (p, RZ180 @ m)
    return out


def tilted_half(theta, sign, c, tag="R", phi=0.0):
    """A half pushed as far as the joint play allows: the arms' effective lengths change by
    +-2c in opposite directions. sign +1: outer edge down (its own weight), -1: outer edge up.
    Returns (instances, tilt in degrees). Arms are drawn on the line between displaced pins."""
    (x1, z1), (x2, z2) = D.BASE_PINS
    (u1, w1), (u2, w2) = D.WING_PINS
    s = np.array([u2 - u1, w2 - w1])
    L1, L2 = D.L + sign * 2 * c, D.L - sign * 2 * c
    t = math.radians(theta)
    W1 = np.array([x1, z1]) + L1 * np.array([math.cos(t), math.sin(t)])
    B2 = np.array([x2, z2])
    # solve |W1 + R(psi) s - B2| = L2 near psi = 0
    lo, hi = math.radians(-14), math.radians(14)
    best = None
    prev = None
    for i in range(561):
        psi = lo + (hi - lo) * i / 560
        r = np.array([math.cos(psi) * s[0] - math.sin(psi) * s[1], math.sin(psi) * s[0] + math.cos(psi) * s[1]])
        f = np.linalg.norm(W1 + r - B2) - L2
        if prev is not None and prev[1] * f <= 0:
            q = prev[0] + (psi - prev[0]) * abs(prev[1]) / (abs(prev[1]) + abs(f) + 1e-15)
            if best is None or abs(q) < abs(best):
                best = q
        prev = (psi, f)
    psi = best
    c_, s_ = math.cos(psi), math.sin(psi)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c_, -s_, s_, c_
    m[0, 3] = W1[0] - (c_ * u1 - s_ * w1)
    m[2, 3] = W1[1] - (s_ * u1 + c_ * w1)
    out = half(theta, phi, tag, wing=m)
    W2 = (m @ np.array([u2, 0, w2, 1.0]))[[0, 2]]
    for i, (B, W) in enumerate(((np.array([x1, z1]), W1), (B2, W2))):
        d = W - B
        a = math.degrees(math.atan2(d[1], d[0]))
        mid = (B + W) / 2 - D.L / 2 * d / np.linalg.norm(d)  # play shared between both ends
        for side, sn in ((1, "B"), (-1, "F")):
            out[f"Arm_{tag}_{'Inner' if i == 0 else 'Outer'}_{sn}"] = ("Arm", arm_matrix(tuple(mid), side, a))
    return out, math.degrees(psi)
