# Odd Layer Triangle and Pentagon Fidgets

[![Triangle and Pentagon](renders/hero.png)](renders/hero.png)

Companions to the Odd Layer Hexagon Fidget: nested rings that print flat in one piece, then slide up into a stepped
pyramid, drop the other way, and twist into a spiral. Each comes with and without a stick. The hexagon itself is
unchanged and is not in this folder.

**Only the triangle is going ahead** (2026-12-29). The pentagon is finished in CAD but shelved.

**Status: finished in CAD, not yet printed.** What to test: [CHECK_WHEN_HOME.md](../CHECK_WHEN_HOME.md).

## Files

| File | What it is for |
|---|---|
| `profiles/Ring_Gap_Test_*.3mf` | **print this first:** three tiny pentagons with 0.35, 0.45 and 0.55 mm gaps |
| `profiles/Triangle_Fidget_*.3mf`, `Triangle_Fidget_Stick_*.3mf` | triangle, ready to print |
| `profiles/Pentagon_Fidget_*.3mf`, `Pentagon_Fidget_Stick_*.3mf` | pentagon, ready to print |
| `models/*.3mf`, `*.stl` | shape only, for any other printer or slicer |
| `models/*.step` | every ring as its own solid, for Fusion 360 |

The ending of each profile name is the printer: A1, A1_mini, P1S or H2C. PLA, 0.4 mm nozzle, Bambu's stock
0.20 mm Standard with 2 walls, 15 % gyroid, no brim, no supports. On the P1S and H2C, leave the door or lid open.

| Bambu Studio 2.5 estimate | A1 | A1 mini | P1S | H2C | PLA |
|---|--:|--:|--:|--:|--:|
| Triangle | 77 min | 75 min | 70 min | 70 min | 45 g |
| Triangle with stick | 96 min | 91 min | 82 min | 83 min | 46 g |
| Pentagon | 74 min | 73 min | 68 min | 74 min | 49 g |
| Pentagon with stick | 94 min | 89 min | 80 min | 86 min | 50 g |
| Ring gap test | 27 min | 26 min | 23 min | 23 min | 7.5 g |

## The design

| | Triangle | Pentagon |
|---|--:|--:|
| Size, flat | 87 x 77 x 14 mm | 76 x 73 x 14 mm |
| Moving rings around the solid middle | 10 | 12 |
| Rise when fully popped (computed) | 25.5 mm | 30.6 mm |
| Twist, middle against outside, each way (computed) | 14 deg | 29 deg |

Every wall leans outward by 1.2 mm at half height. A ring slides 2.55 mm inside its neighbour, then its wide middle
meets the narrower mouth and stops. Walls are 1.6 mm. The triangle twists less because its corners catch sooner.
The stick is round, 8 mm thick and 40 mm tall, with a flared root.

![Flat and twisted](renders/flat.png)

## What was checked

On the exported files (`models/checks.json`, `profiles/estimates.json`):

| Check | Result |
|---|---|
| Separate watertight solids | 11 (triangle), 13 (pentagon), as intended |
| Steepest overhang | 44.5 and 44.2 deg |
| Gap between rings | 0.45 mm nominal, 0.44 mm at the tightest measured point |
| Rings in the print paths | separate on all 20 layers checked, all four printers |
| First-layer gap | 1.1 mm, so a little squish should not weld the rings |
| Can a ring slide or tilt out? | no way out found: 160 poses tried at each of 4 heights, for every pair of rings |

**Unverified until printed:** the 0.45 mm gap, the feel, whether it clicks, whether it holds its shape when popped,
and whether thin walls flex enough to let a ring escape. The simulation treats rings as stiff.
**Weak point:** the stick, because its layers run across it. A cautious estimate is about 2.5 kg of sideways push at the tip.

Looser or tighter: change `gap` in `Params`, top of `fidget.py`.

## Rebuild

```
python fidget.py --step
python check.py
python profiles.py BAMBU_STUDIO_DIR
python ringtest.py [BAMBU_STUDIO_DIR]
python scene.py hero       # hero, triangle, pentagon, flat, plate
```
