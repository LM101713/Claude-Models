"""Ring-land test coupon T14 (decisions D118, D119). For the 50 engines, NOT for engine #1.

    python3.13 tools/jigs/ring_land_coupon.py

Writes stl/kit/T14A_ring_land_top.stl, stl/kit/T14B_ring_pocket_bed.stl,
stl/kit/T14R_pressed_ring_standin.stl, one plate file
stl/kit/LATER_T14_ring_land_coupon_PETG_LAYER_0.16mm.3mf (2 pucks + 2 stand-in rings, about 30 min),
and the picture docs/img/crank/ring_land_coupon.png.

  A = a face that prints facing UP, with the ring land (RING_LAND): 5 of the 8 rings.
  B = a face that prints ON THE BED, with the pocket for a pressed-in ring (RING_POCKET): the other 3.
  R = printed stand-in for the steel ring M06P (shape test only; the press fit needs the steel ring).

How to test them: docs/RING_LAND.md.
"""
import os
import sys

import cadquery as cq
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "cad"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from det3mf import write_3mf  # noqa: E402
import config as C  # noqa: E402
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


def picture(a, b):
    """Cut both pucks through the middle and draw them with a 686 bearing (and the ring) in place."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    bw, bod, bid = C.BEARING_686["w"], C.BEARING_686["od"], C.BEARING_686["id"]
    sh, sl, pd = C.BEARING_686_INNER_SHOULDER, C.PIN_SHOULDER_L, C.RING_POCKET_DEPTH
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), dpi=140)
    notes = ((a, "A: a face that prints facing UP\n(RING_LAND: raised land, 5 of the 8 rings)", True),
             (b, "B: a face that prints ON THE BED\n(RING_POCKET: steel ring pressed in, the other 3)", False))
    for ax, (m, title, up) in zip(axes, notes):
        sec = m.section(plane_origin=[0, 0.0, 0], plane_normal=[0, 1, 0])
        for ent in sec.discrete:
            ax.fill(ent[:, 0], ent[:, 2], color="#d98c3a", ec="#7a4a12", lw=0.8)
        top = m.bounds[1][2]
        z0 = top if up else -sl - bw        # the bearing sits on the land (A) / on the ring (B, face on the bed)
        for sx in (-1, 1):
            ax.add_patch(Rectangle((sx * bid / 2, z0), sx * (sh - bid) / 2, bw, fc="#8f98a3", ec="k", lw=0.8))
            ax.add_patch(Rectangle((sx * (bod / 2 - 1.6), z0), sx * 1.6, bw, fc="#c3cad2", ec="k", lw=0.8))
            ax.add_patch(Rectangle((sx * sh / 2, z0 + 0.6), sx * (bod / 2 - 1.6 - sh / 2), bw - 1.2, fc="#eef1f4", ec="#888", lw=0.5))
            if not up:   # the pressed-in steel ring: pd in the pocket, sl proud
                ax.add_patch(Rectangle((sx * bid / 2, -sl), sx * (sh - bid) / 2, sl + pd, fc="#5b6573", ec="k", lw=0.8))
        ax.axhline(0, color="#3a7", lw=2.2)
        ax.text(m.bounds[0][0] - 1.0, -0.15, "print bed", color="#3a7", va="top", ha="left", fontsize=9)
        if up:
            ax.text(0, z0 + bw + 0.6, "686 bearing (inner ring dark)", ha="center", va="bottom", fontsize=9)
            ax.annotate("land: 0.75 mm high,\n7.5 mm across at the tip", (sh / 2 - 0.1, top - 0.3), (7.5, top + 1.5),
                        fontsize=9, va="center", arrowprops=dict(arrowstyle="->", lw=0.8))
            ax.annotate("the outer ring must\nnot touch the face", (-(bod / 2 - 0.8), top - 0.4), (-16.5, top + 1.5),
                        fontsize=9, va="center", arrowprops=dict(arrowstyle="->", lw=0.8))
        else:
            ax.text(0, z0 - 0.6, "686 bearing (in the engine: under the face)", ha="center", va="top", fontsize=9)
            ax.annotate(f"steel ring M06P, {sl + pd:.2f} thick:\n{pd:.2f} in the pocket, {sl:.2f} out",
                        (sh / 2 - 0.3, 0.5), (6.5, 6.0), fontsize=9, va="center", arrowprops=dict(arrowstyle="->", lw=0.8))
        ax.set_title(title, fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlim(-17, 17)
        ax.set_ylim(-8.5, 21.5)
        ax.axis("off")
    fig.suptitle("T14 ring test pucks, cut through the middle (sizes in mm)", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out = os.path.join(ROOT, "docs", "img", "crank", "ring_land_coupon.png")
    fig.savefig(out)
    print("wrote", out)


def main():
    os.makedirs(KIT, exist_ok=True)
    old = os.path.join(KIT, "T14B_ring_groove_bed.stl")        # the groove experiment it replaces (D119)
    if os.path.exists(old):
        os.remove(old)
    a = _mesh(crank.ring_land_coupon(), "T14A_ring_land_top")
    b = _mesh(crank.ring_pocket_coupon(), "T14B_ring_pocket_bed")
    r = _mesh(crank.print_pressed_ring(), "T14R_pressed_ring_standin")
    sc = trimesh.Scene()
    for name, m, x, y in (("T14A_ring_land_top", a, 100, 100), ("T14B_ring_pocket_bed", b, 132, 100),
                          ("T14R_ring_1", r, 104, 130), ("T14R_ring_2", r, 118, 130)):
        m = m.copy()
        m.apply_translation(-m.bounds[0] + (x, y, 0))
        sc.add_geometry(m, node_name=name)
        e = m.extents
        print(f"{name}: {e[0]:.1f} x {e[1]:.1f} x {e[2]:.2f} mm, {m.volume / 1000:.2f} cm3")
    write_3mf(sc, PLATE)
    print("wrote", PLATE)
    picture(a, b)


if __name__ == "__main__":
    main()
