# Odd Layer EL-01 EdgeLock

[![EdgeLock on a desk](renders/01_hero.png)](renders/)

**A cable dock that clamps onto the edge of any desk, nightstand or shelf from 12 to 45 mm thick.
It needs no screws, tape or magnets.** It holds four charging cables. The plug rests against the
dock, so it can't slide off the edge and fall behind the furniture.

It has two printed parts and no hardware. Print it on its own plate, with no supports.

> **Status: CAD-validated, not yet printed.**
> - The generator runs 22 automated checks and all 22 pass.
> - Your first print on the H2C is the real test. Follow [`TEST_ON_H2C.md`](TEST_ON_H2C.md); it takes about 30 minutes of hands-on time.

## Files

| File | What it is |
|---|---|
| [`models/3mf/EL01_EdgeLock_plate.3mf`](models/3mf/EL01_EdgeLock_plate.3mf) | **Start here.** Both parts on one plate, already the right way up. Body charcoal, jaw orange. |
| [`models/stl/EL01_A_Body.stl`](models/stl/EL01_A_Body.stl) | Body (head + spine), in print orientation |
| [`models/stl/EL01_B_Jaw.stl`](models/stl/EL01_B_Jaw.stl) | Jaw, in print orientation |
| [`models/EL01_Assembly_on_25mm_desk.stl`](models/EL01_Assembly_on_25mm_desk.stl) | The assembled dock on a 25 mm desk. For viewing only; don't print it |
| [`docs/EL01_drawing.png`](docs/EL01_drawing.png) | Dimensioned drawing: sections cut from the CAD solids, plus the specs |
| [`models/EL01_validation_report.md`](models/EL01_validation_report.md) | All 22 checks, the lock and strength calculations, and the slice check |
| [`MAKERWORLD_LISTING.md`](MAKERWORLD_LISTING.md) | Listing copy, tags, photo shot list and print profile |
| [`TEST_ON_H2C.md`](TEST_ON_H2C.md) | What your first print has to prove before publishing |
| `edgelock.py`, `el/` | The parametric generator. It rebuilds, checks and exports everything |

## Print settings (Bambu Studio)

| Setting | Value | Why |
|---|---|---|
| Printer | Any Bambu: H2C/H2D/H2S, X1, P1S/P2S, A1, A1 mini | The parts fit a 180 mm plate |
| Process | **0.20 mm Standard** | |
| Wall loops | **3** | The spine and collar walls carry the load |
| Top / bottom shells | 5 / 4 | |
| Sparse infill | 15 % gyroid (grid is fine too) | |
| Supports | **Off** | Nothing needs them. The jaw has one 8.5 mm bridge over its bore |
| Brim | **Auto** (the default) | See the jaw note below |
| Seam | Aligned | Keep seams off the bore's front and back faces (see the test plan) |
| Material | **PLA** for desks and nightstands. **PETG** near windows, radiators or other warm places | |
| Plate | Textured PEI, or smooth PEI with glue for PETG | |
| Colours | Body charcoal / black, jaw orange (optional) | The orange marks the part you touch |

- **Expected cost:** about 28 g of PLA and about 65 minutes for the plate. That is PrusaSlicer's estimate with Bambu-like speeds; Bambu Studio will show its own figure.
- **The jaw stands 28 mm tall** on a 363 mm² footprint. PrusaSlicer's generic adhesion model flags it, but Bambu textured PEI holds parts like this well. If the jaw ever wobbles or lifts on your plate, give the jaw (only) a 3 mm outer brim. PrusaSlicer reports no warnings with that brim.

## Putting it together (once, 10 seconds)

1. Hold the body by its head, with the spine hanging down.
2. Slide the jaw onto the spine from the bottom end. The orange tab faces the same way as the front of the head.
3. Near the end it clicks past a small bump. That bump keeps the jaw from sliding off.

To take the jaw off again, press the bump on the spine's side in with a fingernail and slide the jaw down.

## Fitting and removing

1. Let the jaw slide to the bottom of the spine.
2. Hook the head over the edge of the desk.
3. **Push the orange jaw up from underneath, close to the spine.** Squeezing it against the head with thumb and finger works best.

It stays where you leave it. Lifting the dock only locks it tighter.

**To remove it:** press the orange tab down, then slide the dock off the edge.

**Cables:** drop each cable into the seat that fits it, from thinnest to thickest: Ø 3.6, 4.4, 5.2 and 6.0 mm. The plug stays on the desk side.

**Where it fits:**
- a flat edge;
- about 31 mm of clear space under the top, back from the edge, for the jaw;
- about 65 mm of free space below the desk top, in front of the edge (the spine hangs 64 mm down).

It won't fit where a drawer front or frame rail sits right under the edge.

## How the lock works

[![Section through the lock](renders/03_how_it_works.png)](renders/03_how_it_works.png)

The jaw is a **self-locking sliding jaw**, the same idea as the sliding jaw of a bar clamp.

1. The desk pushes down on a ridge at the tip of the jaw's arm, 31 mm from the spine.
2. That tips the jaw's collar until it bears on the spine in two places: the outer wall's top edge and the inner wall's bottom edge, 10 mm apart.
3. The two contact forces squeeze the spine, and friction there grows in step with the load. The collar can't slide down, however hard the dock is pulled.

The condition for locking is **μ ≥ h / 2L = 10 / 62 = 0.16**. Printed PLA on PLA sits around 0.3–0.45, so the margin is about 2×. Clearance doesn't appear in that condition: a loose or tight print only changes how far the collar tilts before it locks (1.4–3.7°).

**Fitting:** pushing up near the spine tips the collar onto its other, longer contact pair, so it slides. It keeps sliding as long as μ < 0.67.

**Releasing:** pressing the tab down tips the collar back out of the lock, which takes about 4–16 N.

## The numbers

| | |
|---|---|
| Desk thickness | 12–45 mm rated. The jaw can geometrically reach 3–46 mm |
| Clamping force | About 16–23 N from a 40 N squeeze, depending on friction |
| Lift-off | Self-locking: pulling up only tightens it |
| Sideways hold | About 9–14 N, by friction (the dock can be slid along the edge on purpose) |
| Strength | A 150 N yank keeps every bending stress below about 36 MPa (PLA ≈ 45 MPa along the roads) |
| Sliding fit | 0.25 mm per side on the lock faces, 0.5 mm per side across. Never binds in the printer-variation corners (0.25–0.65 mm total) |
| Cable seats | Ø 3.6 / 4.4 / 5.2 / 6.0 mm. Snap throats 0.9 mm narrower. Each stops plugs ≥ 1.1 mm thicker than its throat |
| Size | Body 75 × 54 × 28 mm, jaw 52 × 28 × 16 mm |

Every value above comes from [`models/EL01_validation_report.md`](models/EL01_validation_report.md).

## What still needs a real print

See [`TEST_ON_H2C.md`](TEST_ON_H2C.md). The open questions are:
- the real collar-to-spine friction;
- how hard people actually squeeze when fitting it;
- whether real cables snap into the seats;
- whether the jaw prints well without a brim;
- whether a PLA dock creeps under a constant clamp.

## Rebuilding

```
pip install manifold3d numpy trimesh networkx lxml matplotlib shapely
python edgelock.py            # build, 22 checks, export, report, drawing (about 7 s)
cd render && npm install && cd .. && python edgelock.py --render     # plus the 7 renders
```

All dimensions live in [`el/params.py`](el/params.py). The optional slice check needs `prusa-slicer` on the PATH.
