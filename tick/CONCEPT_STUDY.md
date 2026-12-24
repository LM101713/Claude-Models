# TICK: concept study (stages 1 and 2)

![The three concepts at the same scale](renders/00_lineup.png)

**Recommendation: build concept B, CALIBRE.** One toothed wheel with three ways to play it. You
roll it, you press a key that clicks it forward one tick, and you slide a selector that changes
how hard it ticks.

> **Status: concept level. Nothing has been printed.** Forces, strains and lives are predictions
> from simple models. The shapes are concept geometry, not print files.

---

## 1. What is wrong with the reference

The mood is right: graphite, one accent, recessed parts, about 60 mm long. The product underneath
does not hold together yet.

| Problem | Why it matters | What I would do |
|---|---|---|
| **It shows three different products.** The slider is at the end in the hero, in the middle in the cutaway, and a flat plate in the top view. | There is no real layout to build from. | Start from the mechanism and let it set the shape. |
| **The wheel doesn't tick.** It is labelled "free-rolling". | The product is called TICK, and its best thumb control has no feedback. | Make the ticking wheel the heart of the product. |
| **"Slider with ratchet"** | A ratchet only runs one way, so the slider could not come back. | Use detents, which work in both directions. |
| **The three controls are unrelated.** The green yoke touches everything and does nothing. | That is a collection of fidgets in a box, which the brief rules out. | Link the controls so each one changes the others. |
| **The button cap is huge** (about 24 mm across on a 28 mm body) and stands well proud. | It blocks the thumb's path between the other two controls and catches in a pocket. | Keep every control within about 3 mm of one continuous thumb edge. |
| **"Print-in-place, no supports" isn't true as drawn.** The button cap overhangs its opening, and the wheel lies on its side with a horizontal axle. | Both need support in places you can't reach. | Turn the whole product 90° on the bed (section 2). |
| **Green parts buried inside graphite** | On a single-nozzle printer that means a filament swap on nearly every layer. | Put colour on whole parts. |

## 2. The two ideas that drive the design

**Turn it on its side.** A 0.4 mm nozzle draws precise curves flat on the bed and rough steps
vertically. If the thumb edge is a *side wall* of the print, then rolling, pressing and sliding all
happen in the precise plane. Every tooth, pawl and spring becomes a clean vertical wall. It also
holds better: a 16 mm edge under the thumb, like a lighter, instead of a slab under the fingertips.

