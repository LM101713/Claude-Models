"""Bear Cup Car Adapter: a car cup-holder adapter for the 20 oz glass bear cold cup.

A bear-shaped sleeve holds the bottom of the cup, and a round post below it drops into
an ordinary car cup holder. The design is original. It is drawn from scratch to the same
idea as the adapters sold for this cup, sized from a photo of one, and carries no logos.

    pip install -r requirements.txt
    python bear_cup_adapter.py            # writes models/ and the validation report

Every size lives in PARAMS below. If the cup or the car's holder measures differently,
change the numbers and run it again. The script rebuilds every file and every check.

Printing: upright as exported, no supports. The underside of the sleeve is a 45 degree
skirt, so nothing overhangs past 45 degrees (the original's flat step needs supports).
"""

import json
import math
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
from manifold3d import Manifold, Mesh
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
OUT = HERE / "models"

PARAMS = {
    # --- bear-shaped pocket (inside of the sleeve), mm, +y is the bear's front ---
    # The outline is a union of circles: two hips, a back, two feet, then rounded.
    "hip_r": 36.0, "hip_x": 18.0, "hip_y": 0.0,
    "back_r": 43.0, "back_y": -10.0,
    "foot_r": 23.0, "foot_x": 15.0, "foot_y": 28.0,
    "fill_concave": 7.0,      # radius that rounds the dips between lobes
    "round_convex": 3.0,      # radius that rounds the outside corners
    "wall": 3.0,              # sleeve wall thickness
    "pocket_depth": 45.0,     # floor to rim
    "rim_lead_in": 1.0,       # 45 deg chamfer on the inside of the rim
    "rim_outer_chamfer": 0.6,
    "floor_chamfer": 1.0,     # 45 deg chamfer where the pocket wall meets the floor
    # --- post that goes into the car's cup holder ---
    "post_d": 66.0,           # diameter at the top of the post (size M)
    "post_h": 45.0,           # straight part of the post, below the skirt
    "post_taper_deg": 1.0,    # draft: the post narrows toward the bottom, like the holder
    "post_bottom_chamfer": 1.0,
    "skirt_blend": 3.0,       # rounded blend where the 45 deg skirt meets the post
    # --- drain ---
    "drain_d": 6.0,           # condensation drain through the middle; 0 for none
    # --- fit test rings ---
    "ring_h": 6.0,
    # --- assumed cup, used only for the clearance check ---
    # Published: ~10 cm wide x 21 cm tall overall (widest = head and ears). From the photo the
    # lower body is ~95 mm wide; from the 591 ml capacity it is ~80-88 mm front to back.
    # The pocket is checked against the upper end of that range.
    "cup_base_w": 98.0, "cup_base_d": 88.0,
    # --- sampling ---
    "n_theta": 360,
}

POST_SIZES = {"S": 63.0, "M": 66.0, "L": 70.0}
PLA_DENSITY = 1.24  # g/cm3


# ----------------------------------------------------------------------------- outline
def pocket_outline(p):
    circles = [
        Point(-p["hip_x"], p["hip_y"]).buffer(p["hip_r"], 256),
        Point(p["hip_x"], p["hip_y"]).buffer(p["hip_r"], 256),
        Point(0.0, p["back_y"]).buffer(p["back_r"], 256),
        Point(-p["foot_x"], p["foot_y"]).buffer(p["foot_r"], 256),
        Point(p["foot_x"], p["foot_y"]).buffer(p["foot_r"], 256),
    ]
    shape = unary_union(circles)
    shape = shape.buffer(p["fill_concave"], 256).buffer(-p["fill_concave"], 256)
    shape = shape.buffer(-p["round_convex"], 256).buffer(p["round_convex"], 256)
    return shape


def radial(poly, n):
    """Distance from the origin to the outline along n evenly spaced rays.

    Fails if the outline is not star-shaped from the origin (a ray would cross it twice),
    because the loft below needs exactly one radius per angle."""
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    r = np.empty(n)
    for i, t in enumerate(th):
        ray = LineString([(0.0, 0.0), (300.0 * math.cos(t), 300.0 * math.sin(t))])
        seg = ray.intersection(poly)
        if seg.geom_type != "LineString":
            raise ValueError(f"outline is not star-shaped at {math.degrees(t):.1f} deg")
        r[i] = seg.length
    return th, r


