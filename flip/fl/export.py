"""STL and 3MF writers for Blender objects (no add-ons needed)."""

import struct
import zipfile

import numpy as np


def arrays(ob, mat=None):
    me = ob.data
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3).astype(np.float64)
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    if mat is not None:
        M = np.array(mat)
        v = v @ M[:3, :3].T + M[:3, 3]
    return v, t.reshape(-1, 3)


def write_stl(path, v, t, name="FL-05 THE FLIP"):
    v = np.round(v, 5)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
    rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())


def _entry(name):
    """Fixed timestamp, so the same geometry always gives the same file."""
    i = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
    i.compress_type = zipfile.ZIP_DEFLATED
    return i


def write_3mf(path, objects, title="FL-05 THE FLIP", centre=(128.0, 128.0)):
    """objects: [(name, vertices, triangles)] already placed on the bed around the origin."""
    res, items = [], []
    for i, (name, v, t) in enumerate(objects, start=1):
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t)
        res.append(f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{vs}</vertices>'
                   f"<triangles>{ts}</triangles></mesh></object>")
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {centre[0]} {centre[1]} 0"/>')
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        f'<metadata name="Title">{title}</metadata><metadata name="Designer">Odd Layer</metadata>'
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
        z.writestr(_entry("[Content_Types].xml"), ct)
        z.writestr(_entry("_rels/.rels"), rels)
        z.writestr(_entry("3D/3dmodel.model"), model)
