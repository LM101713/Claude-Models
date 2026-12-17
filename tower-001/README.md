# ODD LAYER · TOWER 001 · M1 spool module

![TOWER 001 M1](renders/01_hero.png)

TOWER 001 is a vertical filament storage tower built from identical modules. Each module
holds one 1 kg spool **lying flat**. A module drops onto the one below and slides back 7 mm,
where four dovetail keys hook it down and two flexure detents click it in place. The front
is open and the spool rim sticks out between two low lips, so you pinch it and pull. There
are no doors, no electronics and no hardware, and the module is one printed part with no
supports.

This folder is **stage 1**: the analysis, the architecture, and the first fully modelled and
CAD-validated **spool module**. The base and the top cap are planned below but not modelled.

> **Status: designed and checked in CAD only. Nothing has been printed.** Every fit number
> comes from boolean geometry on the exported mesh. Every force is a hand calculation. Every
> clearance is **UNVERIFIED** until the fit coupon is printed. Grams and hours are PrusaSlicer
> estimates, not Bambu Studio numbers.

> **Reference image: not received.** The brief said a reference image was attached, but no
> image reached this session. The visual direction here comes only from the written brief:
> industrial, graphite, structural, symmetrical, open front. If the image shows something
> different, the spool-lies-flat architecture (section 2) is the decision to revisit first,
> because everything else follows from it.

![Three modules](renders/03_stack.png)

---

## Report

| | |
|---|---|
| **What it is** | One stackable spool module of the TOWER 001 system: a 243 × 201 mm open-front tray with ▲-window shear-web walls, dovetail stacking keys and click detents |
| **Size** | 243.0 × 201.3 × 92.0 mm, plus 3.5 mm keys (prints 95.5 tall) · **92.0 mm per spool** · solid volume 232.8 cm³ |
| **Material and time** | ≈ **166 g PLA, ≈ 4 h 38 min** (PrusaSlicer 2.7.2, Bambu-like 0.20 mm profile, 2 walls, 15 % grid; Bambu Studio will differ) |
| **Spools** | Ø194–210 × up to 78 mm wide, any hub, plastic or cardboard |
| **Printers** | Fits 256 mm beds (A1, P1S, X1C, P2S) and the H2C on either nozzle or both. **Not** the A1 mini |
| **Supports** | none · floor on the bed, keys up, exactly as exported |
| **Hardware** | none |

### Files

| File | What |
|---|---|
| [`tower001.py`](tower001.py) | Parametric generator (build123d). Every dimension is a named parameter in `Params`. It builds, exports and validates |
| `models/3mf/T001_M1_spool_module.3mf` | The module, placed on a plate |
| `models/3mf/T001_T_fit_coupon_set.3mf` | Fit coupons: 3 × key block A + keyway blocks B at −0.1 / 0 / +0.1 mm (≈ 16 g, ≈ 34 min) |
| `models/stl/*.stl` | The same parts as STL |
| `models/step/*.step` | Editable STEP for Fusion 360, plus `T001_check_two_module_stack.step` (two modules, locked) |
| [`models/T001_validation_report.md`](models/T001_validation_report.md) | All 19 checks, the spool matrix, slide profile, bridges, mechanics |
| `renders/01–08` | Renders from the real CAD, plus a dimensioned three-view drawing |
| `render/` | Scene builder (`scenes.py`), three.js studio + Playwright renderer, drawing script |

### Checked (measured on the exported geometry)

