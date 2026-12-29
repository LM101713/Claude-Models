# Handoff: 50 x V8 display engine order (for the cost / schedule / tracker assistant)

Written 2026-12-06 from the project files. "unknown" = not worked out yet. Nothing here is
production-ready: one prototype engine is being built and has not run yet.

Your scope: cost and profit math, the print schedule across the printers, and the order tracker.
Not your scope: the parts search and the PCB design (already done; ask before changing either).

Source files, if you are given them: `docs/BOM.md` (parts, prices, print hours and grams),
`docs/PRODUCTION_PLAN_50.md` (who does what, phases), `docs/DECISIONS.md` (why things are the
way they are), `docs/ENGINE1_TODO.md` (prototype progress).
**Do not use `docs/PRODUCTION_PLAN.md`:** it still has numbers from an earlier V10 design
(10 cylinders, 129 h, 3.06 kg). Use the BOM numbers below.

---

## 1. The order

| Item | Value |
|---|---|
| Buyer | the name is in the parents' papers |
| Quantity | 50 engines |
| Price per engine | $12,500 |
| Order total | $625,000 at $12,500 each |
| Deadline | unknown |
| Deposit | none paid. Plan: deposit only after the buyer approves a finished sample engine |
| Payment terms | unknown |
| Signed so far | nothing. A written agreement (price, deposit, what "finished" means, delivery, warranty) is still a to-do |
| Seller on paper | unknown. A parent or a family business has to be the seller |
| Scope of the order | engines only (D65). No clear display cover (offered as an extra). Closed engine, no cut-away windows (D112) |
| Open questions for the buyer | colours (satin black block + silver heads, or his colours); name on the covers; text on the brass plate; whether there is WiFi where the engines will sit (for firmware updates); delivery in batches or all at once |

## 2. Engine spec

