#!/usr/bin/env python3
"""
SB-05 SHUTTERBLOOM: a spinning top that only comes alive on camera.

    pip install -r requirements.txt
    python shutterbloom.py              # build, export, re-read from disk, check, chart
    python shutterbloom.py --web        # also the light meshes for web/index.html
    python shutterbloom.py --render     # also the Blender stills (pip install bpy)
"""

import argparse
import pathlib
import sys

import numpy as np

from sb import export as E
from sb import geom as G
from sb import physics as P
from sb import validate as V
from sb.params import GOLDEN, TIP_H

HERE = pathlib.Path(__file__).resolve().parent
MODELS, DOCS = HERE / "models", HERE / "docs"


def chart(curves):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sb.camera import angle_to_rpm
    from sb.params import FPS, RPM_BLOOM, RPM_REVERSE

    fig, ax = plt.subplots(len(curves), 1, figsize=(11, 7.6), sharex=True, dpi=130)
    for x, (name, (a, c)) in zip(ax, curves.items()):
        x.axvspan(RPM_BLOOM * 0.97, RPM_BLOOM * 1.03, color="#FF6A13", alpha=0.18, lw=0)
        x.axvspan(RPM_REVERSE * 0.985, RPM_REVERSE * 1.015, color="#2F6FE4", alpha=0.16, lw=0)
        x.plot(angle_to_rpm(a), c, color="#2B2D31", lw=1.6)
        x.set_ylim(-0.35, 1.05)
        x.set_xlim(0, FPS * 60)
        x.set_ylabel("frame match")
        x.set_title(G.REELS[name]["title"], loc="left", fontweight="bold")
        for s in ("top", "right"):
            x.spines[s].set_visible(False)
    ax[0].text(RPM_BLOOM, 1.09, "blooms", ha="center", color="#C94C00", fontsize=10)
    ax[0].text(RPM_REVERSE, 1.09, "runs backwards", ha="center", color="#1F52B5", fontsize=10)
    ax[-1].set_xlabel("spin speed (rpm), filmed at 30 fps")
    fig.suptitle("How well one video frame matches the next, measured on the print files", x=0.012, ha="left",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(DOCS / "match_vs_speed.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--web", action="store_true", help="also write the meshes the web page loads")
    args = ap.parse_args()
    (MODELS / "stl").mkdir(parents=True, exist_ok=True)
    (MODELS / "3mf").mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)

    foot, foot_p = G.foot_seated(), G.foot_print()
    reels = {n: r["fn"]() for n, r in G.REELS.items()}

    from sb.bands import split
    E.write_stl(MODELS / "stl" / "SB05_Foot.stl", foot_p)
    for n, m in reels.items():
        r = G.REELS[n]
        E.write_stl(MODELS / "stl" / f"SB05_Reel_{r['title']}.stl", m)
        E.write_3mf(MODELS / "3mf" / f"SB05_{r['title']}_with_foot.3mf", f"SB-05 SHUTTERBLOOM {r['title']}", [
            (f"Reel {r['title']}", (0, 8), split(m, r["swaps"])),
            ("Foot", (0, -46), split(foot_p, r["swaps"])),
        ])

    rep = V.Report()
    V.screw_path(rep, foot, reels)
    back = E.read_stl(MODELS / "stl" / "SB05_Foot.stl")
    rep.add(V.edges_closed(back) == 0, "Foot: exported STL is closed", f"{len(back)} triangles, every edge paired")
    _, area, _ = V.overhang(back)
    rep.add(area.sum() < 1.0, "Foot: no overhang past 45 deg", f"{area.sum():.2f} mm2")
    zt = foot_p.bounding_box()[5]
    foot_use = back.copy()                       # print frame -> use frame (rotate 180 deg about x)
    foot_use[:, :, 1] *= -1
    foot_use[:, :, 2] = zt - foot_use[:, :, 2]

    phys, spin, curves = {}, {}, {}
    for n in reels:
        t = E.read_stl(MODELS / "stl" / f"SB05_Reel_{G.REELS[n]['title']}.stl")
        phys[n] = V.reel_checks(rep, n, t, foot_use)
        spin[n] = P.spin_down(phys[n], 1200.0, phys[n]["rpm_crit"] * 1.1)
        a, c, _, _ = V.illusion(rep, n, t, 135.0 if n == "extinction" else GOLDEN)
        curves[n] = (a, c)
    chart(curves)
    V.write_md(MODELS / "SB05_validation_report.md", rep, phys, spin)

    if args.web:
        from sb import web_export
        web_export.write(HERE / "web", phys, reels, foot_p)
    if args.render:
        from sb import stills
        stills.render_all(HERE / "renders", reels, foot_p)
    bad = [r for r in rep.rows if not r[0]]
    print(f"\n{len(rep.rows) - len(bad)} / {len(rep.rows)} checks pass")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
