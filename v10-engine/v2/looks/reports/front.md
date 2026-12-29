# Front set: report

Module `v2/looks/front3.py` (kit: `v2/looks/front3_tools.py`), registry `v2/looks/reg/front.json`.
Rebuild everything: `python3.13 v2/looks/front3.py` (about 45 s on a free machine). Numbers below: `python3.13 v2/looks/front3.py --numbers`.
Pictures: `v2/renders/looks/front_nose.png` (64 samples), `front_front34.png` and `front_left34.png` (32 samples, the machine was full), and a cut through the front end that shows how it stacks up: `front_section.png`.

**Nothing here has been printed. "Measured" means measured on the CAD files or in the slicer.**
After the restart nothing had to be redone (only layout studies existed before it) and nothing is missing.

## 1. Summary

- One silver casting (timing cover + pump + rear half of the alternator) with cast fillets, ribs, 20 real M3 screws in bosses, a pump outlet neck and a hex plug.
- **The belt really runs.** The crank damper drives a flat black belt over 4 pulleys on 686 bearings: water pump, alternator, two idlers.
- Finned alternator with copper windings behind two rows of slots. Deep dished damper with grooves, 6 holes and a steel centre bolt.
- The same parts fit the 50 and engine #1. `check_looks.py front`: **ALL CLEAR** on both.
- Cost against today's front end: 8.1 h instead of 4.4 h, so 3.7 h more printing, about $5 of bought bits, about 15 more minutes of bench work (guess). 3 parts to paint instead of 4, all silver; black parts are black ASA as printed.

## 2. Running belt or standing belt

**Recommended: running belt, printed in black TPU.** A TPU ring standing on its edge prints with its layers along the belt, which looks like the ribs of a real one, and any length can be made.

| | Number | From |
|---|---|---|
| Belt | 9 x 1 mm, path 416 mm, made 406 mm (2.5 % stretch), ring 129 mm across, 4 g | CAD |
| Tension | about 5 N; 2 to 13 N, depending on how stiff the TPU is | calculated, book values for TPU |
| Extra drag at the crank | about 7 mN m (3 to 20). Today's guess for the whole engine is 50 | calculated |
| Motor margin at 120 RPM (0.22 N m, from the simulator) | 4.4x now, about 3.8x with the belt (worst case 3.2x) | calculated |
| Side load on the crank | 8 N (3 to 19) **upwards**. The drive belt pulls down, so it takes load off the front shaft: 310 N mm up against 370 to 925 N mm down at the bearing | calculated |
| Belt slips at | 0.17 N m (0.06 to 0.46) at the crank, about 20x what the pulleys need | calculated |
| Dead stop from 120 RPM (0.98 N m) | belt slips, pulleys coast. The damper's own weight puts 0.1 to 0.5 N m on its D joint; that joint gives at about 0.69 | calculated |
| Speed | belt 0.44 m/s, pulleys 280 RPM at 120 RPM | CAD |
| Noise | flat belt, no teeth, 4 small ball bearings: should be silent | guess |
| Wear and dust | 19,000 bends an hour at 120 RPM, 3 % bending strain; TPU should take that for years, a little black dust at most | guess: watch it in the 48 h burn-in |
| Fingers | a fingertip can get between the turning parts (gaps 7 to 10 mm). The belt then pulls with about 5 N (13 N at worst) before it slips, the damper's rim with 7 N (26 N for under 0.1 s). 7 N is the weight of 700 g: I expect a soft pinch, not an injury, but nobody has tried it | calculated |

**Belt off for service:** turn the damper by hand and roll the belt forward off the right idler. No tools, no tensioner. Then pull the damper, then the cover. About a minute.

Why not the others: a closed GT2 belt cannot stretch, so it needs exact lengths or a tensioner, and its teeth look like a printer belt. A bought flat rubber belt (tape deck / record player type, 5 mm wide, about 386 mm inside) also fits these pulleys as plan B; it looks thin and costs about $5 to $10 (price not checked).

**The other way (standing belt):** the damper's rim, belt and pulleys are fixed to the cover and only a hub with the bolt and six holes turns inside. Saves the 4 bearings, 4 M6 bolts with nuts and the belt (about $3.40) and about 10 minutes. In a photo it looks the same. On a running engine the belt and four pulleys stand still round a turning bolt, and anybody who looks at it for a few seconds sees that. I would not do it on this engine.

