# Looks set "headers": report

- Module: `v2/looks/headers3.py` (one command, about 10 s of computer time). Registry: `v2/looks/reg/headers.json`
  (the number to print stands at the first entry of a part, its copies say 0).
- Pictures of this set alone: `v2/renders/looks/headers_headers.png`, `_front34`, `_rear34`, `_wires` (1600 x 1200, **24 samples
  instead of 64**: the machine was too crowded). No `left34`: stopped, the coordinator makes the joint pictures. The same
  places before: `headers_base_*.png`.
- Nothing outside `v2/looks/` and `v2/renders/looks/` was changed, nothing committed. The restart lost nothing: no work had
  to be done again. **Nothing here has been printed yet.**

## 1. Summary

- Each bank now has four fat 23 mm tubes (2.2 inch on the real engine). Every port has its own 5 mm flange with
  **3 real M3 bolts**; the spark plug sits at the 4th corner of the flange, as on a real head. The tubes sweep back and
  run into a lobed 4-into-1 merge collector with weld beads, a band clamp with a real screw, and an open tail pipe with
  a 1.7 mm wall. No two tubes of a bank are the same shape. Bank B is the mirror image.
- 8 black 90 degree plug boots, 8 real 3 mm silicone wires (red in the pictures) in a flat ribbon beside the valve
  covers, held by small brackets that sit under a flange bolt, ending in a crown of 8 on a distributor at the rear.
- **No supports on any part.** The tall part stands on a 36 mm collector mouth instead of a 14 mm pin.
- Print time per engine: **13.7 h** on four plates, against 17.1 h for the parts it replaces.
- Checks: **ALL CLEAR on v2 and on engine #1.** No clash with the other three sets as they stand now.

## 2. How the headers print, and why (numbers)

| Idea | Tall / foot | Seams you can see | Verdict |
|---|---|---|---|
| Today: 8 single pipes on their pin | 126 mm on a 14 mm pin | none | the part that falls over |
| Each tube split into two lying halves | flat | about 2.5 m of glue seam per engine to fill and sand; a third of the visible round would be stair steps | most sanding, rejected |
| Each new tube as one standing piece | up to 183 mm on 23 mm | none | taller than today, rejected |
| Whole bank with flanges in one piece | about 240 mm (estimate) | none | flanges need supports on visible faces, rejected |
| **Chosen: elbow on its own flange + four-tube bundle on the collector mouth** | elbows 37 mm on a 43 x 34 mm flange; bundle 211 mm on a 36 mm disc with 8 mm brim | none: the 4 glue joints per bank sit under a weld bead | 0 supports |

