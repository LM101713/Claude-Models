"""Tessellation, STL / 3MF / STEP writers and re-reading of what was written."""
import os
import struct
import zipfile

import numpy as np
import trimesh

from build123d import Color, Compound, Location, export_step, import_step

TOL, ANG = 0.02, 0.15                   # chordal (mm) and angular (rad) tessellation tolerance


def tessellate(shape, tol=TOL, ang=ANG):
    """B-rep -> clean trimesh. OCC leaves a few zero-area slivers at poles (nose tip, cone
    apexes); they are removed, then the mesh must be one closed body."""
    verts, tris = shape.tessellate(tol, ang)
    v = np.array([(p.X, p.Y, p.Z) for p in verts], dtype=np.float64)
    tm = trimesh.Trimesh(v, np.asarray(tris, dtype=np.int64), process=True)
    tm.merge_vertices()
    tm.update_faces(tm.nondegenerate_faces(height=1e-9))
    tm.update_faces(tm.unique_faces())
    tm.remove_unreferenced_vertices()
    if tm.volume < 0:
        tm.invert()
    return tm


def write_stl(path, tm, name):
    tm = tm if isinstance(tm, trimesh.Trimesh) else tm
    v, f = np.asarray(tm.vertices), np.asarray(tm.faces)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20
    rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
    rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
    with open(path, "wb") as fh:
        fh.write(name.encode()[:80].ljust(80, b" "))
        fh.write(struct.pack("<I", len(f)))
        fh.write(rec.tobytes())


def write_3mf(path, objects, title, plate_center=(128.0, 128.0)):
    """objects: list of (name, trimesh in print orientation, hex colour, (dx, dy) on the plate)."""
    mats = "".join(f'<base name="{n}" displaycolor="#{c}FF"/>' for n, _, c, _ in objects)
    res = [f'<basematerials id="1">{mats}</basematerials>']
    items = []
    for i, (name, tm, _col, (dx, dy)) in enumerate(objects):
        oid = i + 2
        v = np.asarray(tm.vertices)
        vs = "".join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>' for x, y, z in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in np.asarray(tm.faces))
        res.append(f'<object id="{oid}" name="{name}" type="model" pid="1" pindex="{i}"><mesh>'
                   f"<vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>")
        items.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 '
                     f'{plate_center[0] + dx:.3f} {plate_center[1] + dy:.3f} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{title}</metadata><metadata name="Designer">Odd Layer</metadata>'
             f"<resources>{''.join(res)}</resources><build>{''.join(items)}</build></model>")
    ct = ('<?xml version="1.0" encoding="UTF-8"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          "</Types>")
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def write_step(path, parts):
    """parts: list of (shape, label, hex colour). One part -> a single solid file;
    several -> an assembly with named, coloured children."""
    shapes = []
    for shp, label, col in parts:
        s = shp.moved(Location((0, 0, 0)))
        s.label = label
        s.color = Color(int(col[0:2], 16) / 255, int(col[2:4], 16) / 255, int(col[4:6], 16) / 255)
        shapes.append(s)
    if len(shapes) == 1:
        export_step(shapes[0], path)
    else:
        export_step(Compound(children=shapes, label=os.path.splitext(os.path.basename(path))[0]), path)


# ----------------------------------------------------------------- re-reading
def reread_stl(path):
    tm = trimesh.load(path, force="mesh")
    tm.merge_vertices()
    return tm


def reread_3mf(path):
    """Parse our own 3MF back (zip + XML) and return per-object (name, trimesh)."""
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    out = []
    for ob in root.find("m:resources", ns).findall("m:object", ns):
        mesh = ob.find("m:mesh", ns)
        v = np.array([[float(e.get(k)) for k in "xyz"] for e in mesh.find("m:vertices", ns)])
        f = np.array([[int(e.get(k)) for k in ("v1", "v2", "v3")] for e in mesh.find("m:triangles", ns)])
        out.append((ob.get("name"), trimesh.Trimesh(v, f, process=True)))
    items = len(root.find("m:build", ns).findall("m:item", ns))
    return out, items


def reread_step(path):
    shp = import_step(path)
    solids = shp.solids()
    return solids, sum(s.volume for s in solids)
