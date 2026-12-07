# Soldering the controller board: step by step

For the green board from JLCPCB (rev A). About **1 to 1.5 hours**, done **outside**. Every step
has a picture: the parts for that step are lit up in yellow, and a **red circle** marks the
hole that decides which way round the part goes.

![The whole board](img/solder/00_map.png)

> **Learned on the power lead (2026-11-29):**
> - **Your solder is lead-free (Sn99.3 / Cu0.7): iron at 725 °F**, not 650. Hold the iron on the pad
>   and leg **3 seconds** before feeding solder, keep the iron there while the solder goes in, then
>   solder away, iron away, hold still. A **flux pen** makes it much easier if you get one.
> - **Keep the iron tip shiny**: wipe and melt a bit of fresh solder onto it before every few joints.
> - **The 5 white plugs (step 7) must be the STRAIGHT kind**: pins going straight down, not bent 90°.
>   In the Elechawk box both kinds are in the top row; pick ones whose pins point straight out the bottom.
> - **Board holder** (`PRINT_THIS_FIRST/NEXT_C3_bench_helpers_LAYER_0.20mm.3mf`, 2 identical stands):
>   stand them about 90 mm apart, walls outward, and drop the board onto the 4 pegs (they go through
>   its own corner holes). No screws. To flip: lift the board off, turn it over, drop it back on. Either
>   side up it sits 30 mm above the table, so parts and long legs hang free underneath.
> - **Regulator wires (step 9) without wire strippers:** use 3 **cut-off resistor legs** from step 1 as
>   the wires, with a piece of heat-shrink slid over each (no stripping needed).

> **Learned on board #2 (2026-12-01 to 12-04):**
> - **Use the bevel (slanted) tip, not the needle tip.** The needle tip went black and solder balled
>   up on it; with the bevel tip it melts at once.
> - **White plugs (step 7): the wall with the 2 slots goes toward the plug's printed name**
>   (HALL, KNOB, START, MOTOR). On **12V IN** the name is below the plug, so there the slots face
>   **away from the name, toward the middle of the board**, the same way as its 3 neighbours.
>   All 5 plugs end up facing the same way. (A rev B board prints SLOTS on the right side.)
> - **Can't hold the plug, the iron and the solder at once?** Melt a blob of solder onto the tip
>   first, hold the plug in with a finger on the plastic, touch the blob to one pin. Then do the
>   other pins the normal way and come back to the first one.
> - **Solder got into an empty hole?** Leave it. When that part's turn comes, melt the hole from
>   one side and push the leg through from the other.
> - **A wrong part soldered in** (a 1k where the 100k goes): don't fight it, that board becomes
>   the practice board. Read the colour bands before every resistor.

---

## If your board says "rev B"

Rev B is the next board (not ordered yet). It is soldered the same way, with these differences:

| Rev A | Rev B |
|---|---|
| You look every value up in this guide | **The value is printed where the part goes**: 1k, 10k, 100k, 104, 103, 2N3904, 220uF 50V, 470uF 25V, RXEF200 2A |
| Diodes: band on the square pad (K) | Same, and the board says **BAND** at that end |
| Transistor: match the D-shaped drawing | Same, and the board says **FLAT** on the flat side |
| White plugs: match the outline's notches | A **thick white line and the word SLOTS** on the side where the plug's 2 slots go |
| The fuse sits close to the 12V IN plug | The fuse has its own space, drawn at its real size |
| Regulator on foam tape with 3 wire links | The regulator **plugs in**: 5 pins, match EN, VIN, GND, GND, OUT (step 9 is just 5 joints) |
| 5 resistors, 3 small capacitors, 5 plugs | **3 more 1k resistors** (R9, R10, R11), **1 more 104** (C6), **1 more 2-pin plug** (BODY GND) |
| Meter test on the part legs | **Test holes** marked 12V, 5V, 3V3, GND for the meter tips |

---

## Before you start

### 1. Two quick checks

