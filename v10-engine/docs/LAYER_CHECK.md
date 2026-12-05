# Layer check: find out where your printer goes wrong

A quick test print (about 15 minutes) for when prints fail in the first few layers.
Files: `stl/kit/layer_check_PLA_LAYER_0.20mm.3mf` (both pieces on one plate), or the single
STLs `stl/kit/layer_check_cube.stl` and `stl/kit/layer_check_pad.stl`.

![layer check cube and pad](img/layer_check.png)

**Print settings:** PLA, 0.20 mm layers, 2 walls, 15 % infill, no supports, **no brim**.
Clean the plate first (warm water + dish soap, dry, don't touch the surface).

## Watch it print

**The pad (4 minutes)** is only 3 layers plus 5 small squares on top.

1. **Layer 1:** lines should be flat and touching each other. Round lines with gaps = nozzle too
   high. See-through, rough or scratchy = nozzle too low.
2. **Layer 2:** lines should lie across layer 1 and fill it in. If layer 2 is thin, gappy or
   stringy while layer 1 looked fine, **the nozzle is not pushing enough plastic**: a partial clog,
   wet filament, or the wrong nozzle size picked in the slicer.
3. **If a corner lifts:** the plate is dirty or the bed is too cold.
4. Hold the finished pad up to a light. It should look even everywhere. Thin spots in one area
   mean the bed is not level there.

**The cube (12 minutes)** checks the rest.

- X and Y letters are on the sides they say. If the cube is stretched or squashed along one
  letter's direction, measure it: it should be 20.0 mm each way.
- The round hole should be round and about 6 mm.
- No lip around the bottom edge (it has a small chamfer so a squashed first layer can't stick out).

## What to tell Claude

A photo of the pad (front and back) and of the cube, plus: at which layer did it go wrong?

## For MakerWorld (text to paste)

> **Layer check: cube + 3-layer pad.** A 15-minute test for prints that fail in the first few
> layers. The pad shows layer 1 and layer 2 on one flat piece you can hold up to the light
> (layer 1 bad = levelling / Z offset; layer 1 fine but layer 2 thin = clog, wet filament or flow).
> The cube has X / Y / Z letters, a 6 mm through hole and a chamfered bottom edge.
> PLA, 0.20 mm, 2 walls, 15 % infill, no supports, no brim.

Made by me (the design is mine to post). Don't put your name, address or school in the post.
