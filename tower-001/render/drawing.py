#!/usr/bin/env python3
"""Dimensioned three-view drawing of the TOWER 001 M1 module, projected from the real CAD.

    python render/drawing.py      -> renders/08_drawing.png

Each view is the union of the module's triangles projected onto the view plane (a silhouette,
no hidden lines), so every outline and opening is the exported geometry, not a redraw.
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tower001 as tw  # noqa: E402

OUT = HERE.parent / "renders"
INK, FILL, ACC, DIM = "#16181c", "#3a3d44", "#ff6a13", "#4a4f59"


def silhouette(mesh, axes):
    """Union of all triangles projected onto the two given axes (0 = x, 1 = y, 2 = z)."""
    tris = mesh.triangles[:, :, axes]
    polys = []
    for t in tris:
        a = 0.5 * abs((t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1]))
        if a > 1e-4:
            polys.append(Polygon(t).buffer(0.02, join_style=2))
    return unary_union(polys).buffer(-0.02, join_style=2)


def draw(ax, geom):
    geoms = getattr(geom, "geoms", [geom])
    for g in geoms:
        xs, ys = g.exterior.xy
        ax.fill(xs, ys, color=FILL, ec=INK, lw=0.7, zorder=2)
        for h in g.interiors:
            hx, hy = h.xy
            ax.fill(hx, hy, color="white", ec=INK, lw=0.6, zorder=3)


def dim(ax, p0, p1, off, text, side=1, fs=8.5):
    """Linear dimension between p0 and p1, offset perpendicular by off (mm)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * off
    a, b = p0 + n, p1 + n
    for p, q in ((p0, a), (p1, b)):
        ax.plot([p[0], q[0] + np.sign(off) * n[0] / max(abs(off), 1e-9) * 2],
                [p[1], q[1] + np.sign(off) * n[1] / max(abs(off), 1e-9) * 2], color=DIM, lw=0.5, zorder=4)
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=0.7,
                                                    shrinkA=0, shrinkB=0, mutation_scale=7), zorder=5)
    m = (a + b) / 2
    ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90 or ang < -90:
        ang -= 180
    t = n / max(np.linalg.norm(n), 1e-9) * 3.2 * side
    ax.text(m[0] + t[0], m[1] + t[1], text, rotation=ang, ha="center", va="center", fontsize=fs,
            color=INK, zorder=6, bbox=dict(fc="white", ec="none", pad=0.6))


def note(ax, xy, txt, dx, dy, fs=8):
    ax.annotate(txt, xy=xy, xytext=(xy[0] + dx, xy[1] + dy), fontsize=fs, color=INK,
                arrowprops=dict(arrowstyle="-", color=ACC, lw=0.8), zorder=7,
                ha="left" if dx >= 0 else "right", va="center")
    ax.plot(*xy, "o", color=ACC, ms=3, zorder=8)


