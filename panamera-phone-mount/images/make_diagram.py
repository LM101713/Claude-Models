"""Schematic of the console edge: what to measure, and how the clip would hold. Not to scale."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from shapely.geometry import LineString, Polygon as Polygon2, box
from shapely.ops import unary_union

INK, RED, PAD, PANEL, MESH, CARPET, CLIP = "#1b1f24", "#c8102e", "#d9d2c5", "#4a5058", "#8a9099", "#b9b2a6", "#2b6cb0"
fig, axes = plt.subplots(1, 2, figsize=(15, 8.6))

# outer skin of the padded edge: up the seam face, over the top, down the side to the lower edge
OUT = [(0.25, 5.7), (0.25, 7.2), (0.55, 7.8), (1.3, 7.95), (2.3, 7.8), (2.8, 7.35), (2.98, 6.6), (3.05, 5.0), (2.95, 3.4), (2.8, 2.5)]


def smooth(p, n=12):
    p = np.array(p, float)
    for _ in range(3):
        q = np.repeat(p, 2, 0)[1:-1]
        a, b = q[::2], q[1::2]
        p = np.vstack([p[:1], np.column_stack([a * .75 + b * .25, a * .25 + b * .75]).reshape(-1, 2), p[-1:]])
    return p


def base(ax):
    ax.add_patch(Polygon([(-3.2, 7.35), (0.0, 7.35), (0.0, 5.7), (-0.35, 5.7), (-0.35, 6.9), (-3.2, 6.9)], fc=PANEL, ec=INK, lw=1.5))
    outer = smooth(OUT)
    pad = LineString(outer).buffer(-0.42, single_sided=True)
    ax.add_patch(Polygon(np.array(pad.exterior.coords), fc=PAD, ec=INK, lw=1.5))
    ax.add_patch(Rectangle((1.55, 1.0), 0.18, 2.5, fc=MESH, ec=INK, lw=1, hatch="xx"))
    ax.add_patch(Rectangle((-3.2, 0.2), 9.6, 0.8, fc=CARPET, ec=INK, lw=1))
    ax.text(-3.1, 7.6, "Button panel", fontsize=12, color=INK)
    ax.text(0.85, 6.7, "Padded\nleather\nconsole\nedge", fontsize=11.5, color=INK, va="top")
    ax.annotate("Dark mesh strip,\nset back under the edge", (1.55, 1.9), (-3.1, 2.3), fontsize=11.5, va="center", arrowprops=dict(arrowstyle="-", color=INK))
    ax.text(-3.1, 0.6, "Carpet", fontsize=11.5, va="center")
    ax.set_xlim(-3.4, 6.5); ax.set_ylim(0, 10.1); ax.set_aspect("equal"); ax.axis("off")
    return outer


def tag(ax, xy, s):
    ax.text(*xy, s, color="white", fontsize=14, weight="bold", ha="center", va="center", bbox=dict(boxstyle="circle,pad=0.28", fc=RED, ec="none"), zorder=9)


def dim(ax, a, b):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color=RED, lw=2.2, shrinkA=0, shrinkB=0), zorder=8)


ax = axes[0]
base(ax)
ax.set_title("What to measure", fontsize=17, weight="bold", loc="left")
for x in (0.0, 0.25):
    ax.plot([x, x], [7.4, 9.0], color=RED, lw=1, ls=":")
ax.annotate("", (0.0, 8.75), (-0.75, 8.75), arrowprops=dict(arrowstyle="->", color=RED, lw=2.2))
ax.annotate("", (0.25, 8.75), (1.0, 8.75), arrowprops=dict(arrowstyle="->", color=RED, lw=2.2)); tag(ax, (0.12, 9.45), "A")
dim(ax, (0.125, 7.3), (0.125, 5.7)); tag(ax, (-0.95, 6.2), "B"); ax.plot([-0.62, 0.1], [6.2, 6.4], color=RED, lw=1)
ax.plot([2.98, 2.98], [7.0, 9.0], color=RED, lw=1, ls=":"); dim(ax, (0.25, 8.3), (2.98, 8.3)); tag(ax, (1.7, 8.85), "C")
for y in (7.95, 2.5):
    ax.plot([2.9, 4.0], [y, y], color=RED, lw=1, ls=":")
dim(ax, (3.75, 7.95), (3.75, 2.5)); tag(ax, (4.3, 5.2), "D")
dim(ax, (2.36, 2.3), (2.84, 2.3)); tag(ax, (2.95, 1.5), "E"); ax.plot([2.6, 2.8], [2.25, 1.75], color=RED, lw=1)
dim(ax, (1.75, 2.75), (2.42, 2.75)); tag(ax, (0.6, 3.6), "F"); ax.plot([0.9, 2.0], [3.45, 2.8], color=RED, lw=1)
ax.add_patch(Polygon([(5.5, 1.0), (5.3, 4.2), (5.7, 4.9), (6.5, 5.0), (6.5, 1.0)], fc="#efeae0", ec=INK, lw=1.3)); ax.text(5.95, 3.0, "Seat", ha="center", fontsize=12)
dim(ax, (3.05, 4.4), (5.32, 4.4)); tag(ax, (4.75, 3.85), "G")

ax = axes[1]
outer = base(ax)
ax.set_title("How the clip would hold (Concept A)", fontsize=17, weight="bold", loc="left")
over = LineString(outer[outer[:, 1] > 2.45])
band = over.buffer(0.34, single_sided=True).difference(over.buffer(0.06, single_sided=True))
band = band.difference(box(-1, 5, 0.24, 7.5))
tongue = box(0.07, 6.0, 0.18, 7.55)
hook = Polygon2([(3.03, 2.6), (2.98, 2.1), (2.0, 2.1), (2.0, 2.95), (2.2, 2.95), (2.2, 2.4), (2.84, 2.4), (2.86, 2.6)])
clip = unary_union([band.buffer(0.02), tongue, hook])
clip = max(clip.geoms, key=lambda g: g.area) if clip.geom_type == "MultiPolygon" else clip
ax.add_patch(Polygon(np.array(clip.exterior.coords), fc=CLIP, ec=INK, lw=1.3, alpha=.92, zorder=5))
ax.add_patch(Polygon([(1.2, 8.15), (1.7, 8.15), (2.5, 9.3), (3.4, 9.75), (3.2, 10.0), (2.2, 9.6)], fc=CLIP, ec=INK, lw=1.3, alpha=.55, zorder=4))
kw = dict(fontsize=12, arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.8), color=INK, zorder=9)
ax.annotate("1  Thin tongue\nsits in the seam", (0.13, 7.0), (-3.2, 9.2), **kw)
ax.annotate("2  Hook goes under\nthe lower edge", (2.7, 2.25), (3.5, 1.55), va="center", **kw)
ax.annotate("3  Printed wedge takes\nup the slack, in place\nof adhesive tape", (3.32, 4.6), (3.75, 5.3), va="center", **kw)
ax.annotate("Arm to phone cradle", (3.2, 9.7), (3.75, 9.0), va="center", **kw)
fig.text(0.5, 0.02, "Schematic only, not to scale. Section seen from the back of the car, passenger side on the right (left-hand drive). Shapes read from ProClip's install photos; no dimension is implied.",
         ha="center", fontsize=11.5, color="#555")
fig.subplots_adjust(left=.02, right=.98, top=.93, bottom=.06, wspace=.04)
fig.savefig(Path(__file__).with_name("measure.png"), dpi=130, facecolor="white")