- **Does your ESP32 have pins sticking out underneath?** The board has *sockets*, so the ESP32
  needs **2 rows of 19 pins** soldered onto it. Yours had only holes in the photo. Look in its
  bag for **2 black strips of pins**. If there are none, tell me: they cost about $2 (2.54 mm
  "male header pins").
- **The power adapter.** If it's a *universal* adapter with a dial or switch, set it to
  **12 V**, and check that the plug's **centre is +** (there's a little symbol on the label).
  More than 18 V burns out a protection part on the board.

### 2. What you need

| | |
|---|---|
| Soldering iron | your station, **normal pointed tip** (not the insert tip) |
| Solder | the spool from the kit |
| Sponge | wet, squeezed out |
| Flush cutters | to snip the legs after soldering (side cutters or nail clippers work) |
| Tape | masking or painter's tape, to hold parts while you flip the board |
| Multimeter | for the check at the end |
| The bag of parts | the one you sorted ("V8 board") |

### 3. Iron temperature

- Solder that says **60/40, 63/37 or "Sn63"** (most kits): **650 °F**
- Solder that says **lead-free** or **SAC**: **700 °F**
- Not sure? Start at **650 °F**. If the solder melts slowly or looks dull and lumpy, go up to 700.

**Safety:** outside, iron always back in its holder, don't breathe the smoke, and **wash your
hands after** (kit solder usually has lead in it).

---

## How to make one good joint (read once, it's the whole skill)

1. Push the part's legs through the holes **from the top** (the side with the white writing).
   Flip the board over. Bend the legs out a little so the part can't fall out.
2. Touch the iron tip so it touches **both the leg and the gold ring** at the same time.
   Count **1, 2**.
3. Feed solder into the joint (not onto the iron). Use a little: about **3 to 5 mm** of solder.
4. Take the solder away, then the iron. Don't move the part for 2 seconds.
5. Snip the leg just above the joint.

**A good joint is a small shiny cone**, like a tiny volcano, around the leg.

| Looks like | Means | Fix |
|---|---|---|
| A ball sitting on top, not touching the ring | the ring wasn't hot | heat it again, ring and leg together |
| A dull, grey, lumpy joint | too cold, or it moved | heat it again until it goes shiny |
| Two joints joined by solder | a bridge (a short!) | drag the clean iron between them; it pulls apart |
| Hardly any solder, hole still open | not enough | add a little more |

Wipe the tip on the sponge every few joints. A shiny tip melts solder much faster.

### Getting solder OUT of a hole (desoldering pump)

Learned on board #2 (2026-12-06): pushing the plunger down while the tip is on the solder only
**blows air**. The button is what sucks.

1. **Load it first, away from the board:** push the plunger down until it **clicks and locks**.
2. **Heat** the hole (tiny dot of fresh solder on the tip) until it's **shiny and melted**.
3. **Pump tip right on the melted solder.**
4. **Press the button.** The plunger shoots up and sucks the solder in.
5. Look through the hole against the light. Still blocked? Load it again and repeat (2-3 tries is normal).

Empty the pump now and then (solder bits come out of the back).

### Test a diode BEFORE soldering it (10 seconds)

Meter on the **diode** setting (triangle with a line, below 200 Ω on the Klein MM320).
**Red** on the end **without** the band, **black** on the **band** end: a good 1N5822 or 1N5817
reads about **0.2 to 0.4**. Swap the probes: **1** or **OL**. Anything else: use another one.
(Board #2's first D1 tested dead after soldering: 12 V on one side, nothing through. Don't hold
the iron on a diode leg for more than 3 to 4 seconds, and bend its legs 2-3 mm away from the body,
never right at it.)

---

## STEP 1: the 5 resistors

![Step 1](img/solder/01_resistors.png)

Resistors can go **either way round**. Match the **value** to the spot:

| Spot | Value | Stripes (4-stripe kind) | Stripes (5-stripe kind) |
|---|---|---|---|
| **R1, R7** | 1k | brown, black, **red** | brown, black, black, **brown** |
| **R3, R6** | 10k | brown, black, **orange** | brown, black, black, **red** |
| **R8** | 100k | brown, black, **yellow** | brown, black, black, **orange** |

