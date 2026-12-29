"""
Odd Layer SpikeRoll V2: parametric generator (Blender / bpy).

    blender -b -P spikeroll.py            build, check, export into models/
    python  spikeroll.py                  same, with the bpy module installed (pip install bpy)

In Blender's Text Editor: open this file, edit Params, press Run Script.

How it works
------------
The roller is one closed surface, r(theta, z), so there is nothing to boolean, join or repair.

Spikes sit on a diamond lattice. In lattice coordinates (p, q) one deep spike is a unit square with
zero height on its edges. Dividing that square 2 x 2 gives four soft spikes, 4 x 4 gives sixteen micro
spikes, and their outer edges still land on zero height. Lines of constant p are helices, so a band of
whole p-columns winds around the body and meets its neighbour exactly, whatever texture each carries.
Mesh rows and columns fall on lattice lines, which keeps every crease crisp.
"""
import json
import os
import sys
import zipfile
from dataclasses import asdict, dataclass

import numpy as np

PI = np.pi


@dataclass
class Params:
    # body (mm). Diameters are measured over the spike tips.
    length: float = 76.0
    end_diameter: float = 36.0
    waist_diameter: float = 30.0
    end_band: float = 15.0        # full diameter is held this far in from each end, so it rolls level
    # lattice
    columns: int = 6              # deep-size columns around; must divide by 3 (one third per band)
    half_rows: int = 6            # half-rows end to end. half_rows == columns gives exactly half a turn
    divide: tuple = (1, 2, 4)     # deep cell is split 1x1, 2x2, 4x4 for deep, soft, micro
    # spikes, in the order deep, soft, micro
    height: tuple = (6.4, 3.4, 1.7)
    tip_radius: tuple = (0.30, 0.30, 0.25)   # a target: a spike this tall and narrow may cap it (see build.json)
    ridge: tuple = (10.0, 10.0, 10.0)   # crease sharpness: 10 = crisp pyramid, 2.8 = soft dome
    # ends
    rim_height: float = 1.8
    rim_diameter: float = 31.6
    bed_chamfer: float = 0.6
    dish_diameter: float = 24.0   # thumb dish, top
    dish_depth: float = 2.8
    socket_diameter: float = 11.0 # 45 degree fingertip socket, bottom; 0 = flat
    # mesh: grid steps per half-column. 36 = export, 60 = renders
    quality: int = 36


ZONES = ("deep", "soft", "micro")


