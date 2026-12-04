# V8 display engine: owner's guide and maintenance

This is a **display model**. An electric motor turns it; it doesn't burn fuel and has no
fire inside. The crank, rods and pistons move exactly like a real V8's, in the real firing order.

## Using it

* **Power:** plug the 12 V adapter into the jack on the controls at the front-right of the
  stand and switch the power switch on. The engine turns slowly by itself for a few seconds
  while it finds its position, then stops with cylinder 1 at the top. The START ring
  breathes slowly: ready.
* **Start / stop:** press START. The engine spins up gently. The knob sets the speed, from
  idle (knob fully left, 20 RPM) to 120 RPM (fully right). Press START again for a soft stop.
* **Left alone:** after 5 minutes without anyone touching it, the engine settles to idle.
  After 15 minutes it stops and goes to sleep (motor off, START ring glowing very dimly).
  Press START to wake it. Holding START for 2 seconds sends it to sleep straight away.
* **Look inside:** the valve covers, the intake lid, the front cover and the bellhousing are
  held by magnets. Pull them off straight (no tools); push them back on. They only fit one way.

## Do and don't

* Do keep it indoors, out of direct sun, 10 to 35 °C. The plastic parts handle heat to about
  90 °C, but years of sunlight through a window fade colours.
* Do switch it off before moving it. Carry it by the **wooden base**, never by the exhaust
  pipes, the intake or the covers.
* Don't turn the crank by hand while the power is on. With the power off you may turn it
  gently by the front pulley, always **clockwise** seen from the front.
* Don't put anything into the engine while it runs.
* Don't use solvents, glass cleaner or polish. A dry or slightly damp microfibre cloth is all
  it needs. Canned air for dust.
* Use only the supplied 12 V adapter (12 V, at least 2 A, 5.5 x 2.1 mm plug, centre positive).
  The engine is protected against a reversed plug, but not against a 24 V adapter.

## Maintenance

The controller counts running hours (the maker can read them over USB with the `status` command).

| When | What | How |
|---|---|---|
| Every 500 running hours, or once a year | Oil the 8 piston guide rails | Valve covers off. One drop of light oil (sewing-machine or clock oil) on top of each rail where it enters the head. Run 1 minute at idle, wipe off any extra. **Never grease, never WD-40.** |
| Every 500 h / yearly | Check the belt | Front cover off. The belt must sit centred on both pulleys, with no frayed edges. |
| Every 500 h / yearly | Dust | Canned air around the moving parts, power off. |
| Every 2,000 h | Inspection by the maker | Bearings, bushings and rails checked for play; belt replaced if worn. |

Parts that wear (all replaceable): the GT2 belt, the bronze bushings (3 x 5 x 4 mm), the ball
bearings (608ZZ, 686ZZ). Spares from the maker.

## What the START ring is telling you

| Ring | Means | What to do |
|---|---|---|
| pulsing fast | finding its position | wait a few seconds |
| breathing slowly | ready | press START |
| on, steady | running | |
| glowing very dimly | asleep | press START |
| **1** flash, pause, repeat | the position sensor didn't find the crank | Switch off and on. If it repeats: contact the maker. |
| **2** flashes | the crank slipped | Check nothing touches the moving parts, then press START. If it repeats: belt tension (maker). |
| **3** flashes | the crank didn't turn (jammed or belt off) | Switch off. Look under the front cover and around the pistons, free it, switch on. |
| **4** flashes | motor driver problem | Switch off for a minute, switch on. If it repeats: contact the maker. |
| **5** flashes | the power dipped | Check the adapter and its plug; use the supplied adapter. |
| nothing at all | no power | Is the adapter plugged into the wall and the jack? Is the switch on? |
| on, with short blinks-off | update mode (the maker's software update; the motor is off) | Press START once. The engine restarts normally. |
| ticking noise | a rail needs oil, or a cover isn't pushed home | Oil the rails (above); press the covers home. |

After any fault, pressing START clears it: the engine finds its position again and waits.

## Moving and shipping

Use the original crate and foam. The covers can stay on (magnets). Turn the power off and
unplug the adapter first.
