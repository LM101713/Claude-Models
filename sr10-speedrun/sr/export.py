"""Exports: print-oriented STLs, packed 3MF plates, and the assembled car (GLB + 3MF)."""

import math
import os

import numpy as np
import trimesh

from . import geo as G
from . import params as K
from .checks import print_shape

MODULE_RGB = {1: (64, 68, 76), 2: (78, 84, 96), 3: (52, 60, 66), 4: (40, 42, 47)}
TPU_RGB = (236, 112, 28)
HW_RGB = {
    "steel": (176, 178, 184), "alu": (60, 110, 200), "tyre": (22, 22, 24), "wheel": (205, 207, 212),
    "motor": (30, 85, 170), "battery": (40, 40, 44), "strap": (20, 20, 20), "esc": (24, 24, 26),
    "servo": (24, 24, 26), "shock": (200, 45, 40), "screw": (34, 34, 36), "air": (90, 200, 255),
    "brass": (190, 150, 70),
}
SPACING = 6.0           # mm between parts on a plate


def tmesh(m, rgb=None):
    v, t = G.mesh_arrays(m)
    mesh = trimesh.Trimesh(v, t, process=False)
    if rgb is not None:
        mesh.visual.face_colors = np.tile(np.array([*rgb, 255], np.uint8), (len(t), 1))
    return mesh


def mat_dir(material):
    return "TPU-95A" if "TPU" in material else "PAHT-CF"


def stl_name(p):
    """Path under models/stl: one folder per material."""
    return os.path.join(mat_dir(p.material), f"M{p.module}_{p.key}.stl")


def export_stls(car, outdir):
    out = []
    for p in car.parts.values():
        path = os.path.join(outdir, stl_name(p))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmesh(print_shape(p)).export(path)
        out.append(path)
    return out


# ------------------------------------------------------------------ optional aluminium motor plate (DXF + STEP)
def motor_plate_geometry():
    """2D definition of the 3 mm plate in its own drawing frame (u = car y, v = car z, mm), from the same
    constants that cut the printed mount. Returns outline segments and features as true lines / arcs / circles."""
    from . import m3_drivetrain as M
    y0, y1 = M.PLATE_Y
    z0, z1 = M.PLATE_Z
    fy0 = M.FLANGE_Y0
    fz1 = M.FLANGE_Z[1]
    r = 4.0
    cd0, cd1 = K.SLOT_CD
    f3 = K.FAST["M3"]["hole"]
    return dict(
        # outline, counter-clockwise: foot strip to the left, rounded top corners (the lower corners are square on the chassis)
        outline=[("line", (fy0, z0), (y1, z0)), ("line", (y1, z0), (y1, z1 - r)), ("arc", (y1 - r, z1 - r), r, 0, 90),
                 ("line", (y1 - r, z1), (y0 + r, z1)), ("arc", (y0 + r, z1 - r), r, 90, 180), ("line", (y0, z1 - r), (y0, fz1)),
                 ("line", (y0, fz1), (fy0, fz1)), ("line", (fy0, fz1), (fy0, z0))],
        slots=[((cd0, 0.0), (cd1, 0.0), K.MOTOR_BOSS_D + 1.0, "motor boss / shaft"),
               ((cd0, M.MOTOR_SCREW_DZ), (cd1, M.MOTOR_SCREW_DZ), f3, "M3 motor screw slot"),
               ((cd0, -M.MOTOR_SCREW_DZ), (cd1, -M.MOTOR_SCREW_DZ), f3, "M3 motor screw slot")],
        circles=[((0.0, 0.0), K.SHOULDER_MR105, "input shaft passage")]
        + [((y, z), f3, "M3 countersunk 90 deg, motor side") for y, z in M.ALU_SCREWS],
        thickness=K.ALU_PLATE_T)


