import sys, time, math, numpy as np
import stairs as ST
from stairs import ROOT, Part, best
sys.path.insert(0, ROOT + "/v2")
from skin.params import P
s = math.sqrt(0.5)
blk = Part(ROOT + "/v2/parts/print/01B_block.stl", 0.2)
fine = Part(ROOT + "/v2/parts/print/01B_block.stl", 0.04, 0.04)
def eng(bank, x, y, z): return np.array([x, s * y - s * z, s * y + s * z]) if bank == "A" else np.array([-x, -(s * y - s * z), s * y + s * z])
def test(name, x, y, z0, z1, want):
    p = eng("A", x, y, 0) + [0, 0, 32]; d = eng("A", x, y, 1) - eng("A", x, y, 0)
    drawn = 2 * fine.slanted(p, d, z0, z1)
    r = []
    for sw in (0.0, 0.05):
        fixed = 2 * blk.slanted(p, d, z0, z1, sw)
        b = 2 * best(lambda q: blk.slanted(p, d, z0, z1, sw, x=q), 4)[0]
        r.append((fixed, b))
    print(f"{name:28s} drawn {drawn:.2f} | layers only: {r[0][1]:.2f} (in place {r[0][0]:.2f}) | + swell 0.05/side: {r[1][1]:.2f} (in place {r[1][0]:.2f}) | needs {want}", flush=True)
t = time.time()
for k, x in enumerate(P.BANK_A_CYL_X[:2]): test(f"rail hole {k+1}", x, P.RAIL_OFFSET, P.RAIL_BOTTOM + 0.25, P.FACE_DIST - 0.85, "3.00 rail")
for x, y in P.locator_xy: test(f"peg hole {x:.0f},{y:.0f}", x, y, P.FACE_DIST - P.LOCATOR_H, P.FACE_DIST - 0.65, "6.00 peg")
test("bank insert hole", P.bank_between_x[0], P.BLOCK_SCREW_VALLEY_Y, P.FACE_DIST - P.INSERT_DEPTH + .2, P.FACE_DIST - 0.05, "4.05 (T2)")
print(round(time.time() - t), "s")
