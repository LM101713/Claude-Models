"""Rigid-body drop test of the purge path. python -m sidestep.purge_sim [runs] [pieces]

Random lumps (clusters of capsules, 10 to 28 mm across) are released one by one in the printer's chute and must reach the bin.
What it does not model: soft, hot or sticky filament, long strings, static. It finds shape problems, not material ones."""
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .easy import E
from .panel import V
from .params import P

K = 0.1          # 1 unit = 1 cm


def walls():
    """(x0, x1, y0, y1, z0, z1) boxes in mm, plus tilted plates as (centre, half sizes, axis, degrees)."""
    w, l, r = E.wall, P.can_l(), P.can_r()
    cw = V["outlet_w"] / 2 - V["outlet_rim"]
    ob, ib = V["outlet_h"] / 2 - V["outlet_rim"], P.hood_z - E.hw
    T = 6
    b = [(-cw - T, -cw, -70, 70, -60, 0), (cw, cw + T, -70, 70, -60, 0), (-cw, cw, ob, ob + T, -60, 0), (-cw, cw, -70, 70, -66, -60),     # chute
         (-60, 60, -140, 90, ib, ib + T),                                                         # hood front
         (P.hood_l - T, P.hood_l + E.hw, -80, 90, 0, ib), (-60, 60, 72, 90, 0, ib),                # hood left, top
         (P.hood_r - E.hw, P.hood_r, E.exit_top, 90, 0, ib), (P.hood_r - E.hw, P.hood_r, -125, E.exit_top, E.exit_z - .1, ib),
         (-E.px, -E.px + E.plug_t, E.foot, E.top, 0, ib), (E.px - E.plug_t, E.px, E.foot, E.top, 0, ib),       # plug legs
         (-E.px, -E.px + E.plug_t, -24, E.top, -E.plug_in, 0), (E.px - E.plug_t, E.px, -24, E.top, -E.plug_in, 0),
         (-80, 160, -330, -ob, -T, 0), (cw, 160, -ob, 70, -T, 0), (-80, -cw, -ob, 70, -T, 0),       # panel face
         (l - 1, l + w, E.desk, E.notch_b, E.z0, E.z1), (l, l + w, E.notch_b, E.rim0, E.notch_z, E.z1), # bin left, with the notch
         (r - w, r + T, E.desk, E.rim0 - 31, E.z0, E.z1), (l, r, E.desk, E.rim0 - 16, E.z1 - w, E.z1 + T),
         (l + E.back_x, r, E.desk, E.rim0 - 16, 0, E.z0 + w), (l, r, E.desk, E.notch_b, 0, E.z0 + w), (l, r, E.desk - T, E.desk + E.floor, E.z0, E.z1)]
    a, c = P.hood_l, P.hood_r + E.lip                                                              # 45 deg slide and its lip
    L = (c - a) * math.sqrt(2)
    mx, t = (a + c) / 2, 4.0
    n = t / 2 / math.sqrt(2)
    slide = ((mx - n, P.ramp0 - mx - n, 17.5), (L / 2, t / 2, 17.5), "z", -45)
    s = math.hypot(1, 1.28)                                                                        # chute floor
    floor = ((0, -ob + 30 * 1.28 / 1 - 3 * 1 / s, -30 - 3 * 1.28 / s), (cw, 3, 30 * s), "x", math.degrees(math.atan(1.28)))
    return b, [slide, floor]


def lump(rnd, i, mu):
    size = rnd.uniform(10, 28)
    g = []
    for _ in range(rnd.integers(3, 7)):
        d = rnd.normal(size=3); d /= np.linalg.norm(d)
        c = rnd.uniform(-.18, .18, 3) * size
        h, rad = size * rnd.uniform(.18, .32), size * rnd.uniform(.12, .2)
        p, q = (c - d * h) * K, (c + d * h) * K
        g.append(f'<geom type="capsule" fromto="{" ".join(f"{v:.3f}" for v in (*p, *q))}" size="{rad * K:.3f}" density=".001" friction="{mu} .005 .001" condim="4"/>')
    return f'<body name="w{i}" pos="{100 + i * 6} 0 0"><freejoint/>{"".join(g)}</body>'


