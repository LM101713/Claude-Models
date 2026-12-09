"""OL-001 track-car HueForge build. Usage: python3 build.py <reference image> [--art-only]"""
import sys, pathlib
import numpy as np
import cv2
from common import save_gray

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"


def car_layer(ref):
    CACHE.mkdir(exist_ok=True)
    f = CACHE / "car_layer.npz"
    src = pathlib.Path(__file__).with_name("car.py")
    if f.exists() and f.stat().st_mtime > src.stat().st_mtime:
        d = np.load(f)
        return d["lum"], d["alpha"]
    from car import build_car
    lum, a, _, _ = build_car(ref)
    np.savez_compressed(f, lum=lum, alpha=a)
    return lum, a


def main():
    ref = sys.argv[1]
    lum, a = car_layer(ref)
    from scene import compose
    art, alpha = compose(lum, a)
    (ROOT / ".cache").mkdir(exist_ok=True)
    np.save(CACHE / "art.npy", art)
    np.save(CACHE / "alpha.npy", alpha)
    save_gray(CACHE / "art_preview.png", cv2.resize(art, (1600, 1200), interpolation=cv2.INTER_AREA))
    print("art", art.shape, "car mean", float(art[alpha > 0.5].mean()))
    if "--art-only" not in sys.argv:
        export(art, alpha)


