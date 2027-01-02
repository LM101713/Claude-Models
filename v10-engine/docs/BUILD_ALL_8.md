# Build the engine with all 8 pistons

For engine #1. This replaces the order in `BUILD_GUIDE.md` parts C to G (that one was for half an engine).
The order was checked in the computer. It hasn't been built this way yet.

**Do one part at a time. Stop at each ✅ and tell Claude how it went.**

**The big change:** build the crank with **bare rods**. The pistons go on after. It's lighter, easier to
hold, and you can start before the new pistons are done.

---

## Part 0: get ready (do these first, they save pain later)

**Print:** `NEXT_M1d_front_shaft_steel_core_PETG_LAYER_0.16mm.3mf`. PETG, 0.16 mm, 4 walls, 100 % infill,
no brim, 50 min. Put the **plug** into the round plate first (the hole goes right through). Then super-glue one **3 x 60 steel rod** in from the tip, until it stops against the plug.
Do it now: changing this shaft later means taking the engine apart.

**Heat inserts** (outside or by an open window, 450 °F). Skip the ones that are already in.

| Part | How many |
|---|---|
| each new end web | 3 (so 6) |
| Bank B, top face | 6 |
| crankcase, **underneath** (they hold the oil pan) | 4 |
| Head A and Head B, on the **outer side** (they hold the header plates) | 2 each (so 4) |

Do all of them now. Later you'd have to hold the finished engine upside down.

**Magnets:** 1 in the little pocket in the **round edge** of each end web. One drop of super glue.

**Loosen the rail holes.** The 8 long rods (rails) slide into small holes. I drew those holes too tight,
like the piston holes. Fix them now while the parts are loose:

1. Use the **short tungsten 3.0 mm** reamer, or a normal **3 mm drill bit** that you turn with your fingers.
   **Not the long steel one:** its tip is skinny, and these holes are closed at the bottom, so the last
   bit would stay tight.
2. **Valley beam:** 8 small holes, 9 mm deep. Turn it **clockwise** with your fingers, going in
   *and* coming out. Stop when you feel the bottom.
3. **Head A and Head B:** 4 small holes each in the flat bottom, only 3.5 mm deep. Same thing, gently.
4. Blow the dust out. Push a rail **all the way** into each hole, with your fingers, and measure what sticks out:

| Hole | This much of the rail sticks out |
|---|---|
| valley beam | **51 mm** |
| Head A, Head B | **57 mm or less** |

More than that? The rail isn't at the bottom yet. Ream that hole again.

**Try the bank pegs (2 minutes).** Each bank has **2 short round pegs** on its bottom. They go into the 2 biggest holes
in each side of the valley beam. One side of the beam prints those holes a hair too small.

1. Hold the valley beam against **Bank A**. Both pegs must drop in with your fingers, all the way.
2. Turn the beam to its other side. Try **Bank B** there.
3. Too tight? Wrap **220 sandpaper** round each peg and turn it a few times. Try again.
4. **Never hammer it.** A bank that sits 2 or 3 mm too high makes the pistons rub.
5. Mark which side of the beam goes with which bank.

**Two quick checks (5 minutes):**
- **Rods:** lay a rod flat on the table and push a long rail through its small hole. It must stand **straight up**.
  Hold the corner of a box next to it: more than **1 mm** off at the top = tell Claude (that piston would rub).
- **Bank A and Bank B:** push an M3 screw through the 5 deep holes, to clear out any strings.

✅ **Check 0:** a rail goes to the bottom of all 16 holes by hand. Both banks drop onto the beam by hand. Inserts are flat. Magnets are stuck. Rods are straight.

---

## Part 1: the crank, with bare rods

> **Wait:** there is an easier crank now, one print, rods click on: `v2/easy_crank/EASY_CRANK.md`. If its small test is good, use that and skip part 1.

![order](img/build/08_crank_order.png)

Write **1 to 8** on the rods. Lay everything on the table, front on the left:

**long shaft, end web, pin 1, 06-90, pin 2, 07-180, pin 3, 08-270, pin 4, end web, short shaft**

| Pin | Front rod | Rear rod |
|---|---|---|
| 1 | 1 | 2 |
| 2 | 3 | 4 |
| 3 | 5 | 6 |
| 4 | 7 | 8 |

**Rules for every joint:**
- The **groove** on every rod faces the **front**.
- One **ring** on each end of the pin, after the rod. Snap it off the card when you need it.
- The flat on the pin goes on the flat in the hole.
- Push straight, by hand or slowly in a clamp with wood. **Never hammer.** Stop when the ring touches.
- Then the M3 x 8 screw from the other side. Slowly. Stop when the head touches.

**Steps:**
1. **End web** (insert side down) + **pin 1**, front end in. Screw.
2. **06-90**, number side up + **pin 2**, front end in. Screw.
3. **07-180**, number side up + **pin 3**, front end in. Screw.
4. **08-270**, number side up + **pin 4**, front end in. Screw.
5. Join them: plain side of **06-90** onto pin 1. Then **07-180** onto pin 2. Then **08-270** onto pin 3.
   Then the other **end web** onto pin 4. One screw each time.
