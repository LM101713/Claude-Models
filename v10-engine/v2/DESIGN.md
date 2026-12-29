# v2: the redesign for the 50 engines

For whoever works on this folder. The short version for the builder is `README.md`.

**The idea: clamp, don't press.** On engine #1 every painful step was a part forced into a tight
printed hole (bushings, wrist pins, crankpins, rails). v2 replaces them with open seats closed by
screws. The second idea: **it goes together like a real V8**: crank in from below, pistons in from
the top of each bore, rod caps screwed on from underneath with the oil pan off.

**Engine #1 is frozen.** Nothing in `v2/` may change a file outside `v2/`. v2 reads `config.py`,
`fits.py`, `cad/`, `tools/skin/` and the exported meshes, and never writes them.

Status words: *drawn* (exists in CAD), *checked* (passed the computer checks), *proven* (a real
print worked). **Nothing in v2 is proven yet.**

---

## 1. What changes, and what must stay

| Part | Engine #1 | v2 |
|---|---|---|
| **Rod 09** | one piece, 686 bearing pressed in; the rod is trapped on the crank for ever | **09U rod + 09C cap**, 2 x M2.5 x 10 from the cap side. The bearing stays on the crank; rod and cap clamp round it. The cap only fits one way. A stepped lip (0.44) on one side stops the rod beside the bearing. |
| **Piston 10** | 44 mm; wrist pin through 2 printed sideways holes (reamed), 2 lock screws, 2 bushings pressed in the lug | **10 piston + 10K keeper**, **43 mm** (closed banks hide the gap, and even a badly printed engine never touches its bore). The pin drops into an open slot from below. The lug holds 4 loose bushings (a longer guide on the single rail). One keeper plate with 2 x M3 x 8 clamps the pin **and** the bushings. No reaming, no glue, no pressing. |
| **Crankpin M01** | one 0.5 mm flat, collar in the middle, 2 loose rings per pin | **M01B**: two flats (4.0 mm across), the collar moves to the REAR end, which is thicker (7.5) than the front end (6) so it only goes in one way, and widens to 10 mm on the web side; its own **M3 x 10 with a spring washer** pulls it home (a hot truck takes the clamp out of a bare screw in plastic), ribs only in the last 3 mm; **M06B** one 1.5 mm spacer between the two bearings. A printed land on the web in front does the front ring's job. No loose rings at the webs. |
| **Webs 05-08** | one type of end web | **05F** (land on its throw face), **05R** (flat throw face), **06 07 08** with a land on the rear face. Double-flat sockets. Shaft bolt pattern and outline unchanged. One hall magnet, in 05R only. |
| **Shafts M02F / M02R** | shoulders both 0.3 mm short; the crank sits 0.3 mm forward of the bores | **M02FB** shoulder 0.3 longer, **M02RB** 0.9 shorter: the crank sits exactly under the bores (`spec.CRANK_DX = 0`), **1.2 mm** of float at the rear (the lying block shrinks more than the standing crank pieces) |
| **Crankcase 01 + valley beam 02** | two parts; crank with all pistons lowered in from above, beam slid in | **01B one-piece block**: closed deck with 8 rod slots, valley included, **floor open** (`SLOT_HALF_Y`) so the crank goes in from below and a screwdriver reaches every rod cap. Pegs and rails drop in without reaming. FRONT, A and B on the floor |
| **Middle of the crank** | hangs free between the two 608s | **centre catch**: a rib in the block above it and **01C centre cap** below it, 0.4 mm away all round (`MID_X`, `MID_GAP`). It touches nothing while the engine runs. In a bump, a jam or a push on the hex key the crank can only move 0.4 mm. Strip **S1** in the V holds the crank in the middle while end plates and rod caps are tightened (without it a 30 N push on the hex key leaves a bend of 0.3 mm) |
| **Banks 03, heads 30 / 30B** | windows; two heads that can be swapped | own files for the 50 (`skin/top2.py`): **03C** closed, **30C / 30D** with an oil hole to every rail, a hidden A or B with the cylinder numbers, no LED grooves, a fine chamfer round the joint |
| **Hall sensor** | in a pocket in the crankcase floor, taped | in its own small holder **41H**, pushed up through the pan skin from inside and held by one screw: it can be changed without taking the pan off |
| **Pan 40, panel 41** | board screwed to the floor panel, reached from under the engine | **40B** with a rear door: the board sits on a **tray 41T** that slides out backwards on rails that sit on floor panel **41B** (4 screws), after pulling off the magnetic bellhousing and one screw. The ESP32's USB end faces the rear. HOLD line on the tray; 4 pan screws with washers in wide holes; a slot for 01C, so the pan only goes on one way round |
| **Stand plate 46** | cut-out smaller than the floor panel | **46B**: cut-out the panel passes through, plinth screwed on, own height `spec.STAND_Z_TOP` with brackets 47C / 47D |

**Must stay exactly the same (interfaces):** crank axis, throw positions, stroke, rod length, bore
centres and size, lug and rail position, deck height, outside of banks and heads, end plates 04, 608 bearings, front and rear covers, the 4 pan screws at (+-94, +-40), outside
shape of the block (so the skin parts, headers, intake, covers still fit), hall magnet angle
(firmware timing), belt drive, board rev B (90 x 70 mm, 4 holes on 85 x 65).

**Bonus that must hold:** v2 rods and pistons also work on engine #1's crank and in engine #1's
crankcase and banks (same 686 bearings and crankpins, sweep radius under `spec.ROD_SWEEP_MAX`).

## 2. How it goes together (every part must allow this order)

The full steps are in `docs/BUILD_ORDER.md`. In short:

