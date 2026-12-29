# Per-unit QC record

Print one copy per engine (or copy into a spreadsheet). Every box ticked, every
value written, signed - or the unit does not ship.

```
Serial no. ______    Build date ______    Builder ______    Firmware ______
```

## 1. Parts in (from the kit)

| Check | OK |
|---|---|
| All printed parts present, ASA, colour batch noted: ______ | [ ] |
| Flatness: crankcase, banks, heads, pan, stand plate rock-free on a flat surface | [ ] |
| No visible print or paint defects on show faces (heads, banks, headers, valve covers, intake, pan) | [ ] |
| Machined parts M01 x4, M02F + M02R, M03 x8, M04 x1, M06 x8 present, deburred | [ ] |
| M01 journals measure 5.988-5.996 mm (sample 1 per batch) | [ ] |
| M06 rings 0.75 +/-0.02 thick, OD <= 7.5, burr-free (sample 1 per batch) | [ ] |

## 2. Sub-assemblies (from ASSEMBLY.md)

| Stage | Check | OK |
|---|---|---|
| A2 | 76 inserts flush/just below, square | [ ] |
| A3 | 44 magnets in, **glued**, polarity right (every cover snaps on); a steel screwdriver pulls none out | [ ] |
| A4 | 10 bearings + 24 bushings in, all turn/slide freely; 8 piston pin holes reamed | [ ] |
| A5 | 8 wrist pins centred (12.0 +/- 0.3 mm both sides), 16 lock screws in | [ ] |
| B | crank: 06-90, 07-180, 08-270 from the front; 14 screws striped; turns true (< 0.2 mm) and free | [ ] |
| C | crank in case, beam + end plates on, turns free, hall leads free | [ ] |
| D | banks, rails, heads on; 2 hand turns: smooth, silent, no piston touches a bore | [ ] |
| E | headers, boots, valve covers, oil caps, intake, front parts, bellhousing fitted; all magnets hold | [ ] |
| F | belt centred, tension 3 mm / 2 N, end float gone | [ ] |
| G | all 5 plugs latched (6 on rev B), leads tied, motor coil check 1.2-1.8 ohm | [ ] |

## 3. Electrical and functional

| Check | Value | OK |
|---|---|---|
| Supply current, Ready mode (adapter meter) | ______ A (< 0.25) | [ ] |
| Supply current, 120 RPM | ______ A (< 0.6) | [ ] |
| Switched on: nothing moves, the ring breathes | | [ ] |
| `home` on the console: parks with piston 1 (front, bank B = right seen from the front) at TDC | | [ ] |
| Rotation clockwise seen from the front | | [ ] |
| `inputs` test: hall, knob 0-100 %, START (`docs/WIRING_GUIDE.md` Test 1) | | [ ] |
| Knob: bottom = idle (20 RPM), top = 120 RPM, smooth in between | | [ ] |
| START: soft start, soft stop; long press = sleep; START wakes it | | [ ] |
| Update password set (`otapass`, 8+ characters, different on every engine) and written here: ________________ | | [ ] |
| Update mode: START held 10 s at power-on -> ring on with 2 blinks-off, network `V8-ENGINE-xxxx` visible; START leaves it | | [ ] |
| Fault test: adapter out, unplug J3 (hall), adapter in, START -> turns about 5 s, then **1 flash**. Adapter out, J3 back in: runs again. (Never pull a plug with 12 V on.) | | [ ] |
| Noise at 120 RPM, 30 cm | ______ dBA (target < 40) | [ ] |

## 4. Burn-in (BURN_IN.md)

| Check | Value | OK |
|---|---|---|
| Burn-in log file | ________________ | |
| Result PASSED, no FAULT lines | | [ ] |
| Worst sync error | ______ deg (< 2.0) | [ ] |
| Motor case temperature after 120 RPM segment | ______ C (< 50) | [ ] |
| Torque stripes intact, no wear dust, belt OK | | [ ] |
| Run hours / lifetime faults (`status`) | ______ h / ______ | |

## 5. Final

| Check | OK |
|---|---|
| Show faces cleaned (microfibre, no solvent), no fingerprints | [ ] |
| Valve covers, intake lid, front cover, bellhousing seated and aligned | [ ] |
| Auto-sleep left at 15 min (`status`) | [ ] |
| Adapter + correct mains cord for the customer's country, manual, packed in foam | [ ] |
| Serial number inside the pan matches this sheet | [ ] |
| Brass name plate on the walnut base: centred, no scratches | [ ] |

```
QC passed by ______________________   Date ________   Signature ______________
```
