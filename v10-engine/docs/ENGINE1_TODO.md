# Engine #1: things to come back to

Checked off by hand as they get done. Claude keeps this list up to date.
**The short version, in build order with every print: `docs/ENGINE1_WHATS_LEFT.md`. The whole road to 50: `docs/ROADMAP_TO_50.md`.**

## Before the MOTOR drives the engine (hand-turning is fine without these)

- [ ] **Crankpin screws: all 8**, M3 x 8 until the head sits flat, snug, no force after that. The version 3 pins
      have a deeper pilot hole, so no drilling out (`docs/CRANK_REBUILD.md` step 5).
- [ ] **Wrist pins:** check all 4 are still centred (about 12 mm in from each side of the
      piston). Glue-lock any that walked (D91).

- [x] **Flash firmware 1.2.0** (done 2026-11-29: real ESP32 build OK, banner + fault 4 as expected) (`docs/FIRMWARE_INSTALL.md`): fault code on the START ring, motor current 400 mA,
      `current` command, `inputs` wiring check.
- [ ] **Firmware 1.4.0** (replaces 1.3.0; WiFi updates, D117, and the fixes of a hard test round): builds for the ESP32 (69.6 % of the slot), not uploaded yet. **Put it on before Test 1:** older versions go to sleep when the knob is turned, and hang when USB goes in before the 12 V. USB upload first, then work through "To check on the first real ESP32" in `docs/FIRMWARE_INSTALL.md` (size, update page, trial and rollback), and set each engine's `otapass`.
- [ ] **Wire it up** (`docs/WIRING_GUIDE.md`): 5 leads, Test 1 on USB only (`inputs`), Test 2 with 12 V and the belt off.
- [x] End web heat inserts (PETG, 475 F) done 2026-11-29.
- [ ] **Front shaft:** reprint P2F (it now has a centre hole) and glue a spare 3 x 60 steel rod into it
      with super glue, flush with the free end. The plain printed shaft will crack under belt tension (D98).
- [ ] **First power-up, direction check** (type `home`): the crank must turn the same way as in the video, and piston 1 must be at
      the top when it parks. The firmware cannot tell if a motor coil is plugged in backwards (it runs, but parks half
      a turn off). If it is wrong: type `dir` on the console. Steps: `docs/WIRING_GUIDE.md` Test 3.
- [ ] **Drag test T2** (string and coins on the hand knob), then set the motor current to 3x what it needs.
- [ ] Run tests T1 to T10 in `docs/STRESS_TEST.md` and write the numbers down.

- [ ] **Count your parts** against `docs/ENGINE1_PARTS_CHECK.md` (magnets: 44 needed, the first list said 20; rubber feet: 8).
- [ ] **Print the insert test piece** `NEXT_C2_insert_leadin_test...` and try it (`docs/HEAT_INSERTS.md`), before putting the inserts into the pan (the pan is printed, 2026-12-15).
- [ ] **Pulley spacer:** it prints with the new front shaft (same plate, 2 rings).

## Still to do on the build

- [x] Cylinder bank: 6 heat inserts in the top face (done)
- [ ] Rod marked "T": bushing too tight for the pin (maybe glue inside). Clean out or reprint
      before bank B.
