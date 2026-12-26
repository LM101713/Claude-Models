# Sidestep: a purge bin concept for the Bambu Lab H3C

[![Sidestep installed on the H3C](renders/01_installed.jpg)](renders/01_installed.jpg)

A premium purge bin that hangs on the back of the H3C without covering either ventilation
grille. A slanted hood closes over the purge outlet. A 45° slide inside it moves the purge
sideways into a canister that sits in the one clear strip of the panel, between the grilles.
Lift the canister 12.5 mm, pull, and empty it.

## Start here: Sidestep Easy (two parts, no hooks, fluted)

[![Sidestep Easy on the H3C](makerworld/images/01-cover.jpg)](makerworld/images/01-cover.jpg)

The version to print. The hood pushes into the purge outlet and four long springs hold it there. The bin stands
on the desk, in the clear strip between the grilles. To empty it, pull it straight back, tip it, slide it back.

| | |
|---|---|
| Print first | [`makerworld/1-fit-test-print-first.3mf`](makerworld/1-fit-test-print-first.3mf), 26 g. It should push into the outlet, stay put, and pull out by hand |
| Then print | [`makerworld/2-sidestep.3mf`](makerworld/2-sidestep.3mf), hood and bin on one plate, about 215 g |
| Settings | 0.2 mm layers (0.28 mm is quicker), 3 walls, 15 % infill, no supports, 5 mm brim on the bin |
| Time | 6 h 12 m at 0.2 mm, 4 h 44 m at 0.28 mm, estimated in PrusaSlicer |
| Capacity | 0.9 L below the notch |
| Space needed | 74 mm behind the printer, on the same flat surface it stands on |
| Outlet it fits | 42 to 46.5 mm clear width, at least 10 mm deep |
| Left grille / right grille | 0 % covered, 10.6 mm / 11.2 mm clear |

**Not printed yet.** The fit in the outlet, PLA in the printer's exhaust heat, and stringy purge still need a real
test: [`makerworld/PRINT_TEST.md`](makerworld/PRINT_TEST.md).

- Other looks that were tried: [`looks/looks.jpg`](looks/looks.jpg)
- MakerWorld title, description, tags and photo list: [`makerworld/MAKERWORLD_LISTING.md`](makerworld/MAKERWORLD_LISTING.md)
- Single parts as STL: [`models/slat/`](models/slat/)
- The earlier plain version, with STEP: [`models/easy/`](models/easy/). Its `bin_with_mark` carries the Bambu Lab logo and is not for upload
- CAD checks: [`docs/slat-checks.json`](docs/slat-checks.json). Purge drop simulation: [`docs/slat-purge-sim.txt`](docs/slat-purge-sim.txt)

```
python -m sidestep.easy build work rel            # plug, fit test and the plain version
python -m sidestep.looks build work slat          # the fluted hood and bin, installed and print orientation
python -m sidestep.easy check <dir>               # collisions, fit range, vents: hood.stl, bin.stl, fit_test.stl as installed
python -m sidestep.layers models/slat/bin.stl     # overhangs, layer by layer
python -m sidestep.pack models/slat makerworld    # 3MF plates
```

## The hanging version

**Superseded.** Its parts were built for a 45 mm wide outlet opening. Closer photos suggest about 43.6 mm, so the collar may be
too wide: rebuild it before printing. Sidestep Easy above already allows for this.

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
