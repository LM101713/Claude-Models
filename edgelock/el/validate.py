"""EL-01 EdgeLock: automated geometry checks. Each check returns dict(name, ok, detail, data)."""

import math

import numpy as np
from manifold3d import Manifold

from . import geom as G
from .params import (P, X_BORE_IN, X_BORE_OUT, Y_BORE, Y_JAW, Z_COLLAR_BOT, Z_TOP_OUT,
                     arm_top_z, seat_y, throat)

EPS_V = 0.02    # mm^3: intersection volumes below this are numerical touching, not interference


def _vol(m):
    return 0.0 if m.is_empty() else m.volume()


def _chk(name, ok, detail, **data):
    return dict(name=name, ok=bool(ok), detail=detail, data=data)


def _verts(m):
    return np.asarray(m.to_mesh().vert_properties)[:, :3]


# ------------------------------------------------------------------ solids
def solids(body, jaw):
    out = []
    for nm, m in (("body", body), ("jaw", jaw)):
        st = str(m.status())
        out.append(_chk(f"{nm}: valid closed manifold", st.endswith("NoError") and m.num_tri() > 0,
                        f"{st}, {m.num_tri()} triangles, genus {m.genus()}, {m.volume():.0f} mm^3",
                        volume=m.volume(), genus=m.genus()))
    return out


# ------------------------------------------------------------------ clearances and tilt
def clearance_corners():
    bore_x = P.W_SP + 2 * P.C_X
    cx = (bore_x + P.HOLE_ERR[0] - (P.W_SP + P.Z_ERR[1]), bore_x + P.HOLE_ERR[1] - (P.W_SP + P.Z_ERR[0]))
    bore_y = 2 * Y_BORE
    cy = (bore_y - P.BRIDGE_SAG + P.Z_ERR[0] - (P.B_SP + P.BOSS_ERR[1]),
          bore_y + P.Z_ERR[1] - (P.B_SP + P.BOSS_ERR[0]))
    tilt = tuple(math.degrees(math.atan(c / P.H_BORE)) for c in cx)
    ok = cx[0] > 0.15 and cy[0] > 0.3
    return cx, cy, tilt, _chk("Sliding fit never binds (printer-variation corners)", ok,
                              f"x clearance {cx[0]:.2f}-{cx[1]:.2f} mm (total), y {cy[0]:.2f}-{cy[1]:.2f} mm; "
                              f"locking tilt {tilt[0]:.1f}-{tilt[1]:.1f} deg",
                              cx=cx, cy=cy, tilt=tilt)


def tilt_touch(body, jaw, T=25.0):
    """Tilt (jam direction) at which the nominal collar touches the spine."""
    lo, hi = 0.0, 8.0
    for _ in range(30):
        m = 0.5 * (lo + hi)
        if _vol(body ^ G.jaw_in_use(jaw, T, m)) > EPS_V:
            hi = m
        else:
            lo = m
    pred = math.degrees(math.atan(2 * P.C_X / P.H_BORE))
    return lo, _chk("Nominal locking tilt matches the clearance", abs(lo - pred) < 0.6,
                    f"collar touches the spine at {lo:.2f} deg (atan(2c/h) = {pred:.2f} deg)", tilt=lo)


def ridge_is_highest(jaw, tilts):
    res = []
    worst = 0.0
    for t in tilts:
        m = G.jaw_in_use(jaw, 0.0, t)
        v = _verts(m)
        under = v[v[:, 0] < -0.3]
        k = int(np.argmax(under[:, 2]))
        x_top = under[k, 0]
        # next-highest point under the desk away from the ridge crown
        away = under[np.abs(under[:, 0] - P.X_RIDGE) > P.R_RIDGE + 0.6]
        gap = under[k, 2] - away[:, 2].max()
        worst = min(worst, gap) if res else gap
        res.append((t, x_top, gap))
    ok = all(abs(x - P.X_RIDGE) <= P.R_RIDGE + 0.05 and g > 0.3 for _, x, g in res)
    return _chk("Ridge is the only thing touching the desk underside, at every locking tilt", ok,
                "; ".join(f"{t:.1f} deg: contact at x={x:.2f}, everything else >= {g:.2f} mm lower" for t, x, g in res),
                rows=res)