class Roller:
    def __init__(self, P):
        assert P.columns % 3 == 0, "columns must divide by 3"
        self.P = P
        L = P.length
        z = np.linspace(0, L, 8001)
        mid = self.envelope(z) - np.mean(P.height) / 2
        c = np.concatenate([[0], np.cumsum(np.diff(z) / ((mid[1:] + mid[:-1]) / 2))])
        self._z, self._v = z, c / c[-1] * P.half_rows     # conformal: diamonds keep their shape
        self.eps = [self._solve_eps(k) for k in range(3)]

    # ---- profile -------------------------------------------------------------------------
    def envelope(self, z):
        """Radius over the spike tips: a cosine waist between two level end bands."""
        P = self.P
        t = np.minimum(np.abs(np.asarray(z, float) - P.length / 2) / (P.length / 2 - P.end_band), 1)
        return P.waist_diameter / 2 + (P.end_diameter - P.waist_diameter) / 2 * (1 - np.cos(PI * t)) / 2

    def v(self, z):
        return np.interp(z, self._z, self._v)

    def z_of_v(self, v):
        return np.interp(v, self._v, self._z)

    def cell(self, k, z=None):
        """Half-diagonals (around, along) of a zone-k spike at height z, measured at the tips."""
        P = self.P
        z = P.length / 2 if z is None else z
        b = (self.z_of_v(self.v(z) + .1) - self.z_of_v(self.v(z) - .1)) / .2
        return PI * float(self.envelope(z)) / P.columns / P.divide[k], float(b) / P.divide[k]

    def _solve_eps(self, k):
        """Tip rounding that gives the requested radius: R = s^2 e (sqrt(1+e^2) - e) / h."""
        a, b = self.cell(k)
        s2 = (a * b) ** 2 / (a * a + b * b)
        want = min(self.P.tip_radius[k] * self.P.height[k] / s2, 0.46)
        e = np.linspace(1e-3, 4, 40001)
        return float(np.interp(want, e * (np.sqrt(1 + e * e) - e), e))

    # ---- texture -------------------------------------------------------------------------
    def _spike(self, fp, fq, k):
        n, e = self.P.ridge[k], self.eps[k]
        a, b = 2 * np.abs(fp), 2 * np.abs(fq)
        m = np.maximum(a, b)
        mm = np.maximum(m, 1e-9)
        d = mm * ((a / mm) ** n + (b / mm) ** n) ** (1 / n)
        d = np.where(m > 1e-9, d, 0)
        d = d + (m - d) * m ** 3                    # exactly zero height on the cell edge
        return (np.sqrt(1 + e * e) - np.sqrt(d * d + e * e)) / (np.sqrt(1 + e * e) - e)

    def side(self, th, z):
        """Untrimmed side surface. Returns radius and zone index."""
        P = self.P
        x, v = P.columns * th / PI, self.v(z)
        p, q = (x + v) / 2, (x - v) / 2
        per = P.columns // 3
        t = np.mod(p + 0.5, P.columns) / per        # 0-1 deep, 1-2 soft, 2-3 micro
        zone = np.minimum(np.floor(np.mod(np.round(p), P.columns) / per).astype(int), 2)
        d, s, m = P.height
        # Valley depth along a helix-to-helix cut: constant inside a band, sloping across the last
        # spike before the next band so that neighbouring valleys meet at the same depth.
        w = 1 / per
        knots, depths = [0, w, 1 - w, 1, 2 - w / 2, 2, 3], [m, d, d, s, s, m, m]
        h, depth = np.zeros_like(p), np.zeros_like(p)
        for k in range(3):
            n = P.divide[k]; off = 0.0 if n % 2 else 0.5      # cell edges always land on the deep cell's edges
            cp = np.round(p * n + off)
            fp, fq = p * n + off - cp, q * n + off - np.round(q * n + off)
            on = zone == k
            h = np.where(on, self._spike(fp, fq, k), h)
            # depth is read at the foot of the spike, straight out from its tip: every face is flat
            f = np.maximum(2 * np.maximum(np.abs(fp), np.abs(fq)), 1e-9)
            foot = (cp - off + fp / f) / n
            u = np.clip((foot - (cp - off) / n) + np.mod((cp - off) / n + 0.5, P.columns), 0, P.columns) / per
            depth = np.where(on, np.interp(u, knots, depths), depth)
        return self.envelope(z) - depth * (1 - h), zone

    def outer(self, th, z):
        """Side surface with both rims. Spikes grow out of the bottom rim at 42 degrees from
        vertical and end under the top rim, so the ends need no support either."""
        P = self.P
        r, zone = self.side(th, z)
        R, H, e = P.rim_diameter / 2, P.rim_height, P.length - z
        r = np.minimum(np.maximum(r, R - np.maximum(e - H, 0) - 1e3 * (e < 0)), R + np.maximum(e - H, 0) * 1.2)
        r = np.minimum(r, R + np.maximum(z - H, 0) * 0.9)
        r = np.where(z <= H + 1e-9, R - np.maximum(P.bed_chamfer - z, 0), r)
        k = np.clip(e / H, 0, 1)
        r = np.where(e <= H + 1e-9, R - 1.5 * (1 - np.sqrt(np.maximum(1 - (1 - k) ** 2, 0))), r)
        return r, zone

    def dish(self, r):
        """Depth of the thumb dish: a sphere with a softened lip."""
        P = self.P
        a, d = P.dish_diameter / 2, P.dish_depth
        Rs = (a * a + d * d) / (2 * d)
        x = np.sqrt(np.maximum(Rs ** 2 - r ** 2, 0)) - (Rs - d)
        return np.maximum((x + np.sqrt(x * x + .36)) / 2 - .10, 0) * d / ((d + np.sqrt(d * d + .36)) / 2 - .10)

    # ---- mesh ----------------------------------------------------------------------------
    def mesh(self):
        """Vertices (n,3), triangles (m,3), zone per vertex (3 = plain rim)."""
        P = self.P
        nt = 2 * P.columns * P.quality
        th = np.arange(nt) / nt * 2 * PI
        L, H = P.length, P.rim_height
        zs = self.z_of_v(np.linspace(0, P.half_rows, P.half_rows * P.quality + 1))
        zs = zs[(zs > H + .12) & (zs < L - H - .12)]
        top = L - H * np.cos(np.linspace(0, PI / 2, 9))
        zs = np.concatenate([[0, P.bed_chamfer, H], zs, top])
        TH, Z = np.meshgrid(th, zs)
        R, zone = self.outer(TH, Z)
        zone = np.where((Z <= H + 1e-9) | (Z >= L - H - 1e-9), 3, zone)
        V = [np.stack([R * np.cos(TH), R * np.sin(TH), Z], -1).reshape(-1, 3)]
        C = [zone.reshape(-1)]
        i = np.arange(len(zs) - 1)[:, None] * nt + np.arange(nt)[None]
        j = np.arange(len(zs) - 1)[:, None] * nt + (np.arange(nt)[None] + 1) % nt
        a, b, c, d = i, j, j + nt, i + nt
        # split each quad along the crease that runs through it
        M = self.outer(*np.meshgrid(th + PI / nt, (zs[1:] + zs[:-1]) / 2))[0]
        rad = R.reshape(-1)
        ac = (np.abs(rad[a] + rad[c] - 2 * M) <= np.abs(rad[b] + rad[d] - 2 * M))[..., None]
        F = [np.where(ac, np.stack([a, b, c], -1), np.stack([a, b, d], -1)).reshape(-1, 3),
             np.where(ac, np.stack([a, c, d], -1), np.stack([b, c, d], -1)).reshape(-1, 3)]
        count = len(V[0])

        def cap(edge0, r_edge, rings, pole, flip):
            """Close an end with rings that halve their point count towards the centre."""
            nonlocal count
            prev, n = edge0 + np.arange(nt), nt
            for r, z in rings:
                m = n // 2 if n % 2 == 0 and 2 * PI * r / n < 0.22 and n > 40 else n
                ang = np.arange(m) / m * 2 * PI
                V.append(np.stack([r * np.cos(ang), r * np.sin(ang), np.full(m, z)], -1)); C.append(np.full(m, 3))
                new = count + np.arange(m); count += m
                if m == n:
                    q0, q1, s0, s1 = prev, np.roll(prev, -1), new, np.roll(new, -1)
                    t = np.concatenate([np.stack([q0, q1, s1], -1), np.stack([q0, s1, s0], -1)])
                else:
                    f0, f1, f2 = prev[0::2], prev[1::2], np.roll(prev[0::2], -1)
                    s0, s1 = new, np.roll(new, -1)
                    t = np.concatenate([np.stack([f0, f1, s0], -1), np.stack([f1, s1, s0], -1), np.stack([f1, f2, s1], -1)])
                F.append(t[:, ::-1] if flip else t); prev, n = new, m
            V.append(np.array([[0, 0, pole]])); C.append(np.array([3]))
            t = np.stack([prev, np.roll(prev, -1), np.full(n, count)], -1); count += 1
            F.append(t[:, ::-1] if flip else t)

        rt = P.rim_diameter / 2 - 1.5
        rr = np.concatenate([np.linspace(rt, 0, 34)[1:-1]])
        cap((len(zs) - 1) * nt, rt, [(r, L - self.dish(r)) for r in rr], L - self.dish(0.0), False)
        s = P.socket_diameter / 2
        rings = [(r, 0.0) for r in np.linspace(P.rim_diameter / 2 - P.bed_chamfer, max(s, .5), 6)[1:]]
        if s:
            rings += [(s - t, t) for t in np.linspace(0, s - .5, 12)[1:]]      # true 45 degree cone, up to its point
        cap(0, 0, rings, s if s else 0.0, True)
        return np.concatenate(V), np.concatenate(F), np.concatenate(C)

    def table(self):
        out = []
        for k in range(3):
            a, b = self.cell(k)
            out.append(dict(zone=ZONES[k], columns_per_band=self.P.columns // 3 * self.P.divide[k], height_mm=self.P.height[k],
                            tip_spacing_mm=round(float(np.hypot(a, b)), 1), base_width_mm=round(2 * a * b / float(np.hypot(a, b)), 1),
                            tip_radius_mm=round(min(self.P.tip_radius[k], .46 * (a * b) ** 2 / (a * a + b * b) / self.P.height[k]), 2)))
        return out


