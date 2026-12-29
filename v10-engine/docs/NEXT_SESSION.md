# Next time you're home: get the motor to spin

(Everything else that's left for engine #1, in order: `docs/ENGINE1_WHATS_LEFT.md`.)

**For Claude: the builder is on US Pacific time.** Photo names and server clocks are in UTC (8 hours ahead). Convert before saying it is night: soldering is daylight only.

Short version. One step at a time. Ask Claude if anything looks different.

## 1. New D1 (outside, iron at 725 °F, adapter OUT of the wall)

1. **Load the pump** (push the plunger down until it clicks).
2. Heat one D1 hole until shiny, **pump tip on it, press the button**. Look through it. Repeat if needed.
3. Same for the other D1 hole.
4. **Test the new 1N5822** (meter on the diode setting): red on the no-band end, black on the band end,
   about **0.2**.
5. **Band at the K end** (square pad). Bend the legs 2-3 mm from the body.
6. Legs through the holes, bend them out underneath, solder from the bottom, **2-3 seconds each**. Cut the extra.

## 2. Power check (inside, ESP32 and driver OUT)

1. Power lead into **12V IN**. Adapter into the wall.
2. Meter on **V⎓ 20**, black probe on the **GND** pad by the regulator.
3. Red on the **12V** pad: about **11.5 to 12**.
4. Red on the **5V** pad: about **4.9 to 5.1**.
5. **Adapter out of the wall.**

Both right? Go on. A number wrong? Stop and tell Claude.

## 3. Plug in (adapter OUT of the wall)

1. **ESP32** into its sockets: antenna toward the driver sockets. Push it all the way down.
2. **Driver (TMC2209)** into its sockets: **EN pin in the square hole** ("EN pin here").
   **Its pins not soldered on yet?** Same trick as the ESP32: 2 strips of 8 pins, long ends down into
   the board's sockets, driver on top, solder on top of the driver. **Send Claude a photo of the
   driver's top and bottom first** (which side faces up matters).
3. **Motor plug** into MOTOR. Motor lying free, **no belt**, nothing on its shaft.
4. Power lead into 12V IN. **No USB** this time.

## 4. Motor test

(For firmware 1.2.0, the one on the ESP32 now. With 1.4.0 on it, nothing turns by itself: plug in USB too, open the
Serial Monitor and type `home`. Then it turns for about 5 seconds, 3 turns.)

1. **Adapter into the wall.** Don't touch anything.
2. The ESP32's red light should come on.
3. Watch the motor for 30 seconds.

| What happens | Means |
|---|---|
| Turns slowly and smoothly for about 6 seconds (about 4 turns), then stops | **It works!** (It stops because there's no hall sensor yet. That's correct.) |
| Buzzes or shakes, doesn't turn | Motor wires in the wrong order: unplug, send a photo of the motor plug |
| Nothing | Unplug, tell Claude |
| Smoke, smell, something hot | **Adapter out of the wall right away** |

4. **Adapter out of the wall.**

**Never plug or unplug the motor while the adapter is in the wall.**

## 5. After that (another day is fine)

- **Put firmware 1.4.0 on the ESP32** (`docs/FIRMWARE_INSTALL.md`, 10 minutes, USB only). Do it before the knob gets used:
  1.2.0 goes to sleep when you turn the knob.
- The 3 leads: **knob** (easiest), **START**, **hall sensor**: step pictures in `docs/MAKING_LEADS.md`.
- Then Test 1 (`inputs`) and the crank.
- C2: try the square hole again with the pump, the right way.
