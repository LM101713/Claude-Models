# V8 stand, controls plinth location, wiring route

## Where the controls go - comparison (viewer stands at the FRONT, damper end)

| Location | Reach | Visibility | Clashes / notes |
|---|---|---|---|
| **Rear edge** (your original idea) | poor: reach over or around a 300 mm engine with headers; the power rocker is the thing you touch most | hidden, cleanest look | bellhousing above it; cable run shortest |
| **Right side edge, middle** | medium: you reach under the bank-A header pipes and collector (collector bottom is only 46 mm above the plate; the pipes drop to 13 mm above the collector) | visible from the side only | box sits in the shadow of the collector; fingers near the header tube ends |
| **Front-right corner** (recommended) | best: the front face of a low box, same face as the edition plate, nothing above it below z -86 | visible, but it reads as a "pit console" at the base, not on the engine | sits under the alternator and in front of the collector; 37 mm deep, 4 mm in front of the pan |

**Chosen: front-right corner plinth, controls on its front face**, in this order left to right as you
look at it: 12 V jack, power rocker, speed pot, start button (`PLINTH["controls"]`). The brass name plate
is not on the stand: it sits on the walnut base (D67).

Part 48 (`tools/skin/parts/stand.py`): 110 x 37 x 30 mm, 3 mm walls, 2.5 mm front face for the control
nuts, prints upside down. Changed 2026-12-28 (D129):

* **The back is open** (it faces the pan, nobody sees it). The START button with its red socket is about
  45 mm deep and the closed box had only 34.
* **Two screws from under the plate** hold it (M3 x 8 into two pillars). Before, it just stood there.
* **The names are on the top face**, 5 mm letters. On the front face they came out as little slits.

## Wiring route

1. The leads leave the plinth through its open back and lie **on top of the stand plate**, under the pan.
   (The old channel under the plate was a dead end and is gone.)
2. They go up through a **10 x 22 mm hole in the pan's floor panel** and plug into the board. Every white plug
   fits through, and so does a USB plug.
3. Two small slots beside that hole take a **cable tie**, so a pull on a lead never reaches a plug or a joint.
4. Lengths: power, knob, START and body ground **45 cm**, hall **30 cm**, motor **35 cm**. With that the panel can
   slide out with everything still plugged in.

## Getting to the board with the engine standing

The plate's top is **46 mm** under the pan (it was 30). Undo the 6 screws of the floor panel with an L-shaped key from
the side, let the panel down onto the plate, and slide it out at the back. `tools/check_outside_build.py` tests
exactly this at the end. For the USB cable alone: a **right-angle** USB plug, or slide the panel out a bit.

The engine never has to be lifted or turned over for the board. If you do have to turn it over: intake and valve covers
off first, then upside down on the two bare heads. **Never on its side:** the covers and pipes stick out further than
the stand.

## Stand plate and brackets

* Plate 300 x 240 x 12 (part 46), top edge 3 mm chamfer, printed flat, single-nozzle mode (300 + brim fits
  the 325 mm axis). Plate centre is shifted 9 mm forward so the damper (x 158) and the bellhousing (x -140)
  both stay inside it; the collector tails end 8 mm inside the rear edge.
* 190 x 90 cut-out: saves plastic and lets air to the vents. The floor panel does **not** fit through it.
* 4 brackets (part 47, 47B is the mirror): foot screwed from under the plate (2 x M3 into inserts in the foot), tab
  screwed to the pan's sump wall (2 x M3 into inserts in bosses inside the sump).
* The rubber feet are 20 x 4 mm, so the screw heads under the plate never touch the table.
* The 50 have a different plate (46B) and a board drawer: `v2/`.
