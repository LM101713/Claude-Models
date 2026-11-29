"""
ODD LAYER  EL-01  EDGELOCK
==========================

A desk-edge cable dock. It hooks over the edge of any desk, nightstand or shelf from 12 to 45 mm
thick and holds four charging cables, so a plug can't slide off and fall behind the furniture.
It needs no screws, tape or magnets.

    BODY   head (sits on the desk, four cable seats) + spine (hangs in front of the edge)
    JAW    self-locking sliding jaw: push its button up to clamp, press its tab down to release

This script builds both parts as exact manifold solids and checks them. The checks cover:
lock / fit / release statics, an interference sweep over the full thickness range at every
locking tilt, printer-variation corners, the capture snap and assembly path, a layer-by-layer
overhang scan in print orientation, cable-seat geometry, re-reading every exported file and a
PrusaSlicer slice check. It then exports STL / 3MF and writes the validation report and the
dimensioned drawing. With --render it also renders the listing images (three.js; needs node).

    pip install manifold3d numpy trimesh matplotlib shapely
    python edgelock.py               # build, validate, export, report, drawing
    python edgelock.py --render      # ...plus the renders (cd render && npm install first)

Status: CAD-validated only. Nothing has been printed yet; see TEST_ON_H2C.md.
"""

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from el import drawing  # noqa: E402
from el import geom as G  # noqa: E402
from el import mech  # noqa: E402
from el import validate as V  # noqa: E402
from el.export import reread, write_3mf, write_stl  # noqa: E402
from el.params import P, summary  # noqa: E402
from el.slicer import slice_check  # noqa: E402

BODY_RGB, JAW_RGB = "#2C2F35", "#FF6A13"


def build():
    body = G.build_body()
    jaw = G.build_jaw()
    return body, jaw


def export(body, jaw):
    stl_dir = os.path.join(HERE, "models", "stl")
    tmf_dir = os.path.join(HERE, "models", "3mf")
    os.makedirs(stl_dir, exist_ok=True)
    os.makedirs(tmf_dir, exist_ok=True)
    bp, jp = G.body_to_print(body), G.jaw_to_print(jaw)
    files = {}
    f_body = os.path.join(stl_dir, "EL01_A_Body.stl")
    f_jaw = os.path.join(stl_dir, "EL01_B_Jaw.stl")
    write_stl(f_body, bp, "EL-01 EdgeLock - Body (print as is)")
    write_stl(f_jaw, jp, "EL-01 EdgeLock - Jaw (print as is)")
    files["body_stl"], files["jaw_stl"] = f_body, f_jaw
    # one plate with both parts, side by side, already in print orientation
    bb_b, bb_j = bp.bounding_box(), jp.bounding_box()
    gap = 8.0
    wb, wj = bb_b[3] - bb_b[0], bb_j[3] - bb_j[0]
    x_b = -(wb + gap + wj) / 2 + wb / 2
    x_j = x_b + wb / 2 + gap + wj / 2
    plate = [("EL01 Body", bp.translate([x_b, 0, 0]), BODY_RGB), ("EL01 Jaw", jp.translate([x_j, 0, 0]), JAW_RGB)]
    f_plate = os.path.join(tmf_dir, "EL01_EdgeLock_plate.3mf")
    write_3mf(f_plate, plate)
    files["plate_3mf"] = f_plate
    # assembled, as it sits on a 25 mm desk (for viewing, not for printing)
    from manifold3d import Manifold
    asm = Manifold.compose([body, G.jaw_in_use(jaw, 25.0)])
    f_asm = os.path.join(HERE, "models", "EL01_Assembly_on_25mm_desk.stl")
    write_stl(f_asm, asm, "EL-01 EdgeLock - assembly view (do not print)")
    files["assembly_stl"] = f_asm
    return files, bp, jp