| Item | Value |
|---|---|
| What it is | motorised display model of a NASCAR-style pushrod V8, 90 deg V, cross-plane crank |
| Cylinders | 8 (pistons 44 mm, stroke 26 mm, cylinder spacing 50 mm) |
| Size | crankcase 217 mm long; oil pan 237 x 166 mm; stand plate 300 x 240 mm. Full height and weight: unknown |
| Printed material (the 50) | ASA, 0.4 mm nozzle (all printed parts) |
| Printed material (prototype #1) | PLA and PETG |
| Finish | sanded, primed and painted (planned to go to a paint shop). Not started |
| Base | walnut base + brass name plate, made in the family shop. Plates are NOT numbered (D66) |
| Motor's job | one NEMA 17 stepper turns the crank through a 3:1 GT2 belt. The crank moves all 8 pistons on their con-rods. Crank speed 20-120 RPM on a knob; soft start and stop; it finds its position by itself within the first turn (hall sensor + magnet) |
| Lights | only the LED ring in the START button (shows status and fault codes). No LED strips in the current BOM |
| Sound | none (D9) |
| Power | 12 V 2 A wall adapter, ~2 W running |
| Controls | rocker power switch, speed knob, START button, all on a small plinth at the front-right of the stand |
| Firmware updates | over WiFi in an update mode (firmware 1.3.0 and newer, WiFi off in normal use) or by USB |

Printed parts per engine: 70. Machined steel parts: 23. Bought parts: about 30 line items,
including 104 M3 x 8 screws, 76 heat-set inserts and 44 magnets. (The 50 are being redesigned in `v2/`: these counts will change.
**Do not order from this list before the v2 list is out.**)

## 3. Parts list (BOM), per engine

Prices are typical 2026 USD estimates from `docs/BOM.md`, **not quotes**. "x50" = price each
when buying for 50 engines. Supplier: "any" means a generic part, buy from any shop that matches
the exact spec. **Lead times: unknown for every part** (none checked yet).

### 3a. Machined steel parts (send drawings + STEP files to a CNC shop)

| Part | Qty | Supplier | Each x1 | Each x50 | Lead time |
|---|---|---|---|---|---|
| M01 crankpin, stainless | 4 | JLCCNC or a local machine shop (no quote yet) | $45.00 | $9.00 | unknown |
| M02 main shaft, front + rear | 2 | same | $35.00 | $8.00 | unknown |
| M03 guide rail 3 x 57 mm (cut from 3 mm h6 rod) | 8 | same | $0.80 | $0.50 | unknown |
| M04 pulley spacer | 1 | same | $8.00 | $1.50 | unknown |
| M06 bearing spacer ring 6 x 7.5 x 0.75 | 8 | same | $3.00 | $0.40 | unknown |
| **Total per engine** | | | **$288.40** | **$60.70** | |

Option, switched off (D118, D119): if tests pass, the 8 M06 rings become 3 thicker rings (M06P,
2.23 mm) pressed in. Cost change: unknown.

### 3b. Bought parts

| ID | Part | Qty | Supplier | Each x1 | Each x50 | Lead time |
|---|---|---|---|---|---|---|
| H1 | 608ZZ bearing (brand: SKF / NSK / FAG class) | 2 | any | $0.80 | $0.35 | unknown |
| H2 | 686ZZ bearing, same brand | 8 | any | $0.90 | $0.40 | unknown |
| H3 | bronze bushing 3x5x4 | 24 | any | $0.20 | $0.08 | unknown |
| H4 | wrist pin 3 x 20, stainless, **h8 or h6, not m6** (m6 drags in the bushing, D129) | 8 | any | $0.15 | $0.06 | unknown |
| H5 | heat-set insert M3 x 5.7 | 76 | Ruthex or equal | $0.08 | $0.03 | unknown |
| H6 | M3 x 8 socket head screw, A2 | 104 | any | $0.06 | $0.03 | unknown |
| H7 | magnet 6 x 3 N52 | 44 | any | $0.10 | $0.05 | unknown |
| H8 | GT2 pulley 60T, 8 mm bore | 1 | any | $6.00 | $4.00 | unknown |
| H9 | GT2 pulley 20T, 5 mm bore | 1 | any | $2.00 | $1.20 | unknown |
| H10 | GT2 closed belt 6 mm x 210 mm | 1 | any | $2.50 | $1.20 | unknown |
| H11 | rubber feet 20 mm | 8 | any | $0.15 | $0.08 | unknown |
| H12 | threadlocker Vibra-TITE VC-3 | 0.02 bottle | any | $12.00 | $12.00 | unknown |
| H13 | light oil | 0.01 bottle | any | $6.00 | $6.00 | unknown |
| H15 | M3 washer 7 x 0.5 mm, stainless | 4 | any | $0.03 | $0.01 | unknown |
| H14 | brass name plate (laser-engraved) | 1 | family shop | $12.00 | $5.00 | unknown |
| E1 | ESP32-DevKitC-32E | 1 | Espressif, via any shop | $10.00 | $9.00 | unknown |
| E2 | TMC2209 V1.3 stepper driver | 1 | BIGTREETECH | $6.00 | $4.50 | unknown |
| E3 | 5 V regulator D24V25F5 | 1 | Pololu | $11.00 | $9.50 | unknown |
| E5 | hall switch DRV5033AJQLPG | 1 | Digi-Key | $0.80 | $0.60 | unknown |
| E6 | 12 V 2.08 A adapter GST25A12-P1J + cord | 1 | Mean Well, via any shop | $17.00 | $14.00 | unknown |
| E7 | DC panel jack 5.5 x 2.1 | 1 | any | $1.50 | $0.80 | unknown |
| E8 | 20 mm round rocker switch | 1 | any | $1.50 | $0.90 | unknown |
| E9 | 16 mm START button, 12 V ring LED | 1 | any (APIELE on engine #1) | $3.50 | $2.50 | unknown |
| E10 | 10 k linear pot + 20 mm knob | 1 | any | $3.50 | $2.50 | unknown |
| E11 | stepper motor 17HS4401S | 1 | StepperOnline | $12.00 | $10.00 | unknown |
| E13 | controller PCB rev B | 1 | JLCPCB | $8.00 | $1.50 (bare board; assembly not included) | unknown |
| E14 | JST XH connector set | 1 | any | $3.00 | $2.00 | unknown |
| E15 | small board parts (fuse, diodes, capacitors, resistors, transistor, headers) | 1 set | any / Digi-Key | $3.50 | $2.00 | unknown |
| E16 | wire + sleeving | 1 set | any | $3.00 | $2.00 | unknown |
| E17 | cable ties | 12 | any | $0.02 | $0.01 | unknown |
| **Total per engine** | | | | **$139.78** | **$87.53** | |

### 3c. Cost per engine (materials only)

| | Prototype (x1) | Per engine in the 50 |
|---|---|---|
| Printed parts (filament $69 + printer time $29) | $98 | $98 |
| Machined parts | $288 | $61 |
| Bought parts | $140 | $88 |
| **Materials total** | **$528** | **$248** |
| Materials for all 50 | | about $12,375 |

**Not included in these numbers (all unknown):** labour and helper pay, paint and finishing
(paint shop quote), walnut base wood, PCB assembly service, packaging and crates, shipping,
taxes, the printers themselves, and spare printers or repairs (the P1S).

## 4. PCB

| Item | Value |
|---|---|
| What it does | carries the ESP32 and the TMC2209 driver (both plug in); 12 V input with resettable fuse, reverse-polarity diode and surge diode; 5 V regulator; plugs for power, motor, hall sensor, knob and START button; drives the START ring LED. 90 x 70 mm, 2 layers |
| Rev A | made: 5 bare boards from JLCPCB, ordered 2026-11-24, $41.53 total with a coupon. Board #1 = practice (wrong resistor, do not use). Board #2 = being hand-soldered for engine #1 |
| Board #2 status | nearly all parts soldered and headers beep-tested. Missing: C2 (470 uF 25 V capacitor), not found yet. Its fuse is a 16 V hobby part (fine for engine #1, not for the 50) |
| Current revision | rev B: designed 2026-12-04 from the board #2 lessons (D116). Design checks pass (0 errors). **Not ordered** |
| Fab / assembly for the 50 | plan: JLCPCB with through-hole assembly. **No quote yet** (unknown) |
| Left to test | rev A: first power-up, wiring tests 1-3, the motor turning the engine. Rev B: a 1:1 paper print check, then a small order after engine #1 runs |
| Firmware | 1.2.0 runs on an ESP32 (tested 2026-11-29). 1.4.0 (adds WiFi updates and the fixes of a hard test round) builds without errors, uses 69.6 % of flash, and passes a simulator with more than 260 checks. Not uploaded to a real ESP32 yet |

## 5. Print data

### Per engine (production settings, ASA)

| | Value |
|---|---|
| Printer time | about 99 h per engine (slicer estimate; Bambu Studio is usually within +/-20 %) |
| Filament | about 2.78 kg ASA per engine ($69 at $25/kg) |
| For 50 engines | about 4,824 printer-hours and 138 kg ASA (149 x 1 kg spools including 8 % for purge, brims and reprints) |
| Biggest jobs | oil pan 9.3 h, 2 cylinder banks 9.3 h, 2 heads 9.4 h, stand plate 6.4 h, intake lid 5.4 h, crankcase 5.2 h, 8 pistons 4.4 h, 8 header pipes 9.6 h |

Full per-part table (time, grams, layer height, walls, infill for all 36 part types):
`docs/BOM.md` section 1.

### Which printer each part goes on

| Printer | Bed | Status | Good for |
|---|---|---|---|
| H2S | 340 x 320 mm, enclosed | working | all big parts: stand plate (300 x 240), oil pan (237), crankcase (217), heads (210), collectors (205-211), valve covers (200), header plates (198), intake lid and base, floor panel (219) |
| H2C | large, enclosed, dual nozzle (exact size: check Bambu's spec; the stand plate must use the single-nozzle area) | working again? A print failure on 2026-12-05 was being checked with a test print; result unknown | same as the H2S |
| A1 mini | 180 x 180 mm, **open (no enclosure)** | working | **not for ASA** (ASA warps and gives off fumes on an open printer). Only PLA/PETG prototype parts, test pieces and jigs |
| P1S | 256 x 256 mm, enclosed | **broken** | small and medium ASA parts once repaired (pistons, rods, crank pieces, boots, brackets, damper, caps) |

**Scheduling problem to solve:** with only the H2S and H2C able to print ASA right now,
4,824 printer-hours is about **134 days at 18 h/day on 2 printers**, or about 100 days with the
P1S fixed. The earlier plan assumed 8 printers (about 5 weeks). How many more printers to buy,
and when: unknown.

## 6. Progress so far

### Done

- Full CAD of the engine, stand and controls; all clearance and motion checks pass (0 collisions).
- Fit test coupons printed and tuned (bearing seats, inserts, pins, magnets).
- Most of prototype engine #1 printed (in PLA/PETG).
- Controller board rev A made; board #2 nearly soldered.
- Firmware 1.2.0 running on an ESP32; 1.4.0 with WiFi updates written and built.
- Rev B board designed. Parts list, shopping list, helper job sheets and QC checklist written.

### Prototyped and being fixed

- **Crank (the current blocker):** the first build was loose and bent; the printed crankpins
  were the wrong size. New pin design v3; a fit gauge (sizes 6-10) is printing on the H2S right now.
  After that: print 4 pins, reprint one crank piece in PETG, rebuild the crank.

### Open problems

- Crank not yet rebuilt; the engine has never turned under motor power.
- C2 capacitor missing for board #2.
- H2C print failures (being diagnosed).
- P1S broken.
- No agreement, deposit, deadline or seller-on-paper yet.
- No quotes yet for CNC parts, PCB assembly or paint.
- Hours per engine for assembly and finishing are guesses until engine #1 is timed
  (`docs/ENGINE1_TIME_LOG.md`); the plan estimates 700-900 hands-on hours for all 50.

### Next steps, in order

1. Gauge result → print the matching crankpins → rebuild the crank.
2. Finish board #2 (find C2), power-up and wiring tests, motor turns the engine.
3. Finish and paint engine #1; time every step.
4. Photos and video to the buyer → he approves → written agreement and deposit.
5. Get quotes: CNC parts (1 sample set first), JLCPCB rev B with assembly, paint shop.
6. Pilot batch of 5 engines, then batches of 5-10 until all 50 pass a 48 h burn-in.

## 7. Money

### Spent so far

| Item | Amount |
|---|---|
| Rev A PCBs (5 boards, JLCPCB, 2026-11-24) | $41.53 |
| Prototype electronics order (ESP32s, driver, regulator, motor, adapter, switches, wire...) | unknown (planned at about $150-180 + about $10 at Digi-Key) |
| Bearings, screws, inserts, magnets, bushings, pins for the prototype and coupons | unknown |
| Filament used so far | unknown |
| Tools and supplies (soldering iron tips, threadlocker, flux...) | unknown |
| **Total spent** | **unknown** (only the $41.53 is a confirmed amount) |

### Costs still unsure

- Every price in section 3 is an estimate, not a quote.
- CNC shop price for the steel parts at 50 sets.
- JLCPCB assembly price for 50 boards.
- Paint and finishing (per engine and setup).
- Walnut bases (wood, the family shop's time).
- Packaging, crates, shipping to the buyer.
- Labour: helpers (paid per job, set by the parents) and the builder's own hours.
- Extra printers needed to meet a deadline, and the P1S repair.
- Taxes and accounting (the parents and an accountant decide).
- Reprints and failed prints beyond the 8 % allowed for filament.
