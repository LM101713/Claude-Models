# Sidestep: a purge bin concept for the Bambu Lab H3C

[![Sidestep installed on the H3C](renders/01_installed.jpg)](renders/01_installed.jpg)

A premium purge bin that hangs on the back of the H3C without covering either ventilation
grille. A slanted hood closes over the purge outlet. A 45° slide inside it moves the purge
sideways into a canister that sits in the one clear strip of the panel, between the grilles.
Lift the canister 12.5 mm, pull, and empty it.

## Start here: Sidestep Easy (two parts, no hooks)

[![Sidestep Easy, bin pulled out](renders/easy_pull.jpg)](renders/easy_pull.jpg)

The simpler version, and the one to print. The hood pushes into the purge outlet and is held by two
spring fingers. The bin stands on the desk behind the printer. To empty it, pull it out, tip it, push it back.

| | |
|---|---|
| Parts | hood, bin (0.8 L, open top) |
| Print | [`models/easy/`](models/easy/), already turned the right way: 0.2 mm layers, 6 walls, 15 % infill, no supports, brim on the bin |
| First print | `easy_fit_test.stl`, up to 20 g. It should push into the outlet, stay put, and pull out by hand |
| Bin choice | `easy_bin.stl` has the Bambu Lab mark, `easy_bin_plain.stl` does not |
| If the fit is off | change `fit` (clearance) or `bump` (grip) in [`sidestep/easy.py`](sidestep/easy.py) and rebuild |
| Desk height | the bin still works if the panel sits up to 30 mm higher or 13 mm lower than modelled |

Needs a flat surface behind the printer, about 75 mm deep. The outlet's inner depth (10 mm used), its clear
opening (45 x 115 mm) and the grip of the fingers are not verified on a real H3C.
Checks: [`docs/easy-checks.json`](docs/easy-checks.json).

## The hanging version

**Status: concept.** Every fit below is checked in CAD against a model of the panel. Nothing has
been printed or tried on a printer. Measure the items in
[`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md) before printing anything but a test piece.

**Independent design.** Not made, endorsed or approved by Bambu Lab. The recessed mark is Bambu
Lab's trademark, drawn from its unmodified vector. Selling or publishing a part that carries it
needs their permission. `canister(logo=False)` builds the plain version.

- Presentation: [`docs/sidestep-concept.pdf`](docs/sidestep-concept.pdf)
- Measurement sheet and sources: [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md)
- Check results: [`docs/checks.json`](docs/checks.json)
- Parts: [`models/`](models/) (STEP in the installed position, STL in the print position)

## At a glance

| | |
|---|---|
| Size | 158 x 369 x 64 mm, inside the 100 mm rear clearance Bambu Lab asks for |
| Capacity | 0.6 L below the inlet |
| Parts | hood, spine, canister, cap, two hook keys |
| Hardware | none, and no supports |
| Left grille / right grille | 0 % covered, 8.5 mm / 11.2 mm clear |
| Service panel / power switch | 24 mm / 94 mm clear |

## How it works

| Part | Job |
|---|---|
| **Hook keys** (2) | Drop into the two stamped slots under the outlet and carry the weight. They are separate 1 g parts because slot depth and sheet thickness are the two values nobody has published. If they are off, only the keys are reprinted. |
| **Spine** | Plate that stays on the panel. Its collar enters the outlet and takes the twist caused by the canister hanging to one side. Two keyholes receive the canister. |
| **Hood** | Snaps over the spine and closes the outlet on every side. The slide is part of it. |
| **Canister** | Hangs on two dovetail cleats that lock against a straight pull until it is lifted. The inlet is a notch open to the rim, 2.5 mm below the end of the slide, so there is no upward lip to catch on and nothing bridges. |
| **Cap** | Closes the canister. Lift it off to empty. |

Every visible diagonal uses 21.54°, the angle of the cut in the right half of the Bambu Lab mark.

## Print

Matte PETG, 0.4 mm nozzle, 0.2 mm layers, 6 walls, 15 % infill, no supports, no brim except on the canister.

| Part | On the bed | Height | Solid weight |
|---|---|---|---|
| Hood | front face down, textured plate | 41 mm | 106 g |
| Spine | outer face down | 10.5 mm | 102 g |
| Canister | upright | 232 mm | 173 g |
| Cap | sloped top face down | 12 mm | 42 g |
| Hook keys | on their side | 8 mm | 1 g each |

## The directions that lost

Five layouts were blocked out on the same panel model and measured (`python -m sidestep.directions`).

| Direction | Left grille covered | Depth | Capacity | Why not |
|---|---|---|---|---|
| A Drop bin | 83 % | 72 mm | 1.0 L | blocks the grille |
| B Side slide | 0 % (2 mm clear) | 52 mm | 1.7 L | the grille limits the slide to 34°; needs desk space beside the printer |
| C Stand-off tower | 80 % in shadow | 99 mm | 1.2 L | uses the whole rear gap and hides both labels |
| D Riser drawer | 8 % | 44 mm | large | the printer has to be lifted onto it; base is larger than the bed |
| **E Sidestep** | **0 % (8.5 mm clear)** | **64 mm** | **0.6 L** | chosen; it holds the least |

## Not yet known

- Hook and collar fit on a real H3C.
- Whether every filament slides at 45° without sticking.
- Airflow and chamber temperature with the bin fitted. The clearances are geometric.
- AMS cables often hang through the strip. They need to be routed to the right of the canister.

## Rebuild

```
pip install -r requirements.txt
python -m sidestep.build work models        # parts: STL for checks and renders, STEP and print STL for release
python -m sidestep.checks work > docs/checks.json
python -m sidestep.shots work renders hero  # any of: hero hero_tight product logo exploded removal dock vents panel section direction_A..E
```

All machine-side dimensions live in [`sidestep/panel.py`](sidestep/panel.py), each with its source and
tolerance. Change them there and rebuild.
