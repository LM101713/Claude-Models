# Rebuilding the crank with the new pins (version 3)

For engine #1 only. The 50 engines get machined steel pins, which don't have this problem.

## What went wrong, in 3 lines

1. The first lying-down pins were a hair too fat, so the rod bearings wouldn't go on.
2. I made them thinner by too much (0.36 mm, from one caliper reading). The bearings went on, but the
   **ends became too thin for the D holes**: the 2 little ribs in each hole no longer touched the pin.
3. Loose ends + lost rings + glue = a crank that wiggled, bent and cracked. That was the design, not you.

![old and new pin end](img/crank/pin_end_old_vs_new.png)

## What is new

![gauge, pin, ring card](img/crank/pin_kit_v3.png)

- **A gauge picks the size.** No calipers. You try a rod on 5 numbered fingers and the fit tells us.
- **The pin ends are full size again**, so the ribs in the D holes grip them. No glue, no paper, no tape.
- **The bottom edges are cut back**, so the squished first layer and brim leftovers can't jam a bearing.
- **The screw hole is 13 mm deep** (was 6), so a screw can't hit the bottom and stick out.
- **The rings come on a card.** Snap one off when you need it. They can't get lost before that.
- It's about a quarter stiffer than the last pin (thicker), and the joints are tight, which is where the
  bending really came from.

**How to tell new pins from old ones:** new pins have a **flat strip along the top** as well as the bottom.
Throw the old pins and old loose rings away so they can't get mixed in.

---

## Step 1: print the gauge (about 17 minutes)

File: `PRINT_THIS_FIRST/NEXT_M2h_1_pin_gauge_PETG_LAYER_0.16mm.3mf`

- **PETG**, **0.16 mm** layers, 4 walls, 100 % infill.
- Brim: **Outer brim only, 3 mm width, 0.2 mm brim-object gap.**
- Use the **same printer and the same roll** you will print the pins with. That is the whole point.

Peel the brim off. Don't sand it.

## Step 2: find your number (2 minutes)

Take one **bare rod**. The fingers are numbered **1 (thinnest) to 5 (thickest)**.

1. Try finger **5**. Does the rod slide on **by hand**, all the way to the collar, and spin?
2. If not, try **4**, then **3**, then **2**, then **1**.
3. **Your number = the first finger (coming down from 5) that the rod slides onto by hand.**
   It should not rattle. A tiny bit of play is fine.

Then check the same finger in a crank piece:

4. Push that finger's **end** into the D hole of a crank piece, flat on flat, **only about half way**
   (4 mm). It should get **tight** and **not wiggle**. Pull it straight back out.
   Only half way, because the little ribs in the hole squeeze fully just once: save that for the real pin.
5. Do this in every crank piece you want to reuse (after cleaning it, step 4 below).

| What happens | What to do |
|---|---|
| The rod slides onto a finger, and that finger is firm in the D hole | That's your number. Go to step 3. |
| The rod doesn't go onto **any** finger, not even 1 | Tell me. I'll make thinner ones. |
| The rod is loose and rattly even on **5** | Tell me. I'll make thicker ones. |
| The finger **wiggles** in a D hole | That crank piece is worn or has glue lumps. Clean it again, or reprint that piece (step 4). |
| The finger **won't go into** a D hole with a firm push | Don't hammer it. Check for glue or an old broken pin stub in the hole. Still no? Tell me. |

## Step 3: print the pins with your number (about 20 minutes)

File: `PRINT_THIS_FIRST/NEXT_M2h_2_crankpins_SIZE_<your number>_PETG_LAYER_0.16mm.3mf`
(4 pins and the ring card).

- Same as the gauge: **PETG, 0.16 mm, 4 walls, 100 % infill, same printer, same roll.**
- Brim: **Outer brim only, 3 mm width, 0.2 mm brim-object gap.**

Tell me your number, so I can write it into the design.

## Step 4: take the old crank apart and clean the pieces

1. Take out every crankpin screw.
2. Pull the pieces apart. For a **glued pin**: twist it to crack the glue, then push it out from behind
   with the **2.5 mm hex key** through the screw tunnel.
3. A pin that will not come out: nibble its **collar** off with the flush cutters, slide the rod off,
   and reprint that crank piece.
4. Scrape old glue and paper out of each D hole with a small flat screwdriver.
5. Test each D hole with **your gauge finger** (step 2, point 4).

**Reprint for sure:** the **08-270** in PETG (yours is PLA, and its hole is too tight for a full-size pin):
`NEXT_M1f_segment270_PETG_LAYER_0.16mm.3mf`, 1 h 45 min, no brim.
**Reprint only if a D hole stays loose or lumpy:** `NEXT_M1c_crank_webs_PETG_LAYER_0.16mm.3mf` (one end web,
06-90, 07-180; delete the ones you don't need in Bambu Studio). No brim. The front and the rear end web
are the same part. A new end web needs its 3 heat inserts again (and the rear one its magnet).

## Step 5: build it (no glue anywhere)

Rules for every joint:

- **Flat on flat.** The pin's flat goes on the flat side of the D hole.
- **A ring on each pin end**, between the rod and the crank piece. Snap it off the card right then.
- Push until the ring touches the crank piece. A firm push by hand; if it needs more, squeeze it
  slowly in a vise or clamp with something flat on each side. **Never hammer.**
- Then the **M3 x 8 screw** down the tunnel, until the head sits flat. Snug, then stop.
  (If you have M3 x 10 or M3 x 12 screws, use those: they reach deeper into the pin. Nothing longer.)
- After each joint: the 2 rods spin freely and have a small gap to the crank piece. Try to twist the
  two pieces against each other: **nothing moves.**

Order (same as `docs/ASSEMBLY.md` stage B):

1. **Load the 4 pins:** bare rod on the **front** half, piston rod on the **rear** half, grooves to the
   front, a ring on each end.
2. Front end web + pin 1 (front end).
3. 06-90 + pin 2, into the **engraved** face. Same for 07-180 + pin 3 and 08-270 + pin 4.
4. Join them: 06-90's plain face onto pin 1, 07-180 onto pin 2, 08-270 onto pin 3, rear end web onto pin 4.

## Step 6: check it

- Lay the crank in the two V-blocks (coupon T7) or roll it on the table: it turns evenly, no hop.
- All 8 rods swing freely.
- All 8 screw heads sit flat at the bottom of their tunnels.

Then it can go back in the crankcase.
