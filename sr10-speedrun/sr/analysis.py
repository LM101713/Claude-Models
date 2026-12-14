"""Derived numbers for the report and BOM: suspension and steering kinematics, gearing and speed,
fastener and hardware tables, mass. Everything is computed from the same model the checks use."""

import collections
import math

import numpy as np

from . import geo as G
from . import kin
from . import params as K
from .hardware import PINION_CONFIGS

PAHT_CF_DENSITY = 1.20      # g/cm^3, solid (Bambu PAHT-CF technical data sheet: 1.20-1.25)
TPU95_DENSITY = 1.22


# ------------------------------------------------------------------ suspension
def shock_length(corners, c, B):
    cr = corners[c]
    lo = G.P(B["LA_" + c], cr.shock_lo)
    return float(np.linalg.norm(cr.shock_up - lo))


def cvd_length(corners, c, B):
    cr = corners[c]
    return float(np.linalg.norm(G.P(B["KN_" + c], cr.cvd_out) - cr.cvd_in))


def suspension_table(corners, travels=(-K.DROOP, -K.DROOP / 2, 0.0, K.BUMP / 2, K.BUMP)):
    rows = []
    for t in travels:
        B, info = kin.pose(corners, travel={c: t for c in kin.CORNERS})
        r = dict(travel=t)
        for c in ("FL", "RL"):
            r[c] = dict(camber=info[c]["camber"], toe=info[c]["toe"], track=2 * abs(info[c]["track_y"]),
                        shock=shock_length(corners, c, B), cvd=cvd_length(corners, c, B))
        rows.append(r)
    # motion ratio = d(shock) / d(wheel) around static
    for c in ("FL", "RL"):
        s = [r[c]["shock"] for r in rows]
        mr = (s[-1] - s[0]) / (travels[-1] - travels[0])
        for r in rows:
            r[c]["motion_ratio"] = abs(mr)
    return rows


def steering_table(corners, deltas=(0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0)):
    """Left turns (FL inside). Ackermann % against the kingpin track and wheelbase."""
    kp_track = 2 * (K.YW + K.KP_Y)
    rows = []
    for d in deltas:
        phi = kin.phi_for_steer(corners, d, "FL") if d else 0.0
        _, info = kin.pose(corners, phi=phi)
        di, do = info["FL"]["delta"], info["FR"]["delta"]
        if d > 0.5:
            ideal_i = math.degrees(math.atan(K.WB / (K.WB / math.tan(math.radians(do)) - kp_track)))
            ack = 100.0 * (di - do) / (ideal_i - do) if abs(ideal_i - do) > 1e-6 else 0.0
        else:
            ideal_i, ack = 0.0, 0.0
        rows.append(dict(inside=di, outside=do, phi=phi, servo=info["psi"], ideal_inside=ideal_i, ackermann=ack))
    # right lock for the servo range
    phi_r = kin.phi_for_steer(corners, -K.STEER_MAX, "FR")
    _, info_r = kin.pose(corners, phi=phi_r)
    return rows, dict(right_inside=info_r["FR"]["delta"], right_outside=info_r["FL"]["delta"], right_servo=info_r["psi"])


def bump_steer(corners, travels=(-K.DROOP, -K.DROOP / 2, 0.0, K.BUMP / 2, K.BUMP)):
    out = []
    for t in travels:
        _, info = kin.pose(corners, travel={"FL": t, "FR": t})
        out.append((t, info["FL"]["delta"]))
    return out


def cvd_range(corners, poses):
    lo, hi = {}, {}
    from .assemble import body_transforms
    for ps in poses:
        B, _ = body_transforms(corners, ps)
        for c in kin.CORNERS:
            L = cvd_length(corners, c, B)
            lo[c] = min(lo.get(c, L), L)
            hi[c] = max(hi.get(c, L), L)
    return {c: (lo[c], hi[c]) for c in kin.CORNERS}


# ------------------------------------------------------------------ gearing
def mph(kv, pinion, volts=K.VOLT_3S, load=K.LOAD_FACTOR):
    fdr = K.SPUR_T / pinion * K.DIFF_RATIO
    rpm = kv * volts * load / fdr
    mm_per_min = rpm * K.wheel_circ()
    return mm_per_min * 60 / 1609344.0


def gear_table(kvs=(3900, 4300)):
    from . import sim
    rows = []
    for n in range(K.PINION_T[0], K.PINION_T[1] + 1):
        cd32 = K.centre_distance(n, K.GEAR_MOD)
        cd08 = K.centre_distance(n, 0.8)
        rows.append(dict(pinion=n, fdr=K.SPUR_T / n * K.DIFF_RATIO, cd32=cd32, cd08=cd08,
                         in32=K.SLOT_CD[0] <= cd32 <= K.SLOT_CD[1], in08=K.SLOT_CD[0] <= cd08 <= K.SLOT_CD[1],
                         mph={kv: sim.steady(kv, n)["mph"] for kv in kvs}))
    return rows


# ------------------------------------------------------------------ hardware tables
def fastener_rows(car):
    """One row per (joint name without corner, size, length, nut)."""
    rows = collections.OrderedDict()
    for f in car.fast:
        base = f.name
        for c in ("FL", "FR", "RL", "RR"):
            if base.endswith(" " + c):
                base = base[: -len(c) - 1]
        for suf in (" L", " R"):
            if base.endswith(suf):
                base = base[:-2]
        parts = f.joint
        if base.startswith("GBF ") or base.startswith("GBR "):
            base = "Gearbox " + base[4:].rstrip(" 0123456789")
            parts = parts.replace("GB front", "gearbox").replace("GB rear", "gearbox")
        k = (base, f.size, f.length, f.nut)
        r = rows.setdefault(k, dict(joint=base, size=f.size, length=f.length, nut=f.nut, qty=0, grip=f.grip,
                                    protrude=f.protrude, parts=parts, ok=True, msg=""))
        r["qty"] += 1
        r["grip"] = max(r["grip"], f.grip)
        r["protrude"] = f.protrude
        r["ok"] &= f.ok
        if f.msg:
            r["msg"] = f.msg
    return list(rows.values())


def screw_totals(car):
    c = collections.Counter((f.size, f.length) for f in car.fast)
    return sorted(c.items())


def nut_totals(car):
    n = collections.Counter()
    for f in car.fast:
        if f.nut == "thread":
            continue
        n[(f.size, f.nut)] += 1
    n[("M3", "insert")] += sum(1 for h in car.hw if h.bom == "insert")       # ball studs screw into inserts too
    return n


def hw_counts(car):
    c = collections.Counter(h.bom for h in car.hw if h.bom)
    c.update(t.bom for t in car.two if t.bom)
    return c


def mass(car):
    out = []
    for p in car.parts.values():
        rho = TPU95_DENSITY if "TPU" in p.material else PAHT_CF_DENSITY
        v = p.shape.volume() / 1000.0
        out.append(dict(key=p.key, qty=p.qty, cm3=v, g=v * rho * p.qty))
    return out


def link_lengths(corners):
    g = kin.steer_geometry(corners)
    return dict(tie_rod_L=g["L_tr"]["L"], tie_rod_R=g["L_tr"]["R"], servo_link=g["L_sv"])
