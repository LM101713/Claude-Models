# Odd Layer FL-05 THE FLIP

![THE FLIP open](renders/01_open.png)

A desk organiser that opens in one move. Pull the two halves apart: each rises, passes over the top and
settles beside the base, **level all the way**, so nothing spills. Closed, it is a plain 150 × 110 × 65 mm block.

- **All printed:** no screws, magnets, springs or bearings, and no supports
- **15 parts, 6 designs,** one colour per plate, about 318 g and 8 hours
- **Gravity is the latch.** Both ends rest on the desk, with a hump in between
- **11 compartments:** six small cells, two long ones, and a base with three compartments

> **Status: checked in CAD, not yet printed.** 21 of 21 geometry checks pass on the exported files. Fit, feel, friction and
> wear are unproven until the tests in [`PHYSICAL_TESTING.md`](PHYSICAL_TESTING.md) are done.

![Opening](renders/FL05_opening.gif)

*Rendered animation driven by the real joint positions, not a video of a printed part.*

## Start here

1. Print `models/3mf/FL05_fit_test_first.3mf` (about 25 minutes). It tells you which arm size your printer needs.
2. Print the three plates with [`PRINT_SETTINGS.md`](PRINT_SETTINGS.md). **Give the arms a 3 mm brim.**
3. Build it with [`ASSEMBLY.md`](ASSEMBLY.md). No tools.

## Documents

| Stage | |
|---|---|
| 1 | [Concept study](1_CONCEPT_STUDY.md): three mechanisms compared, one chosen |
| 2 | [Mechanical architecture](2_MECHANICAL_ARCHITECTURE.md): parts, pivots, limits, dimensions, forces |
| 3 | [Product design](3_PRODUCT_DESIGN.md): the exterior, and what fits inside |
| 4 | Blender implementation: below |
| 5 | [Engineering report](ENGINEERING_REPORT.md) and the generated [validation report](models/FL05_validation_report.md) |
| 6 | [Assembly](ASSEMBLY.md) · [Print settings](PRINT_SETTINGS.md) · [Physical test plan](PHYSICAL_TESTING.md) |

## Known limits

- Opened with one hand it will probably slide on the desk. Use both hands or steady the other half.
- A half can tilt up to about 3.5° in the air. It is level again when it lands.
- Full-length pens (over 138 mm) do not fit lying flat.

## Blender implementation

| | |
|---|---|
| `models/FL05_The_Flip.blend` | Everything set up: product, animation, exploded view, cutaways, print plates, cameras, lights |
| `the_flip.py` | Builds, exports, checks and renders |
| `fl/params.py` | Every dimension, with its reason |
| `fl/parts.py` | The parts |
| `fl/kinematics.py` | Joint positions, used by both the animation and the checks |
| `fl/validate.py`, `fl/statics.py` | The checks and the force calculations |
| `fl/scene.py` | Rig, materials, cameras, renders |

In the .blend, select **FL05_CONTROL** and drag `open_R`, `open_L`, `lid_R` and `lid_L` from 0 to 1. Every part moves from
its real pivot. To drag them, first mute or remove the object's animation, or it will set them back on the next frame.

```
pip install bpy manifold3d numpy matplotlib
python the_flip.py --validate      # parts, STL, 3MF, 21 checks (about 20 s)
python the_flip.py --blend         # the .blend
python the_flip.py --render        # product renders
python tools/slice_check.py        # weights and times, needs prusa-slicer
python tools/make_docs.py          # the drawings
```

## More views

| | |
|---|---|
| ![Closed](renders/02_closed.png) | ![One side open](renders/03_one_side.png) |
| ![Joint detail](renders/06_detail.png) | ![Exploded](renders/08_exploded.png) |
| ![From above](renders/05_top_view.png) | ![Print plates](renders/10_print_plates.png) |
