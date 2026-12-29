# Phase 4 - Electronics, wiring and firmware

> **Read this first (2026-11-28).** This file grew out of the V10 design and still describes
> its LED strips and hand-wired board in places. For the V8 as it is now built, the current
> documents are: board `docs/PCB_GUIDE.md` + `docs/SOLDERING_GUIDE.md` (rev A) and
> `docs/PCB_REV_B.md`; leads and first power-up `docs/WIRING_GUIDE.md`; firmware
> `docs/FIRMWARE_INSTALL.md`; tests `docs/STRESS_TEST.md` and `docs/SIMULATION.md`.
> The V8 has **no cylinder LED strips** (D77): faults and the burn-in result show on the START ring.


Everything here comes from two sources of truth:

* `config.py` (engine geometry, speeds, LED layout) -> `tools/gen_firmware_config.py`
  writes `firmware/v10_engine/engine_geometry.h`, so the firmware always matches the CAD.
* `tools/electronics.py` (parts, pins, nets, harnesses) -> writes the netlist, the
  pin tables (`ELECTRONICS_TABLES.md`) and the three drawings in `docs/img/`.
  It also refuses to run if a net is open, a pin is on two nets, or a GPIO
  differs from `firmware/v10_engine/config.h`.

Verification that has been done (re-run with `python tools/check_firmware.py`):

| Check | Result |
|---|---|
| Firmware compiles for the ESP32 (Arduino-ESP32 2.0.17, FastAccelStepper 1.3.4, TMCStepper 0.7.3, Adafruit NeoPixel 1.15.5), all warnings on | 0 errors, 0 warnings, 912 kB flash (69.6 % of the slot; WiFi is most of it), 54 kB RAM (16.6 %); firmware 1.4.0 |
| Firing order and LED timing vs. the CAD slider-crank model: crank angle at which every piston really reaches TDC | all 8 cylinders exact (0.00 deg difference) |
| Hall magnet pocket in the CAD crank web sits over the sensor at the crank angle the firmware assumes (90 deg) | pocket exactly over the sensor, solid web either side |
| Firmware logic unit tests on a PC (firing order, LED map, flash curve, magnet centre across the counter wrap, sync corrections and lost-step faults, a simulated slipping run) | all pass |
| Whole engine in simulation (`python tools/simulate_engine.py`, `docs/SIMULATION.md`) | all pass |
| Electronics model (every net closed, every pin on exactly one net, GPIOs match the firmware) | OK |

What cannot be verified without hardware: real current draw, motor temperature,
how the flames look. That is what the first-unit bring-up (section 8) and the
48 h burn-in (Phase 5) are for.

---

## 0. V8 differences (read this first for the stock-car V8)

The electronics are the V10's. What changes for the V8:

* **LEDs per bank are one chained run on one data pin**: the head strip
  (12 LEDs, 3 over every bore, in the deck groove) and then the plug-boot
  strip (11 LEDs in the outboard-face groove under the flange plate; LEDs 1,
  4, 7, 10 from the rear sit under the four boots, the other 7 stay dark).
  Join head strip DOUT to boot strip DIN with a 60 mm 3-wire lead down the
  rear end of the head. `engine_geometry.h` is generated with
  `LEDS_PER_STRIP = 23`, `HEAD_LEDS = 12`; pixel map pos 3 = boot, 255 = dark.
* Strip lengths: cut 2 x 12 and 2 x 11 LEDs (0.8 m of 60/m strip per engine).
* **Firing order** comes from `FIRING_ORDER` in `config_v8.py` (1-8-7-3-6-5-4-2);
  `tools/check_firmware.py` proves each cylinder's LED fires at its CAD TDC.
* **Controls** (jack, rocker, pot, start) sit in the stand's front-right
  plinth, not in the base: 4 leads run in the underside channel of the stand
  plate into the pan (`docs/V8_STAND_CONTROLS.md`). The board sits on the pan's
  floor panel, components up; the hall sensor stays in the crankcase floor
  pocket with its leads straight down into the pan.
* Power budget: 24 head LEDs + 8 boot LEDs = 32 lit pixels (V10: 30), same cap.

## 1. Controller choice: ESP32, not an Arduino Nano

**Correction:** an earlier message in this project said an Arduino Nano would be
enough. It is not, for this engine:

