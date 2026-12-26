"""Print-ready 3MF plates. python -m sidestep.pack <release_dir> <out_dir>

Plain 3MF: geometry, names and placement, no slicer settings. Bambu Studio opens it as an ordinary model."""
import os
import sys
import zipfile

import numpy as np
import trimesh

BED = (325, 320)          # centre of the plate; Bambu Studio re-centres on other beds
PLATES = {"1-fit-test-print-first": (("fit_test", (0, 0), 0),),
          "2-sidestep": (("hood", (-50, 0), 0), ("bin", (52, 0), 0))}
CT = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')


def plate(path, items, src):
    res, bld = [], []
    for i, (n, (dx, dy), _) in enumerate(items, 1):
        t = trimesh.load(f"{src}/{n}.stl")
        t.merge_vertices(digits_vertex=4)
        assert t.is_watertight, n
        lo, hi = t.bounds
        v = t.vertices - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
        res.append(f'<object id="{i}" name="{n}" type="model"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        bld.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {BED[0] / 2 + dx} {BED[1] / 2 + dy} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">Sidestep</metadata><metadata name="Designer">Odd Layer</metadata><resources>{"".join(res)}</resources><build>{"".join(bld)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT); z.writestr("_rels/.rels", RELS); z.writestr("3D/3dmodel.model", model)


if __name__ == "__main__":
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    for n, items in PLATES.items():
        plate(f"{out}/{n}.3mf", items, src)
        print(n, os.path.getsize(f"{out}/{n}.3mf") // 1024, "KB")
