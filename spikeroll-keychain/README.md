# Odd Layer SpikeRoll Keychain

[![SpikeRoll Keychain](renders/hero.png)](renders/hero.png)

The full-size [SpikeRoll](../spikeroll-v2/) with a key loop on top. Same body, same sharp spikes; the loop takes the
place of the thumb dish. One part, one colour, no supports. (The metal ring is not included.)

**Status: this version is not printed yet.** A test piece of the earlier, smaller loop was printed on an H3C on
2026-12-29 and the user said it came out great. This loop has the same shape, about 1.2 to 1.3 times bigger.

| File | For |
|---|---|
| `profiles/SpikeRoll_Keychain_A1.3mf`, `_A1_mini`, `_P1S`, `_H2C` | open and print |
| `models/SpikeRoll_Keychain.3mf`, `.stl` | shape only, for any other printer or slicer |
| `models/SpikeRoll_Keychain.step` | simplified copy for editing in Fusion 360; do not print this one |

Bambu's stock 0.20 mm Standard with 2 walls, 10 % gyroid, **10 top layers** (the solid deck under the loop), no brim,
no supports.

| Bambu Studio 2.5 estimate | A1 | A1 mini | P1S | H2C |
|---|--:|--:|--:|--:|
| Time | 83 min | 78 min | 59 min | 62 min |
| PLA | 20.5 g | 20.5 g | 20.6 g | 20.8 g |

## Checked on the exported files

| Check | Result |
|---|---|
| Size | 36 x 36 x 88.2 mm; the roller itself is 76 mm |
| Watertight, one shell, no degenerate faces | yes |
| Steepest overhang, roller / loop | 45.8 / 45.0 deg |
| Loose islands on any layer | none |
| Ring hole | passes a 5.8 mm round bar |
| Loop | legs 4.6 mm wide, 4 mm thick at the ring, 7 mm at the foot; prints almost entirely solid |

**Loop strength is an estimate:** about 980 N straight and 187 N bent sideways, at a cautious 20 MPa between layers.

## Rebuild

```
python spikeroll_keychain.py --step
python check.py
python profiles.py BAMBU_STUDIO_DIR
python scene.py hero       # hero, loop
```
