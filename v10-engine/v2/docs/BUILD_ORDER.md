# v2: how to build one engine

For the 50, not for engine #1. **Nobody has built this yet.** It was checked in the computer only.
The one-cylinder test engine (`TEST_KIT.md`, kit 2) comes first.

**Three rules**
1. Do one step at a time. Stop at every ✅.
2. **Nothing needs force.** If it does, something is wrong: stop.
3. Never point an open deck **down** while its rails are in. They fall out.

About 8 hours per engine when you know how, about 18 hours the first time. Times below: practised / first time.

## Tools on the table

| Tool | For |
|---|---|
| Hex driver **2.0 mm**, thin shaft at least 35 mm long, magnetic | the small M2.5 screws in the rods |
| **Torque screwdriver**, 0.10 to 0.30 N m | **0.10** for the small screws in the rods, **0.30** for the crank and the centre cap |
| Hex driver **2.5 mm**, shaft at least 80 mm long | all M3 screws |
| Hex keys 2.5 and 1.5 mm | tight corners, pulley screws |
| Bits 2.0 and 2.5 mm for the torque screwdriver; the 2.5 one thinner than 5.5 mm over its first 28 mm | the crank screws sit deep |
| 2 spare 608 bearings | they stay with the crank bed |
| **2 handles**: M2.5 threaded rod, 100 mm long | pulling the rods home |
| **Crank bed** CJ1 to CJ4 and **gauge** CJ5 (printed) | building the crank straight |
| **Centre strip** S1 (printed, very thin, the middle is a bit thicker) | holds the middle of the crank, then checks the gap |
| 2 plain M2.5 x 10 screws, a red felt pen | cutting the threads of the rod caps, seeing if a cap is shut |
| **Cradle**: a board 170 mm wide with two wood strips on it, 20 mm high, 214 mm long, **74.5 mm** apart | holds the engine on its side |
| Caliper (the **300 mm** one), small spring scale (up to 500 g), towel, tape, light oil, super glue | |

---

## Bench jobs (helpers can do 1 to 3)

**1. Clean the parts** (30 / 60 min). Brims off. Nothing rocks on a flat table.

**2. Heat inserts** (60 / 120 min). **81** in all. Which part gets how many: `HELPER_JOBS.md`, job B.
✅ Flush, and an M3 screw goes in by hand. In **05F** and **05R**: flush or a hair deeper, **never** sticking out, or the shaft stands crooked.

**3. Magnets** (25 / 40 min). **43** in all: the same places as `docs/ASSEMBLY.md` step A3, but only **one** in the crank, in the rim of **05R**.
One tiny drop of super glue in every pocket.
✅ Every cover pulls on. None pushes away.

**4. Rods: 8 x 09U with cap 09C** (25 / 50 min)
1. Colour the rod's **2 flat joint faces** with the red felt pen.
2. Put the cap on the **bare** rod. The line on the cap meets the line on the rod.
3. Your 2 **plain** M2.5 x 10 screws, in turns, until they suddenly go stiff. Then stop. This cuts the thread.
4. Look at the joint: **no red, no light**. A hair line above each ear is right.
5. Screws out (they go back in the tool box). **Keep each rod with its own cap.**
6. Push 1 bronze bushing into the small end with your thumb. **Never glue it.**
7. Put **one** new screw (with the nylon spot) into the cap, in the hole of the **low** ear, until its tip is level with the flat face.

✅ A 3 mm pin drops through the bushing.

**5. Pistons: 8 x 10 with keeper 10K** (25 / 50 min)
1. Piston upside down (flat top on the table).
2. Drop **4** bushings into the round tower. Push a rail through them.
3. Pin through the rod's small end, half out on each side.
4. Drop it into the slot. Round tower **away** from you, the number 09U on the **right**.
5. Keeper on top, over the rail. Two M3 x **8** with the nylon spot, in turns. Rail out.

✅ The rod swings by itself. The rail slides through by its own weight. In a row of 8, every number is on the right.

**6. Crank** (60 / 150 min). Bearings on it, **no rods**. Picture of the crank bed: `v2/renders/crank_jig.png`.

*On the table*
1. Parts 05F, 06, 07, 08: a thin skin closes the screw hole. Push it out from the side **without** writing: in 05F with an M3 x 10, in
   06, 07 and 08 with the long driver (it sits 26 mm deep). Shake the small discs out.
2. On each pin: bearing, spacer M06B, bearing.
3. The **thin** end of a pin into **05F, 06, 07 and 08**, on the side **with** the writing. It stops after 4.6 mm. Pull it in from the other
   side: one **M3 x 10 with a spring washer**, **0.30 N m**. Not tighter: a full hand turn crushes the plastic.
