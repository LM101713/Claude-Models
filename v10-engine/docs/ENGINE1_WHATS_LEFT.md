# Engine #1: everything that's left (updated 2026-12-29)

One list, in the order the engine comes together. Three stages:
**A** the crank turns by hand, **B** the motor turns the engine, **C** it looks like a finished engine.

✅ = done (you told Claude) · ❓ = **check and tell Claude** (not sure if done) · ⬜ = to do

## Printers

| Printer | Use it for |
|---|---|
| **H2S** | the main printer: everything big, and the **crankpins** (they must match the gauge, which was printed on the H2S) |
| **A1 mini** | **not used any more** (2026-12-30). Where a table below says A1 mini, use the H2S or H2C with the same settings |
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
| ✅ | Oil pan printed (2026-12-15). **Don't print it again** | stage B says how to get it ready |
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

> **The board from the factory is here?** Do **`docs/BOARD_DAY.md`** first. Then the lines about D1, C2 and the driver's pins in this
> table are only for the old board #2: skip them.

| | What |
|---|---|
| ✅ | Board #2 soldered except D1 and C2; ESP32 pins + sockets; meter checks passed |
| ✅ | Firmware 1.2.0 on the ESP32; power lead; motor lead |
| ⬜ | **New D1** (1N5822, test it first, band at K). Then the 5V pad must read about 5 V |
| ⬜ | **Driver (TMC2209) pins:** solder its 2 strips of 8 (photo to Claude first), plug it in, EN in the square hole |
| ⬜ | **Motor test** (motor alone, no belt): turns slowly about 6 s, then stops |
| ⬜ | **Firmware 1.4.0** on the ESP32 (`docs/FIRMWARE_INSTALL.md`), after the motor test, before the knob gets used: 1.2.0 goes to sleep when you turn it |
| ⬜ | **Leads:** knob, START, hall sensor |
| ⬜ | **Test 1** (`inputs`: knob, START, magnet) |
| ⬜ | C2 (470 µF): try the square hole again with the pump, the right way. Not needed for the tests |

**Mechanical, in this order**

