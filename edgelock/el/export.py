"""STL and 3MF writers (numpy + zipfile only)."""

import struct
import zipfile

import numpy as np


def mesh_arrays(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
    t = np.asarray(mesh.tri_verts).astype(np.int64)
    return v, t


def write_stl(path, m, name="EL-01 EdgeLock"):
    v, t = mesh_arrays(m)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
        rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
        f.write(rec.tobytes())


def write_3mf(path, objects, title="EL-01 EdgeLock", plate_center=(128.0, 128.0)):
    """objects: list of (name, manifold placed on the bed around the origin, '#RRGGBB')."""
    mats = "".join(f'<base name="{n}" displaycolor="{c}FF"/>' for n, _, c in objects)
    res, items = [f'<basematerials id="1">{mats}</basematerials>'], []
    for i, (name, m, _c) in enumerate(objects):
        v, t = mesh_arrays(m)
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t)
        oid = i + 2
        res.append(f'<object id="{oid}" name="{name}" type="model" pid="1" pindex="{i}"><mesh><vertices>{vs}</vertices>'
                   f"<triangles>{ts}</triangles></mesh></object>")
        items.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {plate_center[0]} {plate_center[1]} 0"/>')
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        f'<metadata name="Title">{title}</metadata><metadata name="Designer">Odd Layer</metadata>'
        '<metadata name="Description">Desk-edge cable dock. Two parts, no supports, no hardware.</metadata>'
        f"<resources>{''.join(res)}</resources><build>{''.join(items)}</build></model>"
    )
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


def reread(path):
    """Load an exported file back from disk and report what is in it."""
    import trimesh
    sc = trimesh.load(path, force="scene")
    out = []
    for name, g in sc.geometry.items():
        out.append(dict(name=name, tris=len(g.faces), watertight=bool(g.is_watertight),
                        volume=float(abs(g.volume)), bounds=g.bounds.tolist()))
    return out
