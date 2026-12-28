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
| **Rod 09** | one piece, 686 bearing pressed in; the rod is trapped on the crank for ever | **09U rod + 09C cap**, 2 x M2.5 x 10 from the cap side. The bearing stays on the crank; rod and cap clamp round it. The cap only fits one way. |
| **Piston 10** | wrist pin through 2 printed sideways holes (reamed), 2 lock screws, 2 bushings pressed in the lug | **10 piston + 10K keeper**. The pin drops into an open slot from below. The lug holds 4 loose bushings (a longer guide on the single rail). One keeper plate with 2 x M3 x 8 clamps the pin **and** the bushings. No reaming, no glue, no pressing. |
| **Crankpin M01** | one 0.5 mm flat, collar in the middle, 2 loose rings per pin | **M01B**: two flats (4.0 mm across), the collar moves to the REAR end, which is thicker (7.5) than the front end (6) so it only goes in one way, and widens to 10 mm on the web side; its own M3 screw pulls it home, ribs only in the last 3 mm; **M06B** one 1.5 mm spacer between the two bearings. A printed land on the web in front does the front ring's job. No loose rings at the webs. |
| **Webs 05-08** | one type of end web | **05F** (land on its throw face), **05R** (flat throw face), **06 07 08** with a land on the rear face. Double-flat sockets. Shaft bolt pattern and outline unchanged. One hall magnet, in 05R only. |
| **Shafts M02F / M02R** | shoulders both 0.3 mm short; the crank sits 0.3 mm forward of the bores | **M02FB** shoulder 0.3 longer, **M02RB** 0.3 shorter: the crank sits exactly under the bores (`spec.CRANK_DX = 0`), all 0.6 mm float at the rear |
| **Crankcase 01 + valley beam 02** | two parts; crank with all pistons lowered in from above, beam slid in | **01B one-piece block**: closed deck with 8 rod slots, valley included, **floor open** (`SLOT_HALF_Y`) so the crank goes in from below and a screwdriver reaches every rod cap |
| **Hall sensor** | in a pocket in the crankcase floor, taped | in its own small holder **41H**, pushed up through the pan skin from inside and held by one screw: it can be changed without taking the pan off |
| **Pan 40, panel 41** | board screwed to the floor panel, reached from under the engine | **40B** with a rear door: the board sits on a **tray 41T** that slides out backwards on rails that sit on floor panel **41B** (4 screws), after pulling off the magnetic bellhousing and one screw. The ESP32's USB end faces the rear. |
| **Stand plate 46** | cut-out smaller than the floor panel | **46B**: cut-out the panel passes through, plinth screwed on, own height `spec.STAND_Z_TOP` with brackets 47C / 47D |

**Must stay exactly the same (interfaces):** crank axis, throw positions, stroke, rod length, bore
centres and size, lug and rail position, deck height, both bank parts (03, with windows or closed),
heads, end plates 04, 608 bearings, front and rear covers, the 4 pan screws at (+-94, +-40), outside
shape of the block (so the skin parts, headers, intake, covers still fit), hall magnet angle
(firmware timing), belt drive, board rev B (90 x 70 mm, 4 holes on 85 x 65).

**Bonus that must hold:** v2 rods and pistons also work on engine #1's crank and in engine #1's
crankcase and banks (same 686 bearings and crankpins, sweep radius under `spec.ROD_SWEEP_MAX`).

## 2. How it goes together (every part must allow this order)

1. **Rods:** cut the thread on the bench (cap on the bare rod, 2 screws until the gap closes, off again). One bronze
   bushing into each small end (light push).
2. **Pistons:** 4 bushings dropped into the lug, a 3 mm rail pushed through them to line them up, rod in,
   pin dropped in, keeper on, 2 screws. Pull the rail out.
3. **Crank** (on the bench, in the crank jig): each pin gets bearing, spacer, bearing, slid on from its
   front end. Pins into the webs, M3 x 8 screws, shafts on. Check it spins true. **No rods yet.**
4. **Block:** inserts. Both banks on (5 screws each). The 8 rails in.
5. **Crank in from below**, end plates with their 608s on from the ends (6 screws each).
6. **Bank A:** stand the engine on bank B's flat deck, so bank A lies level. Per cylinder: crankpin up at the top of its
   stroke, slide piston + rod in from the deck, **over its rail** (the rod's end slides down the rail into its slot), keep a
   thumb on the piston, turn the crank a quarter turn until both cap screws can be reached through the open floor.
   Push the rod to its number side until it stops, cap on (line to line), 2 screws until the gap closes. Then head A on.
7. **Bank B:** stand it on head A, do the same.
8. **Pan** (hall holder already in it) from below, 4 screws. Motor, belt, covers as engine #1.
9. Later service: pan off = every rod cap reachable. Bellhousing off = the board slides out.

## 3. Fits: what real prints have taught us (do not repeat these mistakes)

- Printed round holes come out about 0.1 mm small; **sideways (horizontal) holes are worse and oval**: never
  put a precision seat in one. Seats that open towards the top of the print come out best.
- 0.01 mm steps mean nothing; 0.05 mm is the smallest step a printer shows. A press into plastic over about
  0.05 mm on a 3 to 5 mm part hurts to put together. 686 bearing in a closed ring: 0.30 mm interference on
  6 crush ribs was a good firm press. D-socket ribs 0.40 with a printed pin: firm and right.
- M3 x 8 cutting its own thread in a printed vertical hole: pilot 2.65; in a lying hole 2.70. Heat-set
  insert hole 4.05.
- First layer squish makes the bed end of a hole 0.1 to 0.2 mm smaller: put 0.4 mm chamfers on bed-side edges
  that must slide over something.
- A 13-year-old builds it: no part smaller than an M2.5 screw, nothing that needs force, every part marked or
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
   purpose.
3. It can be put together and taken apart in the order of section 2 with straight moves, and a straight driver
   (M2.5: 4.4 mm shaft, M3: 5 mm shaft) reaches every screw.
4. Strength: every joint carries a jam at full motor current with a safety factor of 2 or more: **0.28 N m** at the crank
   (`docs/STRESS_TEST.md` L1), that is 22 N at the crankpin and up to 25 N along a rod; a 13-year-old's careless push
   (50 N) must not break a part on the bench.
5. Honest report: what was measured, what is a guess, what only a real print can show.
