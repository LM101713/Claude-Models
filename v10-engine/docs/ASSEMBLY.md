# Assembly instructions (V8, production)

One engine, in build order. Rewritten 2026-11-28 for the V8 (the old version was for the V10).

**How proven each stage is:**
- **Stages A to D** are what engine #1 has been built with (the motion test, `docs/BUILD_GUIDE.md`,
  which has the pictures). They change only where production uses steel or metal instead of printed
  stand-ins.
- **Stages E to H** are written from the CAD and **have not been built yet**. Engine #1 will correct them.

Times are left blank until engine #1 has been timed. Every stage ends with checkboxes: don't start
the next stage until all of them are ticked. Copy them into the engine's QC record (`docs/QC_CHECKLIST.md`).

Part numbers: printed `01`-`48`, machined `M01`-`M06`, bought `H#` / `E#` (`docs/BOM.md`). Every
screw is the same **M3 x 8** socket head: 104 per engine.

> **This guide is for engine #1's design.** The 50 are planned with the new parts in `v2/` (rods with caps, one-piece
> block, board drawer): `v2/README.md`.

## Words used here

- **Front** = the end with the long shaft and the pulleys. **Cylinder 1 is at the front.**
- **Bank A** = left side seen from the front, cylinders **2, 4, 6, 8**. **Bank B** = right side,
  cylinders **1, 3, 5, 7**.
- **Flush** = level with the surface. **Snug** = tightened until it stops, then no more.

## Tools

| Tool | Used for |
|---|---|
| Soldering iron with the M3 insert tip, 245 °C | inserts (ASA) |
| Flat steel block | pressing inserts flush while they cool |
| M3 washers, 7 mm wide, 4 | under the 4 motor screws |
| Vise with soft jaws, or a small arbor press | bearings, bushings, crankpins, magnets |
| 3 mm H8 hand reamer | piston wrist-pin holes |
| 2.5 mm hex driver, low-torque electric screwdriver or torque driver | all M3 screws |
| 1.5 mm hex key | pulley grub screws |
| Digital caliper | checks |
| Multimeter | wire and board checks |
| Reference magnet stuck to a tile, marker | magnet polarity |
| Light oil with a needle tip | rails |
| USB cable + PC | firmware (`docs/FIRMWARE_INSTALL.md`) |

## Screws, torque and threadlocker

- **Screws into brass inserts:** snug, about **0.4 N m**. Plastic threads strip easily; brass ones don't, but the insert can spin out of the plastic if you lean on it.
- **Crankpin screws:** **0.15 N m** into the steel pins (tapped M3). On printed test pins: turn slowly, stop when the head touches (D93).
- **Threadlocker:** **Vibra-TITE VC-3** (dries on the thread, plastic-safe) is the production choice: coat a tray of screws, let them dry 30 min.
  Anaerobic threadlockers (Loctite 2xx) can crack ASA: if one is used, only a tiny dot on screws going into **brass inserts**, never near
  bare plastic, and only after a test on a spare part (insert in, screw in, wait a day, look for cracks or white marks).
- After tightening: a paint-pen dot across each screw head and the part (torque stripe). QC checks they're unbroken after burn-in.

---

## Stage A: part preparation (batch work)

Helpers can do this stage: `docs/jobs/JOB_2_PARTS_PREP.md`.

### A1 Inspect printed parts
- [ ] Every part on the plate list is there, ASA, the right colour.
- [ ] No warping: crankcase, banks, heads, pan and stand plate sit flat on a flat surface without rocking.
- [ ] Holes and crush ribs clean: no strings, no elephant foot in bores. Trim with a deburring tool; **never drill a crush-rib hole.**
- [ ] Brims removed.

### A2 Heat-set inserts (76)
Iron at 245 °C, insert on the tip, let it sink until about 0.5 mm still shows, then press the flat
steel block on it for 5 s: it ends up flush to 0.2 mm below, and square. The method in full:
`docs/HEAT_INSERTS.md`. Pictures of every part: `docs/img/build/40` to `46`.

