# Ring lands and ring pockets: no loose rings for the 50 engines

**Status: drawn and checked on the computer. Not printed, not tested. Both switches are OFF.
Engine #1 does not use them and none of its parts changed.** (Decisions D118, D119.)

## What it is

Each crankpin has 2 thin steel rings (part M06: 6 x 7.5 x 0.75 mm). A ring sits between a
crank piece and a rod bearing, so only the bearing's inner ring is touched. There are 8 per
engine. They are tiny and easy to lose.

Two switches get rid of all 8 loose rings:

| Switch (in `config_v8.py`) | Which faces | What replaces the ring |
|---|---|---|
| `RING_LAND` | the 5 faces that print **facing up** (both end webs, the back of the 3 segments) | a **raised land**: a step 0.75 mm high and 7.5 mm across, printed with the part |
| `RING_POCKET` (only together with `RING_LAND`) | the 3 faces that print **on the print bed** (the front of the 3 segments) | a **pocket** 1.48 mm deep. A thicker steel ring (M06P, 6 x 7.5 x 2.23) is pressed into it at the bench, before the crank is built. It sticks out 0.75 mm, exactly like the loose ring. |

| Switches on | Loose rings per engine | For 50 engines |
|---|---|---|
| none (engine #1) | 8 | 400 |
| `RING_LAND` | 3 | 150 |
| `RING_LAND` + `RING_POCKET` | **0** (3 rings pressed in) | **0** |

The parts list follows the switches by itself (`RING_COUNT`, `RING_PRESSED_COUNT`).

![the two test pucks, cut through the middle](img/crank/ring_land_coupon.png)

**Why not a land on the bed faces too?** A land there would be the only thing touching the bed,
with the rest of the face hanging 0.75 mm in the air. A groove around it does not help: a con-rod
is as thick as its bearing and swings over the *whole* face. (The groove idea would also have
needed a thinner rod. The pressed-in ring needs no other part changed.)

**Why 1.48 mm and 2.23 mm?** 1.48 = the 0.20 mm first layer + 8 layers of 0.16 mm. On a layer
line, the printed pocket floor ends up exactly where it is drawn, so the ring stands out exactly
0.75 mm. The ring is machined anyway, so an odd thickness costs nothing.

## Checked on the computer (2026-12-04)

Run `python3.13 tools/check_ring_land.py` (also in the pipeline, step `ringland`). It switches the
options on for itself only, lands first, then lands + pockets, and checks:

- The right rings are left: 3 loose, or 0 loose + 3 pressed in.
- Each land fills the space its ring had; each pressed ring stands exactly where the loose ring
  stood and is touched only by the pocket's 3 ribs.
- Only the bearing's inner ring is touched. Nothing on a web face reaches into a rod's path.
- **End float:** the printer rounds heights to whole layers (0.16 mm). An end web's land comes out
  0.07 mm low, a segment's 0.05 mm high, the pockets exactly right. Worst case, all at once:
  the crank gets 0.49 mm longer, and it has 0.6 mm of end float (`AXIAL_FLOAT`), so 0.11 mm is
  left. The config self-check fails if this ever stops being true.
- The pocket takes 1.48 mm of the 8 mm crankpin socket (less than a quarter). The steel ring's
  bore holds the pin straight over that length.

Result: 34 of 34 (lands) and 38 of 38 (lands + pockets) pass. That is geometry only. It says
nothing about how the land prints or how well the ring holds in the pocket.

## What has to be tested before switching them on

Print the test plate: `stl/kit/LATER_T14_ring_land_coupon_PETG_LAYER_0.16mm.3mf`
(puck A, puck B and 2 printed stand-in rings, about 30 minutes). Settings: PETG, 0.16 mm layers,
5 walls, 40 % infill, no supports, **no brim**. You also need 1 spare printed crankpin and 1 loose
686 bearing.

**Puck A (raised land):**

1. Look at the land. It must be a clean ring with a flat top. No blob, no stringy edge.
2. Push the crankpin into the hole, flat side to the flat. It must go in like it does in a real
   crank piece (firm, by hand).
3. Slide the 686 bearing down the pin until it sits on the land.
4. Hold the puck and spin the bearing's outer ring with a finger. **It must spin freely.** If it
   rubs, the land is too wide or the face has a bump.
5. Measure with the caliper: puck height over the land, then puck height next to the land.
   Take one from the other. **It must be between 0.55 and 0.85 mm** (0.64 is what the printer
   should make).
6. Press down hard on the bearing with a thumb 10 times. The land must not squash or crack.

**Puck B (pocket), first with the printed stand-in ring:**

1. Look at the pocket (the side that was on the bed). The edge must be clean, with no lip of
   squashed first layer.
2. Push a stand-in ring into the pocket with a flat screwdriver handle. It must go in all the way
   and stay in when you turn the puck over and tap it.
3. Push the crankpin in through the ring, flat side to the flat. It must go in firm, like in a real
   crank piece.
4. Slide the 686 on and spin its outer ring. **It must spin freely.**

**Puck B again, with one real steel M06P ring** (only once the machined rings are ordered for the 50):

1. Press it in with a bench vice and two flat pieces of wood. It must go in without cracking the
   puck and must not fall out when the puck is turned over and tapped.
2. Measure how far it sticks out: **0.70 to 0.80 mm.**
3. Steps 3 and 4 above again.

**Then, on one real crank** (only if both pucks passed):

1. Ask Claude for crank plates with both switches on (Claude builds them with `V8_RING_LAND=1
   V8_RING_POCKET=1`). Print them like the normal crank plates.
2. Press the 3 rings into the segments first. Then build the crank: **no loose rings at all.**
   Every rod must spin freely on its pin.
3. Fit it in the crankcase. Push the crank forward and back: it must still move a little (end
   float). If it does not move at all, stop.
4. Run it for 1 hour on the motor. Take it apart. No land may be squashed, cracked or polished on
   its side, and no pressed ring may have moved.

Only after all of that, and after it is written down in `docs/DECISIONS.md`, may the switches be
turned on for the 50.

## Not checked

- Whether the 0.65 mm wide tip of a land prints cleanly on this printer (puck A, step 1).
- How tight the 3 ribs hold the steel ring (fits.py `ring_75`, a first guess like the other crush
  fits before their coupons). Puck B with the steel ring is the test.
- Whether printed PETG creeps (slowly squashes) under the screw's clamp force over weeks. Steel
  rings do not. Check the end float again after the burn-in.
- The M06P drawing: today it is "drawing M06 at 2.23 thick" in the parts list. Draw it properly
  before the machine shop is asked for a price.
