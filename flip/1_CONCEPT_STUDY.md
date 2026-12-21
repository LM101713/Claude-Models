# FL-05 THE FLIP · Stage 1: mechanical concept

**Job:** a 150 × 110 × 65 mm desk box for screws, components, stationery and small tools. It is
a plain block when closed, and one deliberate motion spreads its compartments out. Every joint
is printed: no magnets, screws, springs or bearings.

**What the mechanism has to get right**, in order:

1. Compartments stay **level** while they move. Loose M3 screws rule out anything that tips.
2. Both end positions hold **without a latch** that can wear out or creep.
3. It is **stable when open**, with someone's fingers pressing in the trays.
4. The mechanism is **hidden when closed**.
5. No joint relies on a press fit. MotionLoop's press fits were its weak point.

## Three mechanisms

### A. Twin arc (parallel-arm flip)

The box splits down the middle. Each half is a shell carrying a tray, held to a low central base
by four equal, parallel arms, two at the front and two at the back. Pull the halves apart: each
one rises, passes over the top of its arc and comes down beside the base, level all the way.

- **Gravity is the lock.** The top of the arc is a hump between two resting positions, so each
  half settles closed or open by itself.
- Each shell's walls reach the desk, so an open half **stands on the desk**, not on its arms.
- The same walls cover the arms completely when the box is closed.

### B. Fan stack (trays on corner posts)

Shallow trays stacked under a fixed roof. Each turns on a vertical post at a rear corner and
swings out horizontally, like fanning a hand of cards.

- One pivot per tray, printed as an upright cylinder: the best bearing FDM can make.
- Open trays hang in mid-air beyond the footprint. Pressing on one levers the box over.
- Nothing holds a tray in or out except friction or an added detent.
- Trays open one at a time. Swivel-tray organisers are also a familiar form.

### C. Cascade (toolbox linkage)

Lifting a lid drags two or three tiers of trays up and out into a staircase, as in a cantilever
toolbox or sewing box.

- Everything opens from one handle, and the staircase looks good.
- The upper tiers overhang the base, so it is top-heavy. It needs a wide base or a counterweight.
- Every tier adds four more pivots, and the play adds up from tier to tier.

## Comparison

Scores are 1–5 (5 = best). They are engineering judgement, not test results. Reliability and
experience count double: the opening action is the reason to print it, and it has to keep
working.

| Criterion (weight) | A. Twin arc | B. Fan stack | C. Cascade |
|---|:-:|:-:|:-:|
| Mechanical reliability (×2) | 4: no latch, spring or press fit; open halves stand on the desk. 16 pivots, but all identical and lightly loaded | 4: simplest joints, but cantilevered trays and a friction hold | 2: play adds up, top-heavy, pins carry the full load when open |
| Component count (×1) | 3: 15 parts, but only 6 designs | **5**: about 8 parts | 2: about 20 parts |
| Printability (×1) | 4: all support-free if the shell prints upside down and the tray is separate | **5**: everything flat | 3: long thin arms, many small pins |
| Assembly (×1) | 4: slide and turn, no tools, no force | **5**: drop on posts | 2: many pins to line up at once |
| User experience (×2) | **5**: one gesture, level flight, settles by itself | 3: a pleasant swivel, one tray at a time | 4: dramatic, but wobbly |
| **Total (of 35)** | **29** | **29** | 19 |

**A and B tie.** B is the easier product to build. What decides it is the brief: *the opening
mechanism is the main selling point*. B is a good organiser whose trays happen to swivel. It
also fails requirement 3 (stable while pressed) and only meets requirement 2 with an added
detent. A meets all five.

## Selected: A, Twin arc

**What A costs, stated up front**

| Weakness | Response |
|---|---|
| 16 pivots, each with play | All eight arms are one part, and every pivot fit is set by that part. If a fit is wrong on a printer, reprint 8 small arms and nothing else |
| Joint play lets a half tilt while in the air | Pins set as far apart as the box allows, and the desk (not the arms) sets the closed and open positions. Quantified in Stage 2 |
| The arms must be captured without springing any walls | Keyed pins: a flat-sided pin passes through a narrow slot at one angle only, and that angle is outside the working swing |

## Refinements considered and rejected

| Idea | Decision | Why |
|---|---|---|
| Gears so both halves move together | **No** | Opening one side alone is useful, and gears add backlash and parts. Two hands already move both halves together |
| Land the open halves at desk height, coplanar with the base | **No** | The arms would have to turn 180°, through the position where all four line up and the linkage can jam or fold the wrong way |
| Three or more tiers on longer arms | **No** | This is concept C's top-heaviness again |
| Lids that open automatically with the halves | **No for v1** | Needs an extra crossed link per side. A plain hinged lid keeps contents covered while only the base is in use |
| Detents or latches | **No** | Gravity already holds both ends. A latch would be a wear part with nothing to do |
| Tray moulded into the shell | **No** | Its floor would be a 60 × 94 mm ceiling to print. A separate tray prints flat and lifts out to carry to the bench |
| Bare arms on the outside of plain trays | **No** | Fewer parts, but the closed box would show all eight arms |
