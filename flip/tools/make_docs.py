#!/usr/bin/env python3
"""
Engineering figures, cut from the exported STL files (not redrawn by hand).

    pip install manifold3d numpy matplotlib
    python tools/make_docs.py
"""

import json
import math
import os
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import PathPatch  # noqa: E402
from matplotlib.path import Path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fl import kinematics as K  # noqa: E402
from fl import validate as V  # noqa: E402
from fl.params import D, P, arm_separation, tilt_from_play, wing_offset  # noqa: E402

OUT = os.path.join(ROOT, "docs")
INK, MUTE, OR = "#26282C", "#6B6E75", "#E85A0C"
FILL = {"Shell": "#4A4D54", "Lid": "#33353A", "Arm": "#FF6A13", "Base": "#D8D3C8", "Tray_Grid": "#EDE9E0", "Tray_Lanes": "#EDE9E0"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": MUTE,
                     "axes.labelcolor": INK, "xtick.color": MUTE, "ytick.color": MUTE})


def load():
    """Every exported part, turned back from the bed into the use frame."""
    with open(os.path.join(ROOT, "models", "FL05_parts.json")) as f:
        meta = json.load(f)
    return {k: V.tf(V.solid(*V.load_stl(os.path.join(ROOT, "models", "stl", i["file"]))), np.linalg.inv(np.array(i["bed"])))
            for k, i in meta.items()}


def cut(m, axis, at):
    """Section polygons. axis 'y' -> (x, z); axis 'z' -> (x, y); axis 'x' -> (y, z)."""
    if axis == "y":
        m = m.rotate([90, 0, 0])  # (x, y, z) -> (x, -z, y)
        return [np.column_stack([q[:, 0], -q[:, 1]]) for q in m.slice(at).to_polygons()]
    if axis == "x":
        m = m.rotate([0, -90, 0])  # (x, y, z) -> (-z, y, x)
        return [np.column_stack([q[:, 1], -q[:, 0]]) for q in m.slice(at).to_polygons()]
    return [np.asarray(q) for q in m.slice(at).to_polygons()]


def draw(ax, polys, fc, ec=INK, lw=0.7, z=1, alpha=1.0, hatch=None):
    if not polys:
        return
    vs, cs = [], []
    for q in polys:
        vs += [*q, q[0]]
        cs += [Path.MOVETO] + [Path.LINETO] * (len(q) - 1) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(vs, cs), fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha, hatch=hatch))


def outline(m, axis):
    if axis == "y":
        pr = m.rotate([90, 0, 0]).project()
        return [np.column_stack([q[:, 0], -q[:, 1]]) for q in pr.to_polygons()]
    if axis == "x":
        pr = m.rotate([0, -90, 0]).project()
        return [np.column_stack([q[:, 1], -q[:, 0]]) for q in pr.to_polygons()]
    return [np.asarray(q) for q in m.project().to_polygons()]


def dim(ax, a, b, text, off=0.0, vertical=False, fs=8.5):
    """Dimension line between a and b along x (or along y if vertical), at offset `off`."""
    kw = dict(arrowstyle="<|-|>", lw=0.8, color=INK, shrinkA=0, shrinkB=0, mutation_scale=7)
    if vertical:
        for p in (a, b):
            ax.plot([p[0], off], [p[1], p[1]], color=MUTE, lw=0.5)
        ax.annotate("", (off, a[1]), (off, b[1]), arrowprops=kw)
        ax.text(off, (a[1] + b[1]) / 2, text, rotation=90, ha="center", va="center", fontsize=fs,
                bbox=dict(fc="white", ec="none", pad=1.2))
    else:
        for p in (a, b):
            ax.plot([p[0], p[0]], [p[1], off], color=MUTE, lw=0.5)
        ax.annotate("", (a[0], off), (b[0], off), arrowprops=kw)
        ax.text((a[0] + b[0]) / 2, off, text, ha="center", va="center", fontsize=fs, bbox=dict(fc="white", ec="none", pad=1.2))


def blank(ax):
    ax.set_aspect("equal")
    ax.axis("off")


