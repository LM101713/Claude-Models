"""The MakerWorld upload: one project, two named plates (SpikeRoll, SpikeRoll Keychain).   python upload.py BAMBU_STUDIO_DIR
Set up for an H2C; switch the printer in Bambu Studio for others."""
import json, os, re, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{HERE}/../spikeroll-v2")
import slicing as p  # noqa: E402

R = {"layer_height": "0.2", "sparse_infill_density": "10%"}
PLATES = (("SpikeRoll", f"{HERE}/../spikeroll-v2/models/SpikeRoll_V2.stl", R),
          ("SpikeRoll Keychain", f"{HERE}/../spikeroll-keychain/models/SpikeRoll_Keychain.stl", {**R, "top_shell_layers": "10"}))
if __name__ == "__main__":
    tmp = tempfile.mkdtemp(); a = f"{tmp}/a.json"; ch = {**p.CHANGES, "sparse_infill_density": "10%"}
    json.dump(dict(plates=[dict(plate_name=n, need_arrange=False, objects=[dict(path=f, count=1, filaments=[1], assemble_index=[i + 1], pos_x=[160.], pos_y=[160.], pos_z=[0.], print_params=k)]) for i, (n, f, k) in enumerate(PLATES)]), open(a, "w"))
    r, out = p.job(sys.argv[1], "H2C", tmp, changes=ch, stl=["--load-assemble-list", a], title="SpikeRoll")
    os.makedirs(f"{HERE}/profiles", exist_ok=True); f = f"{HERE}/profiles/SpikeRoll_MakerWorld_Upload_H2C.3mf"; p.mark(out, f, ch)
    z = zipfile.ZipFile(f); info = z.read("Metadata/slice_info.config").decode(); ms = z.read("Metadata/model_settings.config").decode()
    print("plates", re.findall(r'plater_name" value="([^"]*)', ms), "seconds", re.findall(r'prediction" value="([^"]*)', info), "grams", re.findall(r'key="weight" value="([^"]*)', info))
    print(re.findall(r'(?:sparse_infill_density|top_shell_layers)" value="[^"]*', ms), "outside", re.findall(r'outside" value="([^"]*)', info))
    for i in (1, 2): print(json.loads(z.read(f"Metadata/plate_{i}.json"))["bbox_objects"], "; FEATURE: Support" in z.read(f"Metadata/plate_{i}.gcode").decode())
