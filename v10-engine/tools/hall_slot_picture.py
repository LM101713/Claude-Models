"""docs/img/build/52_hall_slot.png: how to open the small slot in engine #1's printed oil pan (D129).

    python3.13 tools/hall_slot_picture.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import config as C  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle  # noqa: E402

OLD = dict(w=4.0, l=2.0, dx=3.3)            # the slot in the pan that is already printed
NEW = C.HALL_LEAD_SLOT
X = C.END_PLATE_OUTER_X


def main():
    ox0, ox1 = C.HALL_X + OLD["dx"] - OLD["l"] / 2, C.HALL_X + OLD["dx"] + OLD["l"] / 2
    nx0, nx1 = C.HALL_X + NEW["dx"] - NEW["l"] / 2, C.HALL_X + NEW["dx"] + NEW["l"] / 2
    assert abs(ox0 - nx0) < 0.05, "the new slot must start where the old one starts"
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 6.2), gridspec_kw=dict(width_ratios=[1.55, 1]))
    for ax in (a, b):
        ax.set_aspect("equal")
        ax.axis("off")
    a.add_patch(FancyBboxPatch((-X, -80), 2 * X, 160, boxstyle="round,pad=0,rounding_size=8", fc="#e9eaec", ec="#444", lw=2))
    for x, y in C.PAN_SCREWS:
        a.add_patch(Circle((x, y), 2.0, fc="white", ec="#444"))
    a.add_patch(Rectangle((nx0, -NEW["w"] / 2), nx1 - nx0, NEW["w"], fc="#ffd9d2", ec="#d8331b", lw=2))
    a.add_patch(Rectangle((ox0, -2), 2, 4, fc="#222"))
    a.text(-X + 4, 86, "BACK (round hole in this wall)", fontsize=12, ha="left")
    a.text(X - 4, 86, "FRONT (motor side)", fontsize=12, ha="right")
    a.text(0, -96, "The pan from above: the closed side, that goes against the crankcase", fontsize=12.5, ha="center")
    a.text(20, 0, "the 4 round holes are for the pan's screws", fontsize=10, color="#555", ha="center")
    a.annotate("cut here", (nx1 + 1, NEW["w"] / 2), (-46, 40), fontsize=14, color="#d8331b", weight="bold",
               arrowprops=dict(arrowstyle="-|>", color="#d8331b", lw=2))
    a.set_xlim(-X - 6, X + 6)
    a.set_ylim(-104, 98)
    # close-up
    b.add_patch(Rectangle((nx0 - 9, -13), nx1 - nx0 + 20, 26, fc="#e9eaec", ec="none"))
    b.add_patch(Rectangle((nx0, -NEW["w"] / 2), nx1 - nx0, NEW["w"], fc="#ffd9d2", ec="#d8331b", lw=2.5))
    b.add_patch(Rectangle((ox0, -2), 2, 4, fc="#222"))
    for y in (-3, 3):
        b.add_patch(Circle(((nx0 + nx1) / 2, y), 3.0, fill=False, ec="#d8331b", ls="--", lw=1.5))
    b.annotate("the slot that is\nthere now (4 x 2)", (ox0 + 0.6, -1.6), (nx0 - 8.4, -11.4), fontsize=11, arrowprops=dict(arrowstyle="-|>", color="#222"))
    b.annotate("", (nx0, 8.2), (nx1, 8.2), arrowprops=dict(arrowstyle="<->", lw=1.6))
    b.text((nx0 + nx1) / 2, 8.9, f"{NEW['l']:.0f} mm", ha="center", fontsize=13)
    b.annotate("", (nx1 + 2.0, -6), (nx1 + 2.0, 6), arrowprops=dict(arrowstyle="<->", lw=1.6))
    b.text(nx1 + 2.8, 0, f"{NEW['w']:.0f} mm", va="center", fontsize=13)
    b.text(nx0 - 1.0, 0, "do NOT cut\nthis side", ha="right", va="center", fontsize=11, color="#1a6e2e", weight="bold")
    b.annotate("", (nx1 + 10.4, -10.5), (nx1 + 4.4, -10.5), arrowprops=dict(arrowstyle="-|>", lw=2))
    b.text(nx1 + 7.4, -12.4, "FRONT", ha="center", fontsize=11)
    b.set_title("Close-up: make it 7 x 12 mm, only toward the FRONT\n(dashed: two 6 mm drill holes, then knife and file)", fontsize=12)
    b.set_xlim(nx0 - 9.2, nx1 + 11.2)
    b.set_ylim(-13.2, 13.2)
    fig.tight_layout()
    out = os.path.join(ROOT, "docs", "img", "build", "52_hall_slot.png")
    fig.savefig(out, dpi=110)
    print("wrote", out, f"slot starts {X + nx0:.1f} mm from the back edge")


if __name__ == "__main__":
    main()
