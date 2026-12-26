# H3C rear panel: what is known, and what to measure

The photo of the rear panel mentioned in the brief did not reach this session. The map in
[`sidestep/panel.py`](../sidestep/panel.py) was solved instead from four owner photographs of
real H3C machines published on MakerWorld. No dimension here came from guessing, but only the
rows marked **PUB** are Bambu Lab's own numbers.

View: standing behind the printer. x runs right, y runs up, z comes out of the panel. The
origin is the centre of the purge outlet on the outer face of the panel. Millimetres.

## How the map was solved

- One planar bundle adjustment over 4 photos: 224 residuals, 0.93 mm RMS, 6.59 mm worst.
- Scale comes from one number: the 48 x 118 mm outlet published by the maker of a fitted H3C hood.
- Cross-checks that were not used in the solve: the panel height came out at 586 against 587 published,
  the two screws above and below the outlet landed at x = -0.2 and -1.3, and the mains inlet came out
  about 23.5 mm wide, close to a standard C14.
- Known weakness: a second fit put the body at 458 to 469 mm wide against 493 published. Horizontal
  distances far from the outlet may read 3 to 5 % low. That error makes the real clearances larger, not smaller.

## Measure before final CAD

Calipers and ten minutes. The first six decide whether it hangs and holds. The rest confirm clearances.

| # | Measure | Used in this concept | Source | What it drives |
|---|---|---|---|---|
| 1 | Hook slots: depth behind the panel face | 3.6 | **MEAS** | hook thickness |
| 2 | Hook slots: panel sheet thickness | 1.2 | **MEAS** | hook throat |
| 3 | Hook slots: opening height, and the shape of the recess floor | 9.0 ± 1.5 | PHOTO | hook height, 5.5 mm drop |
| 4 | Hook slots: inner and outer edge, both sides | 25.5 / 36.6 ± 1.2 from centre | PHOTO | 8 mm key width and position |
| 5 | Hook slots: height of the lower lip below the outlet centre | 72.8 ± 1.6 | PHOTO | height of everything |
| 6 | Outlet: clear opening inside the liner rim, corner radius, usable depth | 43.6 x 113.6, r 5.8, depth over 4.5. Re-read from closer photos on 26 December 2026; it was 45 x 115 | 3RD + PHOTO | plug of the Easy version; collar of the hanging version |
| 7 | Left grille: right edge and top edge | 25.6 ± 1.6, -130.4 ± 2.4 | PHOTO | left side of the canister, 10.6 mm away |
| 8 | Right grille: left edge | 127.4 ± 2.4 | PHOTO | right side of the canister, 11.2 mm away |
| 9 | Screw heads under the spine: how far they stand out | flush to 1 | PHOTO | relief pockets, 1 mm stand-off |
| 10 | Service panel: left edge, and the edge of a filament buffer if fitted | 131.0 ± 2.1; buffer about 127 | PHOTO | room on the right |
| 11 | Panel: height of the lower edge above the desk | -301.6 ± 5.6 from outlet centre | PHOTO | canister floor at -280 |
| 12 | Route of the AMS cables | not modelled | n/a | they must pass right of the canister |
| 13 | How a purge wad leaves the outlet, and its largest size | under 25 | n/a | 27 mm passage |

Items 1 and 2 only touch the two hook keys. They are separate 1 g parts, so a wrong guess
costs a few minutes of printing, not a new spine.

## All reference values

| Feature | x | y | Source |
|---|---|---|---|
| Purge outlet cut-out | -24 to 24 | -59 to 59 | 3RD |
| Hook slots | ±25.5 to ±36.6 | -72.8 to -63.8 | PHOTO |
| Left ventilation grille | -71.6 to 25.6 | -192.8 to -130.4 | PHOTO |
| Right ventilation grille | 127.4 to 211.5 | -167.7 to -136.7 | PHOTO |
| Service panel | 131.0 to 193.8 | -52.4 to 50.6 | PHOTO |
| Switch and mains inlet | -87.5 to -57.9 | -266.6 to -214.0 | PHOTO |
| Rating label | -46.0 to 26.7 | -266.4 to -214.6 | PHOTO |
| Air-vent warning label | -18.4 to 24.7 | -211.4 to -203.4 | PHOTO |
| Panel | -109.3 to 271.0 | -301.6 to 285.4 | PHOTO |
| Body 493 x 571 x 587, rear clearance 100 | | | PUB |

## Sources

- Bambu Lab: [H3C buying guide](https://bambulab.com/en/support/buying-guide/bambu-lab-h3c) (size), [H3C FAQ](https://bambulab.com/en/h3c/faq) (rear clearance),
  [purge chute replacement](https://wiki.bambulab.com/en/h3c/maintenance/replace-purge-chute), [back panel replacement](https://wiki.bambulab.com/en/h3c/maintenance/replace-back-panel)
- Outlet size: [MakerWorld 3581611](https://makerworld.com/en/models/3581611)
- Photographs studied: MakerWorld [3573540](https://makerworld.com/en/models/3573540), [3566249](https://makerworld.com/en/models/3566249),
  [3582969](https://makerworld.com/en/models/3582969), [3545902](https://makerworld.com/en/models/3545902), [3884997](https://makerworld.com/en/models/3884997),
  [3572255](https://makerworld.com/en/models/3572255). They are not reproduced in this repository.