# ----------------------------------------------------------------------------- loft
def loft(th, rings):
    """Closed solid from rings of (z, r[theta]); caps are fans to the axis."""
    n = len(th)
    c, s = np.cos(th), np.sin(th)
    verts = []
    for z, r in rings:
        verts.append(np.stack([r * c, r * s, np.full(n, z)], axis=1))
    verts = np.concatenate(verts)
    m = len(rings)
    bot = len(verts)
    top = bot + 1
    verts = np.vstack([verts, [0, 0, rings[0][0]], [0, 0, rings[-1][0]]])
    tris = []
    j = np.arange(n)
    k = (j + 1) % n
    for i in range(m - 1):
        a, b = i * n + j, i * n + k
        a2, b2 = (i + 1) * n + j, (i + 1) * n + k
        tris.append(np.stack([a, b, b2], 1))
        tris.append(np.stack([a, b2, a2], 1))
    tris.append(np.stack([np.full(n, bot), k, j], 1))
    last = (m - 1) * n
    tris.append(np.stack([np.full(n, top), last + j, last + k], 1))
    tris = np.concatenate(tris).astype(np.uint32)
    mesh = Mesh(vert_properties=verts.astype(np.float32), tri_verts=tris)
    out = Manifold(mesh)
    if out.status().name != "NoError" or out.volume() <= 0:
        raise RuntimeError(f"loft failed: {out.status()}")
    return out


def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.maximum(a, b) + h * h * k * 0.25


# ----------------------------------------------------------------------------- parts
def build(p, post_d):
    pocket = pocket_outline(p)
    outer = pocket.buffer(p["wall"], 256)
    n = p["n_theta"]
    th, r_in = radial(pocket, n)
    _, r_out = radial(outer, n)

    R_top = post_d / 2.0
    R_bot = R_top - p["post_h"] * math.tan(math.radians(p["post_taper_deg"]))
    T = float(np.max(r_out - R_top))         # skirt height at 45 deg
    z_post = p["post_h"]
    z_floor = z_post + T                      # top of the skirt = pocket floor
    z_top = z_floor + p["pocket_depth"]
    ones = np.ones(n)

    def post_r(z):
        return R_bot + (R_top - R_bot) * min(z, z_post) / z_post

    rings = [(0.0, (R_bot - p["post_bottom_chamfer"]) * ones),
             (p["post_bottom_chamfer"], post_r(p["post_bottom_chamfer"]) * ones)]
    k = p["skirt_blend"]
    z_start = z_post - 0.0
    zs = np.arange(z_start, z_floor, 0.5)
    for z in zs:
        cone = r_out - (z_floor - z)
        rings.append((float(z), np.minimum(smax(post_r(z) * ones, cone, k), r_out)))
    rings.append((z_floor, r_out.copy()))
    rings.append((z_top - p["rim_outer_chamfer"], r_out.copy()))
    rings.append((z_top, r_out - p["rim_outer_chamfer"]))
    body = loft(th, rings)

    fc, li = p["floor_chamfer"], p["rim_lead_in"]
    cut = loft(th, [
        (z_floor, r_in - fc),
        (z_floor + fc, r_in.copy()),
        (z_top - li, r_in.copy()),
        (z_top, r_in + li),
        (z_top + 2.0, r_in + li + 2.0),
    ])
    part = body - cut
    if p["drain_d"] > 0:
        part = part - Manifold.cylinder(z_top + 10, p["drain_d"] / 2, p["drain_d"] / 2, 64).translate([0, 0, -5])
    info = dict(R_top=R_top, R_bot=R_bot, skirt_h=T, z_floor=z_floor, z_top=z_top,
                pocket=pocket, outer=outer, r_in=r_in, r_out=r_out, th=th)
    return part, info


def fit_ring(p, info):
    """A short slice of the sleeve: slide it over the bottom of the cup to check the fit."""
    th, r_in, r_out = info["th"], info["r_in"], info["r_out"]
    h = p["ring_h"]
    body = loft(th, [(0.0, r_out.copy()), (h, r_out.copy())])
    cut = loft(th, [(-1.0, r_in + 1.0), (0.0, r_in.copy()), (h, r_in.copy()), (h + 1.0, r_in + 1.0)])
    return body - cut