def fig_mechanism(M):
    fig, axs = plt.subplots(3, 1, figsize=(10, 10.6), gridspec_kw=dict(height_ratios=[1, 1.12, 1]))
    for ax, th, title in zip(axs, (135, 90, 45), ("Closed: arms at 135°, resting", "Top of the arc: arms at 90°",
                                                  "Open: arms at 45°, resting")):
        inst = K.assembly(th, th)
        for k, (part, m) in inst.items():
            if part == "Arm" and k.endswith("_B"):
                continue
            s = V.tf(M[part], m)
            y = -(D.Y_ARM0 + 2.0) if part == "Arm" else (-(D.Y_SKIRT + 0.6) if part == "Shell" else -20.0)
            if part == "Shell":
                draw(ax, outline(s, "y"), "#C9CBD0", INK, 0.9, 1, 0.55)
                draw(ax, cut(s, "y", -20.0), FILL[part], INK, 0.5, 2)
            elif part == "Arm":
                draw(ax, outline(s, "y"), FILL[part], INK, 0.7, 6)
            else:
                draw(ax, cut(s, "y", y), FILL[part], INK, 0.5, 3)
        ax.plot([-160, 160], [0, 0], color=INK, lw=1.2, zorder=0)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold", color=INK)
        for sx in (1, -1):
            dx, dz = wing_offset(th)
            for (xb, zb), (xw, zw) in zip(D.BASE_PINS, D.WING_PINS):
                for q in ((sx * xb, zb), (sx * (xw + dx), zw + dz)):
                    ax.plot(*q, "o", ms=3.2, color="white", mec=INK, mew=0.8, zorder=8)
        blank(ax)
        ax.set_xlim(-172, 172)
    ax = axs[0]
    ax.set_ylim(-20, 82)
    dim(ax, (-75, 0), (75, 0), "150", -12)
    dim(ax, (75, 0), (75, 65), "65", 90, True)
    ax = axs[1]
    ax.set_ylim(-6, 92)
    # path of one shell pin
    t = np.radians(np.linspace(135, 45, 60))
    xb, zb = D.BASE_PINS[0]
    ax.plot(xb + D.L * np.cos(t), zb + D.L * np.sin(t), "--", color=OR, lw=1.2, zorder=9)
    ax.annotate("path of a shell pin", (xb + D.L * math.cos(math.radians(110)), zb + D.L * math.sin(math.radians(110))),
                (0, 84), fontsize=8.5, color=OR, ha="center", arrowprops=dict(arrowstyle="-", color=OR, lw=0.8))
    dim(ax, (108, 0), (108, D.RISE), "", 128, True)
    ax.text(131, D.RISE / 2, f"{D.RISE:.1f} lift", va="center", fontsize=8.5)
    ax = axs[2]
    ax.set_ylim(-20, 82)
    W = 75 + 2 * P.TRAVEL_HALF
    dim(ax, (-W, 0), (W, 0), f"{2 * W:.0f}", -12)
    dim(ax, (-2 * P.TRAVEL_HALF, 65), (2 * P.TRAVEL_HALF, 65), f"{4 * P.TRAVEL_HALF:.0f} clear opening", 74)
    fig.text(0.5, 0.01, "Vertical section 20 mm in front of centre. The front arms and the shell outline are drawn over it. Cut from the exported STL files.",
             ha="center", fontsize=8.5, color=MUTE)
    fig.tight_layout(rect=(0, 0.025, 1, 1))
    fig.savefig(os.path.join(OUT, "FL05_mechanism.png"), dpi=170)
    plt.close(fig)


