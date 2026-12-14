#!/usr/bin/env python3
"""SR10: 1/10 AWD brushless speed-run car. One command builds, checks and exports everything.

    python sr10.py                 # full run: every check, every export, renders
    python sr10.py --no-render     # skip the Blender renders
    python sr10.py --quick         # skip the steering sweep and support simulation (fast iteration)

Outputs
    models/stl/PAHT-CF/M<n>_<PART>.stl  structural parts, already in print orientation (face down, z = 0)
    models/stl/TPU-95A/M<n>_<PART>.stl  bumpers and splitter
    models/motor_plate_option/        DXF + STEP of the optional 3 mm aluminium motor plate and its printed carrier
    models/3mf/plateNN_<material>.3mf every printed copy packed onto 256 x 256 plates
    models/SR10_assembly_*.glb        the whole car, every part and purchased item at its assembled position
    models/validation.json            every number the checks measured
    models/SR10_validation_report.md  the same, readable
    BOM.md                            screws (exact lengths), nuts, bearings, bought parts, print faces
    renders/*.png                     Cycles renders (sanity check only; the checks are the evidence)
"""

import argparse
import datetime
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from sr import analysis as N          # noqa: E402
from sr import assemble as A          # noqa: E402
from sr import checks as C            # noqa: E402
from sr import export as X            # noqa: E402
from sr import params as K            # noqa: E402
from sr import geo as G               # noqa: E402
from sr import kin                    # noqa: E402
from sr import report                 # noqa: E402
from sr import sim                    # noqa: E402

MODELS = os.path.join(HERE, "models")
RENDERS = os.path.join(HERE, "renders")

# The one accepted deviation from the 3.0 mm hole-wall rule, with the reason. Measured, never assumed:
# the check still reports the real value and fails if it drops below `floor`.
WALL_EXCEPTIONS = {
    ("CH_F", "Servo to towers"): dict(
        floor=2.5,
        reason="The servo's ear holes are 4.75 mm from its case, so the 4.0 mm heat-set insert pocket in the tower "
               "can have at most 2.75 mm of tower between it and the case; 0.2 mm is kept as case clearance. Every "
               "other side of these pockets has >= 3.0 mm (the insert maker's minimum is 1.8 mm), and the screw "
               "clamps the ear down onto the tower top, so the thin side carries no bearing load."),
}

REG_EXCEPTIONS = {("CH_F", "servo tower insert"): ("CH_F", "Servo to towers")}   # the same four pockets, as registered

STEER_SWEEP = (10.0, 20.0, 25.0, K.STEER_MAX)
TRAVEL_SWEEP = (-K.DROOP, -K.DROOP / 2, 0.0, K.BUMP / 2, K.BUMP)
SERVO_LIMIT = 45.0          # deg each way: what a standard servo gives on a normal radio end point
TOGGLE_MIN = 30.0           # deg: the tie rod must stay at least this far from in line with the knuckle arm
STEER_BODIES = ("KN_FL", "KN_FR", "BC_L", "BC_R", "DL", "HORN")


def log(msg):
    print(msg, flush=True)


def _steer_moving(it):
    return any(b in it.body for b in STEER_BODIES)


