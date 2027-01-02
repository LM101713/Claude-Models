# The easy crank (engine #1)

One print. No pins, no rings, no small bearings. The rods **click** on.

![easy crank](easy_crank.png)

**The small test, the big crank and the 8 rods (size B) are printed (2026-12-30).** The 8 click pistons (black PLA) and the new rods are on the crank (2027-01-01).

## 1. The test (do this first)

| File in `PRINT_THIS_FIRST/` | Printer | Material | Layer | Walls / infill | Brim | Supports | Time | Weight |
|---|---|---|---|---|---|---|---|---|
| `EASY_1a_test_crank_PETG...` | H2C or H2S | PETG | 0.16 | 5 / 25 % | no brim | off | 50 min | 23 g |
| `EASY_1b_3_test_rods_PLA...` | H2S | PLA | 0.16 | 4 / 40 % | no brim | off | 30 min | 10 g |

1. The 3 rods are marked **A** (easiest), **B**, **C** (tightest).
2. One drop of sewing-machine oil on the round part of the test crank.
3. The round part has a **flat** on top and one underneath. Hold the test crank with the flats up and down.
4. Push rod **A** on from the **side**, open end first, until it clicks. Pull it off again. Try **B**, then **C**.
5. Turn each rod round and round 20 times.

**The right rod:** clicks on by hand, spins freely, and does not come off when you pull it gently.
Tell Claude the letter. Nothing works? Tell Claude that too.

**Don't print the big crank before this test is good.**

## 2. The big print

| File | Printer | Material | Layer | Walls / infill | Brim | Supports | Time | Weight |
|---|---|---|---|---|---|---|---|---|
| `EASY_2_crank_PETG...` | H2S or H2C | PETG | 0.16 | 5 / 25 % | no brim | off | 5 h | 120 g |
| `EASY_3_8_rods_B_PLA...` | H2S | PLA | 0.16 | 4 / 40 % | no brim | off | 1 h 15 | 27 g |

Leave the crank lying as it comes in, flat side down.

## 3. Then

(Long shaft without a hole down the middle: print `LONG_SHAFT_rod_hole_3.5_PETG...`: PETG, 0.16, 4 walls, 100 %, no brim, 50 min, then put the plug into the round plate **first**, and glue a 3 x 60 steel rod in from the tip until it stops against the plug. The older files have a 3.2 hole, too tight on these printers. Plugs: `PLUGS_ONLY_x4...`.
What the plug is: `docs/img/build/19_plug_only.png`.)

1. **Shafts:** long shaft on the end that says **FRONT**, short shaft on the other end. 3 screws each, **M3 x 10**, slowly: they cut their own
   thread. No heat inserts.
2. **Magnet:** one, in the hole in the rim at the rear end. One drop of super glue.
3. Pistons and rods: section 4. **Then** click the 8 rods onto the crank.
4. From there: `docs/BUILD_ALL_8.md`, part 3.

## 4. The click pistons (new 2026-12-30: use these, not the older pistons)

![click piston](click_piston.png)

No wrist pin, no screws, no plastic rings. Everything clicks in from a side you can reach.

| File in `PRINT_THIS_FIRST/` | Printer | Material | Layer | Walls / infill | Brim | Supports | Time | Weight |
|---|---|---|---|---|---|---|---|---|
| **test:** `CLICK_3_test_1_piston_PETG...` | H2C or H2S | PETG, same as the crank | 0.20 | 3 / 10 % | no brim | off | 20 min | 9 g |
| **test:** `CLICK_3_test_1_rod_PLA...` | H2S or H2C | PLA, same as the rods | 0.16 | 4 / 40 % | no brim | off | 10 min | 3 g |
| then: `CLICK_3a_8_pistons_PETG...` | same as the test | PETG | 0.20 | 3 / 10 % | no brim | off | 2 h 25 | 76 g |
| then: `CLICK_3b_8_rods_PLA...` | same as the test | PLA | 0.16 | 4 / 40 % | no brim | off | 1 h 10 | 27 g |

**Put one together:**
1. Push 2 bronze bushings into the **open side** of the little tower on the piston, one low, one high.
2. Slide a 3 mm rail through both.
3. A drop of oil on the bar inside the piston. Push the **small** end of the rod straight onto it: click.
4. The **big** end clicks onto the crank as before.

**Good:** the rail slides by itself, the rod swings by itself and does not come off when you pull gently.
16 bushings for the engine (the rods need none).
