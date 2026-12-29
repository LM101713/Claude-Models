# "body" set: report

Everything between the headers and the stand: valve covers, block and pan sides, mounts, bellhousing, hoses.
Module `v2/looks/body3.py` (helpers `body3_tools.py`, own checks `body3_check.py`). One command builds all of it in about a minute:
`python3.13 v2/looks/body3.py`. It imports `v2/skin/pan2.py` and `v2/skin/top2.py` and only adds on the outside, so after a change there
it is simply run again (built last on the fixed 40B of 2026-12-29 03:03 and on bank 03C; a second run gives the same files to the byte).
After the restart no file was missing and nothing had to be redone.

**Nothing here has been printed.** Hours and grams are from the slicer, fits and overlaps from the meshes. What is a guess is marked.

## 1. Short version

- All six items are done. The four that change the picture most: black **skirts** in front of the block, the **ribbed pan**, the **covers with real
  bolts**, and the **two-part bellhousing with a hub that turns with the crank**.
- Official check: **ALL CLEAR on the v2 engine, on engine #1, and with all four looks sets together.** No supports in any part, nothing starts in mid-air.
- Cost per engine of the 50: **$4.39** of bought bits, **+11.8 h of printing** (of that 4.4 h on pan and banks), about **15 to 18 min more hands-on
  work** (guess). That is more than half of the 30 min allowed for all four sets: section 9 says what to leave out first.
- **The pan comes straight down with the new headers on:** 60 mm checked on the meshes, 0.8 mm of air at the closest place. For that one flange bolt per skirt end
  is gone. The front cover has to come off first, because the motor's pulley and belt sit inside it (the plain 40B has that too).
- **Both border notes are in:** the hose now ends 1.55 mm behind the front cover, and the pan's front wall is flat for |y| under 44. Ribs run round its corners.
- I had found an open triangle (12 x 12 mm) at both rear corners of the functional pan 40B. It is fixed there now, and 40C is built on the fixed one.

Pictures in `v2/renders/looks/`: `body_front34.png` (1600 x 1200), `body_left34.png`, `body_rear34.png` (1200 x 900), `body_bare_side_low.png` (headers taken
off, to see skirt, pan and mounts), `body_fins_cover.png` (the option), `body_engine1_left34.png`, `body_pan_corner.png` (small, the newest). All but the last were made
before the last changes: hose 0.4 mm thicker each side, pan front still plain, 20 flange bolts instead of 16. As asked, no more full-size pictures from me.

## 2. Parts

ASA, 0.2 mm layers, 3 walls and 15 % infill unless noted. **Supports: none, everywhere.** Hours and grams are for one piece.

