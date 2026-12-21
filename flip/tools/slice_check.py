#!/usr/bin/env python3
"""
Slice every exported STL with PrusaSlicer, supports off, and record filament, time and any
stability warning the slicer raises. Needs `prusa-slicer` on the path. Speeds and accelerations
approximate a Bambu P1S "0.20 mm Standard" profile, so times are estimates.

    python tools/slice_check.py
"""

import concurrent.futures as cf
import json
import os
import re
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STL = os.path.join(ROOT, "models", "stl")
QTY = {"FL05_A_Base": 1, "FL05_B_Shell_x2": 2, "FL05_C_Lid_x2": 2, "FL05_D_Tray_Grid": 1, "FL05_E_Tray_Lanes": 1,
       "FL05_F_Arm_x8": 8}
WALLS = {"FL05_F": 4}
CFG = """
nozzle_diameter = 0.4
filament_diameter = 1.75
filament_density = 1.24
layer_height = 0.2
first_layer_height = 0.2
extrusion_width = 0.42
external_perimeter_extrusion_width = 0.42
perimeter_extrusion_width = 0.45
infill_extrusion_width = 0.45
solid_infill_extrusion_width = 0.42
top_infill_extrusion_width = 0.42
first_layer_extrusion_width = 0.5
top_solid_layers = 4
bottom_solid_layers = 4
fill_density = 15%
fill_pattern = grid
support_material = 0
skirts = 0
brim_type = no_brim
bed_shape = 0x0,256x0,256x256,0x256
max_print_height = 256
gcode_flavor = marlin2
machine_limits_usage = time_estimate_only
machine_max_acceleration_x = 20000
machine_max_acceleration_y = 20000
machine_max_acceleration_extruding = 20000
machine_max_acceleration_travel = 12000
machine_max_feedrate_x = 500
machine_max_feedrate_y = 500
machine_max_jerk_x = 9
machine_max_jerk_y = 9
default_acceleration = 10000
external_perimeter_acceleration = 5000
perimeter_speed = 300
external_perimeter_speed = 200
small_perimeter_speed = 100
infill_speed = 270
solid_infill_speed = 250
top_solid_infill_speed = 200
bridge_speed = 50
overhang_speed_0 = 15
gap_fill_speed = 250
travel_speed = 500
first_layer_speed = 50
filament_max_volumetric_speed = 20
slowdown_below_layer_time = 6
min_print_speed = 20
cooling = 1
"""


def job(stl):
    name = os.path.splitext(stl)[0]
    with tempfile.TemporaryDirectory() as d:
        cfg, out = os.path.join(d, "c.ini"), os.path.join(d, "o.gcode")
        with open(cfg, "w") as f:
            cfg_txt = CFG.replace("brim_type = no_brim", "brim_type = outer_only\nbrim_width = 3") if "Arm" in name else CFG
            f.write(cfg_txt + f"perimeters = {next((w for k, w in WALLS.items() if name.startswith(k)), 3)}\n")
        r = subprocess.run(["prusa-slicer", "--load", cfg, "--center", "128,128", "--export-gcode", "-o", out,
                            os.path.join(STL, stl)], capture_output=True, text=True, timeout=600)
        log = r.stdout + r.stderr
        if not os.path.exists(out):
            return name, dict(error=log[-600:])
        txt = open(out).read()
    g = float(re.search(r"filament used \[g\] = ([\d.]+)", txt).group(1))
    t = re.search(r"estimated printing time \(normal mode\) = (.*)", txt).group(1)
    mins = sum(float(v) * k for v, k in ((m, k) for u, k in (("d", 1440), ("h", 60), ("m", 1), ("s", 1 / 60))
                                         for m in re.findall(rf"(\d+){u}", t)))
    m = re.search(r"print warning:(.*?)(?=\n\d+ =>|$)", log, re.S)
    warn = " ".join(m.group(1).split()) if m else ""
    sup = txt.count(";TYPE:Support material")
    return name, dict(grams=g, minutes=round(mins, 1), layers=txt.count(";LAYER_CHANGE"), warning=warn, support_blocks=sup)


def main():
    files = sorted(f for f in os.listdir(STL) if f.endswith(".stl"))
    with cf.ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(job, files))
    tot = [sum(res[k][q] * n for k, n in QTY.items()) for q in ("grams", "minutes")]
    for k, r in res.items():
        print(k, r)
    print(f"one complete FLIP: {tot[0]:.0f} g, {tot[1] / 60:.1f} h")
    with open(os.path.join(ROOT, "models", "FL05_slicing.json"), "w") as f:
        json.dump(dict(parts=res, set_grams=round(tot[0]), set_hours=round(tot[1] / 60, 1), quantities=QTY,
                       note="PrusaSlicer 2.7, 0.2 mm layers, 3 walls (arms 4 walls and a 3 mm brim), 15 % infill, PLA, supports off, "
                            "P1S-like speeds"), f, indent=1)


if __name__ == "__main__":
    main()
