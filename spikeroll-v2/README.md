# Odd Layer SpikeRoll V2

[![SpikeRoll V2](renders/hero.png)](renders/hero.png)

A spiky sensory roller with **three textures winding around one grip**: deep, soft and micro. One
printed part, no supports, no assembly. Second generation of the Odd Layer Spikey Roller, modelled
from scratch.

**Status: finished in CAD, not yet printed.** Everything marked "estimate" or "test" below needs a
real print.

## Print it

| | |
|---|---|
| File | `models/SpikeRoll_V2.3mf` (or `.stl`), already standing the right way up |
| Material | PLA or PLA+; silk PLA shows the facets best |
| Nozzle, layers | 0.4 mm, 0.20 mm |
| Walls | 2 |
| Infill | 10 % gyroid |
| Top layers | 5 (they form the thumb dish) |
| Supports, brim | none; add a 3 mm brim if your plate is worn or you print several at once |
| Estimate | 19 g, about 65 min |

**Lighter option:** 3 walls with 10 % Lightning infill, about 16 g. The inside is then nearly
hollow, so test how hard you can squeeze it before recommending it to anyone.

`SpikeRoll_V2_straight` is the same swirl on a plain 36 mm cylinder, as shown in the concept study.

## The design

| | Deep | Soft | Micro |
|---|--:|--:|--:|
| Spike height | 3.8 mm | 2.4 mm | 1.15 mm |
| Distance between tips | 9.0 mm | 4.5 mm | 2.3 mm |
| Width at the base | 8.5 mm | 4.3 mm | 2.1 mm |
| Tip radius | 0.60 mm | 0.87 mm | 0.35 mm |

- **Body.** 76 mm long, 36 mm across the ends, 30 mm at the waist. The full diameter is held for the
  last 15 mm at each end, so it rolls level.
- **Swirl.** Each band covers a third of the body and makes exactly half a turn from end to end.
- **One lattice.** A soft spike is a deep one divided by four, a micro spike is divided by sixteen.
  The edges always line up, so the bands meet without a ring, step or gap.
- **Ends.** 24 mm thumb dish on top, 11 mm fingertip socket underneath with 45 degree walls. Pinch it end
  to end to spin it. Spikes fade into a smooth rim at both ends.

![Texture bands](renders/zones.png)

## What was checked

Measured by `check.py` on the exported files, re-read from disk (`models/checks.json`):

| Check | SpikeRoll V2 | Straight body |
|---|---|---|
| Watertight, one shell, no degenerate or folded faces | yes | yes |
| Size (mm) | 36.0 x 36.0 x 76.0 | 36.0 x 36.0 x 76.0 |
| Separate islands on any layer | none | none |
| Steepest overhang on the side | 47.6 deg (0.1 % of the area is past 45) | 45.0 deg |
| Most a layer sticks out past the one below | 0.22 mm (line width 0.42) | 0.20 mm |
| Tip detail a 0.42 mm line cannot reach | 0.12 mm | 0.07 mm |
| Height change while rolling on a flat table | 0.32 mm | 0.27 mm |
| Contact with the bed | 631 mm2 | 631 mm2 |

**Estimated.** Weight and time come from PrusaSlicer with Bambu-like speeds (`slicer.ini`): 18.9 g and
64 min. The same setup rated a V1 stand-in at 66 min against 74 min on its MakerWorld profile, so a
real print may take about 10 % longer. Slice in Bambu Studio for the listing figures.

**To test on the first print**

1. Bed grip: does it stay put to the last layer without a brim?
2. Deep band: satisfying, or too much? Squeeze it for a minute.
3. Can you tell the three bands apart with your eyes closed?
4. Waist: does it sit well between two flat palms?
5. Tips: any stringing or blobs, especially in silk? Which band shows it?
6. Drop it from desk height. Any chipped tips?

What to change if something is off (all in `Params`, top of `spikeroll.py`): deep too sharp, raise
`tip_radius[0]`; waist feels empty, raise `waist_diameter`; bands feel too similar, lower `height[1]`.

## Rebuild

```
python spikeroll.py      # build and export (Blender: blender -b -P spikeroll.py)
python check.py          # measure and slice the exported files
python scene.py hero     # renders: hero, trio, spin, zones, plate
```

`models/SpikeRoll_V2.blend` holds both bodies and the script. There is no STEP file: the surface is
200,000 small facets, which CAD programs handle badly. Change the parameters instead.
Earlier directions are in [`CONCEPT_STUDY.md`](CONCEPT_STUDY.md).