4. Long shaft M02FB onto **05F**, short shaft M02RB onto **05R**. 3 screws each: M3 x **8** with the nylon spot, no washer, 0.30 N m.
   **The screw's head must touch.** Does the driver click before that? The nylon eats some of it: set it higher until the head touches, then
   0.15 more.

*In the crank bed* (front of the engine on your left, all writing to the right)

5. Lay 05F in: shoe **CJ3** under the thick part of its shaft, a spare 608 with shoe **CJ4** on the end of the shaft.
6. Slip 06 onto pin 1 by hand until it stops. Shoe **CJ2** under its round part. Turn the crank so this pin is on top. Your left hand presses the
   crank into the corner, your right hand turns the screw: M3 x 10 with a spring washer, **0.30 N m**. Wait 20 seconds, once more.
7. **Check it right away.** Take that shoe out. Push the gauge **CJ5** against the posts, its nose on the round part. Turn the crank once and
   count the teeth. More than 2 (part 07: more than **1**)? Loosen that screw 3 turns, press harder, tighten again.
8. The same with 07, then 08, then 05R (its shaft gets the other shoe CJ3). Once the next part is on, you can't reach the screw before it.

Keep the 8 long screws in one bag with the washers. A long one in a piston's keeper hits the bottom before it holds.

✅ Only the two 608s in their shoes: **1 tooth or less** on the round middle of part 07, 2 or less everywhere else.
**13.0 to 13.1 mm** between the webs at every pin, on both sides. **218.3 mm** (0.3 more or less is fine) from shoulder to shoulder.
All 8 bearings spin without a sound.

**7. Pan** (12 / 25 min)
1. Motor into the pan: 4 screws with 7 mm washers, just started.
2. Hall sensor into holder 41H. Push the holder up through the pan. 1 screw.

**8. Stand** (20 / 40 min). Power jack, switch, knob and START into the plinth. Plinth (2 screws) and 4 brackets (8 screws)
onto the stand plate.

**9. Wires and board** (75 / 160 min). 6 leads made and checked with the meter. Board onto the tray 41T, 4 screws,
**USB end at the door**.

---

## The engine

**10. Banks on** (10 / 20 min). Block on the table on its own floor. Both banks on, 5 screws each. **No rails yet.**
✅ The banks sit flat all round without pushing.

**11. Crank in** (12 / 25 min)
1. A 608 bearing into each end plate, from the inside. Only the one for the **front**: 1 tiny drop of super glue on its outside rim.
   Never inside the bearing.
2. Block upside down. Find the word **FRONT**.
3. Lay the **centre strip S1** across the V in the middle of the block. Its thick part goes down into the V. **Tape** both ends to the
   floor of the block, left and right.
4. Lay the crank in from above, **long shaft to the front**. It only goes all the way down one way round. Its round middle rests on the strip.
5. Slide each end plate on, the glued bearing in **front**. Lift the plate a little until the holes line up. Start all 6 screws by hand.
   Hold the crank down on the strip, then tighten.

**The strip stays in until all 8 rods are on.** It holds the crank while you push on the screws.

✅ The crank turns. It slides **0.7 to 1.6 mm** back and forth. No play at all? The block is too short: stop, tell the builder.

**12. Bank A: rods 2, 4, 8, 6** (20 / 60 min)
1. Engine into the cradle, bank **B** down. Its **rear** end points at you: one hand works at the top of the bores, one hand at the open floor.
   Counted from the front, bank A has cylinders 2 4 6 8, bank B has 1 3 5 7.
2. 4 rails in. **3 mm** must stick out. One drop of oil on each.
3. Turn the crank until the pin of the first rod points **straight into its bore**.
4. Screw a handle into the rod's **tall** ear hole, about 6 turns.
5. Feed the handle and the rod in over the rail. Pull the rod home with the handle. Hold it to its **flat** side while you pull.
6. Measure: the piston must be **1.0 mm below the deck**. Level with the deck? Pull back and try again.
7. Now push the rod to its **number** side until it stops.
8. Turn the crank a quarter turn so the pin goes **up**. Keep pulling on the handle.
9. Slide the cap down the handle. Line meets line. Tall ear on top.
10. First screw: turn it **backwards** until it clicks into its old thread. Then in.
11. Handle out. Second screw in. Both to **0.10 N m**. Look along the crank, past the round end of the web: **no red** between the two
    triangle points (picture: `v2/renders/rod_cap_home.png`).
