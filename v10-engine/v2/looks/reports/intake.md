# Intake set: report

Module `v2/looks/intake3.py` (helpers `intake3_tools.py`, own print check `intake3_check.py`), registry `v2/looks/reg/intake.json`.
Rebuild everything: `python3.13 v2/looks/intake3.py` (about half a minute). It replaces `intake_lid`, `intake_base`, `throttle`.

## 1. Summary

- It now has the look of STYLE_ai_04/05: slim plenum with a separate bolted lid, 8 free runners that sweep out and down, dark gaps between them,
  black rails with 8 injectors, bright throttle body with a brass plate on a real steel shaft, 2 braided hoses, 32 real screws.
- **The manifold (plenum, 8 runners, both flanges) prints in one piece, upright, with no supports.** It stands on its flanges. Nothing you see
  needs support; what leans out more than 45 degrees is small and hidden (picture `intake_print_from_below.png`: yellow and red).
- Checks on the final files: **ALL CLEAR on v2 and ALL CLEAR on engine #1**. The 8 oil-needle lanes are free.
- It costs more print time than the old intake: **12.3 h instead of 9.9 h**, but less plastic, and there are no supports to pull off (all 3 old parts needed them).
- Nothing has been printed yet. Everything about surface and fit is computed or judged from pictures.
- The restart cost nothing: before the stop I had only read and studied, so nothing had to be redone. Missing: the 64-sample pictures and the top34 view (called off).

## 2. Printed parts (all ASA, 3 walls, no supports)

| Part | Pieces | Colour | Hours (all) | Grams (all) | How it prints | How it holds on |
|---|---|---|---|---|---|---|
| 36V valley cover | 1 | black | 1.02 | 26 | top face down (0.2 mm layers) | lies in the V, 6 screws for looks |
| 36N thermostat housing | 1 | cast silver | 0.23 | 4 | standing on its flange (0.16 mm layers) | 2 screws into the valley cover |
| 36M intake manifold | 1 | cast silver | 5.77 | 163 | upright on its two flanges, 4 mm brim, lightning infill (0.2 mm layers) | 4 magnet pairs, straight up and off |
| 36J injector | 8 | black | 1.92 | 16 | nose down, brim (0.2 mm layers) | nose in the runner, drop of glue; the rail ties them together |
| 36K rail end fitting | 4 | cast silver | 0.72 | 4 | nut up, brim (0.16 mm layers) | pushed on the rail ends, glue |
| 36R fuel regulator | 1 | cast silver | 0.18 | 2 | can up, brim (0.16 mm layers) | threaded on the front hose |
| 36L plenum lid | 1 | cast silver | 0.89 | 28 | flat side down, top ironed (0.2 mm layers) | 6 screws |
| 36G throttle gasket | 1 | black | 0.13 | 3 | flat (0.2 mm layers) | clamped by the throttle body |
| 36T throttle body | 1 | bright silver | 0.78 | 19 | square flange down, layers look like turning marks (0.16 mm layers) | 4 screws from the front |
| 36D throttle plate | 1 | brass | 0.14 | 4 | flat, groove up (0.16 mm layers) | glued on the steel shaft |
| 36E throttle motor | 1 | black | 0.27 | 4 | flat side down (0.16 mm layers) | 2 screws and the shaft end |
| 36S throttle sensor | 1 | black | 0.20 | 3 | flat side down (0.16 mm layers) | 2 screws and the shaft end |
| **Total** | **22** | | **12.3** | **275** | | |

Replaced parts (from `docs/print_results.json`): lid 5.77 h, base 2.96 h, throttle 1.18 h = **9.9 h, 302 g**, all three with supports.
So this set takes **2.4 h more** and 27 g less. Hours are slicer estimates with the project's H2S-like profile (Bambu Studio usually within 20 %).

## 3. Bought items, per engine

