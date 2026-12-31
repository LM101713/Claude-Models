# Odd Layer PC-01 Post Clock

[![PC-01 post clock](renders/01_hero.png)](renders/)

A 452 mm (17.8 in) desk version of the classic green and gold golf-club street clock, with a real
quartz movement. It is recreated from one reference photo, so the overall size and proportions are
estimates from that photo.

**CAD-checked and test-sliced only. Not printed yet.**

The reference clock carries the Rolex name and crown and the Pebble Beach name and logo. Those are
registered trademarks, and this clock is made to be sold, so it has its own artwork instead: a golf
flag medallion, crossed clubs, and text you can change for each buyer.

## Which file goes on which printer

| Order | File in `models/3mf/` | Printer | Filament | Slicer estimate |
|---|---|---|---|---|
| 0 | `PC01_TEST_FIRST_fit.3mf` | either | green | 6 g, 0.2 h |
| 1 | `PC01_PLATE_1_H3C_colour.3mf` (front, dial, gold rings, hands) | H3C | green, gold, cream, black | 91 g + about 3 g purge, 2.9 h |
| 2 | `PC01_PLATE_2_H3C_base.3mf` (base, plug, band) | H3C | green | 106 g, 3.4 h |
| 3 | `PC01_PLATE_3_H2S_green.3mf` (head shell, back cover, neck, column) | H2S | green | 192 g, 6.1 h |

About 400 g in total. Running both printers together takes about 6.5 hours, plus warm-up and
calibration.

These numbers come from PrusaSlicer using the speeds in the public Bambu H2S 0.20 mm Standard
profile, 3 walls and 15 % gyroid. Bambu Studio will show its own number. Go by that one.

## Filament (SUNLU, 1.75 mm)

| Colour | Filament | Used |
|---|---|---|
| Green | PLA+ 2.0 Green | 340 g |
| Cream | PLA+ 2.0 Bone White (Beige is the warmer option) | 30 g |
| Gold | Silk PLA+ Gold or Light Gold | 23 g |
| Black | PLA+ 2.0 Black | 5 g |

Check the green against the buyer's expectation. Colour names vary by batch, and the clock in the
photo is a deep green.

## Other things to buy

- Quartz clock movement, body about 56 x 56 x 16 mm, threaded bushing under 10 mm wide, for a dial
  3 mm thick or more. A shaft of 16 to 20 mm is a good length.
- One AA battery, CA (super) glue, a felt disc for the bottom.
- Ballast for the base: about 250 g of coins, steel nuts or steel shot (the pocket holds 72 cm3).

## Print settings

0.4 mm nozzle, 0.20 mm layers, 3 walls, 15 % gyroid, 5 top and 4 bottom layers, no supports.
Use a textured PEI plate. Every part is already the right way up. If Bambu Studio asks about colours when it
opens the file, match them to your slots. If you ever print the front or the dial
alone on one nozzle, each needs one filament change: gold starts at 5.0 mm on the front, black at 3.0 mm on the dial.

## Assembly (about 30 to 45 minutes)

1. Dry-fit everything first. Use the test print to check the post joint slides on.
2. Set the dial in the front panel. Bolt the movement through the dial, with its nut on the front.
3. Glue the gold bezel over the edge of the dial.
4. Glue the front edge of the head shell into the groove on the back of the front panel.
5. On the base post, stack the large gold ring, the green band and the smaller gold ring. Glue on the column.
6. Add the last gold ring to the top of the column, then glue on the neck.
7. Glue the head on the neck, facing the way you want.
8. Fill the base pocket with ballast, glue the plug in and cover it with felt.
9. Fit the hour hand, then the minute hand. The set has three hole sizes of each; use the pair that grips.
   The kit's own hands work too if they are no longer than 36 mm (hour) and 52 mm (minute).
10. Fit the battery and snap on the back cover. There is a fingernail notch at the top.

## Personalise it

The files in `models/` are the edition for the current order: PASATIEMPO, EST. 1929, CLUBHOUSE. The name is
plain lettering, with no club logo. Pasatiempo, Inc. holds registered golf trademarks, so get the club's OK before selling.

```
python3 post_clock.py --name "SMITH FAMILY" --est "EST. 1998" --dial "SMITH"
python3 tools/make_3mf.py
```

Keep the name to about 18 letters and spaces. Longer names shrink to fit the arch, and the script warns when the
letters drop under 5 mm, which is too small to print cleanly.

## What was checked, and what was not

Measured on the exported files ([`models/checks.json`](models/checks.json)):

- Every body is watertight. No two parts overlap when assembled.
- Every plate fits its printer, with at least 6 mm between parts.
- No supports needed. The widest hidden bridges are 16 mm (neck slot in the shell) and 15 mm (base pocket roof).
- Tipping angle: 15 degrees with an empty base, 22 degrees with 250 g of ballast, using an assumed 65 g for movement and battery.

Not proven until printed:

- All fits: post joints 0.20 mm per side, dial 0.30 mm, back cover 0.25 mm with 0.40 mm snap bumps.
- Hand holes against your movement's shaft.
- Strength of the snap tabs and the glued post.

## Files

- `models/3mf/`: the plates to print. `models/stl/` and `models/step/`: single parts, for editing.
- `post_clock.py`: the model. `tools/`: checks, slicing estimate, 3MF writer and renders.

Rebuild needs `pip install build123d trimesh manifold3d shapely rtree fonttools bpy`, the Liberation Serif font and, for the estimate, PrusaSlicer.
