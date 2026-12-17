# ODD LAYER · TOWER 001 · M1 spool module

![TOWER 001 M1](renders/01_hero.png)

TOWER 001 is a vertical filament storage tower built from identical modules. Each module
holds one 1 kg spool **lying flat**. A module drops onto the one below and slides back 7 mm,
where four dovetail keys hook it down and two flexure forks click it in place. The front
is open and the spool rim sticks out between two low lips, so you pinch it and pull. There
are no doors, no electronics and no hardware, and the module is one printed part with no
supports.

This folder is **stage 1**: the analysis, the architecture, and the first fully modelled and
CAD-validated **spool module**. The base and the top cap are planned below but not modelled.

> **Status: revision 2, designed and checked in CAD only. Nothing has been printed.** Every fit number
> comes from boolean geometry on the exported mesh. Every force is a hand calculation. Every
> clearance is **UNVERIFIED** until the fit coupon is printed. Grams and hours are PrusaSlicer
> estimates, not Bambu Studio numbers.

> **Reference image: not received.** The brief said a reference image was attached, but no
> image reached this session. The visual direction here comes only from the written brief:
> industrial, graphite, structural, symmetrical, open front. If the image shows something
> different, the spool-lies-flat architecture (section 2) is the decision to revisit first,
> because everything else follows from it.

![Four modules](renders/03_stack.png)

---

## Revision 2: less plastic, same tower

![v1 and v2](renders/09_v1_vs_v2.png)

The brief for this revision: use much less plastic and less structural complexity; keep the
module, the connection, the open front and the look.

### Where the plastic was

Each region of v1 was cut out of the module and sliced on its own. Each region then gets its
own perimeters and shells, so the regions add up to more than the whole module.

| Region | v1 | v2 | Change |
|---|---|---|---|
| Side walls | 50.0 g · 1 h 36 | **22.5 g** · 1 h 18 | −55 % |
| Rear wall | 34.7 g · 1 h 10 | **8.2 g** · 0 h 47 | −76 % |
| Pillars and keys | 41.9 g · 1 h 37 | 41.9 g · 1 h 39 | unchanged |
| Floor (beams, rails, ring, spokes, pads) | 37.9 g · 1 h 05 | 40.3 g · 1 h 09 | +6 % (pads under the rib feet) |
| Lips and curb | 3.0 g · 0 h 05 | 1.7 g · 0 h 04 | |
| **Whole module** | **163.7 g · 4 h 32** | **109.9 g · 4 h 08** | **−33 % · −9 %** |

