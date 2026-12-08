"""Terraced print mesh from the layer map: a black base slab plus one slab per layer level,
traced from the cleaned layer map and unioned with manifold3d into one watertight solid."""
import struct
import zipfile
import numpy as np
import cv2
import manifold3d as mf
from layers import FIRST, LAYER, BASE_TOP, K_MAX


def level_polygons(k, level, px_mm, up=2, eps_px=0.35):
    """Outlines of the region k >= level, in mm, y up. Traced on a 2x upsampled, lightly
    smoothed mask so edges follow the artwork instead of the pixel staircase."""
    m = (k >= level).astype(np.float32)
    m = cv2.resize(m, None, fx=up, fy=up, interpolation=cv2.INTER_LINEAR)
    m = (cv2.GaussianBlur(m, (0, 0), 0.6 * up) > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    h = k.shape[0]
    polys = []
    for c in cs:
        if len(c) < 3:
            continue
        c = cv2.approxPolyDP(c, eps_px * up, True)
        if len(c) < 3:
            continue
        p = c[:, 0, :].astype(np.float64)
        p = (p + 0.5) / up
        xy = np.stack([p[:, 0] * px_mm, (h - p[:, 1]) * px_mm], 1)
        polys.append(xy)
    return polys


MIN_PIECE_MM2 = 0.2
# Each level is kept this far inside the one below, so walls of neighbouring levels never
# coincide (coincident walls turn into non-manifold edges once vertices are rounded in STL/3MF).
NEST_INSET_MM = 0.005
PINCH_MM = 0.01


def build_mesh(k, px_mm, log=print):
    """Each level is a column from z=0 up to its top, clipped to the level below it, so every
    piece is supported (no overhangs, no floating specks) and the union overlaps robustly."""
    h, w = k.shape
    W, H = w * px_mm, h * px_mm
    pieces = [mf.Manifold.cube([W, H, BASE_TOP])]
    below = mf.CrossSection.square([W, H])
    for lv in range(1, K_MAX + 1):
        polys = level_polygons(k, lv, px_mm)
        if not polys:
            break
        cs = mf.CrossSection(polys, mf.FillRule.EvenOdd) ^ below.offset(-NEST_INSET_MM,
                                                                         mf.JoinType.Miter)
        # close pinch points (an outline touching itself at one corner)
        cs = cs.offset(PINCH_MM, mf.JoinType.Miter).offset(-PINCH_MM, mf.JoinType.Miter)
        keep = [p for p in cs.decompose() if p.area() >= MIN_PIECE_MM2]
        if not keep:
            break
        cs = mf.CrossSection.batch_boolean(keep, mf.OpType.Add)
        below = cs
        top = BASE_TOP + lv * LAYER
        pieces.append(cs.extrude(top))
        log(f"  level {lv:2d}: {len(keep):5d} pieces, area {cs.area():9.1f} mm2, top {top:.2f} mm")
    return mf.Manifold.batch_boolean(pieces, mf.OpType.Add)


def separate_pinches(v, t, step=0.002):
    """manifold3d keeps two sheets that touch at a single point (two outlines meeting at one
    corner) as separate vertices at the same position. STL/3MF readers merge equal positions,
    which turns those points into non-manifold edges. Nudge each extra copy 0.002 mm towards
    the centre of its own triangles so every vertex position is unique."""
    from scipy.spatial import cKDTree
    v = v.copy()
    pairs = cKDTree(v).query_pairs(3e-4, output_type="ndarray")   # equal once written out
    for i in np.unique(pairs.max(1)):                               # lower index stays put
        faces = np.nonzero((t == i).any(1))[0]
        c = v[t[faces]].reshape(-1, 3).mean(0)
        d = c - v[i]
        d[2] = 0.0                 # keep layer heights exact
        n = np.linalg.norm(d)
        if n > 0:
            v[i] += d / n * step
    return v


def arrays(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    t = np.asarray(mesh.tri_verts).astype(np.int64)
    return separate_pinches(v, t), t


def write_stl(path, m, name="Odd Layer OL-001"):
    v, t = arrays(m)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3),
                                  ("c", "<f4", 3), ("x", "<u2")])
    rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())