- [ ] P1S repair (Z tensioner arrived; Bambu support not answered yet)
- [x] H2C working again (2026-12-08: an ASA order printed well overnight). Old note: every print clumps on the nozzle in layer 1-2 (right nozzle, SUNLU PETG HF and earlier PLA); the same file prints fine on the H2S. Check: nozzle type/size in the slicer vs the installed hotend, clean the nozzle fully, the error / HMS code; then Bambu support.
- [x] Sewing-machine oil arrived (2026-11-29). Reamer (3 mm H8) and Loctite 222 still on the way.
- [ ] Ream: rod "T" bushing and any tight piston pin hole. Loctite 222: test on a spare printed part with an insert first (wait a day, look for cracks).
- [x] Controller board #1 (rev A) = PRACTICE board: 1K in R8 (should be 100K), R7 hole filled. Do not use in an engine. Real build on board #2 (2026-12-01).
- [ ] Board #2 progress (2026-12-01): DONE R1, R3, R6, R7, R8, D1, D2, D3 (bevel tip, 725 F). Trim leftover resistor legs; check the 2 top-left joints for a bridge. C2 minus hole got filled: melt it and push the leg through at step 8. NEXT: C3 + C5 ("104"), C4 ("103"), then Q1, F1, sockets, headers, C1/C2, regulator, meter test.
- [x] Crankpins reprinted (M2e, D110): journal 6.0 mm, rod bearing slides on by hand and spins (2026-12-02).
- [ ] Board #2 (2026-12-03): C3, C4, C5, F1 (X16 200 PTC) done; legs trimmed. F1 leans over J1: stand it up. Later same day: Q1 (2N3904, found) and C1 (220uF 50V) done. C2 470uF 25V NOT FOUND yet (find or order). 2026-12-04: all 5 XH headers soldered (gaps toward the labels), J1 beep-tested, no short. NEXT: C2, regulator, sockets, meter test.
- [ ] Board #2 (2026-12-06/07): ESP32 pin strips soldered onto the ESP32, ESP32 sockets soldered (stack method). Meter checks passed (no shorts on 12V, 5V, 3V3). First 12 V test: motor didn't move, 5V pad = 0, 12V pad = 0.23 V; traced to **D1 dead** (12 V across it, joints fine). Old D1 removed. **NEXT:** clear the 2 D1 holes with the pump (load first, then button), new 1N5822 tested at 0.214, band at K, solder 2-3 s per leg; then 5V pad must read about 5 V. Steps: `docs/NEXT_SESSION.md`.
- [ ] The **driver (TMC2209)** is not in its sockets yet (its sockets are soldered on the board). If its pins are loose, solder them on like the ESP32's (photo to Claude first). Plug in with the adapter OUT of the wall, EN pin in the square EN hole, before the motor test.
- [ ] Leads still to make: **knob, START, hall** (3 of 5; power + motor done). Motor test works without them.
- [ ] **C2 (470uF 25V) left OFF board #2 for now** (2026-12-06): its + hole (square pad) stays plugged after pump and wick tries. Board is fine for the bench tests without it (C2 is extra smoothing on 5 V). Before the engine is finished: can in its C2 spot, - leg through the round hole, + leg in heat-shrink to the top of the 5V pad by the regulator. Rev B has 1.0 mm holes.
- [ ] **Crank rebuild with pin version 3** (D113, D114; steps: `docs/CRANK_REBUILD.md`). The 2026-12-04 crank (thin M2f pins, glue, paper, no rings, a snap between 90 and 180) is for looking at only: do not put it in the crankcase.
      1. Print gauge `NEXT_M2h_1_pin_gauge...` (17 min), find the number (rod on the fingers), tell Claude.
      2. Print `NEXT_M2h_2_crankpins_SIZE_<n>...` (4 pins + ring card, 20 min).
      3. Reprint 08-270 in PETG (`NEXT_M1f_segment270...`); other crank pieces only if their D-hole fails the gauge finger.
      4. Rebuild with rings and all 8 screws, no glue. Throw away the old pins and loose rings.
- [ ] Gauge 1-5 on the H2S (2026-12-06): the 686 falls off every finger. Print gauge 6-10 (`NEXT_M2h_1b_pin_gauge_6_to_10...`), same roll.
- [x] Gauge result (2026-12-06): size 5 (5.95). `fits.PRINT_PIN_D` set (D122). Print `NEXT_M2h_2_crankpins_SIZE_5...`.
- [ ] For the 50 (drawn, switched OFF, needs a test; D118, D119): no loose M06 rings. 5 become a 0.75 mm raised land on the crank piece (`RING_LAND`), the other 3 a thicker steel ring pressed into a pocket in the segment at the bench (`RING_POCKET`). Test pucks and the test steps: `docs/RING_LAND.md`. Print them after engine #1 turns.
- [ ] Soldering supplies: tip tinner paste, a chisel tip for the Yihua 926 (900M-T-2.4D), flux pen. The conical tip had gone black; re-tinned 2026-12-01.
- [x] Power lead made (2026-11-29): DC jack + 2-pin XH plug, reads +12.13 V at the plug (red = +). Joints still bare: tape them.
- [ ] For the other 4 leads: wire strippers (20-30 AWG), a no-clean flux pen, and ideally 63/37 rosin-core solder (the lead-free Sn99.3Cu0.7 needs 725 F and wets poorly).
- [x] 12 V adapter checked: +12 V, centre positive (2026-11-29). ESP32 pin strips are in the bag.
- [ ] Hall sensors arrived (DRV5033), keep bagged until the PCB (arrives 2026-11-30).
- [x] 6 x 3 mm magnets: in hand (bought 2026-11). One goes in the rear end web pocket before Test 3.

- [ ] **Open decision: ASA or PETG for the 50** (2026-12-14). Not PLA: it softens at ~55 C (hot truck / car in Las Vegas). Layer lines get primed and painted over either way. Test: print `NEXT_F2t_valve_cover_test` once in ASA and once in PETG, sand + prime + paint both (`docs/FINISH_PLAN.md`), compare side by side, then log the choice in DECISIONS.
- [x] Ordered 2026-12-14: alligator-clip test leads for the meter, a helping-hands stand.

## Fresh crank, rods and pistons (2026-12-15, your call)

The old crank / rods / pistons go in the trash (stuck parts, old pins). Salvage first: 8 x 686
bearings, the bronze bushings, wrist pins, screws, magnets. Reprint: M1 crank pieces in PETG, the
size-5 pins (PETG, H2S), M2 rods (PLA, 0.12), M3 pistons (PLA, 0.16, with the lock-screw holes:
16 x M3 x 8). Build with `docs/CRANK_REBUILD.md` from "assemble", skipping the gauge steps.

