# Making the leads: knob, START button, hall sensor (and body ground)

The power lead and the motor lead are done. These 3 are left. Do them **outside**, iron at
**725 °F** (your lead-free solder needs it). Start with the **knob**: it's the easiest.

The motor test does **not** need these. Do them after the board works (D1 fixed, 5 V on the 5V pad).

## What you need

- From the JST kit: **2 white plugs with 3 slots** (knob, hall) and **1 with 4 slots** (START),
  and pre-crimped wires (wires with small metal ends). If your kit has leads that **already have
  white plugs on them**, use those and skip "Build the plug" below.
- Heat-shrink, wire strippers, the iron, solder, the meter.
- The parts: the knob (10 k pot), the START button with its **red socket**, the hall sensor (DRV5033).

**How long? (changed 2026-12-28, the old numbers were too short)**

| Lead | Cut it |
|---|---|
| Hall | **30 cm** |
| Knob | **45 cm** |
| START | **28 cm** (its red socket adds 17 cm) |
| Power (the finished one) | make it **45 cm** when the switch goes in |

Kit wires too short? Join a longer piece of wire on, with heat-shrink. Too long is fine, too short isn't.

## Build the plug

![building a white plug](img/wiring/06_build_plug.png)

1. **Find pin 1 first.** Push the **empty** white plug onto its socket on the board (HALL, KNOB or
   START). It only fits one way. Put a **marker dot** on the plug next to pin 1 (the red circle in
   the wiring pictures). Pull it off.
2. Each wire has a small **metal end** with a **springy tab** on one side.
3. Push it into a slot, **tab facing the side of the plug with the small windows**, until it
   **clicks**. Won't click? Turn the metal end over.
4. **Tug test:** pull gently, it must not come out. **Mark the pin 1 wire** with tape right away.

Wires with metal ends on **both** ends? Cut one end off and strip 5 mm there.

## Every joint, the same 5 steps

![one joint](img/wiring/07_join_steps.png)

1. **Heat-shrink on first** (2 cm), pushed far back.
2. **Strip 5 mm**, twist the strands.
3. **Hook it on** the end of the leg (or twist 2 wires together).
4. **Solder** until shiny: iron under, solder on top, 2-3 seconds.
5. Cool, **slide the heat-shrink over**, shrink it with the side of the iron. No bare metal.

---

## Lead 1: the knob (easiest)

![knob](img/wiring/04_knob.png)

Hold the knob with the **shaft pointing at you** and the **3 legs at the bottom**.

| Lead | Knob |
|---|---|
| pin 1 | **RIGHT** leg |
| pin 2 | **MIDDLE** leg |
| pin 3 | **LEFT** leg |

The legs have small holes: hook the wire through, then solder. Heat-shrink on each.

## Lead 2: the START button

![START](img/wiring/05_start.png)

Nothing gets soldered on the button. Join the **red socket's wires** to your 4-pin lead,
**wire to wire**:

| Lead | Red socket wire |
|---|---|
| pin 1 | **blue** |
| pin 2 | **green** |
| pin 3 | **red** |
| pin 4 | **black** |
| (none) | **yellow**: not used. Cut it short, heat-shrink over the end |

Then push the red socket onto the back of the button until it clicks.

## Lead 3: the hall sensor (most careful)

**Mark pin 1 on the new factory board, not on board #2.** Its HALL plug may be soldered on turned round
(`docs/BOARD_DAY.md`). Pin 1 is always the end that says **3V**.

![hall](img/wiring/03_hall.png)

![hall legs](img/wiring/08_hall_legs.png)

Hold it with the **flat face with the writing toward you**, **legs down**: legs **1, 2, 3 from
left to right**.

| Lead | Sensor |
|---|---|
| pin 1 | leg 1 (left) |
| pin 2 | leg 2 (middle) |
| pin 3 | leg 3 (right) |

- **Don't cut the legs. Don't bend them yet.** In the engine the sensor lies in a pocket and its
  legs go down through a slot, so the joints have to be at the **leg ends**.
- The finished lead goes through that slot **with its plug on**. So the slot in the oil pan has to be opened first
  (`docs/ENGINE1_WHATS_LEFT.md`, stage B, step 1).
- Keep about **8 mm** of each leg next to the body **bare** (no heat-shrink there).
- **3 seconds of heat per leg, max.** The sensor hates heat.
- Backwards can damage it: **send Claude a photo before you solder this one.**

## Lead 4: body ground (only for the new factory board)

The new board has one more plug: **J8 BODY GND**, 2 slots, both the same. It keeps static electricity away from the board.

1. White plug with **2 slots**, **45 cm** of wire, any colour (black is best).
2. One wire goes to the **knob**, one to the **START button**. Strip **10 mm** and put the bare end **under the nut** of
   that part when you screw it into the box. No soldering.

## Check each lead with the meter (2 minutes)

Meter on **beep**, the lead plugged into nothing:

1. The probe tips are too thick for the plug's slots: push a **cut-off resistor leg** into a slot
   (from the front, where the board's pin would go) and touch one probe to it. Other probe on the
   leg or wire that slot should go to: **beep**. Do every slot.
2. Two **neighbouring** legs or wires: **no beep**. If it beeps, two joints touch: fix it.

## Then

Plug all 3 into the board (adapter **out** of the wall), USB in, and do **Test 1** in
`docs/WIRING_GUIDE.md`: type `inputs`, turn the knob, press START, hold a magnet to the sensor.