**Springs decide the product.** I found a published design curve for flat-printed PLA: 10 % of
tensile strength at 2 million cycles, slope 5.5, for over 90 % survival
([Ezeh & Susmel 2019](https://doi.org/10.1016/j.ijfatigue.2019.05.014); I could read only the
abstract and excerpts). With my assumed PLA (45 MPa, 2.8 GPa) it allows:

| Cycles wanted | 1,000 | 10,000 | 100,000 | 1,000,000 |
|---|:-:|:-:|:-:|:-:|
| Peak strain allowed | 0.64 % | 0.42 % | 0.28 % | 0.18 % |

So short, stiff springs are out, and long springs need a body laid out around them.

> **This also affects SL-01 SlideLock.** Its README treats 0.8 % strain as good for around a million
> cycles. On this curve, for PLA, 0.8 % is rated for only about 300. SL-01 recommends PETG, and I
> found no equivalent curve for PETG, so test its spring life before publishing it.

---

## 3. The three concepts

### A. HALO: one thumb position, three controls

| Exterior | Exploded |
|---|---|
| ![HALO](renders/05_halo_hero.png) | ![HALO exploded](renders/06_halo_exploded.png) |

Like the top plate of a camera. The thumb rests in one place.

- **Click:** press the centre button. A flat spiral spring returns it.
- **Turn:** a ring around the button, 32 clicks per turn, from two curved springs in the base.
- **Sweep:** a lever on the front edge with three positions.
- **Size:** 60 × 45 × 15 mm, five parts, up to about 30 g of PLA.

| For | Against |
|---|---|
| The best-looking object of the three, and instantly understood | Five parts to assemble |
| The thumb never travels | The three controls are still unrelated |
| The ring detent is very low strain (0.19 %) | The button moves vertically, so its spring thickness is set by layers: one extra 0.2 mm layer makes it 59 % stiffer |
| | At a safe strain the button returns with only about 0.7 N, which feels soft |

### B. CALIBRE: three controls, one heart (recommended)

| With the face on | Face removed |
|---|---|
| ![CALIBRE](renders/01_calibre_hero.png) | ![CALIBRE open](renders/02_calibre_open.png) |
| ![CALIBRE back](renders/04_calibre_back.png) | ![CALIBRE with its face lifted off](renders/03_calibre_face_off.png) |

"Calibre" is the watchmaker's word for a movement. Every control acts on the same wheel.

![How CALIBRE works](docs/calibre_how_it_works.png)

- **Roll:** the wheel stands 3 mm out of the edge. Its scalloped rim is the thumb grip *and* the
  detent track, 20 ticks per turn, the same in both directions.
- **Click:** the key pushes a pawl against ratchet teeth under the rim. The wheel advances one tick
  and jumps the last half on its own. That jump is the click.
- **Slide:** the slider moves a support along the wheel's long spring.
  **FREE** (spring off the wheel, it just spins) → **SOFT** → **HARD**.

The controls combine. In FREE, a flick of the key spins the wheel. In HARD, the same key gives a deep
click. I haven't found another printed fidget with a click you can tune, though I couldn't open
individual listings to check properly.

- **Size:** 75 × 31.5 × 17.8 mm. One print-in-place movement plus a snap-on face, up to about 30 g.
- **The face** keeps fingers and lint off the wheel, and gives a second colour with no filament swaps.

**Does the key really work?** I modelled it before drawing it, and the early versions failed: the pawl
dragged the wheel back, then slipped off the teeth. The current one gives exactly one tick per
press in SOFT and HARD, including all nine combinations of ±0.3 mm error in the pawl's position.

![Key force](docs/key_force.png)

| For | Against |
|---|---|
| Reads as one instrument, not three toys | The most development work of the three |
| The slider has a real job, which makes a great video | **Tick strength against spring life is unresolved** (section 5) |
| Every working surface is drawn in the precise plane | Printed in one piece, its roof must bridge up to 20 mm over moving parts |
| In FREE the spring is unloaded, so storing it there avoids creep | FREE will have some rattle, as print-in-place needs gaps |
| | The ratchet in the window looks a little like a saw blade. That needs softening in stage 4 |

### C. GATE: one control, three motions

| Exterior | Exploded |
|---|---|
| ![GATE](renders/07_gate_hero.png) | ![GATE exploded](renders/08_gate_exploded.png) |

A single knob in a Z-shaped track, like a gear lever.

- **Run** along the middle past three clicks. **Throw** sideways at either end into a lock.
  **Twist** the knob at any time.
- The track walls are the springs: slits turn them into fingers that the knob pushes past.
- **Size:** 66 × 38 × 18 mm, five parts (the knob is two halves), up to about 28 g.

| For | Against |
|---|---|
| Simplest and toughest, with one moving part | Too close to SL-01 SlideLock |
| Easiest to print well | One control, so the least variety |
| Fingers work at 0.42 % strain | The obvious one-piece version of the wall is over budget (0.77 %), so the fingers must be separate |

---

## 4. Comparison

Scores are my judgement, 1–5, and the weights reflect your brief. The reference is included as a
baseline.

| Criterion (weight) | Reference | A. HALO | **B. CALIBRE** | C. GATE |
|---|:-:|:-:|:-:|:-:|
| Tactile satisfaction (×2) | 3 | 3 | **5** | 3 |
| Mechanical reliability (×2) | 2 | 3 | 3 | **4** |
| Printability (×1.5) | 1 | 3 | 3 | **4** |
| MakerWorld potential (×1.5) | 3 | 3 | **5** | 3 |
| Originality (×1) | 2 | 2 | **5** | 3 |
| Ergonomics (×1) | 2 | **4** | **4** | **4** |
| Appearance (×1) | 4 | **5** | 4 | 3 |
| Low complexity (×1) | 2 | 2 | 3 | **5** |
| **Total (of 55)** | **26** | **34** | **44** | **39.5** |

**Why B.** It is the only one where the mechanisms need each other, which was the core of the brief.
Multi-function fidgets already exist on MakerWorld, such as
[this 4-in-1](https://makerworld.com/en/models/1322435) and the
[Ultimate Fidget Clicker](https://makerworld.com/en/models/573521-ultimate-fidget-clicker), and
search excerpts say users report the first one's clicker failing. Three functions alone won't stand
out. A click you can tune, that works every time, can.

**What would change my mind.** B leads on feel and originality, and C on reliability. If the tick spring
can't be made both satisfying and long-lived, C is the fallback.

---

## 5. What has to be proven next

| # | Risk | What I know | How stage 3 settles it |
|---|---|---|---|
| 1 | **Tick strength against life** | At 0.42–0.43 % strain the HARD tick is about 1.9 N at the thumb, but the curve rates it for only about 10,000 ticks, or 500 turns. Holding it to 0.28 % for 100,000 ticks drops it to about 0.5 N. | Try a second spring, PETG, and a replaceable spring. Print a small wheel-and-spring coupon and count ticks to failure. |
| 2 | **Roof bridges** | Spans of 19 mm over the slider and 20.5 mm over the key, against a usual limit of about 10 mm. | Add fixed posts and ribs. If a coupon still fuses, print the same parts loose and drop them in: five pieces, tighter 0.2 mm fits, less rattle. |
| 3 | **Pawl finger** | 0.35 % strain nominal, up to 0.50 % at the worst position error. | Lengthen it, or make the ratchet teeth shallower. |
| 4 | **Friction** | Not in the model. It will raise forces and could make the return sluggish. | Add it to the model, then measure on the coupon. |
| 5 | **Reach** | About 50 mm from slider to key. I found no published thumb reach in millimetres. | Print a solid dummy and hold it. |

## 6. Stage 3 plan

1. Resolve risks 1 and 2 in the model.
2. Build the parametric Blender prototype: moving parts, contact surfaces, springs, clearances, and
   exploded and section views.
3. Check every position for collisions, including printer error.
4. Produce **one small test print**, just the wheel, tick spring and slider, before the full product.

## Files

| File | What it does |
|---|---|
| [`concepts/params.py`](concepts/params.py) | Every dimension and material assumption |
| [`concepts/calibre_sim.py`](concepts/calibre_sim.py) | Key, pawl and wheel model. Output in [`docs/calibre_sim.json`](docs/calibre_sim.json) |
| [`concepts/tolerance_box.py`](concepts/tolerance_box.py) | The nine position-error cases |
| [`concepts/optimise_leaf.py`](concepts/optimise_leaf.py) | Finds the strongest tick spring for a strain limit |
| [`concepts/springs_ac.py`](concepts/springs_ac.py), [`concepts/roof_span.py`](concepts/roof_span.py) | Spring checks for A and C, bridge spans for B |
| [`concepts/plan_b.py`](concepts/plan_b.py), [`concepts/scenes.py`](concepts/scenes.py) | Concept geometry and Blender renders |
