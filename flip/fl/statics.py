"""
Hand calculations for the finished parts: opening effort, sliding, tipping, joint forces.

Masses come from the slicer (models/FL05_slicing.json), centres of gravity from the exported
STL files. Friction values are assumptions, stated in the output. None of this was measured
on a printed part.

    python -m fl.statics        prints the tables
"""

import json
import math
import os

import numpy as np

from .params import D, P, wing_offset

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MU_PIN = 0.35  # printed PLA on PLA, rough middle value
G = 9.81e-3  # N per gram


def _centroid(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    return ((a + b + c) / 4 * vol[:, None]).sum(0) / vol.sum()


def masses():
    from . import validate as V

    with open(os.path.join(ROOT, "models", "FL05_parts.json")) as fh:
        meta = json.load(fh)
    with open(os.path.join(ROOT, "models", "FL05_slicing.json")) as fh:
        sl = json.load(fh)["parts"]
    out = {}
    for k, i in meta.items():
        v, f = V.load_stl(os.path.join(ROOT, "models", "stl", i["file"]))
        m = np.linalg.inv(np.array(i["bed"]))
        c = m @ np.append(_centroid(np.asarray(v, float), np.asarray(f)), 1)
        out[k] = (sl[i["file"][:-4]]["grams"], c[:3])
    return out


def half(m, load=0.0):
    """Mass (g) and centre (x, z) of one closed half carrying `load` grams in its tray."""
    parts = [m["Shell"], m["Lid"], m["Tray_Grid"], (load, np.array([33.0, 0, 42.0]))]
    w = sum(p[0] for p in parts)
    c = sum(p[0] * p[1] for p in parts) / w
    return w, c[0], c[2]


def joint_forces(th, w, cx, cz, grip_z=56.0):
    """Force along the inner and outer arm pair and the sideways pull at the finger notch that
    holds a half still at arm angle `th`. Units follow `w`. Tension positive. No friction."""
    t = math.radians(th)
    u = np.array([math.cos(t), math.sin(t)])  # base pin -> shell pin
    (x1, z1), (x2, z2) = D.WING_PINS
    # arms push the shell along u with n1, n2; hand pulls with h along +x at (0, grip_z)
    A = np.array([[u[0], u[0], 1.0], [u[1], u[1], 0.0],
                  [(x1 - cx) * u[1] - (z1 - cz) * u[0], (x2 - cx) * u[1] - (z2 - cz) * u[0], -(grip_z - cz)]])
    n1, n2, h = np.linalg.solve(A, [0.0, w, 0.0])
    return -n1, -n2, h


def run():
    m = masses()
    base = m["Base"][0] + 8 * m["Arm"][0]
    r = dict(base_g=round(base, 1), rows=[], cases=[])
    w0, cx, cz = half(m)
    r["half_g"] = round(w0, 1)
    for th in (135, 120, 105, 90, 75, 60, 45):
        t1, t2, h = joint_forces(th, 1.0, cx, cz)
        fr = MU_PIN * P.PIN_R * 2 / D.L * (abs(t1) + abs(t2)) / math.sin(math.radians(th))
        r["rows"].append(dict(th=th, inner=round(t1, 2), outer=round(t2, 2), pull=round(h, 2), friction=round(fr, 2)))
    for name, lw, lb in (("empty", 0, 0), ("100 g in each tray, 150 g in the base", 100, 150),
                         ("300 g in each tray, base empty", 300, 0)):
        w, x, z = half(m, lw)
        b = base + lb
        total = 2 * w + b
        # start of the stroke, one hand, other half shut. Friction coefficient needed so the box stays put.
        # `fr` is the extra pull that joint friction asks for at the start, in units of w
        fr = r["rows"][0]["friction"]
        level = w * (1 + fr) / total  # pull sideways: w (cot 45) plus friction
        d = w * (1 + fr) / 2  # pull up and out at 45 deg, along the path: this much sideways and this much up
        diag = d / (total - d)
        # tipping about the base's edge just before landing (th = 50), hand off, other half already open
        dx, _ = wing_offset(50)
        over = w * (x + dx - D.X_BASE)
        hold = b * D.X_BASE
        r["cases"].append(dict(name=name, half=round(w), total=round(total), pull_N=round(w * G * (1 + fr), 1), mu_level=round(level, 2),
                               mu_diag=round(diag, 2), tip=round(hold / over, 2), tip_shut=round((hold + w * (D.X_BASE + x)) / over, 2)))
    # heaviest case, force on one arm (each pair is a front and a back arm)
    w = half(m, 300)[0] * G
    _, x, z = half(m, 300)
    t = max(max(abs(q) for q in joint_forces(th, w, x, z)[:2]) for th in range(45, 136)) / 2
    off = P.WEB / 2 + P.C_AX * 2 + P.ARM_T + P.SEAT_D / 2  # sideways offset between the two pin loads
    r["arm_N"] = round(t, 1)
    r["bearing_MPa"] = round(t / (2 * P.PIN_R * (P.SEAT_D - P.C_AX)), 2)
    r["bend_MPa"] = round(t * off / (2 * P.FLAT * P.ARM_T ** 2 / 6), 1)
    # near the top friction is larger than the pull of the weight
    r["stall_deg"] = round(next(a for a in np.arange(0, 45, 0.1) if abs(math.tan(math.radians(a))) > MU_PIN * P.PIN_R * 2 / D.L
                                * sum(abs(q) for q in joint_forces(90, 1.0, cx, cz)[:2])), 1)
    return r


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
