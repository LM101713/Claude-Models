# v2 test prints

These show if the new design for the 50 works **before** anyone prints 100 hours or orders steel.
Engine #1 comes first. This can wait until it runs, or fill a quiet printer.

**Two kits.** Kit 1 is small. Kit 2 is a real one-cylinder engine you turn by hand.

**Settings:** the plate files hold only the shapes. In Bambu Studio open the **Objects** list, click **each part** and type in its walls, infill and
brim from `PRINT_LIST.md`. Then save the plate as a project.

---

## Kit 1: rod, piston, crank joint (about 2 h 30 of printing)

**Print** (files in `v2/parts/plates/`, settings in `PRINT_LIST.md`): **K1a, K1b** in ASA, **K1c** in PETG.

**You also need**

| What | Have it? |
|---|---|
| **M2.5 x 10** socket head screws, 1 small pack (and a few **with a nylon spot**, if your parents find them) | new |
| 2 screws **M3 x 10** and 2 **spring washers** M3 (the narrow kind, DIN 7980) | new |
| 1 bearing 686, 2 more for the crank joint | yes, from engine #1's spares |
| 5 bronze bushings 3 x 5 x 4, one 3 x 20 pin, one 3 x 60 rail | yes |
| M3 x 8 screws, 2 hex keys (2.0 and 2.5 mm) | the 2.0 key is new |

**1. The ladder T16** (5 minutes)
1. Turn an M2.5 screw into each of the 5 small holes. Which is the **tightest one that still goes in with two fingers on the key**?
2. Push a bushing into each of the 3 round seats. Which one holds it but still goes in with your **thumb**?
3. Write down both numbers. Good: **20** for the screw, **12** for the bushing. Another number? Tell Claude, that's one line to change.
4. The big end on the ladder: colour its 2 flat joint faces with a **red felt pen**. Bearing in, cap 09C on, 2 screws. At what point does the
   red line in the joint disappear? Then turn on until the thread strips. If you have the torque screwdriver, write down both numbers.

**2. The rod** (10 minutes)
1. Red pen on the rod's 2 joint faces. Cap on the bare rod, line to line. Two screws, in turns, until they suddenly go stiff. Stop.
2. Look at the joint: **no red, no light**. A hair line above each ear is right.
3. Screws out. Put the 686 bearing in the rod. Cap on again, screws in.

✅ The bearing spins freely and doesn't slide sideways in the rod. Nothing cracked.

**3. The piston** (5 minutes)
1. Piston upside down. 4 bushings into the round tower, a rail through them.
2. Pin through the rod, half out on each side. Drop it into the slot.
3. Keeper on, two M3 x 8. Rail out.

✅ No force anywhere. The rod swings by itself. The rail slides through by its own weight.
Now take it all apart and put it back together. **Time it.** It should take under 3 minutes.

**4. The crank joint T15A + T15B** (10 minutes)
1. A thin skin closes the screw hole of **T15A**. Push an M3 x 10 through it, from the side without writing. Shake the small disc out.
2. Thin end of the printed pin into **T15A** by hand: it goes in about 4.6 mm, then stops and stands straight.
   The **thick** end must **not** go in.
3. Bearing, spacer, bearing on the pin. **T15B** on the thick end. One **M3 x 10 with a spring washer** from each side.
4. The screws pull it together with **two fingers** on the key, until they stop hard. Not with the whole hand: that crushes the plastic.

✅ Both bearings spin. The gap between the two plates is **13.0 to 13.1 mm** on both sides. Twist it by hand: no play.
Then hold T15A in a vise, T15B's arm level, and hang a **half full 1 litre bottle** on its hole. Nothing may turn.

**Send Claude:** the 2 ladder numbers, the point where the red disappeared, the gap, a photo, and anything that was annoying.

---

## Kit 2: the one-cylinder engine (about 12 h of printing, only after kit 1 is good)

**Buy:** a **300 mm caliper** (about $30). The small one can't measure the gauge.

