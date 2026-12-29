# Odd Layer SpikeRoll V2

[![SpikeRoll V2](renders/hero.png)](renders/hero.png)

A spiky sensory roller with **three textures winding around one grip**: deep, soft and micro. One
printed part, no supports, no assembly. Second generation of the Odd Layer Spikey Roller, modelled
from scratch.

**Status: this sharper version is not printed yet.** A test slice of the earlier, blunter spikes was printed on an H3C on
2026-12-29. It came out clean but was not stimulating enough, so the spikes were made bigger, further apart and sharper.

## Print it

| | |
|---|---|
| File | `profiles/SpikeRoll_V2_*.3mf` for A1, A1 mini, P1S or H2C: open and print. Any other printer: `models/SpikeRoll_V2.3mf` or `.stl` |
| Material | PLA or PLA+; silk PLA shows the facets best |
| Nozzle, layers | 0.4 mm, 0.20 mm |
| Walls | 2 |
| Infill | 10 % gyroid |
| Top layers | 5 (they form the thumb dish) |
| Supports, brim | none; add a 3 mm brim if your plate is worn or you print several at once |
| Bambu Studio 2.5 estimate | 18 g; 70 min (A1), 66 (A1 mini), 51 (P1S), 52 (H2C) |

`SpikeRoll_V2_straight` is the same swirl on a plain 36 mm cylinder, as shown in the concept study.

## The design

| | Deep | Soft | Micro |
|---|--:|--:|--:|
| Spike height | 6.4 mm | 3.4 mm | 1.7 mm |
| Distance between tips | 13.5 mm | 6.8 mm | 3.4 mm |
| Width at the base | 12.8 mm | 6.4 mm | 3.2 mm |
| Tip radius | 0.30 mm | 0.30 mm | 0.25 mm |

- **Body.** 76 mm long, 36 mm across the ends, 30 mm at the waist. The full diameter is held for the
  last 15 mm at each end, so it rolls level.
- **Swirl.** Each band covers a third of the body and makes exactly half a turn from end to end.
- **One lattice.** A soft spike is a deep one divided by four, a micro spike is divided by sixteen.
  The edges always line up, so the bands meet without a ring, step or gap.
- **Ends.** 24 mm thumb dish on top, 11 mm fingertip socket underneath with 45 degree walls. Pinch it end
  to end to spin it. Spikes fade into a smooth rim at both ends.

![Texture bands](renders/zones.png)

All three are now crisp pyramids. A 0.4 mm nozzle rounds the points a little, so they will not be needle sharp.

## What was checked

Measured by `check.py` on the exported files, re-read from disk (`models/checks.json`):

| Check | SpikeRoll V2 | Straight body |
|---|---|---|
| Watertight, one shell, no degenerate or folded faces | yes | yes |
| Size (mm) | 36.0 x 36.0 x 76.0 | 36.0 x 36.0 x 76.0 |
| Separate islands on any layer | none | none |
| Steepest overhang on the side | 45.0 deg (45.8 where the spikes leave the bottom rim) | 45.0 deg |
| Most a layer sticks out past the one below | 0.20 mm (line width 0.42) | 0.20 mm |
| Tip detail a 0.42 mm line cannot reach | 0.09 mm | 0.06 mm |
| Height change while rolling on a flat table | 1.41 mm (bumpier than the 0.32 mm before) | 0.61 mm |
| Contact with the bed | 631 mm2 | 631 mm2 |

The whole part, ends and socket included, was rechecked for both rollers: see [`../spikeroll-family/`](../spikeroll-family/).

**Estimated.** Weight and time come from Bambu Studio 2.5 with its stock 0.20 mm Standard preset and the
settings above. A second slicer, PrusaSlicer, gives 17.8 g.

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
python profiles.py BAMBU_STUDIO_DIR   # the per-printer projects
python scene.py hero     # renders: hero, spin, zones
```

`models/SpikeRoll_V2.blend` holds both bodies and the script. There is no STEP file: the surface is
200,000 small facets, which CAD programs handle badly. Change the parameters instead.
Earlier directions are in [`CONCEPT_STUDY.md`](CONCEPT_STUDY.md).
