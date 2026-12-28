# Odd Layer SpikeRoll Keychain

[![SpikeRoll Keychain](renders/hero.png)](renders/hero.png)

The keyring size of the [SpikeRoll](../spikeroll-v2/): deep, soft and micro spikes swirling around an
hourglass body, with a loop built in. One part, one colour, no supports. (The metal ring is not included.)

**Status: finished in CAD and sliced in Bambu Studio, not yet printed.**

## Files

| File | For |
|---|---|
| `profiles/SpikeRoll_Keychain_A1.3mf` | **Bambu Lab A1:** open and print |
| `profiles/SpikeRoll_Keychain_A1_mini.3mf` | **Bambu Lab A1 mini:** open and print |
| `profiles/SpikeRoll_Keychain_P1S.3mf` | **Bambu Lab P1S:** open and print |
| `profiles/SpikeRoll_Keychain_H2C.3mf` | **Bambu Lab H2C:** open and print |
| `models/SpikeRoll_Keychain.3mf`, `.stl` | shape only, for any other printer or slicer |
| `models/SpikeRoll_Keychain.step` | simplified copy for editing in Fusion 360; do not print this one |
| `models/SpikeRoll_Keychain.blend` | Blender project |

## Print settings

Bambu's stock 0.24 mm preset with PLA Basic, 0.4 mm nozzle and textured PEI plate, standing up. Three
changes: 8 top layers (the solid deck under the loop), gyroid infill at 15 %, brim off. 2 walls, no supports.

| Bambu Studio 2.5 estimate, warm-up included | A1 | A1 mini | P1S | H2C |
|---|--:|--:|--:|--:|
| Time | 29.8 min | 28.4 min | 22.0 min | 21.1 min |
| PLA | 4.4 g | 4.4 g | 4.4 g | 4.4 g |

Why 0.24 mm: each layer is so small that the printer waits about 6 seconds for it to cool. Fewer layers is
what saves time. At 0.20 mm the A1 takes 33.5 minutes.

## The design

- **Size.** 40.9 mm tall with the loop, 20 mm across the ends, 15.6 mm waist. The roller itself is 31 mm.
- **Spikes.** 6 columns around instead of V2's 9.

| | Deep | Soft | Micro |
|---|--:|--:|--:|
| Height | 2.4 mm | 1.6 mm | 1.0 mm |
| Distance between tips | 7.6 mm | 3.8 mm | 2.5 mm |
| Tip radius (V2) | 1.0 mm (0.60) | 0.85 mm (0.87) | 0.60 mm (0.35) |

- **Loop.** 3 mm thick where the ring sits, widening to 5 mm where it meets the body, with a rounded foot. Legs
  are 3.8 mm wide. The hole passes a 4.8 mm round bar and has a pointed roof so it needs no support.

![Loop](renders/loop.png)

## Checked on the exported files

| Check | Result |
|---|---|
| Watertight, one shell, no degenerate faces | yes |
| Steepest overhang, roller | 46.2 deg; 0.5 mm2 in total is past 45.5 |
| Steepest overhang, loop | 45.0 deg |
| Most a layer sticks out past the one below | 0.25 mm (line width 0.42) |
| Loose islands on any of the 171 layers | none |
| Contact with the bed | 211 mm2 |
| Loop filling in the sliced file | solid, no sparse infill |
| Bambu Studio | all three open on the right printer, plate and filament |

**Loop strength is an estimate, not a test.** The weakest layer has 29.7 mm2 of plastic. At a cautious 20 MPa
between layers that is about 590 N (60 kg) pulled straight, and about 97 N (10 kg) bent sideways. Printing
upright puts the layers across the loop, so sideways bending is how it would break.

## Still needs a test print

1. **Loop, most important.** Fit a ring, then pull hard, twist, and bend it sideways by hand. Look for white
   lines or cracks at the foot of the legs.
2. **Loop surface.** It is the smallest area, printed last. Check for soft or blobby layers near the top.
3. **Bed grip.** Small foot, no brim. If one comes loose, turn on a 3 mm brim.
4. **Micro spikes.** Clean, or stringing at 0.24 mm layers?
5. **Pocket.** Carry it for a day. Any tip or edge that digs in?
6. **Heat.** PLA softens in a hot car. Use PETG if it will live on car keys (needs its own profile and test).

If the loop breaks, raise `thick` or `leg` in `Loop`, at the top of `spikeroll_keychain.py`.

## Rebuild

```
python spikeroll_keychain.py --step  # shape files
python check.py                      # measurements, loop included
python profiles.py BAMBU_STUDIO_DIR  # slice for the three printers
python paths.py                      # what the slicer puts inside the loop
python scene.py hero                 # renders: hero, family, loop, spin, plate
```

Needs `../spikeroll-v2/` (spike generator) and `../spikeroll-mini/` (slicing script, renders).