# ------------------------------------------------------------------------------------------ checks
def run_collisions(car, corners, quick):
    out = []
    for i, ps in enumerate(A.poses()):
        t = time.time()
        B, info = A.body_transforms(corners, ps)
        items = A.place(car, corners, ps, B)
        if i == 0:
            only = None
        elif ps.pinion != A.hardware.STATIC_PINION:
            only = lambda a, b: a.pinion_dep or b.pinion_dep          # noqa: E731
        else:
            only = lambda a, b: a.moving or b.moving                  # noqa: E731
        hits, tight, n = C.collisions(items, only=only)
        out.append(dict(pose=ps.name, note=ps.note, tested=n, items=len(items), hits=hits,
                        delta_FL=info["FL"].get("delta", 0.0), delta_FR=info["FR"].get("delta", 0.0),
                        servo=info["psi"], seconds=round(time.time() - t, 1)))
        log(f"  [{ps.name:24s}] {len(items)} items, {n:4d} pairs tested, {len(hits)} overlaps ({time.time() - t:.0f}s)")
        for h in hits:
            log(f"      OVERLAP {h['a']} x {h['b']}: {h['vol']:.2f} mm3 at {h['box']}")
    sweep = []
    if not quick:
        only = lambda a, b: _steer_moving(a) or _steer_moving(b)     # noqa: E731
        for tr in TRAVEL_SWEEP:
            for s in STEER_SWEEP:
                for sgn in (1, -1):
                    ps = A.Pose(f"steer {sgn * s:+.0f} travel {tr:+.0f}", {c: tr for c in A.kin.CORNERS}, sgn * s)
                    B, info = A.body_transforms(corners, ps)
                    items = A.place(car, corners, ps, B)
                    hits, _, n = C.collisions(items, only=only)
                    side = "FL" if sgn > 0 else "FR"
                    trv = {c: tr for c in A.kin.CORNERS}
                    lo = kin.pose(corners, travel=trv, phi=info["phi"] - 0.5)[1]
                    hi = kin.pose(corners, travel=trv, phi=info["phi"] + 0.5)[1]
                    dpsi = hi["psi"] - lo["psi"]
                    gain = (hi[side]["delta"] - lo[side]["delta"]) / dpsi if abs(dpsi) > 1e-6 else 0.0
                    sweep.append(dict(steer=sgn * s, travel=tr, tested=n, hits=hits, servo=info["psi"], phi=info["phi"],
                                      reached=info[side]["delta"], gain=gain,
                                      t_in=kin.transmission(corners, B, side[1]),
                                      t_out=kin.transmission(corners, B, "R" if side[1] == "L" else "L"),
                                      delta_FL=info["FL"]["delta"], delta_FR=info["FR"]["delta"]))
                    for h in hits:
                        log(f"      SWEEP OVERLAP {ps.name}: {h['a']} x {h['b']} {h['vol']:.2f} mm3")
        log(f"  steering sweep: {len(sweep)} poses, {sum(len(s['hits']) for s in sweep)} overlaps")
    return out, sweep


def run_alu(car, static, quick):
    """The optional 3 mm aluminium motor plate: swap the printed mount for the carrier + plate + 3 screws."""
    v = car.data["alu_variant"]
    p = v["mount"]
    items = [it for it in static if it.name != "MOTOR_MOUNT"]
    assert len(items) == len(static) - 1
    new = [A.Item("MOTOR_MOUNT_AL", "part", p.shape, "", "CHASSIS", p.key, p.material),
           A.Item("Alu motor plate 3 mm", "part", v["plate"], "", "CHASSIS", "ALU_PLATE", "alu")]
    for i, (pt, d) in enumerate(v["screws"]):
        a, d = np.array(pt), np.array(d)
        cyl = G.cyl(a, a + 8.0 * d, 1.5, 24)
        new.append(A.Item(f"Alu plate screw {i} (M3x8 countersunk)", "fast", cyl, "", "CHASSIS", "M3", "screw"))
    names = {n.name for n in new}
    hits, _, n = C.collisions(items + new, only=lambda a, b: a.name in names or b.name in names)
    ws = [C.hole_wall(p.shape, h) for h in p.holes]
    bad = [dict(hole=w.label, bore=w.bore_min) for w in ws
           if w.bore_min < K.WALL_MIN - 1e-6 or w.breach or w.missing or w.stations == 0]
    bed = C.bed_fit(p)
    bed.pop("volume", None)
    sup = None
    if not quick:
        s = C.support_check(p)
        sup = round(sum(f["unsupported"] for f in s["features"]), 1)
    return dict(tested=n, hits=hits, wall_min=min(w.bore_min for w in ws), bad=bad, bed=bed, support_mm3=sup,
                plate_mm3=float(v["plate"].volume()), plate_g=float(v["plate"].volume()) * 2.70e-3)


def run_sim(car, corners):
    return dict(torsion=sim.torsion_table(), arms=sim.arm_loads(car, corners), drive=sim.drivetrain(),
                cvd=sim.cvd_angles(corners, A.poses()),
                constants=dict(E_dry=sim.E_PAHT, E_wet=sim.E_PAHT_WET, sigma_dry=sim.SIGMA_XY, sigma_wet=sim.SIGMA_XY_WET,
                               tyre_rate=sim.TYRE_RATE, bump_h=sim.BUMP_H, screw_yield=sim.SCREW_YIELD))


