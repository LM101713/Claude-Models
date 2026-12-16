# SH-05 SKYHOOK: physical test plan

Everything in this repository was checked in CAD: geometry, clearances, overhangs, walls, file
integrity, plus hand calculations for strength and stability. **None of it has been printed.**
This is the list of what a real print has to prove, in order, and what counts as a pass.

## Gate 0: thread coupon (before anything else)

| # | Test | Pass |
|---|---|---|
| 0.1 | Print `SH05_thread_test_first.3mf` in the stand's filament | All four parts come off the plate clean, no elephant-foot lip on the thread starts |
| 0.2 | Screw each ring onto the plug, by hand, all the way and back | The 2-notch ring (0.35 mm) runs smoothly by hand with no rattle. Record which rings run, bind or wobble |
| 0.3 | If 0.2 fails | Change `THREAD_CLEAR_R` to the ring that passed, regenerate, re-run 0.1–0.2 on the new coupon |

## Gate 1: print quality

| # | Test | Pass |
|---|---|---|
| 1.1 | Print the core upright with a 5 mm brim | No layer shift, no wobble marks near the top; the arm's underside is clean (no sagging or curled edges on the spine and keel) |
| 1.2 | Inspect the R5 arch tops where each fin's underside meets the body | Small droop at most; no loose strands. Note it with a photo |
| 1.3 | Read the engraved SKYHOOK | Letters legible at arm's length, no bridging blobs inside the letters |
| 1.4 | Print the pad and nose | Pad flat (does not rock on a flat surface); nose tip intact |

## Gate 2: assembly

| # | Test | Pass |
|---|---|---|
| 2.1 | Screw the core onto the pad by hand | Starts without cross-threading; seats flat (no gap at the bell under a strong light); no wobble when the nose is pushed gently sideways |
| 2.2 | Screw the nose on | Seats on its land with no visible gap; the joint line is even all round |
| 2.3 | Unscrew and reassemble 10 times | Still runs by hand; no shavings, no stripped ridges |

## Gate 3: use

| # | Test | Pass |
|---|---|---|
| 3.1 | Hang 3 real over-ear headphones (small, typical, large studio). Record model and headband width | Each settles toward the body, the cups do not touch the pad or fins, and the headband top shows no mark after 48 h |
| 3.2 | Lift-off: lift the headphones up and away 20 times | The stand does not move |
| 3.3 | Careless lift-off: pull the headphones sideways off the hook | Record whether it tips or slides. A tip here is known (≈ 1.3–1.7 N predicted) and must be stated in the listing |
| 3.4 | Measure the tip force with a luggage scale or kitchen scale at saddle height, empty and loaded | Within ±30 % of 1.26 N (empty) and 1.62 N (M headphones), or update the docs with the measured value |
| 3.5 | Static load: hang 2 kg (e.g. a water bottle in a bag) on the saddle for 24 h | No crack, no creep at the arm root you can see or measure (lip height within 1 mm) |
| 3.6 | PETG version (if listed for PETG) | Repeat 0.2, 2.1 and 3.5 |

## Gate 4: before publication

All of gates 0–3 pass, with photos of the printed stand, the coupon and a real headset on the
hook. Then:

- Replace "UNVERIFIED" in the docs with the measured thread result, printer and filament.
- Replace the predicted tip force with the measured one.
- Use real photos next to the renders in the listing.
- List the headphones that were actually tested.

Known limits to state openly, whatever the results:

- It can tip if the headphones are dragged sideways off the hook. Lift up, then away.
- Headbands wider than about 50 mm or headphones taller than about 230 mm (top of band to
  bottom of cups) were not checked.
- The core needs a 256 mm-tall build volume (not the A1 mini).
