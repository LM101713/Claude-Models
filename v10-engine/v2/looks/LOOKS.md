# Looks: new outside parts (nothing here is chosen yet)

For whoever designs in this folder. The builder picks from before and after pictures; until then these are
**separate files** that change nothing.

**Target:** `references/STYLE_ai_04.png` and `references/STYLE_ai_05.png` (open them first, and look again before you
call anything finished). A big real race engine shrunk to about 300 mm: black block, bare-metal silver castings,
stainless headers with weld beads, black valve covers, real bolts everywhere, black hoses with silver fittings.
What makes those pictures look real: thick-to-thin castings with rounded edges, many small steel bolts in bosses,
clear parting lines, real depth (dark gaps between parts), a few machined shiny faces beside dull cast ones.

The parts must fit **both** engines:
- the 50 (v2): `v2/parts/reg/*.json`, block `v2/skin/block2.py`, pan `v2/skin/pan2.py`, stand `v2/skin/stand2.py` (plate top z -132)
- engine #1: `skin/assembly/*.stl` + `skin/core/*.stl` (stand plate top z -148). Its crankcase, banks, heads and pan are **already printed**:
  outside parts have to work with them as they are.

## Rules

1. Do not change any file outside `v2/looks/` (and your own pictures in `v2/renders/looks/`). Read everything you like.
2. **One colour per printed part.** Everything is painted by hand: no masking, no two colours on one part. Where the colour
   changes, make it a separate part that presses, screws or drops in.
3. **Use real hardware for the shine.** A real M3 or M2.5 socket head or hex screw (about $0.03) looks better than any printed bolt.
   Printed bolt heads only where a real one cannot go. Real 3 mm silicone wire, real braided sleeve (6 mm), real rubber are welcome.
4. **Prints clean:** 0.4 mm nozzle, fits 300 x 300 x 300 mm, walls 1.2 mm or more, nothing starts in mid-air, bridges under about 10 mm on
   faces you can see. **No supports on faces you can see.** Split the part or turn it instead. Hidden supports are allowed, few and easy to pull.
   Big flat visible faces go down on the textured plate or up; avoid shallow slopes facing up (stair steps).
5. **Goes on by hand** with straight moves in the order of the parts list, comes off again for service: valve covers, intake and front
   cover are held by magnets on engine #1 (same magnet spots, 6 x 3 mm) or by real screws a driver can reach. Nothing may need force.
6. Fits: read `fits.py` and `tools/skin/fitcut.py` and use the same numbers (crush ribs, 4.05 insert hole, 2.65 pilot for an M3 that cuts
   its own thread in a standing hole, 2.70 lying). Sideways printed holes come out tight and oval: do not put a precision fit in one.
7. Nothing may touch the turning parts (damper, crank, belt drive inside the front cover) or block the job paths: board drawer at the
   rear, floor panel, stand screws, the 60 mm straight pull of the front cover and bellhousing.
8. Budget for ALL four sets together, per engine: at most about $20 of bought bits, 30 minutes of extra hands-on work, and not more
   print time than engine #1's outside parts (about 47 h). Say what yours costs.
9. The seller is a real small business: no brand names, logos or copied trademarks (no NASCAR, Ford, Chevrolet, Roush, Holley ...). Only "V8".

## Who owns what (engine frame, mm; +X front, +Z up, bank A = -Y with cylinders 2 4 6 8, bank B = +Y with 1 3 5 7)

