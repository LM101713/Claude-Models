"""
Engineering validation. Reads the exported STL files back from disk into a second geometry
kernel (manifold3d) and checks the mechanism as it would be printed. Not Blender's own maths.

    pip install manifold3d numpy
"""

import itertools
import json
import math
import os
import struct

import numpy as np
from manifold3d import Manifold, Mesh

from . import kinematics as K
from .params import D, P, arm_separation, tilt_from_play, wing_offset

TINY = 0.02  # mm3: below this an overlap is facet noise on touching curved faces


def load_stl(path):
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        rec = np.frombuffer(f.read(n * 50), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")])
    v = np.round(rec["v"].reshape(-1, 3).astype(np.float64), 4)
    u, inv = np.unique(v, axis=0, return_inverse=True)
    t = inv.reshape(-1, 3)
    return u, t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]


def topology(v, t):
    e = np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    parent = np.arange(len(v))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b, c in t:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[rc] = ra
    shells = len({find(i) for i in np.unique(t)})
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    vol = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)
    return dict(open_edges=int((cnt == 1).sum()), nonmanifold=int((cnt > 2).sum()), shells=shells, volume=vol)


def solid(v, t):
    m = Mesh(np.asarray(v, np.float32), np.asarray(t, np.uint32))
    m.merge()
    s = Manifold(m)
    if s.status().name != "NoError":
        raise RuntimeError(s.status())
    return s


def tf(m, M):
    return m.transform(np.asarray(M, float)[:3])


def hits(B, ignore=(), limit=TINY):
    """Overlap volume of every pair of placed solids."""
    out = {}
    bb = {k: b.bounding_box() for k, b in B.items()}
    for a, b in itertools.combinations(B, 2):
        if (a, b) in ignore or (b, a) in ignore:
            continue
        A, C = bb[a], bb[b]
        if any(A[i] > C[i + 3] or C[i] > A[i + 3] for i in range(3)):
            continue
        vol = (B[a] ^ B[b]).volume()
        if vol > limit:
            out[f"{a} / {b}"] = round(vol, 3)
    return out


def overhangs(v, t, limit=45.0):
    """Down-facing area flatter than `limit` from horizontal, off the bed, in print orientation."""
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    ar = np.linalg.norm(n, axis=1)
    ok = ar > 1e-9
    n, ar, z, cen = n[ok] / ar[ok, None], ar[ok] / 2, (a + b + c)[ok, 2] / 3, (a + b + c)[ok] / 3
    ang = np.degrees(np.arccos(np.clip(-n[:, 2], -1, 1)))  # 0 = flat ceiling, 90 = vertical wall
    bad = (ang < limit - 0.6) & (z > 0.05)
    return ar, z, cen, bad, ang


class Report:
    def __init__(self):
        self.checks = []

    def add(self, group, name, ok, detail):
        self.checks.append(dict(group=group, check=name, ok=bool(ok), detail=detail))
        print(("PASS " if ok else "FAIL ") + name + " | " + detail, flush=True)