def export(art, alpha):
    import json
    import layers as LY
    import mesh as MS
    from common import PRINT_W_MM, PRINT_H_MM
    A, P, PR = ROOT / "art", ROOT / "print", ROOT / "preview"
    for d in (A, P, PR):
        d.mkdir(exist_ok=True)

    # 1. Final artwork (continuous tone) and HueForge input at 0.1 mm / px.
    master = cv2.resize(art, (4000, 3000), interpolation=cv2.INTER_CUBIC)
    save_gray(A / "OL001_TrackCar_artwork_4000x3000.png", master)
    px = 0.1
    w, h = int(PRINT_W_MM / px), int(PRINT_H_MM / px)
    hf = cv2.resize(art, (w, h), interpolation=cv2.INTER_AREA)
    save_gray(A / "OL001_TrackCar_hueforge_input_2000x1500.png", hf)
    a_hf = cv2.resize(alpha, (w, h), interpolation=cv2.INTER_AREA)

    # 2. Layer map, printability clean-up.
    k_raw = LY.art_to_layers(hf)
    k, stats = LY.printability_cleanup(k_raw, px)

    # 3. Depth map: grey level = height, linear from the top of the black base (0) to max (255).
    save_gray(A / "OL001_TrackCar_depthmap_2000x1500.png", k / LY.K_MAX)
    save_gray(A / "OL001_TrackCar_depthmap_2000x1500_16bit.png", k / LY.K_MAX, bits=16)

    # 4. Previews.
    sim = LY.preview_sim(k)
    zones = LY.preview_zones(k)
    save_gray(PR / "OL001_preview_simulated_print.png", sim)
    save_gray(PR / "OL001_preview_3color_zones.png", zones)
    np.save(CACHE / "k.npy", k)

    # 5. Statistics for the printability report.
    car = a_hf > 0.5
    def frac(mask, sel):
        return round(100 * float(mask[sel].mean()), 1)
    zstats = {
        "whole_image_pct": {"black": frac(k == 0, np.ones_like(car)),
                            "grey": frac((k >= 1) & (k <= LY.N_GRAY), np.ones_like(car)),
                            "white": frac(k > LY.N_GRAY, np.ones_like(car))},
        "car_pct": {"black": frac(k == 0, car), "grey": frac((k >= 1) & (k <= LY.N_GRAY), car),
                    "white": frac(k > LY.N_GRAY, car)},
        "background_pct": {"black": frac(k == 0, ~car),
                           "grey": frac((k >= 1) & (k <= LY.N_GRAY), ~car),
                           "white": frac(k > LY.N_GRAY, ~car)},
    }
    ramp = LY.simulate_ramp()

    # 6. Print meshes: full size and a smaller size that fits every Bambu printer (A1 mini too).
    import extras as EX
    obj = {"layer_height": f"{LY.LAYER:.2f}", "sparse_infill_density": "100%"}
    sizes = {}
    for (W, H) in ((200, 150), (180, 135)):
        tag = f"{W}x{H}"
        pmm = W / k.shape[1]
        print("building mesh", tag)
        solid = MS.build_mesh(k, pmm)
        v, t = MS.arrays(solid)
        f3 = P / f"OL001_TrackCar_{tag}.3mf"
        fs = P / f"OL001_TrackCar_{tag}.stl"
        fb = P / f"OL001_TrackCar_{tag}_BambuProject.3mf"
        MS.write_3mf(f3, solid, f"OL001_TrackCar_{tag}", "Odd Layer OL-001 Track Car HueForge")
        MS.write_stl(fs, solid)
        MS.write_bambu_parts(fb, colour_parts(solid), f"OL001_TrackCar_{tag}",
                             "Odd Layer OL-001 Track Car HueForge", obj)
        sizes[tag] = {
            "pixel_mm": round(pmm, 4), "triangles": int(len(t)),
            "bbox_mm": (v.min(0).round(3).tolist(), v.max(0).round(3).tolist()),
            "watertight_manifold": solid.status() == mf_ok(),
            "volume_cm3": round(solid.volume() / 1000, 2), "bodies": len(solid.decompose()),
            "exported_files_reread": verify_files([fs, f3, fb]),
        }
    sw = EX.calibration_swatch()
    MS.write_3mf(P / "OL001_calibration_swatch_84x26.3mf", sw, "OL001_calibration_swatch",
                 "Odd Layer OL-001 TD calibration swatch")
    MS.write_stl(P / "OL001_calibration_swatch_84x26.stl", sw, "OL-001 TD swatch")
    MS.write_bambu_parts(P / "OL001_calibration_swatch_84x26_BambuProject.3mf", colour_parts(sw),
                         "OL001_calibration_swatch", "Odd Layer OL-001 TD calibration swatch", obj)
    rel = EX.relief_preview(k, px)
    save_gray(PR / "OL001_preview_relief.png", rel)
    report = {
        "sizes": sizes, "bambu_swaps_print_z": LY.bambu_swaps(),
        "layer_mm": LY.LAYER, "first_layer_mm": LY.FIRST,
        "swap_table": [dict(filament=r[0], first_layer=r[1], last_layer=r[2],
                            z_from=round(r[3], 2), z_to=round(r[4], 2)) for r in LY.swap_table()],
        "td_used": LY.TD, "preview_colours_srgb": LY.COLOR,
        "simulated_ramp_srgb": [round(float(x), 3) for x in ramp],
        "cleanup": stats, "zones": zstats,
        "swatch_mesh": {"bodies": len(sw.decompose()), "bbox_mm": [list(map(float, sw.bounding_box()[:3])),
                                                                   list(map(float, sw.bounding_box()[3:]))]},
    }
    (P / "OL001_build_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=1))


def colour_parts(solid):
    """Black / grey / white slabs of the solid, on filaments 1 / 2 / 3."""
    import layers as LY, mesh as MS
    cuts = (LY.BASE_TOP, LY.BASE_TOP + LY.N_GRAY * LY.LAYER)
    b, g, w = MS.split_by_height(solid, cuts)
    return [(b, 1, "1 Black"), (g, 2, "2 Grey"), (w, 3, "3 White")]


def verify_files(paths):
    """Re-read exported files the way a slicer would (vertices merged by position)."""
    import trimesh
    out = {}
    for p in paths:
        if p.name.endswith("_BambuProject.3mf"):
            out[p.name] = verify_project(p)
            continue
        m = trimesh.load(p, force="mesh")
        _, c = np.unique(m.edges_sorted, axis=0, return_counts=True)
        out[p.name] = {"watertight": bool(m.is_watertight),
                       "winding_consistent": bool(m.is_winding_consistent),
                       "non_manifold_edges": int((c != 2).sum()),
                       "bodies": len(m.split(only_watertight=False)),
                       "extents_mm": [round(float(x), 3) for x in m.extents]}
    return out


def verify_project(p):
    """Parse every part of a multi-part project 3MF and check each one is a closed solid."""
    import trimesh, zipfile, xml.etree.ElementTree as ET
    ns = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    z = zipfile.ZipFile(p)
    root = ET.fromstring(z.read("3D/Objects/object_1.model"))
    cfg = z.read("Metadata/model_settings.config").decode()
    parts = []
    for o in root.iter(ns + "object"):
        v = np.array([[float(e.get(a)) for a in "xyz"] for e in o.iter(ns + "vertex")])
        t = np.array([[int(e.get(a)) for a in ("v1", "v2", "v3")] for e in o.iter(ns + "triangle")])
        m = trimesh.Trimesh(v, t)
        _, c = np.unique(m.edges_sorted, axis=0, return_counts=True)
        parts.append({"object": o.get("id"), "watertight": bool(m.is_watertight),
                      "non_manifold_edges": int((c != 2).sum()),
                      "z_range_mm": [round(float(v[:, 2].min()), 3), round(float(v[:, 2].max()), 3)],
                      "volume_mm3": round(float(m.volume), 1)})
    return {"parts": parts, "part_filaments": [l.split('value="')[1].split('"')[0]
                                               for l in cfg.splitlines()[1:]
                                               if 'key="extruder"' in l][1:]}


def mf_ok():
    import manifold3d as mf
    return mf.Error.NoError


if __name__ == "__main__":
    main()
