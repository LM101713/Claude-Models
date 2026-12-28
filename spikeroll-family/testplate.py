"""
Test plate for the SpikeRoll family: one spike patch of each size plus the keychain loop, cut from the real parts.

    python testplate.py [BAMBU_STUDIO_DIR]      builds models/, and with Bambu Studio also profiles/

Each patch is a slice across the waist, printed upright like the real thing. It carries all three textures and the
steepest overhang of its size. Keychain pieces print at 0.24 mm layers and the others at 0.20, as in the real profiles.
"""
import importlib.util, json, os, re, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor

import manifold3d as m3
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, f"{ROOT}/spikeroll-v2")
from spikeroll import write_3mf, write_stl  # noqa: E402

# name: source file, cut from z, to z, bore radius (0 = solid), position on the plate, layer height
PIECES = {"1_Regular_patch": ("spikeroll-v2/models/SpikeRoll_V2.stl", 33., 49., 7.5, (-24, 12), "0.2"),
          "2_Mini_patch": ("spikeroll-mini/models/SpikeRoll_Mini.stl", 25., 39., 5.5, (16, 14), "0.2"),
          "3_Keychain_patch": ("spikeroll-keychain/models/SpikeRoll_Keychain.stl", 10., 22., 0., (-14, -20), "0.24"),
          "4_Keychain_loop": ("spikeroll-keychain/models/SpikeRoll_Keychain.stl", 22., 60., 0., (14, -18), "0.24")}


def pieces():
    for n, (f, lo, hi, bore, at, lh) in PIECES.items():
        m = trimesh.load(f"{ROOT}/{f}"); s = m3.Manifold(m3.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
        s = s.trim_by_plane((0, 0, 1), lo).trim_by_plane((0, 0, -1), -hi).translate((0, 0, -lo))
        if bore: s -= m3.Manifold.cylinder(80, bore, bore, 96).translate((0, 0, -20))
        assert s.status() == m3.Error.NoError and len(s.decompose()) == 1
        o = s.simplify(.001).to_mesh(); yield n, np.asarray(o.vert_properties)[:, :3].astype(float), np.asarray(o.tri_verts), at, lh


def check(V, F):
    m = trimesh.Trimesh(V, F, process=False); m.merge_vertices(); d = np.degrees(np.arcsin(np.clip(-m.face_normals[:, 2], -1, 1))); b = m.triangles_center[:, 2] < .01
    return dict(watertight=bool(m.is_watertight), shells=int(m.body_count), size_mm=[round(float(x), 1) for x in m.extents], steepest_overhang_deg=round(float(d[~b].max()), 1), bed_contact_mm2=round(float(m.area_faces[b].sum())))


def slice_all(bs):
    spec = importlib.util.spec_from_file_location("slicing", f"{ROOT}/spikeroll-mini/profiles.py"); p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
    os.makedirs(f"{HERE}/profiles", exist_ok=True); tmp = tempfile.mkdtemp()

    def go(k):
        mid = 90 if k == "A1_mini" else 160 if k == "H2C" else 128
        objs = [dict(path=f"{HERE}/models/pieces/{n}.stl", count=1, filaments=[1], assemble_index=[i + 1], pos_x=[mid + at[0]], pos_y=[mid + at[1]], pos_z=[0.],
                     print_params=dict(layer_height=lh, top_shell_layers="8" if lh == "0.24" else "5")) for i, (n, (_, _, _, _, at, lh)) in enumerate(PIECES.items())]
        a = f"{tmp}/{k}.json"; json.dump(dict(plates=[dict(plate_name="SpikeRoll test plate", need_arrange=False, objects=objs)]), open(a, "w"))
        r, out = p.job(bs, k, tmp, stl=["--load-assemble-list", a], title="SpikeRoll Test Plate")
        if not os.path.exists(out): return k, dict(error=(r.stdout + r.stderr)[-900:])
        f = f"{HERE}/profiles/SpikeRoll_Test_Plate_{k}.3mf"; p.mark(out, f); d = p.read(f); g = zipfile.ZipFile(f)
        d["object_settings"] = re.findall(r'key="(?:name|layer_height|top_shell_layers)" value="([^"]*)"', g.read("Metadata/model_settings.config").decode())
        z = sorted({float(x) for x in re.findall(r"; Z_HEIGHT: ([\d.]+)", g.read("Metadata/plate_1.gcode").decode())}); d["first_heights"] = z[:7]; d["supports"] = "; FEATURE: Support" in g.read("Metadata/plate_1.gcode").decode(); return k, d
    with ThreadPoolExecutor(4) as ex: return dict(ex.map(go, p.PRINTERS))


if __name__ == "__main__":
    os.makedirs(f"{HERE}/models/pieces", exist_ok=True); res, Vs, Fs, o = {}, [], [], 0
    for n, V, F, at, lh in pieces():
        write_stl(f"{HERE}/models/pieces/{n}.stl", V, F); res[n] = check(V, F); Vs.append(V + [*at, 0]); Fs.append(F + o); o += len(V)
    V, F = np.concatenate(Vs), np.concatenate(Fs); write_stl(f"{HERE}/models/SpikeRoll_Test_Plate.stl", V, F); write_3mf(f"{HERE}/models/SpikeRoll_Test_Plate.3mf", V, F, "SpikeRoll_Test_Plate")
    if len(sys.argv) > 1: res["sliced"] = slice_all(sys.argv[1])
    json.dump(res, open(f"{HERE}/models/testplate.json", "w"), indent=1)
    for k, v in res.items(): print(k, v if k != "sliced" else "\n" + "\n".join(f"  {a} {b}" for a, b in v.items()))
