"""Rail and peg holes of the block measured in the TOOL PATHS of test slice 01T (beads as wide as the slicer lays them)."""
import sys, math, numpy as np, trimesh, shapely
sys.dont_write_bytecode = True
import stairs as ST, gcode_layers as G
from stairs import ROOT, Part, best
from shapely.geometry import box as sbox
from skin.params import P
s = math.sqrt(.5)
f = ROOT + "/v2/parts/print/01T_block_test_slice.stl"
m = trimesh.load(f, force="mesh"); c = m.bounds.mean(0); print("01T bounds", m.bounds.round(2).tolist())
L = G.load("gc/01T_block_test_slice.gcode", center=(160 - c[0], 160 - c[1]))
class Paths(Part):
    def poly(self, k, b, sw):
        key = (k, tuple(np.round(b, 2)), sw)
        if key not in self.cache:
            z = self.layer(k)[1]
            i = min(range(len(L)), key=lambda j: abs(L[j][0] - z))
            q = [p for p in L[i][2] if shapely.LineString(p[2]).intersects(sbox(*b))]
            self.cache[key] = G.area(q).buffer(sw).intersection(sbox(*b)) if q else shapely.Polygon()
        return self.cache[key]
q = Paths(f, 0.2)
dx = -84.875
def test(name, bank, x, y, z0, z1, want):
    e = (lambda x, y, z: np.array([x, s * y - s * z, s * y + s * z])) if bank == "A" else (lambda x, y, z: np.array([-x, -(s * y - s * z), s * y + s * z]))
    p = e(x, y, 0) + [dx, 0, 32]; d = e(x, y, 1) - e(x, y, 0)
    r = [2 * best(lambda v: q.slanted(p, d, z0, z1, sw, x=v), 4)[0] for sw in (0.0, 0.05)]
    print(f"{name:22s} straight from the tool paths {r[0]:.2f}, with 0.05 swell a side {r[1]:.2f}, needs {want}")
test("rail hole, cyl 2", "A", 71.75, P.RAIL_OFFSET, P.RAIL_BOTTOM + .25, P.FACE_DIST - .85, "3.00")
test("rail hole, cyl 1", "B", -78.25, P.RAIL_OFFSET, P.RAIL_BOTTOM + .25, P.FACE_DIST - .85, "3.00")
test("peg hole, bank A", "A", 89.75, 21.0, P.FACE_DIST - P.LOCATOR_H, P.FACE_DIST - .65, "6.00")
test("peg hole, bank B", "B", -96.25, 21.0, P.FACE_DIST - P.LOCATOR_H, P.FACE_DIST - .65, "6.00")
