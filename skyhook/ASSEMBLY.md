# SH-05 SKYHOOK: assembly and use

Three parts, two threaded joints, no tools, no glue, no hardware.

![Exploded view](renders/04_exploded.png)

## 1. Print the thread coupon first

`models/3mf/SH05_thread_test_first.3mf`: one plug (Ø40 flange, 12 mm tall) and three rings
(Ø42 × 9 mm). Same thread, same orientation and same settings as the stand. Use the filament
and printer you will print the stand with.

| Ring | Notches on the rim | Radial clearance |
|---|:-:|--:|
| `Ring_1_tight` | 1 | 0.25 mm |
| `Ring_2_standard` | 2 | 0.35 mm (what the stand uses) |
| `Ring_3_loose` | 3 | 0.45 mm |

Screw each ring onto the plug by hand, all the way down and back off.

| Result | What to do |
|---|---|
| **2-notch ring turns smoothly by hand** (a little drag is fine; it should not rattle) | Print the stand as it is |
| 2-notch binds, 3-notch is smooth | Set `THREAD_CLEAR_R = 0.45` in `sh/params.py`, run `python skyhook.py`, print the new files |
| 1-notch is smooth with no wobble | Your printer prints tight threads well. The standard files are still fine; `0.25` would only be slightly firmer |
| None will start | Check the first layer for elephant foot (a lip on the plug's bottom edge or a ring's bottom). Fix that in the slicer, then test again |

These clearances are **UNVERIFIED** until this test has been run. Please record the result.

## 2. Pad + core

1. Stand the pad on the desk, spigot up.
2. Lower the core onto the spigot, bell first.
3. Turn the core **clockwise (seen from above)**, like closing a jar lid. It takes about 2½ turns.
4. Stop when the bell sits flat on the pad and the core stops turning. Hand-tight is enough; do
   not lever on the hook to force it.

The pad is round, so the hook can end up pointing any way. Turn the whole stand to suit your desk.

## 3. Nose + core

1. Hold the core by the body (not the hook).
2. Start the nose's threaded spigot in the top of the core.
3. Turn the nose **clockwise (seen from above)**, about 2½ turns, until its flat ring sits on the
   core's top land. Hand-tight.

## Using it

- Hang the headband on the saddle. It will settle toward the body by itself (the arm rises 4°
  outward).
- **Lift the headphones up, then away.** Like any tall, narrow stand, SKYHOOK can be tipped by a
  sideways tug high up (about 1.3–1.7 N, i.e. the weight of 130–170 g pushed sideways at the
  hook). Hanging weight alone cannot tip it.
- Put it on a flat surface. If your desk is smooth and you want more grip, four small rubber
  or felt dots on the underside of the pad work. They are optional and not needed for stability.
- Headbands 30–50 mm wide were checked. Very wide or very tall headphones: see the limits in
  `PHYSICAL_TESTING.md`.

## Taking it apart

Unscrew the nose and the core anticlockwise (seen from above). Nothing is glued or pressed, so
it comes apart as many times as you like, for moving, cleaning or printing a new colourway.