def run_tight(car, corners):
    """Clearances under 0.3 mm between parts that move relative to each other (static pose)."""
    items = A.place(car, corners, A.poses()[0])
    _, tight, _ = C.collisions(items, only=lambda a, b: (a.moving or b.moving) and a.body != b.body, gaps=True)
    return tight


def run_walls(car, items):
    reg = C.walls(car)
    bad, per_part, reg_exc = [], {}, []
    for w in reg:
        per_part[w.part] = min(per_part.get(w.part, math.inf), w.bore_min)
        fail = (w.bore_min < K.WALL_MIN - 1e-6 or w.breach or w.missing or w.stations == 0
                or w.pocket_min < K.POCKET_WALL_MIN - 1e-6)
        ex = REG_EXCEPTIONS.get((w.part, w.label))
        row = dict(part=w.part, hole=w.label, bore=w.bore_min, pocket=w.pocket_min, breach=w.breach,
                   missing=w.missing, at=list(w.where))
        if fail and ex and not w.breach and not w.missing and w.stations and w.bore_min >= WALL_EXCEPTIONS[ex]["floor"]:
            reg_exc.append(row)
        elif fail:
            bad.append(row)
    fw = C.fastener_walls(car, items)
    rows, fbad, exc, open_seats = [], [], [], []
    for r in fw:
        def v(z, attr):
            w = r.get(z)
            return math.inf if w is None else getattr(w, attr)
        b = r.get("bore") or r.get("insert")
        bore = min(v("bore", "bore_min"), v("bore", "pocket_min"), v("insert", "bore_min"), v("insert", "pocket_min"))
        for z in ("bore", "insert"):
            if r.get(z) is not None and (r[z].breach or r[z].missing):
                b = r[z]
        opened = [z for z in ("head", "nut") if r.get(z) is not None and r[z].breach]
        # an open seat (head or nut recess open on one side for tool access) has no wall to measure
        seat = min([min(v(z, "bore_min"), v(z, "pocket_min")) for z in ("head", "nut") if z not in opened] or [math.inf])
        joint = r["fastener"].split(" (")[0]
        base = joint
        for c in (" FL", " FR", " RL", " RR", " L", " R"):
            if base.endswith(c):
                base = base[: -len(c)]
        row = dict(part=r["part"], key=r["key"], fastener=r["fastener"], bore=bore, seat=seat, open=opened,
                   breach=bool(b is not None and b.breach), missing=bool(b is not None and b.missing))
        rows.append(row)
        ex = WALL_EXCEPTIONS.get((r["key"], base))
        bore_bad = b is not None and (bore < K.WALL_MIN - 1e-6 or b.breach or b.missing)
        if bore_bad and ex and not b.breach and not b.missing and bore >= ex["floor"]:
            exc.append(dict(row, reason=ex["reason"]))
        elif bore_bad or seat < K.POCKET_WALL_MIN - 1e-6:
            fbad.append(row)
        if opened:
            open_seats.append(row)
    seat_min = {}
    bore_min = {}
    for r in rows:
        seat_min[r["key"]] = min(seat_min.get(r["key"], math.inf), r["seat"])
        bore_min[r["key"]] = min(bore_min.get(r["key"], math.inf), r["bore"])
    return dict(holes=len(reg), bad=bad, reg_exceptions=reg_exc, per_part=per_part, pairs=len(rows), fbad=fbad, exceptions=exc,
                open_seats=open_seats, seat_min=seat_min, bore_min=bore_min, rows=rows)


def run_print(car, quick):
    bed, sup = [], []
    for p in car.parts.values():
        b = C.bed_fit(p)
        b.pop("volume", None)
        bed.append(b)
        if not quick:
            t = time.time()
            s = C.support_check(p)
            tot = sum(f["unsupported"] for f in s["features"])
            sup.append(dict(key=p.key, support_mm3=round(tot, 1), max_bridge=s["max_bridge"], first_layer=s["first_layer"],
                            features=sorted(s["features"], key=lambda f: -f["unsupported"])[:6]))
            log(f"  support {p.key:12s} {tot:6.1f} mm3, longest bridge {s['max_bridge']:4.1f} mm ({time.time() - t:.0f}s)")
    return bed, sup


