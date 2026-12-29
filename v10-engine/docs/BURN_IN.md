# 48-hour burn-in

Every engine runs 48 hours on the bench before it is packed. The firmware has a
built-in burn-in program, so the only equipment is a shelf, one 12 V adapter per
engine and (recommended) a PC with a powered USB hub for the logs.

## Why 48 h

Most problems of a mechanism like this show up early: a press fit that creeps,
a screw without threadlocker, a belt that was tensioned too hard, a rail with a
burr, a cold solder joint. 48 h at the profile below is about **195,000 crank
revolutions** (roughly 400 h of normal display use at idle), with 48 start/stop
cycles and hundreds of speed changes.

## The profile (repeats every hour)

| Minutes | Crank speed | What it tests |
|---|---|---|
| 0-10 | 120 RPM (maximum) | driver heat, belt, bearings at full speed |
| 10-20 | 20 RPM (minimum) | low-speed smoothness, stick-slip on the rails |
| 20-40 | 20 -> 120 -> 20 RPM sweep | resonances, timing sync through acceleration |
| 40-58 | 70 RPM | steady running |
| 58-60 | stopped | soft stop / soft start, holding current |

The hall magnet checks the crank position on every revolution. Any lost step
over 8 deg, slipping a little on turn after turn, any revolution without a magnet,
any driver error stops the engine, flashes the fault code on the **START ring**
(1 to 5 flashes, pause, repeat) and ends the burn-in as FAILED.

At the end the firmware (1.4.0) still says FAILED if the motor slipped even once
(code 2) or if the crank made fewer turns than the time asks for (code 3). The
smallest slip a stepper can make is 2.4 deg, so the limit is **2.0 deg**.

## Procedure

1. Engine fully assembled (stage H1 of `ASSEMBLY.md` done), on its own adapter,
   on a flat shelf with 10 cm free around it.
2. Start the burn-in, either:
   * **no PC:** hold START while switching on, with the speed knob turned fully
     clockwise; release START when the ring flashes; or
   * **USB console:** type `burnin 48`; or
   * **with logging (recommended):** USB to the hub, then on the PC
     `python tools/burnin_logger.py --start 48` (starts and logs every connected
     engine; one CSV per engine in `burnin_logs/`). Engine #1: use a **right-angle USB plug**, or leave the floor
     panel slid out at the back; a straight plug doesn't fit behind the board.
3. Leave it. Look at the shelf twice a day: every engine running, no ring
   flashing a code. Note anything you hear.
4. At the end each engine stops. **START ring steady on = passed.** The ring
   flashing a number = failed with that fault code (table in `docs/WIRING_GUIDE.md`).
   The result stays on the ring until someone presses START (it doesn't go to sleep).

## Pass criteria (all must be true)

- [ ] Firmware reports `BURN-IN PASSED`, no `FAULT` line in the log.
- [ ] Worst sync error in the log under **2.0 deg** (typical: under 1 deg; 2.4 deg is one slip).
- [ ] Firmware 1.4.0 or newer: older versions can say PASSED without having run, or with an engine that
      slips on every turn.
- [ ] `min_free_heap` column steady (no downward trend over the 48 h).
- [ ] Motor case under **50 C** at the end of a 120 RPM segment (IR thermometer).
- [ ] Quiet at 20, 70 and 120 RPM: no ticking, knocking or squeak (listen with
      the valve covers off, 30 cm away).
- [ ] All torque stripes unbroken; no screw moved.
- [ ] No wear dust (black or bronze powder). Engine #1 (banks with windows): look through the windows and wipe each
      rail with a white cloth: at most a faint grey trace. The 50 (closed banks): only on the first 5 engines, take
      the pan off after the burn-in and look from below with a lamp; after that every tenth engine.
- [ ] Belt: no fraying, still centred, tension as in `ASSEMBLY.md` E4.
- [ ] `inputs` wiring check still passes (hall, knob, START).
- [ ] `status` on the console: record the run hours and fault count on the QC sheet.

## If it fails

Note the fault code and the minute it happened (log), fix the cause
(`MAINTENANCE.md` troubleshooting, `docs/STRESS_TEST.md`), and **restart the full 48 h**.
Two failures on the same unit: strip it down and inspect every sub-assembly
before trying again. Keep every failed log: patterns across units point at
process problems early.

## Capacity planning

48 h per unit + 1 h handling. A shelf of 10 engines turns over every ~2 days:
50 engines = 5 rounds = about 10-11 days of burn-in, overlapping with assembly
(`docs/PRODUCTION_PLAN_50.md`).
