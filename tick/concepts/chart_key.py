"""Chart: thumb force on the key against stroke, from the concept-B model."""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

import calibre_sim as C
from params import B

for f in ("Regular", "SemiBold"):
    fm.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{f}.otf")
plt.rcParams["font.family"] = "Inter"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SER = (("FREE", "#257de0", "FREE: only the return spring"), ("SOFT", "#f47230", "SOFT"), ("HARD", "#00b894", "HARD"))

fig, ax = plt.subplots(figsize=(8.4, 4.7), dpi=200)
for mode, col, lab in SER:
    r, _ = C.press(mode)
    n = len(r) // 2 + 1
    s, F = r[:n, 0], r[:n, 1]
    k = 2
    F = [sorted(F[max(0, i - k):i + k + 1])[len(F[max(0, i - k):i + k + 1]) // 2] for i in range(n)]
    ax.plot(s, F, color=col, lw=2, solid_capstyle="round", label=mode)
    i = max(range(n), key=lambda j: F[j])
    if mode != "FREE":
        ax.annotate(f"{lab} peak {F[i]:.1f} N", (s[i], F[i]), xytext=(-12, 3) if mode == "HARD" else (8, -38), textcoords="offset points",
                    ha="right" if mode == "HARD" else "center", color=INK, fontsize=9.5)
        ax.plot([s[i]], [F[i]], "o", ms=6, color=col, mec="white", mew=1.5)
        print(mode, round(s[i], 2), round(F[i], 2))
ax.annotate("half-way point: the wheel jumps\nahead to the next tick (the click)", (1.89, 0.98), xytext=(1.70, 3.6), fontsize=9.5, color=INK2, va="center",
            arrowprops=dict(arrowstyle="-", color="#9c9c9c", lw=0.8))
ax.set_xlim(0, B.STROKE)
ax.set_ylim(0, 6)
ax.set_xlabel("key travel under the thumb, mm", color=INK2, fontsize=9.5)
ax.set_ylabel("thumb force, N", color=INK2, fontsize=9.5)
ax.grid(axis="y", color=GRID, lw=0.8)
ax.set_axisbelow(True)
for sp in ("top", "right", "left"):
    ax.spines[sp].set_visible(False)
ax.spines["bottom"].set_color("#c8c8c8")
ax.tick_params(colors=INK2, length=0, labelsize=9.5)
ax.legend(frameon=False, fontsize=9.5, loc="upper left", labelcolor=INK, title="Slider position", title_fontsize=9.5, alignment="left")
ax.set_title("The slider changes how hard the key clicks", loc="left", fontsize=13, fontweight="semibold", color=INK, pad=22)
ax.text(0, 1.03, "Down-stroke, concept B. Frictionless quasi-static model, PLA assumed. Not measured.", transform=ax.transAxes, fontsize=9, color=INK2)
fig.tight_layout()
fig.savefig(sys.argv[1])