# ------------------------------------------------------------------------------------------ exports
def verify_files(car, stl_paths, plates):
    import trimesh
    out = []
    lim_lo, lim_hi = K.BED_MARGIN - 0.01, K.BED[0] - K.BED_MARGIN + 0.01
    for p in car.parts.values():
        path = os.path.join(MODELS, "stl", X.stl_name(p))
        m = trimesh.load(path, force="mesh")
        vol = C.print_shape(p).volume()
        ok = bool(m.is_watertight and abs(m.volume - vol) <= 1e-3 * vol + 0.01 and abs(m.bounds[0][2]) < 1e-3
                  and max(m.extents[:2]) <= K.BED[0] - 2 * K.BED_MARGIN + 1e-6)
        out.append(dict(file=os.path.relpath(path, HERE), watertight=bool(m.is_watertight), volume=round(float(m.volume), 1),
                        model_volume=round(vol, 1), zmin=round(float(m.bounds[0][2]), 4),
                        extents=[round(float(e), 1) for e in m.extents], bytes=os.path.getsize(path), ok=ok))
    pl = []
    for path, mat, names in plates:
        sc = trimesh.load(path)
        geoms = sc.dump() if hasattr(sc, "dump") else [sc]
        b = np.array([g.bounds for g in geoms])
        lo, hi = b[:, 0].min(axis=0), b[:, 1].max(axis=0)
        inside = bool(lo[0] >= lim_lo and lo[1] >= lim_lo and hi[0] <= lim_hi and hi[1] <= lim_hi and abs(lo[2]) < 1e-3)
        water = all(g.is_watertight for g in geoms)
        pl.append(dict(file=os.path.relpath(path, HERE), material=mat, objects=len(geoms), names=names,
                       xy_min=[round(float(x), 1) for x in lo[:2]], xy_max=[round(float(x), 1) for x in hi[:2]],
                       height=round(float(hi[2]), 1), on_bed=inside, watertight=water, bytes=os.path.getsize(path),
                       ok=inside and water and len(geoms) == len(names)))
    return out, pl


