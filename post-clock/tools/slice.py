"""Slice every part (grams) and every plate (hours) with PrusaSlicer, using the speeds, widths and
accelerations of the public "0.20mm Standard @BBL H2S" profile. An independent estimate, not Bambu Studio's own number."""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from common import *

CFG = dict(printer_technology="FFF", gcode_flavor="marlin2", nozzle_diameter=0.4, filament_diameter=1.75, filament_density=DENS,
    layer_height=0.2, first_layer_height=0.2, perimeters=3, top_solid_layers=5, bottom_solid_layers=4, fill_density="15%", fill_pattern="gyroid",
    perimeter_generator="arachne", extrusion_width=0.42, external_perimeter_extrusion_width=0.42, perimeter_extrusion_width=0.45, infill_extrusion_width=0.45,
    solid_infill_extrusion_width=0.42, top_infill_extrusion_width=0.42, first_layer_extrusion_width=0.5,
    perimeter_speed=300, external_perimeter_speed=200, small_perimeter_speed="50%", infill_speed=350, solid_infill_speed=250, top_solid_infill_speed=200,
    bridge_speed=50, gap_fill_speed=250, first_layer_speed=50, travel_speed=500, max_volumetric_speed=0, filament_max_volumetric_speed=14,
    default_acceleration=10000, external_perimeter_acceleration=5000, top_solid_infill_acceleration=2000, first_layer_acceleration=500, travel_acceleration=9000,
    machine_limits_usage="time_estimate_only", machine_max_acceleration_x="20000,20000", machine_max_acceleration_y="20000,20000", machine_max_acceleration_extruding="20000,20000",
    machine_max_acceleration_travel="9000,9000", machine_max_feedrate_x="1000,1000", machine_max_feedrate_y="1000,1000", machine_max_feedrate_z="30,30", machine_max_jerk_x="9,9", machine_max_jerk_y="9,9",
    retract_length=0.8, retract_lift=0.4, cooling=1, slowdown_below_layer_time=8, fan_below_layer_time=60, min_print_speed=20, skirts=0, brim_width=0,
    temperature=215, first_layer_temperature=220, bed_temperature=60, first_layer_bed_temperature=60)


def slice_(label, mesh, bed, **over):
    d = tempfile.mkdtemp(); stl, g, ini = (os.path.join(d, x) for x in ("m.stl", "m.gcode", "c.ini"))
    mesh = mesh.copy(); mesh.apply_translation([0, 0, -mesh.bounds[0][2]]); mesh.export(stl)
    c = dict(CFG, bed_shape=f"0x0,{bed[0]}x0,{bed[0]}x{bed[1]},0x{bed[1]}", max_print_height=340, **over)
    open(ini, "w").write("\n".join(f"{k} = {v}" for k, v in c.items()))
    r = subprocess.run(["prusa-slicer", "--load", ini, "--dont-arrange", "--center", f"{bed[0]/2},{bed[1]/2}", "--threads", "1", "-g", stl, "-o", g], capture_output=True, text=True)
    if not os.path.exists(g):
        return label, dict(error=(r.stderr + r.stdout)[-400:])
    t = open(g).read()
    grams = float(re.search(r"filament used \[g\] = ([\d.]+)", t)[1]); tm = re.search(r"estimated printing time \(normal mode\) = (.*)", t)[1]
    h = sum(int(v) * {"d": 24, "h": 1, "m": 1 / 60, "s": 1 / 3600}[u] for v, u in re.findall(r"(\d+)([dhms])", tm))
    lines = (r.stdout + r.stderr).splitlines()
    i = next((i for i, l in enumerate(lines) if "print warning" in l), None); warn = [] if i is None else lines[i:i + 8]
    return label, dict(grams=round(grams, 1), hours=round(h, 2), warnings=warn)


def plate_mesh(PL):
    """One mesh per plate; the two colours of a part are fused so their shared face is not printed as skin."""
    g = {}
    for n, p in PL.items():
        g.setdefault(n if n[:2] in ("13", "14") else n[:2], []).append(placed(n, p))
    return trimesh.util.concatenate([v[0] if len(v) == 1 else trimesh.boolean.union(v, engine="manifold") for v in g.values()])


def tool_changes(PL, h=0.2):
    """Filament changes on a plate: per layer, colours present minus one, plus changes between layers."""
    spans = [(colour(n), *load(n).bounds[:, 2]) for n in PL]; top = max(s[2] for s in spans); n, last, lay = 0, None, 0
    for i in range(int(round(top / h))):
        z = (i + 0.5) * h; c = {s[0] for s in spans if s[1] < z < s[2]}
        if len(c) > 1: lay += 1
        order = sorted(c, key=lambda k: k != last); n += sum(k != last for k in order) if last else len(order) - 1
        last = order[-1]
    return n, lay


def main():
    only = sys.argv[1:]
    J = [(n, load(n), (340, 320), {}) for n in names()] + [(k, plate_mesh(PL), bed, {}) for k, (PL, bed) in PLATES.items()]
    out = os.path.join(HERE, "models/slice_estimate.json")
    old = json.load(open(out)) if only and os.path.exists(out) else {}
    J = sorted([j for j in J if not only or any(j[0].startswith(o) for o in only)], key=lambda j: -j[1].volume)
    with ThreadPoolExecutor(3) as ex:
        res = dict(old, **dict(ex.map(lambda j: slice_(j[0], j[1], j[2], **j[3]), J)))
    for k, (PL, bed) in PLATES.items():
        if k in res: res[k]["filament_changes"], res[k]["layers_with_changes"] = tool_changes(PL)
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    for k in sorted(res): print(k, res[k])


if __name__ == "__main__":
    main()
