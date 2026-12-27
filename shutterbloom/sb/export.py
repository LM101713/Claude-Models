"""STL and 3MF writers (no third-party dependencies) and an STL reader for re-checking."""

import struct
import zipfile

import numpy as np

from .params import COL


def arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3].astype(np.float64), np.asarray(mesh.tri_verts).astype(np.int64)


REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")])


def write_stl(path, m, name="SB-05 SHUTTERBLOOM"):
    v, t = arrays(m)
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20
    rec = np.zeros(len(t), REC)
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b" ") + struct.pack("<I", len(t)) + rec.tobytes())


def read_stl(path):
    """Triangles (n, 3, 3) straight from disk."""
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    assert len(b) == 84 + 50 * n, "truncated STL"
    return np.frombuffer(b, REC, n, 84)["v"].astype(np.float64)


def write_3mf(path, title, objects, bed=(128.0, 128.0)):
    """objects: [(name, (x, y), [(colour name, manifold), ...])]. Each colour band is a part of
    its object, so it can be given its own filament in the slicer."""
    names = list(COL)
    res = ['<m:colorgroup id="100">' + "".join(f'<m:color color="#{COL[c]}FF"/>' for c in names) + "</m:colorgroup>"]
    items, i = [], 1
    for name, (x, y), bands in objects:
        comps = []
        for col, m in bands:
            v, t = arrays(m)
            vs = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
            ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t)
            res.append(f'<object id="{i}" name="{name} - {col}" type="model" pid="100" pindex="{names.index(col)}">'
                       f"<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>")
            comps.append(f'<component objectid="{i}"/>')
            i += 1
        res.append(f'<object id="{i}" name="{name}" type="model"><components>{"".join(comps)}</components></object>')
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {bed[0] + x:g} {bed[1] + y:g} 0"/>')
        i += 1
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
             'xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">'
             f'<metadata name="Title">{title}</metadata><metadata name="Designer">Odd Layer</metadata>'
             f"<resources>{''.join(res)}</resources><build>{''.join(items)}</build></model>")
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/'
          'content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
          'relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.'
          '3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/'
            '2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.'
            'com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
