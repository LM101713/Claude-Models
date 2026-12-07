"""Step pictures for making the leads (2026-12-07): how to build a white JST XH plug, how to make one
wire joint, and the V8 hall sensor's legs. Same style as docs/img/wiring/01-05.

    python3.13 tools/wiring_steps.py

Writes docs/img/wiring/06_build_plug.png, 07_join_steps.png, 08_hall_legs.png.
Used by docs/MAKING_LEADS.md.
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "img", "wiring")

INK, RED, YEL, GRN, BLU = "#151515", "#e02424", "#f2c200", "#0a9a3c", "#1f4fd8"
WHITE_PLUG, METAL, COPPER, SHRINK, BOARD = "#f3f3ee", "#b9bcc2", "#c8873a", "#2b2b2b", "#0f3d22"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})


def sheet(title, n):
    """Title bar + n square panels (10 x 10 units each), figure height fitted to the panels."""
    W, bar, gap = 17.0, 0.85, 0.25
    pw = W * (0.94 / n - 0.02)                     # panel width in inches
    ph = pw * 1.4                                  # panels are 10 wide x 14 tall (y from -4 to 10)
    H = ph + bar + 2 * gap
    fig = plt.figure(figsize=(W, H), dpi=100)
    fig.patches.append(Rectangle((0, 1 - bar / H), 1, bar / H, transform=fig.transFigure, color=INK, zorder=0))
    fig.text(0.015, 1 - bar / H / 2, title, color="white", fontsize=26, weight="bold", va="center")
    axes = []
    w = 0.94 / n
    for i in range(n):
        ax = fig.add_axes([0.03 + i * w, gap / H, w - 0.02, ph / H])
        ax.set_xlim(0, 10)
        ax.set_ylim(-4, 10)
        ax.set_aspect("equal")
        ax.axis("off")
        axes.append(ax)
    return fig, axes


def step(ax, k, text):
    ax.add_patch(FancyBboxPatch((0.1, 9.05), 0.9, 0.9, boxstyle="round,pad=0.05", fc=RED, ec=INK))
    ax.text(0.55, 9.5, str(k), color="white", weight="bold", fontsize=20, ha="center", va="center")
    ax.text(1.3, 9.5, text, weight="bold", fontsize=15, va="center")


def note(ax, y, text, **kw):
    ax.text(0.2, y, text, fontsize=12.5, va="top", linespacing=1.35, **kw)


def arrow(ax, a, b, color=INK, lw=2.2, z=8):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=18, color=color, lw=lw, zorder=z))


def wire(ax, x0, x1, y, color, lw=7, bare=0.0):
    ax.plot([x0, x1 - bare], [y, y], color=color, lw=lw, solid_capstyle="butt", zorder=3)
    if bare:
        ax.plot([x1 - bare, x1], [y, y], color=COPPER, lw=lw * 0.45, solid_capstyle="round", zorder=3)


# --------------------------------------------------------------------------------------------
def build_plug():
    fig, (a1, a2, a3, a4) = sheet("How to build a white plug (JST XH)", 4)

    # 1: find pin 1 with the empty plug
    step(a1, 1, "Find pin 1 first")
    a1.add_patch(Rectangle((0.6, 4.6), 8.4, 3.6, fc=BOARD, ec=INK))
    a1.text(4.8, 7.75, "the board's socket", color="#9fd3b0", ha="center", fontsize=11)
    a1.add_patch(Rectangle((1.7, 5.1), 6.2, 1.9, fc=WHITE_PLUG, ec=INK, lw=1.5, zorder=4))
    for k, x in enumerate((2.9, 4.8, 6.7)):
        a1.add_patch(plt.Circle((x, 6.05), 0.45, fc=RED if k == 0 else YEL, ec=INK, zorder=5))
        a1.text(x, 6.05, str(k + 1), ha="center", va="center", weight="bold", zorder=6,
                color="white" if k == 0 else INK)
    a1.add_patch(plt.Circle((2.1, 6.05), 0.17, fc=INK, zorder=7))
    arrow(a1, (1.2, 3.9), (2.02, 5.82))
    a1.text(0.3, 3.6, "marker dot on the plug, next to pin 1", fontsize=12, weight="bold", va="center")
    note(a1, 2.9, "Push the EMPTY white plug onto\nthe board's socket (it only fits\none way).\n\n"
                  "Put a marker dot on the plug next\nto pin 1 (the red circle in the\n"
                  "wiring pictures).\n\nPull it off. The dot = pin 1.")

    # 2: the metal end
    step(a2, 2, "Look at the metal end")
    wire(a2, 0.5, 4.2, 6.2, RED, lw=9)
    a2.add_patch(Rectangle((4.2, 5.8), 3.6, 0.8, fc=METAL, ec=INK, lw=1.5, zorder=4))
    a2.add_patch(Polygon([(5.6, 6.6), (6.9, 6.6), (5.9, 7.25)], closed=True, fc=METAL, ec=INK, lw=1.5, zorder=5))
    arrow(a2, (7.6, 8.2), (6.4, 7.0))
    a2.text(6.6, 8.35, "springy tab", fontsize=13, weight="bold")
    note(a2, 4.9, "Each wire has a small metal end\n(already crimped on).\n\n"
                  "One side of it has a little\nspringy tab sticking up.\n\n"
                  "Wire has metal ends on BOTH\nends? Cut one off and strip\n5 mm there (that end gets\nsoldered).")

    # 3: push it in, tab toward the windows
    step(a3, 3, "Push it in until it clicks")
    a3.add_patch(Rectangle((4.6, 4.9), 4.6, 2.6, fc=WHITE_PLUG, ec=INK, lw=1.5))
    for x in (5.3, 6.6, 7.9):
        a3.add_patch(Rectangle((x, 7.0), 0.7, 0.42, fc="#cfcfc7", ec=INK, lw=1))
    a3.text(6.9, 8.15, "small windows", ha="center", fontsize=12, weight="bold")
    wire(a3, 0.4, 2.8, 6.2, RED, lw=9)
    a3.add_patch(Rectangle((2.8, 5.85), 2.2, 0.7, fc=METAL, ec=INK, lw=1.5))
    a3.add_patch(Polygon([(3.6, 6.55), (4.6, 6.55), (3.9, 7.1)], closed=True, fc=METAL, ec=INK, lw=1.5))
    arrow(a3, (2.2, 4.7), (4.7, 4.7), color=RED, lw=3)
    a3.text(2.0, 4.1, "push", color=RED, weight="bold", fontsize=13)
    note(a3, 3.5, "Tab facing the side of the plug\nwith the small windows.\n\n"
                  "Push until you hear or feel a\nCLICK. Won't click? Pull it out,\n"
                  "turn the metal end over, try again.")

    # 4: check
    step(a4, 4, "Tug test, then the next one")
    a4.add_patch(Rectangle((1.2, 5.0), 7.2, 2.4, fc=WHITE_PLUG, ec=INK, lw=1.5))
    for k, (x, c) in enumerate(((2.4, RED), (4.8, INK), (7.2, YEL))):
        wire(a4, x, x + 0.001, 5.0, c)
        a4.plot([x, x], [2.6, 5.0], color=c, lw=7, solid_capstyle="butt")
        a4.add_patch(Rectangle((x - 0.35, 6.65), 0.7, 0.42, fc="#cfcfc7", ec=INK, lw=1))
        a4.add_patch(Polygon([(x - 0.2, 6.7), (x + 0.2, 6.7), (x, 7.0)], fc=METAL, ec=INK, lw=1))
    a4.add_patch(plt.Circle((2.4, 7.75), 0.2, fc=INK))
    a4.text(2.75, 7.75, "dot = pin 1", va="center", fontsize=12, weight="bold")
    note(a4, 2.2, "Pull each wire GENTLY: it must not\ncome out. You can see the tab in\nits window.\n\n"
                  "Mark the pin 1 wire (tape or\nmarker) right away.")
    fig.savefig(os.path.join(OUT, "06_build_plug.png"))
    plt.close(fig)


# --------------------------------------------------------------------------------------------
def join_steps():
    fig, axes = sheet("How to make one joint (wire to a leg, or wire to wire)", 5)
    leg_x0 = 5.2

    def leg(ax, y=6.2):
        ax.plot([leg_x0, 9.6], [y, y], color=METAL, lw=5, solid_capstyle="round", zorder=2)
        ax.text(8.9, y + 0.55, "leg", fontsize=12, ha="center")

    a = axes[0]
    step(a, 1, "Heat-shrink ON first")
    wire(a, 0.3, 4.6, 6.2, RED, lw=8)
    a.add_patch(Rectangle((1.2, 5.75), 2.0, 0.9, fc=SHRINK, ec=INK, zorder=4))
    a.text(2.2, 7.1, "2 cm", ha="center", fontsize=12, weight="bold")
    leg(a)
    note(a, 4.9, "Slide a 2 cm piece onto the\nwire and push it far back.\n\n"
                 "Easy to forget! Forgot it?\nThen you have to cut the\njoint off and start again.")

    a = axes[1]
    step(a, 2, "Strip 5 mm")
    wire(a, 0.3, 4.6, 6.2, RED, lw=8, bare=0.9)
    a.add_patch(Rectangle((0.6, 5.75), 1.6, 0.9, fc=SHRINK, ec=INK, zorder=4))
    a.annotate("", (3.7, 7.0), (4.6, 7.0), arrowprops=dict(arrowstyle="<->", lw=1.5))
    a.text(4.15, 7.35, "5 mm", ha="center", fontsize=12, weight="bold")
    leg(a)
    note(a, 4.9, "Wire strippers, about 5 mm.\n\nTwist the thin copper strands\ntogether so none stick out.")

    a = axes[2]
    step(a, 3, "Hook it on")
    wire(a, 0.3, 5.3, 6.2, RED, lw=8, bare=1.0)
    a.add_patch(Rectangle((0.6, 5.75), 1.6, 0.9, fc=SHRINK, ec=INK, zorder=4))
    leg(a)
    a.add_patch(plt.Circle((5.6, 6.2), 0.42, fill=False, ec=COPPER, lw=3, zorder=5))
    note(a, 4.9, "Wrap the bare copper once\naround the END of the leg\n(or twist 2 wires together).\n\n"
                 "It should hold by itself\nbefore you solder.")

    a = axes[3]
    step(a, 4, "Solder until shiny")
    wire(a, 0.3, 5.3, 6.2, RED, lw=8, bare=1.0)
    a.add_patch(Rectangle((0.6, 5.75), 1.6, 0.9, fc=SHRINK, ec=INK, zorder=4))
    leg(a)
    a.add_patch(plt.Circle((5.6, 6.2), 0.55, fc="#d9dde3", ec=INK, lw=1.2, zorder=5))
    a.plot([5.0, 3.6], [5.3, 3.3], color="#6b6b6b", lw=9, solid_capstyle="round")
    a.text(3.3, 3.6, "iron\nunder", fontsize=11, ha="right")
    a.plot([6.0, 6.9], [6.8, 7.8], color="#9aa0a8", lw=3)
    a.text(7.0, 7.9, "solder", fontsize=11)
    note(a, 2.8, "Iron UNDER the joint, solder on\ntop, 2 to 3 seconds, until it\n"
                 "soaks in and goes shiny.\n725 °F (lead-free solder).\nHall sensor: 3 s max.")

    a = axes[4]
    step(a, 5, "Slide over + shrink")
    wire(a, 0.3, 5.3, 6.2, RED, lw=8, bare=1.0)
    leg(a)
    a.add_patch(Rectangle((4.4, 5.7), 2.1, 1.0, fc=SHRINK, ec=INK, zorder=6))
    arrow(a, (2.0, 4.9), (4.3, 4.9))
    note(a, 4.4, "Let it cool. Slide the heat-shrink\nover the joint.\n\n"
                 "Shrink it with the SIDE of the\niron (not the tip) or a hair\ndryer on hot.\n\n"
                 "No bare metal may show.")
    fig.savefig(os.path.join(OUT, "07_join_steps.png"))
    plt.close(fig)


# --------------------------------------------------------------------------------------------
def hall_legs():
    fig = plt.figure(figsize=(17, 8.2), dpi=100)
    fig.patches.append(Rectangle((0, 0.895), 1, 0.105, transform=fig.transFigure, color=INK, zorder=0))
    fig.text(0.015, 0.945, "The hall sensor: keep the legs long, solder at the ends", color="white",
             fontsize=26, weight="bold", va="center")
    a = fig.add_axes([0.02, 0.04, 0.5, 0.82])
    a.set_xlim(0, 12)
    a.set_ylim(0, 10)
    a.set_aspect("equal")
    a.axis("off")
    # sensor, flat face toward you
    a.add_patch(FancyBboxPatch((1.2, 6.6), 2.6, 2.4, boxstyle="round,pad=0.12", fc="#222", ec=INK))
    a.text(2.5, 8.2, "DRV", color="#ddd", ha="center", weight="bold", fontsize=15)
    a.text(2.5, 7.3, "5033", color="#ddd", ha="center", weight="bold", fontsize=15)
    a.text(2.5, 9.45, "flat face with the writing toward you", ha="center", fontsize=12, weight="bold")
    cols = (RED, INK, "#e6e6e6")
    for k, x in enumerate((1.7, 2.5, 3.3)):
        a.plot([x, x], [6.5, 1.3], color=METAL, lw=4, zorder=2)
        a.add_patch(Rectangle((x - 0.17, 0.4), 0.34, 1.2, fc=SHRINK, ec=INK, zorder=4))
        a.plot([x, x], [0.4, -0.2], color=cols[k], lw=5, zorder=3)
        a.text(x, 0.05 - 0.55, str(k + 1), ha="center", weight="bold", fontsize=13)
    a.annotate("", (4.0, 6.5), (4.0, 3.4), arrowprops=dict(arrowstyle="<->", lw=1.6))
    a.text(4.25, 5.0, "about 8 mm\nBARE, no\nheat-shrink\nhere", va="center", fontsize=12, weight="bold")
    a.text(4.25, 1.0, "joints + heat-shrink\nat the leg ENDS", va="center", fontsize=12, weight="bold")
    a.text(6.9, 8.6, "Lead pin 1 → leg 1   (3.3 V)\nLead pin 2 → leg 2   (GND)\nLead pin 3 → leg 3   (signal)",
           fontsize=14, va="top", linespacing=1.6, family="DejaVu Sans Mono")
    a.text(6.9, 5.6, "• Don't cut the legs.\n• Don't bend them yet (that\n   happens when it goes in\n   the engine).\n"
                     "• 3 seconds of heat per leg,\n   max. The sensor hates heat.\n• No bare metal at the joints:\n"
                     "   the legs must never touch.", fontsize=13, va="top", linespacing=1.35)

    # in the engine: side view
    b = fig.add_axes([0.55, 0.04, 0.43, 0.82])
    b.set_xlim(0, 10)
    b.set_ylim(0, 10)
    b.set_aspect("equal")
    b.axis("off")
    b.text(5, 9.45, "Why: how it sits in the engine (side view)", ha="center", fontsize=14, weight="bold")
    b.add_patch(Rectangle((0.5, 6.4), 9, 1.5, fc="#c9c9c9", ec=INK))
    b.text(8.6, 7.15, "crankcase\nfloor", ha="center", va="center", fontsize=11)
    b.add_patch(Rectangle((2.0, 6.4), 2.1, 0.55, fc="#222", ec=INK, zorder=3))
    b.text(3.05, 8.35, "sensor lies flat, face UP\n(toward the magnet)", ha="center", fontsize=11)
    b.add_patch(Rectangle((0.5, 4.0), 9, 2.4, fc="#e0e0e0", ec=INK))
    b.add_patch(Rectangle((4.45, 4.0), 0.8, 2.4, fc="white", ec=INK, lw=1))
    b.text(7.6, 5.2, "pan skin, 4 mm\n(slot 4 x 2 mm)", ha="center", va="center", fontsize=11)
    b.plot([4.1, 4.85, 4.85], [6.67, 6.67, 1.9], color=METAL, lw=4, zorder=4)
    b.add_patch(Rectangle((4.65, 1.0), 0.4, 1.2, fc=SHRINK, ec=INK, zorder=5))
    b.plot([4.85, 4.85], [1.0, 0.2], color=RED, lw=5)
    b.text(5.4, 1.6, "joints here, inside the pan,\nbelow the slot", fontsize=11, va="center")
    b.text(0.5, 3.3, "The 3 legs go through a slot only\n4 mm wide. Joints near the body\nwould not fit through it.",
           fontsize=12, va="top")
    fig.savefig(os.path.join(OUT, "08_hall_legs.png"))
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build_plug()
    join_steps()
    hall_legs()
    print("wrote 06_build_plug.png, 07_join_steps.png, 08_hall_legs.png in", OUT)
