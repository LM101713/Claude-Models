"""Write one 3MF per plate. Every colour is its own body with a material colour; two-colour parts are one object
with two parts. No printer profile is embedded: pick your own printer and filament in Bambu Studio."""
import zipfile
from common import *
KEYS = ["GREEN", "GOLD", "CREAM", "BLACK"]


def write(path, title, PL, bed):
    groups = {}
    for n in PL: groups.setdefault(n if n[:2] in ("13", "14") else n[:2], []).append(n)
    mats = "".join(f'<base name="{k.title()}" displaycolor="#{"%02X%02X%02X" % COL[k]}FF"/>' for k in KEYS)
    res, items, oid = [f'<basematerials id="1">{mats}</basematerials>'], [], 2
    for g, ns in groups.items():
        ids = []
        for n in ns:
            m = load(n)
            vs = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
            ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
            res.append(f'<object id="{oid}" name="{n}" type="model" pid="1" pindex="{KEYS.index(colour(n))}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
            ids.append(oid); oid += 1
        if len(ids) > 1:
            comp = "".join(f'<component objectid="{i}"/>' for i in ids)
            res.append(f'<object id="{oid}" name="{"_".join(ns[0].split("_")[:-1])}" type="model"><components>{comp}</components></object>'); ids = [oid]; oid += 1
        x, y, a = PL[ns[0]]; c, s = round(np.cos(np.radians(a)), 9), round(np.sin(np.radians(a)), 9)
        items.append(f'<item objectid="{ids[0]}" transform="{c} {s} 0 {-s} {c} 0 0 0 1 {x} {y} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{title}</metadata><metadata name="Designer">Odd Layer</metadata><resources>{"".join(res)}</resources><build>{"".join(items)}</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rel = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" '
           'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct); z.writestr("_rels/.rels", rel); z.writestr("3D/3dmodel.model", model)


if __name__ == "__main__":
    d = os.path.join(HERE, "models/3mf"); os.makedirs(d, exist_ok=True)
    for k, (PL, bed) in PLATES.items():
        p = os.path.join(d, f"PC01_{k}.3mf"); write(p, "PC-01 " + k, PL, bed)
        s = trimesh.load(p)     # read it back from disk
        b = s.bounds; want = sum(load(n).volume for n in PL)
        got = sum(g.volume for g in s.dump())
        ok = b[0].min() > -0.01 and b[1][0] < bed[0] and b[1][1] < bed[1] and abs(got - want) < 1
        print(k, "objects", len(s.geometry), "bounds", b.round(1).tolist(), "volume match and on bed:", bool(ok))