All figures come from PrusaSlicer 2.7 with a Bambu-like 0.20 mm profile: 2 walls, 15 % grid,
and a 15 mm² sparse-infill threshold, which I assumed matches Bambu Studio's default. See
[Assumed](#assumed--unverified).

**The walls were 54 % of the filament.** v1's walls were 2 mm shear webs, which print 100 %
solid. On top of the webs there were:
- top chords with 47° undersides;
- rims around every window;
- a rear wall with two windows.

**Print time fell much less than the plastic.** Two thirds of the time goes to the four
pillars and the floor:
- **Pillars:** their size is set by the dovetail keyways, so they were kept.
- **Floor:** it carries the spool, and it is the top frame of the module below, so it was kept.

### What changed

| v1 | v2 | Why |
|---|---|---|
| 2 mm shear-web cheeks with a ▲ window, window rims and a 47° top chord on every wall | **One A-frame per wall**: two 5.5 × 11 mm ribs at 50°, meeting in an apex node. The ▲ window is the same 124 × 74 mm triangle as before | the ▲ stays, and the web, rims and chords go |
| Rear web with two ▲ windows | **One rear A-frame**, the same ▲ as the sides (ribs 5.5 × 7) | simpler; the same motif on three faces |
| Window rims and chords tied the pillar tops to the walls | Shoulders open between pillar and rib; a 45° **knee gusset** ties each side rib's foot into its pillar base | a chord across the shoulder would be an 80 mm bridge; the knee anchors the rib in the stiff pillar instead of the thin rail |
| Ribs and pillars in different planes | Side ribs 11 mm deep, inner faces **flush with the pillars** | flat, clean side planes; 2.5× stiffer ribs out of plane |
| One flexure arm per side pushing the post sideways | A **fork**: two arms squeeze the post from both sides | see the next section |
| Rear curb full width | Curb only under the rear window, ends buried in the rib feet | the ribs stop the spool elsewhere |

Kept:
- the floor, pillars, dovetail keys, lips, spool envelope and pitch;
- the wordmark;
- the drop-and-slide assembly.

The joint geometry the user touches is unchanged, so the fit coupon still tests the same
dovetail.

### A v1 weakness this revision found and fixed

The new stiffness model ([`tools/stiffness.py`](tools/stiffness.py)) showed that v1's click
post was **softer sideways (5.4 N/mm) than the click arm pushing on it (6.8 N/mm)**:
- **v1:** the single arm bent the whole wall instead of only flexing itself. The hold was
  therefore about 45 % of the calculated 16 N, roughly 7 N.
- **v2:** each side has a fork. Its two arms press the post from opposite sides, so the post
  sees no net sideways force. All the deflection goes into the arms, however soft the frame
  under the post is. With two arms per side, the calculated hold is **33 N per module**
  (entry 14 N).

### What it cost: stiffness

The stiffness model is a voxel finite-element model of the exported STL. It is linear
elastic, with a solid 1 mm skin and a weak core standing in for 15 % infill. It is a
**comparative estimate**, not a measurement; the full method is at the top of the script.
Results are in [`models/T001_stiffness_v1_vs_v2.json`](models/T001_stiffness_v1_vs_v2.json).

| Load case | v1 | v2 | What it means |
|---|---|---|---|
| Racking, one module, sideways | 156 N/mm | 84 N/mm | pillar tops free: the lower bound |
| Racking, one module, front-back | 1438 N/mm | **127 N/mm** | the shear webs braced this; A-frames do not reach the pillar tops |
| Racking in a stack, sideways | 997 N/mm | 307 N/mm | pillar tops held by a rigid floor above: the upper bound |
| Racking in a stack, front-back | 1859 N/mm | 441 N/mm | the same |
| One pillar top pulled forward, one module | 481 N/mm | **31 N/mm** | a single free pillar is a cantilever now |
| Click post (apex node) pushed sideways | 5.4 N/mm | 3.5 N/mm | the fork makes this irrelevant to the click |
| Floor sag under a 1.25 kg spool, mean / worst | 0.57 / 0.90 mm | 0.60 / 0.94 mm | unchanged |

**What this means in use.** Take a six-module tower pushed 10 N at the top:
- **Frame flex:** v2 sways about 0.14–0.47 mm, between the two bounds. v1 swayed 0.03–0.04 mm.
- **Joint play:** both versions also have 0.15 mm of sideways play per joint before a spring
  resists, about 0.9 mm over six joints.

So v2 is visibly no wobblier than v1: joint play dominates both. It is measurably softer, and
I have not printed it to feel it.

**Where it is soft:**
- **The top module of a tower and a module on its own.** Its pillar tops and apex nodes are
  held only by the frame. A firm squeeze on both apexes (10 N) moves each about 3 mm (calculated).
- **Inside a tower** the floor above holds the pillar tops and each fork captures its post.
  The stage 2 top cap must therefore carry the forks too (it does, by design: its bottom is a
  module bottom).

**Variants tried on the way:**

| Variant | Filament · time | Post sideways | Verdict |
|---|---|---|---|
| v1, shear webs | 163.7 g · 4 h 32 | 5.4 N/mm | too much plastic |
| v2a, 6 mm-deep ribs on the rail | 98.9 g · 3 h 48 | 0.6 N/mm | rejected: a 5 N push moves the apex about 8 mm, and squeezing it to carry the module could crack a rib |
| v2b, 11 mm ribs flush with the pillars | 107.2 g · 4 h 03 | 1.4 N/mm | still soft: the thin rail twists under the rib feet |
| **v2, plus knee gussets** | **109.9 g · 4 h 08** | **3.5 N/mm** | chosen |

Considered and not used:
- **A Warren (W) truss from the pillar tops.** It would restore front-back racking, but it
  adds four diagonals per side and narrows the ▲ to 65°. The brief asked for less diagonal
  bracing, and in a stack the module above already ties the pillar tops.
- **A top chord.** It would be an 80 mm bridge.

---

## Report

| | |
|---|---|
| **What it is** | One stackable spool module of the TOWER 001 system: a 243 × 201 mm open-front tray with ▲ A-frame sides and back, dovetail stacking keys and fork clicks |
| **Size** | 243.0 × 201.3 × 92.0 mm, plus 3.5 mm keys (prints 95.5 tall) · **92.0 mm per spool** · solid volume 201.5 cm³ (v1 232.8) |
| **Material and time** | ≈ **110 g PLA, ≈ 4 h 08 min** (PrusaSlicer 2.7.2, Bambu-like 0.20 mm profile, 2 walls, 15 % grid; Bambu Studio will differ). v1 was 164 g, 4 h 32 |
| **Spools** | Ø194–210 × up to 78 mm wide, any hub, plastic or cardboard |
| **Printers** | Fits 256 mm beds (A1, P1S, X1C, P2S) and the H2C on either nozzle or both. **Not** the A1 mini |
| **Supports** | none · floor on the bed, keys up, exactly as exported |
| **Hardware** | none |

### Files

| File | What |
|---|---|
| [`tower001.py`](tower001.py) | Parametric generator (build123d). Every dimension is a named parameter in `Params`. It builds, exports and validates |
| `models/3mf/T001_M1_spool_module.3mf` | The module, placed on a plate |
| `models/3mf/T001_T_fit_coupon_set.3mf` | Fit coupons: 3 × key block A (key + post) + keyway blocks B (keyway + fork) at −0.1 / 0 / +0.1 mm (≈ 17 g, ≈ 34 min) |
| `models/stl/*.stl` | The same parts as STL |
| `models/step/*.step` | Editable STEP for Fusion 360, plus `T001_check_two_module_stack.step` (two modules, locked) |
| [`models/T001_validation_report.md`](models/T001_validation_report.md) | All 23 checks, the spool matrix, slide profile, bridges, mechanics |
| [`tools/stiffness.py`](tools/stiffness.py) · `models/T001_stiffness_v1_vs_v2.json` | Comparative voxel FE model and its v1 / v2 results |
| `renders/01–09` | Renders from the real CAD, a dimensioned three-view drawing, and the v1 / v2 comparison |
| `render/` | Scene builder (`scenes.py`), three.js studio + Playwright renderer, drawing script |

### Checked (measured on the exported geometry)

| Check | Result |
|---|---|
| Mesh | watertight, 1 body, consistent winding |
| Build volume | 243.0 × 201.3 × 95.5 mm: fits 256³ with 5 mm margin; fits the H2C (300 × 320 × 325 with both nozzles) |
| Two modules locked | 0.000 mm³ interference |
| Drop path | the upper module lowers straight down at the 7.3 mm drop offset (window 6.9–7.7 mm) with no contact |
| Slide to lock | the only contact over the 7.3 mm slide is the fork nubs riding over their posts (max 3.1 mm³: two nubs per side) |
| Hook | lifting a locked module: 0.48 mm play, then the dovetails bear. It cannot come off upward |
| Side play | 0.15 mm, then a fork arm springs against the post; 0.25 mm hard at the dovetail flanks |
| Hard stop | 0.000 mm of travel past locked: the rear keys bottom on their stop walls |
| Click | 0.10 mm of free travel forward before the fork resists |
| Spools | 20 cases, Ø194 / 200 / 203 / 206.5 / 210 × 60 / 67 / 75 / 78: no interference with the module or the module above, both pulled to the lips and pushed to the back |
| Retention | every spool's rim bears on the lips before it can leave; the rim protrudes 17.7–20.9 mm |
| Sideways containment | spools slide 1.5 mm (Ø210) to 9.9 mm (Ø194) sideways before an A-frame rib or lip stops them, and still cover the support ring by ≥ 20 mm |
| Four-module tower | built step by step: each module lowered at the drop offset onto the ones below (each holding a spool), slid, clicked, then loaded. Zero interference at every step except the fork nubs while sliding; every module seats on the one below. The finished 371.5 mm tower with four spools (Ø210 × 78, Ø194 × 60, Ø200 × 67, Ø206.5 × 75): 0.000 mm³ between any two bodies |
| Removal | the worst case (Ø210 × 78) tilts 1.41° to clear the lips; its top edge rises 5.1 mm and still clears the module above by 2.9 mm |
| Overhangs | 0 mm² steeper than 45° from vertical, except 10.1 mm² of 0.5 mm-deep ledges inside the debossed letters (one extrusion line each) |
| Bridges | widest 10.0 mm: the roof over each fork (10 × 20 mm, 0.8 mm air gap below it). Then 7.9 mm (keyway drop windows) |
| Walls | 0.5th percentile 1.20 mm (the fork's inner wall, `det_wall`), 2nd percentile 2.20 mm, median 7.0 mm. 18 of 20 000 samples are under 1.2 mm, at edges and letter strokes |
| Fit coupons | all three reproduce the joint: drop, slide, hard stop, fork click. Lift play 0.29 / 0.48 / 0.68 mm; side play 0.15 mm on all three (the fork springs first) |
| Fork arms | 0.59 % peak strain (PLA yields near 2.5 %). They are relaxed when locked (no creep load) |
| Spool pull (calculation) | yanking a spool out over the lips takes about 13–23 N; the top module resists with 37 N (33 N clicks + friction) |

Stage 1: two real defects were found by these checks and fixed before export:
- The detent arm's tip shared an edge with the wall in front of it, which made the mesh non-manifold.
- The key flank reached full width 0.6 mm lower than the keyway flank, giving a 0.016 mm³ interference at the top corner of every key.

### Assumed / unverified

- **Every clearance** in the table in [section 7](#7-tolerances-all-unverified). None has been printed.
- **Spool dimensions** come from a desk survey of manufacturer, retailer and community listings (section 3), read from search-result text. No spool was measured.
- **Mechanics** use assumed values: PLA E = 2400 MPa, friction μ = 0.3, interlayer shear 8 MPa, spool mass 1.25 kg.
- **Print weight and time** come from PrusaSlicer with limits set to approximate a Bambu 0.20 mm Standard profile.
- **The sparse-infill threshold matters.** I assumed Bambu Studio's default makes regions over
  15 mm² sparse. PrusaSlicer's own default (70 mm²) prints the rib cores solid, which gives
  126.9 g and 4 h 35 (v1 165.6 g, 4 h 38). Check the gram count in Bambu Studio.
- **Stiffness numbers** come from a comparative voxel FE model, not from a test. Absolute
  values are estimates; the v1 / v2 ratios are the useful part.

### Test physically

Do these in order; the [test plan](#10-physical-test-plan) has the details.
1. The coupon set (17 g): drop, slide, click, stop, lift play, and whether both fork slits printed open.
2. One module: flatness, the rib flanks and knees, the fork roof bridge, the first layer around the keyways. Press an apex node sideways: it should spring back.
3. Real spools: Bambu, a cardboard spool, the widest and the smallest you have. Insert, pull, and tilt the module forward.
4. Two modules: lock, flush fronts, rocking, side wobble.
5. A tower of 4–6 with spools: sway, the push to tip it, click hold when pulling spools.

### Print settings (Bambu Studio)

| | |
|---|---|
| Filament | PLA or PETG (PLA for a normal room; PETG if the room gets warm). Hand calcs use PLA |
| Orientation | as exported: floor on the plate, keys up |
| Supports | **off** |
| Process | 0.20 mm Standard: 2 walls, 15 % sparse infill, default top and bottom shells |
| Plate | textured PEI; brim off (if you use one, clean it out of the front keyway notches) |
| First layer | elephant-foot compensation about 0.1–0.15 mm. The keyway mouths and the 1.0 mm fork slits are at the bed |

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

**Structure (v2).** The module has these parts:
- **Pillars.** Four corner pillars, 15 × 19 mm, with 2.5 mm chamfers on the outer edges.
  They carry the keys and the stack.
- **Side A-frames.** Each side has two ribs, 5.5 mm wide and 11 mm deep, that stand on the
  side rail and meet in an apex node at the top:
  - The ribs' inner faces are flush with the pillars, and their outer edges are chamfered 0.8 mm.
  - The open triangle between them is the ▲ window: 124 mm at the floor, 74 mm tall,
    with 50° flanks.
  - A 45° knee gusset ties each rib foot into its pillar base.
- **Rear A-frame.** The same ▲ (ribs 5.5 × 7) on the rear beam, with the rear curb under
  its window.
- **Window flanks.** Ribs and flanks are 50°, so every downward face prints without support
  and each window closes in a point.
- **Apex nodes.** Each is 10 mm wide with a flat top 0.2 mm below the pillar tops. The pillars
  carry the module above; a node takes load only if the floor above sags. The side nodes
  carry the click posts.
- **Open shoulders.** There is no chord between a pillar top and the apex: it would be an
  80 mm bridge. In a tower, the floor of the module above ties the pillar tops instead.
- **Floor.** A Ø100 support ring with six spokes. The centre is open, so any hub, any bore
  and any core shape fits.

The ▲ windows line up around the module and stack into a column of triangles: the same
signature as v1, drawn with ribs instead of a perforated panel.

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
- **Forwards:** the fork clicks (about 33 N per module, calculated, plus the weight above), then the
  key leaves the run. Inserting a spool pushes the module *into* its hard stop. Pulling a
  spool out pulls against the click and the friction of everything above it.

**Why this and not pins or a twist-lock.**
- The keys print upright as small dovetails with 27° flanks, so there are no overhangs over
  45°. Their keyways are at the bed, with 0.5 mm mouth chamfers against elephant foot.
- The click is a fork in the bottom of each side rail: two horizontal cantilevers
  (2.2 × 3.6 × 15 mm) with the post of the module below running between them. Each arm
  carries a nub, so the post is squeezed from both sides and sees no net sideways force.
  - The arms bend within their layers, not across them, so they do not delaminate.
  - They are relaxed when locked, so PLA creep does not wear them out.
- Across the rail, inside to outside: 1.2 mm wall · 1.0 slit · 2.2 arm · 3.6 slot (3.0 post
  + 2 × 0.3) · 2.2 arm · 1.0 slit · 3.0 wall under the wordmark.
- The nubs are asymmetric: a 55° hold ramp and a 35° entry ramp. The module clicks in with
  about 14 N and needs about 33 N to pull out (calculated with μ = 0.3).

The front dovetail is open at the front face, so each seam shows a small trapezoid key: the
one mechanical detail that is left visible on purpose.

![Connection](renders/04_connect.png)
![Section across the dovetail](renders/05_section.png)

## 5. Base and top (planned, not modelled)

**B1 base.**
- Its top is the module-top interface (keys, apex nodes, click posts), so the first
  module locks onto it exactly as onto another module.
- It must widen the footprint, mostly **forward**: the spools sit forward of the module
  centre and their rims stick out. A 243 mm-wide base already fills a 256 mm plate, so the
  extra footprint comes from keyed outrigger feet printed separately.
- It also lifts the bottom spool off the floor.
- Printed TPU feet are optional.

**T1 top cap.**
- Its bottom is the module-bottom interface (keyways, windows, click forks), so it locks onto
  the top module. Its forks also capture the top module's posts and pillar tops: without
  them, the top module's apexes and pillars are free (see revision 2).
- It covers the exposed keys and posts and gives a flat top with an optional small-parts tray.
- It carries the main Odd Layer badge (modules carry only a small wordmark).
- It has a **wall-anchor tab**. This is the one place where a user-supplied wall fixing
  (screw or adhesive strip) is justified: see tip-over below.

**Tip-over** (this is the reason the base and top are not optional for tall towers). For a
rigid free-standing tower of full modules on the module's own footprint:

| Push at the top | Force |
|---|---|
| Forward, to tip it | **≈ 11.9 N** |
| Sideways, to tip it | ≈ 17.6 N |

The force is the same for any height, because weight and height grow together. What grows
with height is how easily the top gets pushed or pulled: pulling the top spool with a jerk
is in that range.

Stage 2 targets:
- the base roughly doubles the forward lever;
- the top cap anchors any tower taller than about 4–6 modules to the wall.

## 6. Weak points and printing risks

| Risk | Why | Mitigation in this design / what to watch |
|---|---|---|
| Tower tip-over | 11.9 N forward at the top (section 5) | stage 2 base and wall anchor; do not stack tall without them |
| Racking (v2) | front-back racking of one module fell from 1438 to 127 N/mm (FE estimate), 441 N/mm in a stack | joint play still dominates the sway; measure a loaded tower of 4–6 |
| Free apex and pillar tops on the top module | a free apex moves about 3 mm under a 10 N sideways squeeze; a free pillar top 0.3 mm under 10 N | captured by the module above or by the stage 2 top; carry modules by the pillars and floor, not by squeezing the A-frames |
| Keyway lips | 3.55 mm walls either side of each keyway, shear across layers when lifting | about 370 N per key calculated; check on the coupon by prying |
| Elephant foot at the keyways | the keyway mouths and the 1.0 mm fork slits are on the bed | 0.5 mm mouth chamfers, 1.0 mm slits; use EF compensation; coupon shows it |
| Fork slits fusing | if the first layer squishes a 1.0 mm slit shut, that arm cannot flex | check that both coupon arms move freely |
| Bridge over the fork | 10 mm bridge, 0.8 mm air gap above the arms | if it sags onto an arm, raise `det_gap_top` |
| Fork inner wall | 1.2 mm (the thinnest wall in the part), under the spool | not load-bearing; check it printed whole |
| Warping | 243 mm footprint, thin floor members, 9150 mm² of bed contact | textured PEI, clean plate, PLA first; check flatness on module 1 |
| Front beam | spans 213 mm between pillars; carries the spool rim when loading | supported at mid-span by the front spoke to the ring |
| Rib undersides | 50° from horizontal over 11 mm depth | within the 45° rule; check the surface on module 1 |
| Spools under Ø180 | not retained by the lips (designed for Ø194–210) | out of scope; 750 g spools were not checked |
| Heat | PLA softens around 55–60 °C (sunny window, hot garage) | use PETG there |
| Spool sideways play | a Ø210 spool can shift 1.5 mm sideways, a Ø194 up to 9.9 mm | harmless: the ribs or lips stop it on the ring (measured) |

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
| `apex_relief` | 0.2 | apex node tops below pillar tops |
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
| Walls | `pillar_*`, `rib_w`, `rib_d`, `rib_d_rear`, `rib_chamfer`, `win_slope`, `win_h`, `node_w`, `knee_h`, `apex_relief` |
| Key | `key_*`, `window_extra`, `stop_wall` |
| Click fork | `det_*` |
| Wordmark | `brand_*`, `text_*` |

`Params.check()` refuses impossible combinations, such as a post off its apex node, keyway lips
under 2 mm or window flanks flatter than 45°.

The stiffness comparison needs `scipy` and `pyamg` and takes about 5 minutes per module:

```bash
python tools/stiffness.py models/stl/T001_M1_spool_module.stl --json stiffness.json
```

![Dimensions](renders/08_drawing.png)

## 9. Print orientation

The module prints exactly as it is used: **floor on the plate, keys up**.
- The A-frames, windows, pillars and keys all grow upward.
- Every downward-facing surface is ≥ 45° or a short bridge (≤ 10 mm).
- Layer lines run horizontally through the pillars, which is the right way for the stack's
  compression. The keyway lips are loaded mainly in interlayer shear when a module is lifted;
  the capacity estimate assumes 8 MPa for that.
- The fork arms lie in the plane of the layers, so they bend without peeling layers apart.

![On the plate](renders/06_plate.png)

## 10. Physical test plan

1. **Coupon set** (≈ 17 g, ≈ 34 min). On each pair:
   - Put B on A about 7 mm forward and drop it in.
   - Slide it back until it clicks and stops.
   - Lift and wiggle it.
   - Pick the clearance that drops freely, slides without force and has the least wiggle.
   - Check that both fork arms move and both slits printed open.
   - Pry the joint apart and note what breaks.
2. **Module 1.**
   - Check it sits flat on a table (no rocking).
   - Measure 243 / 201.3 / 92 mm.
   - Look at the rib undersides, the knees and the fork roof.
   - Weigh it against the 110 g estimate.
   - Push an apex node sideways with about 10 N (a luggage scale): expect about 3 mm, springing back.
3. **Spools.**
   - Load a Bambu spool, a cardboard spool, the widest and the smallest you have.
   - Pull each one out by the rim.
   - Tilt the loaded module forward about 10°: the spool must stay.
4. **Module 2.**
   - Stack it on module 1, check the fronts are flush, and press each corner (no rocking).
   - Pull module 2 forward: the click should resist, then let go.
5. **Tower of 4–6, loaded.**
   - Push at the top with a luggage scale and compare with about 11.9 N.
   - Measure the sway at the top under a 10 N push (estimate: under 1.5 mm with joint play).
   - Pull spools from the top module and watch whether the tower moves.
   - Re-check after a week for creep.

Report the results and the corrected clearances; they become the defaults for the base and
top in stage 2.
