"""
Slices the Mini with Bambu Studio's own printer, process and filament presets and saves one ready-made
project per printer in profiles/.

    python profiles.py BAMBU_STUDIO_DIR      (the folder holding bin/ and share/BambuStudio)
"""
import json, os, re, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PRINTERS = {
    "A1": ("Bambu Lab A1 0.4 nozzle", "0.20mm Standard @BBL A1", "Bambu PLA Basic @BBL A1"),
    "A1_mini": ("Bambu Lab A1 mini 0.4 nozzle", "0.20mm Standard @BBL A1M", "Bambu PLA Basic @BBL A1M"),
    "P1S": ("Bambu Lab P1S 0.4 nozzle", "0.20mm Standard @BBL X1C", "Bambu PLA Basic @BBL P1S 0.4 nozzle"),
    "H2C": ("Bambu Lab H2C 0.4 nozzle", "0.20mm Standard @BBL H2C", "Bambu PLA Basic @BBL H2C"),
}
# the only changes from Bambu's stock 0.20 mm Standard
CHANGES = {"wall_loops": "2", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",
           "enable_support": "0", "brim_type": "no_brim", "curr_bed_type": "Textured PEI Plate"}


def flat(root, kind, name):
    """A system preset with everything it inherits and includes filled in."""
    index = {}
    for d, _, fs in os.walk(f"{root}/{kind}", followlinks=True):
        index.update({f[:-5]: os.path.join(d, f) for f in fs if f.endswith(".json")})
    def load(n):
        j = json.load(open(index[n])); out = load(j["inherits"]) if j.get("inherits") else {}
        for i in j.get("include", []): out.update({k: v for k, v in load(i).items() if k not in ("name", "type", "from", "instantiation")})
        out.update(j); return out
    j = load(name); j.pop("inherits", None); j.pop("include", None); j["from"] = "system"
    return j


def job(bs, key, tmp, changes=CHANGES, out=None, stl=f"{HERE}/models/SpikeRoll_Mini.stl", title="SpikeRoll Mini"):
    root = f"{bs}/share/BambuStudio/profiles/BBL"; machine, process, filament = PRINTERS[key]
    tag = f"{tmp}/{key}"; os.makedirs(tag, exist_ok=True)
    m, p, f = flat(root, "machine", machine), flat(root, "process", process), flat(root, "filament", filament)
    assert machine in p["compatible_printers"] and machine in f["compatible_printers"], key
    for k, v in changes.items(): p[k] = [v] * len(p[k]) if isinstance(p.get(k), list) else v
    # saved as a user preset built on the stock one, so Bambu Studio keeps and shows the changes
    p.update({"from": "User", "inherits": process, "name": f"{title} @{key}", "print_settings_id": f"{title} @{key}"})
    for n, j in (("m", m), ("p", p), ("f", f)): json.dump(j, open(f"{tag}/{n}.json", "w"))
    m.setdefault("nozzle_volume_type", ["Standard"])     # P1S presets also carry high-flow values
    json.dump(m, open(f"{tag}/m.json", "w")); out = f"{tag}/{out or 'out.3mf'}"
    r = subprocess.run(["xvfb-run", "-a", f"{bs}/bin/bambu-studio", "--debug", "2", "--load-settings", f"{tag}/m.json;{tag}/p.json", "--load-filaments", f"{tag}/f.json",
                        "--arrange", "1", "--orient", "0", "--slice", "0", "--outputdir", tag, "--export-3mf", os.path.basename(out), *([stl] if isinstance(stl, str) else stl)],
                       capture_output=True, text=True, timeout=400)
    return r, out


def mark(src, dst, changes=CHANGES):
    """Record which settings differ from the stock preset. Bambu Studio reads this list when it opens a project."""
    changed = ";".join(sorted(k for k in changes if k != "curr_bed_type"))
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            d = a.read(i)
            if i.filename == "Metadata/project_settings.config":
                j = json.loads(d); j["different_settings_to_system"] = [changed, "", ""]; d = json.dumps(j, indent=4).encode()
            b.writestr(i.filename, d)


def read(path):
    z = zipfile.ZipFile(path); names = z.namelist(); info = z.read("Metadata/slice_info.config").decode()
    g = lambda k: (re.search(rf'key="{k}" value="([^"]*)"', info) or [None, None])[1]
    return dict(minutes=round(int(g("prediction")) / 60, 1), grams=float(g("weight")), support_used=g("support_used"),
                warnings=re.findall(r"<warning ([^>]*)/>", info), gcode=any(n.endswith(".gcode") for n in names))


def run(bs, folder, name, title, changes=CHANGES):
    """Slice folder/models/name.stl for every printer into folder/profiles."""
    tmp = tempfile.mkdtemp(); os.makedirs(f"{folder}/profiles", exist_ok=True)

    def go(k):
        r, out = job(bs, k, tmp, changes, stl=f"{folder}/models/{name}.stl", title=title)
        if not os.path.exists(out): raise SystemExit(f"{k}: {(r.stdout + r.stderr)[-1500:]}")
        final = f"{folder}/profiles/{name}_{k}.3mf"; mark(out, final, changes)
        return k, read(final)
    with ThreadPoolExecutor(3) as ex: res = dict(ex.map(go, PRINTERS))
    json.dump(res, open(f"{folder}/profiles/estimates.json", "w"), indent=1); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1], HERE, "SpikeRoll_Mini", "SpikeRoll Mini")