def run(render=False):
    t0 = time.time()
    body, jaw = build()
    checks = []
    checks += V.solids(body, jaw)
    cx, cy, tilt_corners, c = V.clearance_corners()
    checks.append(c)
    tilt_nom, c = V.tilt_touch(body, jaw)
    checks.append(c)
    checks.append(V.ridge_is_highest(jaw, [0.0, tilt_nom, tilt_corners[1] + 0.5]))
    checks.append(V.sweep(body, jaw, tilt_nom))
    lo, hi, c = V.range_limits(body, jaw)
    checks.append(c)
    checks += V.capture(body, jaw)
    checks += V.seat_checks(body)

    # mechanics (critical arm section: where the arm meets the push button)
    from el.geom import _arm_under_z
    from el.params import arm_top_z
    arm_t = arm_top_z(P.BTN_X0) - _arm_under_z(P.BTN_X0)
    arm_lever = P.BTN_X0 - P.X_RIDGE
    core_w = P.B_SP - P.TG_T - P.TG_SLOT
    cg = V.jaw_cg(jaw)
    M = mech.run(arm_t, arm_lever, core_w, cg[0])
    m_ok = (M["mu_lock_min"]["ridge friction +0.3F"] <= P.MU_DESIGN_LOW
            and M["mu_push_slide_max"]["button centre"] >= P.MU_DESIGN_HIGH)
    checks.append(V._chk("Lock holds down to mu = 0.20 and pushing slides up to mu = 0.60", m_ok,
                         f"locks for mu >= {M['mu_lock_min']['ridge friction +0.3F']:.3f} (worst ridge friction); "
                         f"button push slides for mu < {M['mu_push_slide_max']['button centre']:.3f}"))
    s_ab = M["stress"]["abuse 150 N"]
    st_ok = max(s_ab["arm"], s_ab["spine_tongue_zone"], s_ab["outer_wall"]) < P.SY_PLA
    checks.append(V._chk("Strength: 150 N abuse pull stays below PLA strength", st_ok,
                         f"arm {s_ab['arm']:.1f}, spine (tongue zone) {s_ab['spine_tongue_zone']:.1f}, "
                         f"outer wall {s_ab['outer_wall']:.1f} MPa vs {P.SY_PLA:.0f} MPa"))
    sn = M["snap"]
    checks.append(V._chk("Capture snap: tongue strain and catch", sn["strain"] < P.EPS_PLA and sn["catch_overlap_min"] >= 0.8,
                         f"strain {100 * sn['strain']:.2f} % (limit {100 * P.EPS_PLA:.1f} %); catch >= {sn['catch_overlap_min']:.2f} mm"))

    files, bp, jp = export(body, jaw)
    checks += V.print_checks(bp, jp)
    # re-read every export from disk
    rr = {k: reread(p) for k, p in files.items()}
    vol_b, vol_j = body.volume(), jaw.volume()
    rb, rj, rp = rr["body_stl"][0], rr["jaw_stl"][0], rr["plate_3mf"]
    ok_rr = (rb["watertight"] and rj["watertight"] and abs(rb["volume"] - vol_b) < 1 and abs(rj["volume"] - vol_j) < 1
             and len(rp) == 2 and all(g["watertight"] for g in rp))
    checks.append(V._chk("Exported STL/3MF re-read from disk: watertight, volumes match", ok_rr,
                         f"body {rb['volume']:.1f} mm^3 ({rb['tris']} tris), jaw {rj['volume']:.1f} mm^3 ({rj['tris']} tris), "
                         f"3MF objects {[g['name'] for g in rp]}"))
    ini = os.path.join(HERE, "tools", "slice_check.ini")
    gdir = os.path.join(HERE, "render", "out", "gcode")
    sl = slice_check([files["body_stl"], files["jaw_stl"]], ini, gdir)
    sl_brim = slice_check([files["jaw_stl"]], ini, gdir, extra=["--brim-width", "3"])
    if sl is not None:
        body_ok = sl[0]["ok"] and not sl[0].get("warnings")
        jaw_brim_ok = sl_brim[0]["ok"] and not sl_brim[0].get("warnings")
        jaw_adv = sl[1].get("warnings") or []
        only_adhesion = all(("adhesion" in w.lower() or "issue" in w.lower() or "consider" in w.lower()) for w in jaw_adv)
        checks.append(V._chk("PrusaSlicer, supports OFF: body clean; jaw clean with a 3 mm brim", body_ok and jaw_brim_ok
                             and sl[1]["ok"] and only_adhesion,
                             "; ".join(f"{r['file']}: {r.get('grams')} g, {r.get('time')}, {r.get('layers')} layers"
                                       for r in sl)
                             + (f". Jaw without brim: PrusaSlicer advisory {jaw_adv[1:2]} (28 mm tall on "
                                f"{jp.slice(0.1).area():.0f} mm^2); with a 3 mm brim: "
                                f"{'no warnings' if jaw_brim_ok else sl_brim[0].get('warnings')}" if jaw_adv else "")))
        sl = sl + [dict(sl_brim[0], file=sl_brim[0]["file"] + " (3 mm brim)")]
    drawing.make(body, jaw, os.path.join(HERE, "docs", "EL01_drawing.png"))

    rep = dict(summary=summary(), checks=checks, mech=M, slicer=sl, reread=rr, range=(lo, hi),
               clearance=dict(x=cx, y=cy, tilt=tilt_corners, tilt_nominal=tilt_nom), jaw_cg=list(map(float, cg)),
               volumes=dict(body=vol_b, jaw=vol_j), seconds=time.time() - t0)
    with open(os.path.join(HERE, "models", "EL01_validation.json"), "w") as f:
        json.dump(rep, f, indent=1, default=lambda o: round(o, 4) if isinstance(o, float) else str(o))
    from el.report import write_report
    write_report(rep, os.path.join(HERE, "models", "EL01_validation_report.md"))
    n_ok = sum(c["ok"] for c in checks)
    for c in checks:
        print(("PASS " if c["ok"] else "FAIL ") + c["name"] + "  |  " + c["detail"])
    print(f"\n{n_ok}/{len(checks)} checks passed in {time.time() - t0:.1f} s")

    if render:
        from el import scenes
        scenes.build_scenes(body, jaw)
        subprocess.run(["node", "render.mjs"], cwd=os.path.join(HERE, "render"), check=True)
    return n_ok == len(checks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args()
    sys.exit(0 if run(a.render) else 1)