## 3. Printed parts (0.2 mm layers, project slicer profile)

| Print file | Part | Count | Colour | Hours each | Grams each | How it lies | Supports | Holds on by |
|---|---|---|---|---|---|---|---|---|
| 43F_timing_cover | cover, pump, alternator rear half | 1 | silver paint | 4.1 | 103 | flat back down, 4 mm brim | only inside the belt room (about 2 g), pulled out from behind | 3 magnets (as today) + 2 screw heads in the end plate's holes |
| 43N_pump_neck | pump outlet | 1 | bright silver paint | 0.2 | 2 | open end down, 3 mm brim | none | glued into its socket |
| 44D_damper | crank damper | 1 | black ASA, no paint | 1.2 | 42 | back down | none | light D fit on the crank, stops by itself (as today) |
| 45P_pulley_grooved | alternator and right idler pulley | 2 | black ASA, no paint | 0.3 | 6 | back down | none | M6 screw through its bearing |
| 45Q_pulley_smooth | pump and left idler pulley | 2 | black ASA, no paint | 0.3 | 6 | back down | none | same |
| 45F_alternator_front | alternator front half | 1 | silver paint | 0.55 | 9 | rear edge down | none | 3 long M3 screws |
| 45S_alternator_stator | stator ring | 1 | black ASA, no paint | 0.25 | 8 | front down | none | clamped by the same 3 screws |
| 45W_alternator_windings | windings | 1 | copper silk PLA, no paint | 0.2 | 4 | flat side down | none | clamped by the same 3 screws |
| 45B_belt_TPU | belt | 1 | black TPU | 0.3 | 4 | ring standing on its edge | none | its own stretch |


"No paint" parts are printed in black ASA; the round layer lines look like a lathe finish. No visible face touches a support.

## 4. Bought parts per engine (my price guesses for bags of 100, not quotes)

| What | Number | About |
|---|---|---|
| 686 bearing 6 x 13 x 5 | 4 | $1.60 |
| M6 x 30 cap screw + M6 lock nut | 4 + 4 | $1.60 |
| M3 x 8 cap screw (the size used everywhere) | 22 | $0.65 |
| M3 washer 7 mm | 23 | $0.20 |
| M3 x 20 cap screw (alternator) | 3 | $0.15 |
| M6 x 10 hex bolt (damper centre, filler plug) + one 18 mm M6 washer | 2 + 1 | $0.30 |
| TPU for the belt | 4 g | $0.15 |
| **Total** | | **about $4.65** |

Saved: 6 magnets (the old accessory part was on magnets), about $0.60.

## 5. Totals

| | New front set | Today's front (43, 44, 45, 45B) |
|---|---|---|
| Printed pieces | 11 | 4 |
| Print time | **8.1 h** | 4.4 h (`docs/PRINT_REPORT.md`, same slicer profile) |
| Plastic | 194 g, about $5 | 140 g |
| Bought bits | about $4.65 | 6 more magnets |
| Extra bench work | about 15 min (guess) | |

The four sets together may use $20, 30 minutes and about 47 h: this set takes $4.65, about 15 minutes and 8.1 h of that.
The cover alone is half of the time. Two walls instead of three would save roughly half an hour; I did not test that.


## 6. Checks

