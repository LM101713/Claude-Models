# Job 3: wire leads (harnesses)

Make the 6 leads that connect the parts to the controller board. Full pictures: `docs/WIRING_GUIDE.md`.
(Lengths changed 2026-12-28: the old ones did not reach.)

**You need:** iron (650 °F), solder, heat-shrink, flush cutters, wire stripper, JST XH leads
(2, 2, 3, 3, 4, 4 pin), silicone wire, meter, the engine's motor, hall sensor, knob, START button + socket.

**Always:** heat-shrink on the wire **before** soldering. Strip 5 mm. Pin 1 = the wire that lands
on the board's pin 1 (marked). **Mark the pin 1 wire with a marker before cutting anything.**

| Lead | Pins | Length | Pin 1 / 2 / 3 / 4 go to |
|---|---|---|---|
| **Power** | 2 | **450 mm** | 1: switch tab, 2: jack sleeve (-). Second red wire: other switch tab -> jack centre pin (+) |
| **Motor** | 4 | 350 mm | black / green / red / blue motor wires |
| **Hall** | 3 | **300 mm** | sensor legs 1 / 2 / 3 (flat face toward you, legs down, left to right). Don't cut the legs. Max 3 s per leg. |
| **Knob** | 3 | **450 mm** | RIGHT / MIDDLE / LEFT leg (shaft toward you, legs down) |
| **START** | 4 | **450 mm** with the socket's own wires (so 280 mm of lead) | socket wires blue / green / red / black. Yellow: cut short, heat-shrink the end |
| **Body ground** | 2 | **450 mm** | both pins are ground: one wire to the knob, one to the START button. Strip 10 mm, clamp the bare end under that part's nut |

Every joint gets its own heat-shrink. No bare metal showing anywhere.

## Check with the meter, beep setting (job done when)
- [ ] **Motor:** pins 1+2 beep, 3+4 beep, 1+3 do **not** beep.
- [ ] **Power:** switch ON: plug pin 1 beeps with the jack centre pin; pin 2 beeps with the jack sleeve; pins 1+2 do **not** beep.
- [ ] **Knob:** pin 1 to pin 3 reads about **10 kΩ** (ohms setting); turning the knob changes pin 2.
- [ ] **START:** pins 1+2 beep only while the button is pressed.
- [ ] **Hall:** no two pins beep together.
- [ ] **Body ground:** both pins beep with each other **and** with the metal bodies of the knob and the button.
- [ ] Each lead tagged with its name, in the engine's box. Initials + date.
