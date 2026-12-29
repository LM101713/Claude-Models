# v2: helper jobs

One page per helper, for the 50 with the new design. The full story is in `BUILD_ORDER.md`.
**Not in use yet.** First the test kits, then engine #1 has to run.

**Rules for every job** (as before, `docs/jobs/README.md`)
1. The first time, the builder watches.
2. One engine at a time. Its parts stay in its own box.
3. Not sure? Stop and ask.
4. Initials and date on the engine's checklist when the check at the end passes.

---

## Job A: printing

Same as `docs/jobs/JOB_1_PRINT_TENDING.md`, with four changes:

1. **New batch of ASA?** (Another lot number on the box.) Print the gauge **T0** first, alone. Next day, measure both arms with the **300 mm**
   caliper. Divide by 216.5, times 100. Write that number on every roll of the batch and type it into Bambu Studio (**Shrinkage XY**).
2. Block, both banks and both heads of one engine: **same roll, same printer**.
3. Let the plate get **cold** before you take a big part off. Hot parts bend.
4. The plate files hold only the shapes. The builder sets walls, infill and brim **for each part** once (`PRINT_LIST.md`) and saves the plate
   as a Bambu project. Helpers open that project.

**Check**
- [ ] Block 01B: **216.2 to 216.8 mm** long. Shorter or longer: don't use it, tell the builder.
- [ ] Block, banks, heads, pan: lay them on glass. No corner lifts more than **0.3 mm** (3 sheets of paper).
- [ ] Deck of each bank and head: rub it flat on 120 sandpaper on glass, 2 minutes.
- [ ] Every ring on parts 05F, 06, 07, 08: 3 light rubs on 400 sandpaper on glass, until it shines all round. An old bank card under
      the far side of the piece keeps it level (the card is as thick as the ring is high).

---

## Job B: inserts and magnets

Same as `docs/jobs/JOB_2_PARTS_PREP.md`, parts 1 and 2, with these numbers:

| Part | Inserts |
|---|---|
| block 01B | **28**: 5 + 5 on top (banks), 6 + 6 in the ends, 4 in the floor corners (pan), 2 in the floor's middle (centre cap) |
| cylinder banks 03C | 6 each (12) |
| heads 30C, 30D | 2 each (4) |
| crank ends 05F, 05R | 3 each (6): flush or a hair deeper, **never** sticking out |
| oil pan 40B | 13 |
| board tray 41T | 4 |
| 4 brackets 47C, 47D | 2 each (8) |
| controls plinth 48 | 2 |
| stand plate 46B | 4 (only needed for a wooden base) |
| **All** | **81** |

**43 magnets**, in the same places as before (`docs/ASSEMBLY.md`, step A3), but only **one** in the crank: in the rim of **05R**.

**No reaming any more.** Parts 3 and 4 of the old sheet are replaced by steps 4 and 5 in `BUILD_ORDER.md`.

**Check**
- [ ] Every insert flush, straight, an M3 screw goes in by hand.
- [ ] Every cover pulls on, none pushes away. Tug every magnet with a steel screwdriver: none comes out.

---

## Job C: rods and pistons

`BUILD_ORDER.md`, steps 4 and 5. The two rules that matter:
- **Turn until it suddenly goes stiff, then stop.** A hair line above each ear is right. The joint itself must be shut.
- **Keep each rod with its own cap.**

**Check**
- [ ] No red and no light in the joint between rod and cap.
- [ ] 8 pistons in a row: every number on the right, every rod swings, a rail slides through by itself.

---

## Job D: wires

Same as `docs/jobs/JOB_3_HARNESSES.md`, but **these lengths** (the board sits at the back now):

| Lead | Length |
|---|---|
| Power, knob, START, body ground | **600 mm** |
| Motor | 350 mm |
| Hall sensor | **200 mm** |

---

## Job E: packing

Same as `docs/jobs/JOB_4_PACKING.md`, plus:

- [ ] Belt **loose**: motor pushed up, its 4 screws tight again. A spring scale and a note go in the crate: "Set the belt before you switch it on:
      pulled sideways in the middle with 200 g it moves 3 mm."
- [ ] Rubber feet off. The stand plate lies flat, over its whole area.
- [ ] Intake, both valve covers, the front cover and the back cover each in their own foam pocket.
- [ ] At least **10 cm of foam** below and on every side. Crate on a pallet. No parcel service.
- [ ] **Never lift the engine by its valve covers.** Two hands under the stand plate.
