# FL-05 THE FLIP: print settings

Every file is already in its print orientation. **Do not rotate the parts. No supports anywhere.**

![Print plates](renders/10_print_plates.png)

## All parts

| Setting | Value |
|---|---|
| Printer | Bambu P- or H-series, or any printer with a 220 × 220 bed and a 0.4 nozzle |
| Layer height | 0.2 mm |
| Material | PLA. PETG for warm places |
| Supports | Off |
| Infill | 15 % |
| Elephant foot compensation | On (Bambu default) |
| Hole / contour compensation | 0, so the coupon result means something |

## By part

| File | Qty | Lies on | Walls | Brim | Colour | Weight each | Time each |
|---|:-:|---|:-:|---|---|--:|--:|
| `FL05_A_Base` | 1 | its bottom | 3 | none | Bone | 87 g | 2 h 19 |
| `FL05_B_Shell_x2` | 2 | its top rim (upside down) | 3 | none | Graphite | 57 g | 1 h 11 |
| `FL05_C_Lid_x2` | 2 | its top face | 3 | none | Graphite | 17 g | 24 min |
| `FL05_D_Tray_Grid` | 1 | its bottom | 3 | none | Bone | 39 g | 1 h 13 |
| `FL05_E_Tray_Lanes` | 1 | its bottom | 3 | none | Bone | 33 g | 49 min |
| `FL05_F_Arm_x8` | 8 | its edge | **4** | **3 mm, outer only** | Orange | 1.4 g | 3 min |

**Whole set: about 318 g and 8 hours** (PrusaSlicer estimate with P1S-like speeds; check yours).

- **The arms need the brim.** Without it the slicer warns of low bed adhesion.
- The shell and lid show the face that lay on the bed, so the plate's texture is the product's finish. Use a textured
  plate and clean it first.
- **Seam: Back** on the shells puts the line on a side you don't see.
- Slow the outer wall of the arms to 100 mm/s or less. The round ends are the bearings.

## Plates

| 3MF | Contents | Size |
|---|---|---|
| `FL05_fit_test_first` | Coupon + one Standard, Loose and Snug arm | small |
| `FL05_plate1_shells_lids` | 2 shells, 2 lids, graphite | 256 × 256 |
| `FL05_plate2_base_trays` | Base, both trays, bone | 256 × 256 |
| `FL05_plate3_arms` | 8 arms, orange | small |

One colour per plate, so no AMS and no purge waste. The 3MF files hold geometry only: set material, walls and brim
yourself.

## Print the fit test first

About 25 minutes and 9 g. Push each arm's pins into the coupon, level, then turn it.

| What you find | Use |
|---|---|
| Standard drops under its own weight and barely wobbles | **Standard** |
| Standard drags or sticks | **Loose** |
| Standard wobbles and Snug still falls freely | **Snug** |
| Even Loose sticks | Fix the printer first: flow calibration, then hole compensation |

## PETG

Same files. PETG pins string and grip more, so expect to need Loose arms. Print the coupon in PETG too. PLA arms
in a PETG box is also worth trying, since unlike plastics often run smoother.
