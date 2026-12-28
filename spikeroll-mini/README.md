# Odd Layer SpikeRoll Mini

[![SpikeRoll Mini](renders/hero.png)](renders/hero.png)

The pocket version of [SpikeRoll V2](../spikeroll-v2/): the same three textures swirling around an
hourglass body with dished ends, 60 mm tall. One part, one colour, no supports.

**Status: finished in CAD and sliced in Bambu Studio, not yet printed.**

## Files

| File | For |
|---|---|
| `profiles/SpikeRoll_Mini_A1.3mf` | **Bambu Lab A1:** open and print |
| `profiles/SpikeRoll_Mini_A1_mini.3mf` | **Bambu Lab A1 mini:** open and print |
| `profiles/SpikeRoll_Mini_P1S.3mf` | **Bambu Lab P1S:** open and print |
| `profiles/SpikeRoll_Mini_H2C.3mf` | **Bambu Lab H2C:** open and print |
| `models/SpikeRoll_Mini.3mf`, `.stl` | shape only, for any other printer or slicer |
| `models/SpikeRoll_Mini.step` | simplified copy for editing in Fusion 360; do not print this one |
| `models/SpikeRoll_Mini.blend` | Blender project |

## Print settings

Bambu's stock 0.20 mm Standard with PLA Basic, 0.4 mm nozzle and textured PEI plate. Two changes: the
15 % infill is gyroid, and the brim is off. 2 walls, no supports, standing up.

| Bambu Studio 2.5 estimate | A1 | A1 mini | P1S | H2C |
|---|--:|--:|--:|--:|
| Time | 55 min | 52 min | 40 min | 40 min |
| PLA | 12.8 g | 12.8 g | 12.8 g | 12.9 g |

Studio shows its usual reminder that the plate is warmer than PLA's softening point. Unmodified stock
settings give the same one. On the P1S and H2C, print with the door or lid open.

## Not just scaled down

| | V2 | V2 shrunk to 60 mm | **Mini** |
|---|--:|--:|--:|
| Spike columns around (deep size) | 9 | 9 | **6** |
| Deep: height / tip spacing / tip radius (mm) | 3.8 / 9.0 / 0.60 | 3.0 / 7.1 / 0.47 | **3.2 / 9.9 / 0.95** |
| Soft | 2.4 / 4.5 / 0.87 | 1.9 / 3.6 / 0.69 | **2.0 / 4.9 / 1.20** |
| Micro | 1.15 / 2.3 / 0.35 | 0.9 / 1.8 / 0.28 | **1.1 / 2.5 / 0.50** |

Body: 60 mm tall, 30 mm ends, 25 mm waist. 20 mm thumb dish on top, 9 mm fingertip socket underneath.

![Next to V2](renders/size.png)

## Checked on the exported files

| Check | Result |
|---|---|
| Watertight, one shell, no degenerate or folded faces | yes |
| Size | 30.0 x 30.0 x 60.0 mm, 32.8 cm3 |
| Steepest overhang on the side | 46.0 deg; 0.02 % of the side is past 45 |
| Most a layer sticks out past the one below | 0.21 mm (line width 0.42) |
| Loose islands on any of the 300 layers | none |
| Tip detail a 0.42 mm line cannot reach | 0.06 mm |
| Contact with the bed | 443 mm2 |
| Height change while rolling on a flat table | 0.57 mm (V2: 0.32) |
| Bambu Studio | all three open on the right printer, plate and filament; no support used |

Fewer spikes means a slightly bumpier roll on a table than V2.

## Still needs a test print

1. **Bed grip.** Tall and narrow, no brim. If it lifts or wobbles, turn on a 3 mm brim.
2. **Squeeze.** Are the blunter tips comfortable for a minute, and still satisfying?
3. **Three textures.** Can you tell them apart with your eyes closed at this size?
4. **Micro spikes.** Clean points, or blobs and stringing? This is the finest detail.
5. **Seam.** Look for a line of small bumps up one side.
6. **Drop** from desk height: any chipped tips?

To adjust, edit `MINI` at the top of `spikeroll_mini.py`: `tip_radius` for comfort, `height` for how
strong each band feels.

## Rebuild

```
python spikeroll_mini.py --step      # shape files (STEP needs cadquery-ocp)
python check.py                      # measurements
python profiles.py BAMBU_STUDIO_DIR  # slice for the three printers
python scene.py hero                 # renders: hero, size, spin, trio, ends
```

Needs `../spikeroll-v2/`, which holds the shared spike generator.