| No. | Part | Per engine | Colour | Hours | Grams | Lies on the printer | How it holds |
|---|---|---|---|---|---|---|---|
| 31S / 31SB | valve cover, left / right hand | 1 + 1 | satin black | 1.47 | 48.8 | flange down, top up (gable roof inside, longest inner bridge 8 mm) | 14 real M3 x 8 into the rail |
| 31G | cover rail (the silver line) | 2 | aluminium | 0.70 | 16.9 | upside down, magnet pockets up | drops into the head's recess; the same 4 magnet places as today |
| 31C | oil cap, ribbed grip | 2 | black | 0.12 | 2.0 | top up, top pattern "concentric" so it looks turned | pushed on a 9 mm peg, fit `boot_9` like today's |
| 40C | oil pan with cast ribs and front pockets, replaces 40B | 1 | cast silver | 11.95 | 330 | skin down as 40B, 4 walls | as 40B |
| 40S | block skirt | 2 (same part) | black | 1.95 | 53.9 | foot down | 8 M3 x 12 from below through the pan's new ears; engine #1: thin double-sided tape |
| 40P | core plug | 6 | aluminium | 0.03 | 0.4 | flat side down | drop of glue in its pocket |
| 47E | stand mount (engine #1: 47F, 16 mm taller, 0.91 h, 23.6 g) | 4 (same part) | black | 0.74 | 19.2 | foot down, 4 walls, 25 % | same holes as today: 2 M3 into the pan, 2 M3 from below through the plate |
| 42R | bellhousing ring | 1 | cast silver | 1.69 | 39.0 | flange down | the 3 magnets, straight pull-off as before |
| 42P | ribbed bellhousing cover | 1 | cast silver | 1.42 | 36.9 | flat inner face down, ribs up | 13 real M3 x 10 into the ring |
| 42H | rear hub, turns with the crank | 1 | black | 0.41 | 7.5 | visible face down, 4 walls, 25 % | D bore on the rear shaft end, fit `dpin_shaft` as the damper |
| 03L | bank with a cast outside, replaces 03C | 2 | black | 5.67 | 180 | deck down as 03C, 4 walls, 8 mm brim | as 03C |
| 50E | hose end with hexagon and eye | 4 | aluminium | 0.17 | 1.0 | standing on the open end, 3 mm brim | 1 M3 each |
| 31F / 31FB | **option:** cover with 5 lengthwise grooves and a V8 field | 1 + 1 | satin black | 1.49 | 48.6 | as 31S | as 31S |

**Printing, per engine of the 50**

| | New | Parts it replaces | Difference |
|---|---|---|---|
| Outside parts (31, 40S, 40P, 42, 47, 50E) | 15.8 h, 410 g | 8.4 h, 259 g (31, 31B, 42, 47C, sliced the same way) | +7.4 h |
| Pan | 12.0 h, 330 g | 9.1 h, 307 g (40B as of today) | +2.8 h |
| Two banks | 11.3 h, 360 g | 9.8 h, 341 g (03C as of today) | +1.5 h |
| **All** | 39.1 h | 27.3 h | **+11.8 h** |

Engine #1 keeps its pan and banks: 16.6 h for the new outside parts instead of 8.7 h.

**Bought, per engine of the 50: $4.39** (guess: $0.03 a stainless M3, $0.02 a nut, $0.01 a washer, bags of 100 or more)

| What | Pieces | $ |
|---|---|---|
| M3 x 8 socket head: 28 covers, 16 skirts, 8 bellhousing flange, 2 hoses | 54 | 1.62 |
| M3 x 10: 8 mounts, 13 bellhousing, 2 hoses | 23 | 0.69 |
| M3 x 12 under the pan's flange | 16 | 0.48 |
| M3 x 14 with nut and washer (stand), washers for the mounts | 8 + 8 + 16 | 0.56 |
| M3 x 6: 6 hub, 12 banks | 18 | 0.54 |
| Hoses: 6 mm black braided sleeve over 4 mm soft tube, 2 x 100 mm | 2 | 0.50 |

Magnets as today (8 in the rails, 3 in the bellhousing). The 8 heat-set inserts in today's bracket feet are no longer needed.

## 3. Decisions, and why

- **Skirts instead of changing the block.** The pan is 28 mm wider than the block on each side, and that flat silver ledge was the most toy-like
  thing under the headers. The skirt stands on it, with deep pockets, 8 real bolts and 3 core plugs per side. It hides the block's side except for its top 4 mm,
  so **the block 01B is not touched at all**, and engine #1 gets the same look although its block is already printed.
- **No flange bolt over the stand mounts.** The headers reach in to |y| 87.0 between x -96 and -62, so no ear can stand there. The skirt is still one part,
  turned end for end for the other side; that takes the matching bolt at +80 away too, on both sides (16 bolts instead of 20, no left and right skirt).
  So that it does not look forgotten, the others moved: they now sit at 12, 36, 59 and 101 mm from the middle. Between 59 and 101 stands a rib without a bolt, just
  above the mount with its own two bolts. The row of bolts facing outwards is complete.
- **Cover printed standing, not on its top.** The shoulders lean 21 to 35 degrees from upright, so they need no support, the flange has no overhang
  any more, and it is 0.7 h faster than today's. Use adaptive layers (0.12) for the last 5 mm.
- **Plain or fins: both exist and cost the same** (1.47 or 1.49 h). My advice is plain: it is what the style pictures show, and grooves are slow to
  sand and paint. One switch at the top of the module (`COVER_FINS`) changes the set over.
- **Covers are now left and right hand**, so both oil caps are in front as in STYLE_ai_05. Today one cap sits at the rear.
- **Bellhousing in two castings.** The ribs stand up on the printer and the parting line with its 13 bolts is real.
- **Turning hub: yes.** The rear shaft end (8 mm with a flat, ending at x -136.45) is free for 18 mm. The hub is 42.4 mm across and has 1.8 mm of
  air to the housing at every crank angle. A big flywheel is not possible: the 3 magnets sit at 27 and 32 mm from the crank.
- **Left out:** an oil filter (38 mm across at this scale; between pan edge and header tubes there is no room for it) and an engine number pad.

## 4. Did anything functional change? Measured against the exported v2 meshes

| | Taken away | Added inside | Faces |
|---|---|---|---|
| **Block 01B** | nothing | nothing | not changed at all |
| **Pan 40C against 40B** | outside only: the three plain level ribs on each side (3.7 cm3) and 4 shallow pockets in the front wall beside the front cover (2.4 cm3, 1.6 mm deep, 2.4 mm of wall left); otherwise 0.12 mm3 | 0.02 mm3 | top (block, bed) and rear (bellhousing) face: nothing lost. Front face: flat and unchanged for \|y\| under 44, nothing in front of x 118.25 |
| **Bank 03L against 03C** | 8 blind screw holes from outside, 3 to 5 mm deep, 163 mm3 together; 1.5 mm or more of plastic to every bore, slot and insert | 0.09 mm3 | foot and deck face untouched: new shapes start 0.7 mm above the foot and end 0.6 mm below the deck |
| **Bellhousing** | | nothing below z -30, where the drawer's door, pull tab and plugs are | the 3 magnet posts are now tied to the side wall, which is stiffer |

All 26 air slots, the mount inserts, the drawer opening and the floor panel seat are open and at their old size. Added outside: 39.8 cm3 on the pan,
19.5 cm3 on each bank. The numbers 40C and 03L are engraved where 40B and 03C had theirs.

Proud of today's faces: pan ears and skirts 5.5 mm, banks 6.2 mm (one hose boss), bellhousing 5.9 mm (bolt heads). **The two hoses stand 12 mm off the bank's wall**;
they are still inside the width of the pan and touch nothing of the other sets.

## 5. Checks

- `check_looks.py body`: **ALL CLEAR**. `check_looks.py body --engine1`: **ALL CLEAR**.
- The engine #1 run uses the 50's list. Engine #1 needs its own (47F mounts, its own pan and banks, spacers for the hoses): `v2/looks/reg_engine1/body.json`.
  `body3_check.py` feeds it to the official checker: **ALL CLEAR** (41 parts).
- `check_looks.py` with **all four sets together: ALL CLEAR on v2** (131 parts). **On engine #1, with this set's engine #1 list: ALL CLEAR** (128 parts,
  `body3_check.py --engine1-all`). An earlier run had shown my bellhousing and bank A touching the distributor's
  foot; both now stay clear of it.
