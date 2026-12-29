"""The six parts shared between two printers: three on an H2C project (for the H3C), three on an H2S project.
   python split_plates.py BAMBU_STUDIO_DIR"""
import json, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from profiles import HERE, p, paths

p.PRINTERS["H2S"] = ("Bambu Lab H2S 0.4 nozzle", "0.20mm Standard @BBL H2S", "Bambu PLA Basic @BBL H2S")
R = {"sparse_infill_density": "10%"}
F, K, V = f"{HERE}/models", f"{HERE}/../spikeroll-keychain/models/SpikeRoll_Keychain.stl", f"{HERE}/../spikeroll-v2/models/SpikeRoll_V2.stl"
PLATES = {  # file: printer, bed centre, solids expected in the fidgets, parts (file, x, y, own settings)
    "H3C_Rollers_and_Triangle": ("H2C", (160, 160), 0, [(K, -30, 35, {**R, "top_shell_layers": "10"}), (V, 30, 35, R), (f"{F}/Triangle_Fidget.stl", 0, -45, {})]),
    "H2S_Other_3_Fidgets": ("H2S", (170, 160), 37, [(f"{F}/Triangle_Fidget_Stick.stl", 0, 40, {}), (f"{F}/Pentagon_Fidget.stl", -50, -50, {}), (f"{F}/Pentagon_Fidget_Stick.stl", 50, -50, {})])}


def go(name):
    key, (cx, cy), solids, parts = PLATES[name]; tmp = tempfile.mkdtemp(); a = f"{tmp}/a.json"
    objs = [dict(path=f, count=1, filaments=[1], assemble_index=[i + 1], pos_x=[cx + x], pos_y=[cy + y], pos_z=[0.], print_params=dict(layer_height="0.2", **k)) for i, (f, x, y, k) in enumerate(parts)]
    json.dump(dict(plates=[dict(plate_name=name, need_arrange=False, objects=objs)]), open(a, "w"))
    r, out = p.job(sys.argv[1], key, tmp, stl=["--load-assemble-list", a], title=name)
    f = f"{HERE}/profiles/{name}.3mf"; p.mark(out, f); d = p.read(f); z = zipfile.ZipFile(f); g = z.read("Metadata/plate_1.gcode").decode()
    c = json.loads(z.read("Metadata/project_settings.config")); s = z.read("Metadata/model_settings.config").decode()
    return (name, d["minutes"], d["grams"], d["warnings"], {k: f"; FEATURE: {k}" in g for k in ("Brim", "Support", "Prime tower")},
            {k: c.get(k) for k in ("printer_settings_id", "filament_settings_id", "curr_bed_type", "layer_height", "wall_loops", "top_shell_layers", "sparse_infill_density", "brim_type", "enable_support")},
            [l.strip() for l in s.splitlines() if "sparse_infill_density" in l or "top_shell_layers" in l],
            [o["bbox"] for o in json.loads(z.read("Metadata/plate_1.json"))["bbox_objects"]], paths((f, solids, 14.)) if solids else "")


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(go, PLATES): print(*r, sep="\n  ")