Measured on the print files: steepest tube lean in the bundle 39 degrees, nothing starts in mid-air, 1 % of the
bundle's surface is a shallow slope facing up. Layer lines run round the tubes. The bundle still gets the slicer's
"low bed adhesion" warning (today's pipes get it too): it is 211 mm tall and leans. If one bundle fails, 83 g and 3.4 h are lost, not a whole plate of 8.
Surface to paint: 1370 cm2 (today 1292), so sanding and painting take about as long as today.

## 3. Parts (per engine)

Times are PrusaSlicer with the project's own H2S-like profile, ASA. "h each" = printed alone; the plates in section 5 are faster.

| No | Part | Pcs | Colour | h each | g each | Print direction | Supports | How it holds |
|---|---|---|---|---|---|---|---|---|
| 34H / 34J | exhaust face plate A / B | 1 + 1 | silver, same can as the heads | 0.80 | 20 | flat back down | none | the 2 outer upper flange bolts go through it into the head's 2 inserts; the 4 boots pin it too |
| 33H / 33J | flange + first bend A / B | 4 + 4 | stainless | 0.46 | 7 | on its flange | none | 3 bolts into the plate; glued into the bundle |
| 35H / 35J | four tubes + merge collector A / B | 1 + 1 | stainless | 3.36 | 83 | on the collector mouth, 8 mm brim | none | glued on the 4 elbow spigots |
| 35T | tail pipe | 2 | stainless | 0.46 | 8 | on its open end | none | band clamp, no glue |
| 35K | band clamp | 2 | bright silver | 0.11 | 3 | flat | none | real M3 x 16 + nut |
| 32H | plug boot | 8 | black, no paint | 0.2 | 2 | on a small flat at its corner, 4 mm brim | none | 9 mm shaft in the head's crush socket |
| 32L | wire bracket | 8 | black, no paint | 0.06 | 0.5 | on its side | none | under the upper rear flange bolt |
| 32D | wire divider | 2 | black, no paint | 0.05 | 0.3 | flat | none | snaps on the 4 wires |
| 39A | distributor pedestal | 1 | black, like the block | 0.15 | 3 | as it sits | none | notch over the end plate's ridge, hook behind it, thin double-sided tape |
| 39B | distributor body with clamp | 1 | bright silver | 0.23 | 4 | on its foot | none | in a pocket of 39A, real M3 x 10 |
| 39C | distributor cap | 1 | black, no paint | 0.25 | 4 | towers up | none | real M3 x 16 in the middle |
| T35 | joint test piece | 1, once | - | 0.27 | 5 | standing | none | not on the engine |

Slicer warnings: "low bed adhesion" for the bundles, boots, brackets and dividers (hence the brims), "loose extrusions" once on
the black plate; none for the rest. No part starts anything in mid-air (every layer compared with the one below).
Hidden faces carry an A or B. A wrong elbow does not fit either: the 3rd bolt hole is on the other side.

## 4. Bought things (per engine, prices are my estimates)

| What | How many | $ |
|---|---|---|
| M3 x 10 socket head, stainless | 21 | 0.70 |
| M3 x 16 socket head, stainless | 7 | 0.25 |
| M3 nut | 2 | 0.04 |
| 3 mm silicone wire (sold as 16 AWG, red or black) | 2.6 m | 1.20 |
| thin double-sided tape, glue | a little | 0.20 |
| **Total** | | **about 2.40** |

**Wire cut lengths** (computed along the drawn path, 10 mm in the boot and 8 mm in the tower included, no slack: add 5 mm):
front to rear **385, 334, 293, 254 mm**, the same on both banks. Bend radius 10 mm or more, except one bend of 8.3 to 9.1 mm
on each wire but the rear one. That one is a guess to be fine with silicone: try it with a piece of the real wire.

## 5. Totals against what goes away

| Plate | What | Time | g |
|---|---|---|---|
| H1 | 2 bundles, 0.16 | 6.3 h | 165 |
| H2 | 8 elbows + 2 tail pipes, 0.16 | 3.4 h | 73 |
| H3 | 2 face plates, 2 clamps, distributor body, 0.20 | 2.0 h | 50 |
| H4 | boots, brackets, dividers, pedestal, cap, 0.20 | 2.0 h | 31 |
| **New** | | **13.7 h** | **319** |
| **Replaced** | F2b boots 1.8, F3 pipes 9.7, F3b plates 1.2, F4 collectors 4.4 | **17.1 h** | about 290 |

Hands-on work, **guessed**: glue 8 joints 8 min, 24 flange bolts 5, cut and lay 8 wires 10, distributor and clamps 4 =
about 27 min, against about 7 min today: **20 min extra. That is two thirds of the 30 min for all four sets.** Ways to
save: 2 bolts per flange (-2 min), looms and wires made up as sets for 5 engines at once.

## 6. Checks

- `check_looks.py headers`: 45 new parts on v2, **ALL CLEAR**. `--engine1`: **ALL CLEAR**. Both run on the final build.
- All four sets together on v2 were ALL CLEAR earlier the same night. After that I changed the sweep of three tubes a
  little; the final parts then showed no overlap with any registered body, front or intake part, and 1.5 mm or more of air, except
  where they are meant to sit (pedestal to bank A 0.3 mm, face plates to the new banks 0.55 mm).
- My own extra test: a straight 2.5 mm hex key reaches all 12 flange bolts, the clamp screw, the hold-down bolt and the
  cap screw. The wires can stay on for the flange bolts; the hold-down bolt has to go in before the wires.
- Measured on the printed head's mesh: both insert holes and all 4 plug sockets sit exactly where my bolts and boots go.
- **Valve covers lift off with all wires in place**: 5.5 mm of air to today's cover, 2.8 mm to the body set's new one.
- Inside the set's space: |y| up to 134.9 (limit 135), z down to -124.0 (limit -125), x -147.6 to 106.8.
- The 8 oil holes (y' = 25.5) are nowhere near a wire or bracket: the wires run on the exhaust side and behind the heads.

## 7. How it goes on

**On the bench, per bank**
1. Bolt the 4 elbows to the face plate (it is the glue jig), all lying flat.
2. Try the bundle on the 4 spigots dry. Then glue in the 4 sockets, push on, wait.
3. Unbolt. Header, plate, tail pipe and clamp now get their paint, each one colour.
4. Glue the wires 10 mm deep into the boots.

**On the engine, per bank**
1. Face plate on the head, press the 4 boots through it into their sockets.
2. Header against the plate. The two M3 x 16 go into the outermost upper holes (through to the head's inserts), M3 x 10
   everywhere else. Under each upper rear bolt goes a wire bracket.
3. Clamp ring over the collector mouth, tail pipe in, tighten. The joint is cut 6 degrees off square, so the tail pipe
   only closes without a gap in the right position.
4. Distributor: tape on the pedestal's two slopes, press on the ridge, body in the pocket, bolt, cap, screw.
5. Press the wires into the brackets from above, divider on, ends into the towers. Rear cylinder outermost.

**Off again:** wires out of the brackets, 12 bolts, header straight out sideways. The boots stay in. To change a boot the
header has to come off.

## 8. Paint

- Bundles, elbows, tail pipes: light grey ASA, filler primer, sand with 400, "stainless steel" metallic. Extra: a gold or
  bronze paint marker on the raised weld beads looks like heat colour, about 5 min per engine, no masking.
- Face plates: same can as the heads. Clamps and distributor body: bright silver.
- Boots, brackets, dividers, cap, pedestal: black ASA straight from the printer.

## 9. What still looks weak

- The rear tube drops down fairly straight for about 50 mm. In the style picture every pipe curves a bit more.
- The ripples in the weld beads are about 0.1 mm: fine in the pictures, on a 0.16 mm layer print they will mostly look like
  smooth rings.
- The wires are grouped by bank, not in true firing order. An expert could notice.
- The pictures still show the old intake, covers and front: only this set is new in them.

## 10. Open and risky

- **Only a print can show:** does the spigot fit (0.2 mm a side), does the bead hide the joint after paint, does the 211 mm
  bundle stay up. Test first: one 33H (28 min) + T35 (16 min), glue, prime, paint. Then one bundle alone.
- Set the slicer's seam to the side that faces the engine.
- **Engine #1: print the face plates in the same material as its heads.** PLA and ASA shrink differently over 182 mm; the
  two through holes are 4.0 mm to allow for some of it.
- With only 2 inserts per head the middle of the plate is held by the 4 boots only. Fine for the header's own weight
  (about 125 g). **Never lift the engine by the headers.**
- The thread for 20 of the 24 bolts is 3.4 to 5 mm of plastic: snug, not tight.
- The pedestal is only taped. Not tested.

## 11. Needs from others

1. **New heads for the 50:** 6 more holes per head (2.65 mm, 8 deep) at the upper bolt spots: 28 mm above the deck,
   16 mm in front of and behind each port. I checked: solid material there. Then all 8 upper bolts are M3 x 16 into the head and the plate cannot bend.
2. **v2 block or end plate:** two M3 holes for the pedestal would replace the tape.
3. **Intake set:** please keep 2 mm from the wire crown (x -104 to -127, |y| under 40, z 85 to 125).

## 12. Options for the builder

- Wire colour: **red** (shown) or black (nearly invisible against black covers) or blue. Same price.
- 3 bolts per flange (shown) or 2.
- Heat colour on the welds, or plain.
- Without distributor and wires: saves about 14 min and $1.50, but a V8 without plug wires looks unfinished.
