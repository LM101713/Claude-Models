# What to print next (updated 2026-12-28)

Every `NEXT_...` file here is made from the newest design, so none of them is out of date. **Parts you already
printed stay good.**

**Before you slice:** set the layer height that is in the file name. X-Y hole compensation 0. **No supports** on any plate in
this folder.

**Brims:** only where the table says so, always the same way: **outer brim only, the width in the table, 0.2 mm
brim-object gap.** Everything else: **no brim**.

## Still to print for engine #1

| Do it | File | What | Settings | Time |
|---|---|---|---|---|
| **1** | `NEXT_M1d_front_shaft_steel_core_PETG_LAYER_0.16mm.3mf` | front shaft with a hole for the 3 x 60 steel rod, 1 plug, 2 pulley spacer rings | PETG, 0.16, 4 walls, 100 %, no brim | 50 min |
| **2** | `NEXT_M3_pistons_LAYER_0.16mm.3mf` | the new pistons. **Print 1 first** (delete the other 7), try it, then the rest | PLA, 0.16, 4 walls, 25 %, no brim | 40 min for one |
| **3** | `NEXT_C2_insert_leadin_test_LAYER_0.20mm.3mf` | heat-insert test piece, before you put inserts in the oil pan | PLA, 0.20, 2 walls, 10 %, no brim | 20 min |
| **4** | `NEXT_F8b_pan_floor_panel_LAYER_0.28mm.3mf` | floor panel for the oil pan, the board sits on it. **New 2026-12-28:** it has a hole for the wires now | PLA, 0.28, 3 walls, 15 %, no brim | 1 h 40 |

**Only if a part is missing or bad:** `NEXT_M2h_2_crankpins_SIZE_5...` (4 crankpins, PETG, 0.16, 4 walls, 100 %, outer brim only,
3 mm width, 0.2 mm brim-object gap, 20 min), `NEXT_M1f_segment270...`, `NEXT_M1c_crank_webs...` (PETG, 0.16, 5 walls, 40 %, no brim).

**The outside parts** (covers, headers, intake, stand) are in `stl/plates/`, with their settings in
`docs/ENGINE1_WHATS_LEFT.md`, stage C. **Wait with those:** you pick the look first.

## Already printed (kept current in case of a reprint)

Crank pieces (`M1`), rods (`M2`), Bank A + Head A (`M4`), crankcase (`M5`), valley beam + end plates (`M6`), Bank B + Head B (`M7`),
oil pan (`F7`), bench helpers (`C3`), pin gauges (`M2h_1`, `M2h_1b`; your size is **5**).

---

# Print this first: the fit coupons (plate C1)

Small test pieces that check every press fit, hole and pin before any engine
part is printed. One plate, **about 6 hours, about 130 g of PLA.**

## Which file

**`C1_coupons.3mf`**: open it in Bambu Studio. All 25 pieces are already
placed on the bed in the right orientation. Do not rotate anything.
(`single_coupon_stls/` has each piece on its own, if you want to reprint one.)

Print it on the printer that will print the engine parts. If you'll use
both the H2S and the H2C, print the plate on both and mark each batch.

## Bambu Studio settings

Set these for the whole plate:

| Setting | Value |
|---|---|
| Filament | **PLA**, any colour (plain, not silk or matte) |
| Nozzle | 0.4 mm |
| Layer height | **0.20 mm** (first layer 0.20) |
| Wall loops | **3** |
| Sparse infill | **10 %**, gyroid |
| Top / bottom shell layers | 3 / 2 |
| Supports | **off** |
| Brim | **off** |
| Seam | aligned (or rear) |
| X-Y hole compensation | **0** (leave off: the design already corrects hole sizes) |
| X-Y contour compensation | **0** |
| Elephant-foot compensation | default is fine |

Then change these pieces only (right-click the piece, Add settings):

| Piece | Change |
|---|---|
| T1_hole_ladder, T1c_peg_captive, T2_insert_ladder | wall loops **2** |
| T4d_wrist_pins (tall thin bar) | brim **3 mm** |
| T9b_boot (x2, the little domes) | filament **clear / natural PETG**, wall loops **2**, infill **0 %**, brim **3 mm**. On the H2C put it on the second nozzle. If you don't have clear PETG yet, delete these two from the plate and print them later. |
| T10_header_flex (the exhaust pipe) | wall loops **4**, infill **15 %**, brim **5 mm** |

**One extra piece:** test T5 needs one printed crankpin,
`single_coupon_stls/P1_proto_crankpin_for_T5.stl`. Print it separately in
**PETG**, 0.16 mm layers, 4 walls, 100 % infill (lying down, as it comes). If you have no PETG, PLA
works for the test.

## After printing

1. Clean any lip off the bottom edges with a knife (it spoils the fits).
2. Run the tests in **`TEST_CHECKLIST.md`**. You can do T1, T1b, T1c, T10 and
   T11 straight away with no bought parts.
3. Send me the results, for example "T5b magnet loose, T11 fits", and photos
   if you can. I change the numbers and rebuild everything.

Parts to buy for the other tests: **`COUPON_HARDWARE_ORDER.md`**.
More detail on each piece: `COUPON_PRINT_GUIDE.md`.
