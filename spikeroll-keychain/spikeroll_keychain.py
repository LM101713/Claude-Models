"""
Odd Layer SpikeRoll Keychain: the SpikeRoll swirl with a built-in key loop.

    python spikeroll_keychain.py          build and export into models/      (needs numpy, manifold3d; bpy optional)

The roller comes from the V2 generator (../spikeroll-v2/spikeroll.py) on its own coarse lattice: 6 columns,
4 half-rows, and micro spikes that split a deep cell 3 x 3 instead of 4 x 4 so a 0.4 mm nozzle can form them.
"""
import json
import os
import sys
from dataclasses import asdict, dataclass

import manifold3d as m3
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "spikeroll-v2"))
from spikeroll import Params, Roller, to_blender, write_3mf, write_stl  # noqa: E402

NAME = "SpikeRoll_Keychain"
BODY = Params(
    length=31.0, end_diameter=20.0, waist_diameter=15.6, end_band=7.0,
    columns=6, half_rows=4, divide=(1, 2, 3),
    height=(2.4, 1.6, 1.0),          # deep, soft, micro
    tip_radius=(1.0, 1.0, 0.6),
    ridge=(8.0, 2.8, 6.0),
    rim_height=1.4, rim_diameter=17.4, bed_chamfer=0.5,
    dish_diameter=14.0, dish_depth=-0.5,   # negative: a low dome that carries the loop
    socket_diameter=0.0,             # flat foot, for grip on the bed
    quality=30,
)


@dataclass
class Loop:
    hole: float = 5.0         # clear diameter for the ring
    leg: float = 3.8          # width of each leg, beside the hole
    thick: float = 3.0        # front to back, where the ring sits
    root_thick: float = 5.0   # front to back where the legs meet the body
    crown: float = 3.0        # material above the hole
    gap: float = 0.4          # hole bottom above the dome
    fillet: float = 1.2       # flare into the body
    edge: float = 0.8         # rounding of all outer edges
    hole_edge: float = 0.5    # rounding of the hole edges


LOOP = Loop()


class Body(Roller):
    def dish(self, r):
        a = self.P.dish_diameter / 2
        return self.P.dish_depth * np.clip(1 - (np.asarray(r, float) / a) ** 2, 0, 1) ** 1.5


def loft(rings, flip=False):
    """Closed solid through rings of equal point count."""
    n, V = len(rings[0]), np.concatenate(rings); F = []
    i = np.arange(n); j = (i + 1) % n
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        F += [np.stack([a + i, a + j, b + j], -1), np.stack([a + i, b + j, b + i], -1)]
    for k, s in ((0, -1), (len(rings) - 1, 1)):
        V = np.concatenate([V, rings[k].mean(0, keepdims=True)]); c = np.full(n, len(V) - 1)
        F.append(np.stack([k * n + i, k * n + j, c] if s > 0 else [k * n + j, k * n + i, c], -1))
    F = np.concatenate(F); F = F[:, ::-1] if flip else F
    m = m3.Manifold(m3.Mesh(V.astype(np.float32), F.astype(np.uint32)))
    assert m.status() == m3.Error.NoError and m.volume() > 0, (m.status(), m.volume())
    return m