Easiest: they're on labelled paper strips in your kit, so cut them straight from the right strip.
Bend each leg 90° close to the body, so it lies flat on the board.

**Tip:** do all 5 at once. Push them all in, put a strip of **tape over the top** to hold them,
flip the board, and solder all 10 legs.

---

## STEP 2: the 3 diodes (direction matters!)

![Step 2](img/solder/02_diodes.png)

Every diode has a **band** (a stripe) at one end. **The band goes to the square pad**, which is
also marked **K** on the board.

| Spot | Part | Looks like |
|---|---|---|
| **D3** | 1N5817 | small black, grey band |
| **D2** | P6KE18A | medium |
| **D1** | 1N5822 | the **big** black one, thick legs |

D1's legs are thick: hold the iron on that joint a little longer (3 to 4 seconds).

**Check before soldering:** all 3 bands are on the square pads.

---

## STEP 3: the 3 small capacitors

![Step 3](img/solder/03_small_caps.png)

Little orange or yellow discs, **either way round**. Read the number printed on them:

| Spot | Printed number |
|---|---|
| **C3, C5** | **104** |
| **C4** | **103** |

---

## STEP 4: the transistor

![Step 4](img/solder/04_transistor.png)

**Q1 = 2N3904**, the small black part with 3 legs, one flat face and one round face.
Turn it so its shape **matches the white drawing**: **round side toward the top of the board,
flat face toward the white plugs at the bottom.** Leave about 3 mm of leg above the board.
Don't push it all the way down.

**The 3 holes are wider apart than the 3 legs. That is on purpose** (more room between the joints).
Before you put it in: hold it flat side toward you and **bend the 2 outer legs outward a little,
just below the body. The middle leg stays straight.** Now the legs line up with the holes.
It stops by itself a few millimetres above the board: that is the right height.

---

## STEP 5: the fuse

![Step 5](img/solder/05_fuse.png)

**F1**, the resettable fuse marked **200** (2 A). It goes **either way round**.

- In a fuse kit, read the number on the part itself: **200** (for example "X16 200"). Kits get mixed
  up in shipping, and the box also holds 050, 100, 300, 500...
- **Don't** take the capacitor marked "200" from the capacitor kit: that is a different part.
- **Stand it up straight** before you solder. On a rev A board it sits right next to the 12V IN plug:
  if it leans that way, the plug can't go in. (Rev B gives it more room.)
- The kit fuses are rated 16 V. That is fine for engine #1 on 12 V. The 50 engines get the **RXEF200**
  (72 V) from the parts list.

---

## STEP 6: the socket strips (the ESP32 and driver plug into these)

![Step 6](img/solder/06_headers.png)

You need **2 strips of 19** (ESP32) and **2 strips of 8** (driver).

**Cutting them:** a long female strip loses one hole where you cut. So for 19, cut **through
the 20th hole** with flush cutters; for 8, cut **through the 9th**. Smooth the cut end with a
knife or sandpaper.

**The trick that keeps them perfectly straight:**
1. Plug the strips onto the modules first: the **ESP32** (once it has its pins) and the
   **TMC2209 driver**.
2. Put the module, with its strips, into the holes on the board. **Driver: its EN pin goes in
   the square hole marked EN** (the board says "EN pin here").
3. Flip the board, solder **one pin at each end** of each strip, check it's sitting flat, then
   solder the rest.
4. Unplug the modules again and put them back in their bags until the power check.

---

## STEP 7: the 5 white plugs

![Step 7](img/solder/07_connectors.png)

**J1, J2, J3, J6, J7**, white JST XH plugs. Each one only looks right one way: **turn it to
match the white outline printed on the board** (the outline shows where its open side goes).

