"""Printed crankpin kit for engine #1 (D113): gauge first, then the pins that fit.

    python3.13 tools/jigs/crankpin_kit.py

Writes into PRINT_THIS_FIRST/ (and the STLs into stl/kit/):
  NEXT_M2h_1_pin_gauge_PETG_LAYER_0.16mm.3mf            gauge T13: 5 numbered fingers (about 10 min)
  NEXT_M2h_2_crankpins_SIZE_<n>_PETG_LAYER_0.16mm.3mf   4 pins of ladder size n + a card of 12 rings

How it is used: print the gauge, try a rod's bearing on each finger (5 first, then 4, 3...): the
biggest finger the rod slides onto by hand, with no wobble, is the size. Print that pin file with
the SAME filament, printer and layer height. Then set fits.PRINT_PIN_D to that size so plate
files built later match (the sizes are fits.PRINT_PIN_LADDER).
"""
import os
import sys

import cadquery as cq
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "cad"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from det3mf import write_3mf  # noqa: E402
import config as C  # noqa: E402
import crank  # noqa: E402

KIT = os.path.join(ROOT, "stl", "kit")
OUT = os.path.join(ROOT, "PRINT_THIS_FIRST")
LAYER = "0.16mm"
PIN_GAP = 12.0          # between pins on the plate: room for a 3 mm brim each


def _mesh(shape, name):
    assert shape.isValid() and len(shape.Solids()) == 1, name
    path = os.path.join(KIT, name + ".stl")
    cq.exporters.export(cq.Workplane().add(shape), path, tolerance=0.01, angularTolerance=0.05)
    m = trimesh.load(path, force="mesh")
    assert m.is_watertight, name
    m.apply_translation(-m.bounds[0])
    return m


def _write(scene, name):
    path = os.path.join(OUT, name + ".3mf")
    write_3mf(scene, path)
    return path


def main():
    os.makedirs(KIT, exist_ok=True)
    gauge = _mesh(crank.proto_pin_gauge(), "T13_pin_gauge")
    card = _mesh(crank.proto_ring_card(), "P1C_proto_ring_card")
    sc = trimesh.Scene()
    g = gauge.copy()
    g.apply_translation((100, 100, 0))
    sc.add_geometry(g, node_name="T13_pin_gauge")
    print("wrote", _write(sc, f"NEXT_M2h_1_pin_gauge_PETG_LAYER_{LAYER}"))
    # second gauge one step up (fingers 6-10), for a printer that makes the pins small (2026-12-06)
    big = _mesh(crank.proto_pin_gauge(C.PRINT_PIN_LADDER_BIG, first=6), "T13b_pin_gauge_big")
    sc = trimesh.Scene()
    g = big.copy()
    g.apply_translation((100, 100, 0))
    sc.add_geometry(g, node_name="T13b_pin_gauge_big")
    print("wrote", _write(sc, f"NEXT_M2h_1b_pin_gauge_6_to_10_PETG_LAYER_{LAYER}"))
    for i, d in enumerate(tuple(C.PRINT_PIN_LADDER) + tuple(C.PRINT_PIN_LADDER_BIG)):
        pin = _mesh(crank.proto_crankpin(d), f"P1_proto_crankpin_size_{i + 1}")
        sc = trimesh.Scene()
        for k in range(C.N_THROWS):
            p = pin.copy()
            p.apply_translation((100, 100 + k * PIN_GAP, 0))
            sc.add_geometry(p, node_name=f"P1_size_{i + 1}_pin_{k + 1}")
        c = card.copy()
        c.apply_translation((100, 100 + C.N_THROWS * PIN_GAP + 6.0, 0))
        sc.add_geometry(c, node_name="P1C_ring_card")
        print(f"size {i + 1}: drawn {d:.2f} mm ->", _write(sc, f"NEXT_M2h_2_crankpins_SIZE_{i + 1}_PETG_LAYER_{LAYER}"))


if __name__ == "__main__":
    main()
