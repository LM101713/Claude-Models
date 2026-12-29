"""
Combined plates, H2C projects (switch the printer in Bambu Studio for others):
Plate_1_Tests = SpikeRoll test plate + ring gap test, Plate_2_Rollers = the three full rollers.

    python plates.py BAMBU_STUDIO_DIR
"""
import json, os, re, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import trimesh

from testplate import HERE, PIECES, ROOT
import importlib.util
spec = importlib.util.spec_from_file_location("slicing", f"{ROOT}/spikeroll-mini/profiles.py"); p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

M = f"{HERE}/models/pieces"
# file, position from the middle of the bed, settings that differ per object
N, K = dict(layer_height="0.2", top_shell_layers="5"), dict(layer_height="0.24", top_shell_layers="8")
PLATES = {"Plate_1_Tests": [(f"{M}/{n}.stl", v[4], K if v[5] == "0.24" else N) for n, v in PIECES.items()] + [(f"{ROOT}/polygon-fidgets/models/Ring_Gap_Test.stl", (0, 48), N)],
          "Plate_2_Rollers": [(f"{ROOT}/spikeroll-v2/models/SpikeRoll_V2.stl", (-55, 0), dict(N, sparse_infill_density="10%")),
                              (f"{ROOT}/spikeroll-mini/models/SpikeRoll_Mini.stl", (0, 0), N), (f"{ROOT}/spikeroll-keychain/models/SpikeRoll_Keychain.stl", (50, 0), K)]}


def go(name):
    boxes = [trimesh.load(f).bounds[:, :2] + at for f, at, _ in PLATES[name]]
    gap = min(np.maximum(np.maximum(a[0] - b[1], b[0] - a[1]), 0).max() for i, a in enumerate(boxes) for b in boxes[:i])
    tmp = tempfile.mkdtemp(); a = f"{tmp}/a.json"
    objs = [dict(path=f, count=1, filaments=[1], assemble_index=[i + 1], pos_x=[160 + at[0]], pos_y=[160 + at[1]], pos_z=[0.], print_params=s) for i, (f, at, s) in enumerate(PLATES[name])]
    json.dump(dict(plates=[dict(plate_name=name.replace("_", " "), need_arrange=False, objects=objs)]), open(a, "w"))
    r, out = p.job(sys.argv[1], "H2C", tmp, stl=["--load-assemble-list", a], title=name.replace("_", " "))
    if not os.path.exists(out): return name, (r.stdout + r.stderr)[-900:]
    f = f"{HERE}/profiles/{name}_H2C.3mf"; p.mark(out, f); d = p.read(f); z = zipfile.ZipFile(f); g = z.read("Metadata/plate_1.gcode").decode()
    return name, dict(minutes=d["minutes"], grams=d["grams"], closest_boxes_mm=round(float(gap), 1), objects=re.findall(r'key="(?:name|layer_height|top_shell_layers|sparse_infill_density)" value="([^"]*)"', z.read("Metadata/model_settings.config").decode()),
                      support="; FEATURE: Support" in g, brim="; FEATURE: Brim" in g, prime_tower="; FEATURE: Prime tower" in g, warnings=d["warnings"])


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        for n, d in ex.map(go, PLATES): print(n, d)
