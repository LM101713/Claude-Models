# SR10 · 1/10 AWD brushless speed-run car

![SR10, static ride height](renders/01_hero.png)

**A 3D-printed 1/10 four-wheel-drive speed-run car designed for 50–56 mph on 3S.** It has a 3650
brushless motor, shaft drive to two 2.8:1 diffs, double wishbones at all four corners on 70 mm
oil shocks, a servo-driven bellcrank steering linkage with 30° of lock, a bolt-on upper deck
that ties both gearboxes and the motor mount together, a front splitter and a rear wing. Every
structural part is PAHT-CF / PPA-CF and prints flat on a 256 × 256 mm plate (Bambu Lab H2S /
H2C). The bumpers and splitter are TPU 95A.

The car comes out of one parametric Python generator, `sr10.py`. It builds every part as an
exact solid and places each one, along with every bought-in part and every screw, at its
assembled position. It then checks the assembly in 53 poses (droop to bottom-out, lock to
lock), measures the wall around every bolt hole and heat-set insert, simulates every part's
print layer by layer, runs first-principles models of chassis torsion, bump loads and the 3S
drivetrain, and exports print-ready STLs grouped by material, 3MF plates, a DXF + STEP for an
optional aluminium motor plate, two assembly GLBs, a validation report and the [BOM](BOM.md).