1. **Rods and pistons** on the bench: cut the thread of each cap; bushings, pin and keeper dropped in and screwed. No force.
2. **Crank** on the bench, in the crank bed (CJ1 to CJ5): bearing, spacer, bearing on each pin; M3 x 10 with spring washers. It is
   checked straight. **No rods yet.**
3. **Block:** both banks on (5 screws each). Upside down: strip S1 in the V, ends taped to the floor, crank in from below, end plates
   with their 608s. The strip stays in for now.
4. **Bank A** level in the cradle, its rails in. Per cylinder: piston and rod in from the deck, over the rail, pulled home with a 100 mm
   piece of M2.5 thread in the tall ear; a quarter turn of the crank; cap down the same piece of thread; 2 screws. Head A on, engine upright.
5. **Bank B** the same, on head A. Head B on.
6. Upside down on both heads: strip out, **centre cap 01C** on, checked with the strip's thin end at 4 crank angles. **Pan** with motor and
   hall holder from below. Belt, pipes, stand, board drawer, covers.
7. Later service: pan off = every rod cap reachable. Bellhousing off = the board slides out.

## 3. Fits: what real prints have taught us (do not repeat these mistakes)

- Printed round holes come out about 0.1 mm small; **sideways (horizontal) holes are worse and oval**: never
  put a precision seat in one. Seats that open towards the top of the print come out best.
- 0.01 mm steps mean nothing; 0.05 mm is the smallest step a printer shows. A press into plastic over about
  0.05 mm on a 3 to 5 mm part hurts to put together. 686 bearing in a closed ring: 0.30 mm interference on
  6 crush ribs was a good firm press. D-socket ribs 0.40 with a printed pin: firm and right.
- M3 x 8 cutting its own thread in a printed vertical hole: pilot 2.65; in a lying hole 2.70. Heat-set
  insert hole 4.05.
- **Holes at 45 degrees** (pegs and rails in the block) lose about 0.3 mm to the layer steps: draw a hole for a 6.0 peg 6.6 and for
  a 3.0 rail 3.4.
- ASA shrinks 0.4 to 0.7 % lying down and less standing up: measure every roll with gauge **T0**, and leave float where a lying part
  has to hold a standing one.
- A screw that clamps bare plastic loses most of its force in one hot day: spring washer, or a nylon patch where it only has to stay in.
- First layer squish makes the bed end of a hole 0.1 to 0.2 mm smaller: put 0.4 mm chamfers on bed-side edges
  that must slide over something.
- Beginners build it: no part smaller than an M2.5 screw, nothing that needs force, every part marked or
  keyed so it only goes on one way.
- Printing: 0.4 mm nozzle, no supports on moving parts, walls of at least 1.2 mm (3 lines), nothing starts in
  mid-air (`tools/check_islands.py` idea), no tall thin parts without a brim.

## 4. Files

- `spec.py`: every shared number. **Do not change it without saying so in your report**; if your part needs a
  number other parts use too, propose it.
- `pose.py`: where moving parts are at any crank angle.
- `cad/*.py`: CadQuery parts (mechanical). `skin/*.py`: Blender parts (visible), same style as `tools/skin/parts`.
- `tools/check_motion.py`: spins everything. `tools/meshlib.py`: helpers. **Do not edit the check tools to make
  your part pass.** If a tool is wrong, say so in your report.
- `parts/local/` moving parts in their local frame, `parts/asm/` everything else in the engine frame (crank parts:
  crank angle 0), `parts/print/` print orientation (lowest point on z = 0), `parts/step/` STEP files.
- `docs/`: reports. `renders/`: pictures.

### Part registry

Every module writes `parts/reg/<module>.json`:

```json
{"parts": [
  {"name": "rod", "file": "rod_upper.stl", "kind": "rod", "partno": "09U", "title": "rod",
   "print": "09U_rod.stl", "qty": 8, "material": "ASA", "layer": 0.12, "walls": 4, "infill": 40,
   "brim": 0, "supports": "none", "note": "flute side up"}
]}
```

`kind`: `rod` or `piston` (file in `parts/local`, one per cylinder, local frame), `crank` (file in `parts/asm`,
engine frame at crank angle 0, turns with the crank), `static` (file in `parts/asm`, engine frame), `spare`
(not in the engine: jigs, test pieces; no `file` needed). Bought parts get `"print": null`. Names used by the
motion check: rods `rod...`, bearings on the pins `bearing...` (kind `rod`), crankpins must contain `pin`,
small-end bushing `bush...`, wrist pin `wrist...`, lug bushings `lug_bush...`, rails `rail...`, shafts `main_shaft...`,
end plates `end_plate...`.

## 5. Checks every part has to pass

1. One watertight solid; print orientation sits flat on z = 0; no island over 20 mm2 in mid-air; walls 1.2 mm or more
   where it carries load.
2. `check_motion.py`: no hit, and no running gap under `spec.MIN_GAP` (0.6 mm) except between parts that touch on
   purpose, and two that are small on purpose: piston to rod 0.37 (`BOSS_GAP`), crank to centre catch 0.40 (`MID_GAP`).
3. It can be put together and taken apart in the order of section 2 with straight moves, and a straight driver
   (M2.5: 4.4 mm shaft, M3: 5 mm shaft) reaches every screw.
4. Strength: every joint carries a jam at full motor current with a safety factor of 2 or more: **0.28 N m** at the crank
   (`docs/STRESS_TEST.md` L1), that is 22 N at the crankpin and up to 25 N along a rod; a careless push
   (50 N) must not break a part on the bench. The centre catch holds 170 N (a 40 g bump), a dead stop from full speed
   (0.98 N m for under 0.1 s, L1b) and a push on the hex key.
5. Honest report: what was measured, what is a guess, what only a real print can show.