def export_motor_plate(car, outdir):
    """DXF (R2010, mm, true arcs), STEP (solid) and a reference STL of the plate; STL of the printed carrier."""
    import ezdxf
    from . import m3_drivetrain as M
    os.makedirs(outdir, exist_ok=True)
    g = motor_plate_geometry()
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    for name, col in (("OUTLINE", 7), ("SLOTS", 1), ("HOLES", 3), ("NOTES", 5)):
        doc.layers.add(name, color=col)
    msp = doc.modelspace()
    for seg in g["outline"]:
        if seg[0] == "line":
            msp.add_line(seg[1], seg[2], dxfattribs={"layer": "OUTLINE"})
        else:
            msp.add_arc(seg[1], seg[2], seg[3], seg[4], dxfattribs={"layer": "OUTLINE"})
    for (a, b, w, _) in g["slots"]:
        rr = w / 2
        msp.add_line((a[0], a[1] + rr), (b[0], b[1] + rr), dxfattribs={"layer": "SLOTS"})
        msp.add_line((a[0], a[1] - rr), (b[0], b[1] - rr), dxfattribs={"layer": "SLOTS"})
        msp.add_arc(a, rr, 90, 270, dxfattribs={"layer": "SLOTS"})
        msp.add_arc(b, rr, 270, 90, dxfattribs={"layer": "SLOTS"})
    for (c, d, _) in g["circles"]:
        msp.add_circle(c, d / 2, dxfattribs={"layer": "HOLES"})
    notes = [f"SR10 MOTOR PLATE  6061-T6  T = {g['thickness']:.1f} mm  UNITS mm  1:1",
             "3x DIA 3.4: COUNTERSINK 90 DEG TO DIA 6.3 ON THE MOTOR SIDE",
             "SLOTS: 2x 3.4 WIDE (M3), 1x %.1f WIDE (BOSS)  DEBURR ALL EDGES" % (K.MOTOR_BOSS_D + 1.0)]
    for i, t in enumerate(notes):
        msp.add_text(t, height=2.5, dxfattribs={"layer": "NOTES"}).set_placement((M.FLANGE_Y0, M.PLATE_Z[0] - 6.0 - 4.0 * i))
    dxf = os.path.join(outdir, "SR10_motor_plate_3mm.dxf")
    doc.saveas(dxf)
    # STEP: the same profile as a solid, built with OpenCascade (build123d)
    import build123d as bd
    y0, y1 = M.PLATE_Y
    z0, z1 = M.PLATE_Z
    with bd.BuildPart() as part:
        with bd.BuildSketch():
            with bd.Locations(((y0 + y1) / 2, (z0 + z1) / 2)):
                bd.RectangleRounded(y1 - y0, z1 - z0, 4.0)
            with bd.Locations(((y0 + y1) / 2, (z0 + z0 + 6.0) / 2)):
                bd.Rectangle(y1 - y0, 6.0)                         # square lower corners
            with bd.Locations(((M.FLANGE_Y0 + y1) / 2, (M.FLANGE_Z[0] + M.FLANGE_Z[1]) / 2)):
                bd.Rectangle(y1 - M.FLANGE_Y0, M.FLANGE_Z[1] - M.FLANGE_Z[0])
            for (a, b, w, _) in g["slots"]:
                with bd.Locations(((a[0] + b[0]) / 2, a[1])):
                    bd.SlotOverall(b[0] - a[0] + w, w, mode=bd.Mode.SUBTRACT)
            for (c, d, _) in g["circles"]:
                with bd.Locations(c):
                    bd.Circle(d / 2, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=g["thickness"])
    step = os.path.join(outdir, "SR10_motor_plate_3mm.step")
    bd.export_step(part.part, step)
    var = car.data["alu_variant"]
    stl_plate = os.path.join(outdir, "SR10_motor_plate_3mm_reference.stl")
    Mr_inv = np.linalg.inv(var["Mr"])
    flat = G.xf(G.xf(var["plate"], Mr_inv), G.Ry(90))
    b = flat.bounding_box()
    tmesh(flat.translate([-b[0], -b[1], -b[2]])).export(stl_plate)
    stl_mount = os.path.join(outdir, "M3_MOTOR_MOUNT_AL.stl")
    tmesh(print_shape(var["mount"])).export(stl_mount)
    return dict(dxf=dxf, step=step, stl_plate=stl_plate, stl_mount=stl_mount, step_volume=float(part.part.volume),
                model_volume=float(var["plate"].volume()))


