"""
ODD LAYER  SH-05  SKYHOOK
=========================

A desk headphone stand shaped like a rocket. The headband rests on a wide, crowned saddle
that grows out of the rocket's side; the fin under the hook runs up the body as a rib and
sweeps out beneath the arm, so the arm prints without supports.

    PAD    launch pad, 150 mm puck with a threaded spigot          (graphite)
    CORE   rocket body + 3 fins + the hook, one piece, 246 mm tall  (white)
    NOSE   ogive nose cone, screws into the top of the core          (orange)
    TEST   thread fit coupon: one plug, three rings (tight / standard / loose)

All parts print upright in the orientation they are used, with no supports. Threads join
them: no glue, screws or magnets.

This script builds every part as an exact B-rep (build123d / OpenCascade), tessellates it,
validates the meshes that ship (integrity, overhangs, wall thickness, thread engagement,
headphone clearance for three sizes, stability, hand-calculated loads, build volume),
exports STEP / STL / 3MF, re-reads every exported file and writes the validation report.

    pip install build123d bd_warehouse trimesh manifold3d shapely scipy rtree
    python skyhook.py                    # build, validate, export, report
    python skyhook.py --blend --render   # ...plus the Blender project and the renders (pip install bpy)

Status: CAD-validated only. Nothing has been printed or physically tested.
"""
import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from build123d import Axis, Location  # noqa: E402

from sh import analysis as A  # noqa: E402
from sh import export as X  # noqa: E402
from sh import geom as GM  # noqa: E402
from sh import params as P  # noqa: E402
from sh import validate as V  # noqa: E402

COL = dict(pad="2B2D31", core="EEECE7", nose="FF6A13", test="EEECE7")
# tessellation (chordal mm, angular rad) per part: <= 0.05 mm from the true surface
TESS = dict(pad=(0.01, 0.05), core=(0.01, 0.06), nose=(0.005, 0.03), test=(0.01, 0.05))
NAMES = dict(pad="SH05_A_Pad", core="SH05_B_Core", nose="SH05_C_Nose")
# recommended print settings used for the mass / stability estimates (see PRINT_SETTINGS.md)
INFILL = dict(pad=0.40, core=0.15, nose=0.15)
WALLS_MM = 4 * 0.42                     # 4 walls of 0.42 mm
VOL_RATE = (8.0, 14.0)                  # mm3/s average throughput incl. travel (rough, for a time range)
DESIGN_LOAD_N = 20.0                    # someone leaning on the hook: ~2 kg at the outer end of the saddle
PLA_INPLANE_MPA = 30.0                  # conservative typical PLA strengths (assumed, not tested)
PLA_INTERLAYER_MPA = 10.0


def log(*a):
    print(*a, flush=True)


def rotz(tm, deg):
    out = tm.copy()
    out.apply_transform(trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1]))
    return out


def shifted(tm, dz):
    out = tm.copy()
    out.apply_translation([0, 0, dz])
    return out