**1. Shrink gauge T0: print it first, alone** (plate **K2a**)
1. The next day, when it's cold, measure both arms with the big caliper. They are drawn **216.5 mm** long.
2. Divide what you measure by 216.5, then times 100. Example: 215.2 is **99.4 %**.
3. Type that in Bambu Studio (filament settings, **Shrinkage XY**) and write it on the roll.
4. Print T0 once more. Good: both arms **216.2 to 216.8**.

**Now print the rest from the same roll:** **K2b, K2c, K2d, K2e** in ASA, **K2f** and **K2g** in PETG (K2g: first layer 0.2, then 0.1 mm layers). Use the rod, piston, pin and long screws from kit 1.

**Then 14 heat inserts:** 3 in 05F, 6 in the front end of 01T and 1 on its side B, 2 in the top of 03T, 2 in the floor of 01M.

**2. The slice of the block 01T**

| Try this | Good |
|---|---|
| Measure how wide the open floor is, **5 mm down** inside it, at the wide part | 51.0 mm. **51.4 or more**: tell Claude |
| Bank slice **03T** onto side **B** | the peg drops in by hand, the bank sits flat |
| A rail into the small hole | drops to the bottom by itself, **no reaming** |
| End plate on, with a 608 bearing in it | goes on by hand, 6 screws start by hand |

**3. Build the one-cylinder engine**

You also need: 2 bearings 686, 1 bearing 608, a second rail 3 x 60, plug P2P from engine #1, 14 screws M3 x 8, 100 mm of M2.5 threaded rod, tape, glue.

1. **Front shaft P2FB:** plug P2P in, glue the second rail down its middle. Let it dry.
2. **Crank piece:** `BUILD_ORDER.md` step 6, points 1 to 4, with **05F**, the printed pin, 2 bearings and the spacer between them. Then **06** on the
   thick end of the pin, second M3 x 10 with its spring washer.
3. Lay **01T** on its sloped side **A**, the open floor up. Crank piece in through the floor. End plate with the 608 on, 6 screws.
4. Wind tape round the shaft, tight against the inner ring of the bearing, until it is 12 mm thick. It stops the crank from sliding back.
5. Bank slice **03T** on side **B**: peg and **one** screw. Rail in.
6. The rod: `BUILD_ORDER.md` step 12, points 3 to 11.
7. Head slice **30T** on top, 2 screws. It holds the rail. Now turn the crank by hand.

✅ It turns smoothly, with no click and no tight spot. The rod can still move a little sideways at the piston.

**4. The centre catch: 01M, D34, 01C and 2 strips S1** (10 minutes). This is what holds the crank in a bump.
1. Strip **S1** in the V of **01M**, thick part down in the V. Lay **D34** on it (it plays the crank). Now it sits exactly right.
2. Pull the strip out by one end and put it in again. Does it slide?
3. **Leave this strip in.** Cap **01C** on: 2 screws M3 x 8 with 7 mm washers.
4. Push a thin end of the **second** strip through the slot in the cap, to the left and to the right.

✅ The second strip slides in on both sides, up to where it gets wider. D34 turns by its hexagon without scraping on the cap.

**5. The drawer T41:** the two pieces slide together by hand, all the way, and come out again without a tool.

**Send Claude:** a video, the numbers, and what was hard to do. Then the first whole block can be printed.

---

## After that, before anything is ordered for 50

- [ ] One real set of the steel parts (4 pins, 4 spacers, 2 shafts) from a machine shop. Parents order it.
- [ ] One whole crank. Measure its wobble. Then **8 hours at 65 °C** (a heated printer chamber can do that), cool down, check every screw and the wobble again.
- [ ] Pack one crank in a dummy block and drop the box 30 cm. Measure the wobble again.
- [ ] Ask the shop what a crank in one piece of metal would cost. It could replace 21 small parts.
- [ ] First whole v2 engine: jam test T7b (`docs/STRESS_TEST.md`), then the 48 hour burn-in.
