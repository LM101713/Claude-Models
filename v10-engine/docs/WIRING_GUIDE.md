# Wiring the board, and the first power-up

Everything plugs into the board through **5 white plugs**. You make one lead for each part (a
white plug with wires, from the JST kit), solder the other end of the wires to the part, and plug
it in. About **1.5 hours**, soldering done **outside**.

![The 5 plugs](img/wiring/00_overview.png)

**Before this guide:**
- [ ] The board passed the meter test at the end of `docs/SOLDERING_GUIDE.md` (12.0 V and 5.0 V).
- [ ] ESP32 and driver plugged into their sockets.
- [ ] Firmware **1.4.0 or newer** on the ESP32 (`docs/FIRMWARE_INSTALL.md`). Older ones get stuck in Test 2 and go
      to sleep when you turn the knob in Test 3.

---

> **STOP: don't push the TMC2209 into its sockets (found 2026-12-30, D135).** The board has the driver's two rows **mirrored**.
> A normal TMC2209 (pins on the chip side) burns out in it, whichever way round. **Do it like the picture instead:** EN row in the upper socket, 8 jumper wires for the other row (D136).
>
> ![driver with 8 wires](img/wiring/08_driver_ribbon.png)

## The 4 rules

1. **Plug or unplug things only with the 12 V adapter out of the wall.** USB can stay in.
2. **Never, ever plug or unplug the motor while 12 V is on.** It kills the driver instantly.
3. Every plug goes in **one way only**. Push until it clicks. If it won't go, turn it round; don't force it.
4. **Pin 1 = the red circle** in every picture. Pin 1 on the board = pin 1 on the lead.

## Which wire is pin 1 on a lead?

Hold the lead's white plug with the **wires coming out toward you** and the **little bumps / latch
side facing up**, and compare it with the plug on the board: the shapes only fit one way, so the
wire on the same side as the board's pin 1 is pin 1. **Mark the pin 1 wire right away** with a
marker or a bit of tape, before you cut anything.

The kit leads may have different colours from the pictures. **That's fine: go by the pin number,
not the colour.**

## How to join two wires (you'll do this a lot)

1. **Slide a piece of heat-shrink** (2 cm) onto one wire first. (Easy to forget! If you forget, you
   have to cut and start again.)
2. Strip **5 mm** off both wires. Twist the strands of each wire so they don't fray.
3. Lay the two bare ends **side by side**, overlapping, and twist them together.
4. Iron under the twist, solder on top, until it soaks in and goes shiny (2 to 3 seconds).
5. Let it cool, slide the heat-shrink over the joint, and shrink it with the **side of the iron**
   (don't touch the iron's tip to it) or a hair dryer on hot.

Iron temperature as in the soldering guide (650 °F). Outside, and wash your hands after.

---

## Plug 1: J1, power in

![J1](img/wiring/01_power.png)

**For now: nothing to do.** The power lead you made in the soldering guide (red = jack centre,
black = jack sleeve) is the bench lead. The ON/OFF switch goes in later, when the rear panel is
printed: red wire from J1 pin 1 → one switch tab, a second red wire from the other switch tab → jack
centre pin.

## Plug 2: J2, the motor

![J2](img/wiring/02_motor.png)

