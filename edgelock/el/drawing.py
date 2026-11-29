"""Dimensioned drawing of EL-01, made from true sections of the CAD solids (matplotlib)."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

from . import geom as G  # noqa: E402
from .params import (P, L_JAM, X_BORE_IN, X_BORE_OUT, Y_JAW, Z_COLLAR_BOT, Z_TOP_OUT,  # noqa: E402
                     seat_y, seat_zc, throat)

ORANGE, CHAR, DESK, INK = "#ff6a13", "#2c2f35", "#e3d3b6", "#1d2026"


def _polys_xz(m, y0):
    """Section of a use-frame solid at y = y0, as polygons in (x, z)."""
    sec = m.rotate([90, 0, 0]).slice(y0)       # (x, y, z) -> (x, -z, y); slice at use y = y0
    return [[(u, -v) for u, v in p] for p in sec.to_polygons()]


def _polys_yz(m, x0):
    sec = m.rotate([0, -90, 0]).slice(x0)      # (x, y, z) -> (-z, y, x)
    return [[(v, -u) for u, v in p] for p in sec.to_polygons()]


def _fill(ax, polys, fc, ec=INK, lw=0.8, z=2, hatch=None):
    for p in polys:
        ax.add_patch(Polygon(p, closed=True, fc=fc, ec=ec, lw=lw, zorder=z, hatch=hatch))


def _dim(ax, a, b, text, off=(0, 0), side="h", fs=8.5, c=INK):
    (x0, y0), (x1, y1) = a, b
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="<|-|>", lw=0.8, color=c, shrinkA=0, shrinkB=0, mutation_scale=7), zorder=6)
    xm, ym = (x0 + x1) / 2 + off[0], (y0 + y1) / 2 + off[1]
    ax.text(xm, ym, text, ha="center", va="center", fontsize=fs, color=c, zorder=7,
            bbox=dict(fc="white", ec="none", pad=0.6), rotation=90 if side == "v" else 0)


def make(body, jaw, path, T=25.0):
    fig = plt.figure(figsize=(16.5, 10.5), dpi=150)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0.03, 0.08, 0.60, 0.84])
    ax.set_aspect("equal")
    ax.axis("off")
    jaw_u = G.jaw_in_use(jaw, T)
    # desk
    ax.add_patch(Polygon([(-75, 0), (0, 0), (0, -T), (-75, -T)], fc=DESK, ec="#9c8a6a", lw=0.8, zorder=1))
    ax.text(-62, -T / 2, f"desk top\n{T:.0f} mm\n(12-45)", fontsize=8.5, color="#6b5a3c", va="center")
    _fill(ax, _polys_xz(body, 0.0), CHAR, hatch=None)
    _fill(ax, _polys_xz(jaw_u, 0.0), ORANGE)
    # ghost of the jaw's side wall outline (beyond the section plane)
    for p in _polys_xz(jaw_u, Y_JAW - 1.0):
        ax.add_patch(Polygon(p, closed=True, fc="none", ec=ORANGE, lw=0.7, ls="--", zorder=3))
    zt = -T
    # contacts and forces
    ax.plot([P.X_RIDGE], [zt], "o", color=INK, ms=5, zorder=8)
    ax.annotate("ridge: the only point that\ntouches the desk underside", xy=(P.X_RIDGE, zt), xytext=(-76, zt - 13), fontsize=8.5,
                arrowprops=dict(arrowstyle="-", lw=0.7), zorder=8)
    cto = (P.W_SP, zt + Z_TOP_OUT)
    cbi = (0.0, zt + Z_COLLAR_BOT)
    for c, lab, off in ((cto, "locking contact 1\n(outer wall, top edge)", (22, 9)),
                        (cbi, "locking contact 2\n(inner wall, bottom edge)", (-40, -11))):
        ax.plot(*c, "s", color=INK, ms=4.5, zorder=8)
        ax.annotate(lab, xy=c, xytext=(c[0] + off[0], c[1] + off[1]), fontsize=8,
                    arrowprops=dict(arrowstyle="-", lw=0.6), zorder=8)
    _dim(ax, (P.X_RIDGE, zt - 34), (P.W_SP / 2, zt - 34), f"L = {L_JAM:.0f}", off=(0, -2.4))
    ax.plot([P.X_RIDGE, P.X_RIDGE], [zt, zt - 35], color="#888", lw=0.5, ls=":")
    ax.plot([P.W_SP / 2, P.W_SP / 2], [cbi[1], zt - 35], color="#888", lw=0.5, ls=":")
    _dim(ax, (27, cto[1]), (27, cbi[1]), f"h = {P.H_BORE:.0f}", side="v", off=(2.6, 0))
    ax.plot([P.W_SP, 28], [cto[1]] * 2, color="#888", lw=0.5, ls=":")
    ax.plot([0, 28], [cbi[1]] * 2, color="#888", lw=0.5, ls=":")
    # overall sizes
    _dim(ax, (-P.D_HEAD, P.H_HEAD + 6), (P.W_SP, P.H_HEAD + 6), f"{P.D_HEAD + P.W_SP:.0f}")
    _dim(ax, (-P.D_HEAD - 6, 0), (-P.D_HEAD - 6, P.H_HEAD), f"{P.H_HEAD:.0f}", side="v", off=(-2.6, 0))
    _dim(ax, (40, P.H_HEAD), (40, P.Z_SP_END), f"{P.H_HEAD - P.Z_SP_END:.1f} overall", side="v", off=(2.8, 0))
    ax.plot([P.W_SP, 41], [P.H_HEAD] * 2, color="#888", lw=0.5, ls=":")
    ax.plot([P.W_SP, 41], [P.Z_SP_END] * 2, color="#888", lw=0.5, ls=":")
    _dim(ax, (0, P.Z_SP_END - 6), (P.W_SP, P.Z_SP_END - 6), f"{P.W_SP:.0f}", off=(0, -2.6))
    zc_ = zt - 24
    _dim(ax, (-(P.X_RIDGE * -1 + P.R_RIDGE + 2.5), zc_), (0, zc_), "keep 31 mm clear under the edge", off=(0, -2.6), c="#6b5a3c")
    ax.plot([0, 0], [zt, zc_ - 1], color="#9c8a6a", lw=0.5, ls=":")
    ax.plot([P.X_RIDGE - P.R_RIDGE - 2.5] * 2, [zt, zc_ - 1], color="#9c8a6a", lw=0.5, ls=":")
    ax.set_xlim(-80, 52)
    ax.set_ylim(P.Z_SP_END - 16, P.H_HEAD + 14)
    ax.text(-80, P.H_HEAD + 13, "SECTION THROUGH THE MIDDLE (y = 0) · fitted to a 25 mm desk", fontsize=11,
            fontweight="bold", color=INK, va="top")

    # front section through the seats at the plug face
    ax2 = fig.add_axes([0.64, 0.52, 0.34, 0.40])
    ax2.set_aspect("equal")
    ax2.axis("off")
    _fill(ax2, _polys_yz(body, -P.D_HEAD + 2.0), CHAR)
    for i, d in enumerate(P.SEAT_D):
        y, zc = seat_y(i), seat_zc(d)
        ax2.text(y, -4.2, f"Ø{d:.1f}", ha="center", fontsize=9, color=INK, fontweight="bold")
        ax2.text(y, -7.6, f"throat {throat(d):.1f}", ha="center", fontsize=7.5, color="#555")
        ax2.text(y, -10.4, f"cable {throat(d)+0.3:.1f}-{d+0.2:.1f}", ha="center", fontsize=7.5, color="#555")
    _dim(ax2, (-P.W_HEAD / 2, P.H_HEAD + 4), (P.W_HEAD / 2, P.H_HEAD + 4), f"{P.W_HEAD:.0f}")
    _dim(ax2, (P.W_HEAD / 2 + 4, 0), (P.W_HEAD / 2 + 4, P.H_HEAD), f"{P.H_HEAD:.0f}", side="v", off=(2.4, 0))
    ax2.set_xlim(-P.W_HEAD / 2 - 4, P.W_HEAD / 2 + 9)
    ax2.set_ylim(-12.5, P.H_HEAD + 9)
    ax2.text(-P.W_HEAD / 2 - 4, P.H_HEAD + 8.5, "CABLE SEATS (section at the plug face)", fontsize=11,
             fontweight="bold", color=INK, va="top")

    # spec table
    ax3 = fig.add_axes([0.64, 0.06, 0.34, 0.42])
    ax3.axis("off")
    rows = [
        ("Desk / shelf top", "12-45 mm thick, flat edge (geometric reach 4.5-46 mm)"),
        ("Clear space under the edge", "31 mm back from the edge"),
        ("Cables", "4 seats: Ø3.6 / 4.4 / 5.2 / 6.0 (cables ~3.0-6.2 mm)"),
        ("Parts", "Body 75.3 x 54 x 28 mm · Jaw 52.5 x 28.2 x 16.2 mm"),
        ("Lock", f"self-locking jaw, holds if friction μ ≥ {P.H_BORE / (2 * L_JAM):.2f}"),
        ("Sliding fit", f"{P.C_X:.2f} mm/side on the lock faces, {P.C_Y:.2f} mm/side across"),
        ("Fitting", "push the orange button up (squeeze) · ~20 N clamp"),
        ("Removal", "press the orange tab down, slide off"),
        ("Print", "PLA or PETG · 0.2 mm layers · no supports · no hardware"),
    ]
    y = 0.98
    ax3.text(0.0, y, "SPECIFICATIONS", fontsize=11, fontweight="bold", color=INK, va="top", transform=ax3.transAxes)
    for k, v in rows:
        y -= 0.1
        ax3.text(0.0, y, k, fontsize=9, color="#555", va="top", transform=ax3.transAxes)
        ax3.text(0.38, y, v, fontsize=9, color=INK, va="top", transform=ax3.transAxes, wrap=True)
    fig.text(0.03, 0.965, "ODD LAYER  EL-01  EDGELOCK", fontsize=15, fontweight="bold", color=INK)
    fig.text(0.03, 0.94, "All dimensions in mm. Generated from the CAD solids by edgelock.py.", fontsize=9, color="#555")
    fig.savefig(path, facecolor="white")
    plt.close(fig)
