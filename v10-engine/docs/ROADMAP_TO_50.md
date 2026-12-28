# Roadmap: from today (2026-12-21) to 50 finished engines

## Context
Engine #1 (the test engine) is part-built: all big printed parts exist (crankcase, both banks, both heads, valley beam, end plates, oil pan), the new crank pieces, size-5 pins, 8 rods and 8 pistons are printed but not assembled. One rod's bushing is glued shut. The factory board (rev B, 2 soldered by JLCPCB) is waiting on JLCPCB to confirm D2/D3/Q1 before payment. No deposit or contract with Scott yet, no deadline. Builder has 10–20 h/week, parents handle money, orders and contracts.

**Rule for the whole plan:** a phase only starts when the one before it is done. Nothing is bought for 50 until Scott approves a finished engine #1 and pays a deposit.

Estimated time at 10–20 h/week: **engine #1 done in about 5–7 weeks**, Scott decision ~1–2 weeks after, pilot of 5 ~4–6 weeks, the other 45 ~3–5 months (mostly printing). All guesses until engine #1 is timed.

---

## Phase 1 — This week: finish the moving parts (no board needed)
Docs: `docs/CRANK_REBUILD.md`, `docs/BUILD_GUIDE.md` B1–B3, `docs/ASSEMBLY.md` stages A–D.

1. **JLCPCB:** check jlcpcb.com cart/orders; if nothing, reply to Rhea (check-in text already given). When ready: screenshot parts list to Claude → confirm D2 = P6KE18A (not CA), D3, Q1, C1 50 V, F1 ≥30 V, U4 5 V pin order → parents pay, UPS Express Saver DDP.
2. **Stuck rod:** reamer through the bushing (clockwise only). Still stuck → reprint 1 rod (A1 mini, PLA, 0.12, 4 walls, 40 %, no brim) + new bushing, dry fit first.
3. **Piston bushings:** 2 per piston in the side lug (16 total), gel on the outside middle only, check each hole; slide a 3×60 rail through each piston: must slide freely.
4. **Pistons onto rods:** reamer through wrist-pin holes one side at a time (or press with pliers), pin centred ~12 mm in each side, 2 × M3×8 lock screws per piston (16). Rod swings free. Number pistons/rods 1–8.
5. **Heat inserts:** Bank B top face (6), both new end webs (3 each).
6. **Magnets:** 1 in the rim pocket of each end web (gel).
7. **Print front shaft with steel core:** `NEXT_M1d_front_shaft_steel_core...` (PETG, 0.16, 4 walls, 100 %, no brim) and glue a 3×60 steel rod in (D98). Check old shafts still have their plugs.
8. **Build the crank** (CRANK_REBUILD step 5): lay out front→rear, 2 rods per pin (odd front, even rear, grooves forward), ring each pin end, flat on flat, firm push, M3×8 down each tunnel. Check: rods swing free, nothing twists.
9. **Crank into crankcase → valley beam → end plates → Bank A + B → rails → Heads A + B.** Turn 2 full turns by hand: smooth, nothing hits.
10. **START lead** (outside, daylight): 4 wires, yellow capped; also knob + hall leads (`docs/MAKING_LEADS.md`). Hall: photo to Claude before soldering.
11. **New DC jack** (5.5×2.1 female pigtail): check + with meter, join to power lead.

✅ Done when: the engine turns 2 full turns by hand with all 8 pistons, and the leads are made.

## Phase 2 — Board arrives: make it run (stage B of ENGINE1_WHATS_LEFT)
1. Meter check, nothing plugged in: 12V hole 11–12.5, 5V hole 4.9–5.1. Then ESP32 + TMC2209 in.
2. Firmware **1.4.0** onto the ESP32 over USB (1.2.0 is on it; `docs/FIRMWARE_INSTALL.md`) → Test 1 (`inputs`: knob, START, magnet).
3. Motor alone, belt off: Test 2 (press START: turns ~5 s then FAULT 1 without hall = expected).
4. Mechanical stage B prints: **floor panel** `NEXT_F8b_pan_floor_panel` (H2S, PLA, 0.28, 3 walls, 15 %, no brim, 1 h 40). Board + motor into pan, hall sensor into its pocket (flat face up).
5. Pulleys + belt → **Test 3:** type `home`: right direction, piston 1 at top when parked (`dir` if wrong).
6. Drag test T2, set motor current; then stress tests T1–T10 (`docs/STRESS_TEST.md`), write the numbers down.
7. Optional later: run the WiFi-update checks of firmware 1.4.0 ("To check on the first real ESP32").