| Check | Result |
|---|---|
| Mesh | watertight, 1 body, consistent winding |
| Build volume | 243.0 × 201.3 × 95.5 mm: fits 256³ with 5 mm margin; fits the H2C (300 × 320 × 325 with both nozzles) |
| Two modules locked | 0.000 mm³ interference |
| Drop path | the upper module lowers straight down at the 7.3 mm drop offset (window 6.9–7.7 mm) with no contact |
| Slide to lock | the only contact over the 7.3 mm slide is the detent nub riding over its post (max 1.56 mm³) |
| Hook | lifting a locked module: 0.48 mm play, then the dovetails bear. It cannot come off upward |
| Side play | 0.25 mm at the dovetail flanks (the detent nub touches first, at 0.15 mm; it is a spring) |
| Hard stop | 0.000 mm of travel past locked: the rear keys bottom on their stop walls |
| Click | 0.11 mm of free travel forward before the detent resists |
| Spools | 20 cases, Ø194 / 200 / 203 / 206.5 / 210 × 60 / 67 / 75 / 78: no interference with the module or the module above, both pulled to the lips and pushed to the back |
| Retention | every spool's rim bears on the lips before it can leave; the rim protrudes 17.7–20.9 mm |
| Removal | the worst case (Ø210 × 78) tilts 1.41° to clear the lips; its top edge rises 5.1 mm and still clears the module above by 2.9 mm |
| Overhangs | 0 mm² steeper than 45° from vertical, except 10.1 mm² of 0.5 mm-deep ledges inside the debossed letters (one extrusion line each) |
| Bridges | widest 7.9 mm (the keyway drop windows). The others are 6.8 mm (air gap over the detent arm) and 3.6 mm (detent slot roof) |
| Walls | 0.5th percentile 1.60 mm, 2nd percentile 2.00 mm, median 4.47 mm. The only samples under 1.2 mm (7 of 20 000) are at the V point of the boss, the keyway mouth chamfers and the letter strokes |
| Fit coupons | all three reproduce the joint: drop, slide, hard stop, click. Lift play 0.29 / 0.48 / 0.68 mm, side play 0.15 / 0.25 / 0.30 mm |
| Detent arm | 0.59 % peak strain (PLA yields near 2.5 %). It is relaxed when locked (no creep load) |

Two real defects were found by these checks and fixed before export:
- The detent arm's tip shared an edge with the wall in front of it, which made the mesh non-manifold.
- The key flank reached full width 0.6 mm lower than the keyway flank, giving a 0.016 mm³ interference at the top corner of every key.

### Assumed / unverified