class KeyLoop:
    def __init__(self, L=LOOP, B=BODY):
        self.L, self.top = L, B.length - B.dish_depth                 # top of the dome
        self.z0 = B.length                                            # legs start here
        self.zc = self.top + L.gap + L.hole / 2
        self.peak = self.zc + L.hole / 2 * np.sqrt(2)                 # 45 degree teardrop roof
        self.ztop = self.peak + L.crown
        self.a = L.hole / 2 + L.leg

    def half(self, z):
        """Half width and half thickness of the loop's outline at height z."""
        L, z = self.L, np.asarray(z, float)
        s = np.clip((z - self.zc) / (self.ztop - self.zc), 0, 1)
        flare = L.fillet * (1 - np.sqrt(np.clip(1 - np.clip(1 - (z - self.z0) / L.fillet, 0, 1) ** 2, 0, 1)))
        a = self.a * np.sqrt(1 - s ** 2) + flare
        t = np.clip((z - self.z0) / (self.peak - self.z0), 0, 1)      # 3 mm only where the ring sits
        b = (L.root_thick + (L.thick - L.root_thick) * t) / 2 + flare
        e = np.clip((z - (self.ztop - L.edge)) / L.edge, 0, 1)
        return a, b - L.edge * (1 - np.sqrt(1 - e ** 2))

    def solid(self):
        L = self.L; n = 24; q = np.linspace(0, np.pi / 2, n)
        zs = np.concatenate([[self.z0 - 2.0], self.z0 + np.linspace(0, L.fillet, 13), np.linspace(self.z0 + L.fillet, self.zc, 14)[1:],
                             self.zc + (self.ztop - self.zc) * np.sin(np.linspace(0, np.pi / 2 - .03, 48))[1:]])
        rings = []
        for z in zs:
            a, b = self.half(max(z, self.z0)); r = min(L.edge + (b - L.thick / 2) * .6 if b > L.thick / 2 else L.edge, a * .98, b * .98)
            pts = [np.stack([sx * (a - r) + r * np.cos(q + o), sy * (b - r) + r * np.sin(q + o)], -1)
                   for sx, sy, o in ((1, 1, 0), (-1, 1, np.pi / 2), (-1, -1, np.pi), (1, -1, 1.5 * np.pi))]
            p = np.concatenate(pts); rings.append(np.c_[p, np.full(len(p), z)])
        return loft(rings) - self.cutter()

    def cutter(self):
        L, R = self.L, self.L.hole / 2
        ph = np.linspace(-1.25 * np.pi, .25 * np.pi, 61)              # round below, two 45 degree flats above
        u = np.stack([np.cos(ph), np.sin(ph)], -1)
        flats = [np.linspace(u[-1], [0, np.sqrt(2)], 9)[1:], np.linspace([0, np.sqrt(2)], u[0], 9)[1:-1]]
        P = np.concatenate([u, *flats]); N = np.concatenate([u, np.tile(u[-1], (8, 1)), np.tile(u[0], (7, 1))])
        k = 68; N[k] = (0, np.sqrt(2))                                # the peak moves along both flats
        out = []
        e, h = L.hole_edge, np.linspace(0, np.pi / 2, 7)
        prof = [(-1.7, e)] + [(-1 + e / (L.thick / 2) * (1 - np.cos(t)) * 1.0, e * (1 - np.sin(t))) for t in h]
        prof += [(-w, o) for w, o in prof[::-1]]
        for w, off in prof:
            p = P * R + N * off; z = self.zc + p[:, 1]
            out.append(np.stack([p[:, 0], w * self.half(np.clip(z, self.z0, self.peak))[1], z], -1))
        return loft(out, flip=True)


def build(quality=None, tolerance=0.002):
    from dataclasses import replace
    P = BODY if quality is None else replace(BODY, quality=quality)
    R = Body(P); V, F, C = R.mesh()
    body = m3.Manifold(m3.Mesh(V.astype(np.float32), F.astype(np.uint32)))
    assert body.status() == m3.Error.NoError
    m = body + KeyLoop().solid(); assert m.status() == m3.Error.NoError and len(m.decompose()) == 1
    o = m.simplify(tolerance).to_mesh()
    return R, np.asarray(o.vert_properties)[:, :3].astype(float), np.asarray(o.tri_verts)


def main():
    out = os.path.join(HERE, "models"); os.makedirs(out, exist_ok=True)
    R, V, F = build(); K = KeyLoop()
    V[:, 2] -= V[:, 2].min()
    write_stl(f"{out}/{NAME}.stl", V, F); write_3mf(f"{out}/{NAME}.3mf", V, F, NAME)
    info = dict(body=asdict(BODY), loop=asdict(LOOP), total_height=round(float(K.ztop), 2), triangles=len(F), spikes=R.table())
    try:
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.scale_length = 0.001; bpy.context.scene.unit_settings.length_unit = "MILLIMETERS"
        _, changed = to_blender(NAME, V, F); info["blender_had_to_repair_mesh"] = bool(changed)
        bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{NAME}.blend", compress=True)
    except ImportError:
        pass
    json.dump(info, open(f"{out}/build.json", "w"), indent=1)
    print(json.dumps(info["spikes"]), "height", info["total_height"], len(F), "triangles")


if __name__ == "__main__":
    main()
    if "--step" in sys.argv:                 # simplified copy for editing in Fusion 360 (needs cadquery-ocp)
        sys.path.insert(0, os.path.join(HERE, "..", "spikeroll-mini"))
        from spikeroll_mini import step
        print("STEP faces:", step(f"{HERE}/models/{NAME}.step", build(6, 0.04)[1:]))
