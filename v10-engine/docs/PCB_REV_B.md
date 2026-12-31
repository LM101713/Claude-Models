# Controller board rev B

Made 2026-11-28, order files added 2026-12-15 (D123). **Not ordered, never built.**
To order it factory-soldered: `docs/PCB_ORDER_CHECKLIST.md`. The first plan was to run engine #1
on rev A before ordering rev B; hand-soldering rev A got stuck, so a small first order (2 soldered
boards) now does that job.

![Rev B top](../pcb/revB/img/board_top.png)

Files: `pcb/revB/` (KiCad board, Gerbers zip `v8_controller_revB_gerbers_JLCPCB.zip`, pictures).
Rebuild: `PCB_REV=B tools/pcb/build_pcb.sh`. Rev A's files in `pcb/` are untouched.

> **STOP: don't push the TMC2209 into its sockets (found 2026-12-30, D135).** The board has the driver's two rows **mirrored**.
> A normal TMC2209 (pins on the chip side) burns out in it, whichever way round. Fix first: see D135 in `docs/DECISIONS.md`.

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
| 8 | **The fuse F1 has room.** It is drawn at the size of the real part (RXEF200: 9.4 x 3.0 mm, legs 5.1 mm apart) and moved 3 mm to the left: 4.3 mm of free board to the 12V IN plug. | On board #2 the fuse leaned over the plug's place and had to be bent upright. The old outline was for a smaller part. |
| 9 | **Each white plug shows which way round it goes**: a thick white line on the side where the plug's 2 slots go, and the word **SLOTS** next to it. Both stay visible with the plug soldered in. | On board #2 this had to be asked for every plug. Turned the wrong way, a plug swaps its wires (on 12V IN: plus and minus). |
| 10 | **C2 has bigger holes** (1.0 mm, were 0.8; pads 1.9 mm, 1.6 mm apart). C1 already had 1.0 mm holes and 3.0 mm between its pads. The nearest other part's pad is 5.6 mm from C2 and 5.9 mm from C1. | C2's minus hole caught a drop of solder on board #2. A bigger hole is easier to clear and to push the leg through. |
| 11 | **More printed on the board:** the cans say **220uF 50V** and **470uF 25V**, the transistor says **2N3904** and **FLAT** on its flat side, every diode says **BAND** at the end where the stripe goes, the fuse says **RXEF200 2A**. All text is at least 0.8 mm high. | The same questions came up on board #2. |
| 12 | **U4: a second place for the 5 V regulator**, inside the Pololu's square: 3 holes IN, GND, OUT for a K7805-1000R3 type module. Fit **one** of the two, never both. | The factory stocks this module and can solder it. They don't stock the Pololu. With U4 the factory solders every part. (D123) |

**Parts list:** the fuse must be the **RXEF200** (2 A, 72 V) or another 2 A resettable fuse rated
**30 V or more**. The hobby-kit fuse used on board #2 ("X16 200") is only rated 16 V: enough for
engine #1 on a 12 V adapter, too little margin for a product.

**Extra parts per board vs rev A:** 3 x 1 k resistor, 1 x 100 nF capacitor, 1 x 2-pin JST plug, a
5-pin strip of header pins for the regulator. All of them are in the kits you already have.

## Checks done on the design (computer only)

- Routed with our own router: every connection made, **0 design-rule errors, 0 unconnected pads**,
  no silkscreen warnings (re-run 2026-12-15 after change 12).
- Firmware pins against the board's wiring: **30 of 30 checks pass**
  (`python3.13 tools/simulate_engine.py --board-check B`).
- The hall pull-up and filter are electrically where rev A has them, so the timing is the same.

None of this is a test of a real board.

## Before rev B is ordered

- [ ] **Engine #1 runs on rev A** and tests T1 to T10 are done. Any fix goes into rev B.
      Especially T6: if the driver doesn't answer on rev A (fault 4 with 12 V on), the driver's
      data pin changes on rev B.
- [ ] **Fuse and plug check on the same paper:** lay the real fuse and a white plug on their outlines.
      The fuse must sit inside its box with clear paper between it and the 12V IN plug.
- [ ] **Regulator fit check on paper** (only if the Pololu is used; not needed with U4)**:** print `pcb/revB/revB_paper_test_1to1.pdf` at **100 % /
      "actual size"** (the board outline must measure 90 mm wide). Hold the real regulator over
      the 5 holes so its labels match EN, VIN, GND, GND, OUT. Tell me: do the pins line up with
      the holes, and does the regulator sit **inside the drawn square**? (I drew the square
      assuming the pin row is centred on the regulator; I couldn't check that against the maker's
      drawing.)
- [x] Factory parts list and placement files: `pcb/revB/order/` (`tools/pcb/order_files.py`).
- [x] "DRAFT" is off the board text; it says 2026-12.
- [ ] Order **5 boards, 2 of them soldered** (`docs/PCB_ORDER_CHECKLIST.md`), run an engine on one. Then the 50.

## Still open (waiting on engine #1)

- The driver's data pin (pin 4 now; pin 5 is the other option), decided by test T6.
- **The little trimmer screw on each driver module.** It only counts while the driver has no settings: with firmware 1.4.0
  for up to 0.1 s after a supply dip. As it comes from the factory it then asks for about twice our 0.4 A (not measured). Turned
  to about 0.55 V (measured from the screw to GND, 12 V on, motor unplugged) it would ask for 0.4 A too. Not tried yet:
  try it on engine #1's module first, then do it on every module at assembly.
- **A 100 nF capacitor right at the hall sensor** (legs 1 and 2). TI asks for one and the board has none on that plug's 3.3 V.
  Firmware 1.4.0 ignores spikes under 1 ms, so it may not be needed: decide after engine #1 has run, before the 50 hall leads.
- **Before the boards for the 50 are ordered: corner holes 3.7 mm instead of 3.2 mm** (D131). The printed board tray of the new design
  shrinks a little, the board doesn't; with 3.2 mm the 4 screws can miss their inserts. Nothing else on the board changes for it.
- Anything the first power-up on rev A shows.
