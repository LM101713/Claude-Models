# ODD LAYER SH-05 · SKYHOOK

![SKYHOOK with over-ear headphones](renders/01_hero.png)

**A rocket-shaped headphone stand for the desk.** The rocket stands upright on a heavy
graphite launch pad. The hook comes off the body as one of its three landing-leg fins: the leg
sweeps up and out into a wide, crowned saddle that the headband hangs on. The orange nose cone
and the pad screw on, so there is no glue, no hardware and nothing to support.

> **Status: designed and checked in CAD only. Nothing has been printed or physically tested.**
> All 45 automated checks pass. They cover:
> - every exported file re-read from disk
> - overhangs, wall thickness and build volume
> - both threads screwed in and out along the helix
> - S / M / L headphones checked for clearance against the stand
> - stability and strength
>
> Strength and stability figures are hand-calculation predictions. The thread clearances are
> **UNVERIFIED**: print the small thread coupon (one plug, three rings) first. What a prototype must show:
> [`PHYSICAL_TESTING.md`](PHYSICAL_TESTING.md).

| | |
|---|---|
| Size | 348 mm tall · pad Ø150 · 177 × 150 mm footprint |
| Hook | Saddle 32 mm wide, crown R60, top 240 mm above the desk; lip 15–19 mm above the headband |
| Headphones | Over-ear, checked with generic S / M / L envelopes (30–50 mm headbands, 178–225 mm tall) |
| Parts | Pad · core · nose: three parts, screwed together, plus an optional thread coupon |
| Hardware | none |
| Supports | none (every part prints upright, as exported) |
| Plastic | ≈ 450 g PLA at the suggested settings (pad 178 g, core 227 g, nose 45 g) |
| Printer | 256 mm class or larger (core is 246 mm tall). Checked against the Bambu Lab H2C; the A1 mini is too small for the core |

![The hook and the spine fin](renders/03_hook_detail.png)

## The design in short

- **The hook is a fin.** One of the three landing-leg fins grows up the body and bends out into
  the arm (the "spine"). Its leading edge leans in to a waist just off the body, then runs out at
  47° and blends into the underside of the arm. Every layer of the arm is printed on the one below,
  so the arm needs no supports. The rocket also reads as a rocket from every side: three fins, one
  of which happens to hold your headphones.
- **A saddle, not a peg.** The saddle is 32 mm wide with a gently crowned R60 top and 7 mm edge
  rounds, so a headband rests on a broad, smooth surface instead of a narrow edge. The arm rises
  4° outward, so a headband settles toward the body, and a 15–19 mm lip at the end stops it sliding off.
- **Stable by geometry.** Wherever the headband rests (26–76 mm from the axis), it rests inside the
  Ø150 pad, so hanging weight alone cannot tip the stand, however heavy the headphones are.
  The pad is printed dense (≥ 40 % infill) to keep the centre of mass low.
- **Screwed, not glued.** One coarse thread (4 mm pitch, 45° flanks, Ø30) joins the pad to the core and
  the nose to the core. Each joint seats on a flat shoulder before the thread bottoms out, so the
  parts line up the same way every time.

![S, M and L headphones](renders/07_sizes_S_M_L.png)

*Generic S, M and L over-ear headphones at the position where each comes to rest. Each was checked
against the stand with exact mesh booleans: nearest gap 31, 30 and 12 mm.*

![Colourways](renders/08_colourways.png)

*Classic (white, orange, graphite) · Midnight · Apollo. Any three colours work; the parts are separate prints.*

## Documents

| | |
|---|---|
| [`DESIGN.md`](DESIGN.md) | Design brief, the spine redesign, the hook, threads, stability and strength, choices made |
| [`ASSEMBLY.md`](ASSEMBLY.md) | Thread coupon, screwing it together, using it, taking it apart |
| [`PRINT_SETTINGS.md`](PRINT_SETTINGS.md) | Orientation, per-part settings, seam, brim, material and time |
| [`PHYSICAL_TESTING.md`](PHYSICAL_TESTING.md) | What a real print must prove, with pass criteria and a publication gate |
| [`models/SH05_validation_report.md`](models/SH05_validation_report.md) | Auto-generated CAD validation report (numbers behind every claim) |
| [`MAKERWORLD_LISTING.md`](MAKERWORLD_LISTING.md) | Draft listing copy (held until the publication gate is passed) |

## Files

| Path | What |
|---|---|
| `models/stl/SH05_A_Pad.stl` | Pad (print as exported: spigot up) |
| `models/stl/SH05_B_Core.stl` | Core: body, fins, spine and hook (print as exported: upright) |
| `models/stl/SH05_C_Nose.stl` | Nose cone (print as exported: spigot down) |
| `models/stl/SH05_T_Thread_Plug.stl` + `SH05_T_Thread_Ring_{1_tight,2_standard,3_loose}.stl` | Thread coupon: print first |
| `models/3mf/SH05_plate_1_core.3mf` · `SH05_plate_2_pad_nose.3mf` · `SH05_thread_test_first.3mf` | Ready plates (geometry and colours only, any slicer) |
| `models/step/SH05_*.step` | Editable solids for Fusion 360 / any CAD (each part, plus a coloured assembly) |
| `models/SH05_Assembly.stl` | Assembled stand, three bodies (preview only, do not print) |
| `models/SH05_Skyhook.blend` | Blender project: assembly, headphones, exploded view, sizes, colourways, print plates, studio and cameras, with the generator embedded |
| `models/SH05_validation.json` · `SH05_validation_report.md` | Validation data and report |
| `renders/` | 01 hero · 02 product · 03 hook detail · 04 exploded · 05 side profile · 06 print plates · 07 sizes · 08 colourways |
| `docs/` | Dimensioned drawing, section through the axis and the threads |
| `skyhook.py`, `sh/`, `tools/make_docs.py` | The generator |
| `assets/InterDisplay-Bold.otf` | Font for the engraved name (Inter, SIL Open Font License 1.1: `assets/OFL.txt`) |

![Exploded: the pad and nose screw into the core](renders/04_exploded.png)

![Dimensioned drawing](docs/SH05_drawing.png)

## Regenerating

Every part, check, export, render and drawing comes from one parametric source (`sh/params.py`):

```bash
pip install build123d bd_warehouse trimesh manifold3d shapely numpy matplotlib
```

```bash
pip install bpy    # Blender as a Python module (5.x), only for --blend / --render
```

```bash
python skyhook.py                   # build, validate (45 checks), export STL / 3MF / STEP, write the report
```

```bash
python skyhook.py --blend --render  # ...plus the .blend and the renders (Cycles, CPU)
```

```bash
python tools/make_docs.py           # drawing and section in docs/
```

The parts are exact B-rep solids (build123d / OpenCascade), so the STEP files are real, editable
CAD. The meshes are tessellated from them, then checked as closed single shells (trimesh,
manifold3d). The threads are bd_warehouse helical threads fused into the solids. Blender is used
only for the project file and the renders.