def fig_drawing(M):
    fig, axs = plt.subplots(2, 2, figsize=(13, 9.6), gridspec_kw=dict(width_ratios=[1.25, 1], height_ratios=[1, 1.15]))
    # base, front view with pivots
    ax = axs[0, 0]
    draw(ax, outline(M["Base"], "y"), "#F0EDE6", INK, 1.0)
    x = D.X_BASE
    for sx in (1, -1):
        for xb, zb in D.BASE_PINS:
            ax.add_patch(plt.Circle((sx * xb, zb), D.SEAT_R, fc="white", ec=INK, lw=0.9, zorder=3))
            ax.plot(sx * xb, zb, "+", color=OR, ms=9, zorder=4)
    dim(ax, (-x, 0), (x, 0), f"{2 * x:.1f}", -11)
    dim(ax, (-D.XB_IN, 15), (D.XB_IN, 15), f"{2 * D.XB_IN:.1f}", 40)
    dim(ax, (-P.XB_OUT, 8), (P.XB_OUT, 8), f"{2 * P.XB_OUT:.1f}", 49)
    dim(ax, (-x, 0), (-x, P.BASE_H), f"{P.BASE_H:.0f}", -84, True)
    dim(ax, (P.XB_OUT, 0), (P.XB_OUT, P.ZB_OUT), f"{P.ZB_OUT}", 82, True, 7.5)
    dim(ax, (D.XB_IN, 0), (D.XB_IN, D.ZB_IN), f"{D.ZB_IN:.1f}", 92, True, 7.5)
    ax.text(0, 13, f"8 bores Ø{2 * D.SEAT_R:.1f}\n(4 per long side)", ha="center", va="center", fontsize=8.5)
    ax.set_title("Base: pivot positions, seen from the front", loc="left", fontsize=10.5, fontweight="bold")
    ax.set_xlim(-96, 100), ax.set_ylim(-18, 57), blank(ax)
    # shell inside view
    ax = axs[0, 1]
    draw(ax, outline(M["Shell"], "y"), "#E6E7EA", MUTE, 0.7, 0)
    draw(ax, cut(M["Shell"], "y", D.Y_SKIRT + 1.0), "#8C9098", INK, 0.8, 1)
    ax.text(50, 24, "wall below is 2.2 thick\nso the arms can swing past", fontsize=8, ha="center", va="center")
    for xw, zw in D.WING_PINS:
        ax.plot(xw, zw, "+", color=OR, ms=9, zorder=4)
    xw, zw = D.WING_PINS[1]
    dim(ax, (0, 30), (xw, zw), f"{xw:.1f}", 20)
    dim(ax, (P.W / 2, 0), (xw, zw), f"{zw:.1f}", 84, True)
    dim(ax, (P.W / 2, 0), (D.WING_PINS[0][0], D.WING_PINS[0][1]), f"{D.WING_PINS[0][1]:.1f}", 93, True)
    dim(ax, (0, 65), (D.WING_PINS[0][0], 48), f"{P.XW_IN}", 71, False, 7.5)
    ax.annotate(f"entry slot {2 * D.SLOT_H:.1f} high:\npasses the pin only when\nthe arm is level", (16, zw), (3, 6), fontsize=8,
                arrowprops=dict(arrowstyle="-", lw=0.7, color=INK))
    ax.set_title("Shell: pin seats in the back wall", loc="left", fontsize=10.5, fontweight="bold")
    ax.set_xlim(-6, 100), ax.set_ylim(-4, 77), blank(ax)
    # arm plan
    ax = axs[1, 0]
    arm = outline(M["Arm"], "z")
    draw(ax, arm, "#FFB184", INK, 1.0)
    dim(ax, (0, D.Y_LUG0), (D.L, D.Y_LUG0), f"{D.L:.2f} between pins", D.Y_LUG0 - 6)
    dim(ax, (-3.5, D.Y_ARM0), (-3.5, D.Y_ARM1), f"{P.ARM_T:.0f}", -8, True, 8)
    dim(ax, (-3.5, D.Y_LUG0), (-3.5, D.Y_PIN), f"{D.Y_PIN - D.Y_LUG0:.1f}", -13, True, 8)
    dim(ax, (D.L - P.PIN_R, D.Y_PIN), (D.L + P.PIN_R, D.Y_PIN), f"Ø{2 * P.PIN_R:.0f}", D.Y_PIN + 3.5, False, 8)
    ax.text(D.L / 2, (D.Y_ARM0 + D.Y_ARM1) / 2, f"prints lying like this, {2 * P.FLAT:.1f} high", ha="center", va="center", fontsize=8.5)
    ax.annotate("lug: locks behind the base wall", (4.2, (D.Y_LUG0 + D.Y_LUG1) / 2), (12, D.Y_LUG0 - 1.5), fontsize=8,
                arrowprops=dict(arrowstyle="-", lw=0.7, color=INK))
    ax.set_title("Arm: one part, used eight times", loc="left", fontsize=10.5, fontweight="bold")
    ax.set_xlim(-17, 57), ax.set_ylim(33.5, 60), blank(ax)
    # overall, side section
    ax = axs[1, 1]
    at = 40.0
    for k in ("Shell", "Lid", "Tray_Grid", "Base"):
        draw(ax, cut(M[k], "x", at), FILL[k] if k != "Base" else "#D8D3C8", INK, 0.6, 2)
    dim(ax, (-55, 0), (55, 0), "110", -9)
    yb = D.Y_BASE
    dim(ax, (-yb, P.BASE_H), (yb, P.BASE_H), f"base {2 * yb:.0f}", 20)
    dim(ax, (55, 0), (55, 65), "65", 64, True)
    ax.text(0, 46, "tray", ha="center", fontsize=8.5)
    ax.annotate("arm layer,\n4.6 each side", (49.5, 24), (16, 10), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.7, color=INK))
    ax.set_title("Closed box, section through the right half", loc="left", fontsize=10.5, fontweight="bold")
    ax.set_xlim(-62, 70), ax.set_ylim(-14, 72), blank(ax)
    fig.text(0.5, 0.012, "FL-05 THE FLIP · dimensions in mm · outlines cut from the exported STL files · not yet printed", ha="center", fontsize=9, color=MUTE)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(OUT, "FL05_drawing.png"), dpi=170)
    plt.close(fig)


