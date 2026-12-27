# Engine #1: everything that's left (2026-12-07)

One list, in the order the engine comes together. Three stages:
**A** the crank turns by hand, **B** the motor turns the engine, **C** it looks like a finished engine.

✅ = done (you told Claude) · ❓ = **check and tell Claude** (not sure if done) · ⬜ = to do

## Printers

| Printer | Use it for |
|---|---|
| **H2S** | the main printer: everything big, and the **crankpins** (they must match the gauge, which was printed on the H2S) |
| **A1 mini** | small parts only, **PLA or PETG only** (it's open: no ASA). Bed 180 x 180, max 180 tall |
| **H2C** | ✅ working again (2026-12-08: an ASA print came out well). Same jobs as the H2S |
| **P1S** | broken: nothing until it's fixed |

Every brim below is written the same way: **outer brim only, width, 0.2 mm brim-object gap**, or **no brim**.
Times are slicer estimates: the real print can be about 20 % shorter or longer.

---

## Stage A: the crank turns by hand

| | What | Where to look |
|---|---|---|
| ✅ | Crank pieces, rods, pistons, crankcase, banks, heads, valley beam, end plates printed (PLA; end webs PETG) | |
| ✅ | End-web heat inserts, bank top inserts | |
| ✅ | Gauge (fingers 1-5 and 6-10) printed; size = **5** | `docs/CRANK_REBUILD.md` |
| ❓ | **Crankpins size 5** printed? (file sent 2026-12-06) | |
| ❓ | **08-270 test:** finger 5's end pushed into both D-holes: firm and no crack? If loose or cracked, reprint it | |
| ⬜ | **Build it with all 8 pistons: crank, pistons, case, banks, heads** | **`docs/BUILD_ALL_8.md`** |
| ⬜ | Wrist pins: all 8 still centred (about 12 mm in from each side) | `docs/ENGINE1_TODO.md` |
| ⬜ | Rod marked "T": bushing too tight. Ream it (3 mm reamer: ❓ did it arrive?) or reprint the rod | |
| ⬜ | Hall **magnet** glued into the rim pocket of **both** end webs (1 drop of super glue) | `docs/ASSEMBLY.md` |
| ❓ | Crank into the crankcase, banks, rails, heads: **turn it 2 full turns by hand**, smooth, nothing hits | `docs/ASSEMBLY.md` stages C-D |

**Prints for stage A**

| File (`PRINT_THIS_FIRST/`) | Printer | Material | Layer | Walls / infill | Brim | Time |
|---|---|---|---|---|---|---|
| `NEXT_M2h_2_crankpins_SIZE_5...` (if not printed yet) | **H2S**, same roll as the gauge | PETG | 0.16 | 4 / 100 % | outer brim only, 3 mm width, 0.2 mm brim-object gap | 20 min |
| `NEXT_M1f_segment270...` (**only** if 08-270 fails the finger test) | A1 mini or H2S | PETG | 0.16 | 5 / 40 % | no brim | 1 h 45 |
| `NEXT_M1c_crank_webs...` (**only** the pieces whose D-hole fails; delete the rest) | A1 mini or H2S | PETG | 0.16 | 5 / 40 % | no brim | up to 4 h 10 |

---

## Stage B: the motor turns the engine

**Board and wires** (steps: `docs/NEXT_SESSION.md`, `docs/MAKING_LEADS.md`)

| | What |
|---|---|
| ✅ | Board #2 soldered except D1 and C2; ESP32 pins + sockets; meter checks passed |
| ✅ | Firmware 1.2.0 on the ESP32; power lead; motor lead |
| ⬜ | **New D1** (1N5822, test it first, band at K). Then the 5V pad must read about 5 V |
| ⬜ | **Driver (TMC2209) pins:** solder its 2 strips of 8 (photo to Claude first), plug it in, EN in the square hole |
| ⬜ | **Motor test** (motor alone, no belt): turns slowly about 6 s, then stops |
| ⬜ | **Leads:** knob, START, hall sensor |
| ⬜ | **Test 1** (`inputs`: knob, START, magnet) |
| ⬜ | C2 (470 µF): try the square hole again with the pump, the right way. Not needed for the tests |

**Mechanical**

| | What |
|---|---|
| ⬜ | Front shaft: print it, glue a 3 x 60 steel rod into its centre hole (super glue, flush with the free end) |
| ⬜ | Heat-insert test piece first, **then** the oil pan (the test decides if the pan's insert holes need a change) |
| ⬜ | Oil pan + floor panel; board and motor mounted in the pan |
| ⬜ | Hall sensor into its pocket under the rear of the crankcase floor, **flat face up** |
| ⬜ | Pulleys, belt, **Test 3**: the engine turns by itself, the right way round, piston 1 at the top when it parks |
| ⬜ | Drag test T2 (string and coins), then set the motor current |

**Prints for stage B**

| File (`PRINT_THIS_FIRST/`) | What | Printer | Material | Layer | Walls / infill | Brim | Time |
|---|---|---|---|---|---|---|---|
| `NEXT_M1d_front_shaft_steel_core...` | front shaft + plug + 2 pulley spacer rings | A1 mini or H2S | PETG | 0.16 | 4 / 100 % | no brim | 50 min |
| `NEXT_C2_insert_leadin_test...` | heat-insert test piece (**before the pan**) | A1 mini or H2S | PLA | 0.20 | 2 / 10 % | no brim | 20 min |
| `NEXT_F7_oil_pan...` | oil pan (236 mm: too big for the A1 mini) | **H2S** | PLA | 0.20 | 4 / 15 % | no brim | 9 h 20 |
| `NEXT_F8b_pan_floor_panel...` | floor panel (219 mm) | **H2S** | PLA | 0.28 | 3 / 15 % | no brim | 1 h 40 |

Stage B printing: about **12 hours**.

---

## Stage C: it looks like a finished engine

**Material for engine #1's outside parts: your call.** PLA is quicker and fine for a painted sample.
ASA is what the 50 get (H2S only, never the A1 mini). Claude's advice: **PLA now**, check every fit
and the look, then ASA for the 50.

These files are in **`stl/plates/`** (not `PRINT_THIS_FIRST`).

> **New files 2026-12-27.** `F2`, `F4`, `F5`, `F6` (and `F2t`) were fixed: the old ones would have printed badly
> or been hard to put together (D126, D128). **Throw away older copies.**

| Plate | What | Printer | Layer | Walls / infill | Brim | Supports | Time |
|---|---|---|---|---|---|---|---|
| `F2_covers_boots_tb` | 2 valve covers, 2 oil caps, throttle body | H2S | 0.20 | 3 / 15 % | no brim | **yes, tree, on the throttle body only** | 5 h 25 |
| `F2b_boots` | 8 plug boots, **clear / natural PETG** | A1 mini or H2S | 0.16 | 2 / **0 %** | outer brim only, 3 mm width, 0.2 mm brim-object gap | none | 1 h 50 |
| `F3_primaries` | 8 header pipes (standing) | H2S | 0.16 | 4 / 15 % | outer brim only, 5 mm width, 0.2 mm brim-object gap | none | 9 h 40 |
| `F3b_header_plates` | 2 header flange plates | H2S | 0.20 | 3 / 20 % | no brim | none | 1 h 10 |
| `F4_collectors` | 2 collectors (211 mm tall: **not** the A1 mini) | H2S | 0.16 | 3 / 10 % | no brim | none | 4 h 25 |
| `F5_intake_lid` | intake lid (**open side down** now) | H2S | 0.20 | 3 / 15 % | no brim | **yes: tree, hidden inside** | 5 h 45 |
| `F6_intake_base` | intake base | H2S | 0.20 | 3 / 15 % | no brim | **yes: tree, hidden underside** | 3 h |
| `F8_bell_damper` | bellhousing + damper | H2S | 0.20 | 3 / 15 % (damper: 4 / 25 %) | no brim | none | 2 h 40 |
| `F9_front` | front cover, accessory module, alternator | H2S | 0.20 | 3 / 15 % | no brim | **yes, on the accessory module only** | 3 h 35 |
| `F10_stand_plate` | stand plate (300 x 240 mm) | **H2S** | 0.20 | 4 / 15 % | no brim | none | 6 h 25 |
| `F11_brackets_plinth` | 4 brackets + controls plinth | H2S | 0.20 | brackets 4 / 40 %, plinth 3 / 15 % | no brim | none | 2 h 50 |

Optional: `PRINT_THIS_FIRST/NEXT_F2t_valve_cover_test...` (1 valve cover + 1 oil cap, 2 h) is a
look test for the 50's metal covers. For engine #1, `F2` already has both covers: skip F2t.

Stage C printing: about **47 hours** on the H2S (a bit less if the A1 mini does the boots).

**Supports on F2, F5, F6 and F9** (tree, auto), only for the parts named in the table. Everything else: supports
**off**. To do it for one part: click the part, **Objects**, then **Support**.

**Try these fits before the long prints** (2 minutes): push the coupon **T11d** (the short 14 mm peg) into each of the
4 pipe holes on the side of Head A and Head B. Firm by hand = good. Needs a hammer = tell Claude before printing F3.

Then: rubber feet, the finish (sanding, primer, paint: `docs/FINISH_PLAN.md`), and the photos and
video for Scott.

---

## To buy (your parents order; Claude never orders anything)

| What | Why | Status |
|---|---|---|
| Rubber feet, 20 mm round, stick-on, 8 | under the stand | ⬜ not bought |
| 6 x 3 mm magnets: **44** in total | covers, intake, front cover, bellhousing, 2 hall magnets | ❓ count them: the first list only had 20 |
| 3 mm H8 hand reamer | rod "T" bushing, tight piston pin holes | ❓ did it arrive? |
| Clear / natural PETG (a little) | the 8 plug boots | ⬜ only for stage C |
| JST XH: 3-slot plugs x2, 4-slot x1, pre-crimped wires | knob, hall, START leads | ❓ check the kit first |
| Tip tinner paste; 63/37 rosin-core solder (optional, much easier to use) | soldering | ⬜ optional |
| Primer, sandpaper 220 + 400, paint, clear coat | the finish | ⬜ stage C |

Already in hand (from your messages): Loctite 222, sewing-machine oil, 1N5822 and 1N5817 spares,
15 x 470 µF caps, desoldering pump, flux, chisel tip, 3 x 60 steel rods.

## Total printing left

| Stage | About |
|---|---|
| A | 20 min (more only if crank pieces fail the finger test) |
| B | 12 h |
| C | 47 h |
| **All** | **about 59 hours**, mostly on the H2S |