1. **Oil pan** (it's already printed). Get it ready:
   - Heat inserts: **8** on the two long outer sides (for the stand) and the **4 corner holes** underneath (for the
     floor panel). **Leave the 2 middle holes underneath empty**, the plastic is too thin there. Try your iron on
     the test piece `NEXT_C2...` first.
   - Cut off any loose strings inside the two ends.
   - **Open the small slot** to 7 x 12 mm, like the picture. The white plug of the hall lead has to go through it.

   ![slot](img/build/52_hall_slot.png)
2. **Motor into the pan:** 4 screws, each with a **washer** (M3, 7 mm wide). Just snug, not hard. The motor's cable comes
   out at the **side**, not at the top.
3. **Engine upside down** on the two heads, on a towel (valve covers and intake not on yet).
   **Hall sensor** into its pocket under the rear, **flat face toward the crank**, a bit of tape. Its plug goes
   through the slot in the pan.
4. **Test it now:** Test 1 (`inputs`) with a magnet, `docs/WIRING_GUIDE.md`. After this you can't reach the sensor.
5. **Pan on:** 4 screws.
6. **Pulleys and belt:** `docs/ASSEMBLY.md` E3. **Push the motor right up first**, or the belt is too short.
7. **Board onto the floor panel**, USB end toward the **back** of the engine. Put a printed **spacer**
   (`BOARD_SPACERS_x5`) on each of the 4 posts first, then the board, then 4 screws **M3 x 16**. The wires under the driver need that room. All leads come up through the hole in the
   floor panel, then plug in.
8. **Test 3** with the engine standing on **two blocks or thick books**, because the wires come out at the bottom. Type `home`: the
   motor turns the engine, the right way round, and it stops with piston 1 at the top.
9. Drag test T2 (string and coins), then set the motor current. **Never above `current 450`** with this PLA pan.

**Prints for stage B**

| File (`PRINT_THIS_FIRST/`) | What | Printer | Material | Layer | Walls / infill | Brim | Time |
|---|---|---|---|---|---|---|---|
| `NEXT_M1d_front_shaft_steel_core...` | front shaft + plug + 2 pulley spacer rings | A1 mini or H2S | PETG | 0.16 | 4 / 100 % | no brim | 50 min |
| `NEXT_C2_insert_leadin_test...` | heat-insert test piece (**before the pan**) | A1 mini or H2S | PLA | 0.20 | 2 / 10 % | no brim | 20 min |
| `BOARD_SPACERS_x5...` | 4 spacers under the board + 1 spare | H2S or H2C | PLA | 0.20 | 4 / 100 % | no brim | about 10 min |
| `NEXT_F8b_pan_floor_panel...` (**new file 2026-12-28**, now with a hole for the wires) | floor panel (219 mm) | **H2S** | PLA | 0.28 | 3 / 15 % | no brim | 1 h 40 |

Stage B printing: about **3 hours**.

---

## Stage C: it looks like a finished engine

**Material for engine #1's outside parts: your call.** PLA is quicker and fine for a painted sample.
ASA is what the 50 get (H2S only, never the A1 mini). Claude's advice: **PLA now**, check every fit
and the look, then ASA for the 50.

These files are in **`stl/plates/`** (not `PRINT_THIS_FIRST`).

> **New files 2026-12-28.** All of these were checked again and most were fixed (D126, D128, D129): a plug that was
> missing, a box too small for the START button, a damper that would have jammed. **Throw away older copies.**
>
> **Wait before you print stage C.** There is a much better-looking set now (intake, headers with plug wires, front, covers). Look at
> the pictures and pick in **`v2/looks/CHOOSE.md`** first, so you don't print this twice.
>
> **Claude's advice: the easy version, `v2/looks/easy/EASY.md`** (35 pieces, 16 screws, no paint). It replaces every plate below except
> `F10` and `F11`.

| Plate | What | Printer | Layer | Walls / infill | Brim | Supports | Time |
|---|---|---|---|---|---|---|---|
| `F2_covers_boots_tb` | 2 valve covers, 2 oil caps, throttle body | H2S | 0.20 | 3 / 15 % | no brim | **yes, tree, on the throttle body only** | 5 h 40 |
| `F2b_boots` | 8 plug boots, **clear / natural PETG** | A1 mini or H2S | 0.16 | 2 / **0 %** | outer brim only, 3 mm width, 0.2 mm brim-object gap | none | 1 h 50 |
| `F3_primaries` | 8 header pipes (standing: watch the first hour, a pipe that comes loose falls over) | H2S | 0.16 | 4 / 15 % | outer brim only, 8 mm width, 0.2 mm brim-object gap | none | 9 h 40 |
| `F3b_header_plates` | 2 header flange plates | H2S | 0.20 | 3 / 20 % | no brim | none | 1 h 10 |
| `F4_collectors` | 2 collectors (211 mm tall: **not** the A1 mini) | H2S | 0.16 | 3 / 10 % | no brim | none | 4 h 25 |
| `F5_intake_lid` | intake lid (**open side down** now) | H2S | 0.20 | 3 / 15 % | no brim | **yes: tree, hidden inside** | 5 h 50 |
| `F6_intake_base` | intake base | H2S | 0.20 | 3 / 15 % | no brim | **yes: tree, hidden underside** | 3 h |
| `F8_bell_damper` | bellhousing + damper | H2S | 0.20 | 3 / 15 % (damper: 4 / 25 %) | no brim | none | 2 h 40 |
| `F9_front` | front cover, accessory module, alternator | H2S | 0.20 | 3 / 15 % | no brim | **yes, on the accessory module only** | 4 h 25 |
| `F10_stand_plate` | stand plate (300 x 240 mm) | **H2S** | 0.20 | 4 / 15 % | no brim | none | 6 h 20 |
| `F11_brackets_plinth` | 4 brackets + controls plinth | H2S | 0.20 | brackets 4 / 40 %, plinth 3 / 15 % | no brim | none | 3 h 05 |

Optional: `PRINT_THIS_FIRST/NEXT_F2t_valve_cover_test...` (1 valve cover + 1 oil cap, 2 h) is a
look test for the 50's metal covers. For engine #1, `F2` already has both covers: skip F2t.

Stage C printing: about **48 hours** on the H2S (a bit less if the A1 mini does the boots).

**Supports on F2, F5, F6 and F9** (tree, auto), only for the parts named in the table. Everything else: supports
**off**. To do it for one part: click the part, **Objects**, then **Support**.

**Try these fits before the long prints** (2 minutes): push the coupon **T11d** (the short 14 mm peg) into each of the
4 pipe holes on the side of Head A and Head B. Firm by hand = good. Needs a hammer = tell Claude before printing F3.
Same with the plug boots: print **1**, try it in Head A, then the other 7.

Then: rubber feet, the finish (sanding, primer, paint: `docs/FINISH_PLAN.md`), and the photos and
video for the buyer.

---

## To buy (your parents order; Claude never orders anything)

| What | Why | Status |
|---|---|---|
| Rubber feet, 20 mm round, stick-on, 8 | under the stand | ⬜ not bought |
| **4 washers M3**, 7 mm wide, 0.5 mm thick (a hardware store has them) | under the 4 motor screws, or the heads sink into the plastic | ⬜ new |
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
| B | 3 h |
| C | 48 h |
| **All** | **about 51 hours**, mostly on the H2S |
