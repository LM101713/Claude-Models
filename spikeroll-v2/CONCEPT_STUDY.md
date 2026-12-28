# SpikeRoll V2: concept study

Second generation of the Odd Layer Spikey Roller. **Outcome: Swirl was chosen** and
developed into the finished model described in [`README.md`](README.md), with a waisted body added.
Cascade was the original recommendation. The figures below describe the concepts, not the final part.

![V1 rebuild, Cascade, Swirl, Tri-Face](concepts/img/lineup.jpg)

| | Cascade (recommended) | Swirl | Tri-Face |
|---|---|---|---|
| Where the textures sit | end to end on a waisted body | diagonal bands on a straight body | one per side of a constant-width rounded triangle |
| Feel while rolling | each finger keeps its own texture | the mix drifts sideways | one texture at a time |
| Size (mm) | 36.9 x 36.9 x 76 | 36 x 36 x 76 | 36 x 36 x 76 |
| Filament / time, 2 walls, 8 % infill (estimate) | 17.6 g / 62 min | 18.7 g / 62 min | 18.8 g / 63 min |
| Side surface steeper than 45 deg | 0.4 % (max 53 deg) | under 0.1 % (max 46 deg) | 1.1 % (max 56 deg) |
| Main weakness | lighter contact at the waist between flat palms | textures blur together | furthest from V1; corner overhangs |

**The idea behind Cascade.** Spikes sit on a diamond lattice. At a zone change each diamond is
divided into four whose edges line up exactly, so deep (8 around), soft (16) and micro (32) meet in
a zigzag with no ring or step. Spike heights are graded so every tip lands on one smooth waisted
curve.

**How sure are the numbers?** Geometry figures are measured on the meshes. Weight and time come from
PrusaSlicer with Bambu-like speeds; the same setup at 15 % infill gives a V1 stand-in 22.5 g and
66 min against 21 g and 74 min on its MakerWorld profile. V1's dimensions are estimated from one
photo. Feel, bed grip and tip quality need a real print.

## Files

- `concepts/geometry.py`: the four rollers as parametric surfaces (numpy)
- `concepts/slice.py`, `slicer.ini`: mesh checks and slicing, writes `measurements.json`
- `concepts/render.py` (Blender / bpy), `concepts/maps.py`: renders and unrolled texture maps
- `concepts/index.html`: the presentation page (`concepts/fill.py` writes the numbers in)