def fig_pivot(M):
    fig = plt.figure(figsize=(13, 8.6))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.35, 1])
    ax = fig.add_subplot(gs[0, :])
    # horizontal cut through an arm lying level: the full stack of the joint. Drawn for assembly at 0 deg.
    z = P.ZB_OUT
    ox, oz = wing_offset(0)
    draw(ax, cut(M["Base"], "z", z), "#D8D3C8", INK, 0.8, 1)
    draw(ax, cut(V.tf(M["Shell"], K.T(ox, 0, oz)), "z", z), "#8C9098", INK, 0.8, 1)
    draw(ax, cut(V.tf(M["Arm"], K.arm_matrix(D.BASE_PINS[1], 1, 0.0)), "z", z), "#FF6A13", INK, 0.8, 2)
    for text, tip, at in (("base wall, 2.4 thick", (70.5, 46.2), (84, 45)), ("lug, turned behind the wall", (69.4, 43.6), (84, 42)),
                          ("inner skin 1.2:\nkeeps small parts out", (62, 41.9), (47, 37)),
                          ("shell wall 3.4, pin seat 2.2 deep", (113, 54.4), (96, 58.3)),
                          ("0.3 gap", (111, 53.35), (96, 56.4)),
                          ("shell seam wall", (81.5, 39), (87, 38.2))):
        ax.annotate(text, tip, at, fontsize=8.5, va="center", arrowprops=dict(arrowstyle="-", lw=0.7, color=INK), zorder=9)
    ax.text(88, 49.3, "arm 4.0", ha="center", va="center", fontsize=9, zorder=5)
    ax.set_xlim(45, 119), ax.set_ylim(35, 60), blank(ax)
    ax.set_title("Both joints of one arm, cut horizontally (arm level, as assembled)", loc="left", fontsize=10.5, fontweight="bold")
    # keyed pin, four states, in the shell frame
    th_list = ((0, "Entry (0°): flats line up"), (45, "Open (45°): trapped"),
               (90, "Top of arc (90°): trapped"), (135, "Closed (135°): trapped"))
    ys = D.Y_SKIRT + 1.3
    for i, (th, t) in enumerate(th_list):
        a = fig.add_subplot(gs[1, i])
        ox, oz = wing_offset(th)
        draw(a, cut(M["Shell"], "y", ys), "#8C9098", INK, 0.8, 1)
        arm_ = V.tf(M["Arm"], K.T(-ox, 0, -oz) @ K.arm_matrix(D.BASE_PINS[1], 1, th))
        draw(a, cut(arm_, "y", ys), "#FF6A13", INK, 0.9, 3)
        xw, zw = D.WING_PINS[1]
        a.set_xlim(xw - 13, xw + 7), a.set_ylim(zw - 7, zw + 7)
        blank(a)
        a.set_title(t, fontsize=9.5, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "FL05_joint.png"), dpi=170)
    plt.close(fig)


def fig_charts():
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.1))
    th = np.linspace(135, 45, 181)
    ax = axs[0]
    f = -1 / np.tan(np.radians(th))  # horizontal pull / weight: + resists opening
    ax.axhline(0, color=MUTE, lw=0.8)
    ax.fill_between(th, f, 0, where=th > 90, color="#FFD9C2", lw=0)
    ax.fill_between(th, f, 0, where=th < 90, color="#DDE1E6", lw=0)
    ax.plot(th, f, color=OR, lw=2.2)
    ax.text(119, 0.16, "you pull", fontsize=9.5)
    ax.text(70, -0.24, "its weight\ncarries it", fontsize=9.5)
    ax.set_xlim(135, 45)
    ax.set_xticks([135, 120, 105, 90, 75, 60, 45])
    ax.set_xlabel("arm angle (°), opening left to right")
    ax.set_ylabel("sideways pull ÷ weight of the half")
    ax.set_title("Gravity holds both ends", loc="left", fontweight="bold", fontsize=10.5)
    ax = axs[1]
    for c, col, n in ((0.35, "#8A8D94", "Loose, 0.35"), (0.25, OR, "Standard, 0.25"), (0.15, INK, "Snug, 0.15")):
        y = [tilt_from_play(t, c) for t in th]
        ax.plot(th, y, color=col, lw=2.2)
        ax.text(46, y[-1] + 0.07, n, ha="right", va="bottom", fontsize=8.5, color=INK)
    ax.axvspan(135, 126, color="#ECEDEF", lw=0)
    ax.axvspan(50, 45, color="#ECEDEF", lw=0)
    ax.text(130.5, 0.25, "on desk", rotation=90, ha="center", fontsize=8.5, color=MUTE)
    ax.set_xlim(135, 45), ax.set_ylim(0, 6.2)
    ax.set_xticks([135, 120, 105, 90, 75, 60, 45])
    ax.set_xlabel("arm angle (°)")
    ax.set_ylabel("largest tilt in the air (°)")
    ax.set_title("What joint play costs (radial play, mm)", loc="left", fontweight="bold", fontsize=10.5)
    for a in axs:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "FL05_charts.png"), dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    M = load()
    fig_mechanism(M)
    fig_drawing(M)
    fig_pivot(M)
    fig_charts()
    print("figures written to docs/")
