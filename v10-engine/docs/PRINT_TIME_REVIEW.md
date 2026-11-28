# Print-time review (2026-11-28)

Goal: fewer printer-hours per engine **without changing any part's shape or fit**. Every number is a
PrusaSlicer estimate with the same H2S-like profile as before (`tools/printcheck.py`), so they compare
fairly with each other. Real Bambu times will differ; time the first ASA plate and compare.

## Result: 124 h -> 95 h per engine (24 % less), 3.01 kg -> 2.75 kg of ASA

For 50 engines: **about 1,500 printer-hours and 13 kg of ASA saved**. The order's materials
estimate drops from about $13,071 to **$12,297** (`docs/BOM.md`).

| Part | Before | After | Saved |
|---|---|---|---|
| 2 cylinder banks | 15.6 h | 9.3 h | 6.3 h |
| crankcase | 10.7 h | 5.2 h | 5.6 h |
| head A | 9.8 h | 4.7 h | 5.1 h |
| head B | 9.8 h | 4.7 h | 5.1 h |
| stand plate | 8.3 h | 6.4 h | 1.9 h |
| oil pan | 10.4 h | 9.3 h | 1.1 h |
| intake lid | 6.1 h | 5.4 h | 0.7 h |
| everything else | | | about 3.7 h |

## What changed (2 settings, no shapes)

1. **Infill 25 % -> 15 %** on the big structural parts (crankcase, valley beam, banks, end plates,
   heads) and 20 -> 15 % on the pan. They **keep 4 walls**. The fits, insert holes and screw holes
   are all in the walls, so they don't change. The loads in a display engine are tiny (0.28 N m
   jam torque at the crank, `docs/STRESS_TEST.md`).
2. **Infill combination** on every part except the crank, rods, pistons and coupons: the hidden
   inside fill is printed as one thick layer every 2 layers. The walls, top and bottom stay at
   the normal layer height, so **nothing you can see or measure changes**.

Not changed: the crank parts, rods and pistons (small, fine, highly stressed), the boots, the
brims, and the layer heights.

### In Bambu Studio (for the production ASA plates)

| Parts | Wall loops | Sparse infill density | Sparse infill pattern | Infill combination |
|---|---|---|---|---|
| crankcase, valley beam, banks, end plates, heads, pan, stand plate | 4 | 15 % | gyroid | **on** |
| brackets | 4 | 40 % | gyroid | **on** |
| valve covers, intake, covers, accessories, plinth | 3 | 15 % | gyroid | **on** |
| crank end webs, crank segments | 5 | 40 % | gyroid | off |
| rods | 4 | 40 % | gyroid | off |
| pistons | 4 | 25 % | gyroid | off |

"Infill combination" is under **Strength** (show the advanced settings). Brims stay exactly as
before: the plates that need one say so in `docs/PLATES.md`.

**Engine #1 is not affected:** its motion-test parts are PLA / PETG with the settings you already use.

## Before the 50: prove it on one part

- [ ] Print one **crankcase** in ASA with the new settings. Press its inserts, screw an end plate on
      at the normal torque, squeeze it by hand. Any cracking or crushing: back to 25 % for that part.
- [ ] Time it on the real printer and compare with the 5.2 h estimate.

## Bigger savings that need a decision (not done)

| Idea | Saves per engine | Catch |
|---|---|---|
| **Drop the printed stand plate**: the brackets and the controls plinth screw straight into the walnut base (threaded inserts for wood), and your dad's shop routes the pan cut-out and the cable channel into the walnut | **6.4 h + 220 g**, and 16 fewer screws | the base gets more machining work; a scratch on walnut is harder to fix than a reprint |
| Pan with 3 walls instead of 4 | 0.8 h | the pan carries the engine on the brackets; test first |
| 0.28 mm layers on the crankcase (mostly hidden behind the banks and pan) | about 2 h | visible layer lines on the parts of it you do see |
| More printers | time, not printer-hours | 95 h x 50 = about 4,700 printer-hours: 8 printers running 18 h a day = about 5 weeks (was 6) |
