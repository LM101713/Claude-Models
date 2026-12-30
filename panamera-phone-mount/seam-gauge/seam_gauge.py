"""Seam gauge for the Panamera 970.1 phone mount project.

A measuring tool, NOT a mount part: eight blades of known thickness, used to find
the opening and depth of a trim seam by hand. Contains no vehicle dimensions.

    pip install build123d trimesh lxml networkx
    python seam_gauge.py        # writes STEP and 3MF next to this file
"""
from pathlib import Path
import trimesh
from build123d import *

HERE = Path(__file__).parent

# --- parameters (mm) ---------------------------------------------------------
LAYER = 0.2                 # every thickness must be a whole number of layers
BLADES = [0.6, 0.8, 1.0, 1.2, 1.6, 2.0, 2.4, 3.0]
BLADE_L, BLADE_W = 40.0, 10.0       # full-round tip, so no corner meets the leather
HANDLE_L, HANDLE_W = 28.0, 15.0
HANDLE_MIN, HANDLE_STEP = 2.6, 0.8  # handle thickness = max(MIN, blade + STEP)
RAMP = 2.0                  # blade-to-handle ramp, avoids a sharp stress step
TICK_PITCH, TICK_D, TICK_W = 5.0, 0.2, 0.6
TICK_MIN_BLADE = 1.2        # thinner blades stay unmarked: a groove would weaken them
LABEL_D, HOLE_D = 0.6, 4.0
GAP = 5.0                   # plate spacing


def blade(t):
    assert abs(t / LAYER - round(t / LAYER)) < 1e-6
    h = round(round(max(HANDLE_MIN, t + HANDLE_STEP) / LAYER) * LAYER, 3)
    # side profile (X = length from the tip, Z = thickness), flat on the bed
    total = BLADE_L + HANDLE_L
    prof = Plane.XZ * Polyline((0, 0), (total, 0), (total, h), (BLADE_L + RAMP, h),
                               (BLADE_L, t), (0, t), close=True)
    body = extrude(make_face(prof), HANDLE_W / 2, both=True)
    # plan outline
    plan = Pos(BLADE_W / 2, 0) * Circle(BLADE_W / 2)
    plan += Pos((BLADE_W / 2 + BLADE_L + 3) / 2, 0) * Rectangle(BLADE_L + 3 - BLADE_W / 2, BLADE_W)
    plan += Pos(BLADE_L + HANDLE_L / 2, 0) * RectangleRounded(HANDLE_L, HANDLE_W, 2.5)
    body &= extrude(plan, h)
    if t >= TICK_MIN_BLADE:
        x = TICK_PITCH
        while x < BLADE_L:
            body -= Pos(x, 0, t) * Box(TICK_W, BLADE_W + 1, 2 * TICK_D)
            x += TICK_PITCH
    body -= Pos(BLADE_L + HANDLE_L - 4.5, 0, 0) * Cylinder(HOLE_D / 2, 20)
    txt = Pos(BLADE_L + 12.5, 0, h - LABEL_D) * Text(f"{t:.1f}", 9, font_style=FontStyle.BOLD)
    body -= extrude(txt, LABEL_D + 1)
    return body, h


def main():
    parts, rows = [], []
    pitch = HANDLE_W + GAP
    for i, t in enumerate(BLADES):
        b, h = blade(t)
        assert len(b.solids()) == 1 and b.is_valid, t
        # thickness re-measured on the solid, mid-way between ticks
        probe = b & (Pos(BLADE_L / 2 + TICK_PITCH / 2, 0, 0) * Box(1, 1, 20))
        z = probe.bounding_box().size.Z
        assert abs(z - t) < 1e-4, (t, z)
        rows.append((t, z, h, b.volume))
        parts.append(Pos(0, (i - (len(BLADES) - 1) / 2) * pitch, 0) * b)
        parts[-1].label = f"seam gauge {t:.1f}"
    plate = Compound(children=parts)
    export_step(plate, HERE / "seam_gauge_set.step")
    scene = trimesh.Scene()
    for p, t in zip(parts, BLADES):
        tmp = HERE / "_t.stl"
        export_stl(p, tmp, tolerance=0.02, angular_tolerance=0.1)
        m = trimesh.load(tmp)
        tmp.unlink()
        assert m.is_watertight and m.body_count == 1, t
        scene.add_geometry(m, geom_name=f"seam_gauge_{t:.1f}mm")
    scene.export(HERE / "seam_gauge_set.3mf")
    back = trimesh.load(HERE / "seam_gauge_set.3mf")
    assert len(back.geometry) == len(BLADES)
    vol = sum(r[3] for r in rows)
    print("nominal  measured  handle  volume")
    for r in rows:
        print("%5.1f    %6.3f    %4.1f   %7.0f" % r)
    print("plate", [round(float(v), 1) for v in back.extents], "mm; solid volume %.1f cm3" % (vol / 1000),
          "= %.0f g at 1.05 g/cm3" % (vol / 1000 * 1.05))


if __name__ == "__main__":
    main()