* 30 WS2812B LEDs take about 0.9 ms to update. On a Nano (ATmega328P) the LED
  library has to switch interrupts **off** for that whole time, at up to 200
  updates per second.
* At 120 engine RPM the motor needs 19,200 step pulses per second (one every
  52 us). With interrupts off for 0.9 ms the Nano drops or delays ~17 pulses
  per LED update: audible jerks, and the LED timing drifts away from the pistons.
* The Nano has 2 kB of RAM and no hardware step counter.

The **ESP32** makes the step pulses in hardware (MCPWM), sends the LED data in
hardware (RMT), and counts every step pulse in hardware (PCNT) - that counter
*is* the crank angle the LEDs are timed from. It has two cores, 320 kB RAM,
a hardware UART for the TMC2209 and non-volatile storage for settings and the
run-hour counter. Board: **Espressif ESP32-DevKitC-32E** (ESP32-WROOM-32E,
38 pins). It costs about the same as a genuine Nano.

## 2. System overview

![wiring overview](img/wiring_overview.png)

* **Power:** 12 V 2 A desktop adapter -> panel jack -> illuminated rocker ->
  controller board (2 A resettable fuse, reverse-polarity diode, 18 V TVS,
  220 uF bulk capacitor). A Pololu D24V22F5 makes 5 V for the LEDs and the ESP32.
* **Motor:** NEMA17 (17HS4401S, 1.7 A rated) on a TMC2209 in StealthChop,
  run at 0.4 A RMS (24 % of rating) and about 0.15 A when holding (only for
  2 seconds after a stop; then the motor is off, friction holds the crank). It
  stays cool: about 0.5 W of heat, and it is mounted on its own printed ASA
  bulkhead in the base, away from the engine (thermal isolation).
* **Crank sensing:** one 6 x 3 mm magnet in each end web (both webs are the
  same part - fit a magnet in both, only the rear one is read). A DRV5033
  omnipolar hall switch lies face-up in a pocket under the crankcase floor,
  below the rear web. Magnet polarity does not matter.
* **LEDs:** one WS2812B strip per bank (15 LEDs, 3 over every bore), lying in
  the groove in the cylinder head's deck face, LEDs pointing into the bores.
* **Controls (rear panel):** 12 V jack, illuminated power rocker, speed knob
  (10 k pot), START button with a ring LED.

## 3. Electronics parts (per engine)

Prices are typical 2026 single-quantity / 50-unit prices in USD; the full
BOM with every part is in `docs/BOM.md`.

| # | Part | Exact part / search term | Qty | Each (x1) | Each (x50) |
|---|---|---|---|---|---|
| E1 | Controller | Espressif **ESP32-DevKitC-32E** (WROOM-32E, 38 pin) | 1 | 10.00 | 9.00 |
| E2 | Stepper driver | **BIGTREETECH TMC2209 V1.3** (UART capable, 0.11 ohm sense) | 1 | 6.00 | 4.50 |
| E3 | 5 V regulator | **Pololu D24V22F5** (5 V 2.5 A, fixed output - no trimmer to mis-set) | 1 | 11.00 | 9.50 |
| E4 | Level shifter | TI **SN74AHCT125N** (DIP-14) + DIP-14 socket | 1 | 0.90 | 0.60 |
| E5 | Hall switch | TI **DRV5033AJQLPG** (TO-92, omnipolar, 2.5-38 V, open drain) | 1 | 0.80 | 0.60 |
| E6 | Power supply | Mean Well **GST25A12-P1J** (12 V 2.08 A, 5.5/2.1 mm, centre +) + IEC C13 cord for the customer's country | 1 | 17.00 | 14.00 |
| E7 | DC jack | 5.5 x 2.1 mm panel jack, 11 mm thread, nut | 1 | 1.50 | 0.80 |
| E8 | Power switch | Round illuminated rocker, 20 mm (KCD1 round, 3 pin, 12 V lamp) | 1 | 1.50 | 0.90 |
| E9 | START button | 16 mm stainless momentary, 1NO, **12 V** ring LED | 1 | 3.50 | 2.50 |
| E10 | Speed knob | 10 k linear pot, 16 mm body, M7 bushing, 6 mm shaft + 20 mm aluminium knob | 1 | 3.50 | 2.50 |
| E11 | Motor | StepperOnline **17HS4401S** (1.7 A, 40 Ncm, 40 mm) | 1 | 12.00 | 10.00 |
| E12 | LED strip | BTF-LIGHTING **WS2812B 60 LED/m, black PCB, IP30, 5 V** (cut 2 x 15 LEDs) | 0.5 m | 2.00 | 1.60 |
| E13 | Board | 70 x 90 mm double-sided FR4 prototype board | 1 | 0.80 | 0.40 |
| E14 | Connectors | JST XH 2.54 mm: headers 2/3/3/3/3/4/4 pin + housings + pre-crimped leads | 1 set | 3.00 | 2.00 |
| E15 | Small parts | F1 RXEF200, D1 1N5822, D2 P6KE18A, D3 1N5817, C1 220 uF 35 V, C2 470 uF 16 V, C3/C5 100 nF, C4 10 nF, R1/R7 1 k, R3/R6 10 k, R4/R5 330, R8 100 k, Q1 2N3904, female headers | 1 set | 3.50 | 2.00 |
| E16 | Wire + sleeving | silicone 20/22/24/26 AWG (LED leads 24 AWG), 6 mm black braided sleeve, heat-shrink, 4.8 mm insulated spade terminals | 1 set | 3.00 | 2.00 |
| E17 | Cable ties | 100 mm, small (harness strain relief) | 12 | 0.24 | 0.12 |