def joint_numbers(ninfo):
    """Thread ranges, engagement and end gaps of both joints (assembly frame)."""
    zt = P.PAD_H + P.CORE_H
    fr = P.THREAD_FEM_ROOT_R
    land_r = P.R - P.NOSE_LAND
    z_seat = zt - (land_r - fr)
    floor = z_seat - P.SOCKET_DEPTH - 1.0
    zf = z_seat - (fr - P.THREAD_MALE_ROOT_R) - 0.6
    pad_m = (P.PAD_H + P.SPIGOT_LEN - P.MALE_THREAD_LEN - 0.3, P.PAD_H + P.SPIGOT_LEN - 0.3)
    pad_f = (P.PAD_H + 0.2, P.PAD_H + 0.2 + P.SOCKET_DEPTH - 0.6)
    nose_m = (ninfo["z_cone_bot"] - 0.3 - P.MALE_THREAD_LEN, ninfo["z_cone_bot"] - 0.3)
    nose_f = (floor + 0.4, zf)
    ov = lambda a, b: max(0.0, min(a[1], b[1]) - max(a[0], b[0]))
    return dict(
        pad=dict(male=pad_m, female=pad_f, engaged=ov(pad_m, pad_f), end_gap=P.SOCKET_DEPTH - P.SPIGOT_LEN),
        nose=dict(male=nose_m, female=nose_f, engaged=ov(nose_m, nose_f), end_gap=ninfo["spig_bot"] - floor,
                  seat_clear=P.SEAT_CLEAR))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--blend", action="store_true", help="also build the Blender project (needs bpy)")
    ap.add_argument("--render", action="store_true", help="also render the images (implies --blend)")
    ap.add_argument("--quick", action="store_true", help="skip the slow checks (thin walls, screw path)")
    args = ap.parse_args()
    t0 = time.time()
    out = HERE
    for d in ("models", "models/stl", "models/3mf", "models/step"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    checks, data = [], {}

    # ------------------------------------------------------------------ build
    log("building B-rep parts ...")
    pad = GM.make_pad()
    nose, ninfo = GM.make_nose()
    core = GM.make_core(log=log)
    coupon = GM.make_coupon()
    breps = dict(pad=pad, core=core, nose=nose)
    for n, s in breps.items():
        checks.append(V.check("B-rep", f"{n}: valid single solid", s.is_valid and len(s.solids()) == 1,
                              round(s.volume / 1000, 2), f"OpenCascade valid {s.is_valid}, solids {len(s.solids())}, "
                              f"exact volume {s.volume / 1000:.2f} cm3"))
    log(f"  built in {time.time() - t0:.1f} s")

    # ------------------------------------------------------------------ meshes, thread phase
    log("tessellating ...")
    g = {n: X.tessellate(s, *TESS[n]) for n, s in breps.items()}
    log("thread phase (rotation scan at the seated height) ...")
    jp, vols_p = V.joint_check("pad -> core", g["pad"], g["core"], P.PAD_H - 2.0, P.PAD_H + P.SOCKET_DEPTH + 18.0,
                               exit_dir=-1, travel=None if not args.quick else 2.0,
                               gap_z=(P.PAD_H + 0.5, P.PAD_H + P.SOCKET_DEPTH))
    jn, vols_n = V.joint_check("nose -> core", g["nose"], g["core"], ninfo["spig_bot"] - 3.0, P.PAD_H + P.CORE_H + 3.0,
                               exit_dir=+1, travel=None if not args.quick else 2.0,
                               gap_z=(ninfo["spig_bot"] - 1.0, ninfo["z_cone_bot"] - 0.5))
    th_p, th_n = jp["theta"] or 0.0, jn["theta"] or 0.0
    g["pad"], g["nose"] = rotz(g["pad"], th_p), rotz(g["nose"], th_n)
    pad_a, nose_a = pad.rotate(Axis.Z, th_p), nose.rotate(Axis.Z, th_n)
    log(f"  pad seats at {th_p:.1f} deg (window {jp['window']:.1f}), nose at {th_n:.1f} deg (window {jn['window']:.1f})")

    # print-frame meshes and shapes (every part prints upright, as used)
    dz = dict(pad=0.0, core=-P.PAD_H, nose=-ninfo["spig_bot"])
    prn = {n: shifted(X.tessellate(s, *TESS[n]), dz[n]) for n, s in breps.items()}
    prn_shape = {n: s.moved(Location((0, 0, dz[n]))) for n, s in breps.items()}

    # ------------------------------------------------------------------ export
    log("exporting ...")
    files = []
    stl = lambda f: os.path.join(out, "models", "stl", f)
    for n in ("pad", "core", "nose"):
        X.write_stl(stl(NAMES[n] + ".stl"), prn[n], "SH-05 SKYHOOK " + n)
        files.append(("models/stl/" + NAMES[n] + ".stl", f"{n.capitalize()}, in print orientation"))
    co_m = {}
    plug_m = X.tessellate(coupon["plug"], *TESS["test"])
    X.write_stl(stl("SH05_T_Thread_Plug.stl"), plug_m, "SH-05 thread plug")
    files.append(("models/stl/SH05_T_Thread_Plug.stl", "Thread coupon: male plug"))
    co_m["plug"] = plug_m
    for k, (ring, cr) in ((k, v) for k, v in coupon.items() if k != "plug"):
        m = X.tessellate(ring, *TESS["test"])
        fn = f"SH05_T_Thread_{k.replace('ring_', 'Ring_')}.stl"
        X.write_stl(stl(fn), m, f"SH-05 thread ring {cr:.2f}")
        files.append(("models/stl/" + fn, f"Thread coupon ring, radial clearance {cr:.2f} mm ({k.split('_')[1]} notch(es))"))
        co_m[k] = m
    # the assembly STL is a preview: coarser mesh, threads phased
    asm = trimesh.util.concatenate([rotz(X.tessellate(GM.make_pad(), 0.02, 0.1), th_p), X.tessellate(GM.make_core(log=lambda *a: None), 0.02, 0.1),
                                    rotz(X.tessellate(GM.make_nose()[0], 0.01, 0.06), th_n)])
    X.write_stl(os.path.join(out, "models", "SH05_Assembly.stl"), asm, "SH-05 SKYHOOK assembly")
    files.append(("models/SH05_Assembly.stl", "Assembled stand, three separate bodies (preview only)"))
    for n in ("pad", "core", "nose"):
        X.write_step(os.path.join(out, "models", "step", NAMES[n] + ".step"), [(prn_shape[n], NAMES[n], COL[n])])
        files.append(("models/step/" + NAMES[n] + ".step", f"{n.capitalize()}, editable solid (print orientation)"))
    X.write_step(os.path.join(out, "models", "step", "SH05_Assembly.step"),
                 [(pad_a, NAMES["pad"], COL["pad"]), (core, NAMES["core"], COL["core"]), (nose_a, NAMES["nose"], COL["nose"])])
    files.append(("models/step/SH05_Assembly.step", "Assembly: three named, coloured solids, threads phased"))
    # plates (geometry only; any slicer). Pad and nose share a plate; the core is tall, alone.
    tmf = lambda f: os.path.join(out, "models", "3mf", f)
    X.write_3mf(tmf("SH05_plate_1_core.3mf"), [(NAMES["core"], prn["core"], COL["core"], (-20.0, 0.0))],
                "SH-05 SKYHOOK plate 1: core")
    X.write_3mf(tmf("SH05_plate_2_pad_nose.3mf"),
                [(NAMES["pad"], prn["pad"], COL["pad"], (-30.0, 0.0)), (NAMES["nose"], prn["nose"], COL["nose"], (80.0, 0.0))],
                "SH-05 SKYHOOK plate 2: pad + nose")
    test_objs = [("SH05_T_Thread_Plug", co_m["plug"], COL["test"], (-75.0, 0.0))]
    for i, k in enumerate(sorted(k for k in co_m if k != "plug")):
        test_objs.append((f"SH05_T_{k}", co_m[k], COL["test"], (-25.0 + 50.0 * i, 0.0)))
    X.write_3mf(tmf("SH05_thread_test_first.3mf"), test_objs, "SH-05 SKYHOOK thread fit test")
    files += [("models/3mf/SH05_plate_1_core.3mf", "Plate 1: the core (white)"),
              ("models/3mf/SH05_plate_2_pad_nose.3mf", "Plate 2: pad (graphite) + nose (orange)"),
              ("models/3mf/SH05_thread_test_first.3mf", "Print first: thread plug + 3 rings")]

    # ------------------------------------------------------------------ re-read and integrity
    log("re-reading exports ...")
    rr = {}
    for n in ("pad", "core", "nose"):
        rr[n] = X.reread_stl(stl(NAMES[n] + ".stl"))
        checks.append(V.integrity(f"{n} (re-read {NAMES[n]}.stl)", rr[n]))
        dv = abs(rr[n].volume - breps[n].volume) / breps[n].volume * 100
        checks.append(V.check("Export", f"{n}: STL volume vs exact B-rep", dv < 0.2, round(dv, 3),
                              f"{rr[n].volume / 1000:.2f} vs {breps[n].volume / 1000:.2f} cm3 ({dv:.3f} % chordal loss)"))
    for k in co_m:
        fn = "SH05_T_Thread_Plug.stl" if k == "plug" else f"SH05_T_Thread_{k.replace('ring_', 'Ring_')}.stl"
        checks.append(V.integrity(f"coupon {k} (re-read)", X.reread_stl(stl(fn))))
    for fn, n_exp in (("SH05_plate_1_core.3mf", 1), ("SH05_plate_2_pad_nose.3mf", 2), ("SH05_thread_test_first.3mf", 4)):
        objs, items = X.reread_3mf(tmf(fn))
        ok = len(objs) == n_exp == items and all(m.is_watertight and m.volume > 0 for _, m in objs)
        checks.append(V.check("Export", f"{fn}: re-read", ok, len(objs),
                              f"{len(objs)} objects / {items} build items, all watertight: {all(m.is_watertight for _, m in objs)}"))
    for n in ("pad", "core", "nose"):
        solids, vol = X.reread_step(os.path.join(out, "models", "step", NAMES[n] + ".step"))
        dv = abs(vol - breps[n].volume) / breps[n].volume * 100
        checks.append(V.check("Export", f"{NAMES[n]}.step: re-imported", len(solids) == 1 and dv < 0.01, round(dv, 4),
                              f"{len(solids)} solid, volume {vol / 1000:.3f} cm3 (exact {breps[n].volume / 1000:.3f})"))
    solids, vol = X.reread_step(os.path.join(out, "models", "step", "SH05_Assembly.step"))
    checks.append(V.check("Export", "SH05_Assembly.step: re-imported", len(solids) == 3, len(solids),
                          f"{len(solids)} solids, total {vol / 1000:.2f} cm3"))

    # ------------------------------------------------------------------ printability
    log("printability: overhangs, walls, build volume ...")
    data["overhangs"] = {}
    for n in ("pad", "core", "nose"):
        c, regs = V.overhang_check(n, g[n])
        checks.append(c)
        data["overhangs"][n] = regs
    if not args.quick:
        data["thin"] = {}
        for n in ("pad", "core", "nose"):
            c, hits = V.thin_check(n, g[n])
            checks.append(c)
            data["thin"][n] = hits
    data["bbox"] = {}
    for n in ("pad", "core", "nose"):
        ext = prn[n].extents
        data["bbox"][n] = [round(float(v), 1) for v in ext]
        fits = {}
        for pr, vol in P.PRINTERS.items():
            fits[pr] = all(a <= b for a, b in zip(sorted(ext[:2]), sorted(vol[:2]))) and ext[2] <= vol[2]
        data["bbox"][n + "_fits"] = fits
        checks.append(V.check("Printability", f"{n}: fits the Bambu Lab H2C build volume", fits["Bambu Lab H2C"],
                              " x ".join(f"{v:.1f}" for v in ext),
                              "; ".join(f"{k}: {'yes' if v else 'NO'}" for k, v in fits.items())))
    zmin = {n: float(prn[n].bounds[0, 2]) for n in prn}
    checks.append(V.check("Printability", "every part sits on the bed (min z = 0)", all(abs(v) < 1e-6 for v in zmin.values()),
                          0.0, ", ".join(f"{k} {v:.3f}" for k, v in zmin.items())))

    # ------------------------------------------------------------------ joints
    log("joints ...")
    jnum = joint_numbers(ninfo)
    data["joints"] = dict(pad=jp, nose=jn, numbers=jnum)
    for lab, j, key in (("pad -> core", jp, "pad"), ("nose -> core", jn, "nose")):
        nm = jnum[key]
        theory = 2 * P.THREAD_CLEAR_A / P.THREAD_P * 360
        checks.append(V.check("Threads", f"{lab}: seats without interference", j["ok"] and j["window"] > 20,
                              round(j["window"], 1),
                              f"free rotation window at the seated height {j['window']:.1f} deg (theory for "
                              f"{P.THREAD_CLEAR_A} mm axial clearance per flank: {theory:.0f} deg); part set to {j['theta']:.1f} deg"))
        if j.get("path"):
            worst = max(v for _, v in j["path"])
            checks.append(V.check("Threads", f"{lab}: screws out along the helix without collision", worst < 1e-3,
                                  round(worst, 5), f"{len(j['path'])} positions, 0.5 mm apart over {j['path'][-1][0]:.1f} mm "
                                  f"of travel; largest overlap {worst:.5f} mm3; unscrews {'counter-clockwise' if j['sign'] > 0 else 'clockwise'} seen from the male end"))
        if j.get("thread_gap") is not None:
            checks.append(V.check("Threads", f"{lab}: smallest gap between the threads", j["thread_gap"] > 0.15,
                                  round(j["thread_gap"], 3), f"{j['thread_gap']:.3f} mm with the ridge centred (design: "
                                  f"{P.THREAD_CLEAR_R} radial, {P.THREAD_CLEAR_A} axial = "
                                  f"{P.THREAD_CLEAR_A * math.sqrt(0.5):.2f} normal to the 45 deg flanks)"))
        checks.append(V.check("Threads", f"{lab}: thread engagement", nm["engaged"] / P.THREAD_P >= 2.0,
                              round(nm["engaged"], 2), f"{nm['engaged']:.1f} mm = {nm['engaged'] / P.THREAD_P:.1f} turns "
                              f"(incl. fade ends); spigot end gap {nm['end_gap']:.2f} mm, so the shoulder seats first"))
    # whole parts, seated and phased
    for a, b, lab, lift in (("pad", "core", "pad / core", -0.05), ("nose", "core", "nose / core", 0.05)):
        ov = (V.to_manifold(shifted(g[a], lift)) ^ V.to_manifold(g[b])).volume()
        ov0 = (V.to_manifold(g[a]) ^ V.to_manifold(g[b])).volume()
        checks.append(V.check("Threads", f"{lab}: assembled, whole parts", ov < 1e-3, round(ov, 5),
                              f"overlap {ov:.5f} mm3 with the shoulder lifted 0.05 mm ({ov0:.4f} mm3 resting on it: "
                              "faces touching, nothing passes through)"))

    # ------------------------------------------------------------------ headphones
    log("headphones S / M / L ...")
    stand_parts = dict(pad=g["pad"], core=g["core"], nose=g["nose"])
    hp, (sx, sz) = V.headphone_fit(g["core"], stand_parts)
    data["headphones"] = hp
    data["saddle"] = dict(x=sx.tolist(), z=sz.tolist())
    z_lip = float(np.nanmax(sz))
    for h in hp:
        lip = z_lip - h["zs"]
        ok = h["min_gap"] >= 3.0 and h["xb"] < P.PAD_D / 2 - P.BED_CHAMFER and lip >= 5.0
        checks.append(V.check("Headphones", f"{h['size']}: hangs clear of the stand", ok, round(h["min_gap"], 1),
                              f"band rests at x {h['band_from']:.0f}-{h['band_to']:.0f} mm (centre {h['xb']:.1f}, inside the "
                              f"{P.PAD_D / 2 - P.BED_CHAMFER:.1f} mm pad edge), band top {h['zs']:.1f} mm above the desk; "
                              f"closest part {min(h['gaps'], key=lambda k: h['gaps'][k] if not k.startswith('band') else 1e9)} "
                              f"{h['min_gap']:.1f} mm from the stand; cups {h['cup_bottom']:.0f} mm above the desk; "
                              f"lip rises {lip:.1f} mm above the band rest"))

    # ------------------------------------------------------------------ mass, stability
    log("mass and stability ...")
    mass = {}
    for n in ("pad", "core", "nose"):
        m_g, com, det = V.print_mass(g[n], INFILL[n], WALLS_MM)
        mass[n] = dict(g=m_g, com=com.tolist(), infill=INFILL[n], **det)
    total_g = sum(v["g"] for v in mass.values())
    data["mass"] = mass
    r_edge = P.PAD_D / 2 - P.BED_CHAMFER
    mc = [(mass[n]["g"] / 1000, mass[n]["com"]) for n in mass]
    com_x = sum(m * c[0] for m, c in mc) / sum(m for m, _ in mc)
    hM = [h for h in hp if h["size"].startswith("M")][0]
    hL = [h for h in hp if h["size"].startswith("L")][0]
    stab = {}
    for lab, extra in (("empty", []), ("M headphones", [(hM["mass"], (hM["xb"], 0, hM["zs"] - 80))]),
                       ("L headphones", [(hL["mass"], (hL["xb"], 0, hL["zs"] - 90))])):
        allm = mc + extra
        row = {}
        for dname, d in (("toward the hook (+x)", (1, 0)), ("away from the hook (-x)", (-1, 0)), ("sideways (y)", (0, 1))):
            f_hook, _ = V.tip_force(allm, r_edge, hL["zs"], d)
            f_tip, dist = V.tip_force(allm, r_edge, ninfo["tip"], d)
            row[dname] = dict(at_saddle_N=f_hook, at_nose_N=f_tip, lever_mm=dist)
        stab[lab] = row
    data["stability"] = stab
    loaded_x = (sum(m * c[0] for m, c in mc) + hL["mass"] * hL["xb"]) / (sum(m for m, _ in mc) + hL["mass"])
    checks.append(V.check("Stability", "headphone weight alone can never tip it", hL["xb"] < r_edge and loaded_x < r_edge,
                          round(r_edge - max(h["xb"] for h in hp), 1),
                          f"headband rests {max(h['xb'] for h in hp):.1f} mm from the axis at most; the pad's edge is at "
                          f"{r_edge:.1f} mm, so any weight on the saddle stays inside the base. Stand centre of mass "
                          f"{com_x:+.1f} mm from the axis (estimated {total_g:.0f} g printed)"))
    f_min = min(v["at_saddle_N"] for v in stab["empty"].values())
    checks.append(V.check("Stability", "sideways push needed to tip it, empty, at saddle height", None, round(f_min, 2),
                          f"{f_min:.2f} N (~{f_min / G_ * 1000:.0f} g-force) at {hL['zs']:.0f} mm; with M headphones "
                          f"{min(v['at_saddle_N'] for v in stab['M headphones'].values()):.2f} N. Estimate: depends on printed mass"))

    # ------------------------------------------------------------------ strength (hand calculations)
    log("strength hand calcs ...")
    x_load = float(sx[np.argmax(np.gradient(sz) > 0.6)]) if np.any(np.gradient(sz) > 0.6) else P.HOOK_BEND_X
    data["x_load"] = x_load
    strength = []
    segs, sinfo = GM.spine_outline()
    for xs in (P.R + 8.0, P.HOOK_BEND_X - 5.0):
        sec = V.arm_section(g["core"], xs)
        polys = [pg for pg in (sec.geoms if hasattr(sec, "geoms") else [sec]) if pg.centroid.y > sinfo["waist_z"] - 5]
        from shapely.ops import unary_union
        arm = unary_union(polys)
        A_s, zc, I_s = V.section_props(arm)
        ring = arm.difference(arm.buffer(-WALLS_MM))
        A_w, zc_w, I_w = V.section_props(ring)
        zmin_, zmax_ = arm.bounds[1], arm.bounds[3]
        cmax = max(zmax_ - zc, zc - zmin_)
        M = DESIGN_LOAD_N * (x_load - xs)
        strength.append(dict(where=f"arm + rib at x = {xs:.0f} mm", M=M, depth=zmax_ - zmin_, A=A_s, I=I_s,
                             sigma_solid=M * cmax / I_s, sigma_walls=M * cmax / I_w, limit=PLA_INPLANE_MPA,
                             note="stress along the arm, in the plane of the layers"))
    D, t = P.BODY_D, WALLS_MM
    I_ring = math.pi / 64 * (D ** 4 - (D - 2 * t) ** 4)
    M_b = DESIGN_LOAD_N * x_load
    strength.append(dict(where="body tube below the rib (walls only, rib ignored)", M=M_b, depth=D, A=None, I=I_ring,
                         sigma_solid=None, sigma_walls=M_b * D / 2 / I_ring, limit=PLA_INTERLAYER_MPA,
                         note="vertical stress: pulls layers apart"))
    r_piv = P.BELL_R - P.BED_CHAMFER
    T = M_b / r_piv
    A_sp = math.pi * (P.THREAD_MALE_ROOT_R ** 2 - (P.THREAD_MALE_ROOT_R - t) ** 2)
    strength.append(dict(where="pad spigot root in tension (walls only, pivot on the bell edge)", M=M_b, depth=None,
                         A=A_sp, I=None, sigma_solid=None, sigma_walls=T / A_sp, limit=PLA_INTERLAYER_MPA,
                         note=f"tension {T:.0f} N across layers; ignores the fin foot under the hook, which helps"))
    A_thr = math.pi * 2 * (P.THREAD_MALE_ROOT_R + P.THREAD_DEPTH / 2) * jnum["pad"]["engaged"] * 0.5
    strength.append(dict(where="pad thread ridges in shear", M=None, depth=None, A=A_thr, I=None, sigma_solid=None,
                         sigma_walls=T / A_thr, limit=PLA_INTERLAYER_MPA, note="half the engaged cylinder carries the shear"))
    data["strength"] = strength
    worst_sf = min(s["limit"] / s["sigma_walls"] for s in strength)
    checks.append(V.check("Strength", f"{DESIGN_LOAD_N:.0f} N on the saddle's outer end (hand calc, walls only)", worst_sf > 4,
                          round(worst_sf, 1), "lowest margin " + f"{worst_sf:.0f}x against assumed PLA strength "
                          f"({PLA_INPLANE_MPA:.0f} MPa in-plane, {PLA_INTERLAYER_MPA:.0f} MPa between layers); "
                          f"load at x {x_load:.0f} mm. Prediction only"))

    # ------------------------------------------------------------------ summary numbers
    full = asm.bounds
    data["summary"] = dict(
        height=float(full[1, 2]), footprint=[float(v) for v in (full[1, :2] - full[0, :2])],
        saddle_top=float(P.PAD_H + P.HOOK_SADDLE_Z), saddle_w=P.HOOK_W, reach=float(g["core"].bounds[1, 0] - P.R),
        mass_g=total_g, solid_cm3={n: float(breps[n].volume / 1000) for n in breps},
        ext_cm3={n: float(mass[n]["shell_cm3"] + mass[n]["inner_cm3"] * mass[n]["infill"]) for n in mass},
        time_h=[sum(mass[n]["g"] for n in mass) / P.PLA_DENSITY * 1000 / r / 3600 for r in VOL_RATE[::-1]],
        theta=dict(pad=th_p, nose=th_n), build_s=time.time() - t0)
    data["files"] = files
    data["checks"] = checks

    from sh.report import write_report
    write_report(os.path.join(out, "models"), checks, data)
    n_ok = sum(1 for c in checks if c["ok"] is True)
    n_bad = sum(1 for c in checks if c["ok"] is False)
    log(f"\n{n_ok} checks pass, {n_bad} fail, {sum(1 for c in checks if c['ok'] is None)} info "
        f"({time.time() - t0:.0f} s)")
    for c in checks:
        if c["ok"] is False:
            log("  FAIL:", c["group"], "|", c["name"], "|", c["detail"])

    if args.blend or args.render:
        from sh import studio
        studio.build_project(out, g, ninfo, hp, coupon_meshes=co_m, prn=prn, render=args.render)
    return 0 if n_bad == 0 else 1


G_ = 9.81

if __name__ == "__main__":
    sys.exit(main())