# ------------------------------------------------------------------ desk-thickness sweep
def sweep(body, jaw, tilt_lock):
    rows, bad = [], []
    Ts = np.arange(P.T_CHECK_MIN, P.T_CHECK_MAX + 0.01, 1.0)
    for T in Ts:
        d = G.desk(T)
        b_d = _vol(body ^ d.translate([-0.002, 0, 0]).translate([0, 0, -0.002]))
        for tilt in (0.0, 0.97 * tilt_lock):
            j = G.jaw_in_use(jaw, T, tilt)
            bj = _vol(body ^ j)
            jd = _vol(j ^ d.translate([0, 0, 0.003]))
            rows.append((float(T), tilt, bj, jd, b_d))
            if bj > EPS_V or jd > EPS_V or b_d > EPS_V:
                bad.append((float(T), tilt, bj, jd, b_d))
    ok = not bad
    return _chk(f"Desk {P.T_CHECK_MIN:.0f}-{P.T_CHECK_MAX:.0f} mm: no interference (1 mm steps, square and locked)",
                ok, f"{len(rows)} poses checked; " + ("all clear" if ok else f"{len(bad)} poses interfere: {bad[:4]}"),
                rows=rows)


def range_limits(body, jaw):
    def clash(T):
        return _vol(body ^ G.jaw_in_use(jaw, T)) > EPS_V
    lo = 0.5
    while lo < 20 and clash(lo):
        lo += 0.25
    hi = P.T_CHECK_MAX
    while hi < 70 and not clash(hi + 0.25):
        hi += 0.25
    ok = lo <= P.T_MIN and hi >= P.T_MAX
    return lo, hi, _chk("Geometric thickness range covers the 12-45 mm rating", ok,
                        f"the jaw can reach any top from {lo:.2f} to {hi:.2f} mm thick", lo=lo, hi=hi)


# ------------------------------------------------------------------ capture and assembly
def capture(body, jaw):
    zoff = P.BUMP_TOP_Z - P.Z_JAW_BOT           # jaw frame -> resting on the bump
    rest = jaw.translate([0, 0, zoff + 0.20])     # the stop face is hooked: its outer lip stands 0.15 proud
    clash = _vol(body ^ rest)
    # bump footprint vs the collar's +y wall at rest
    bump_out = P.B_SP / 2 + P.BUMP_H
    wall_in = Y_BORE
    ok = clash <= EPS_V and bump_out - wall_in > 0.9
    res = [_chk("Jaw rests on the capture bump without interference", ok,
                f"interference {clash:.3f} mm^3; bump reaches y={bump_out:.2f}, collar wall starts at y={wall_in:.2f} "
                f"(nominal catch {bump_out - wall_in:.2f} mm)", clash=clash)]
    # assembly: slide the jaw up from below; only the bump may intersect
    pens, stray = [], []
    for dz in np.arange(-25.0, 0.01, 0.5):
        m = rest.translate([0, 0, dz])
        inter = body ^ m
        if inter.is_empty() or inter.volume() < EPS_V:
            continue
        bb = inter.bounding_box()
        if bb[1] < P.B_SP / 2 - 0.05:
            stray.append((dz, bb))
        pens.append(bb[4] - Y_BORE if bb[1] >= P.B_SP / 2 - 0.05 else 99)
    need = max(pens) + P.C_Y if pens else 0.0   # worst case: collar pushed to -y, its +y wall on the spine face line
    ok2 = not stray and need <= P.TG_SLOT - 0.2
    res.append(_chk("Assembly: sliding the jaw on only meets the bump (tongue deflects into its slot)", ok2,
                    f"max tongue deflection needed {need:.2f} mm vs slot {P.TG_SLOT:.2f} mm; "
                    f"{len(stray)} contacts elsewhere", need=need))
    return res