def verify_plate(mp):
    """Re-read the motor-plate DXF / STEP / STLs from disk."""
    import ezdxf
    import trimesh
    doc = ezdxf.readfile(mp["dxf"])
    kinds = {}
    for e in doc.modelspace():
        kinds[e.dxftype()] = kinds.get(e.dxftype(), 0) + 1
    step_ok = abs(mp["step_volume"] - mp["model_volume"]) <= 2e-3 * mp["model_volume"]
    stls = {}
    for k in ("stl_plate", "stl_mount"):
        m = trimesh.load(mp[k], force="mesh")
        stls[k] = dict(file=os.path.relpath(mp[k], HERE), watertight=bool(m.is_watertight),
                       extents=[round(float(e), 1) for e in m.extents])
    ok = bool(step_ok and kinds.get("CIRCLE", 0) >= 4 and kinds.get("ARC", 0) >= 6 and all(s["watertight"] for s in stls.values())
              and os.path.getsize(mp["step"]) > 1000)
    return dict(dxf=os.path.relpath(mp["dxf"], HERE), step=os.path.relpath(mp["step"], HERE), entities=kinds,
                step_volume=mp["step_volume"], model_volume=mp["model_volume"], stls=stls, ok=ok)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    os.makedirs(MODELS, exist_ok=True)

    log("SR10: building the car")
    car, corners = A.build_car()
    static = A.place(car, corners, A.poses()[0])
    log(f"  {len(car.parts)} printed designs ({sum(p.qty for p in car.parts.values())} printed parts), "
        f"{len(car.hw)} purchased envelopes, {len(car.two)} links, {len(car.fast)} fasteners, {len(static)} items placed")

    R = dict(generated=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
             quick=args.quick)
    R["counts"] = dict(designs=len(car.parts), printed=sum(p.qty for p in car.parts.values()), hw=len(car.hw),
                       links=len(car.two), fasteners=len(car.fast), items=len(static))

    log("Collisions: every pose")
    R["collisions"], R["sweep"] = run_collisions(car, corners, args.quick)
    log("Tight clearances (< 0.3 mm, moving pairs, static)")
    R["tight"] = run_tight(car, corners)
    log(f"  {len(R['tight'])} pairs under 0.3 mm")

    log("Hole walls: registered holes and every fastener through every part")
    t = time.time()
    R["walls"] = run_walls(car, static)
    w = R["walls"]
    log(f"  {w['holes']} registered holes, {len(w['bad'])} below rule; {w['pairs']} fastener x part pairs, "
        f"{len(w['fbad'])} below rule, {len(w['exceptions'])} documented exceptions ({time.time() - t:.0f}s)")

    log("Bed fit and support simulation")
    R["bed"], R["support"] = run_print(car, args.quick)

    log("Optional aluminium motor plate variant")
    R["alu"] = run_alu(car, static, args.quick)
    log(f"  {R['alu']['tested']} pairs tested, {len(R['alu']['hits'])} overlaps, thinnest wall {R['alu']['wall_min']:.2f} mm, "
        f"support {R['alu']['support_mm3']} mm3")
    for h in R["alu"]["hits"]:
        log(f"      ALU OVERLAP {h['a']} x {h['b']}: {h['vol']:.2f} mm3")

    log("Simulation: torsion, bump loads, drivetrain")
    R["sim"] = run_sim(car, corners)

    log("Kinematics, gearing, hardware")
    R["kin"] = dict(susp=N.suspension_table(corners), bump=N.bump_steer(corners), links=N.link_lengths(corners),
                    cvd=N.cvd_range(corners, A.poses()))
    R["kin"]["steer"], R["kin"]["right"] = N.steering_table(corners)
    R["gears"] = N.gear_table()
    R["fasteners"] = N.fastener_rows(car)
    R["screw_totals"] = N.screw_totals(car)
    R["nut_totals"] = N.nut_totals(car)
    R["hw_counts"] = N.hw_counts(car)
    R["mass"] = N.mass(car)
    R["centre_shaft"] = car.data.get("centre_shaft_len")

    log("Exporting")
    import shutil
    for d in ("stl", "motor_plate_option"):
        shutil.rmtree(os.path.join(MODELS, d), ignore_errors=True)
    stl = X.export_stls(car, os.path.join(MODELS, "stl"))
    mp = X.export_motor_plate(car, os.path.join(MODELS, "motor_plate_option"))
    plates = X.export_plates(car, os.path.join(MODELS, "3mf"))
    glb = []
    for ps in (A.poses()[0], A.poses()[5]):
        items = A.place(car, corners, ps)
        nm = "static" if ps.name == "static" else ps.name.replace(" + ", "_").replace(" ", "_")
        path = os.path.join(MODELS, f"SR10_assembly_{nm}.glb")
        X.export_assembly(items, car, path)
        glb.append(os.path.relpath(path, HERE))
    R["files"] = dict(stl=[os.path.relpath(p, HERE) for p in stl], glb=glb)
    R["files"]["stl_check"], R["files"]["plates"] = verify_files(car, stl, plates)
    R["files"]["motor_plate"] = verify_plate(mp)
    log(f"  {len(stl)} STLs, {len(plates)} plates, {len(glb)} assemblies; re-read: "
        f"{sum(s['ok'] for s in R['files']['stl_check'])}/{len(stl)} STLs ok, "
        f"{sum(p['ok'] for p in R['files']['plates'])}/{len(plates)} plates ok")

    R["summary"] = report.summary(R)
    R["parts"] = [dict(key=p.key, name=p.name, module=p.module, material=p.material, qty=p.qty, print_face=p.print_face,
                       notes=p.notes, stl=X.stl_name(p), instances=[i.name for i in p.instances]) for p in car.parts.values()]
    R["seconds"] = round(time.time() - t0, 0)
    with open(os.path.join(MODELS, "validation.json"), "w") as fh:
        json.dump(report.clean(R), fh, indent=1, default=report.jsonable)
    report.write_report(R, os.path.join(MODELS, "SR10_validation_report.md"))
    report.write_bom(R, car, os.path.join(HERE, "BOM.md"))
    log("Summary")
    for name, ok, detail in R["summary"]:
        log(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}")

    if not args.no_render:
        log("Rendering (Blender Cycles)")
        from sr import render
        render.render_all(car, corners, RENDERS, log)
    log(f"done in {time.time() - t0:.0f}s")
    return 0 if all(ok for _, ok, _ in R["summary"]) else 1


if __name__ == "__main__":
    sys.exit(main())
