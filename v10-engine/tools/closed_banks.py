"""Closed cylinder banks (no cut-away windows) for the 50 engines (decisions D112, D127).

    python3.13 tools/closed_banks.py          # build + check, about a minute

Same part 03 as always, built by the same Blender code (tools/skin/parts/block.py) with
WINDOWS switched off for this run only: engine #1's files are not touched. Writes
stl/production50/03_cylinder_bank_CLOSED.stl and the plate 03_two_closed_banks.3mf (both banks
are the same part). Run it after tools/pipeline_v8.py (it checks against skin/assembly, skin/core).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "cad")]
OUT = os.path.join(ROOT, "stl", "production50")
NAME = "03_cylinder_bank_CLOSED"


def build():
    import skin_blender as SB
    from skin import bpyutil as U, engrave as EN, params
    from skin.parts import block
    params.data()["config"]["WINDOWS"] = False
    U.reset_scene()
    bank = block.cylinder_bank()
    ok, msg = U.finalize(bank)
    assert ok, msg
    os.makedirs(OUT, exist_ok=True)
    frame = os.path.join(OUT, "_bank_frame.stl")
    U.export_stl(bank, frame, do_finalize=True)               # bank-local frame, for the checks
    U.transform(bank, SB.rx(180))                             # deck face down, as engine #1's bank
    SB.settle(bank)
    U.finalize(bank)
    note = EN.label_part(bank, "03_cylinder_bank", SB._trimesh_of(bank))
    path = os.path.join(OUT, NAME + ".stl")
    U.export_stl(bank, path, do_finalize=True)
    print("built", NAME, "| part number:", note)
    return path, frame


def check(path, frame):
    import numpy as np
    import trimesh
    import config as C
    m, w = trimesh.load(path), trimesh.load(os.path.join(ROOT, "skin", "03_cylinder_bank.stl"))
    res = []

    def ck(text, good):
        res.append(good)
        print(("  ok    " if good else "  FAIL  ") + text)
    ck("one watertight solid", m.is_watertight and len(m.split(only_watertight=False)) == 1)
    ck(f"same outside size as the bank with windows ({np.round(m.extents, 1)})", np.allclose(m.extents, w.extents, atol=0.05))
    ck(f"more plastic than with windows ({m.volume / 1000:.0f} vs {w.volume / 1000:.0f} cm3)", m.volume > w.volume)
    b = trimesh.load(frame)
    # every bore: solid wall all the way round at the height of the old windows, at the right radius
    bad = 0
    for x in C.BANK_A_CYL_X:
        for z in np.linspace(C.WINDOW_BOTTOM, C.WINDOW_TOP, 6):
            a = np.radians(np.arange(180, 361, 10))           # outboard half (the lug slot is on the valley side)
            d = np.c_[np.cos(a), np.sin(a), 0 * a]
            o = np.tile([x, 0.0, z], (len(a), 1))
            loc, ray, _ = b.ray.intersects_location(o, d, multiple_hits=False)
            r = np.linalg.norm(loc - o[ray], axis=1)
            bad += len(a) - len(ray) + int((abs(r - C.BORE_DIA / 2) > 0.06).sum())
    ck(f"4 bores are full round walls, {C.BORE_DIA:g} mm, no opening on the outside", bad == 0)
    # in the engine: nothing the closed wall could touch
    hits = []
    for bank, ang in (("A", C.BANK_A_ANGLE), ("B", C.BANK_B_ANGLE)):
        p = b.copy()
        if bank == "B":
            p.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (0, 0, 1)))
        p.apply_transform(trimesh.transformations.rotation_matrix(np.radians(-ang), (1, 0, 0)))
        for folder in ("assembly", "core"):
            d = os.path.join(ROOT, "skin", folder)
            for f in sorted(os.listdir(d)):
                if f == f"bank_{bank}.stl":
                    ref = trimesh.load(os.path.join(d, f))
                    ck(f"bank {bank} sits exactly where engine #1's does", np.allclose(ref.bounds, p.bounds, atol=0.06))
                    continue
                if not f.endswith(".stl") or f.startswith("bank_"):
                    continue
                q = trimesh.load(os.path.join(d, f))
                if (q.bounds[0] > p.bounds[1]).any() or (q.bounds[1] < p.bounds[0]).any():
                    continue
                v = trimesh.boolean.intersection([p, q], engine="manifold").volume
                if v > 0.5:
                    hits.append((bank, f[:-4], round(v, 1)))
    ck(f"no collision with any other part {hits or ''}", not hits)
    return all(res)


def plate(path):
    import trimesh
    from det3mf import write_3mf
    sc = trimesh.Scene()
    for i in range(2):
        m = trimesh.load(path)
        m.apply_translation(-m.bounds[0])
        m.apply_translation((10, 10 + i * (m.extents[1] + 10), 0))
        sc.add_geometry(m, node_name=f"{NAME}#{i + 1}", geom_name=f"{NAME}#{i + 1}")
    write_3mf(sc, os.path.join(OUT, "03_two_closed_banks_LAYER_0.20mm.3mf"))
    print("plate:", [round(float(v), 1) for v in sc.extents], "mm")


if __name__ == "__main__":
    p, fr = build()
    ok = check(p, fr)
    os.remove(fr)
    if ok:
        plate(p)
    sys.exit(0 if ok else 1)
