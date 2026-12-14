# SR10 · 1/10 AWD brushless speed-run car

![SR10, static ride height](renders/01_hero.png)

**A 3D-printed 1/10 four-wheel-drive speed-run car designed for 50–56 mph on 3S.** It has a 3650
brushless motor, shaft drive to two 2.8:1 diffs, double wishbones at all four corners on 70 mm
oil shocks, a servo-driven bellcrank steering linkage, a front splitter and a rear wing. Every
structural part is PAHT-CF / PA-CF and prints flat on a 256 × 256 mm plate (Bambu Lab H2S /
H2C). The bumpers are TPU 95A.

The car comes out of one parametric Python generator, `sr10.py`. It builds every part as an
exact solid and places each one, along with every bought-in part and every screw, at its
assembled position. It then checks the assembly in 37 poses, measures the wall around every
bolt hole, simulates every part's print layer by layer, and exports print-ready STL and 3MF
files, two assembly GLBs, a validation report and the [BOM](BOM.md).

> **Status: designed and checked in CAD only. Nothing has been printed, assembled or driven.**
> All the automated checks pass (summary below; numbers in
> [`models/SR10_validation_report.md`](models/SR10_validation_report.md)). There is one documented
> exception to the 3 mm hole-wall rule, at the servo ears. Strength, heat, aero and top speed are
> predictions only. [What a prototype must still prove](#what-cad-cannot-prove) is listed below.

| | |
|---|---|
| Target | 50–56 mph on 3S: 3650 at 3900 kV with 26–28T, or 4300 kV with 24–26T (54T 32P spur, 2.8:1 diffs) |
| Layout | AWD shaft drive · 260 mm wheelbase · 190 mm over the tyres · 6 mm ride height · 412 mm long, splitter to rear bumper |
| Suspension | Double wishbone, 70 mm oil shocks · 1.5° front camber · 4° caster · 1° rear camber · **2° rear toe-in** |
| Steering | Servo → bellcrank pair + drag link → tie rods · 20° lock · bump steer ≤ 0.002° over ±5 mm |
| Printed | 27 designs, 34 parts · PAHT-CF / PA-CF + TPU 95A bumpers · 3 PAHT-CF plates + 1 TPU plate |
| Hardware | 69 M3 socket-head screws (11 lengths) · 73 M3 nylocks · 12 × MR105-2RS · 4 × 6700-2RS |
| Supports | none, except the two front C-hubs (about 40 mm³ of tree support each) |

![Bare chassis](renders/05_bare_chassis.png)

## Modules

| Module | Parts (STL) | What it does |
|---|---|---|
| **M1** Main chassis | `M1_CH_F`, `M1_CH_R`, `M1_BATT_TRAY`, `M1_ESC_DECK` | A 372 mm, 6 mm thick plate is longer than the bed, so it is split at the middle. Three plan-view dovetails take the in-plane load, and the battery tray (right) and ESC deck (left) are bolted across the joint to take bending. Every chassis screw head sits in an underside counterbore, so the bottom is flush. Built in: two servo towers, bellcrank posts, a receiver pad, strap slots with underside channels for two 20 mm Velcro straps, and bolt patterns for both gearboxes, the motor mount, the splitter and the bumpers. |
| **M2** Suspension | `M2_LA_A`/`LA_B` (×2 each), `M2_UA` (×4), `M2_CHUB_L/R`, `M2_KN_L/R`, `M2_CARR_L/R`, `M2_TOWER` (×2), `M2_BC_L/R`, `M2_DRAG_LINK` | Front and rear use the same arms. The front has a C-hub plus a knuckle on two M3 kingpin screws, with captive nylocks in the knuckle; the 1.5° camber is built into the knuckle's bearing bore. The rear carriers have 2° toe-in and 1° camber built into their bores. One shock tower design serves both ends. Steering runs servo → left bellcrank → drag link (a parallelogram) → right bellcrank. Each tie-rod ball sits on its arm's inner-pivot line, which is why there is no bump steer. |
| **M3** Drivetrain | `M3_GB_LOWER_F/R`, `M3_GB_CAP_F/R`, `M3_MOTOR_MOUNT` | The gearbox housings are split at the shaft plane. The lower half prints bottom-down with every bore open upward. The cap prints split-face-down, and every bore in it is a 45° teardrop, so neither needs support. The motor mount is a vertical plate: the 3650 slides sideways in two counterbored slots, giving 27.28–33.40 mm of centre distance. That covers 16T 32P up to 28T Mod 0.8 on the 54T spur. |
| **M4** Aero & bumpers | `M4_SPLITTER`, `M4_WING`, `M4_WING_STAY` (×2), `M4_BUMPER_F/R` | A front splitter with a chin lip and side fences. An inverted flat-top wing at 6° with endplates, on two stays bolted to the rear shock tower. Hollow TPU 95A bumpers (5 mm walls) that crush on impact, with nylocks in hex pockets on top. |
| **M5** Assembly & verification | `sr/assemble.py`, `sr/checks.py`, `sr10.py` | Places every printed part, bought-in part and screw at its assembled 3D position in 13 named poses plus a 24-pose steering sweep. Checks collisions, hole walls, bed fit and supports; exports everything; writes the report and BOM. |

![Steering at full lock with 5 mm bump](renders/06_steering_lock_bump.png)

*Front-left corner at 20° lock with 5 mm bump (wheel hidden): the C-hub, knuckle, tie rod, bellcranks and drag link.*

## Validation summary

All of these are measured from the geometry on every run (`python sr10.py`):

| Check | Result |
|---|---|
| Zero overlapping geometry | 37 poses (static, ±5 mm bump/droop, ±20° lock, lock with bump/droop, roll, 16T and 28T pinions, plus a ±5/10/15/20° × −5/0/+5 mm steering sweep): 0 overlaps. Screws are modelled as solids at their chosen length, so a misaligned hole shows up as a collision. |
| ≥ 3.0 mm wall around every M3/M4 hole | 139 registered holes, thinnest 3.10 mm. A second pass follows every screw through every part it passes (138 pairs): all ≥ 3.0 mm except the **4 servo-ear holes, 2.60 mm on the servo-case side**. The servo's own ear holes are only 4.5 mm from its case, so 3 mm is physically impossible there. |
| Nut pockets and counterbores | ≥ 2.0 mm wall (design rule), thinnest 2.09 mm (knuckle kingpin nut pocket) |
| Fits flat on 256 × 256 | All 27 designs; the largest is the front chassis half at 198 × 140 mm |
| Minimal supports | Layer-by-layer simulation: 25 of 27 designs need none (longest bridge 21.5 mm). The 2 C-hubs need about 40 mm³ each. |
| Screw lengths | All 69 screws have a stocked length with 1.0–5.8 mm of thread past the nylock |
| Camber and toe | Measured from the posed model: FL camber −1.50°, RL toe +2.00°. Bump steer ≤ 0.002°. |
| Shock stroke | 61.0–69.1 mm over ±5 mm wheel travel (shock range 55–70 mm) |
| Pinion range | 16T–28T in both 32P and Mod 0.8 fit the slot |
| Files | Every STL and 3MF is re-read from disk: watertight, on z = 0, inside the bed margin |

![Print plates](renders/07_print_plates.png)

## What CAD cannot prove

These need a real print and a real car:

1. **Strength.** Arms, C-hubs, knuckles and the chassis joint are sized by rule (3 mm walls, 4 walls of PAHT-CF), not by FEA. Crash-test the front corner first (C-hub ears and kingpin screws) and the chassis dovetail joint under a battery-heavy landing.
2. **Fits that depend on your printer.** Bearing seats are modelled at OD + 0.4 mm and bolt holes at 3.4 mm. Print one knuckle and one gearbox lower first, and check an MR105, a 6700 and an M3 screw in them.
3. **Bought-in part dimensions.** The diffs, CVDs, cups, bevel pinions and spur hub are generic 1/10 touring envelopes (listed in the BOM with every dimension the model assumes). Measure yours against `sr/params.py` before printing the gearboxes.
4. **Short steering links.** The tie rods are 23.6 mm ball-to-ball, which is short for standard turnbuckles. Compact rod ends on an M3 grub screw are the likely answer.
5. **Plain pivots.** The bellcranks and drag link turn directly on M3 screw shanks (the locked bearing sizes do not fit there). Watch them for wear and slop, and add brass bushings if needed.
6. **Heat.** PAHT-CF is close to the motor and ESC. Log motor and ESC temperatures on the first pulls. The motor mount and gearboxes can be annealed.
7. **Speed and aero.** Top speed comes from motor kV × voltage × 0.85 with no tyre growth. The splitter and wing are not CFD-checked. Use belted tyres for any run over about 40 mph.
8. **Servo ear walls (2.6 mm).** Check the towers for cracking after the first hard crash.

## Files

| Path | What |
|---|---|
| `models/stl/M<module>_<PART>.stl` | Every printed part, already in its print orientation (import and do not rotate) |
| `models/3mf/plate01–03_PAHT-CF.3mf`, `plate04_TPU95A.3mf` | Every printed copy packed onto 256 × 256 plates, one material per plate |
| `models/SR10_assembly_static.glb` | The whole car at ride height: printed parts, bought-in parts and screws at their assembled positions |
| `models/SR10_assembly_lock_left_bump.glb` | The same at 20° left lock with 5 mm bump |
| `models/SR10_validation_report.md` · `models/validation.json` | Every measured number behind the checks |
| [`BOM.md`](BOM.md) | Screws with exact lengths and quantities, nuts, bearings, bought-in parts, and which face each STL goes down on |
| `renders/` | 01 hero · 02 rear three-quarter · 03 top · 04 side · 05 bare chassis · 06 steering at lock + bump · 07 print plates |
| `sr10.py`, `sr/` | The generator |

| Generator module | Role |
|---|---|
| `sr/params.py` | Every dimension in one place, marked LOCKED (from the brief) or DESIGN (a choice, with its reason) |
| `sr/kin.py` | Hard points; numerical suspension, steering and servo solutions for any pose |
| `sr/m1_chassis.py` … `sr/m4_aero.py` | The four part modules |
| `sr/hardware.py` | Bought-in parts as exact outer envelopes, grouped in kits that may touch each other |
| `sr/reg.py` | Part, hole and fastener registries; screw length selection |
| `sr/assemble.py` | Module 5: builds the car and places every item for a pose |
| `sr/checks.py` | Collision, hole-wall, bed-fit and support-simulation checks |
| `sr/analysis.py`, `sr/report.py`, `sr/export.py`, `sr/render.py` | Tables, report and BOM, STL / 3MF / GLB export, Blender renders |

![Top view](renders/03_top.png)

## Regenerating

```bash
pip install manifold3d trimesh shapely numpy lxml            # geometry, checks, export (lxml: 3MF)
pip install bpy                                              # Blender as a Python module (5.x), for the renders
python sr10.py                  # everything: checks, exports, report, BOM, renders
python sr10.py --no-render      # skip the renders
python sr10.py --quick          # skip the steering sweep and the support simulation
```

Change a number in `sr/params.py` and run again. The geometry, screw lengths, BOM, plates and
every check are regenerated, and the run exits non-zero if any check fails. The full run takes
a few minutes on a laptop CPU; the renders use Cycles on the CPU.
