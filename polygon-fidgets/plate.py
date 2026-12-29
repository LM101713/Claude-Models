"""All four fidgets on one plate, as an H2C project (switch the printer in Bambu Studio for others).   python plate.py BAMBU_STUDIO_DIR"""
import json, os, sys, tempfile, zipfile
from profiles import HERE, p, paths

AT = {"Triangle_Fidget": (-50, -46), "Triangle_Fidget_Stick": (-50, 46), "Pentagon_Fidget": (50, -46), "Pentagon_Fidget_Stick": (50, 46)}
if __name__ == "__main__":
    tmp = tempfile.mkdtemp(); a = f"{tmp}/a.json"
    objs = [dict(path=f"{HERE}/models/{n}.stl", count=1, filaments=[1], assemble_index=[i + 1], pos_x=[160 + x], pos_y=[160 + y], pos_z=[0.], print_params=dict(layer_height="0.2")) for i, (n, (x, y)) in enumerate(AT.items())]
    json.dump(dict(plates=[dict(plate_name="Fidgets", need_arrange=False, objects=objs)]), open(a, "w"))
    r, out = p.job(sys.argv[1], "H2C", tmp, stl=["--load-assemble-list", a], title="Fidgets")
    f = f"{HERE}/profiles/All_4_Fidgets_H2C.3mf"; p.mark(out, f); d = p.read(f); g = zipfile.ZipFile(f).read("Metadata/plate_1.gcode").decode()
    print(d["minutes"], "min", d["grams"], "g", {k: f"; FEATURE: {k}" in g for k in ("Brim", "Support", "Prime tower")}, d["warnings"], paths((f, 48, 14.)))