# ------------------------------------------------------------------------------------ export

def write_stl(path, V, F):
    t = V[F].astype("<f4")
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, t
    with open(path, "wb") as f:
        f.write(b"Odd Layer SpikeRoll V2".ljust(80)); f.write(np.uint32(len(F)).tobytes()); f.write(rec.tobytes())


def write_3mf(path, V, F, name):
    vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in V)
    ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F)
    ns = "http://schemas.microsoft.com/3dmanufacturing"
    model = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="{ns}/core/2015/02">'
             f'<metadata name="Title">{name}</metadata><metadata name="Designer">Odd Layer</metadata>'
             f'<resources><object id="1" name="{name}" type="model"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles>'
             f'</mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 128 128 0"/></build></model>')
    pk = "http://schemas.openxmlformats.org/package/2006"
    ct = (f'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="{pk}/content-types"><Default Extension="rels" '
          f'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" '
          'ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = (f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{pk}/relationships"><Relationship '
            f'Target="/3D/3dmodel.model" Id="rel0" Type="{ns}/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct); z.writestr("_rels/.rels", rels); z.writestr("3D/3dmodel.model", model)


def to_blender(name, V, F, coll=None):
    import bpy
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * 3)
    me.update(); changed = me.validate()
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob, changed


def step(path, mesh):
    """Faceted STEP from a coarse (V, F) mesh, for editing in Fusion 360. Needs cadquery-ocp."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.gp import gp_Pnt
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    from OCP.TopoDS import TopoDS
    V, F = mesh
    P = [gp_Pnt(*map(float, v)) for v in V]
    sew = BRepBuilderAPI_Sewing(1e-4)
    for a, b, c in F:
        sew.Add(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakePolygon(P[a], P[b], P[c], True).Wire()).Face())
    sew.Perform()
    solid = BRepBuilderAPI_MakeSolid(TopoDS.Shell(sew.SewedShape())).Solid()
    w = STEPControl_Writer(); w.Transfer(solid, STEPControl_AsIs); w.Write(path)
    return len(F)


# Two bodies: the waisted one is the product, the straight one is the shape shown in the concept study.
VARIANTS = {"SpikeRoll_V2": Params(),
            "SpikeRoll_V2_straight": Params(end_diameter=36.0, waist_diameter=36.0)}


def main():
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        here = os.getcwd()
    out = os.path.join(here, "models"); os.makedirs(out, exist_ok=True)
    info = {}
    try:
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.scale_length = 0.001; bpy.context.scene.unit_settings.length_unit = "MILLIMETERS"
    except ImportError:
        bpy = None
    for i, (name, P) in enumerate(VARIANTS.items()):
        R = Roller(P); V, F, _ = R.mesh()
        write_stl(f"{out}/{name}.stl", V, F); write_3mf(f"{out}/{name}.3mf", V, F, name)
        info[name] = dict(params=asdict(P), triangles=len(F), spikes=R.table())
        if bpy:
            ob, changed = to_blender(name, V, F); ob.location.x = i * 50
            info[name]["blender_had_to_repair_mesh"] = bool(changed)
        print(name, len(F), "triangles")
    json.dump(info, open(f"{out}/build.json", "w"), indent=1)
    if bpy:
        try:
            bpy.data.texts.load(os.path.join(here, "spikeroll.py")).use_fake_user = True
        except RuntimeError:
            pass
        bpy.ops.wm.save_as_mainfile(filepath=f"{out}/SpikeRoll_V2.blend", compress=True)


if __name__ == "__main__":
    main()