6. Shafts: a small plug in each shaft, **long shaft on the front**, short on the rear, 3 screws each.
   They only fit one way round.

![joint](img/build/09_crank_joint.png)

**Stop after the first joint** and send Claude a photo. A wrong pin is very hard to pull out.

✅ **Check 1:** order is 06, 07, 08 from the front. All 8 rods swing by themselves. Nothing twists.

---

## Part 2: the 8 pistons

Each piston first gets its **2 bushings** in the lug (the little tube on the side), and a rail must slide
through both.

![pistons on the crank](img/build/50_pistons_on_crank.png)

Put the crank on the table with the **long shaft toward you**.

| Rods | Where they go | Lug |
|---|---|---|
| 2, 4, 6, 8 | lean **left** (Bank A) | on the **right** side |
| 1, 3, 5, 7 | lean **right** (Bank B) | on the **left** side |

**Easy way to remember: all 8 lugs point to the middle.**

For each piston:
0. Try the wrist pin in the rod first. It must **slide through by itself** and the rod must swing on it. Stiff?
   Turn the 3.0 reamer through once, clockwise, and add a drop of oil.
1. Piston over the top of the rod. Check the lug side.
2. Push the wrist pin through. Middle it: 12 mm in from each side.
3. Tip the piston to one side, about halfway. Now a straight screwdriver reaches the 2 small holes
   underneath. **One M3 x 8 in each.** Stop when it touches.
4. Write the number inside the piston.

✅ **Check 2:** 8 pistons on, 16 screws in, every piston rocks freely, all lugs point to the middle.

---

## Part 3: into the crankcase

![into the case](img/build/51_all_8_into_crankcase.png)

1. Find the **rear** of the crankcase: the small pocket underneath is at the rear.
2. Lower the crank straight in. Long shaft to the **front**. Ask someone to hold the pistons apart.
3. Slide the **valley beam** in from the **front**, between the two rows of rods, until it's level at both
   ends. It can't go in from the top.
4. An **end plate** on each end, bearing on the shaft. 6 screws each. Do them a little at a time.

![beam](img/build/12_valley_beam.png)

✅ **Check 3:** the crank turns by hand. It slides front to back about half a millimetre (that's right).
**It doesn't slide at all, or it's stiff?** Take the rear end plate off, put a ring of thin card (like a business
card) between it and the crankcase, and screw it back on. Never force it.

---

## Part 4: Bank A, then Bank B

Do all of this for **Bank A** first. Turn the crank and check. Then do the same for **Bank B**.

1. Turn the crank so no piston on that side is at the very top or bottom.
2. Tip the engine so that side's pistons point **straight up**.
3. Lower the **bank** over the 4 pistons. Pegs down, windows to the outside. The 2 highest pistons go in
   first. **Don't push.** If it stops, lift it and wiggle the crank.
4. 5 screws. Put a bit of **tape** on the key so the screw sticks to it, for the **front** screw of Bank A and the
   **rear** screw of Bank B. In those two holes a loose screw can fall into the cylinder.
5. Drop in the **4 rails**. Each goes through the 2 bushings and into the beam. It ends up **3 mm** above
   the top. One drop of sewing-machine oil on each.
6. **Turn the crank 2 times by hand.** Look through the windows: no piston may touch a wall.
7. **Head** on, over the 4 rail ends. 6 screws.

![rails](img/build/15_rails.png)

✅ **Check 4: turn the whole engine 2 full turns by hand.** Smooth, no clicks. **Send a video!**

**Next:** the hall sensor, the oil pan and the motor: `docs/ENGINE1_WHATS_LEFT.md`, stage B. Don't tape the hall
sensor in before that: its legs stick out underneath and would get crushed.

---

## If something won't go

| Problem | Do this |
|---|---|
| A rail stops halfway | Turn the crank a tiny bit. Still stuck? Pull it out and ream that hole again. |
| The bank won't go down | One lug isn't in its slot. Lift, look from the top, try again. |
| The bank stops 2 to 3 mm too high, but all lugs are in | The 2 pegs are too thick. Bank off, sand the pegs (Part 0). Don't pull it down with the screws. |
| A rod got stiff after a joint | Tell Claude which pin. Don't push more. |
| You need to push really hard | **Stop.** That means something is wrong. Send a photo. |

## Parts you need

8 rods with bearings and bushings, 8 pistons with 16 bushings, 8 wrist pins 3 x 20, 4 crankpins size 5,
8 rings (+ spares on the card), 9 steel rods 3 x 60, 2 magnets, 20 heat inserts.
**M3 x 8 screws: 66** (8 crank, 6 shafts, 16 pistons, 12 end plates, 10 banks, 12 heads, 2 spare).