| Part | Inserts |
|---|---|
| 01 crankcase (bank ends, end plates, pan) | 16 |
| 02 valley beam (banks, end plates) | 10 |
| 03 cylinder banks (head screws) | 6 each = 12 |
| 05 crank end webs (main shafts) | 3 each = 6 |
| 30 / 30B heads (header flange plates) | 2 each = 4 |
| 40 pan (floor panel bosses, bracket bosses) | 14 (engine #1's printed pan: 12, leave the 2 middle floor holes empty, D129) |
| 41 floor panel (board standoffs) | 4 |
| 47 / 47B bracket feet | 2 each = 8 |
| 48 controls plinth (the 2 pillars) | 2 |

- [ ] All 76 flush or just below, square, no plastic pushed up around them.

### A3 Magnets (44)
Magnets only attract one way round. **Fixed parts (heads, intake base, end plates): north pole out.
Covers (valve covers, intake lid, front cover, bellhousing, accessory module): south pole out.**
Check each one against the reference magnet, then 1 tiny drop of super glue in the pocket and press it in flush.
Every magnet is glued: a loose one is dangerous if somebody swallows it.

| Pair | Magnets |
|---|---|
| valve covers: 4 in each head + 4 in each cover | 16 |
| intake lid + intake base | 8 |
| front cover + front end plate | 6 |
| bellhousing + rear end plate | 6 |
| accessory module + its cover | 6 |
| hall magnet, rim pocket of each end web (either way round, 1 drop of super glue) | 2 |

**Front cover and bellhousing:** their 3 magnet posts are thin. The magnet **drops in**: one drop of super glue, don't press.

- [ ] Every cover snaps onto its seat and holds. None push away.

### A4 Rods (8) and pistons (8)
- [ ] **Rods 09:** a 686ZZ bearing pressed into each big end, flush on both sides; a bronze bushing in each small end, centred, with a 3 mm pin through it as a guide.
- [ ] **Pistons 10:** each wrist-pin hole **reamed to 3.0 mm** with the H8 reamer (clockwise only, also while pulling out). A bronze bushing pressed into each end of the side lug, flush. A 3 mm rail slides through both lug bushings by hand, no play you can feel.
- [ ] **End plates 04:** a 608ZZ pressed in from the inside face until it stops on the lip, square.
- [ ] Every bearing turns smoothly after pressing.

### A5 Pistons onto rods
- [ ] Rod small end between the piston bosses, 3 x 20 wrist pin through, **centred** (about 12 mm in from each side).
- [ ] **Wrist-pin lock screws (D97):** one M3 x 8 into each of the 2 holes under the piston, until the head sits in its counterbore. They stop the pin walking out.
- [ ] The rod swings freely on the pin.
- [ ] Bank A pistons go on rods **2, 4, 6, 8**; bank B pistons on rods **1, 3, 5, 7**. Mark each piston with its number inside the skirt. On bank B the lug goes on the left when the rod's groove faces you.

### A6 Controller board and leads
- [ ] Board soldered and passed its meter test (`docs/SOLDERING_GUIDE.md`, rev A; rev B: `docs/PCB_REV_B.md`).
- [ ] Firmware flashed, banner shows the version (`docs/FIRMWARE_INSTALL.md`).
- [ ] 5 leads made and meter-checked (`docs/WIRING_GUIDE.md`, `docs/jobs/JOB_3_HARNESSES.md`).

---

## Stage B: crankshaft

Full pictures: `docs/BUILD_GUIDE.md` part C. Once a pin is pressed in, it's very hard to get out:
**check the order and direction before every press.**

**Order from the front:** long shaft (M02F), front end web (05), pin 1, **06-90**, pin 2, **07-180**,
pin 3, **08-270**, pin 4, rear end web (05), short shaft (M02R). The engraved face of each segment is its **rear** face.

> **Engine #1 (printed pins P1, printed rings on a card):** follow `docs/CRANK_REBUILD.md`. Same order as below,
> but the pin size comes from gauge T13 and the joints are pressed by hand, then screwed. No glue.

**B1 Load the crankpins (M01) x4.** Each pin carries 2 rods, one each side of its middle collar, then
an **M06 ring** (0.75 mm) on each end. Grooved side of every rod to the **front**.

| Pin | Front end | Rear end |
|---|---|---|
| 1 | rod 1 | rod 2 |
| 2 | rod 3 | rod 4 |
| 3 | rod 5 | rod 6 |
| 4 | rod 7 | rod 8 |

**B2 Sub-assemblies.** D-flat of the pin on the flat of the D-hole; press straight until the ring
touches the face; screw from the opposite face.
1. Front end web + pin 1's front end (screw from the insert face).
2. 06-90 + pin 2's front end, into the engraved face.
3. 07-180 + pin 3's front end, into the engraved face.
4. 08-270 + pin 4's front end, into the engraved face.

**B3 Join them.** 06-90's plain face onto pin 1's rear end, then 07-180 onto pin 2, 08-270 onto pin 3,
the rear end web onto pin 4. Screw each joint.

**B4 Main shafts (M02F front, M02R rear).** Spigot into the end web, turn until the 3 holes line up
(one way only), 3 screws each.

- [ ] Segment order from the front: 06-90, 07-180, 08-270.
- [ ] 8 crankpin screws and 6 shaft screws tight and striped.
- [ ] Every rod turns freely and has a small gap to the part beside it.
- [ ] Hall magnet in both end webs.
- [ ] On two V-blocks: the crank turns with no tight spot; segments wobble less than 0.2 mm.

## Stage C: crank into the crankcase

**C1** (The hall sensor goes in later, at E2. Its legs stick out underneath and would get crushed.)

**C2 Crank in.** Lower the crank with its rods and pistons (no end plates yet) into the open top of the crankcase.

**C3 Valley beam.** Slide it in from the **front end**, between the two rows of rods, until flush with both ends.
(It can't go in from above: the piston lugs are in the way.)

**C4 End plates.** One over each main shaft, bearing lip outside, spigot into the case end.
6 screws each: into the crankcase and the beam. M04 spacer on the front shaft.

- [ ] The crank turns freely by hand, no tight spot. A little end float now is normal (stage E removes it).

## Stage D: banks, rails, heads

**D1 Bank A (03).** (Try the 2 pegs in the valley beam on the table first: `docs/BUILD_ALL_8.md` part 0.) Turn the crank so no bank A piston is at the very top or bottom. Tip the case so bank A
points straight up. Bank windows out, pegs down, rail slots toward the valley. Lower it over the 4 pistons
(the two higher ones first). 5 screws: 3 on the valley side, 2 at the ends.

**D2 Rails (M03) x4.** Each one down its slot, through both piston-lug bushings, into the valley beam.
It stands about **3 mm** above the top face. One drop of oil each.

**D3 Head A (30).** Onto the bank, rail tops into the 4 holes underneath (one way only). 6 screws.

**D4 Bank B, rails, head B (30B):** the same on the other side.

- [ ] 2 full turns by hand: all 8 pistons smooth and quiet, none touches its bore (look through the windows).

## Stage E: pan and drive (draft: not built yet)

> **Order changed 2026-12-27 (D128).** The old order put the front cover and damper on before the belt, but the
> belt and both pulleys sit *under* them. `tools/check_outside_build.py` slides every outside part on in this
> order in the computer: nothing in the way.

**E1 Motor** into its bulkhead in the pan, **cable out at the side** (only 4 to 7 mm of room above it). 4 screws, each with an
**M3 washer (7 mm)** under the head, or the heads sink into the slots. Just snug (about 0.25 N m); the slots let it slide for
belt tension. The small pulley goes on later (E3).

**E2 Hall sensor and pan.** Engine upside down on the two bare heads, on a towel. (Never lay the engine on its side: the
covers stick out further than the stand.)
1. DRV5033 with its lead (`docs/WIRING_GUIDE.md`, plug 3) into the small pocket under the **rear** of the crankcase floor,
   **flat face toward the crank**, a piece of tape to hold it.
2. The lead goes down through the slot in the pan's skin, plug first. (Engine #1's printed pan: open the slot to
   7 x 12 mm first, `docs/img/build/52_hall_slot.png`.)
3. **Test it now:** Test 1 (`inputs`) with a magnet. After the next step nobody can reach it.
4. Pan (40) onto the crankcase, 4 screws.

**E3 Belt and pulleys.** The belt is too short to go over the big pulley, so both pulleys go on together:
1. M04 spacer on the front shaft. Loosen the 4 motor screws and push the motor **right up**.
2. Lay the belt round **both pulleys on the table**, hubs on the same side.
3. Slide both onto their shafts together, **hubs toward the engine**. The 60T goes against the M04 spacer. The 20T sits
   **2 mm** in front of the pan wall (a nickel fits in between).
4. **Pull the crank forward by its shaft** (this takes out the end float) and tighten the grub screws: one on the shaft's
   flat, the other one lands on the round part. That's fine.

**E4 Tension:** slide the motor down until the belt's long side moves **3 mm under a light finger press** (about 2 N) at the middle. Tighten.

- [ ] Belt centred on both pulleys over a full turn, touches nothing.
- [ ] Crank end float gone (under 0.1 mm by hand).
- [ ] **Run the engine now** (stages G and H, Test 3), before any cover hides the belt. Stand it on two blocks: the wires come
      out at the bottom.

## Stage F: outside parts and stand (draft: not built yet)

- [ ] **Front cover (43)**, then **accessory module (45)** + **alternator body (45B)**.
- [ ] **Damper (44)** on the front shaft, last. It goes on by hand until it stops by itself (1.2 mm in front of the cover).
      Hold a block of wood against the **rear** shaft end while you push, so the crank can't slide back. (Bellhousing still off.)
- [ ] The belt of the accessory module must not touch the damper. Nudge the module until the gap is even all round (about 1.8 mm).
- [ ] **Bellhousing (42)** on the rear (magnets).
- [ ] **Header flange plates (34 / 34B):** 2 screws each into the head inserts. These go on **before** the pipes.
- [ ] **Header primaries (33 / 33B) x8** into the exhaust ports. Try one first. Push on the straight part near the
      head, never on the far end (the thin end snaps).
- [ ] **Collectors (35 / 35B)** up onto the 4 pipe ends, from below. They slide on by hand (D126). A tiny drop of
      gel glue in one socket only if one rattles.
- [ ] **Controls:** DC jack, power switch, speed knob and START button into the plinth (48) from behind, nuts tight. Plinth onto
      the stand plate (46): 2 screws from below.
- [ ] **Leads and floor panel (41):** engine upside down, stand plate beside it. The 3 control leads go up through the **hole in
      the floor panel** and plug into the board (stage G). Cable tie through the 2 slots beside the hole. Panel on, screws snug.
- [ ] **Stand:** 4 brackets (47 / 47B) on the stand plate (8 screws from below) and to the pan (8 screws). The collectors must be on
      before the brackets. The leads lie loose on top of the plate.
- [ ] Turn the engine over, onto its stand.
- [ ] **Plug boots (32) x8** into the sockets on the heads' outer faces. Try one first. Straight in, never lever them.
- [ ] **Valve covers (31) x2** onto the heads (magnets), **oil caps (31B)** pressed into the covers.
- [ ] **Intake base (36B)** straight down between the heads, **throttle body (36C)** into the lid, **intake lid (36)** (magnets).
      Nothing holds the intake down: lift it off before the engine is carried or tipped.

**Getting to the board later (no lifting, no turning over):** adapter out of the wall. Reach under the engine with an L-shaped
2.5 mm key and undo the 6 screws of the floor panel (they stay in it). The panel comes down 4 cm with the board on it, then slides
out **at the back**. The leads are long enough to stay plugged in.

## Stage G: electronics

**G1** Board on the pan floor panel's 4 standoffs (4 screws). It fits both ways round: **USB end toward the bellhousing (rear)**,
MOTOR plug toward the motor.

**G2** Plug in the 5 leads (`docs/WIRING_GUIDE.md`), **12 V adapter unplugged**. Motor plug: coil check first
(pins 1-2 and 3-4 beep, 1-3 doesn't). Rev B board: the body-ground lead (lead 6) from J8 to the knob and button bodies.

**G3** Cable ties: HALL and MOTOR leads to the two round pillars in the middle of the pan, the control leads to the 2 slots beside
the hole in the floor panel. Leave a loop so the panel can slide out. Floor panel on, 6 captive screws (engine #1: 4).

- [ ] Every plug latched; no wire touches the motor or the belt.

## Stage H: first power-up, burn-in, close

**H1** `docs/WIRING_GUIDE.md` Tests 1 to 3: inputs on USB, then 12 V, `home` on the console, direction (clockwise from the
front), cylinder 1 at the top when it parks, START and the knob.

**H2** 48 h burn-in (`docs/BURN_IN.md`). The START ring steady on = passed.

**H3** QC record complete and signed (`docs/QC_CHECKLIST.md`). Serial number on the record and inside the pan.

**H4** Last: the brass name plate on the walnut base, then packing (`docs/jobs/JOB_4_PACKING.md`).