def main():
    P = tw.Params()
    D = P.d()
    a, Dp, H, ym, fd = D["a"], D["D"], D["H"], D["y_mid"], P.floor_d
    W = D["W"]
    module, info = tw.make_module(P, log=lambda *x: None)
    mesh = tw.to_mesh(module, 0.05, 0.3)
    sw = info["frame"]["side_window"]

    fig = plt.figure(figsize=(16.5, 11.7), dpi=150)
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 2, width_ratios=[W + 70, Dp + 70], height_ratios=[H + 75, Dp + 80],
                          left=0.04, right=0.98, top=0.90, bottom=0.04, wspace=0.08, hspace=0.12)
    axF, axS, axT = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 0])
    axN = fig.add_subplot(gs[1, 1])
    for ax in (axF, axS, axT, axN):
        ax.set_aspect("equal")
        ax.axis("off")

    # ---- FRONT (looking along +y; x to the right, z up) -------------------------------
    draw(axF, silhouette(mesh, [0, 2]))
    axF.set_xlim(-W / 2 - 30, W / 2 + 40)
    axF.set_ylim(-60, H + 40)
    axF.set_title("FRONT  (rear A-frame seen through the open front)", fontsize=10, loc="left", color=INK)
    dim(axF, (-W / 2, 0), (W / 2, 0), -16, f"{W:.1f}")
    dim(axF, (-a, H), (a, H), 14, f"{2 * a:.1f} clear opening (Ø{P.spool_d_max:.0f} + 2 × {P.side_clear})")
    dim(axF, (W / 2, 0), (W / 2, H), -16, f"{H:.1f} pitch")
    dim(axF, (W / 2, H), (W / 2, H + P.key_h), -34, f"+{P.key_h} keys", fs=7.5)
    dim(axF, (-P.lip_x, fd + P.lip_h), (P.lip_x, fd + P.lip_h), 22, f"{2 * P.lip_x:.0f} between the lips (the rim shows here)")
    note(axF, (-a + 20, fd - 1), f"floor {fd:.0f} mm deep: the spool sits on top of it", 30, -44)

    # ---- SIDE (right side, looking along -x; y to the right = front on the left) ------
    draw(axS, silhouette(mesh, [1, 2]))
    axS.set_xlim(-30, Dp + 40)
    axS.set_ylim(-35, H + 40)
    axS.set_title("SIDE  (front on the left)", fontsize=10, loc="left", color=INK)
    dim(axS, (0, 0), (Dp, 0), -16, f"{Dp:.1f}")
    dim(axS, (sw["y0"], sw["z0"]), (sw["y1"], sw["z0"]), 9, f"{sw['y1'] - sw['y0']:.1f}", fs=7.5)
    dim(axS, (Dp, sw["z0"]), (Dp, sw["z1"]), -16, f"{sw['z1'] - sw['z0']:.1f}", fs=7.5)
    note(axS, (ym + 20, sw["z0"] + 20 * math.tan(math.radians(P.win_slope)) - 8),
         f"A-frame ribs {P.rib_w:g} × {P.rib_d:g} at {P.win_slope:.0f}° (no support)", 30, -30)
    note(axS, (ym, H - P.apex_relief), "apex node + click post", -14, 30)
    note(axS, (P.pillar_y / 2, H + P.key_h), "dovetail key", -12, 18)

    # ---- TOP (looking down; x right, y up = front at the bottom) ----------------------
    draw(axT, silhouette(mesh, [0, 1]))
    for Dd, col, ls in ((P.spool_d_max, "#c8312b", "-"), (P.spool_d_min, "#14a3a0", "--")):
        R = Dd / 2
        yc = D["y_l"] + math.sqrt(R ** 2 - P.lip_x ** 2)
        th = np.linspace(0, 2 * np.pi, 361)
        axT.plot(R * np.cos(th), yc + R * np.sin(th), color=col, lw=1.0, ls=ls, zorder=6)
        axT.text(-W / 2 - 28, yc - R + (6 if Dd > 200 else -6), f"Ø{Dd:.0f} on the lips", color=col,
                 fontsize=7.5, zorder=7, ha="left", va="center")
    axT.set_xlim(-W / 2 - 30, W / 2 + 40)
    axT.set_ylim(-45, Dp + 35)
    axT.set_title("TOP  (front at the bottom; largest and smallest spool pulled to the lips)", fontsize=10,
                  loc="left", color=INK)
    dim(axT, (W / 2, 0), (W / 2, Dp), -16, f"{Dp:.1f}")
    R = P.spool_d_max / 2
    yc = D["y_l"] + math.sqrt(R ** 2 - P.lip_x ** 2)
    dim(axT, (0, 0), (0, yc - R), -40, f"{-(yc - R):.1f}", fs=7.5)
    note(axT, (0, yc - R), "rim protrudes 17.7–20.9 mm: pinch it to pull", 30, -14)
    note(axT, (P.ring_r * 0.7, ym + P.ring_r * 0.7), f"Ø{2 * P.ring_r:.0f} support ring:\nopen centre fits any hub",
         W / 2 - P.ring_r * 0.7 + 30, 50)

    # ---- notes panel ------------------------------------------------------------------
    rows = [
        ("Module", f"{W:.1f} × {Dp:.1f} × {H:.1f} mm  (+{P.key_h} keys, prints {H + P.key_h:.1f} tall)"),
        ("Pitch", f"{H:.1f} mm per spool  ·  10 modules = {10 * H / 1000:.2f} m"),
        ("Spools", f"Ø{P.spool_d_min:.0f}–{P.spool_d_max:.0f} × up to {P.spool_w_max:.0f} wide, lying flat"),
        ("Connection", "4 dovetail keys (drop, slide back 7.3, hook) + 2 fork clicks"),
        ("Walls", f"3 A-frames: {P.rib_w:g} × {P.rib_d:g} mm ribs, open ▲ windows"),
        ("Material", f"PLA or PETG · ≈{tw.MODULE_MASS_KG * 1000:.0f} g PLA · {tw.PRINT_TIME_NOTE}"),
        ("Supports", "none · floor on the bed, keys up"),
        ("Tolerances", "all clearances UNVERIFIED until the fit coupon is printed"),
    ]
    axN.set_xlim(0, 100)
    axN.set_ylim(0, 100)
    y = 92
    for k, v in rows:
        axN.text(2, y, k.upper(), fontsize=8, color=ACC, fontweight="bold", va="top")
        axN.text(24, y, v, fontsize=8.5, color=INK, va="top", wrap=True)
        y -= 10.5

    fig.text(0.04, 0.955, "ODD LAYER", fontsize=10, color="#6b7078", fontweight="bold")
    fig.text(0.04, 0.925, "TOWER 001  ·  M1 SPOOL MODULE", fontsize=17, color=INK, fontweight="bold")
    fig.text(0.98, 0.93, "mm  ·  projected from the exported CAD  ·  not to a printed part",
             fontsize=8.5, color="#6b7078", ha="right")
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "08_drawing.png", facecolor="white")
    print("wrote", OUT / "08_drawing.png")


if __name__ == "__main__":
    main()
