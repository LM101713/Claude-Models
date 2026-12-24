"""Random search for the tick-leaf profile: strongest HARD tick inside the strain budget."""
import json
import math
import sys
from multiprocessing import Pool

import numpy as np

import calibre_sim as C
from params import B

BUDGET = float(sys.argv[1]) / 100 if len(sys.argv) > 1 else 0.0042     # peak strain while ticking
PARKED = 0.6 * BUDGET                                                   # peak strain while parked in SOFT / HARD
A = np.linspace(-math.pi / B.N, math.pi / B.N, 181)
V = np.array([C.lift(x) for x in A])
DV = np.gradient(V, A) / B.RT


def evaluate(p):
    t = p[:5]
    B.LEAF_PROFILE = tuple(zip((0, 8, 14, 21, B.LEAF_L), t))
    B.FOOT = dict(FREE=p[6] - 10, SOFT=p[5], HARD=p[6])
    B.PRELOAD = dict(SOFT=p[7], HARD=p[8])
    o = {}
    for m in ("SOFT", "HARD"):
        l = C.leaf(m)
        o[m] = (float((l["k"] * (l["pre"] + V) * DV).max()), l["eps"], l["eps_parked"], l["foot_lift"])
    return o


def score(p):
    o = evaluate(p)
    s = o["HARD"][0]
    s -= 4 * abs(o["SOFT"][0] - 0.5 * o["HARD"][0])
    for m in o:
        s -= 3e3 * max(0, o[m][1] - BUDGET) + 3e3 * max(0, o[m][2] - PARKED)
    return s


LO = np.array([.8, .8, .8, .8, .8, 12, 18, 0.05, 0.10])
HI = np.array([1.8, 1.8, 2.2, 2.2, 1.6, 17, 23, 0.30, 0.50])


ITER = 450


def climb(seed):
    r = np.random.default_rng(seed)
    x = LO + r.random(9) * (HI - LO)
    f, sig = score(x), 0.25
    for i in range(ITER):
        y = np.clip(x + r.normal(size=9) * sig * (HI - LO) * (r.random(9) < .4), LO, HI)
        g = score(y)
        if g > f:
            x, f = y, g
        sig = 0.25 * (1 - i / ITER) + 0.01
    return f, x.tolist()


if __name__ == "__main__":
    with Pool(3) as p:
        best = max(p.map(climb, range(6)))
    print(round(best[0], 3), [round(v, 2) for v in best[1]])
    print(json.dumps({k: [round(x, 4) for x in v] for k, v in evaluate(best[1]).items()}))