The 2 hall magnets (one per crank end web) are the same 6 x 3 mm N52 discs as the
cover magnets and are counted in BOM item H7.
| | **Electronics total** | | | **~80** | **~63** |

Buy the motor, driver, ESP32 boards and LED strip for all 50 units from one
batch each: the motor cable colours, driver pinout and strip pitch are then
identical on every unit.

## 4. Controller board

![controller schematic](img/controller_schematic.png)

![board layout](img/controller_board_layout.png)

The full pin-by-pin tables (ESP32 pins, TMC2209 header pins, every board
connector, every harness wire, the netlist) are in
[`ELECTRONICS_TABLES.md`](ELECTRONICS_TABLES.md) and `ELECTRONICS_NETLIST.csv`.

### Build order (one board, ~60 min)

1. Solder the DIP-14 socket, the 2 x 19, 2 x 8 and 1 x 5 female headers - **with
   the ESP32, TMC2209 and Pololu plugged in**, so the spacing is automatically
   right (ESP32 boards come with slightly different row spacings).
2. Solder the seven JST XH headers along one edge, latch side facing outwards,
   pin 1 at the left as in the layout drawing. Write the connector names next
   to them with a fine paint pen.
3. Fit the small parts. Polarised parts: C1 / C2 stripe = minus, D1 / D3 / D2
   band = cathode (towards V12 / V5_MCU / V12), Q1 flat face as drawn.
4. Wire the power nets first with 20 AWG (12V_IN, 12V_F, V12, GND), then V5 and
   V5_MCU with 22 AWG, then the signals with 26-30 AWG. Work through the netlist
   in `ELECTRONICS_TABLES.md` and tick each net off.
5. **Before plugging any module in:** with a multimeter, check there is no short
   between V12, V5, V3 and GND, and continuity of every net (tick list).
6. Power from a bench supply set to **12 V, 0.3 A limit**, modules out: V12 =
   11.4-11.7 V (after D1), nothing gets warm. Plug in U2: V5 = 4.9-5.1 V.
   Plug in U1 and U4: V3 = 3.25-3.35 V at J3-1. Then plug in U3 (the TMC2209):
   still under 0.15 A with the motor unplugged.

### Mounting

The board hangs components-down from the four standoffs under the top skin of
the rear base half (M3 x 8 into heat-set inserts; drill the board's corner holes
to 3.2 mm if they are smaller). The connector edge faces the rear panel.

## 5. Harnesses