| Set | Module | Space it may fill | Replaces (engine #1 names) |
|---|---|---|---|
| **intake** | `intake3.py` | between the heads, z above the valley (about 60), up to about z 185; x -105 to +140; \|y\| up to the valve covers' inner edge (keep 2 mm) | `intake_lid`, `intake_base`, `throttle` |
| **headers** | `headers3.py` | outboard of the heads and below them, \|y\| up to 135, x -150 to +118, z above -125; plug wires over or round the valve covers; distributor or coils at the rear of the valley (x -100 to -128, z 40 to 150, \|y\| < 45) | `header_`, `collector`, `boot`, `header_plate` |
| **front** | `front3.py` | x above 118.25 (front of the end plate) up to about x 175, \|y\| up to 100, z -98 to about 105; alternator body may reach back beside the block; keep the throttle body's mouth free (the intake set has it, z 105 to 165 in the middle) | `front_cover`, `damper`, `accessory`, `alternator` |
| **body** | `body3.py` | valve covers, sides of block and banks, pan sides, bellhousing, stand mounts: at most 6 mm proud of today's faces (mounts as needed, not under the headers) | `valve_cover`, `oil_cap`, `bracket`, `bellhousing` and new versions of `block`, `bank_`, `pan` |

Meet at the border with 1.5 mm of air or more. If you need a neighbour's space, say so in your report instead of taking it.

## Files and registry

`v2/looks/<module>.py` builds everything with one command (Blender helpers `skin.bpyutil`, like `tools/skin/parts/*.py`, or CadQuery).
Meshes in the engine frame go to `v2/looks/asm/`, print-ready ones (lowest point on z = 0) to `v2/looks/print/`, the list to
`v2/looks/reg/<set>.json`:

```json
{"replaces": ["intake_lid", "intake_base", "throttle"],
 "parts": [
  {"name": "plenum", "file": "plenum.stl", "mat": "cast_silver", "partno": "36P", "title": "intake plenum",
   "print": "36P_plenum.stl", "qty": 1, "material": "ASA", "layer": 0.2, "walls": 3, "infill": 15, "brim": 0,
   "supports": "none", "order": 10, "way": [0, 0, 1], "press": {"throttle_body": 6.0}, "note": "roof down"}
 ]}
```

`replaces`: name beginnings of engine #1 / v2 parts that go away. `mat`: a name from `MATS` in `v2/tools/studio2.py`. `order` and `way`: when the part
goes on (small first) and the direction it comes OFF again; it is pulled 60 mm along `way` past everything with a smaller order. Parts that always
move together get the same `order` and `way`. `press`: neighbours it is meant to squeeze into, with the most mm3 of overlap allowed (crush
ribs). `"turns": true`: turns with the crank (mesh at crank angle 0). Bought things (screws, wire) get `"print": null` and a `"price"` in dollars per engine;
put all real screws of one kind in one mesh.

## Tools

- `python3.13 v2/tools/check_looks.py <set> [--engine1]`: overlaps, gaps to turning parts, and whether every part slides on in order.
- `python3.13 v2/tools/studio2.py after front34 --only <set> --quick --name <set>`: a quick picture (about 20 s). Views: front34 rear34 side
  front left34 top34 intake headers wires nose. Compare with `before_*.png` and the two style pictures.
- `tools/check_islands.py` (functions) for things starting in mid-air; `prusa-slicer` for time and weight.

## Where it stands (2026-12-29)

All four sets are built and fit together on both engines (`check_looks.py`, all sets: ALL CLEAR on the 50; engine #1 with the body set's own
list, `reg_engine1/body.json`: ALL CLEAR). Details per set: `reports/intake.md`, `headers.md`, `front.md`, `body.md`. The builder's page is
`CHOOSE.md`. Meshes (`asm/`, `print/`) are not in git: run the four modules to make them again.

## When the builder says yes (for Claude)

1. **Engine #1:** print plates for the chosen sets with settings, in place of the old stage C plates (`docs/ENGINE1_WHATS_LEFT.md`). Face
   plates of the headers in the same material as its heads. Skirts on thin double-sided tape, hoses on their small rings.
2. **The 50:** take pan 40C, banks 03L, mounts 47E and the covers into the part registry; the old ones out. Then `check_motion.py` and `check_build.py` again.
3. **Heads 30C / 30D** (`v2/skin/top2.py`): 6 blind holes 2.65 x 8 mm per head at the upper flange bolts (28 mm above the deck, 16 mm in front of and
   behind each port, `reports/headers.md` 11), and 4 magnet pockets for the intake (`reports/intake.md` 9).
4. **Block 01B:** 2 M3 holes for the distributor's pedestal instead of tape.
5. `BUILD_ORDER.md` steps 8, 18, 19 and 22, `HELPER_JOBS.md`, `BUY_LIST.md`, `PRINT_LIST.md`, the cost sheet, and the pictures in the papers for the parents.
6. **Order on the engine** (walked through on the meshes): banks (step 10); pan, skirts, hoses (16); mounts on the plate (8); stand (19); front cover,
   damper, belt; hub, bellhousing; headers; distributor and wires; intake; valve covers. Headers **after** the stand, or they block 2 mount screws and
   both skirts.
7. **Three things to solve first:** the 8 nuts on the stand plate sit beside a rib, a normal 5.5 mm spanner does not turn there (nut driver, or heat inserts as
   before); glueing the intake's partner magnets in place can glue the intake to the heads (pockets in 30C / 30D for the 50; on engine #1 a piece
   of cling film between them); about 200 extra screws in 7 new sizes have to go on the buy list.
8. Service: the headers come off with 12 bolts per side; the pan comes straight down with them on, but the front cover has to come off first.