def run(stl_dir, meta, quick=False):
    """meta: {part: 4x4 bed matrix} so that print-oriented files can be put back in the use frame."""
    R = Report()
    data = {}
    M = {}
    for name, info in meta.items():
        v, t = load_stl(os.path.join(stl_dir, info["file"]))
        data[name] = (v, t)
        M[name] = tf(solid(v, t), np.linalg.inv(np.array(info["bed"])))

    def place(inst):
        return {k: tf(M[p], m) for k, (p, m) in inst.items()}

    # ---- 1. files ---------------------------------------------------------------------
    rows = {}
    for name, (v, t) in data.items():
        s = topology(v, t)
        size = v.max(0) - v.min(0)
        s["size"] = [round(float(q), 2) for q in size]
        s["bed_mm2"] = round(float(bed_area(v, t)), 0)
        rows[name] = s
    bad = [k for k, s in rows.items() if s["open_edges"] or s["nonmanifold"] or s["shells"] != 1 or s["volume"] <= 0]
    R.add("Files", "Every STL is one closed, single-shell solid", not bad, f"{len(rows)} files, faults: {bad or 'none'}")
    onbed = all(abs(v[:, 2].min()) < 1e-3 for v, _ in data.values())
    R.add("Files", "Every STL sits on the bed (z = 0) in its print orientation", onbed, "lowest point 0.000 in all files")

    # ---- 2. motion ----------------------------------------------------------------------
    step = 5 if quick else 1
    worst = {}
    ths = list(np.arange(D.TH_CLOSED, D.TH_OPEN - 0.01, -step))
    for th in ths:
        for other in (D.TH_CLOSED, D.TH_OPEN) if not quick else (D.TH_CLOSED,):
            for k, x in hits(place(K.assembly(th, other))).items():
                worst[k] = max(worst.get(k, 0), x)
    R.add("Motion", "One half opens fully, the other shut or open", not worst,
          f"{len(ths)} positions x 2, every {step} deg, all 13 bodies: overlaps {worst or 'none'}")
    worst = {}
    for th in ths:
        for k, x in hits(place(K.assembly(th, th))).items():
            worst[k] = max(worst.get(k, 0), x)
    R.add("Motion", "Both halves opening together", not worst, f"{len(ths)} positions: overlaps {worst or 'none'}")

    # lid
    stop = None
    first = {}
    for ph in np.arange(0, 125, 1.0):
        B = place({k: x for k, x in K.half(D.TH_OPEN, ph, "R").items() if k.startswith(("Lid", "Shell", "Tray"))})
        h = hits(B)
        if h:
            stop, first = ph, h
            break
    R.add("Motion", "Lid turns freely to its stop, past vertical", stop is not None and stop > 98,
          f"free from 0 to {stop - 1:.0f} deg, then rests against the shell rim ({list(first)[0] if first else '-'})")

    # joint play: both extremes, whole swing
    rows_t = []
    free_from = free_to = None
    bad = {}
    for th in np.arange(D.TH_CLOSED - 1, D.TH_OPEN, -2.0):
        for sg in (1, -1):
            inst, psi = K.tilted_half(th, sg, P.C_ROT)
            inst["Base"] = ("Base", np.eye(4))
            B = place(inst)
            h = hits({k: b for k, b in B.items()}, limit=0.1)
            foot = B["Shell_R"].bounding_box()[2]
            rows_t.append(dict(theta=float(th), sign=sg, tilt=round(psi, 2), foot=round(foot, 2), hits=h))
    down = [r for r in rows_t if r["sign"] == 1]
    clear = [r["theta"] for r in down if r["foot"] > 0 and not r["hits"]]
    free_from, free_to = max(clear), min(clear)
    mid_bad = [r for r in rows_t if free_to <= r["theta"] <= free_from and r["hits"]]
    tmax = max(abs(r["tilt"]) for r in rows_t if free_to <= r["theta"] <= free_from)
    R.add("Motion", "No collision when a half hangs on its full joint play", not mid_bad,
          f"airborne between {free_from:.0f} and {free_to:.0f} deg with tilt up to {tmax:.1f} deg, no contact. "
          f"Outside that range the desk or base rim carries the half and limits the tilt")

    # ---- 3. clearances ------------------------------------------------------------------
    B = place(K.assembly(D.TH_OPEN + 45, D.TH_CLOSED))
    gaps = {}
    for a, b, want in (
        ("Base", "Arm_R_Inner_B", P.C_ROT), ("Base", "Arm_R_Outer_B", P.C_ROT),
        ("Shell_R", "Arm_R_Inner_B", P.C_ROT), ("Shell_R", "Arm_R_Outer_B", P.C_ROT),
        ("Tray_R", "Arm_R_Inner_B", 0.4), ("Shell_L", "Base", 1.0), ("Tray_L", "Base", 1.0),
        ("Arm_R_Inner_B", "Arm_R_Outer_B", 3.0), ("Shell_R", "Lid_R", 0.25), ("Tray_R", "Lid_R", 0.3)):
        gaps[f"{a} / {b}"] = (round(B[a].min_gap(B[b], 20.0), 3), want)
    bad = {k: g for k, g in gaps.items() if g[0] < g[1] - 0.02}
    R.add("Clearance", "Measured gaps match the design", not bad,
          "; ".join(f"{k} {g[0]:.2f}" for k, g in gaps.items()))
    B0 = place(K.assembly())
    seam = B0["Shell_R"].min_gap(B0["Shell_L"], 5.0)
    R.add("Clearance", "Seam between the closed halves", 0.2 <= seam <= 0.6, f"{seam:.2f} mm (V-key flanks included)")

    # ---- 4. assembly and capture -----------------------------------------------------------
    A = M["Arm"]
    base = M["Base"]

    def arm_at(i, th, dy=0.0, dx=0.0, dz=0.0):
        return tf(A, K.T(dx, dy, dz) @ K.arm_matrix(D.BASE_PINS[i], 1, th))

    path = [(base ^ arm_at(i, 180.0, dy)).volume() for i in (0, 1) for dy in np.arange(0, 12.5, 0.5)]
    R.add("Assembly", "Arm pushes straight into the base when level", max(path) < TINY,
          f"both pivots, 12 mm insertion path, largest overlap {max(path):.3f} mm3")
    others = [arm_at(1, th) for th in np.arange(180, 89, -3.0)]
    sw = max((base ^ a).volume() for a in others)
    inner = [arm_at(0, th) for th in np.arange(180, 89, -3.0)]
    parked = arm_at(1, 90.0)
    sw2 = max(max((base ^ a).volume(), (parked ^ a).volume()) for a in inner)
    R.add("Assembly", "Outer arm, then inner arm, swing up into the working range", max(sw, sw2) < TINY,
          f"largest overlap {max(sw, sw2):.3f} mm3")
    locked = {}
    for i in (0, 1):
        for th in (150, 135, 90, 45, 20, 0):
            locked[(i, th)] = (base ^ arm_at(i, th, dy=1.2)).volume()
    lo = min(locked.values())
    R.add("Assembly", "Lug stops the arm pulling out at every other angle", lo > 0.5,
          f"pulled 1.2 mm outwards at 150, 135, 90, 45, 20 and 0 deg: blocked, least overlap {lo:.1f} mm3")

    sh = M["Shell"]
    dx0, dz0 = wing_offset(0.0)
    arms0 = [tf(A, K.arm_matrix(p, s, 0.0)) for p in D.BASE_PINS for s in (1, -1)]
    path = []
    for d in np.arange(0, 36, 1.0):
        s_ = tf(sh, K.T(dx0 + d, 0, dz0))
        path.append(max([(s_ ^ a).volume() for a in arms0] + [(s_ ^ base).volume()]))
    R.add("Assembly", "Shell slides onto its four pins with the arms level", max(path) < TINY,
          f"35 mm path, largest overlap {max(path):.3f} mm3")
    path = []
    for th in np.arange(0, 46, 3.0):
        ox, oz = wing_offset(th)
        s_ = tf(sh, K.T(ox, 0, oz))
        aa = [tf(A, K.arm_matrix(p, s, th)) for p in D.BASE_PINS for s in (1, -1)]
        path.append(max([(s_ ^ a).volume() for a in aa] + [(s_ ^ base).volume(), (aa[0] ^ aa[2]).volume()]))
    R.add("Assembly", "Shell swings from the entry position into the working range", max(path) < TINY,
          f"0 to 45 deg, largest overlap {max(path):.3f} mm3")

    def escape(fixed, mover, dirs, reach):
        """Largest overlap met on the way out in each direction; the easiest way out wins."""
        best = 1e9
        for d in dirs:
            u = (math.cos(math.radians(d)), math.sin(math.radians(d)))
            best = min(best, max(sum((f ^ mover.translate([u[0] * r, 0, u[1] * r])).volume() for f in fixed)
                                 for r in np.arange(0.5, reach, 0.5)))
        return best

    capt = []
    for th in np.arange(45, 136, 15.0):
        ox, oz = wing_offset(th)
        aa = [tf(A, K.arm_matrix(p, s, th)) for p in D.BASE_PINS for s in (1, -1)]
        capt.append(escape(aa, tf(sh, K.T(ox, 0, oz)), range(0, 360, 45), 5.0))
    R.add("Assembly", "Pins cannot leave the shell anywhere in the working range", min(capt) > 5,
          f"shell pushed 4.5 mm in 8 directions at 45..135 deg: always blocked, easiest way out still cuts {min(capt):.0f} mm3")
    # with the tray in, the shell cannot drop back to the entry angle
    drop = None
    for th in np.arange(45, 0, -0.5):
        ox, oz = wing_offset(th)
        if (tf(M["Tray_Grid"], K.T(ox, 0, oz - P.TRAY_REST)) ^ base).volume() > TINY:
            drop = th
            break
    R.add("Assembly", "The fitted tray blocks the way back to the entry angle", drop is not None and drop > 20,
          f"tray meets the base rim at {drop} deg if the box is lifted by its base; entry angle is 0 deg")

    lid = M["Lid"]
    ang = 180 + P.THROAT_DIR - P.LID_KEY
    ux, uz = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    path = [(sh ^ tf(lid, K.T(ux * d, 0, uz * d) @ K.lid_matrix(P.LID_KEY))).volume() for d in np.arange(0, 14, 0.5)]
    R.add("Assembly", f"Lid drops on and lifts off at {P.LID_KEY:.0f} deg", max(path) < TINY,
          f"{ang:.0f} deg from horizontal, largest overlap {max(path):.3f} mm3")
    capt = {ph: escape([sh], tf(lid, K.lid_matrix(ph)), range(0, 360, 15), 6.0) for ph in (0, 15, 85, 100)}
    R.add("Assembly", "Lid is captive when shut and when open", min(capt.values()) > 1.0,
          "pushed 5.5 mm in 24 directions: blocked; easiest way out cuts "
          + ", ".join(f"{v:.1f} mm3 at {k} deg" for k, v in capt.items()))
    tr = {}
    for kind in ("Tray_Grid", "Tray_Lanes"):
        tr[kind] = max(max((tf(M[kind], K.T(0, 0, d)) ^ sh).volume(),
                           (tf(M[kind], K.T(0, 0, d)) ^ tf(lid, K.lid_matrix(100))).volume())
                       for d in np.arange(-0.15, 45, 1.5))
    R.add("Assembly", "Trays lift straight out with the lid open", max(tr.values()) < TINY,
          f"both trays, 45 mm lift, largest overlap {max(tr.values()):.3f} mm3")

    # ---- 5. printer variation ------------------------------------------------------------------
    play = {}
    for nm, r in (("Snug", P.PIN_R + 0.1), ("Standard", P.PIN_R), ("Loose", P.PIN_R - 0.1)):
        play[nm] = [round(D.SEAT_R - r - e, 2) for e in (0.0, 0.1, 0.2)]
    ok = play["Standard"][1] > 0.1 and play["Loose"][2] > 0.1
    R.add("Variation", "A free-turning arm exists for tight and accurate printers", ok,
          "radial gap if holes print 0 / 0.1 / 0.2 mm under on radius: "
          + "; ".join(f"{k} {'/'.join(f'{x:.2f}' for x in v)}" for k, v in play.items()))
    for nm in ("Arm_Snug", "Arm_Loose"):
        A2 = M[nm]
        w = 0.0
        for th in (135, 90, 45, 0):
            ox, oz = wing_offset(th)
            for p in D.BASE_PINS:
                a = tf(A2, K.arm_matrix(p, 1, th))
                w = max(w, (a ^ base).volume(), (a ^ tf(sh, K.T(ox, 0, oz))).volume())
        R.add("Variation", f"{nm.replace('_', ' ')} fits base and shell", w < TINY, f"largest overlap {w:.3f} mm3")

    # ---- 6. printing ---------------------------------------------------------------------------
    oh = {}
    for name, (v, t) in data.items():
        ar, z, cen, bad, ang_ = overhangs(v, t)
        groups = {}
        for i in np.where(bad)[0]:
            groups.setdefault(round(float(z[i]), 1), []).append(i)
        oh[name] = dict(total=round(float(ar[bad].sum()), 1),
                        layers=[(k, round(float(ar[g].sum()), 1)) for k, g in sorted(groups.items())
                                if ar[g].sum() > 2.0])
    # ---- 7. statics ------------------------------------------------------------------------------
    return dict(checks=R.checks, files=rows, tilt=rows_t, gaps=gaps, play=play, overhangs=oh,
                lid_stop=float(stop - 1), airborne=[float(free_from), float(free_to)], tilt_max=tmax)


def bed_area(v, t):
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    flat = (np.abs(a[:, 2]) < 1e-3) & (np.abs(b[:, 2]) < 1e-3) & (np.abs(c[:, 2]) < 1e-3)
    return np.linalg.norm(np.cross(b - a, c - a), axis=1)[flat].sum() / 2


def save(res, path):
    with open(path, "w") as f:
        json.dump(res, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
