# How a Rocket Is Built — an animated cutaway explainer

[![Still from the film](stills/03_descent.jpg)](film/rocket_explainer.mp4)

A 4 min 40 s technical explainer, made in Blender, of a **two-stage kerosene / liquid-oxygen
launch vehicle**. It starts with the whole rocket, then cuts a quarter away and walks down
the inside from nose to engines. It runs propellant through one engine and takes that
engine apart, then puts the vehicle back together in the order it is built and flies it to
orbit. Every part on screen is labelled in plain language.

**Watch:** [`film/rocket_explainer.mp4`](film/rocket_explainer.mp4) (1920×1080, 24 fps, no audio).

| | |
|---|---|
| ![Layout](stills/02_layout.jpg) | ![Engine cutaway](stills/04_engine.jpg) |
| ![Assembly](stills/05_build.jpg) | ![Second stage and fairing separation](stills/06_flight.jpg) |

## What it covers

| # | Chapter | Time | What you learn |
|---|---------|------|----------------|
| 01 | The vehicle | 0:08 | Overall layout and size, what each section is for, the headline numbers (55.6 m, Ø 3.66 m, ≈392 t, 5.9 MN) |
| 02 | Why stages | 0:34 | The rocket equation, mass fractions, and why throwing away an empty first stage buys most of the speed |
| 03 | Inside the tanks | 1:00 | Payload and fairing, second stage, interstage, LOX tank, intertank and helium bottles, the RP-1 tank and LOX tunnel, thrust structure, heat shield |
| 04 | The engine | 1:54 | A gas-generator cycle: turbopump, gas generator, injector, regeneratively cooled chamber, throat, tube-wall nozzle, gimbal and thrust-vector actuators, with animated propellant flow |
| 05 | How it is built | 2:50 | Ten assembly steps from tank barrels and domes to stacking, integration and encapsulation |
| 06 | Flight | 3:58 | Lift-off, max Q, stage separation, second-stage burn, fairing separation, payload release |

This is a **reference design for teaching**. It is not a copy of any real rocket. Its
proportions and figures are realistic but approximate.

## How it is made

There is no hand-keyed animation. The whole film is built from Python:

- `build.py` builds the Blender scene from `rk/` and saves `rocket_explainer.blend`:
  - `rk/vehicle.py` and `rk/engine.py` model the parts procedurally.
  - `rk/story.py` sets up cameras, cutaways, flow and assembly animation.
  - `rk/timeline.py` holds the script, timings and every label as data.
- The cutaway uses animated Boolean cutters, so you see the cut faces and the propellant
  inside.
- The animated propellant flow is a geometry-nodes setup that samples each pipe's path.
- `render.py` renders the 3D frames with Blender's Workbench engine on a transparent
  background. It also writes the on-screen position of every label anchor for each frame.
- `overlay.py` composites each frame in PIL and encodes the film with ffmpeg. It draws:
  - the background
  - leader-line labels
  - captions and dimension lines
  - the rocket-equation panel, flow legend and flight timeline

```bash
pip install bpy pillow numpy        # Blender 5.x as a Python module; ffmpeg on PATH
python3 build.py                     # ~10 s
python3 render.py --workers 2 --worker 0 &   # run one process per worker index
python3 render.py --workers 2 --worker 1 &   # ~1.8 s/frame combined on 4 CPU cores
python3 overlay.py                   # composite + encode -> film/rocket_explainer.mp4
python3 overlay.py --preview 12,95,140   # check single moments (seconds)
```

`render.py --times 12,95` renders test stills. Interrupted renders resume where they
stopped.