# ------------------------------------------------------------------ plates
def _flat_footprint(s):
    """Rotate a print-oriented solid about Z so its minimum-area rectangle is axis aligned."""
    from shapely.geometry import MultiPoint
    v, _ = G.mesh_arrays(s)
    rect = MultiPoint(v[:, :2]).convex_hull.minimum_rotated_rectangle
    xs, ys = rect.exterior.coords.xy
    a = math.degrees(math.atan2(ys[1] - ys[0], xs[1] - xs[0]))
    r = G.xf(s, G.Rz(-a))
    b = r.bounding_box()
    if b[4] - b[1] > b[3] - b[0]:
        r = G.xf(r, G.Rz(90))
    b = r.bounding_box()
    return r.translate([-b[0], -b[1], -b[2]])


def pack_plates(car, materials=None):
    """Shelf-pack every printed copy onto 256 x 256 plates, one material per plate."""
    lim = K.BED[0] - 2 * K.BED_MARGIN
    jobs = []
    for p in car.parts.values():
        if materials and p.material not in materials:
            continue
        s = _flat_footprint(print_shape(p))
        b = s.bounding_box()
        for i in range(p.qty):
            jobs.append((p, i, s, b[3] - b[0], b[4] - b[1]))
    plates = []
    for mat in sorted({j[0].material for j in jobs}):
        todo = sorted([j for j in jobs if j[0].material == mat], key=lambda j: (-j[4], -j[3]))
        bins = []                                   # first-fit decreasing shelf packing
        for j in todo:
            p, i, s, w, h = j
            done = False
            for b in bins:
                for sh in b["shelves"]:
                    if h <= sh["h"] + 1e-6 and sh["x"] + w <= lim + 1e-6:
                        b["placed"].append((p, i, s.translate([sh["x"] + K.BED_MARGIN, sh["y"] + K.BED_MARGIN, 0])))
                        sh["x"] += w + SPACING
                        done = True
                        break
                if not done and b["top"] + h <= lim + 1e-6:
                    sh = dict(y=b["top"], h=h, x=w + SPACING)
                    b["shelves"].append(sh)
                    b["placed"].append((p, i, s.translate([K.BED_MARGIN, sh["y"] + K.BED_MARGIN, 0])))
                    b["top"] += h + SPACING
                    done = True
                if done:
                    break
            if not done:
                if w > lim + 1e-6 or h > lim + 1e-6:
                    raise RuntimeError(f"{p.key} does not fit the bed")
                bins.append(dict(shelves=[dict(y=0.0, h=h, x=w + SPACING)], top=h + SPACING,
                                 placed=[(p, i, s.translate([K.BED_MARGIN, K.BED_MARGIN, 0]))]))
        plates += [(mat, b["placed"]) for b in bins]
    return plates


def export_plates(car, outdir):
    os.makedirs(outdir, exist_ok=True)
    out = []
    for n, (mat, placed) in enumerate(pack_plates(car), 1):
        tag = "PAHT-CF" if "PA" in mat else "TPU95A"
        sc = trimesh.Scene()
        names = []
        for p, i, s in placed:
            nm = f"{p.key}_{i + 1}" if p.qty > 1 else p.key
            sc.add_geometry(tmesh(s, TPU_RGB if "TPU" in mat else MODULE_RGB[p.module]), node_name=nm, geom_name=nm)
            names.append(nm)
        path = os.path.join(outdir, f"plate{n:02d}_{tag}.3mf")
        sc.export(path)
        out.append((path, mat, names))
    return out


# ------------------------------------------------------------------ assembly
def item_rgb(it, car):
    if it.kind == "part":
        p = car.parts[it.key]
        return TPU_RGB if "TPU" in p.material else MODULE_RGB[p.module]
    return HW_RGB.get(it.color, (150, 150, 150))


def export_assembly(items, car, path, include_air=False):
    sc = trimesh.Scene()
    seen = {}
    for it in items:
        if it.color == "air" and not include_air:
            continue
        nm = it.name.replace(" ", "_").replace("/", "-")
        seen[nm] = seen.get(nm, 0) + 1
        if seen[nm] > 1:
            nm = f"{nm}_{seen[nm]}"
        sc.add_geometry(tmesh(it.shape, item_rgb(it, car)), node_name=nm, geom_name=nm)
    sc.export(path)
    return path