> **Status: designed and checked in CAD only. Nothing has been printed, assembled or driven.**
> All the automated checks pass (summary below; numbers in
> [`models/SR10_validation_report.md`](models/SR10_validation_report.md)). There is one documented
> exception to the 3 mm hole-wall rule, at the servo towers. Stiffness, stress, heat and top speed
> come from engineering models with stated assumptions, not from commercial FEA or testing.
> [What a prototype must still prove](#what-cad-cannot-prove) is listed below.

| | |
|---|---|
| Target | 50–56 mph on 3S: 3650 at **4300 kV with 22T** (54 mph modelled) or 3900 kV with 24T (53 mph), 54T 32P spur, 2.8:1 diffs |
| Layout | AWD shaft drive · 260 mm wheelbase · 190 mm over the tyres · 6 mm ride height · 412 mm long, splitter to rear bumper |
| Suspension | Double wishbone, 70 mm oil shocks, ±6 mm travel · 1.5° front camber · 4° caster · 1° rear camber · **2° rear toe-in** |
| Steering | Servo → link → drag link + bellcrank pair → tie rods · **30° lock** (outside wheel 23.6°) · bump steer ≤ 0.03° over ±6 mm |
| Chassis | 6 mm plate + 5 mm upper deck on four 30 mm standoffs, tied to the motor mount: modelled torsional stiffness ×5.4 over the plate alone |
| Printed | 29 designs, 36 parts · PAHT-CF / PPA-CF + TPU 95A bumpers and splitter · 3 PAHT-CF plates + 1 TPU plate |
| Hardware | 74 M3 socket-head screws (12 lengths, class 12.9) · 38 M3 heat-set inserts · 31 M3 nylocks · 4 standoffs · 12 × MR105-2RS · 4 × 6700-2RS |
| Supports | none, except the two front C-hubs (about 40 mm³ of tree support each) |

![Bare chassis](renders/05_bare_chassis.png)

## Engineering pass

![Upper deck, motor mount and dust cover](renders/08_upper_deck_motor_mount.png)

What changed after the first layout, and why:

| Area | Change |
|---|---|
| **Upper deck** (`M1_UPPER_DECK`) | A 5 mm PAHT-CF spine with two ribs, 30 mm above the gearbox caps on four M3 × 30 standoffs that screw onto the inner gearbox through-bolts, plus a fifth screw into the motor mount. It closes the chassis into a box section over the centre driveshaft. Beam-model torsional stiffness: 0.41 → 2.21 N·m/deg. |
| **Motor mount** | The web under the motor is 5 mm and **cannot be thicker**: a 3650 shaft is only 15 mm long, and 5 mm of web plus the pinion's set-screw boss already uses all of it. The mount is stiffened around the motor instead: a 5 mm frame on the pinion side everywhere outside the pinion's path (10 mm section), an 8 mm base flange on three bolts, and a tab that bolts to the upper deck. |
| **Aluminium plate option** | `models/motor_plate_option/`: a 2D DXF and a STEP of a 3 mm 6061 plate, and a printed carrier (`M3_MOTOR_MOUNT_AL.stl`) that takes it on three countersunk screws. Checked in the assembly like every other part. It also pulls heat out of the motor face. |
| **Dust cover** (`M3_DUST_COVER`) | A removable tunnel over the 54T spur and every pinion position, held by two of the motor-mount bolts. Prints standing on its edge with no support. |
| **Heat-set inserts** | 38 M3 × 5.7 mm brass inserts in 4.0 × 6.4 mm pockets at every hinge pin, outer pivot, kingpin, shock pin (arm and tower), servo screw and ball stud. Screws no longer cut or wear the nylon. |
| **Datasheet fitment** | Motor shaft length, ESC, servo, receiver, battery and insert dimensions were checked against published data and the pockets updated; bearing seats are now OD + 0.15 mm. Sources and the items that could **not** be confirmed are in the validation report, section 8. |
| **Steering to 30°** | The servo link now drives the middle of the drag link, and the knuckle arm and bellcrank were re-laid so the tie rod stays 39° or more away from toggle at full lock. The first 30° layout reached the lock but sat 14° from toggle, which the new check caught. |
| **Splitter** | Now TPU 95A, with the bumpers. |

## Modules

| Module | Parts (STL) | What it does |
|---|---|---|
| **M1** Main chassis | `M1_CH_F`, `M1_CH_R`, `M1_UPPER_DECK`, `M1_BATT_TRAY`, `M1_ESC_DECK` | A 372 mm, 6 mm thick plate is longer than the bed, so it is split at the middle. Three plan-view dovetails take the in-plane load, and the battery tray (right) and ESC deck (left) are bolted across the joint to take bending. Every chassis screw head sits in an underside counterbore, so the bottom is flush. Built in: two servo towers, bellcrank posts, a receiver pad, strap slots with underside channels for two 20 mm Velcro straps, and bolt patterns for both gearboxes, the motor mount, the splitter and the bumpers. |
| **M2** Suspension | `M2_LA_A`/`LA_B` (×2 each), `M2_UA` (×4), `M2_CHUB_L/R`, `M2_KN_L/R`, `M2_CARR_L/R`, `M2_TOWER` (×2), `M2_BC_L/R`, `M2_DRAG_LINK` | Front and rear use the same arms. The front has a C-hub plus a knuckle on two M3 kingpin screws into heat-set inserts in the knuckle; the 1.5° camber is built into the knuckle's bearing bore. The rear carriers have 2° toe-in and 1° camber built into their bores. One shock tower design serves both ends. Steering runs servo horn → link → the middle of the drag link, which swings on two mirror-image bellcranks (a parallelogram) → tie rods. The tie-rod balls are placed so the rod aims at the suspension's instant centre, which is why there is almost no bump steer. |
| **M3** Drivetrain | `M3_GB_LOWER_F/R`, `M3_GB_CAP_F/R`, `M3_MOTOR_MOUNT`, `M3_DUST_COVER` | The gearbox housings are split at the shaft plane. The lower half prints bottom-down with every bore open upward. The cap prints split-face-down, and every bore in it is a 45° teardrop, so neither needs support. The motor mount is a vertical plate: the 3650 slides sideways in two slots, giving 27.28–33.40 mm of centre distance. That covers 16T 32P up to 28T Mod 0.8 on the 54T spur. |
| **M4** Aero & bumpers | `M4_SPLITTER`, `M4_WING`, `M4_WING_STAY` (×2), `M4_BUMPER_F/R` | A TPU front splitter with a chin lip and side fences. An inverted flat-top wing at 6° with endplates, on two stays bolted to the rear shock tower. Hollow TPU 95A bumpers (5 mm walls) that crush on impact, with nylocks in hex pockets on top. |
| **M5** Assembly & verification | `sr/assemble.py`, `sr/checks.py`, `sr10.py` | Places every printed part, bought-in part and screw at its assembled 3D position in 13 named poses plus a 40-pose steering sweep. Checks collisions, steering binding, hole walls, bed fit and supports; runs the simulations (`sr/sim.py`); exports everything; writes the report and BOM. |

![Steering at full lock with 6 mm bump](renders/06_steering_lock_bump.png)

*Front-left corner at 30° lock with 6 mm bump (wheel hidden): the C-hub, knuckle, tie rod, bellcranks, drag link and servo link.*

## Validation summary

All of these are measured from the geometry on every run (`python sr10.py`):

| Check | Result |
|---|---|
| Zero overlapping geometry | 53 poses: static, ±6 mm (shock fully extended to bottom-out), ±30° lock, lock with bump/droop, roll, 16T and 28T pinions, plus a ±10/20/25/30° × −6/−3/0/+3/+6 mm steering sweep covering the servo horn, servo link, drag link, bellcranks, tie rods and front CVDs: 0 overlaps. Screws are modelled as solids at their chosen length, so a misaligned hole shows up as a collision. |
| Steering binding | Every sweep pose reaches its commanded lock; servo travel at most 25.5° (of ±45°); tie rod never closer than 39° to in line with the knuckle arm |
| ≥ 3.0 mm wall around every M3/M4 hole | 149 registered holes and insert pockets, and a second pass that follows every screw through every part it passes (146 pairs): all ≥ 3.0 mm except the **4 servo-tower insert pockets, 2.55 mm on the servo-case side**. The servo's ear holes are 4.75 mm from its case, so 3 mm is physically impossible there. |
| Nut pockets and counterbores | ≥ 2.0 mm wall (design rule) |
| Fits flat on 256 × 256 | All 29 designs; the longest is the upper deck at 223 × 41 mm |
| Minimal supports | Layer-by-layer simulation: 26 of 29 designs need none. The 2 C-hubs need about 40 mm³ each. |
| Screw lengths | All 74 screws have a stocked length: 1.0–5.8 mm of thread past each nylock, 5.0–5.7 mm of thread inside each insert |
| Camber and toe | Measured from the posed model: FL camber −1.50°, RL toe +2.00°. Bump steer ≤ 0.03° over ±6 mm. |
| Shock stroke | 60.7–69.5 mm over ±6 mm wheel travel (shock range 55–70 mm) |
| Gear mesh | 54T + 20T = 29.369 mm, 54T + 24T = 30.956 mm; 16T–28T in 32P and Mod 0.8 all fit the 27.28–33.40 mm slot |
| Files | Every STL and 3MF is re-read from disk (watertight, on z = 0, inside the bed margin); the motor-plate DXF and STEP are read back and the STEP volume matches the model |

Modelled (first-principles, assumptions in the report, sections 9–11):

| Model | Result |
|---|---|
| Chassis torsion (3D beam finite elements) | Plate alone 0.41 N·m/deg → with the upper deck and motor-mount tie 2.21 N·m/deg (×5.4); ×3.8 if the nylon is moisture-conditioned |
| 55 mph bump (6 mm square edge, force bounded by tyre stiffness) | 186 N up + 128 N back at the wheel. Peak stress in the arms about 10 MPa, shock-tower root 15 MPa, against 80 MPa for conditioned PAHT-CF (factor 5.4). Shock pins see about 600 MPa in bending: **use class 12.9 screws, not stainless**. |
| 3S drivetrain (DC motor model with drag, rolling and electrical resistance) | 4300 kV + 22T: 54 mph at 11.1 V, 15 A at speed, 58 A launch peak (a 120 A ESC has ×2.1 margin), 50 mph in 3.0 s, about 90 s flat out before the motor can reaches 85 °C |
| CVD joint angles | Front outer joint 31° at full lock (steel CVDs are normally good to 40–45°); everything else ≤ 11° |

![Print plates](renders/07_print_plates.png)

## What CAD cannot prove

These need a real print and a real car:

1. **Strength and stiffness.** The numbers above come from beam and statics models, not commercial FEA and not a test. They rank designs well; absolute values can be off by tens of percent, and layer adhesion is not modelled. Crash-test the front corner first (C-hub ears and kingpin inserts) and the chassis dovetail joint.
2. **Fits that depend on your printer.** Bearing seats are OD + 0.15 mm, bolt holes 3.4 mm, insert pockets 4.0 mm. Print one knuckle and one gearbox lower first and try an MR105, a 6700, an M3 screw and an insert in them.
3. **Bought-in part dimensions.** No seller publishes a dimensioned drawing for 1/10 diffs or CVDs, so those are generic touring-car envelopes (listed in the BOM). The motor's front boss diameter, the servo's ear height, the shock body diameter and the Futaba R204SB-E's size are also unconfirmed. Measure yours against `sr/params.py` before printing the parts around them.
4. **Short steering links.** The tie rods are 24.1 mm ball-to-ball, which is short for standard turnbuckles. Compact rod ends on an M3 grub screw are the likely answer.
5. **Pivots that turn in inserts.** Hinge pins, kingpins and shock pins thread into heat-set inserts with no locknut. They need threadlocker and a check after the first runs. The bellcranks and drag link turn directly on M3 screw shanks; add brass bushings if they wear.
6. **Heat.** The motor model has no airflow credit and assumes a typical 3652 winding. Log motor and ESC temperatures on the first pulls. The printed motor web is 5 mm of nylon next to the motor face; the aluminium plate option is the fix if it softens.
7. **Speed and aero.** Top speed depends on the assumed drag area (CdA 0.008 m²), rolling resistance and driveline efficiency. The splitter and wing are not CFD-checked, and a TPU splitter may flutter: the same STL can be printed in PAHT-CF. Use belted tyres for any run over about 40 mph.
8. **Servo tower walls (2.55 mm).** Check the towers for cracking after the first hard crash.

## Files

| Path | What |
|---|---|
| `models/stl/PAHT-CF/M<module>_<PART>.stl` | The 26 structural designs, already in print orientation (import and do not rotate). PPA-CF and PA-CF print the same files. |
| `models/stl/TPU-95A/M4_*.stl` | Front and rear bumpers and the splitter |
| `models/motor_plate_option/` | `SR10_motor_plate_3mm.dxf` and `.step` for a CNC-cut 3 mm aluminium motor plate, a reference STL of it, and `M3_MOTOR_MOUNT_AL.stl`, the printed carrier to use with it |
| `models/3mf/plate01–03_PAHT-CF.3mf`, `plate04_TPU95A.3mf` | Every printed copy packed onto 256 × 256 plates, one material per plate |
| `models/SR10_assembly_static.glb` | The whole car at ride height: printed parts, bought-in parts and screws at their assembled positions |
| `models/SR10_assembly_lock_left_bump.glb` | The same at 30° left lock with 6 mm bump |
| `models/SR10_validation_report.md` · `models/validation.json` | Every measured number behind the checks, the datasheet fitment table with sources, and the simulation results with their assumptions |
| [`BOM.md`](BOM.md) | Screws with exact lengths and quantities, inserts, nuts, bearings, bought-in parts, and a per-part table of print orientation, wall count and infill |
| `renders/` | 01 hero · 02 rear three-quarter · 03 top · 04 side · 05 bare chassis · 06 steering at lock + bump · 07 print plates · 08 upper deck and motor mount |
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
| `sr/sim.py` | Beam finite-element torsion model, bump-load statics and section stresses, 3S drivetrain and thermal model |
| `sr/analysis.py`, `sr/report.py`, `sr/export.py`, `sr/render.py` | Tables, report and BOM, STL / 3MF / GLB export, Blender renders |

![Top view](renders/03_top.png)

## Regenerating

```bash
pip install manifold3d trimesh shapely numpy scipy lxml      # geometry, checks, simulation, export (lxml: 3MF)
pip install ezdxf build123d                                  # motor-plate DXF and STEP
pip install bpy                                              # Blender as a Python module (5.x), for the renders
python sr10.py                  # everything: checks, exports, report, BOM, renders
python sr10.py --no-render      # skip the renders
python sr10.py --quick          # skip the steering sweep and the support simulation
```

Change a number in `sr/params.py` and run again. The geometry, screw lengths, BOM, plates and
every check are regenerated, and the run exits non-zero if any check fails. The full run takes
a few minutes on a laptop CPU; the renders use Cycles on the CPU.
