# SH-05 SKYHOOK: design notes

Every number here is from `sh/params.py` or measured by `skyhook.py`; the full measured set is
in [`models/SH05_validation_report.md`](models/SH05_validation_report.md). Predictions are
labelled as predictions.

![Side profile](renders/05_side_profile.png)

## Brief, and where each point is answered

| Asked for | How SKYHOOK does it | Checked |
|---|---|---|
| Modern rocket that stands upright | Ø50 body, 1.8-calibre tangent-ogive nose, engine bell, stage line, three raked landing-leg fins at 120° | Renders from 8 views |
| Pointed nose cone | Tangent ogive, 90 mm long, 1.8 mm spherical tip (sharp-looking, safe, prints cleanly) | Nose wall scan: nothing under 1.2 mm |
| Fins near the bottom | Three 7 mm fins with 3.2 mm edge rounds and R5 root blends; they stand on the pad | Overhangs: only the R5 arch tops, ≤ 6.8 mm span |
| Sturdy base | Ø150 × 14 mm pad printed dense; it screws onto the core | Headband always rests inside the pad edge; tip forces listed below |
| Curved hook for the headphones | A J-arm swept along a curved centre line, carried by the spine fin | Arm: no overhang; strength margin ≥ 20× at 20 N |
| Wide, smooth, gentle on the headband | 32 mm saddle, R60 crown, 7 mm edge rounds, lip 15–19 mm above the band | S / M / L envelopes rest on it with ≥ 12 mm clearance everywhere else |
| Strong enough | Solid PLA arm with the rib underneath; joints in shear and tension checked | Hand calcs, margin ≥ 20× (prediction) |
| Clean, not overly complicated | Three parts, one thread size, no hardware, one engraved word | |
| All parts connected, printable | One B-rep solid per part, threaded joints; every part prints upright without supports | 45 checks, including re-reading every exported file |

## The spine (why the hook is a fin)

The first version had a separate arm coming straight out of the body, with a 45° keel rising
only 4° along its length. Sliced upright, its underside was a long, nearly horizontal
cantilever: it would have needed supports, and the supports would have scarred the surface
that faces the user.

The fix was to stop treating the arm as an add-on. Fin 0, the one directly under the hook,
became the **spine**:

1. Its foot stands on the pad like the other two fins.
2. Its leading edge sweeps in to a waist 3.5 mm off the body (about 137 mm above the desk), so
   from the side it reads as a fin, not as a bracket.
3. It turns through an R40 blend into a straight run at **47° from horizontal**. That is 43°
   from vertical, inside the 45° no-support rule, and tangent to a circle around the arm's bend.
4. A cubic taper then sinks the rib into the arm's own 45° keel before the lip, so there is no
   knob where the rib ends.

The rib is 7 mm thick, the same as the other fins, with the same 3.2 mm edge rounds and an R5
blend into the body and the arm. Every layer of the arm now has material directly below it.
Sliced at 0.2 mm, the overhang scan finds nothing on the arm. The only flagged faces on the core
are the 0.6 mm groove and letter roofs, the thread fade, and the R5 arch tops where each fin's
underside meets the body (≤ 6.8 mm span: no worse than the top of a Ø10 horizontal hole).

The structural result is a triangle (body, arm, rib) instead of a cantilever: the arm's load
goes down the rib into the body and the fin foot.

![Section through the axis and the hook](docs/SH05_section.png)

## The hook

- **Section across the arm:** crowned saddle on top (R60 crown, 1.4 mm rise), short flanks,
  7 mm saddle-corner radius and a 45° keel underneath. The keel means the arm prints
  support-free whichever way its centre line turns.
- **Centre line:** rises 4° outward from the body. A headband therefore slides toward the body
  and rests at 26–76 mm from the axis (S–L), never out at the lip. At 70 mm the centre line turns
  up through R15 into a 7.5 mm lip with a 6 mm top round.
- **Height:** the saddle crown is 240 mm above the desk, and the 108 mm of rocket above it reads
  as a rocket rather than as a post. Even the L-size generic headphones (225 mm tall) keep
  their cups 20 mm above the desk and 12 mm clear of the pad.
