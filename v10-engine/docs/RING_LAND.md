# Ring lands: fewer loose rings for the 50 engines

**Status: an idea that is drawn and checked on the computer. Not printed, not tested.
It is switched OFF. Engine #1 does not use it and none of its parts changed.** (Decision D118.)

## What it is

Each crankpin has 2 thin steel rings (part M06: 6 x 7.5 x 0.75 mm). A ring sits between a
crank piece and a rod bearing, so only the bearing's inner ring is touched. There are 8 per
engine. They are tiny and easy to lose.

A **ring land** is the same ring, but printed as part of the crank piece: a small raised
step around the crankpin hole, 0.75 mm high and 7.5 mm across at the tip.

![the two test pucks, cut through the middle](img/crank/ring_land_coupon.png)

## What the switch does (and what it does not)

Switch: `RING_LAND` in `config_v8.py`. Default **off**.

| Face of the crank piece | How it prints | With the switch on |
|---|---|---|
| End web, throw face (2 faces) | facing up | **land** (ring gone) |
| Segment, rear face (3 faces) | facing up | **land** (ring gone) |
| Segment, front face (3 faces) | on the print bed | **ring stays** |

So the switch takes the loose rings from **8 down to 3** per engine (150 instead of 400 for
50 engines). The parts list follows the switch by itself (`RING_COUNT`).

**Why not all 8?** A land on a face that lies on the print bed would be the only thing touching
the bed, with the rest of the face hanging 0.75 mm in the air. "Put a groove around it" does not
fix that: a con-rod is as thick as its bearing and swings over the *whole* face, so the whole
face has to stay 0.75 mm back, not only a groove.

Ways to get rid of the last 3 rings, none of them drawn into the engine yet:

1. **Puck B idea:** move the bed face out to the bearing, cut a groove round the hole, and make
   the rod's shank 0.5 mm thinner on each side so it clears the face. Needs a new rod and a
   0.75 mm longer segment. Puck B tests only whether the groove prints.
2. **Pressed-in ring:** a thicker steel ring pressed into a pocket in the bed face at the factory
   bench. Still a part to buy, but it cannot fall out.
3. **Keep 3 rings** and hand them out on a printed card (like the ring card of the pin kit).

## Checked on the computer (2026-12-04)

Run `python3.13 tools/check_ring_land.py`. It switches the option on for itself only and checks:

- 3 rings are left, and they are the right 3 (the rear end of crankpins 1, 2 and 3).
- Each land fills the space its ring had and touches only the bearing's inner ring.
- Nothing on a web face reaches into the path of a rod.
- **End float:** the printer rounds heights to whole layers (0.16 mm). An end web's land tip
  comes out 0.07 mm low, a segment's 0.05 mm high. All 5 together change the crank's length by
  +0.01 mm. Worst case (every land 0.08 mm high) is +0.40 mm, and the crank has 0.6 mm of end
  float (`AXIAL_FLOAT`), so 0.2 mm is left. The config self-check fails if this ever stops
  being true.

Result: 34 of 34 checks pass. That is geometry only. It says nothing about how the land prints.

## What has to be tested before switching it on

Print the test pucks: `stl/kit/LATER_T14_ring_land_coupon_PETG_LAYER_0.16mm.3mf`
(2 pucks, about 30 minutes). Settings: PETG, 0.16 mm layers, 5 walls, 40 % infill, no supports,
**no brim**. You also need 1 spare printed crankpin and 1 loose 686 bearing.

**Puck A (the real thing):**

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

**Puck B (experiment only):**

1. Watch the first layers: the small ring in the middle must stay stuck to the bed.
2. Turn it over. The groove must be clean, with no hanging strings.
3. Pin in, bearing on, spin the outer ring. It must spin freely.

**Then, on one real crank** (only if puck A passed all 6 steps):

1. Ask Claude for a crank plate with the switch on (Claude builds it with `V8_RING_LAND=1`).
   Print it like the normal crank plates.
2. Build it with 3 loose rings instead of 8. Every rod must spin freely on its pin.
3. Fit it in the crankcase. Push the crank forward and back: it must still move a little
   (end float). If it does not move at all, stop.
4. Run it for 1 hour on the motor. Take it apart. No land may be squashed, cracked or polished
   on its side.

Only after all of that, and after it is written down in `docs/DECISIONS.md`, may the switch be
turned on for the 50.

## Not checked

- Whether the 0.65 mm wide tip of the land prints cleanly on this printer (puck A, step 1).
- Whether a printed PETG land creeps (slowly squashes) under the screw's clamp force over weeks.
  The steel ring does not. Check the end float again after the burn-in.
- Whether the land tip really comes out at the heights worked out above (puck A, step 5).
