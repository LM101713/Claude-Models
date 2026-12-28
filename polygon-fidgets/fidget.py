"""
Odd Layer polygon fidgets: Triangle and Pentagon, companions to the Odd Layer Hexagon Fidget.

    python fidget.py          build and export into models/      (needs numpy; bpy optional for the .blend; --step also needs OCP)

Nested rings, printed flat in one go. Every wall bulges outward at mid height, so a ring slides up or down
inside its neighbour until the bulge meets the narrower mouth, then stops. All surfaces are one rounded polygon
scaled to a different size at each height, so rings always match.
"""
import json
import os
import sys
from dataclasses import asdict, dataclass

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "spikeroll-v2"))
from spikeroll import to_blender, write_3mf, write_stl  # noqa: E402


@dataclass
class Params:
    sides: int
    size: float               # centre to flat side at the widest point of the outer ring (mm)
    rounding: float           # corner radius as a share of that distance
    core: float               # smallest centre-to-flat allowed for the solid middle piece
    height: float = 14.0
    wall: float = 1.6
    # fit. CLEARANCE IS UNVERIFIED until a test print
    gap: float = 0.45         # air between rings, per side
    bulge: float = 1.2        # how far a wall leans out at mid height. Must stay well above gap, or rings fall out
    land: float = 0.4         # short upright strip at the bulge
    chamfer: float = 0.4      # both ends of every wall: keeps the first layer from fusing rings
    # stick
    stick: float = 0.0        # height above the rings; 0 = none
    stick_size: float = 4.0   # radius; the stick is round


SHAPES = {"Triangle": Params(sides=3, size=27.0, rounding=.16, core=6.4), "Pentagon": Params(sides=5, size=33.0, rounding=.09, core=6.8)}
STICK = dict(stick=40.0)


def variants():
    from dataclasses import replace
    for n, P in SHAPES.items():
        yield f"{n}_Fidget", P
        yield f"{n}_Fidget_Stick", replace(P, **STICK)


def unit(P, arc=12, flat=6):
    """Rounded polygon with centre-to-flat distance 1, counter-clockwise, one corner pointing up."""
    h = np.pi / P.sides; k = P.rounding; out = []
    for i in range(P.sides):
        c = np.pi / 2 + 2 * h * i; m = (1 - k) / np.cos(h) * np.array([np.cos(c), np.sin(c)])
        t = c + np.linspace(-h, h, arc + 1); out.append(m + k * np.stack([np.cos(t), np.sin(t)], -1))
    pts = []
    for a, b in zip(out, out[1:] + out[:1]):
        pts += [a, a[-1] + (b[0] - a[-1]) * np.linspace(0, 1, flat + 1)[1:-1, None]]
    return np.concatenate(pts)


