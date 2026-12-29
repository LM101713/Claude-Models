"""Both SpikeRolls and all four fidgets on one plate, as an H2C project.   python all_plate.py BAMBU_STUDIO_DIR"""
import json, sys, tempfile, zipfile
import trimesh
from shapely.geometry import MultiPoint
from profiles import HERE, p, paths
from plate import AT

R = {"sparse_infill_density": "10%"}
OBJ = [(f"{HERE}/models/{n}.stl", x, y, {}) for n, (x, y) in AT.items()]
OBJ += [(f"{HERE}/../spikeroll-keychain/models/SpikeRoll_Keychain.stl", -122, 0, {**R, "top_shell_layers": "10"}),
        (f"{HERE}/../spikeroll-v2/models/SpikeRoll_V2.stl", 122, 0, R)]
if __name__ == "__main__":
    hull = []
    for f, x, y, _ in OBJ:
        m = trimesh.load(f); print(f.split("/")[-1], m.bounds.round(1).tolist())
        hull.append(MultiPoint(m.vertices[:, :2] + [x, y]).convex_hull)
    print("smallest space between parts", round(min(a.distance(b) for i, a in enumerate(hull) for b in hull[:i]), 1), "mm; footprint", MultiPoint([q for h in hull for q in h.exterior.coords]).bounds)
    tmp = tempfile.mkdtemp(); a = f"{tmp}/a.json"
    objs = [dict(path=f, count=1, filaments=[1], assemble_index=[i + 1], pos_x=[160 + x], pos_y=[160 + y], pos_z=[0.], print_params=dict(layer_height="0.2", **k)) for i, (f, x, y, k) in enumerate(OBJ)]
    json.dump(dict(plates=[dict(plate_name="Everything", need_arrange=False, objects=objs)]), open(a, "w"))
    r, out = p.job(sys.argv[1], "H2C", tmp, stl=["--load-assemble-list", a], title="Everything")
    f = f"{HERE}/profiles/Everything_One_Plate_H2C.3mf"; p.mark(out, f); d = p.read(f); z = zipfile.ZipFile(f); g = z.read("Metadata/plate_1.gcode").decode()
    print(d["minutes"], "min", d["grams"], "g", {k: f"; FEATURE: {k}" in g for k in ("Brim", "Support", "Prime tower")}, d["warnings"])
    s = z.read("Metadata/model_settings.config").decode()
    print([l.strip() for l in s.splitlines() if any(k in l for k in ('"name"', "sparse_infill_density", "top_shell_layers"))])
    print([l.strip() for l in z.read("Metadata/slice_info.config").decode().splitlines() if "<object " in l])