| Spot | Plug | For |
|---|---|---|
| **J1** | 2 pins | 12 V power in |
| **J2** | 4 pins | motor |
| **J3** | 3 pins | hall sensor |
| **J6** | 3 pins | speed knob |
| **J7** | 4 pins | START button |

Tape them down before flipping the board, so they stay flat.

---

## STEP 8: the 2 big capacitors (direction matters!)

![Step 8](img/solder/08_big_caps.png)

The cans have a **long leg (+)** and a **short leg (-)**. The side of the can has a **stripe
with minus signs** on the short-leg side.

**Long leg into the square pad** (marked **+**).

| Spot | Part |
|---|---|
| **C1** | 220 µF 50 V (the bigger can, 10 mm) |
| **C2** | 470 µF 25 V (8 mm) |

Push them flat against the board before soldering.

**This is the one part that can pop if it goes in backwards**, so check twice.

---

## STEP 9: the 5 V regulator

![Step 9](img/solder/09_regulator.png)

The small blue Pololu board. Its holes are labelled **EN, VIN, GND, GND, OUT**.

1. Cut **3 short wires**, about **4 cm** each, from the thin (26 AWG) wire. Strip **3 mm** off
   each end.
2. On the **regulator**, solder one wire into **VIN**, one into **GND** (either GND), and one
   into **OUT**. **Leave EN empty.**
3. On the **board**, solder the other ends into the 3 pads:
   - **VIN** wire → **12V** pad (the square one)
   - **GND** wire → **GND** pad
   - **OUT** wire → **5V** pad
4. Stick the regulator flat in its outlined box with **double-sided foam tape** (or a small
   blob of hot glue). Keep its parts facing **up**.

---

## STEP 10: look it over (2 minutes)

Flip the board and look at every joint, ideally with a phone flashlight:
- [ ] Every hole that has a leg has a **shiny cone** (no balls, no dull lumps).
- [ ] **No bridges** between neighbouring joints, especially on the long socket strips.
- [ ] D1, D2, D3: bands on the square pads.
- [ ] C1, C2: long leg in the square pad.
- [ ] All legs snipped short, no loose bits of wire or solder on the board (shake it over the bin).

---

## STEP 11: the safety test with the meter (modules still OUT)

**Before any power:** meter on the **beep** setting. Touch the probes to these pairs. **None of
them may beep:**

| Probes on | Must NOT beep |
|---|---|
| **12V** pad and **GND** pad (at the regulator) | |
| **5V** pad and **GND** pad | |

If one beeps, there's a short: look for a solder bridge near those pads and send me a photo.

**Make a quick power lead** (the on/off switch gets added later, when it goes in the engine):
1. Take a **2-pin JST XH lead** from the kit (a small white plug with 2 wires).
2. Solder its **red** wire to the DC jack's **centre-pin** tab and its **black** wire to the
   jack's **outer (sleeve)** tab. Not sure which tab is which? Plug the adapter into the jack
   (adapter NOT in the wall), meter on **beep**: the tab that beeps with the plug's **inside**
   is the centre pin. Heat-shrink over both joints.
3. **Check it before it touches the board:** adapter in the wall, meter on **DC volts 20 V**,
   red probe into the plug's **red-wire hole**, black probe into the **black-wire hole**. It must
   read **about +12 V**. A **minus** sign means the wires are swapped: swap them.

**Then the power test** (ESP32 and driver still unplugged):
1. Plug the lead into **J1**.
2. Meter on **DC volts, 20 V** setting, black probe on **GND**:
   - red probe on the **12V** pad: about **11.4 to 12.0 V** ✓
   - red probe on the **5V** pad: about **4.9 to 5.1 V** ✓
3. Unplug the power.

**Both numbers right?** Then plug in the ESP32 (USB end toward the left edge) and the driver
(EN pin in the square EN hole). Next: the firmware (`docs/FIRMWARE_INSTALL.md`), then the leads and the first
power-up (`docs/WIRING_GUIDE.md`).

**A number wrong?** Unplug and tell me which one. Nothing gets plugged in until both are right.