class Fidget:
    def __init__(self, P, arc=12, flat=6):
        self.P, self.U = P, unit(P, arc, flat); self.pitch = P.wall + P.gap; assert P.bulge > P.gap + .5
        self.rings = []; a = P.size
        while a - self.pitch >= P.core: self.rings.append(a); a -= self.pitch
        self.core = a                                                  # centre-to-flat of the middle piece

    @property
    def travel(self):
        """How far one ring slides against the next, each way, when both stay level and centred."""
        P = self.P
        return P.gap * (P.height - P.land) / 2 / P.bulge

    def lean(self, z):
        P = self.P
        return P.bulge * np.clip((abs(z - P.height / 2) - P.land / 2) / ((P.height - P.land) / 2), 0, 1)

    def levels(self):
        P = self.P; H, l = P.height, P.land / 2
        m = (1 - P.rounding) / np.cos(np.pi / P.sides) + P.rounding       # corners stick out this much more than the flats
        c = m * P.chamfer / (1 - m * P.bulge / ((H - P.land) / 2)) + .02  # so the chamfer stays at 45 degrees even there
        return [0, c, H / 2 - l, H / 2 + l, H - c, H]

    def loop(self, a, z):
        return np.c_[self.U * a, np.full(len(self.U), z)]

    def ring(self, a):
        """One closed ring: up the outside, down the inside."""
        P = self.P; z = self.levels(); cut = [P.chamfer, 0, 0, 0, 0, P.chamfer]
        prof = [(a - self.lean(q) - c, q) for q, c in zip(z, cut)]
        prof += [(a - self.lean(q) - P.wall + c, q) for q, c in zip(z[::-1], cut[::-1])]
        n, m = len(self.U), len(prof); V = np.concatenate([self.loop(*p) for p in prof]); i = np.arange(n); j = (i + 1) % n; F = []
        for k in range(m):
            A, B = k * n, (k + 1) % m * n
            F += [np.stack([A + i, A + j, B + j], -1), np.stack([A + i, B + j, B + i], -1)]
        return V, np.concatenate(F)

    def middle(self):
        """Solid middle piece, with the stick growing out of it."""
        P = self.P; z = self.levels(); a = self.core
        prof = [(a - self.lean(q) - (P.chamfer if q in (0, P.height) and not (P.stick and q) else 0), q) for q in z]
        if P.stick:
            top, r = prof[-1][0], P.stick_size; H = P.height; f = top - r            # flared root, slight taper, domed end
            prof += [(r + .3 + (f - .3) * (1 - np.sin(t)), H + 4 * (1 - np.cos(t))) for t in np.linspace(0, np.pi / 2, 9)[1:]]
            e = 1.6; prof += [(r, H + P.stick - e)] + [(r - e * (1 - np.cos(t)), H + P.stick - e + e * np.sin(t)) for t in np.linspace(0, np.pi / 2 - .15, 7)[1:]]
        circle = self.U / np.hypot(*self.U.T)[:, None]

        def section(a, q):                                             # polygon below, turning round over the first 4 mm of the stick
            w = np.clip((q - P.height) / 4, 0, 1); return np.c_[a * ((1 - w) * self.U + w * circle), np.full(len(circle), q)]
        n = len(self.U); V = np.concatenate([section(*p) for p in prof] + [[[0, 0, prof[0][1]], [0, 0, prof[-1][1]]]]); i = np.arange(n); j = (i + 1) % n; F = []
        for k in range(len(prof) - 1):
            A, B = k * n, (k + 1) * n; F += [np.stack([A + i, A + j, B + j], -1), np.stack([A + i, B + j, B + i], -1)]
        lo, hi = len(V) - 2, len(V) - 1; T = (len(prof) - 1) * n
        F += [np.stack([j, i, np.full(n, lo)], -1), np.stack([T + i, T + j, np.full(n, hi)], -1)]
        return V, np.concatenate(F)

    def parts(self):
        """Outer ring first, middle piece last."""
        return [self.ring(a) for a in self.rings] + [self.middle()]

    def mesh(self):
        V, F, o = [], [], 0
        for v, f in self.parts(): V.append(v); F.append(f + o); o += len(v)
        return np.concatenate(V), np.concatenate(F)


def step(path, parts):
    """Every ring as its own clean solid, for Fusion 360."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.gp import gp_Pnt
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    from OCP.TopoDS import TopoDS, TopoDS_Compound
    B, C = BRep_Builder(), TopoDS_Compound(); B.MakeCompound(C)
    for V, F in parts:
        P = [gp_Pnt(*map(float, v)) for v in V]; sew = BRepBuilderAPI_Sewing(1e-4)
        for a, b, c in F: sew.Add(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakePolygon(P[a], P[b], P[c], True).Wire()).Face())
        sew.Perform(); u = ShapeUpgrade_UnifySameDomain(BRepBuilderAPI_MakeSolid(TopoDS.Shell(sew.SewedShape())).Solid()); u.Build(); B.Add(C, u.Shape())
    w = STEPControl_Writer(); w.Transfer(C, STEPControl_AsIs); w.Write(path)


def main():
    out = os.path.join(HERE, "models"); os.makedirs(out, exist_ok=True); info = {}
    try:
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.scale_length = 0.001; bpy.context.scene.unit_settings.length_unit = "MILLIMETERS"
    except ImportError:
        bpy = None
    for i, (name, P) in enumerate(variants()):
        f = Fidget(P); V, F = f.mesh(); write_stl(f"{out}/{name}.stl", V, F); write_3mf(f"{out}/{name}.3mf", V, F, name)
        if "--step" in sys.argv: step(f"{out}/{name}.step", Fidget(P, 4, 1).parts())       # fewer facets on the corners
        info[name] = dict(params=asdict(P), moving_parts=len(f.rings) + 1, slide_each_way_per_ring_mm=round(f.travel, 2), triangles=len(F))
        print(name, "size", np.ptp(V, 0).round(1), "parts", len(f.rings) + 1, "slide", round(f.travel, 2), "core", round(f.core, 2))
        if bpy:
            ob, ch = to_blender(name, V, F); ob.location.x = i * 100; info[name]["blender_had_to_repair_mesh"] = bool(ch)
    json.dump(info, open(f"{out}/build.json", "w"), indent=1)
    if bpy: bpy.ops.wm.save_as_mainfile(filepath=f"{out}/Polygon_Fidgets.blend", compress=True)


if __name__ == "__main__":
    main()