Look at the **free end** of the motor cable (the end that doesn't go into the motor):

- **It already has a white 4-pin plug that fits J2?** Look at the colour order in the plug. If
  **black and green are next to each other at one end and red and blue at the other end**, it's
  ready: plug it in. (Which way round each pair is only changes the direction the motor turns, and
  we fix that later with one command.) Any other order: send me a photo.
- **Bare wires, or a different plug?** Cut the plug off (if there is one), right behind it. Then join each motor
  wire to one wire of a **4-pin lead**: **black → pin 1, green → pin 2, red → pin 3, blue → pin 4.**

**Check with the meter (beep setting)**, with the lead plugged into nothing: pins **1 + 2 beep**,
pins **3 + 4 beep**, pins **1 + 3 do NOT beep**. That's the same coil test you did before.

**Step-by-step pictures for building the plugs and the joints: `docs/MAKING_LEADS.md`.**

## Plug 3: J3, the hall sensor

![J3](img/wiring/03_hall.png)

The small black 3-legged part (DRV5033). It tells the engine where the crank is.

1. Hold it with the **flat face with the writing toward you** and the **legs pointing down**. The
   legs are **1, 2, 3 from left to right**.
2. **Don't cut the legs.** Slide a small piece of heat-shrink onto **each** leg's wire first.
3. Join: **lead pin 1 → leg 1, pin 2 → leg 2, pin 3 → leg 3**. Solder near the **ends** of the
   legs, and keep the iron on each leg **no more than 3 seconds** (the sensor doesn't like heat).
4. Shrink the 3 pieces of heat-shrink so **no bare metal shows**. The legs must not be able to touch.

## Plug 4: J6, the speed knob

![J6](img/wiring/04_knob.png)

The knob (10 k pot). Hold it with the **shaft pointing at you** and the **3 legs at the bottom**.

- Lead **pin 1 → RIGHT leg**
- Lead **pin 2 → MIDDLE leg**
- Lead **pin 3 → LEFT leg**

The legs have little holes: hook the wire through, then solder. Heat-shrink on each.

## Plug 5: J7, the START button

![J7](img/wiring/05_start.png)

Your button (APIELE 16 mm, ring light **12 V**, which is the right one) **plugs into a red socket
that already has 5 wires**. So nothing gets soldered on the button: you join the socket's wires
to a 4-pin lead.

| Lead pin | Socket wire | What it is |
|---|---|---|
| **1** | **blue** | NO (normally open): the button contact |
| **2** | **green** | C (common): the other side of the contact |
| **3** | **red** | ring light **+** |
| **4** | **black** | ring light **-** |
| (none) | **yellow** | NC: **not used**. Cut it short and put heat-shrink over the end so it can't touch anything |

1. Join the 4 wires (blue, green, red, black) to the 4-pin lead, each with heat-shrink.
2. The socket wires are 17 cm long: fine for the bench. If the button ends up farther from the
   board in the engine, the lead's wires make up the difference.
3. Push the socket onto the back of the button until it clicks (it only fits one way).

**Don't follow the wiring pictures on the button's product page** (battery and light bulb): those
are for using the button on its own. Here the board switches the light, so it goes exactly as in
the table.

---

## Test 1: on USB only (safe, no 12 V)

This checks the hall sensor, knob and button before any real power goes in.

1. 12 V adapter **out of the wall**. Plug in **J2, J3, J6 and J7**. (J1 can stay unplugged.)
2. USB cable into the ESP32 and the computer. VS Code: **Serial Monitor** (plug icon).
3. Type **`inputs`** and press Enter. For 20 seconds it prints lines like:

   ```
   hall -      | knob  30 % | START -
   ```

4. Do these 3 things while it's running:

| Do this | You should see | If not |
|---|---|---|
| Turn the knob all the way **left**, then all the way **right** | knob goes from about **0 %** to **100 %** | Backwards (100 → 0)? Swap the RIGHT and LEFT leg wires. Stuck at one number? Check all 3 joints. |
| Press and hold **START** | `START PRESSED` | Check the blue and green wires, and that the socket is clicked onto the button. |
| Hold a **magnet** right against the sensor's flat face | `hall MAGNET`, and `-` again when you take it away | Always `MAGNET` or never: check the 3 legs (order 1-2-3), and that no legs touch. |

Any magnet works for this test: a 6 x 3 mm disc, a magnetic screwdriver bit holder, a fridge
magnet that is strong. Want to test again? Type `inputs` again.

All 3 right? **Unplug USB.** Then on to Test 2.

## Test 2: first 12 V, with the BELT OFF

The belt is off so that if anything is wrong, the motor just spins by itself and nothing in the
engine can break.

1. Belt **off** the motor pulley. Nothing touching the motor pulley.
2. Adapter **out of the wall**. All 5 plugs in (J1 too). USB plugged in with the Serial Monitor open
   is fine (it shows what happens). Turn the **knob fully left**.
3. **Adapter into the wall. Nothing turns yet.** The START ring lights up one of two ways, and both are right:
   it **breathes slowly**, or it flashes **4, pause, 4, pause...** That's normal when USB went in first: the
   ESP32 started before the driver had its 12 V.
4. **Press START.** Watch and listen:

| What happens | Means |
|---|---|
| The motor turns **slowly and smoothly** for about 5 seconds, then stops. The START ring then flashes **1, pause, 1, pause...** | **Correct!** With no belt, the crank (and its magnet) doesn't move, so it reports "the crank didn't come round" (code 1). The motor, driver and power all work. |
| The motor **buzzes or shakes** but doesn't really turn | The motor's wires are split wrong: unplug the adapter, check the motor lead (black + green on pins 1-2). |
| Ring flashes **4** again about a second after you pressed START | The driver doesn't answer: unplug, check the driver sits in its socket with **EN in the square hole**, and all its pins went in. |
| Nothing at all, the ring stays dark | Check the power lead and that the adapter is in the wall. Meter on J1: 12 V? |
| **Smoke, a burning smell, or something gets hot** | **Pull the adapter out of the wall right away.** Then tell me. |

5. **Adapter out of the wall** when you're done.

## Test 3: with the belt ON (the engine turns for the first time on its own)

**Wait until these are done** (they're on `docs/ENGINE1_TODO.md`, "before the motor drives the engine"):
- [ ] All 8 crankpin screws in.
- [ ] Wrist pins checked.
- [ ] The new front shaft with the steel rod glued in (the plain printed one cracks under belt tension).
- [ ] The **hall magnet** (6 x 3 mm disc) glued in the **rim pocket of the rear end web**. (No magnet yet?
      Tell me, it's needed.)
- [ ] The hall sensor in **its pocket under the crankcase floor, at the rear**, **flat face toward the crank**, held with a
      piece of tape and trapped by the oil pan (`ASSEMBLY.md` E2).
- [ ] The engine stands on **two blocks or thick books** (4 cm or more): the wires come out at the bottom.
- [ ] The crank turns by hand with no tight spot.

Then:
1. Adapter out of the wall. Belt on. All plugs in. USB + Serial Monitor open.
2. **Adapter in.** Nothing moves (4 flashes are normal here, as in Test 2). Hands off the engine, then type
   **`home`** in the Serial Monitor. The crank turns slowly (a quarter turn every second), finds the
   magnet and stops. The START ring **breathes slowly** = ready.
3. **Check 1, direction:** look at the engine from the **front** (the end with the belt pulley).
   The crank must have turned **clockwise**.
   **Wrong way?** Type **`dir`** in the Serial Monitor. It restarts. Type `home` again: now it turns
   the other way. (It's saved; you only do this once.)
4. **Check 2, position:** when it stops, **piston 1 must be at the very top** of its stroke.
   Not quite? Take a photo from the front and send it to me (we fix it with `trim`, it's saved).
5. **Press START.** It starts softly. Turn the knob: it speeds up and slows down. **Press START again**: it stops.
   A few seconds later the motor lets go: that's right, friction holds the crank.
6. Adapter out of the wall.

**After that:** the drag test (**T2** in `docs/STRESS_TEST.md`), then set the motor strength with
`current`, then the tests T1 to T10.

---

## What the START ring is telling you

| Ring | Means |
|---|---|
| pulsing fast | finding the magnet (turning slowly to find its position) |
| breathing slowly | ready, press START |
| on, steady | running (also: a burn-in **passed**) |
| on, but dimmer | slowing down |
| breathing very dimly | asleep; press START to wake it |
| **1** flash, pause, repeat | the crank didn't come round after a start: it is stuck, the belt is off or the motor plug is loose. If it turns freely by hand (power off): the hall sensor, its wiring, or the magnet |
| **2** flashes | lost steps: the crank slipped a lot once, or a little on turn after turn (belt too loose, or something rubbing) |
| **3** flashes | jammed: something stopped the crank while it ran. The motor switched off |
| **4** flashes | the driver doesn't answer (no 12 V when the ESP32 started: press START. Or the driver is not seated) |
| **5** flashes | power problem (the 12 V dipped or the driver reset) |
| **6** flashes | the START button was stuck down when the power came on, or its two wires touch |
| 1 second on, 1 second off | service mode: START was held 3 to 10 seconds while switching on. Press START to leave |
| **on, with 1 or 2 short blinks-off** every 2 seconds | update mode: WiFi is on, the motor is off (`docs/FIRMWARE_INSTALL.md`). Press START to leave |
| flickering fast | an update is going in (or it is joining a WiFi network): don't switch off |

After a fault, fix the cause, then **press START** (it ignores you for the first 1.5 seconds, so you can see
the code): it clears, finds the magnet again and waits. Don't keep pressing against a jam: every try pushes on it.
The Serial Monitor always says the fault in words too (`FAULT 3: ...`).

No light at all on USB only is normal: the ring runs on 12 V.