def post_ring(p, post_d, info):
    """A short slice of the post (with its taper and chamfer): try it in the car's holder."""
    R_top, R_bot = post_d / 2, info["R_bot"]
    # the bottom 12 mm of the real post, so the taper and chamfer match
    h = 12.0
    r_at = lambda z: R_bot + (R_top - R_bot) * z / p["post_h"]
    c = p["post_bottom_chamfer"]
    th = info["th"]
    one = np.ones(len(th))
    body = loft(th, [(0.0, (R_bot - c) * one), (c, r_at(c) * one), (h, r_at(h) * one)])
    return body - Manifold.cylinder(h + 2, R_bot - 4.0, R_bot - 4.0, 128).translate([0, 0, -1])


# ----------------------------------------------------------------------------- export
def mesh_arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3].astype(np.float64), np.asarray(mesh.tri_verts).astype(np.int64)


def write_stl(path, m, name):
    v, t = mesh_arrays(m)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    nrm = np.cross(b - a, c - a)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-20
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
    rec["n"], rec["a"], rec["b"], rec["c"] = nrm, a, b, c
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())


def write_3mf(path, objects, title):
    """objects: list of (name, manifold, (x, y) bed position)."""
    res, items = [], []
    for i, (name, m, (px, py)) in enumerate(objects, start=1):
        v, t = mesh_arrays(m)
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t)
        res.append(f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{vs}</vertices>'
                   f"<triangles>{ts}</triangles></mesh></object>")
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {px:.3f} {py:.3f} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{title}</metadata>'
             f"<resources>{''.join(res)}</resources><build>{''.join(items)}</build></model>")
    ct = ('<?xml version="1.0" encoding="UTF-8"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def read_stl(path):
    data = Path(path).read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
    return rec


# ----------------------------------------------------------------------------- checks
def overhang_worst(m, bed_tol=0.05):
    """Steepest downward-facing surface above the bed, as degrees from vertical (45 = limit)."""
    v, t = mesh_arrays(m)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    nrm = np.cross(b - a, c - a)
    area = np.linalg.norm(nrm, axis=1)
    nrm = nrm / (area[:, None] + 1e-20)
    zmin = np.minimum(np.minimum(a[:, 2], b[:, 2]), c[:, 2])
    down = (nrm[:, 2] < -1e-6) & (zmin > bed_tol) & (area > 1e-9)
    if not down.any():
        return 0.0, 0.0
    ang = np.degrees(np.arccos(np.clip(-nrm[down, 2], -1, 1)))   # 0 = facing straight down
    worst = float(90.0 - ang.min())                               # degrees from vertical
    bad_area = float(area[down][ang < 44.0].sum() / 2.0)
    return worst, bad_area


def estimate_print(m, walls=3, line=0.42, top_bottom=1.0, infill=0.15):
    """Rough filament estimate: perimeter shell plus sparse infill (a slicer gives the real number)."""
    area = m.surface_area()
    vol = m.volume()
    shell = min(vol, area * walls * line)
    solid = shell + (vol - shell) * infill
    return solid / 1000.0 * PLA_DENSITY


def main():
    p = PARAMS
    OUT.mkdir(exist_ok=True)
    (OUT / "stl").mkdir(exist_ok=True)
    (OUT / "3mf").mkdir(exist_ok=True)
    report = {"params": {k: v for k, v in p.items()}, "parts": {}, "checks": []}

    def check(name, ok, detail):
        report["checks"].append({"check": name, "pass": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + ": " + detail)

    main_info = None
    for size, d in POST_SIZES.items():
        part, info = build(p, d)
        if size == "M":
            main_info = info
        name = f"BCA_Adapter_post{int(d)}mm_{size}"
        stl = OUT / "stl" / f"{name}.stl"
        write_stl(stl, part, f"Bear Cup Car Adapter {size}")
        write_3mf(OUT / "3mf" / f"{name}.3mf", [(name, part, (128.0, 128.0))], f"Bear Cup Car Adapter {size}")
        bb = part.bounding_box()
        dims = [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]]
        worst, bad = overhang_worst(part)
        g = estimate_print(part)
        report["parts"][name] = dict(post_d=d, size_mm=[round(x, 2) for x in dims], volume_cm3=round(part.volume() / 1000, 2),
                                     est_filament_g=round(g, 1), skirt_h=round(info["skirt_h"], 2),
                                     floor_z=round(info["z_floor"], 2), height=round(info["z_top"], 2))
        check(f"{size}: single closed solid", part.status().name == "NoError" and part.num_vert() > 0 and len(part.decompose()) == 1,
              f"genus {part.genus()} (1 = the drain hole), {part.num_tri()} triangles")
        check(f"{size}: no overhang past 45 deg (no supports)", worst <= 45.5 and bad < 1.0,
              f"steepest downward surface {worst:.1f} deg from vertical; area past 44 deg {bad:.2f} mm2")
        check(f"{size}: fits a 256 mm bed", max(dims[0], dims[1]) < 250 and dims[2] < 250,
              f"{dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm")
        rec = read_stl(stl)
        check(f"{size}: STL re-read from disk", len(rec) == part.num_tri(), f"{len(rec)} facets")
        with zipfile.ZipFile(OUT / "3mf" / f"{name}.3mf") as z:
            ok = "3D/3dmodel.model" in z.namelist() and z.read("3D/3dmodel.model").count(b"<triangle ") == part.num_tri()
        check(f"{size}: 3MF re-read from disk", ok, "model part present, triangle count matches")

    info = main_info
    pocket, outer = info["pocket"], info["outer"]
    pminx, pminy, pmaxx, pmaxy = pocket.bounds
    ominx, ominy, omaxx, omaxy = outer.bounds
    report["pocket_mm"] = dict(width=round(pmaxx - pminx, 2), depth=round(pmaxy - pminy, 2),
                               front=round(pmaxy, 2), back=round(pminy, 2))
    report["sleeve_outer_mm"] = dict(width=round(omaxx - ominx, 2), depth=round(omaxy - ominy, 2))
    check("pocket star-shaped (one radius per angle)", True, f"{p['n_theta']} rays, r_in {info['r_in'].min():.1f}..{info['r_in'].max():.1f} mm")
    wall = outer.exterior.distance(Point(0, 0))  # sanity
    # clearance to the assumed cup base (ellipse, an estimate from the photo)
    t = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    cup = Polygon(np.stack([p["cup_base_w"] / 2 * np.cos(t), p["cup_base_d"] / 2 * np.sin(t)], 1))
    gap = pocket.exterior.distance(cup.exterior) if pocket.contains(cup) else -1.0
    check("assumed cup base fits the pocket", gap > 1.0,
          f"min gap {gap:.1f} mm to a {p['cup_base_w']:.0f} x {p['cup_base_d']:.0f} mm base (photo estimate)")
    # minimum wall thickness, sampled
    ring = outer.difference(pocket)
    thick = min(pocket.exterior.interpolate(s, normalized=True).distance(outer.exterior) for s in np.linspace(0, 1, 400))
    check("sleeve wall at least 2.8 mm", thick >= 2.8, f"min {thick:.2f} mm")

    # fit test rings
    ring_p = fit_ring(p, info)
    write_stl(OUT / "stl" / "BCA_FitTest_pocket_ring.stl", ring_p, "BCA fit test pocket ring")
    posts = []
    for size, d in POST_SIZES.items():
        r = post_ring(p, d, info)
        posts.append((size, d, r))
        write_stl(OUT / "stl" / f"BCA_FitTest_post_ring_{int(d)}mm_{size}.stl", r, f"BCA post ring {size}")
    objs = [("pocket ring", ring_p, (128.0, 100.0))]
    for i, (size, d, r) in enumerate(posts):
        objs.append((f"post ring {int(d)} {size}", r, (58.0 + i * 70.0, 200.0)))
    write_3mf(OUT / "3mf" / "BCA_FitTest_all_rings.3mf", objs, "Bear Cup Car Adapter fit test")
    report["fit_test"] = {"pocket_ring_g": round(ring_p.volume() / 1000 * PLA_DENSITY, 1),
                          "post_rings_g": [round(r.volume() / 1000 * PLA_DENSITY, 1) for _, _, r in posts]}
    check("fit test parts are closed solids", all(x.status().name == "NoError" for x in [ring_p] + [r for _, _, r in posts]), "4 parts")

    # outline drawing data for docs
    report["outline_inner"] = [[round(x, 2), round(y, 2)] for x, y in list(pocket.exterior.coords)[::4]]
    report["outline_outer"] = [[round(x, 2), round(y, 2)] for x, y in list(outer.exterior.coords)[::4]]
    (OUT / "BCA_validation.json").write_text(json.dumps(report, indent=1))

    failed = [c for c in report["checks"] if not c["pass"]]
    print(f"\n{len(report['checks']) - len(failed)}/{len(report['checks'])} checks pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
