# SpikeRoll family: recheck, test plate and cover pictures

[![All three sizes](renders/cover.png)](renders/cover.png)

Tools and pictures covering all three sizes: [Regular](../spikeroll-v2/), [Mini](../spikeroll-mini/) and
[Keychain](../spikeroll-keychain/). **Not yet printed.** What to test: [CHECK_WHEN_HOME.md](../CHECK_WHEN_HOME.md).

## Test plate

`profiles/SpikeRoll_Test_Plate_*.3mf`, one per printer (A1, A1 mini, P1S, H2C). 38 to 46 minutes, 11.5 g, no supports.

![Test plate](renders/testplate.png)

Each patch is a slice cut from the waist of the real part, so the spikes are true size and stand the right way up.
Keychain pieces print at 0.24 mm layers and the others at 0.20 mm, as in the real profiles.

## Recheck (`recheck.py`, results in `recheck.json`)

The first checks measured overhangs on the sides only. This one covers the whole part.

| | Regular | Mini | Keychain |
|---|--:|--:|--:|
| Watertight, one shell, no bad or doubled faces | yes | yes | yes |
| Steepest overhang | 46.6 deg | 46.0 deg | 46.2 deg |
| Area past 45.5 deg | 6.6 mm2 | 5.6 mm2 | 0.5 mm2 |
| Narrowest spike, 0.4 mm below its tip | 0.91 mm | 1.38 mm | 1.17 mm |
| Same, in 0.42 mm lines | 2.2 | 3.3 | 2.8 |

**Found and fixed**

- **Finger socket, Regular and Mini:** the point inside was a small 73 degree dome. It is now a true 45 degree cone.
- **Regular, soft and micro spikes:** 0.1 and 0.05 mm lower, which takes the steepest overhang from 47.6 to 46.6 degrees.
- **Keychain:** nothing to fix; file unchanged.

## Rebuild

```
python recheck.py
python testplate.py [BAMBU_STUDIO_DIR]
python scene.py cover       # cover, lineup, together, testplate
```