12. Spin the bearing with your finger. The crank is now right for the next rod. Do 4, then 8, then 6.

**13. Head A on** (5 / 10 min). Lift the engine out and stand it **upright** on its own floor. Head **A**: the 4 rails hang a bit low.
Start the head low, catch all 4 rail ends, then push it up onto the deck. 6 screws.
✅ The letter on the head matches the bank: **A = 2 4 6 8**, **B = 1 3 5 7**.

**14. Bank B: rods 1, 5, 7, 3** (20 / 45 min). Cradle again, head **A** down, this time the **front** end points at you. Rails, then the same 12
steps. The pin goes **up** again.

**15. Head B on** (8 / 15 min). Upright again. Head **B**, 6 screws. Then:
1. Count the screws: 16 small ones used, none left over.
2. Shake the engine gently. Only the crank may knock, nothing else.
3. Look at the magnet on the crank. Is a screw stuck to it?

✅ Turn it 2 full turns by hand. Smooth, no click.

**16. Centre cap and pan** (12 / 25 min). Engine upside down on both heads, on a towel.
1. Tape off. Turn the crank to where it turns easiest. **Pull the strip S1 out** by one end.
2. **Centre cap 01C** over the round middle of the crank. 2 screws M3 x 8 with the nylon spot and 7 mm washers, **0.30 N m**
   (the head must touch, see step 6).
3. Push a **thin end** of the strip through the slot in the cap, once to the left, once to the right, holding it close to the cap. It must slide in
   on both sides up to where the strip gets wider. Does it stick on one side? Loosen the 2 screws, push the cap **towards that side**, tighten.
   Do that at **4 places** of a full turn. Then put the strip away: it must not stay in the engine.
4. Pan on, the word **FRONT** to the long shaft. 4 screws with 7 mm washers, from inside. It only goes on one way round.

✅ Turn it by hand again: still smooth. From now on it stands on its pan, not on the block.

**17. Belt** (12 / 30 min). Still upside down.
1. Spacer M04 on the front shaft.
2. Belt round **both** pulleys on the table. Slide both on together, hubs to the engine. Small pulley 2 mm in front of the pan (a nickel).
   Tighten its 2 small screws.
3. **Pull the crank forward.** Tighten the 2 small screws of the big pulley. Now the crank can't slide back and forth any more.
4. Tighten the 4 motor screws until the motor only moves when you push it. Hook the spring scale on the middle of one side of the belt and pull
   **sideways**: at **200 g** it must move **3 mm**. Push the motor a little, measure again, until it's right. Then tighten the 4 screws. Too tight
   bends the crank.

**18. Pipes** (15 / 30 min). Header plates (4 screws), 8 pipes, 2 collectors.

**19. Stand** (25 / 60 min). Stand onto the upside-down engine, the **speed knob at the end with the belt** (it also fits the wrong way round).
8 screws into the sides of the pan. Leads through the hole in the plate,
along the channel, 3 cable ties, into the pan. Plugs hang out at the back. Floor panel through the stand's opening, 4 screws.

**20. Turn it over** (8 / 20 min). It's heavy (about 3 kg): hold the stand plate. Tray half in, one hand under it.
**Don't pull it out past the word HOLD.** 6 plugs in, slide it shut, 1 screw.

**21. Tests 1 to 3** (20 / 45 min): `docs/WIRING_GUIDE.md`. Do them while the front is still open.

**22. Covers** (12 / 25 min). Front cover, front pulleys, damper, back cover, plug boots, valve covers, intake.
Then the 48 hour burn-in: `docs/BURN_IN.md`.

---

## Repairs

| What | Time | How |
|---|---|---|
| **Board** | 10 min | Adapter out. Back cover off. 1 screw. Hold the tray, 6 plugs, 4 screws. The engine stays standing. |
| **Hall sensor** | 15 min | Like the board. Then the holder's 1 screw through the back opening. Have a finished spare ready. |
| **Belt** | 25 min | Front off. Loosen 4 motor screws and 4 small screws. Both pulleys and the belt come off together. |
| **Motor** | 45 min | The belt job. Then tray, floor panel, 4 motor screws. It comes out at the bottom. |
| **One rod bearing** | 3 hours | The belt job first. Then pan, motor and stand come off as one piece. Engine upside down, centre cap off, all 16 rod cap screws out, both end plates off, crank straight up and out. Put in a **spare crank** (strip S1 in first). Heads, pipes, pistons and rails stay on. |

**Opening a crank joint:** screw out, washer off. Screw back in until it touches, then 7 turns out. Push on its head with a 5 mm rod.
Never pull the pieces apart by hand.
