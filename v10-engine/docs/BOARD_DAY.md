# Board day: when the JLCPCB box arrives

You get **2 soldered boards** and 3 bare ones. **Nothing gets plugged into the wall until step 4.**

In JLCPCB's last picture, **two parts were drawn turned round**: the big diode **D1** and the white plug
**J3 (HALL)**. They may have fixed them by hand, or not. So we check. Neither one can burn anything.

**Done so far:** boards **0001** and **0003** passed step 2 (look: D1 and J3 are the right way round on both)
and step 3 (meter test: D1 0.217, no shorts). Firmware **1.4.0** is on the ESP32. New power lead made
(yellow = +), 12 V at its plug. **Step 4 passed on the first board (2026-12-30): 12V hole 11.84, 5V hole 5.09.**
**2026-12-30, evening: Test 2 worked. The motor turned on the factory board**, started with `home`
over USB, driver on 8 jumper wires (D136). On the way: one jumper wire (VIO) was not pushed in and the ESP32 was not fully seated: both gave fault 4.
**Next:** the 3 leads (knob, START, hall), then Test 1.

## 1. Photos first

One clear photo of the top of **each** soldered board, straight from above. Send them to Claude.

## 2. Look (no power)

| Part | Must be |
|---|---|
| **D1**, the biggest diode | the **stripe** at the **K** end (the right, by the square pad) |
| **D2** and **D3** | the stripe at the end that says **BAND** (left) |
| **C1** and **C2**, the round cans | the stripe with minus signs on the **right** side |
| **J3 HALL** | its 2 slots on the same side as the thick white line, like J6 next to it |
| **U4** | sits inside its box. The Pololu holes above it stay **empty**. |
| ESP32 and driver sockets | in their holes, standing straight |

The long edge strips snap off. Bend them away from the parts.

## 3. Meter test (still no power)

Meter on the **diode** setting. ESP32 and driver **not** plugged in.

| Red probe on | Black probe on | Good | Bad |
|---|---|---|---|
| **12V IN**, pin **+** | test hole **12V** | about **0.2 to 0.4** | **OL** = D1 is backwards (or not joined) |
| test hole **12V** | test hole **GND** | climbs, or OL | **stays at 0 to 0.8**, or beeps: stop! |
| test hole **5V** | test hole **GND** | climbs, or OL | stays near **0**, or beeps: stop! |

**Anything bad? Don't plug it in. Tell Claude.** Test the second board too.

## 4. First power (an adult nearby)

ESP32 and driver still **out**. Nothing else plugged in.

1. Power lead into **12V IN**. Then the adapter into the wall.
2. Meter on **V⎓ 20**. Black probe in the **GND** test hole.
3. Red in **12V**: **11 to 12.5**.
4. Red in **5V**: **4.9 to 5.1**.
5. Adapter **out of the wall**.

| You get | It means |
|---|---|
| 12V hole reads 0 | D1 is backwards. The board isn't broken. |
| 5V hole reads 0 or more than 5.3 | U4's legs may be in a different order. **Don't plug in the ESP32.** |
| Anything hot, or a smell | Adapter out right away. |

> **STOP: don't push the TMC2209 into its sockets (found 2026-12-30, D135).** The board has the driver's two rows **mirrored**.
> A normal TMC2209 (pins on the chip side) burns out in it, whichever way round. **Do it like the picture instead:** EN row in the upper socket, 8 jumper wires for the other row (D136).
>
> ![driver with 8 wires](img/wiring/08_driver_ribbon.png)

## 5. Plug in the brains (adapter out of the wall)

1. **ESP32**: USB end where the board says **USB this end**. Push it all the way down.
2. **Driver**: its **EN** pin goes in the **square** hole, at **EN pin here**.
3. Motor plug into **MOTOR**. Belt off, nothing on the motor.

## 6. The 3 tests

Steps are in `docs/WIRING_GUIDE.md`. They need firmware **1.4.0** on the ESP32 (`docs/FIRMWARE_INSTALL.md`).

| Test | What | Good |
|---|---|---|
| **1** | USB only, type `inputs` | knob, START and magnet all change on the screen |
| **2** | 12 V, belt off, press START | motor turns slowly for about 5 seconds, then stops (1 flash) |
| **3** | belt on | only after the crank turns smoothly by hand |

**Never plug or unplug the motor while the adapter is in the wall.**

## If D1 or J3 is turned round

- **D1:** your parents write to JLCPCB with the photo (it's their mistake: the board says K and BAND).
  Try the other soldered board. Both wrong? `docs/D1_FIX.md` shows an easy fix: no holes to clear.
- **J3:** keep the board! The hall lead isn't made yet. Make it on **this** board: push the empty plug on and
  mark pin 1, at the **3V** end. (`docs/MAKING_LEADS.md` step 1.)
