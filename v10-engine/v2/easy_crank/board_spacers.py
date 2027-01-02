"""4 spacers (+ 1 spare) between the floor panel's posts and the controller board of engine #1 (D136: the 8 jumper wires under the
driver need the room). M3 x 16 through board and spacer into the post's insert.

    python3.13 v2/easy_crank/board_spacers.py      # PRINT_THIS_FIRST/BOARD_SPACERS_x5_LAYER_0.20mm.3mf
"""
import os
import sys

import numpy as np
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "cad")]
import config_v8 as C  # noqa: E402
import pan_v8 as PAN  # noqa: E402
from det3mf import write_3mf  # noqa: E402

H, OD, HOLE = 7.0, 8.0, 3.9            # hole: M3 + 0.3 for the printers that make small holes too small, + 0.6 air
SCREW, BOARD = 16.0, 1.6

if __name__ == "__main__":
    post = PAN.P["panel_t"] + C.PCB["standoff"] - 1.0                     # depth of the hole in the post
    into = SCREW - BOARD - H
    assert 4.0 < into < post, (into, post)
    top = PAN.ZB + PAN.P["panel_t"] + C.PCB["standoff"] + H + BOARD + PAN.BOARD_STACK
    print(f"screw {into:.1f} mm into the post (hole {post:.1f}); board stack ends {PAN.ZT - PAN.P['skin'] - top:.1f} mm under the pan's skin")
    print(f"panel + board are {top - PAN.ZB:.1f} mm high; {PAN.ZB + 148.0:.1f} mm free between pan and stand plate (slides out)")
    sc = trimesh.Scene()
    for i in range(5):
        m = trimesh.creation.annulus(HOLE / 2, OD / 2, H, sections=96)
        m.apply_translation((i * 14.0, 0, H / 2))
        assert m.is_watertight
        sc.add_geometry(m, node_name=f"spacer#{i + 1}", geom_name=f"spacer#{i + 1}")
    write_3mf(sc, os.path.join(ROOT, "PRINT_THIS_FIRST", "BOARD_SPACERS_x5_LAYER_0.20mm.3mf"))