def run(a):
    import mujoco
    seed, mu, n = a
    rnd = np.random.default_rng(seed)
    b, tl = walls()
    f = lambda v: " ".join(f"{x:.4f}" for x in v)
    s = "".join(f'<geom type="box" pos="{f(((x0 + x1) / 2 * K, (y0 + y1) / 2 * K, (z0 + z1) / 2 * K))}" size="{f(((x1 - x0) / 2 * K, (y1 - y0) / 2 * K, (z1 - z0) / 2 * K))}" friction="{mu} .005 .001"/>' for x0, x1, y0, y1, z0, z1 in b)
    s += "".join(f'<geom type="box" pos="{f(np.array(c) * K)}" size="{f(np.array(h) * K)}" euler="{f((d, 0, 0) if ax == "x" else (0, 0, d))}" friction="{mu} .005 .001"/>' for c, h, ax, d in tl)
    s += '<geom type="plane" pos="0 -60 0" size="200 200 1" euler="-90 0 0"/>'
    m = mujoco.MjModel.from_xml_string(f'<mujoco><compiler angle="degree"/><default><geom solref=".0015 1" solimp=".95 .99 .01"/></default><option timestep=".0005" gravity="0 -981 0" integrator="implicitfast"/><size memory="60M"/><worldbody>{s}{"".join(lump(rnd, i, mu) for i in range(n))}</worldbody></mujoco>')
    d = mujoco.MjData(m)
    where, park = {}, d.qpos.copy()
    for i in range(n):
        q = i * 7
        d.qpos[q:q + 3] = np.array((rnd.uniform(-6, 6), rnd.uniform(18, 34), rnd.uniform(-22, -12))) * K
        r = rnd.normal(size=4); d.qpos[q + 3:q + 7] = r / np.linalg.norm(r)
        d.qvel[i * 6:i * 6 + 6] = 0
        for k in range(1800):                                          # 0.9 s per piece
            d.qpos[(i + 1) * 7:] = park[(i + 1) * 7:]; d.qvel[(i + 1) * 6:] = 0      # waiting pieces stay parked
            mujoco.mj_step(m, d)
            if k % 20 == 0:
                for j in range(i + 1):
                    x, y, z = d.qpos[j * 7:j * 7 + 3] / K
                    out = not (P.can_l() - 2 < x < P.can_r() + 2 and -4 < z < E.z1 + 4) and y < -140 or z > E.z1 + 6 or x > P.can_r() + 8
                    if out and j not in where: where[j] = (round(x), round(y), round(z))
    for _ in range(3000):
        mujoco.mj_step(m, d)
    p = d.qpos.reshape(n, 7)[:, :3] / K
    inb = (p[:, 0] > P.can_l()) & (p[:, 0] < P.can_r()) & (p[:, 1] > E.desk - 1) & (p[:, 2] > 0) & (p[:, 2] < E.z1)
    esc = p[:, 1] < E.desk - 5
    hung = [tuple(np.round(v)) for v in p[~inb & ~esc]]
    return mu, seed, int(inb.sum()), int((~inb & esc).sum()), hung + list(where.values()), float(p[inb, 1].max()) if inb.any() else 0


if __name__ == "__main__":
    runs, n = int(sys.argv[1]) if len(sys.argv) > 1 else 3, int(sys.argv[2]) if len(sys.argv) > 2 else 25
    jobs = [(s, mu, n) for mu in (0.2, 0.4, 0.6, 0.8) for s in range(runs)]
    tot = {}
    with ProcessPoolExecutor(4) as ex:
        for mu, seed, a, e, hung, top in ex.map(run, jobs):
            t = tot.setdefault(mu, [0, 0, 0, []]); t[0] += a; t[1] += e; t[2] += n - a - e; t[3] += hung[:3]
    for mu, (a, e, h, w) in tot.items():
        print(f"friction {mu}: {a} in the bin, {e} escaped, {h} still in the chute or hood, of {runs * n}", [tuple(map(float, x)) for x in w[:5]])
