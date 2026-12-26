"""Five architectures blocked out as clay on the solved H3C panel, and measured on it."""
import json
import sys

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

from .panel import KEEPOUT, V
from .printer import ex, pg, rr
from .params import SLOPE


def yz(pts, x0, x1):
    """(z, y) profile extruded along x."""
    return pg([(y, z) for z, y in pts]).extrude(x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def tub(l, r, b, t, z0, z1, R=10, w=2.4):
    o = rr(l, r, -z1, -z0, R).extrude(t - b).transform(np.array([[1, 0, 0, 0], [0, 0, 1, b], [0, -1, 0, 0]], float))
    i = rr(l + w, r - w, -z1 + w, -z0 - w, max(R - w, 1)).extrude(t - b).transform(np.array([[1, 0, 0, 0], [0, 0, 1, b + w], [0, -1, 0, 0]], float))
    return o - i


def A():      # drop bin, hung straight under the outlet
    return dict(m=tub(-55, 55, -205, -58, 0.5, 72) + yz([(0.5, -80), (4, -80), (4, -58), (0.5, -58)], -55, 55), vol=None)


def B():      # slide across the panel to a bin on the desk
    # the slide has to stay above the left grille, which holds it to about 34 deg
    s = pg([(-30, 62), (30, 62), (30, -60), (-150, -180), (-150, -128), (-30, -48)])
    ch = ex(s, 0.5, 40) - ex(s.offset(-2.4, JoinType.Miter), -1, 37.6)
    ch = ch - ex(rr(-160, -146, -172, -132, 1), 3, 37)
    return dict(m=ch + tub(-250, -148, -322, -150, -80, 52))


def C():      # shrouded tower, stood off the panel so air can pass behind
    m = tub(-52, 52, -270, -62, 34, 99) + yz([(0.5, 64), (34, 40), (99, -40), (99, -62), (34, -62), (0.5, -62)], -34, 34)
    return dict(m=m)


def D():      # riser drawer under the machine, with a duct down the panel
    d = pg([(-30, 62), (30, 62), (30, -80), (92, -150), (92, -330), (32, -330), (32, -170), (-30, -100)])
    ris = rr(81 - 247, 81 + 247, -2, 571, 40).extrude(52).transform(np.array([[1, 0, 0, 0], [0, 0, 1, V["pan_b"] - 9 - 52], [0, -1, 0, 0]], float))
    return dict(m=ex(d, 0.5, 44) + ris, lift=52)


def E():      # sidestep: canister in the clear corridor between the grilles
    h = pg([(-42, 74 + 42 * SLOPE), (35, 74 - 35 * SLOPE), (35, -125), (-42, -94.6)])
    c = pg([(36.2, -40), (116.2, -40 - 80 * SLOPE), (116.2, -280), (36.2, -280)])
    return dict(m=ex(h, 0.5, 42) + ex(c, 6, 64) - ex(c.offset(-2.4, JoinType.Miter), 8.4, 61.6))


NAMES = {"A": "Drop bin", "B": "Side slide", "C": "Stand-off tower", "D": "Riser drawer", "E": "Sidestep"}
ALL = dict(A=A, B=B, C=C, D=D, E=E)
# usable capacity in litres, from the internal box below the inlet of each block-out
CAP = {"A": 105.2 * 66.7 * 140 / 1e6, "B": 97.2 * 127 * 140 / 1e6, "C": 99.2 * 60 * 200 / 1e6, "D": None, "E": 75.2 * 53 * 152 / 1e6}


def shadow(m):
    """Silhouette on the panel (projection along z)."""
    p = m.project()
    return unary_union([Polygon(c).buffer(0) for c in p.to_polygons() if len(c) > 2])


def metrics():
    out = {}
    for k, f in ALL.items():
        m = f()["m"]
        s = shadow(m)
        r = {"name": NAMES[k], "depth": round(m.bounding_box()[5], 0), "capacity_l": CAP[k] and round(CAP[k], 2)}
        for n, (l, rr_, b, t) in KEEPOUT.items():
            q = sbox(l, b, rr_, t)
            r[n] = round(100 * s.intersection(q).area / q.area)
        g = sbox(*[KEEPOUT["left ventilation grille"][i] for i in (0, 2, 1, 3)])
        g2 = sbox(*[KEEPOUT["right ventilation grille"][i] for i in (0, 2, 1, 3)])
        r["gap_grille_mm"] = round(min(s.distance(g), s.distance(g2)), 1)
        out[k] = r
    return out


if __name__ == "__main__":
    print(json.dumps(metrics(), indent=1))
