# What to print next (updated 2026-12-04)

Every `NEXT_...` file here is rebuilt from the current design by `tools/refresh_print_files.py`,
so none of them is out of date. **Parts you already printed stay good**: a file only matters the
next time you print that plate. How to build: [`docs/BUILD_GUIDE.md`](../docs/BUILD_GUIDE.md).

**The layer height is in each file name (`_LAYER_0.16mm`). Set it in Bambu Studio before you slice:
the fits were tuned at that layer height.** X-Y hole compensation 0. No supports on any plate in this folder. (Exception, later: the intake
base `F6` and the accessory module in `F9`, in `stl/plates/`, need supports on their hidden undersides, D58.)

**Brims:** only where the table says so, and always the same way: **outer brim only, the width in
the table, 0.2 mm brim-object gap.** "None" means brim type "no brim".

## Still to print for engine #1

| File | What | Material | Brim |
|---|---|---|---|
| `NEXT_M2h_1_pin_gauge_PETG_LAYER_0.16mm.3mf` | **FIRST: crankpin gauge** (5 numbered fingers). Try a rod on each: `docs/CRANK_REBUILD.md`. 17 min | PETG, 4 walls, 100 % | outer brim only, 3 mm width, 0.2 mm brim-object gap |
| `NEXT_M2h_2_crankpins_SIZE_1...5_PETG_LAYER_0.16mm.3mf` | **4 crankpins (version 3) + a card of 12 rings.** Print ONLY the file with your gauge number, same printer and roll as the gauge. 20 min | PETG, 4 walls, 100 % | outer brim only, 3 mm width, 0.2 mm brim-object gap |
| `NEXT_M1f_segment270_PETG_LAYER_0.16mm.3mf` | crank piece 08-270 in PETG (the PLA one is too tight for the new pins). 1 h 45 | PETG, 5 walls, 40 % | none |
| `NEXT_M1c_crank_webs_PETG_LAYER_0.16mm.3mf` | one end web, 06-90, 07-180: **only** the pieces whose D-hole fails the gauge finger (delete the rest in Bambu Studio) | PETG, 5 walls, 40 % | none |
| `NEXT_C3_bench_helpers_LAYER_0.20mm.3mf` | **bench helpers**: 2 board-holder stands + heat-insert guides A and B (`docs/img/jigs/solder_jigs.png`; how to use: `docs/SOLDERING_GUIDE.md`, `docs/HEAT_INSERTS.md`). About 1 h | PETG (or PLA), 3 walls, 15 % | none |
| `NEXT_M1d_front_shaft_steel_core_PETG_LAYER_0.16mm.3mf` | front shaft with the hole for the 3 x 60 steel rod, 1 shaft plug, **2 pulley spacer rings** (1 + spare) | PETG, 4 walls, 100 % infill | none |
| `NEXT_C2_insert_leadin_test_LAYER_0.20mm.3mf` | heat-insert test piece T2c (`docs/HEAT_INSERTS.md`), 20 min | PLA, 2 walls, 10 % | none |
| `NEXT_F2t_valve_cover_test_LAYER_0.20mm.3mf` | new finned valve cover + oil cap, fit and look test | PLA or PETG, 3 walls, 15 % | outer brim only, 5 mm width, 0.2 mm brim-object gap |
| `NEXT_F7_oil_pan_LAYER_0.20mm.3mf` | oil pan (holds the motor and the board) | PLA for a test fit, ASA for real; 4 walls, 15 % | none |
| `NEXT_F8b_pan_floor_panel_LAYER_0.28mm.3mf` | pan floor panel (the board mounts on it) | same | none |

Print the **insert test piece before the pan**: if a step at the top of the insert holes helps, the pan
gets it before you print it.

## Already printed (files kept current in case of a reprint)

| File | What | Material | Brim |
|---|---|---|---|
| `NEXT_M1_crank_LAYER_0.16mm.3mf` | crank webs + segments, shafts, plugs, hand knob | PLA; shafts and plugs PETG 100 % | none |
| `NEXT_M2_rods_LAYER_0.12mm.3mf` | 8 rods | PLA, 4 walls, 40 % | none |
| `NEXT_M3_pistons_LAYER_0.16mm.3mf` | 8 pistons (with the lock-screw holes) | PLA, 4 walls, 25 % | none |
| `NEXT_M4_bank_head_LAYER_0.20mm.3mf` | bank + head A | PLA, 4 walls | none |
| `NEXT_M5_crankcase_LAYER_0.20mm.3mf` | crankcase | PLA, 4 walls | none |
| `NEXT_M6_beam_end_plates_LAYER_0.28mm.3mf` | valley beam + 2 end plates | PLA, 4 walls | none |
| `NEXT_M7_bank_head_B_LAYER_0.20mm.3mf` | bank + head B | PLA, 4 walls | none |

The rest of the outside parts (headers, intake, covers, stand) are in `stl/plates/` (`docs/PLATES.md`).
They wait for the motion test and the finish plan.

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