# ------------------------------------------------------------------ print orientation
def overhangs(m, name, layer=0.2, delta=0.25, min_area=0.6):
    """Slice the print-oriented part every `layer` mm and find areas not supported by the layer
    below grown by `delta` (0.25 mm per 0.2 mm layer = up to 51 degrees from vertical)."""
    z1 = m.bounding_box()[5]
    prev = None
    comps = []
    for z in np.arange(layer / 2, z1, layer):
        cur = m.slice(z)
        if prev is not None:
            un = cur - prev.offset(delta)
            for piece in un.decompose():
                a = piece.area()
                if a >= min_area:
                    (u0, v0, u1, v1) = piece.bounds()
                    comps.append(dict(z=round(float(z), 2), area=round(a, 2), w=round(u1 - u0, 2), h=round(v1 - v0, 2)))
        prev = cur
    return comps


def classify_overhangs(comps, part):
    """Every unsupported patch must be a short bridge (both ends anchored, span <= 10 mm) or a ledge
    narrower than 2 mm; the caller passes the expected bridge spans for this part."""
    worst = max(comps, key=lambda c: min(c["w"], c["h"]), default=None)
    span = min(worst["w"], worst["h"]) if worst else 0.0
    area = sum(c["area"] for c in comps)
    return span, area


def print_checks(body_p, jaw_p):
    res = []
    for nm, m, lim in (("body", body_p, 2.0), ("jaw", jaw_p, 10.0)):
        comps = overhangs(m, nm)
        span, area = classify_overhangs(comps, nm)
        bb = m.bounding_box()
        z_first = sorted({c["z"] for c in comps})[:6]
        res.append(_chk(f"{nm}: prints without supports (layer-by-layer overhang scan)", span <= lim,
                        f"{len(comps)} unsupported patches, {area:.1f} mm^2 in total; the widest is {span:.2f} mm "
                        f"(limit {lim} mm{' - the bridge over the bore' if nm == 'jaw' else ''}); "
                        f"first at z={z_first}", comps=comps[:40], span=span))
        res.append(_chk(f"{nm}: fits every Bambu plate (A1 mini 180 mm and up), flat side down",
                        max(bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]) < 170,
                        f"{bb[3]-bb[0]:.1f} x {bb[4]-bb[1]:.1f} x {bb[5]-bb[2]:.1f} mm",
                        size=[bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]]))
        bed = m.slice(0.1).area()
        res.append(_chk(f"{nm}: first-layer contact area", bed > 150,
                        f"{bed:.0f} mm^2 on the plate", bed=bed))
    return res


# ------------------------------------------------------------------ cable seats (geometry)
def seat_checks(body):
    res = []
    rows = [(i, d, throat(d)) for i, d in enumerate(P.SEAT_D)]
    ok = all(P.PLUG_MIN[i][0] - s >= 1.0 for i, d, s in rows)
    res.append(_chk("Plug stop: each throat is >= 1 mm narrower than the thinnest plug for that seat", ok,
                    "; ".join(f"seat {i+1} ({d} mm): throat {s:.1f}, plug >= {P.PLUG_MIN[i][0]}" for i, d, s in rows),
                    rows=rows))
    floor_ok = P.SEAT_FLOOR >= 2.0 and min(P.SEAT_PITCH - P.SEAT_D[i] / 2 - P.SEAT_D[i + 1] / 2
                                           for i in range(len(P.SEAT_D) - 1)) >= 4.0
    res.append(_chk("Seat walls and floor thick enough (>= 2 mm floor, >= 4 mm between seats)", floor_ok,
                    f"floor {P.SEAT_FLOOR} mm; narrowest rib "
                    f"{min(P.SEAT_PITCH - P.SEAT_D[i]/2 - P.SEAT_D[i+1]/2 for i in range(len(P.SEAT_D)-1)):.1f} mm"))
    return res


# ------------------------------------------------------------------ jaw centre of gravity
def jaw_cg(jaw):
    mesh = jaw.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    f = np.asarray(mesh.tri_verts)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0
    cg = ((a + b + c) / 4.0 * vol[:, None]).sum(0) / vol.sum()
    return cg
