"""Layer-check printer test (2026-12-05): a quick print that shows WHERE a printer goes wrong.

    python3.13 tools/jigs/layer_check.py

  Cube: 20 mm, X and Y engraved on two sides, Z on top, a 6 mm hole straight through (round
        holes and the top skin over them), 0.4 mm 45 deg chamfer on the bottom edge (no
        elephant's-foot lip). About 15 min in PLA.
  Pad:  40 x 40 mm, 3 layers (0.6 mm) with 4 corner squares and a centre square 1 layer
        higher: layer 1, layer 2 and the first change of layer height are all on one flat
        piece you can hold up to the light. About 6 min.

Writes stl/kit/layer_check_cube.stl, stl/kit/layer_check_pad.stl, stl/kit/layer_check_PLA_LAYER_0.20mm.3mf
and docs/img/layer_check.png. Print: PLA, 0.20 mm layers, 2 walls, 15 % infill, no brim, no supports.
"""
import os
import sys

import cadquery as cq
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from det3mf import write_3mf  # noqa: E402

KIT = os.path.join(ROOT, "stl", "kit")
PLATE = os.path.join(KIT, "layer_check_PLA_LAYER_0.20mm.3mf")
S = 20.0          # cube size
HOLE = 6.0        # through hole
CH = 0.4          # bottom chamfer
TXT, DEPTH = 9.0, 0.6
PAD, PAD_T, STEP = 40.0, 0.6, 0.2


def _letter(t, size):
    """A letter cutter lying on XY, readable from +Z, DEPTH deep below z = 0 (and 0.1 above)."""
    return (cq.Workplane("XY").workplane(offset=-DEPTH)
            .text(t, size, DEPTH + 0.1, kind="bold", halign="center", valign="center").val())


def cube():
    c = cq.Workplane("XY").box(S, S, S, centered=(True, True, False))
    c = c.faces("<Z").edges().chamfer(CH)
    c = c.faces(">Z").edges().fillet(0.6)
    c = c.cut(cq.Workplane("XY").circle(HOLE / 2).extrude(S))
    c = c.cut(cq.Workplane("XY").workplane(offset=-0.01).circle(HOLE / 2 + CH).extrude(CH + 0.01)
              .faces(">Z").workplane().circle(HOLE / 2).extrude(0.01))
    # letters: Z on top (beside the hole), X on the front face (-Y), Y on the right face (+X)
    c = c.cut(_letter("Z", 6.0).translate((-5.0, 5.0, S)))
    front = _letter("X", TXT).rotate((0, 0, 0), (1, 0, 0), 90)                 # face normal -> -Y, text up -> +Z
    c = c.cut(front.translate((0, -S / 2, S / 2)))
    c = c.cut(_letter("Y", TXT).rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 90)
              .translate((S / 2, 0, S / 2)))
    return c.val()


def pad():
    p = cq.Workplane("XY").box(PAD, PAD, PAD_T, centered=(True, True, False))
    q = PAD / 2 - 5.0
    for x, y in ((-q, -q), (q, -q), (-q, q), (q, q), (0, 0)):
        p = p.union(cq.Workplane("XY").workplane(offset=PAD_T).center(x, y).rect(6.0, 6.0).extrude(STEP))
    return p.val()


def _mesh(shape, name):
    assert shape.isValid() and len(shape.Solids()) == 1, name
    path = os.path.join(KIT, name + ".stl")
    cq.exporters.export(cq.Workplane().add(shape), path, tolerance=0.01, angularTolerance=0.05)
    m = trimesh.load(path, force="mesh")
    assert m.is_watertight, name
    m.apply_translation(-m.bounds[0])
    return m


def picture(c, p):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import render
    out = os.path.join(ROOT, "docs", "img", "layer_check.png")
    render.render([(c, (0.93, 0.55, 0.20)), (p.translate(cq.Vector(36, -14, 0)), (0.93, 0.55, 0.20))],
                  out, view="iso", size=(1400, 900), edges=False)
    print("wrote", out)


def main():
    os.makedirs(KIT, exist_ok=True)
    cs, ps = cube(), pad()
    c = _mesh(cs, "layer_check_cube")
    p = _mesh(ps, "layer_check_pad")
    sc = trimesh.Scene()
    for name, m, x in (("layer_check_cube", c, 100), ("layer_check_pad", p, 130)):
        m = m.copy()
        m.apply_translation((x, 100, 0))
        sc.add_geometry(m, node_name=name)
        print(f"{name}: {m.extents[0]:.1f} x {m.extents[1]:.1f} x {m.extents[2]:.2f} mm")
    write_3mf(sc, PLATE)
    print("wrote", PLATE)
    picture(cs, ps)


if __name__ == "__main__":
    main()