- **Every clearance** in the table in [section 7](#7-tolerances-all-unverified). None has been printed.
- **Spool dimensions** come from a desk survey of manufacturer, retailer and community listings (section 3), read from search-result text. No spool was measured.
- **Mechanics** use assumed values: PLA E = 2400 MPa, friction μ = 0.3, interlayer shear 8 MPa, spool mass 1.25 kg.
- **Print weight and time** come from PrusaSlicer with limits set to approximate a Bambu 0.20 mm Standard profile.

### Test physically

Do these in order; the [test plan](#10-physical-test-plan) has the details.
1. The coupon set (16 g): drop, slide, click, stop, lift play, and whether the detent slit printed open.
2. One module: flatness, the 47° chord undersides, the window flanks, the first layer around the keyways.
3. Real spools: Bambu, a cardboard spool, the widest and the smallest you have. Insert, pull, and tilt the module forward.
4. Two modules: lock, flush fronts, rocking, side wobble.
5. A tower of 4–6 with spools: sway, the push to tip it, detent hold when pulling spools.

### Print settings (Bambu Studio)

| | |
|---|---|
| Filament | PLA or PETG (PLA for a normal room; PETG if the room gets warm). Hand calcs use PLA |
| Orientation | as exported: floor on the plate, keys up |
| Supports | **off** |
| Process | 0.20 mm Standard: 2 walls, 15 % sparse infill, default top and bottom shells. 3 walls is optional (≈ 189 g, ≈ 6 h) |
| Plate | textured PEI; brim off (if you use one, clean it out of the front keyway notches) |
| First layer | elephant-foot compensation about 0.1–0.15 mm. The keyway mouths and the 1.0 mm detent slit are at the bed |

---

## 1. The brief, restated

What it is: an infinitely stackable column of identical spool modules that stands on a
floor or a bench. Each holds one standard 1 kg spool.

The brief's rules:
- No doors, covers, cabinets, electronics or mechanisms.
- Spools must not fall out.
- Modules must lock together by geometry, not by gravity alone.
- A base and a top come later.
- It must print on Bambu machines without supports, with practical plate sizes and little
  filament.
- It must read as an engineered product, not a generic printed rack.

## 2. Architecture: why the spool lies flat

| | Spool lying flat (chosen) | Spool standing on edge |
|---|---|---|
| Height per spool | **92 mm** (78 mm widest spool + 6 floor + 8 clearance) | ≈ 220 mm (210 diameter + structure) |
| 10 spools | 0.92 m | ≈ 2.2 m |
| Hub geometry | irrelevant: the spool sits on its flange | needs an axle or rollers matched to the bore |
| Holding it in | low lips at the front, gravity does the rest | needs a cradle; it rolls |
| Getting it out | pinch the rim that sticks out, pull | lift it out of the cradle |
| Footprint | 243 × 201 mm | ≈ 90 × 230 mm |

Standing spools give a narrower tower but more than twice the height per spool, and they need
hub-specific parts. Flat spools need nothing but a floor, and a flat module is also a stiffer,
squatter building block.

**Open front with a protruding rim.** The front lips cover only |x| ≥ 70 mm. Between them,
the spool's rim sticks out 18–21 mm past the front face, like the spine of a book you pull off
a shelf. The lips have a 45° inner ramp, so a deliberate tug lifts the rim over them (1.4° of
tilt) while a bump does not.

**Structure.** The module has these parts:
- **Pillars.** Four corner pillars, 15 × 19 mm, with 2.5 mm chamfers on the outer edges.
- **Side walls.** Two 2 mm shear webs, flush with the side rails, each with one large ▲
  window. A rim stiffens each window edge on the inside.
- **Rear wall.** A rear web with two ▲ windows.
- **Window alignment.** Every window sits on the rail and every apex is at the same height,
  so the ▲s line up around the module and stack into a column graphic.
- **Window flanks.** These are ≥ 45° (50° at the sides, 59° at the back), so each window
  closes in a point and nothing bridges.
- **Top chord.** A chord with a 47° underside runs along every wall. Its top, 0.2 mm below
  the pillar tops, is the bearing surface for the module above: the pillars seat first and
  the chord catches any sag.
- **Floor.** A Ø100 support ring with six spokes. The centre is open, so any hub, any bore
  and any core shape fits.

An earlier version had open Λ trusses instead of webs. It used 153 g and 5 h 17 min, but it
read as a wire rack. The webs cost 13 g more, print 40 minutes faster, and close the sides
and back against racking.

![Empty module](renders/02_empty.png)

## 3. Dimensions from real spools

**Survey.** All figures come from search-result text; no page or spool was measured.
Source types: **M** = manufacturer, **R** = retailer, **C** = community.

| Spool | Diameter × width, mm | Source |
|---|---|---|
| Bambu (reusable) | 200 × 67, bore 55 | M / R |
| Polymaker | 200 × 65.6 | M |
| Spectrum | 200 × 67 | M |
| Anycubic | 195–196 × 67 | M |
| 3D-Fuel | 200 × 68 | M |
| Inland | 206.5 × 71.4, bore 50.8 | M |
| Creality | 210 (may be the box) | R |
| Ninjatek | 202 × 75 | C |
| Smallest 1 kg found | ≈ 194 (Sunlu Elite, Jayo cardboard) | R / C |

Most 1 kg spools are 60–75 mm wide (750 g spools are 47–54). Bores are 50–60 mm (Jayo
70–74), and cores are 80–105 mm.

**Design envelope.** It covers Ø194–210 × up to 78 wide, deliberately wider than anything
found.

| Dimension | Derivation | Value |
|---|---|---|
| Clear opening (front, between pillars) | 210 + 2 × `side_clear` 1.5 | 213.0 |
| Largest spool's centre on the lips | `front_t` 9 + √(105² − 70²) | y = 87.3 |
| Depth | 87.3 + 105 + `rear_play` 2 + `rear_t` 7 | 201.3 |
| Height (pitch) | `floor_d` 6 + `spool_w_max` 78 + `top_clear` 8 | 92.0 |
| Width | 2 × (106.5 + `pillar_x` 15) | 243.0 |
| Lip position | the smallest spool (R 97) must still bear on the lips: 97 > 70 + 5 | `lip_x` 70 |
| Top clearance | the widest spool must tilt out under the module above: rise 5.1 < 8 | `top_clear` 8 |

The spool matrix (20 cases) is in the validation report.

![Top view, both spool extremes](renders/07_envelope.png)

## 4. The vertical connection

Each pillar top carries a **dovetail key**: 4.4 mm wide at the root and 7.4 mm at the top,
3.5 tall, 6.5 long, with flanks 27° from vertical. Each pillar bottom has a matching
**keyway**: a dovetail run with an open drop window behind it.

**Assembly:**
1. Hold the next module about 7 mm **forward** of the one below (fronts offset by 7 mm).
2. Lower it straight down. The four keys fall into the four drop windows and it sits flat.
3. Push it **straight back**. The dovetails slide into their runs, each side's flexure nub
   clicks over a post on the module below, and the rear keys stop against their stop walls.
4. **Fronts flush = locked.**

**What holds it:**
- **Lifting:** the dovetails hook after 0.48 mm. Two lips per key, 3.55 mm each, give about
  370 N of shear capacity per key, calculated with τ = 8 MPa interlayer.
- **Sideways:** the dovetail flanks, with 0.25 mm play.
- **Backwards:** a hard stop.
- **Forwards:** the click (about 16 N per module, calculated, plus the weight above), then the
  key leaves the run. Inserting a spool pushes the module *into* its hard stop. Pulling a
  spool out pulls against the click and the friction of everything above it.

**Why this and not pins or a twist-lock.**
- The keys print upright as small dovetails with 27° flanks, so there are no overhangs over
  45°. Their keyways are at the bed, with 0.5 mm mouth chamfers against elephant foot.
- The click is a horizontal cantilever in the bottom of the side rail (2.2 × 3.6 × 15 mm).
  It bends within its layers, not across them, so it does not delaminate. It is relaxed
  when locked, so PLA creep does not wear it out.
- The detent is asymmetric: a 55° hold ramp and a 35° entry ramp. It clicks in with about
  7 N and needs about 16 N to pull out (calculated with μ = 0.3).

The front dovetail is open at the front face, so each seam shows a small trapezoid key: the
one mechanical detail that is left visible on purpose.

![Connection](renders/04_connect.png)
![Section across the dovetail](renders/05_section.png)

## 5. Base and top (planned, not modelled)

**B1 base.**
- Its top is the module-top interface (keys, chord bearing, detent posts), so the first
  module locks onto it exactly as onto another module.
- It must widen the footprint, mostly **forward**: the spools sit forward of the module
  centre and their rims stick out. A 243 mm-wide base already fills a 256 mm plate, so the
  extra footprint comes from keyed outrigger feet printed separately.
- It also lifts the bottom spool off the floor.
- Printed TPU feet are optional.

**T1 top cap.**
- Its bottom is the module-bottom interface (keyways, windows, detent arms), so it locks onto
  the top module.
- It covers the exposed keys and posts and gives a flat top with an optional small-parts tray.
- It carries the main Odd Layer badge (modules carry only a small wordmark).
- It has a **wall-anchor tab**. This is the one place where a user-supplied wall fixing
  (screw or adhesive strip) is justified: see tip-over below.

**Tip-over** (this is the reason the base and top are not optional for tall towers). For a
rigid free-standing tower of full modules on the module's own footprint:

| Push at the top | Force |
|---|---|
| Forward, to tip it | **≈ 12.5 N** |
| Sideways, to tip it | ≈ 18 N |

The force is the same for any height, because weight and height grow together. What grows
with height is how easily the top gets pushed or pulled: pulling the top spool with a jerk
is in that range.

Stage 2 targets:
- the base roughly doubles the forward lever;
- the top cap anchors any tower taller than about 4–6 modules to the wall.

## 6. Weak points and printing risks

| Risk | Why | Mitigation in this design / what to watch |
|---|---|---|
| Tower tip-over | 12.5 N forward at the top (section 5) | stage 2 base and wall anchor; do not stack tall without them |
| Keyway lips | 3.55 mm walls either side of each keyway, shear across layers when lifting | about 370 N per key calculated; check on the coupon by prying |
| Elephant foot at the keyways | the keyway mouths and the 1.0 mm detent slit are on the bed | 0.5 mm mouth chamfers, 1.0 mm slit; use EF compensation; coupon shows it |
| Detent slit fusing | if the first layer squishes the 1.0 mm slit shut, the arm cannot flex | check that the coupon arm moves freely |
| Bridge over the detent arm | 6.8 mm bridge, 0.8 mm air gap above the arm | if it sags onto the arm, raise `det_gap_top` |
| Warping | 243 mm footprint, thin floor members, 8530 mm² of bed contact | textured PEI, clean plate, PLA first; check flatness on module 1 |
| Front beam | spans 213 mm between pillars; carries the spool rim when loading | supported at mid-span by the front spoke to the ring |
| 47° chord undersides | at the limit; 3 mm wide ledges | small; check the surface on module 1 |
| Shear webs | 2.0 mm walls, stiff in plane, can crack under a sharp knock | rims around every window edge; do not drop modules on corners |
| Spools under Ø180 | not retained by the lips (designed for Ø194–210) | out of scope; 750 g spools were not checked |
| Heat | PLA softens around 55–60 °C (sunny window, hot garage) | use PETG there |
| Spool sideways play | no side curbs: a Ø210 spool can shift ≤ 6.5 mm sideways, smaller ones more | harmless: the walls stop it and the lips still hold |

## 7. Tolerances (all UNVERIFIED)

Every clearance lives in the `Params` block of `tower001.py` and is marked `(T)`.

| Parameter | Value | Sets |
|---|---|---|
| `key_clear` | 0.25 | dovetail flank clearance per side (**test with the coupon: 0.15 / 0.25 / 0.35**) |
| `key_clear_top` | 0.4 | key top to keyway ceiling |
| `key_clear_y` | 0.4 | free length behind the key in the run |
| `window_extra` | 0.8 | the drop window is this much longer than the key |
| `mouth_chamfer` | 0.5 | keyway mouth at the bed |
| `det_clear` | 0.3 | post to slot walls |
| `det_interf` | 0.7 | nub height (the arm deflects 0.4) |
| `det_gap_y` | 0.1 | free travel before the click; if print error closes it, the ramp preloads the module into its stop instead |
| `det_slit` | 1.0 | gap that frees the arm |
| `det_gap_top` | 0.8 | air above the arm (bridge sag) |
| `apex_relief` | 0.2 | chord tops below pillar tops |
| `side_clear` / `rear_play` / `top_clear` | 1.5 / 2.0 / 8.0 | spool envelope |

After the coupon test, set the winner and rebuild, for example
`python tower001.py --set key_clear=0.3`. Every check reruns.

## 8. The module: parameters and rebuilding

```bash
pip install -r requirements.txt
python tower001.py                         # build, export, run all checks (about 10 s)
python tower001.py --set spool_w_max=70    # e.g. a lower pitch for narrower spools
python render/scenes.py && (cd render && npm install && node render.mjs)
python render/drawing.py
```

Parameter groups in `Params`:

| Group | Parameters |
|---|---|
| Spool envelope | `spool_d_max/min`, `spool_w_max`, clearances |
| Retention | `lip_x`, `lip_h`, `lip_ramp_deg` |
| Floor | `floor_d`, beams, rail, ring, spokes |
| Walls | `pillar_*`, `cheek_*`, `win_*`, `rear_win_*`, `chord_min_slope` |
| Key | `key_*`, `window_extra`, `stop_wall` |
| Detent | `det_*` |
| Wordmark | `brand_*`, `text_*` |

`Params.check()` refuses impossible combinations, such as a rail too narrow for the detent
or keyway lips under 2 mm.

![Dimensions](renders/08_drawing.png)

## 9. Print orientation

The module prints exactly as it is used: **floor on the plate, keys up**.
- The webs, windows, pillars and keys all grow upward.
- Every downward-facing surface is ≥ 45° or a short bridge (≤ 7.9 mm).
- Layer lines run horizontally through the pillars, which is the right way for the stack's
  compression. The keyway lips are loaded mainly in interlayer shear when a module is lifted;
  the capacity estimate assumes 8 MPa for that.
- The detent arm lies in the plane of the layers, so it bends without peeling layers apart.

![On the plate](renders/06_plate.png)

## 10. Physical test plan

1. **Coupon set** (≈ 16 g, ≈ 34 min). On each pair:
   - Put B on A about 7 mm forward and drop it in.
   - Slide it back until it clicks and stops.
   - Lift and wiggle it.
   - Pick the clearance that drops freely, slides without force and has the least wiggle.
   - Check that the arm moves and the slit printed open.
   - Pry the joint apart and note what breaks.
2. **Module 1.**
   - Check it sits flat on a table (no rocking).
   - Measure 243 / 201.3 / 92 mm.
   - Look at the chord undersides and the window flanks.
   - Weigh it against the 166 g estimate.
3. **Spools.**
   - Load a Bambu spool, a cardboard spool, the widest and the smallest you have.
   - Pull each one out by the rim.
   - Tilt the loaded module forward about 10°: the spool must stay.
4. **Module 2.**
   - Stack it on module 1, check the fronts are flush, and press each corner (no rocking).
   - Pull module 2 forward: the click should resist, then let go.
5. **Tower of 4–6, loaded.**
   - Push at the top with a luggage scale and compare with about 12.5 N.
   - Pull spools from the top module and watch whether the tower moves.
   - Re-check after a week for creep.

Report the results and the corrected clearances; they become the defaults for the base and
top in stage 2.
