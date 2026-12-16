# SH-05 SKYHOOK: print settings and orientation

Every STL is exported **already in its print orientation**, which is also how the part stands
in the finished stand. Drop each one on the plate without rotating it. Nothing needs supports.

![Print plates](renders/06_print_plates.png)

## Universal settings (any FDM printer, 0.4 mm nozzle)

| Setting | Value | Why |
|---|---|---|
| Nozzle | 0.4 mm | Walls and thread sized for it |
| Layer height | **0.2 mm** (0.16 mm for a finer nose) | The 4 mm-pitch, 45° thread prints cleanly at 0.2 mm |
| Material | **PLA** or **PETG** | PLA is stiffer and sharper; PETG is tougher and takes heat (car, sunny window). Run the thread coupon in the material you use |
| Supports | **Off** | The arm sits on the spine fin; the steepest faces are 45° by design |
| Walls | **4** (≈ 1.7 mm) | The strength figures assume 4 walls |
| Seam | **Back** (Bambu Studio) / *Rear* (Orca, Prusa) | Puts the seam on the side away from the name and out of the hero view |
| XY hole / contour compensation | **0** (default) | The coupon tells you if the thread needs a change. Change `THREAD_CLEAR_R`, not the slicer |
| Elephant-foot compensation | Default | 0.6 mm chamfers on the bed edges absorb it |

## Per part

| Part | File | Orientation (as exported) | Infill | Top / bottom | Brim | Notes |
|---|---|---|---|:-:|---|---|
| **A. Pad** | `SH05_A_Pad.stl` | flat, spigot up | **≥ 40 %** gyroid or grid; 60–100 % for extra stability | 5 / 4 | no | The pad's mass is the ballast. 17 400 mm² on the bed |
| **B. Core** | `SH05_B_Core.stl` | upright, bell down, hook at the top | 15 % gyroid | 5 / 4 | **yes, 5 mm** (recommended) | 246 mm tall on 894 mm² of bed contact, with the arm at the top: the brim is cheap insurance. Peel it off the bell and fin feet afterwards |
| **C. Nose** | `SH05_C_Nose.stl` | upright, threaded spigot down | 15 % gyroid | 5 / 4 | optional | 110 mm tall on 531 mm². The thread starts 0.9 mm above the bed: if it is hard to start, scrape any elephant-foot lip off the first ridge |
| T. Coupon | `SH05_thread_test_first.3mf` | as exported | 15 % | 4 / 4 | no | Print first, same material and settings |

If your printer is a bed-slinger (A1, Prusa MK-series, Ender), print the core a little slower:
it is a tall part with the arm at the top.

## Plates

| File | Contents | Needs |
|---|---|---|
| `models/3mf/SH05_thread_test_first.3mf` | Plug + 3 rings | any plate |
| `models/3mf/SH05_plate_1_core.3mf` | Core (white) | 140 × 120 mm plate, **246 mm height**: 256 mm class printers or larger (not the A1 mini) |
| `models/3mf/SH05_plate_2_pad_nose.3mf` | Pad (graphite) + nose (orange) | 210 × 150 mm on one plate (H2C, X1C / P1S / P2S / A1), or print them one at a time on a smaller bed |

The 3MF files hold geometry and colours only (no printer profile), so they open in Bambu Studio,
OrcaSlicer, PrusaSlicer and Cura. On a multi-material printer, plate 2 prints both colours in
one job with no colour change inside a part.

## Material and time (estimates: check your slicer)

| Part | Solid volume | PLA at the settings above | Time, 0.2 mm (8–14 mm³/s) |
|---|--:|--:|--:|
| Pad (40 %) | 252 cm³ | ≈ 178 g | ≈ 2.8–5.0 h |
| Core (15 %) | 547 cm³ | ≈ 227 g | ≈ 3.6–6.4 h |
| Nose (15 %) | 114 cm³ | ≈ 45 g | ≈ 0.7–1.3 h |
| **Total** | | **≈ 450 g** | **≈ 7–13 h** |

Masses use 4 walls plus the stated infill at 1.24 g/cm³ (PETG ≈ 2 % heavier). Times are
extruded volume divided by a typical volumetric rate; your slicer's estimate is the real one.