- `check_looks.py front` and `--engine1`: ALL CLEAR (final files, 2026-12-29). 19 parts, 0 overlaps, nothing closer than 1.2 mm to a turning part, everything slides off along +X, except the belt, which is rolled off by hand first and so is not in the pull test.
  Allowed on purpose: bearing crush ribs in the pulleys (2 mm3 each), damper on the shaft (0.55 mm3, exactly as today's damper), belt on its pulleys, the 0.25 mm films over the nut pockets.
- Motor side, my own check (the tool does not have the motor screws): 210 and 220 mm belt and both slot ends. Smallest gap 1.1 mm to a motor screw head, 1.2 mm to the 60T pulley, 1.5 mm to the motor shaft. Thinnest roof over the belt room 2.4 mm.
- Every print file: one closed solid, nothing starts in mid-air (every layer compared with the one below). Overhangs you can see: only the V grooves and the 0.45 mm gasket line. Hidden ones: the belt room's roof (supported), nut pocket ceilings (10 mm bridges), the 45 to 50 degree roof inside the alternator. The slicer gives no warnings, except low bed grip on the little neck, which got a brim after that.
- Not checked by any tool: how it looks in real paint, and all fits.

## 7. How it goes on

On the bench (about 20 minutes): pull the support out of the cover, 3 magnets in (as today), 2 x M3 x 8 into the **back** of the cover (their heads stick out 2.2 mm). Drop 3 M6 lock nuts into the hex pockets behind the bosses, one into the alternator front. Press a bearing into each pulley from behind. Stator, windings, alternator front, 3 x M3 x 20. Four pulleys on with M6 x 30 (snug, not hard). 20 x M3 x 8 with washers, neck with a drop of glue, hex plug, damper bolt with its washer.

On the engine: hold the cover up until the two screw heads find the end plate's screw holes; the magnets pull it home. Push the damper on until it stops (same light fit as today; the crank is never pushed hard). Belt into the damper's groove, over the left idler, **under** the pump, over the alternator, and roll it onto the right idler while turning the damper by hand.

## 8. Paint

- **Silver:** cover, alternator front, neck (the neck a brighter silver, it is a machined part on a real engine). Filler primer, sand, cast-aluminium spray. Keep paint out of the magnet pockets and off the flat back.
- **Nothing on black parts and on the belt**, and never on a surface the belt runs on.
- **Windings:** print in copper silk PLA and leave them.

## 9. What still looks weak

- The windings are "brass" in the pictures: `studio2.py` has no copper. They should be redder.
- On the casting's rounded tops 0.2 mm layers will show as fine contour lines until primer fills them. That is the one part where paint work decides the look.
- The pan's flat front wall beside the cover is now the plainest thing at the front (body set).
- The style picture has the alternator further out (about 100 mm from the middle). Mine is at 74 because of the 100 mm limit.

## 10. Open or risky

1. **Belt stretch is a guess.** TPU rolls differ by a factor of 5 in stiffness. Print all three belts (`45B_belt_TPU_test_loose`, `45B_belt_TPU`, `45B_belt_TPU_test_tight`: 1.5, 2.5 and 3.5 % stretch, 16 minutes each) and keep the loosest one that never slips.
2. **The cover is a big flat ASA print** (173 x 197 mm). If a corner lifts, a gap shows against the block. 4 mm brim is set; look at the first one before printing more.
3. **Magnets now also hold against the belt.** Calculated: 1.6x reserve in the worst case (13 N belt, weak 4 N magnets), 3x or more normally. For the 50 the two locating screws could become two long M3 screws from the front, so nobody can pull the front off by the alternator.
4. The belt's crowned pulleys should keep it in the middle; only running it shows that. The damper has a lip on both sides.
5. If somebody jams the damper with something hard, the D joint can get squashed above about 0.69 N m (motor peak 0.98 for under 0.1 s). Same joint as today's damper.
6. Never tested: TPU on the project's printers.

## 11. Needed from others

- **studio2.py:** add a `copper` material, e.g. `((0.72, 0.32, 0.16), 1.0, 0.30, 0.0)`, then change one word in `front3.py`.
- **Body:** `hose_end_B1` and `hose_screws_B` stop 0.6 to 0.7 mm behind my cover's flat back (y 21 to 42, z 43 to 63). No contact, but under the 1.5 mm border rule. Please keep the pan's front wall flat at x 118.25 for |y| under 40, z -32 to -95.
- **Intake:** my highest points are z 101.6 at x 118 to 128 (screw bosses at y -8 and 13) and z 100.2 at the neck (y 26 to 50, x up to 162).
- **Headers:** the alternator starts at x 118.25 (y 48 to 100, z 27 to 94).
- The end plate's screw holes at (y 42 and -42, z -3) must stay 6.3 mm wide with 3 mm free above the screw head (both engines have that today).

## 12. Options for the builder

- **A (as drawn):** running belt, everything above.
- **B, nicer neck:** 28 mm of 16 mm aluminium tube instead of printed part 43N: real metal, same hole, about $0.30.
- **C, cheaper:** same parts without belt grooves and bearings, standing still (section 2). Saves about $3.40; I advise against it.
- **D, more shine:** have the damper and the 4 pulleys turned in aluminium and anodised black later; the shapes are plain lathe shapes. Not needed for engine #1.