✅ Done when: engine runs on its own board for 1 hour with no fault.

## Phase 3 — Make it look finished (stage C, ~46 h printing)
1. **Decide material for the outside (the open decision):** print `NEXT_F2t_valve_cover_test` once in ASA and once in PETG (or the CF options in `docs/MATERIALS_OPTIONS.md`), sand + prime + paint both, compare. Log in DECISIONS. Engine #1 outside parts can stay PLA if time matters.
2. Print the 11 stage-C plates in `docs/ENGINE1_WHATS_LEFT.md` (covers, boots, headers, collectors, intake lid/base, bellhousing/damper, front, stand plate, brackets/plinth). Supports only on the throttle body (F2), F5, F6 and the accessory module (F9), the exact table is in that file. Spread across H2S + H2C; boots on A1 mini.
3. Controls on the plinth: power jack, rocker switch (in red + wire), speed knob, START button.
4. Finish per `docs/FINISH_PLAN.md`: sand 220/400, primer, paint, clear. Rubber feet (8) — buy.
5. Buy list for this phase: rubber feet, primer/paint/clear, sandpaper, clear PETG for boots, magnets if short (44 total).

✅ Done when: engine #1 looks like the renders and still runs.

## Phase 4 — Prove it and show Scott
1. **48 h burn-in** (`docs/BURN_IN.md`), fill `docs/QC_CHECKLIST.md` for engine #1.
2. Fill `docs/ENGINE1_TIME_LOG.md` (real hours per step) → Claude updates the cost/time plan for 50.
3. Photos + a real running video (Claude can redo the edit with real footage).
4. **Parents + Scott:** show engine #1, agree in writing: price, deposit, what "finished" means, deadline, delivery, warranty, WiFi for updates. Seller on paper = a parent/family business. Separate bank account, ask an accountant about tax.

✅ Done when: Scott approves the look and the deposit is paid.

## Phase 5 — Get ready for production (after deposit)
Decisions Claude turns into files (each logged in `docs/DECISIONS.md`):
- Closed engine (no windows) for the 50 (D112) → rebuild banks with `WINDOWS = False`.
- Ring lands / pressed rings (D118/D119) → print coupon T14 first, then switch on.
- Outside material from Phase 3.
- **ASA shrinks (D129).** Print one ASA block, measure it, and set the filament's shrinkage in Bambu Studio before any other ASA part. Without this the case comes out about 1 mm short and the crank can't turn.
- The new design in `v2/` (rods with caps, one-piece block, board drawer): only after its test prints work.
- Controller: rev B as-is for the pilot; Claude designs **rev C** (ESP32 module + TMC2209 chip on board, no sockets, cheaper per board) only after rev B has run.
Orders (parents):
- **1 metal sample set** (crankpins, shafts, rails, spacers: `drawings/`, STEP files) from a CNC shop → test fit, then 50.
- Bought parts for **5 engines** (`docs/BOM.md`).
- 5 controller boards.
- Paint: 2 quotes from local shops, or a helper.
- More printers: ~4,700 printer-hours for 50 is too much for 3 printers. Fix the P1S, add 1 printer, test it, then more.
- Helpers + job sheets (`docs/jobs/`), set up by parents.

## Phase 6 — Pilot: build 5
Build 5 with helpers using the job sheets; QC + burn-in each; fix anything slow or broken before ordering more.

## Phase 7 — The other 45, in batches of 5–10
Order parts per batch; print continuously; you do crank, final assembly, power-up, QC; ~4 engines/week.

## Phase 8 — Ship
Crate, certificate, photo of each; deliver in batches if Scott agreed.

---

## What Claude does along the way
- Each phase: one short step list, one step at a time in chat.
- Phase 1: check the JLCPCB parts screenshot; update `docs/ENGINE1_TODO.md` / `ENGINE1_WHATS_LEFT.md` as things get done.
- Phase 3: material decision entry, any print-setting fixes.
- Phase 4: update `docs/PRODUCTION_PLAN_50.md` with real times and costs; real-footage edit.
- Phase 5: WINDOWS=False build, ring land switch, rev C board, order files for 5, CNC order pack.
- Never orders or contacts anyone; never calls it production-ready before a burn-in pass.

## Verification
- Phase 1: 2 full hand turns, no binding.
- Phase 2: Tests 1–3, T1–T10 numbers recorded, 1 h run without fault.
- Phase 4: burn-in pass + QC sheet complete.
- Phase 6: 5 of 5 pass burn-in before any order for 45.
