# Controller board rev B (draft for the next order)

Made 2026-11-28. **A draft: do not order it yet.** Rev A (the 5 boards arriving 2026-11-30) has to
run engine #1 first, because anything it teaches us goes into rev B before it's ordered.

![Rev B top](../pcb/revB/img/board_top.png)

Files: `pcb/revB/` (KiCad board, Gerbers zip `v8_controller_revB_gerbers_JLCPCB.zip`, pictures).
Rebuild: `PCB_REV=B tools/pcb/build_pcb.sh`. Rev A's files in `pcb/` are untouched.

## What stays the same

Same size (90 x 70 mm), same 4 mounting holes, same 5 plugs in the same places with the same
pins, same ESP32 and driver sockets. So **the firmware, the leads and the printed parts don't
change**. A rev B board drops in where a rev A board was.

## What's different

| # | Change | Why |
|---|---|---|
| 1 | **Static-shock protection on the 3 wires that leave the board** (START, knob, hall): at each plug a capacitor to ground, then a 1 k resistor to the ESP32 pin. New parts: R9, R10, R11 (1 k), C6 (100 nF). | On rev A the START wire goes straight to an ESP32 pin. A static shock from a finger (several thousand volts) could damage it. Now a shock becomes about 12 V on the capacitor and only a few milliamps reach the pin. (Stress test E10.) |
| 2 | **J8 "BODY GND"**: a 2-pin plug that is just ground. A wire from it goes to the metal bodies of the knob and the START button. | A shock to the metal knob or button goes to ground instead of jumping to a signal wire. |
| 3 | **The big capacitor C1 sits next to the motor driver**: 7.8 mm away instead of 39.6 mm. | The driver wants its supply capacitor close. Rev A works at our low current; this is the proper place. (E13.) |
| 4 | **The 5 V regulator plugs straight in**: 5 holes marked EN, VIN, GND, GND, OUT. No more 3 little wires and foam tape. | Faster to build, nothing to wire wrong. |
| 5 | **Test pads** marked 12V, 5V, 3V3, GND. The meter probe tips sit in the holes. | The power check takes 10 seconds, every board, with the modules plugged in. |
| 6 | **Every part's value is printed where the part goes** (1k, 10k, 104, 1N5822...). | No more looking up "R3 = 10k" in a table. A helper can build it from the board alone. |
| 7 | **"MOTOR PLUG / 12V OFF FIRST"** printed by the motor plug. | Plugging the motor in with the power on kills the driver. (E16.) |

**Extra parts per board vs rev A:** 3 x 1 k resistor, 1 x 100 nF capacitor, 1 x 2-pin JST plug, a
5-pin strip of header pins for the regulator. All of them are in the kits you already have.

## Checks done on the design (computer only)

- Routed with our own router: every connection made, **0 design-rule errors, 0 unconnected pads**.
- Firmware pins against the board's wiring: **30 of 30 checks pass**
  (`python3.13 tools/simulate_engine.py --board-check B`).
- The hall pull-up and filter are electrically where rev A has them, so the timing is the same.

None of this is a test of a real board.

## Before rev B is ordered

- [ ] **Engine #1 runs on rev A** and tests T1 to T10 are done. Any fix goes into rev B.
      Especially T6: if the driver doesn't answer on rev A (fault 4 with 12 V on), the driver's
      data pin changes on rev B.
- [ ] **Regulator fit check on paper:** print `pcb/revB/revB_paper_test_1to1.pdf` at **100 % /
      "actual size"** (the board outline must measure 90 mm wide). Hold the real regulator over
      the 5 holes so its labels match EN, VIN, GND, GND, OUT. Tell me: do the pins line up with
      the holes, and does the regulator sit **inside the drawn square**? (I drew the square
      assuming the pin row is centred on the regulator; I couldn't check that against the maker's
      drawing.)
- [ ] **Decide how the 50 get built:** hand-soldered (about 1 hour each) or assembled by JLCPCB.
      For JLCPCB assembly I'd also make their parts list and placement files.
- [ ] Take "DRAFT" off the board text and put the date on.
- [ ] Order **5 first**, build one, run an engine on it. Then the 50.

## Still open (waiting on engine #1)

- The driver's data pin (pin 4 now; pin 5 is the other option), decided by test T6.
- Anything the first power-up on rev A shows.
