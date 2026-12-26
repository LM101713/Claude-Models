# Print test: do this before publishing

Everything so far was checked in CAD, in a slicer and in a drop simulation. **Nothing has been printed.**

## 1. Fit test (about an hour, 26 g)

Print `1-fit-test-print-first.3mf` as it lies. With the printer idle, push it into the purge outlet, open end down.

| What happens | What it means | Do this |
|---|---|---|
| Slides in until the feet and springs are inside, holds, pulls out by hand | Fits | Print `2-sidestep.3mf` |
| Goes in but falls out | Outlet wider than 47 mm | Raise `reach` in `sidestep/easy.py` by 1 mm |
| Won't start | Outlet narrower than 42 mm | Lower `px` and `reach` by 1 mm |
| Stops before 10 mm | Something inside is shallower than expected | Lower `plug_in` to the depth it reached, but not below 7 mm |

If it doesn't fit, measure the clear width, height and depth of the outlet. Those three numbers settle it: change the values above and
run `python -m sidestep.easy build work models/easy`, then `python -m sidestep.pack models/easy makerworld`, or give them to Claude.

## 2. The real thing

| Test | Pass |
|---|---|
| Push the hood in until its edge meets the panel | Sits flush, no rocking |
| Pull the bin out and push it back ten times | The hood never moves |
| Look from behind | Both grilles, the service panel and the power switch are clear |
| Run a multicolour print with many changes and watch the first ten purges | Every one lands in the bin |
| Repeat with the stringiest filament you use | Nothing hangs in the hood |
| After a long, hot print, check the hood and bin | No softening or sagging, PLA above all |

Take the three photos during this step.

## What was assumed

| Value | Used | Where it comes from |
|---|---|---|
| Outlet, outer size | 48 x 118 mm | another maker's published listing |
| Clear opening | works from 42 to 46.5 mm wide | rim read off owner photos |
| Depth inside the outlet | 10 mm | owner photos show it is deeper than the rim; no published number |
| Desk to panel | bin works from 30 mm lower to 14 mm higher | read off photos |
| Grip of the springs | 8 N in a 42 mm opening, 3 N at 45 mm, about 1 N at 46.5 mm, against 0.4 N trying to tip the hood out | calculated, friction 0.3 |
| Purge path | 480 of 480 simulated lumps reached the bin | rigid lumps up to 28 mm. Soft, sticky or stringy purge is not simulated |
