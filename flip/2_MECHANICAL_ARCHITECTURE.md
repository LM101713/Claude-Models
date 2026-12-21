# FL-05 THE FLIP · Stage 2: mechanical architecture

All dimensions in mm. X is width (seam at 0), Y is depth, Z is up from the desk. Positions are for the
right half when closed. The left half is the same set of parts turned 180°. Every number lives in
[`fl/params.py`](fl/params.py) with its reason, and the parts, the animation and the checks all read it
from there.

![Three positions](docs/FL05_mechanism.png)

## Components

| | Part | Qty | Job |
|---|---|:-:|---|
| A | Base | 1 | Stands on the desk, carries all eight arms, central storage |
| B | Shell | 2 | Outer body of a half. Hides the arms, stands on the desk at both ends of the travel |
| C | Lid | 2 | Hinged on the outer edge, stops just past vertical |
| D | Tray, Grid | 1 | Six cells, right half |
| E | Tray, Lanes | 1 | Two long cells, left half. The trays swap sides |
| F | Arm | 8 | Two parallel pairs per half, one pair at the front and one at the back |

15 parts, 6 designs. Arms also come as Loose and Snug, so a wrong fit costs eight small reprints and nothing else.

## Pivots

| Pivot | X | Z | Set by |
|---|--:|--:|---|
| Base, outer | 65.0 | 7.7 | As far out and as low as the lug pocket (radius 5.4) allows with 1.4 of end wall and 2.3 of floor |
| Base, inner | 38.2 | 15.1 | Shell inner pin minus 33 of travel |
| Shell, inner | 5.2 | 48.1 | Pin seat (3.75) plus 1.25 of wall at the seam |
| Shell, outer | 32.0 | 40.7 | Base outer pin plus the arm |

- **Arm length 46.67 = 33 ÷ cos 45°.** Each half travels 66, which uncovers 132 of the base.
- **45° at both ends.** Steeper arms would lift more easily but travel less and hold less firmly. Flatter
  arms would need a pull greater than the half's own weight.
- **Inner pivots sit 7.4 higher than the outer ones.** With the arms level for assembly, the two entry
  slots must not merge: 2.55 half slot + 3.75 seat radius + 1.1 rib. The stagger also raises the pair's
  separation at the open end and lowers it at the closed end, where the desk carries the half anyway.

## Movement and its limits

Each half has one freedom: it follows an arc of radius 46.67 and stays level, because the four arms are
equal and parallel. The two halves are independent.

| Step | Arm angle | What happens |
|---|--:|---|
| Closed | 135° | Shell walls stand on the desk. The arms carry nothing |
| Lift-off | 135 → 126° | The half leaves the desk, still guided by the base end wall |
| Rise | 126 → 90° | Moves 33 out and 13.7 up. You pull against its weight |
| Top | 90° | Balance point |
| Descent | 90 → 50° | Its own weight carries it down and out |
| Open | 45° | Shell walls stand on the desk beside the base. Pressing in a tray loads the desk, not the arms |

Closing is the same in reverse, with the same effort.

| Direction | Stopped by |
|---|---|
| Past closed | The desk, and the other half at the seam |
| Past open | The desk. If the box is picked up by its base, the tray meets the base rim at 42.5° |
| Front to back | 0.3 beside each arm. A V-key (1.2 high) lines the halves up at the seam |
| Lid | The shell rim, at 103° |

**Retention is gravity.** Both ends sit 13.7 below the top of the arc, so a half has to be lifted over a
hump to leave either one. There is no latch, spring or detent to wear out.

## Keeping the arms in without screws

![Joint details](docs/FL05_joint.png)

One idea is used for all the joints: **a pin with two flats passes a narrow slot at one angle and is trapped
at every other angle.**

- **Shell end.** The pin is Ø7 and 4.6 across the flats; the slot is 5.1 high. It goes in only when the arm
  is level. Arms work between 45° and 135°.
- **Base end.** A lug on the pin goes in through a notch only when the arm is level. Swinging the arm up turns
  the lug behind a 2.4 wall.
- **Lid hinge.** The same trick at 50°, half way between shut and open.
- **Trays go in last** and stop a shell returning to its entry angle, so nothing comes apart in use.

The flats have a second job: they make every pin print lying down with no support, with its layers running
along the arm.

## Dimensions

![Drawing](docs/FL05_drawing.png)

| Feature | Value | Why |
|---|--:|---|
| Closed envelope | 150 × 110 × 65 | Brief |
| Open width | 282 | 150 + 2 × 66 |
| Pin / bore | Ø7.0 / Ø7.5 | 0.25 per side, see below |
| Flat in slot | 4.6 / 5.1 | 0.25 per side |
| Gap beside each arm | 0.3 | Loose on purpose: it must never bind, and it does not cause tilt |
| Arm section | 4.0 × 4.6 | 4.6 is 23 layers. Stress is about 3 MPa with 300 g in a tray |
| Lug overlap | 1.4 | Over the 0.25 play, leaves at least 1.1 engaged |
| Skin behind the lug pocket | 1.2 | Three lines, so screws cannot get into the joint |
| Shell wall at the pins / below | 3.4 / 2.2 | 2.2 pin seat + 1.2 face |
| Base to shell end wall | 1.0 | At 0.5 a sagging half touched the base (found in simulation) |
| Seam wall bottom edge | Z 39.2 | Lower, and the shell cannot get past the base rim in assembly (found in simulation) |
| Lid gap | 0.4 | 0.23 at the closest point, by the hinge |

## Clearance, and what it costs

A half's weight pulls the inner arms and pushes the outer ones, so joint play turns into tilt:
`tilt = 4 × radial play ÷ distance between the arms`.

![Effort and tilt](docs/FL05_charts.png)

That is why the pins are as far apart as the box allows and why the radial play is 0.25, not the usual
starting value of 0.3 for rotating fits. At 0.25 a half can tilt up to 3.5° in the air. It is level again
once it lands. **0.25 is a starting point, not a proven fit.** The coupon and the two other arm sizes
(0.15 and 0.35) exist to find the right one for your printer.

## Forces

Calculated from the slicer's weights, not measured. Details are in the
[validation report](models/FL05_validation_report.md).

- Sideways pull to open a half: about its own weight plus a third for joint friction. Empty 1.5 N, with
  100 g in the tray 2.8 N.
- Joint friction can hold a half within about 5° of the top. Anywhere else it moves to one end by itself.
- **One-handed, the box tends to slide.** Pulling one half straight sideways needs a desk friction
  of about 0.45, and plastic on a desk usually gives 0.2–0.4. Pull both halves at once, or steady one while you
  lift the other up and out.