Every harness, wire colour, gauge and cut length is listed in
[`ELECTRONICS_TABLES.md`](ELECTRONICS_TABLES.md#harnesses). Key points:

* **Motor (W2):** coil A = J2 pins 1-2, coil B = pins 3-4. Before plugging in,
  measure: J2-1 to J2-2 and J2-3 to J2-4 about 1.5 ohm each, J2-1 to J2-3 open.
  A wrong pairing makes the motor buzz without turning - nothing breaks.
  Never plug or unplug the motor with the power on (it can kill the driver).
* **Hall sensor (W3), V8:** keep the sensor's legs **full length** and solder the three wires at
  the **leg ends**, heat-shrink on each joint, the first 8 mm of each leg (from the body) left bare. The sensor lies
  **flat face up** in the pocket under the **rear** of the crankcase floor; its legs bend down through
  a 4 x 2 mm slot through the 4 mm pan skin, so the joints must sit below the slot (corrected 2026-12-07: the
  old "2 mm from the body" was for the V10 base and would not pass the V8 slot). Steps:
  `docs/MAKING_LEADS.md`.
* **LED strips (W4, W5):** cut 15 LEDs (on the cut marks; no factory solder
  joint inside a piece). Solder the lead to the **DIN** end (arrows on the
  strip point away from it), wires straight off the end, short heat-shrink
  over the joints only. The lead end goes to the **rear** of the engine in both
  heads. Stick the strip centred into the deck groove (about 3.5 mm free at each
  end), LEDs facing out of the groove; the lead turns in the deeper pocket at
  the groove's rear end and runs along it to the valley side. Each lead runs down the rear of the V, into the
  rear end cover through its notch, through the harness hole into the base.
  Sleeve both leads together in 6 mm braided sleeve from the V to the base.
* **Strain relief:** every harness is tied to the cable-tie anchors in the base
  within 30 mm of the board, so no pull ever reaches a connector or a joint.
  Panel parts use insulated 4.8 mm spade terminals (rocker) or soldered joints
  with heat-shrink (jack, button, pot).

## 5b. The custom PCB (later)

(Sound: not part of the design - final decision.)

* **Custom PCB:** engines 1-2 use the hand-built perfboard described above.
  The board outline, standoff pattern (`PCB` in config.py) and the 7 connector
  positions are the specification for the later PCB, so the base does not
  change when the PCB arrives.

## 6. Power budget

| Load | Typical | Maximum |
|---|---|---|
| Motor (from 12 V, StealthChop, 0.4 A RMS in the coils) | 0.15 A | 0.35 A (over 1 A for a moment in a jam) |
| 5 V rail via the regulator (ESP32 0.1 A, 30 LEDs capped at 170/255 brightness, 74AHCT125) | 0.15 A at 12 V | 0.45 A at 12 V |
| START ring LED + rocker lamp | 0.03 A | 0.03 A |
| **Total from the adapter** | **~0.35 A** | **~0.85 A** of 2.08 A |

## 7. Firmware

Source: `firmware/v10_engine/` (`main.cpp`, `config.h`, `engine_logic.h`,
generated `engine_geometry.h`). Library and core versions are pinned - use
exactly these:

**Arduino IDE 2.x:** Boards Manager -> "esp32 by Espressif Systems" version
**2.0.17**. Library Manager -> FastAccelStepper **1.3.4**, TMCStepper **0.7.3**,
Adafruit NeoPixel **1.15.5**. Open `firmware/v10_engine/v10_engine.ino`,
board "ESP32 Dev Module", upload.

**PlatformIO:** `cd firmware && pio run -t upload` (versions pinned in
`platformio.ini`).

Step by step for the first unit (Windows, VS Code): `docs/FIRMWARE_INSTALL.md`. Leads and
bench bring-up for the rev A board: `docs/WIRING_GUIDE.md`.

Flash with the 12 V supply **off** (the ESP32 runs from USB; D3 keeps USB power
out of the LED strips). The firmware is the same for all 50 units; per-unit
settings (motor direction, timing trim, auto-sleep, run hours) live in the
ESP32's flash and survive re-flashing.

### What it does (firmware 1.4.0)

| Mode | How you get there | What happens |
|---|---|---|
| Ready | power on / after a stop / after homing | stands still, motor off (2 s after a stop), START ring breathes. Nothing ever moves by itself after a power cut |
| Run | START (short press) | soft start (jerk-free S-ramp, 15 RPM/s), knob sets 20-120 RPM. The crank's position comes from the first magnet pass, within one turn |
| Idle | knob at the bottom, or 5 min with no one touching it | 20 RPM |
| Stopping | START (short press) while running | soft stop, ring dimmer. START again = runs on |
| Sleep | START held 2 s, or 15 min without interaction (also from Ready), or 2 h after the last START | motor off, ring breathes very dimly. START wakes it and runs it |
| Homing | after a fault, or the console command `home` | turns at 15 RPM until the hall magnet passes, then parks cylinder 1 at TDC. START pressed meanwhile = run as soon as it is parked |
| Fault | detected problem | motor stopped and switched off, the ring flashes the code. START clears it (not in the first 1.5 s) and re-homes |
| Service | hold START 3 to 10 s while switching on | homes and parks: piston 1 must be at the very top. Ring 1 s on, 1 s off. START leaves it, or 2 minutes |
| Burn-in | hold START while switching on **with the knob at maximum**, or type `burnin 48` | 48 h profile (`docs/BURN_IN.md`), logs a CSV line per minute on USB, ends with the ring steady on (pass) or the fault code |
| Update | hold START 10 s while switching on, or type `update` | motor off, WiFi on (`docs/FIRMWARE_INSTALL.md`) |

### Fault codes (flashes of the START ring)

| Flashes | Meaning | First thing to check |
|---|---|---|
| 1 | no magnet within one turn after a start | does the crank turn freely by hand (power off)? belt on? motor plug in? Only then: magnet in the rear end web, sensor face up, J3 plugged in |
| 2 | lost steps: magnet more than 8 deg from where the step count says, or 1.5 deg and more on turn after turn | belt tension, something rubbing, a tight spot, motor current |
| 3 | the magnet stopped coming round while running (15 deg overdue) | jam, broken/loose belt, loose pulley grub screw |
| 4 | stepper driver not answering / over-temperature / short | 12 V there when the ESP32 started? (USB first: press START.) W2 shorted? driver seated? |
| 5 | supply problem (driver saw undervoltage or a reset) | adapter, jack, rocker contacts |
| 6 | START button down since power-on | stuck button, its two wires touching |

### USB serial console (115200 baud)

`status`, `run <rpm>`, `stop`, `sleep`, `burnin <hours>`, `dir` (flip motor
direction), `trim <deg>` (timing trim, default 0), `current <mA>` (280 to 900),
`autosleep <min>` (0 = never), `inputs` (wiring check), `version`; with the engine
stopped also `home`, `wake`, `clear`. All of them: `docs/FIRMWARE_INSTALL.md`.
`status` also shows the run-hour counter and the lifetime fault count, which the
maintenance schedule uses.

From firmware 1.3.0: `update` (WiFi on for a firmware upload from a browser; the motor is off),
`exit`, `otapass <password>` (the update password), `wifi`, `wifi name`, `wifi key`, `wifi clear`.
**WiFi is off in every other mode.** How to use it: `docs/FIRMWARE_INSTALL.md`, "Update over WiFi".
The knob is the only analog input and sits on GPIO 32 (ADC1), which keeps working with WiFi on;
the pins that share the ESP32's second converter (13, 14, 25, 26, 27) are used as digital pins only.

### How the LEDs stay exactly in time

The ESP32's pulse counter counts every STEP pulse and wraps every 19,200 steps
(one 720 deg four-stroke cycle at 16 microsteps and 3:1). That count is the
crank angle. Once per revolution the hall magnet re-checks it: the magnet
centre is taken halfway between the sensor's switch-on and switch-off edges,
so sensor sensitivity and air gap do not matter. Differences up to 8 deg are
corrected silently, but not over and over: 1.5 deg or more on 5 turns in a row,
or more than 8 deg once, means the motor lost steps (fault 2). A magnet that is 15 deg
overdue means a jam or stall (fault 3). Nothing drifts, even after days of running.

## 8. First power-on of a finished engine (bring-up)

Do this on the first unit, then on every unit as part of the QC checklist.

1. Bottom panels off, 12 V adapter **not** plugged in. Check the W2 coil
   resistances (section 5).
2. Plug USB in only, open the serial console: you get the version banner and
   fault 4 (driver not powered) - correct, the TMC2209 needs 12 V.
3. Plug in 12 V too, rocker on. Nothing moves; the ring still flashes 4,
   because the ESP32 started before the 12 V came. Type `home`: the engine turns
   slowly, stops, and the START ring breathes. Fault 1 instead -> does the crank
   turn freely? Then magnet/sensor.
4. Look from the front: the crank must have turned **clockwise**. If it turned
   anticlockwise, type `dir` (the direction flips and is saved), then `home` again.
5. Parked, cylinder 1's piston must be exactly at the top.
6. Normal start, run through the speed range, check it is quiet and smooth,
   then run the 48 h burn-in (Phase 5).