## Next up (2026-12-27): `docs/BUILD_ALL_8.md`

- [ ] 1 test piston from the new file: bushing drops halfway in, wrist pin slides through. Then the other 7.
- [ ] Ream the 16 rail holes (valley beam 8, Head A 4, Head B 4) with the **short tungsten 3.0 mm** reamer or a 3 mm drill bit in your fingers, **not** the long steel one (D129).
- [ ] Print `NEXT_M1d_front_shaft_steel_core` and glue a 3 x 60 rod in, before the crank goes in the case.
- [ ] Crank with bare rods, then pistons, case, beam, end plates, Bank A, Bank B, rails, heads. 2 turns by hand.
- [ ] Stage C plates changed today (D128): don't print any older copy of F2, F2t, F4, F5 or F6.

## Controller board rev B

- [x] 2026-12-15: rev B sent to JLCPCB (5 boards, 2 assembled, $10 parts-selection service paid, BOM + CPL + assembly note uploaded).
- [x] 2026-12-17: JLCPCB matched C1 ERA50V220M10X13, C2 ERA25V470M8X12, C3/C5/C6 178MU0002, C4 178MU0008, F1 H30-200 (2 A 30 V, 5.1 mm), R* MF0207FTE52, U3/U3B PM254-1-08-Z-8.5: all checked OK. D2, D3, Q1 were missing from their list: asked them by reply (sent 2026-12-17). Pay only after D2 (P6KE18A, not CA), D3, Q1 are confirmed.
- [x] 2026-12-21: matching finished, parts-selection order XZ2026121601942 is in the cart. All 18 parts matched and checked (D2 P6KE18A C151208, D3 1N5817 C2935162, Q1 2N3904 C54426189, U4 K7805M-1000R3 C5369649).
- [x] 2026-12-22: rev B **ordered and paid** (5 boards, 2 assembled, UPS Express Saver DDP, $91.67 shown at checkout before any tax).
- [x] 2026-12-27: JLCPCB says the boards are packed and waiting for UPS pickup. Placement picture seen 2026-12-27, after they were packed: titled "Corrected Part Placement", but **D1 (+ at the K end) and J3 HALL (slots at the bottom) are still drawn turned round**; D2, D3, C1, C2, Q1, U4, J1, J2, J6, J7, J8 are right; U1/U1B are drawn beside their holes (through-hole parts, they can only be soldered in the holes). Not known if they fixed it by hand.
- [ ] **On arrival: follow `docs/BOARD_DAY.md`** (photos, look, meter with no power, then power).
- [ ] **On arrival, BEFORE any power** (photo of each assembled board to Claude): D1 band on the right, at K; D2 and D3 bands at BAND; C1 and C2 stripe on the white half; J3 HALL slots at the SLOTS line like J6; U1/U1B in their holes; U4 in its box; U2 and the 4 test holes empty.
- [ ] When the boards arrive: meter check with empty sockets first (12V hole 11 to 12.5, 5V hole 4.9 to 5.1). U4's pin order was only confirmed from Mornsun's datasheet; the fitted part is YLPTEC's.
- [ ] (old) Their part picks arrive by email in 1-2 business days: screenshot to Claude **before paying for the boards** (check D2 = P6KE18A not CA, C1 50 V, F1 >= 30 V, U4 5 V pin order, female sockets).
- [x] TMC2209: the one in hand already has its pins soldered (2026-12-15); no new driver needed.
- [ ] Keep the DC jack **with the thread and nut** (MEETOOT, 11 mm) for the controls box. A moulded jack on a cable without a thread can't be fixed in the box (D129). A cable jack is fine for the bench.

- [ ] Board #2's fuse F1 is a 16 V kit part (X16 200). Fine on 12 V for engine #1; the 50 get the 72 V RXEF200 from the BOM.
- [ ] Checked 2026-12-04 against the board file: all 5 XH headers on board #2 face the right way (slotted wall = the side with the notches in the outline).

- [ ] Print `pcb/revB/revB_paper_test_1to1.pdf` at 100 % and hold the real regulator over its 5 holes (`docs/PCB_REV_B.md`).
- [ ] Write down anything odd about rev A during soldering and the first power-up: it gets fixed in rev B.

## Paperwork (Claude)

- [x] `docs/BOM.md` brought up to date (no LED strip, level shifter or perfboard; D24V25F5; unlit rocker;
      controller PCB; brass name plate not numbered; brand bearings, Ruthex inserts; 102 screws).
- [x] Every part and plate rebuilt from the current design (2026-11-29); `tools/refresh_print_files.py`
      keeps the `PRINT_THIS_FIRST/NEXT_...` files current from now on.