def write_3mf(path, m, name, title, center=(128.0, 128.0)):
    """Plain 3MF core file (geometry only, centred on a 256 mm bed)."""
    v, t = arrays(m)
    off = np.array([center[0] - v[:, 0].max() / 2, center[1] - v[:, 1].max() / 2, 0])
    vs = "\n".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in v + off)
    ts = "\n".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t)
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'<metadata name="Title">{title}</metadata><metadata name="Designer">Odd Layer</metadata>\n'
        f'<resources><object id="1" name="{name}" type="model"><mesh><vertices>\n{vs}\n</vertices>'
        f"<triangles>\n{ts}\n</triangles></mesh></object></resources>\n"
        '<build><item objectid="1"/></build></model>\n')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def write_bambu_project(path, m, name, title, swaps, object_settings, center=(128.0, 128.0)):
    """3MF laid out like a Bambu Studio project, so the filament swaps open with the model.

    swaps: [(print_z_mm, filament_number, "#RRGGBB"), ...] -> Metadata/custom_gcode_per_layer.xml
           (type 2 = tool/filament change at the layer printed at print_z).
    object_settings: per-object overrides, e.g. {"layer_height": "0.08"}.
    Global settings (printer, filament presets, first-layer height) are NOT included: the
    project opens with whatever printer and filaments are selected in Bambu Studio.
    Written from the published project layout; not opened in Bambu Studio by this build."""
    v, t = arrays(m)
    lo, hi = v.min(0), v.max(0)
    v = v - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0])
    tr = f"1 0 0 0 1 0 0 0 1 {center[0]:.4f} {center[1]:.4f} 0"
    vs = "\n".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in v)
    ts = "\n".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t)
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">\n'
        '<metadata name="Application">BambuStudio-02.00.00.00</metadata>\n'
        '<metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f'<metadata name="Title">{title}</metadata>\n<metadata name="Designer">Odd Layer</metadata>\n'
        f'<resources><object id="1" name="{name}" type="model"><mesh><vertices>\n{vs}\n</vertices>'
        f'<triangles>\n{ts}\n</triangles></mesh></object></resources>\n'
        f'<build><item objectid="1" transform="{tr}" printable="1"/></build></model>\n')
    obj_meta = "".join(f'    <metadata key="{k}" value="{val}"/>\n' for k, val in object_settings.items())
    settings = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        '  <object id="1">\n'
        f'    <metadata key="name" value="{name}"/>\n'
        '    <metadata key="extruder" value="1"/>\n'
        f'{obj_meta}'
        '    <part id="1" subtype="normal_part">\n'
        f'      <metadata key="name" value="{name}"/>\n'
        '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
        '      <metadata key="extruder" value="1"/>\n'
        '    </part>\n  </object>\n'
        '  <plate>\n    <metadata key="plater_id" value="1"/>\n'
        '    <metadata key="plater_name" value=""/>\n    <metadata key="locked" value="false"/>\n'
        '    <model_instance>\n      <metadata key="object_id" value="1"/>\n'
        '      <metadata key="instance_id" value="0"/>\n'
        '      <metadata key="identify_id" value="101"/>\n    </model_instance>\n  </plate>\n'
        '  <assemble>\n'
        f'   <assemble_item object_id="1" instance_id="0" transform="{tr}" offset="0 0 0"/>\n'
        '  </assemble>\n</config>\n')
    layers = "".join(
        f'<layer top_z="{z:.2f}" type="2" extruder="{e}" color="{c}" extra="" gcode="tool_change"/>\n'
        for z, e, c in swaps)
    gcodes = ('<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n'
              '<plate_info id="1"/>\n' + layers + '<mode value="MultiAsSingle"/>\n</plate>\n'
              '</custom_gcodes_per_layer>\n')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="png" ContentType="image/png"/>'
          '<Default Extension="gcode" ContentType="text/x.gcode"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel-1" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", settings)
        z.writestr("Metadata/custom_gcode_per_layer.xml", gcodes)