- Gaps to the neighbours (`body3_check.py --neighbours`): the front hose's fitting and screw end 1.55 mm behind the front cover (they were at 0.6). The places
  under 1.5 mm that are left are not mine: bank to distributor foot 0.30, to exhaust face 0.55, to valley cover 0.21 mm are the same with the plain bank 03C.
- **Pan straight down** (`body3_check.py --pan-down`): pan, skirts, bolts, mounts, drawer and sensor, 22 parts, moved in 1 mm steps over 60 mm past the 137 parts that
  stay (headers, face plates, wires, intake, front cover, engine): free. Smallest gaps: 0.79 mm to header bundle B, 1.03 mm to bundle A; on the front cover's flat
  back it just slides. Motor and pulley are the exception: with the front cover on, the pulley meets its floor after 12 mm.
- The lane for the 8 oil holes (y' 25.5) is free over the whole length: the cover ends at y' 19.4, the 6 mm lane starts at 22.5.
- The skirts slide on sideways on both engines (headers and hoses off). A straight driver reaches all 8 mount screws.
- **Mounts:** 5 kg on four of them is 12 N each. In the weakest section (749 mm2) that is 0.2 MPa at rest and 1.1 MPa when somebody shoves the top of
  the engine with 50 N. ASA pulled apart across its layers holds about 15 MPa (careful data-sheet value): safety about 13. Hand calculation, 55 % of the
  section counted as solid (guess).
- **Drawer:** the board tray slides out 160 mm to the rear past the hub, the mounts and the pan without touching any of my parts (bellhousing off).
- **Printing, measured on the print files:** no island over 1 mm2 in any part. Steeper than 45 degrees: at most 27 mm2 in one place (valve cover, 42 instead
  of 45 degrees). Longest inner bridges: cover roof 8 mm, oil cap 9, hub 10, pan 10 (that one is 40B's own); none of them can be seen.

## 6. How it goes on (the 50)

1. Banks and pan as always. Then 6 M3 x 6 into each bank.
2. Skirts: glue in the 3 core plugs, 8 screws, push the skirt on sideways, 8 screws from below.
3. Mounts on the pan (2 screws with washers each), engine on the plate, screws from below, washers and nuts on top (5.5 mm spanner).
4. Hoses: cut 100 mm, glue the ends in, one screw through each eye. **Before the headers.**
5. Hub on the rear shaft until it stops. Bellhousing put together on the bench, then on its magnets.
6. Covers put together on the bench (magnets into the rail, 14 screws, cap), then on the heads by hand.

For service: covers, bellhousing and front cover pull off by hand. Then slip the belt off, undo the 4 pan screws, and pan and engine come apart with skirts and
mounts still on the pan. **The headers can stay on.**
On **engine #1**: skirts on double-sided tape (its pan has no holes there), hoses on two small glued rings, or leave them off.

## 7. Paint

One colour per part, no masking. Black parts can stay as printed in black ASA, but the covers are worth the work: sand, filler primer, satin black.
Silver parts: pan, ring and cover of the bellhousing (dull cast aluminium), 2 rails, 6 core plugs, 4 hose ends (brighter aluminium). Keep paint out of the
D bore, the magnet pockets and the peg of the oil cap. The pockets of the skirts are 20 mm wide: easy to spray.

## 8. What still looks weak, and what is open

Looks:
- The render's cast grain is a material trick. A real pan shows layer lines on its flat walls until it has had filler primer or textured paint.
- The strips of the pan beside the bellhousing are still plain. The heads' end faces are plain too (not in this set).
- The hoses are 5.5 mm thick; the style pictures would be about 9 mm at this scale. In front of bank B there are 10 mm, less 1.5 mm to the front cover: no room for more.
- The top of a plain cover is a big smooth surface that shows everything. Ironing or a light sanding decides how it looks.

Open or risky:
1. The pan prints 2 to 3 h longer than 40B: every rib breaks the long straight walls.
2. The rear hub uses the fit `dpin_shaft`, which has not been printed yet (it waits for the damper).
3. The hub turns in the open, as the damper does in front: 1.8 mm gap, slow, but it is a gap a small finger could feel. Leaving the hub off is no problem,
   but then you look into a 46 mm hole; a closed cover plate would be a small change.
4. The cover screws only bite 3 mm into the rail: hand-tight.
5. Slicer warnings: small foot of the hose ends (brim is set), and bridges in the magnet pockets of rail and ring and in the pan (40B gives the same one).
6. Only a real print can show: how the 45 degree undersides of the skirt look, whether M3 cuts its thread cleanly in the lying holes of the skirt (2.70), the
   rail's magnet pockets under a 1 mm skin, and the gap line between pan ears and skirt.

Needed from others: nothing for these parts to fit. The assembly guide has to say that skirts and hoses go on before the headers.

## 9. Choices for the builder

1. **Covers:** plain (my advice) or with fins and V8. Same price, same time.
2. **Turning hub:** yes (my advice), or a closed cover.
3. **To save hands-on time,** leave out in this order: 8 flange screws of the bellhousing, 12 bank screws, 2 hoses. That is about 6 minutes (guess).
4. **To save print time,** keep the old pan 40B (2.8 h) or bank 03C (1.5 h for two). The skirts then need tape, and the hoses the glued rings.
5. **Extra close ribs on the pan** were tried and dropped: 1 h more and hard to paint between.