| Item | Pieces | About |
|---|---|---|
| M3 x 8 socket head (the engine's normal screw) | 28 | $1.10 |
| M2.5 x 10 socket head (same as v2's rod caps) | 4 | $0.20 |
| 8 mm black plastic rod (acetal), 2 x 197 mm, for the rails | 2 | $1.60 (guess: sold in 8 mm black, but I found no firm price) |
| 6 mm black braided sleeve over 6 mm rubber cord, cut 145 and 151 mm | 2 | $1.00 (sleeve found at about $0.60 to $2 per metre; cord price is a guess) |
| 3 x 60 mm steel rod, throttle shaft (same as a piston rail) | 1 | $0.50 |
| 6 x 3 mm magnets (the old intake used 8 too) | 8 | $0.40 |
| **Total** | | **about $4.80**, of which about $4.40 is new |

Hands-on: my guess is 15 to 20 minutes for the whole intake, about 10 more than the old one. That is a third of the 30 minutes for all four sets.

## 4. Checks

| Check | Result |
|---|---|
| `check_looks.py intake` | ALL CLEAR (23 parts, turning parts, pulled off in order) |
| `check_looks.py intake --engine1` | ALL CLEAR |
| `check_looks.py` with all four sets, v2 | ALL CLEAR (131 new parts, with the other sets' files as they were at 03:20 UTC). I did not run all four sets on engine #1. |
| Oil needle lanes (8 lanes, 6 mm wide, along the bores, y' 25.5, at every cylinder) | **free with the intake on**; nearest part: injector plug, 3.6 mm from the lane's edge (6.6 mm from the needle's line) |
| Every printed file | one closed solid, no islands (nothing starts in mid-air) |
| Runner surface | only 0.6 % of the casting is flatter than 20 degrees, where layer steps get wide |
| Screw access | straight driver reaches all lid and throttle screws; the 10 flange screws have 16 to 40 mm of room, so use the short arm of a 2.5 mm hex key |

The registry has allowances only for the plastic the screw threads cut into (4 to 9 mm3 per screw, measured, plus about 10 %). No printed part overlaps another by more
than the tool's 0.3 mm3.
The slicer prints general warnings for the manifold ("Floating bridge anchors, Low bed adhesion, Long bridging extrusions"). They match the small hidden spots in the picture; I would not add supports.

## 5. How it goes on

1. **Valley cover** (36V) with 6 screws and the thermostat housing (2 screws): lay it in the V. It lies loose; the manifold stands over it.
2. **On the bench:** 4 magnets into the manifold, 10 flange screws, 8 injectors with a drop of glue, push the 2 rails through all four rings, 4 rail fittings with
   the 2 hoses (regulator on the front one), lid with 6 screws, black gasket, throttle body with 4 screws (its plate, shaft and black units go on first).
3. **On the engine:** straight down between the heads. The 8 runner ends drop into the pockets, the flanges find their place by themselves in the V.
4. **Holding:** 4 magnet pairs. The partner magnets are glued on the floor of 4 of the pockets (3 mm deep, exactly one magnet), so the printed heads stay as they are.
   Trick: let the partner magnet snap onto the one in the manifold, put glue on its back, set the intake down and leave it: position and polarity come out right.
5. Straight up it comes off again. Lid and throttle body also come off alone with the intake on.

## 6. Paint

- Cast silver (one colour, same can as the heads): manifold, lid, thermostat housing, 4 rail fittings, regulator.
- Bright silver: throttle body. Brass or gold: throttle plate.
- No paint: everything black (print it in black).
- Inside the plenum needs nothing. Primer on the runner tops is worth it.

## 7. What still looks weak

- The lid is a big plain surface, like in the style pictures. It shows every print mark: iron it or sand it well.
- The two black units have open connector sockets with no cable in them.
- The rail fittings are still a bit chunky: with an 8 mm rail inside they cannot go below about 11 mm.
- The throttle plate has no small screws on the shaft (the shaft is a hard steel rod, not drillable at home).
- From straight ahead the front arch of the runners is mostly hidden behind the throttle body.

## 8. Open or risky: only a real print can show

- The flanges and the 45 degree faces under the keel: 45 degrees should be fine in ASA, but the look of the hidden faces and any lifting of the long thin feet (4 mm brim) are untested.
- Do the flanges sit flat on both heads at once? In a V they should centre themselves; 0.2 mm of print error moves the intake up or down by about 0.3 mm.
- Magnet force: my guess is 2 kg or more in total for about 0.4 kg of intake. Not measured.
- Screws cutting their own thread in a 45 degree hole (flange screws, 2.70 mm) and M2.5 in 2.2 mm.
- Hose shape: a real hose will curve a little differently from my drawing.
- The bridge-like spots in the picture (red) droop a little. They are out of sight.

**Test first, about half an hour of printing:** 1 injector, 1 rail fitting, the throttle plate. Then the manifold.

## 9. Needs from the others

- **Headers (plug wires, distributor):** wires have to pass outside or over my rails (|y| 70 to 78, z 130 to 138, along the whole engine). The rear hose crosses
  behind the plenum above the distributor zone (|y| under 45: x -91 to -100, z 157 to 168). The rear rail fittings reach x -103.8 at |y| 59 to 80, z 130 to 148.
- **Front:** only the throttle mouth passes x 118 (up to x 131, z 118 to 170). Everything lower ends at x 116.4 or before. The open thermostat neck ends at
  x 114.5, z 84 to 98, y 0: please leave it visible if you can.
- **Body:** valve covers up to y' 19.5 are fine. Beyond 22.5 they would block the oil needles.
- **Heads of the 50:** if they are printed again anyway, 4 magnet pockets in the runner pockets would save the glue trick.

## 10. Options for the builder

1. Manifold with 2 walls instead of 3 (sliced with normal gyroid infill): 4.97 h, 154 g instead of 5.77 h, 163 g. Saves 0.8 h, but leaves less to sand and the infill may show through.
2. Real brass disc (41 mm) for the plate, or a real 8 mm black anodised aluminium tube for the rails: more shine, a few dollars more.
3. Leave out the regulator, valley cover screws or rear hose if time is short: none of them holds anything.
4. Cast lettering on the lid (for example the firing order, as on many real V8 intakes): not done, easy to add.

## 11. Pictures

In `v2/renders/looks/`: `intake_front34`, `intake_intake` (closeup), `intake_left34`, `intake_rear34`, `intake_front`: 1600 x 1200 with 24 samples, not 64 (single-set
pictures at full quality were called off). They were made just before the last build; the only shape change since is a cleaner ring groove on the black throttle motor.
`intake_print_from_below` (from the final file) shows the manifold as it prints: green up to 46 degrees, yellow up to 58, red steeper, blue on the bed.
