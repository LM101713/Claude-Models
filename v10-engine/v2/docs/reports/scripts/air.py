"""Strands of one layer that run over air in the sliced file, and how they are held. air.py part z_top_of_layer [z ...]"""
import sys, numpy as np, shapely
sys.dont_write_bytecode = True
import gcode_layers as G, stairs as ST
from prints2 import table
from shapely import affinity
from shapely.geometry import LineString, Point
T = table()
def air(nm, zs):
    d = T[nm]; L = G.load(f"gc/{nm}.gcode"); P = ST.Part(d["path"], d["layer"])
    m = P.M.bounding_box(); cx, cy = (m[0] + m[3]) / 2, (m[1] + m[4]) / 2
    for z in zs:
        i = min(range(len(L)), key=lambda k: abs(L[k][0] - z)); zt, h, paths = L[i]
        prev = affinity.translate(ST.HF.cut(P.M, L[i - 1][0] - d["layer"] / 2), -cx, -cy).buffer(0.12)
        shapely.prepare(prev)
        res = {0: [], 1: [], 2: []}
        for typ, w, pts in paths:
            ls = LineString(pts); q = ls.difference(prev)
            for s in ([q] if q.geom_type == "LineString" else getattr(q, "geoms", [])):
                if s.length < 2.0: continue
                e = sum(Point(s.coords[k]).distance(prev) < 0.03 for k in (0, -1)); c = s.interpolate(0.5, normalized=True)
                res[e].append((round(s.length, 1), typ, round(c.x), round(c.y)))
        print(f"{nm} layer ending z {zt:.2f}:", "; ".join(f"{t}: {len(res[k])} strands, {sum(a[0] for a in res[k]):.0f} mm, longest {sorted(res[k], reverse=True)[:4]}" for k, t in ((2, "held at both ends"), (1, "held at ONE end"), (0, "held NOWHERE (closed loops)"))))
air("46B_stand_plate", [8.2, 6.2, 7.6]); air("40B_oil_pan", [24.8, 25.0, 64.2]); air("05F_crank_end_web_front", [2.6]); air("41T_board_tray", [28.8]); air("41H_hall_holder", [15.08]); air("10_piston", [1.0]); air("03_cylinder_bank_CLOSED", [44.2]); air("01B_block", [63.2, 63.0, 6.2])