- **Root:** one R5 blend where the arm and the spine meet the body (16 edges, a single fillet).

## Threads

| | |
|---|---|
| Form | 45° flanks, 4 mm pitch, 0.6 mm crest flat, 1.4 mm deep (prints cleanly upright with no overhang beyond 45°) |
| Male | Ø30.0 major, Ø27.2 root, 10.5 mm threaded with faded ends |
| Clearance | 0.35 mm radial, 0.30 mm axial per flank (**UNVERIFIED**) |
| Engagement | pad → core 10.5 mm (2.6 turns) · nose → core 9.8 mm (2.4 turns) |
| Seating | Flat shoulders seat first: the bell sits on the pad, the nose ring sits on a 1.2 mm land (3 lines). The spigots stop 2.0 mm short of the socket floors |
| Checked | Rotation scan at the seated height (52.5° free window, theory 54°); unscrewed along the helix in 0.5 mm steps over 12.5 mm with zero overlap; 0.17 mm minimum thread gap |

The coupon (`SH05_thread_test_first.3mf`) is the same thread on a short plug with three rings
at 0.25 / 0.35 / 0.45 mm radial clearance (1, 2 and 3 notches). The stand uses the middle
(2-notch) value. If the 2-notch ring binds and the 3-notch ring runs freely, raise
`THREAD_CLEAR_R` to 0.45 in `sh/params.py` and regenerate.

## Stability (estimates from printed mass)

Hanging weight cannot tip it: the headband rests at most 50.5 mm from the axis, and the pad's
edge is 74.4 mm out. What *can* tip it is a sideways push high up, as on any narrow stand:

| Load | Push at saddle height, worst direction |
|---|---|
| Empty | 1.26 N (≈ 130 g force) |
| With M headphones | 1.62 N |
| With L headphones | 1.70 N |

That is about the same as a typical stand of this footprint, but it is still a light push. In
use: **lift the headphones up, then away**, rather than dragging them sideways off the hook.
Printing the pad at 100 % infill (≈ 310 g instead of 178 g) raises every figure by about a
third.

## Strength (hand calculations: predictions)

Design load 20 N (≈ 2 kg: someone leaning on the hook) at the outer end of the saddle. Large
headphones put about 4.4 N there.

| Where | Stress (walls only) | Assumed PLA limit | Margin |
|---|--:|--:|--:|
| Arm + rib, 8 mm from the body | 0.20 MPa | 30 MPa (in-plane) | 148× |
| Arm, near the bend | 0.13 MPa | 30 MPa | 238× |
| Body tube below the rib (layers pulled apart) | 0.50 MPa | 10 MPa (between layers) | 20× |
| Pad spigot root in tension | 0.49 MPa | 10 MPa | 21× |
| Pad thread ridges in shear | 0.14 MPa | 10 MPa | 72× |

The weakest direction is the body's layer lines under the bending moment from the arm: still
20× over the design load, and 90× over large headphones. The thread is not a weak point in
this load case.

## Choices made (not specified in the brief)

| Choice | Why |
|---|---|
| Three parts, threaded | One-piece would be 348 mm tall (too tall for most printers) and could not be multi-colour without an AMS. Threads mean no glue and no hardware |
| Printer: H2C (300 × 320 × 325) as the reference | From the Odd Layer brand notes; the core (246 mm) also fits 256 mm printers |
| PLA or PETG, no supports, no purchased hardware | From the Odd Layer brand notes |
| Classic colours: warm white, orange FF6A13, graphite | Space-programme look; the orange is the Odd Layer accent |
| Engraved "SKYHOOK", 0.6 mm deep, on the front | Product name, readable when the hook points right. Set `TEXT_SIDES = ()` in `sh/params.py` for a blank body |
| Saddle height 240 mm | Clears L-size headphones by 20 mm at the cups, while leaving 108 mm of rocket above the hook |
| Generic S / M / L headphones | No real headphones were specified. Real ones should be checked: see `PHYSICAL_TESTING.md` |
