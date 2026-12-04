"""Ring-land test coupon T14 (decision D118). For the 50 engines, NOT for engine #1.

    python3.13 tools/jigs/ring_land_coupon.py

Writes stl/kit/T14A_ring_land_top.stl, stl/kit/T14B_ring_groove_bed.stl, one plate file,
stl/kit/LATER_T14_ring_land_coupon_PETG_LAYER_0.16mm.3mf (both pucks, about 30 min), and the
picture docs/img/crank/ring_land_coupon.png.

  A = the option as built by config RING_LAND: land on a face that prints facing up.
  B = experiment for the 3 faces that print on the bed: land flush with the bed, groove round it.

How to test them: docs/RING_LAND.md.
"""
import os
import sys

import cadquery as cq
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "cad"))
import config as C  # noqa: E402,F401
import crank  # noqa: E402

KIT = os.path.join(ROOT, "stl", "kit")
PLATE = os.path.join(KIT, "LATER_T14_ring_land_coupon_PETG_LAYER_0.16mm.3mf")


def _mesh(shape, name):
    assert shape.isValid() and len(shape.Solids()) == 1, name
    path = os.path.join(KIT, name + ".stl")
    cq.exporters.export(cq.Workplane().add(shape), path, tolerance=0.01, angularTolerance=0.05)
    m = trimesh.load(path, force="mesh")
    assert m.is_watertight, name
    return m


def picture(meshes):
    """Cut both pucks through the middle and draw them with a 686 bearing in place."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    bw, bod, bid = C.BEARING_686["w"], C.BEARING_686["od"], C.BEARING_686["id"]
    sh = C.BEARING_686_INNER_SHOULDER
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), dpi=140)
    notes = (("A: land on a face that prints facing UP\n(this is what RING_LAND builds: 5 of the 8 rings)", True),
             ("B: experiment for a face that prints ON THE BED\n(land flush with the bed, groove round it)", False))
    for ax, (name, m), (title, up) in zip(axes, meshes.items(), notes):
        sec = m.section(plane_origin=[0, 0.0, 0], plane_normal=[0, 1, 0])
        for ent in sec.discrete:
            ax.fill(ent[:, 0], ent[:, 2], color="#d98c3a", ec="#7a4a12", lw=0.8)
        top = m.bounds[1][2]
        z0 = top if up else -bw            # bearing: on the land (A) / below the bed face (B, as in the engine)
        for sx in (-1, 1):
            ax.add_patch(Rectangle((sx * bid / 2, z0), sx * (sh - bid) / 2, bw, fc="#8f98a3", ec="k", lw=0.8))
            ax.add_patch(Rectangle((sx * (bod / 2 - 1.6), z0), sx * 1.6, bw, fc="#c3cad2", ec="k", lw=0.8))
            ax.add_patch(Rectangle((sx * sh / 2, z0 + 0.6), sx * (bod / 2 - 1.6 - sh / 2), bw - 1.2, fc="#eef1f4", ec="#888", lw=0.5))
        ax.axhline(0, color="#3a7", lw=2.2)
        ax.text(m.bounds[0][0] - 1.0, -0.15, "print bed", color="#3a7", va="top", ha="left", fontsize=9)
        if up:
            ax.text(0, z0 + bw + 0.6, "686 bearing (inner ring dark)", ha="center", va="bottom", fontsize=9)
            ax.annotate("land: 0.75 mm high,\n7.5 mm across at the tip", (sh / 2 - 0.1, top - 0.3), (7.5, top + 1.5), fontsize=9,
                        va="center", arrowprops=dict(arrowstyle="->", lw=0.8))
            ax.annotate("the outer ring must\nnot touch the face", (-(bod / 2 - 0.8), top - 0.4), (-16.5, top + 1.5), fontsize=9,
                        va="center", arrowprops=dict(arrowstyle="->", lw=0.8))
        else:
            ax.text(0, z0 - 0.6, "686 bearing (inner ring dark)", ha="center", va="top", fontsize=9)
            ax.annotate("land tip =\nfirst layer", (sh / 2 - 0.2, 0.0), (8.5, -4.0), fontsize=9, va="center",
                        arrowprops=dict(arrowstyle="->", lw=0.8))
            ax.annotate("groove, both\nwalls 45 deg", (-7.1, 1.6), (-16.5, -4.0), fontsize=9, va="center",
                        arrowprops=dict(arrowstyle="->", lw=0.8))
        ax.set_title(title, fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlim(-17, 17)
        ax.set_ylim(-8.5, 21.5)
        ax.axis("off")
    fig.suptitle("T14 ring-land test pucks, cut through the middle (sizes in mm)", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out = os.path.join(ROOT, "docs", "img", "crank", "ring_land_coupon.png")
    fig.savefig(out)
    print("wrote", out)


def main():
    os.makedirs(KIT, exist_ok=True)
    a = _mesh(crank.ring_land_coupon(), "T14A_ring_land_top")
    b = _mesh(crank.ring_groove_coupon(), "T14B_ring_groove_bed")
    sc = trimesh.Scene()
    for k, (m, name) in enumerate(((a, "T14A_ring_land_top"), (b, "T14B_ring_groove_bed"))):
        m = m.copy()
        m.apply_translation((100 + k * 32.0, 100, 0))
        sc.add_geometry(m, node_name=name)
        e = m.extents
        print(f"{name}: {e[0]:.1f} x {e[1]:.1f} x {e[2]:.2f} mm, {m.volume / 1000:.2f} cm3")
    with open(PLATE, "wb") as f:
        f.write(sc.export(file_type="3mf"))
    print("wrote", PLATE)
    picture({"T14A": a, "T14B": b})


if __name__ == "__main__":
    main()
