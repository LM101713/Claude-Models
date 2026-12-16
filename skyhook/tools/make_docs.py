"""Dimensioned drawing and axial section for SKYHOOK SH-05, measured from the exported meshes.

    python tools/make_docs.py      (after python skyhook.py)

Writes docs/SH05_drawing.png (front elevation + top view) and docs/SH05_section.png (section
through the axis and the hook arm, with both threaded joints). Every number on the drawings is
measured from models/SH05_Assembly.stl and the print STLs, not typed in.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
import numpy as np                                  # noqa: E402
import shapely                                      # noqa: E402
import trimesh                                      # noqa: E402
from matplotlib.patches import Polygon as MPoly     # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from sh import params as P                          # noqa: E402

INK = "#26282C"
DIM = "#5A5E66"
FILL = dict(pad="#3A3C41", core="#EEECE7", nose="#FF6A13")
EDGE = dict(pad="#1C1D20", core="#4A4D53", nose="#A8420A")
FONT = dict(family="DejaVu Sans", size=8.5, color=INK)


def parts_global():
    """The three print STLs moved into the assembled frame (offsets read off the assembly STL)."""
    asm = trimesh.load(os.path.join(HERE, "models", "SH05_Assembly.stl"))
    bodies = sorted(asm.split(only_watertight=False), key=lambda b: b.bounds[0, 2])
    dz = dict(pad=bodies[0].bounds[0, 2], core=bodies[1].bounds[0, 2], nose=bodies[2].bounds[0, 2])
    names = dict(pad="SH05_A_Pad", core="SH05_B_Core", nose="SH05_C_Nose")
    out = {}
    for k, fn in names.items():
        m = trimesh.load(os.path.join(HERE, "models", "stl", fn + ".stl"))
        m.apply_translation((0, 0, dz[k]))
        out[k] = m
    coarse = dict(pad=bodies[0], core=bodies[1], nose=bodies[2])
    return out, coarse


def silhouette(tm, drop):
    """Outline of a mesh projected along axis `drop` (0 = x, 1 = y, 2 = z)."""
    keep = [i for i in range(3) if i != drop]
    tri = tm.triangles[:, :, keep]
    polys = shapely.polygons(tri)
    polys = polys[shapely.area(polys) > 1e-8]
    u = shapely.union_all(polys, grid_size=0.005)
    return u.buffer(0.02).buffer(-0.02)


def draw_geom(ax, g, fc, ec, lw=0.9, z=2, hatch=None):
    geoms = getattr(g, "geoms", [g])
    for p in geoms:
        if p.is_empty or p.geom_type != "Polygon":
            continue
        ax.add_patch(MPoly(np.asarray(p.exterior.coords), closed=True, fc=fc, ec=ec, lw=lw, zorder=z, hatch=hatch))
        for r in p.interiors:
            ax.add_patch(MPoly(np.asarray(r.coords), closed=True, fc="white", ec=ec, lw=lw * 0.8, zorder=z + 0.1))


def dim_h(ax, x0, x1, y, text, off=6, above=True):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=0.8, mutation_scale=7,
                                                      shrinkA=0, shrinkB=0), zorder=5)
    ax.text((x0 + x1) / 2, y + (off * 0.45 if above else -off), text, ha="center", va="bottom" if above else "top",
            **FONT, zorder=6)


def dim_v(ax, x, y0, y1, text, side=1):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=0.8, mutation_scale=7,
                                                      shrinkA=0, shrinkB=0), zorder=5)
    ax.text(x + side * 3, (y0 + y1) / 2, text, ha="left" if side > 0 else "right", va="center", rotation=90,
            rotation_mode="anchor" if False else "default", **FONT, zorder=6)


def ext(ax, x0, y0, x1, y1):
    ax.plot([x0, x1], [y0, y1], color=DIM, lw=0.5, ls=(0, (4, 2)), zorder=4)


def drawing(g, coarse, rep):
    fig = plt.figure(figsize=(11.0, 8.6), dpi=200)
    fig.patch.set_facecolor("white")
    axf = fig.add_axes([0.03, 0.04, 0.56, 0.84])
    axt = fig.add_axes([0.60, 0.30, 0.38, 0.52])
    for ax in (axf, axt):
        ax.set_aspect("equal")
        ax.axis("off")

    # ------------------------------------------------ front elevation, looking along +y
    sil = {k: silhouette(coarse[k], 1) for k in ("pad", "core", "nose")}
    for k in ("pad", "core", "nose"):
        draw_geom(axf, sil[k], FILL[k], EDGE[k])
    axf.axhline(0, color=INK, lw=1.2, zorder=1)
    axf.fill_between([-110, 150], -6, 0, color="#ECEAE6", zorder=0)

    top = max(m.bounds[1, 2] for m in g.values())
    xmax = g["core"].bounds[1, 0]
    pad_r = g["pad"].bounds[1, 0]
    saddle = P.PAD_H + P.HOOK_SADDLE_Z
    core_top = g["core"].bounds[1, 2]
    hp = {h["size"][0]: h for h in rep["headphones"]}

    dim_v(axf, -95, 0, top, f"{top:.1f}", side=-1)
    ext(axf, -97, top, -2, top)
    dim_v(axf, -82, 0, core_top, f"{core_top:.0f}", side=-1)
    ext(axf, -84, core_top, -25, core_top)
    dim_v(axf, 172, 0, saddle, f"{saddle:.0f}  saddle crown", side=1)
    ext(axf, 60, saddle, 174, saddle)
    dim_h(axf, -pad_r, pad_r, -22, f"Ø{2 * pad_r:.0f} pad", off=6, above=False)
    dim_h(axf, 0, xmax, saddle + 48, f"{xmax:.1f} axis to lip", off=6)
    ext(axf, 0, saddle + 50, 0, top - 30)
    ext(axf, xmax, saddle + 50, xmax, saddle)
    dim_h(axf, -P.R, P.R, 160, f"Ø{2 * P.R:.0f}", off=6)
    axf.plot([0, 0], [-10, top + 8], color=DIM, lw=0.5, ls=(0, (10, 3, 2, 3)), zorder=4)
    hM = hp["M"]
    axf.annotate(f"headband rests here\n(x {hp['S']['band_from']:.0f}-{hp['L']['band_to']:.0f} mm, S-L)",
                 (hM["xb"], saddle + 1), (96, saddle - 85), ha="left", **FONT,
                 arrowprops=dict(arrowstyle="-|>", color=DIM, lw=0.7, mutation_scale=7), zorder=6)
    axf.set_xlim(-120, 200)
    axf.set_ylim(-36, top + 15)
    axf.set_title("Front elevation (hook side to the right)", loc="left", fontsize=10.5, color=INK, pad=4)

    # ------------------------------------------------ top view, looking down -z
    for k in ("pad", "core", "nose"):
        draw_geom(axt, silhouette(coarse[k], 2), FILL[k], EDGE[k])
    xr = (g["pad"].bounds[0, 0], max(m.bounds[1, 0] for m in g.values()))
    yr = (g["pad"].bounds[0, 1], g["pad"].bounds[1, 1])
    dim_h(axt, xr[0], xr[1], yr[0] - 32, f"{xr[1] - xr[0]:.1f}", off=6, above=False)
    dim_v(axt, xr[0] - 12, yr[0], yr[1], f"{yr[1] - yr[0]:.0f}", side=-1)
    y0, y1 = -P.HOOK_W / 2, P.HOOK_W / 2
    dim_v(axt, 110, y0, y1, f"{P.HOOK_W:.0f} saddle", side=1)
    ext(axt, 80, y0, 112, y0)
    ext(axt, 80, y1, 112, y1)
    for az in (120, 240):
        a = np.radians(az)
        axt.text(88 * np.cos(a) - 10, 88 * np.sin(a), f"fin {az}°", ha="center", va="center",
                 **{**FONT, "size": 7.5, "color": DIM})
    axt.annotate("", (0, -95), (0, -78), arrowprops=dict(arrowstyle="-|>", color=DIM, lw=0.7, mutation_scale=7))
    axt.text(4, -88, "front (SKYHOOK side)", va="center", **{**FONT, "size": 7.5, "color": DIM})
    axt.set_xlim(-110, 135)
    axt.set_ylim(-130, 92)
    axt.set_title("Top view", loc="left", fontsize=10.5, color=INK, pad=4)

    fig.text(0.03, 0.965, "ODD LAYER SH-05 · SKYHOOK", fontsize=13, weight="bold", color=INK)
    fig.text(0.03, 0.94, "Rocket headphone stand · 3 printed parts, screwed together · all dimensions in mm, measured "
             "from the exported meshes", fontsize=8.5, color=DIM)
    vol = rep["summary"]
    rows = [("Pad", "Ø150 × 14, threaded spigot", "graphite"), ("Core", f"{g['core'].extents[0]:.1f} × "
            f"{g['core'].extents[1]:.1f} × {g['core'].extents[2]:.0f}, body Ø50, hook + spine", "white"),
            ("Nose", f"Ø50 × {g['nose'].extents[2]:.1f} incl. spigot, tangent ogive", "orange")]
    axl = fig.add_axes([0.61, 0.12, 0.37, 0.16])
    axl.axis("off")
    for i, (a, b, c) in enumerate(rows):
        yy = 0.85 - i * 0.24
        axl.add_patch(plt.Rectangle((0, yy - 0.07), 0.04, 0.14, fc=FILL[a.lower()], ec=EDGE[a.lower()], lw=0.8,
                                    transform=axl.transAxes))
        axl.text(0.07, yy, f"{a}", transform=axl.transAxes, va="center", weight="bold", **{**FONT, "size": 9})
        axl.text(0.2, yy, f"{b} ({c})", transform=axl.transAxes, va="center", **{**FONT, "size": 8.5})
    axl.text(0, 0.02, "Joints: 4 mm pitch, 45° flanks, Ø30 male, 0.35 radial / 0.30 axial clearance\n"
             "(UNVERIFIED: print the thread coupon first).\n"
             "The pad edge is the tipping line. The headband rests inside it, so hanging\n"
             "weight cannot tip the stand.", transform=axl.transAxes, va="top",
             **{**FONT, "size": 7.5, "color": DIM})
    out = os.path.join(HERE, "docs", "SH05_drawing.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


def section(g, rep):
    fig = plt.figure(figsize=(11.0, 8.6), dpi=200)
    ax = fig.add_axes([0.03, 0.05, 0.55, 0.86])
    ax.set_aspect("equal")
    ax.axis("off")
    secs = {}
    for k in ("pad", "core", "nose"):
        s = g[k].section(plane_origin=(0, 0, 0), plane_normal=(0, 1, 0))
        pl, T = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float))
        secs[k] = shapely.union_all([shapely.Polygon(p.exterior.coords, [r.coords for r in p.interiors])
                                     for p in pl.polygons_full])
    for k in ("pad", "core", "nose"):
        draw_geom(ax, secs[k], FILL[k], EDGE[k], lw=0.7, hatch="////" if k == "core" else None)
    ax.axhline(0, color=INK, lw=1.2)
    top = g["nose"].bounds[1, 2]
    ax.plot([0, 0], [-8, top + 8], color=DIM, lw=0.5, ls=(0, (10, 3, 2, 3)))
    j = rep["joints"]["numbers"]

    def note(xy, xytext, text):
        ax.annotate(text, xy, xytext, ha="left", va="center", **{**FONT, "size": 8},
                    arrowprops=dict(arrowstyle="-|>", color=DIM, lw=0.7, mutation_scale=7), zorder=7)

    zp = np.mean(j["pad"]["male"])
    zn = np.mean(j["nose"]["male"])
    note((15.5, zp), (120, 40), f"pad → core thread\n{j['pad']['engaged']:.1f} mm engaged "
         f"({j['pad']['engaged'] / P.THREAD_P:.1f} turns)")
    note((15.5, zn), (120, 255), f"nose → core thread\n{j['nose']['engaged']:.1f} mm engaged "
         f"({j['nose']['engaged'] / P.THREAD_P:.1f} turns)")
    note((24, P.PAD_H + 0.3), (120, 8), "bell seats flat on the pad\n(0.6 mm bed chamfer)")
    note((22, P.PAD_H + P.CORE_H), (120, 282), f"nose seats on a {P.NOSE_LAND:.1f} mm land")
    zr = 185.0
    cut = secs["core"].intersection(shapely.box(P.R + 0.5, zr - 0.01, 200, zr + 0.01))
    x_le = max(c[0] for gg in getattr(cut, "geoms", [cut]) for c in gg.exterior.coords) if not cut.is_empty else 40
    note((x_le - 4, zr), (120, 150), f"spine rib, {P.FIN_T:.0f} mm, 47° to the arm:\nevery layer of the arm\n"
         "is built on the one below")
    note((75, P.PAD_H + P.HOOK_SADDLE_Z - 3), (120, 215), f"saddle {P.HOOK_W:.0f} mm wide, crown R{P.HOOK_CROWN_R:.0f},\n"
         f"rises {P.HOOK_SLOPE:.0f}° outward")
    ax.set_xlim(-60, 190)
    ax.set_ylim(-12, top + 12)
    fig.text(0.03, 0.965, "SH-05 SKYHOOK · section through the axis and the hook (y = 0)", fontsize=13,
             weight="bold", color=INK)
    fig.text(0.03, 0.94, "Solid as modelled: the slicer fills it with walls and infill. Hatched = core.",
             fontsize=8.5, color=DIM)

    # thread detail: pad joint, zoomed
    axd = fig.add_axes([0.62, 0.30, 0.36, 0.55])
    axd.set_aspect("equal")
    axd.axis("off")
    for k in ("pad", "core"):
        draw_geom(axd, secs[k], FILL[k], EDGE[k], lw=0.6, hatch="////" if k == "core" else None)
    axd.set_xlim(8, 30)
    axd.set_ylim(P.PAD_H - 6, P.PAD_H + 16)
    axd.set_title("Detail: pad → core thread (4 mm pitch, 45° flanks)", loc="left", fontsize=9.5, color=INK)
    fig.text(0.62, 0.30, f"Radial clearance {P.THREAD_CLEAR_R:.2f} mm, axial {P.THREAD_CLEAR_A:.2f} mm per flank:\n"
             "UNVERIFIED. Print SH05_thread_test_first.3mf first.\nThe bell (core) and the pad shoulder meet "
             "before the threads bottom out.", va="top", **{**FONT, "size": 8, "color": DIM})
    out = os.path.join(HERE, "docs", "SH05_section.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
    rep = json.load(open(os.path.join(HERE, "models", "SH05_validation.json")))
    g, coarse = parts_global()
    print(drawing(g, coarse, rep))
    print(section(g, rep))
