# V8 display engine: owner's guide and maintenance

This is a **display model**. An electric motor turns it; it doesn't burn fuel and has no
fire inside. The crank, rods and pistons move exactly like a real V8's, in the real firing order.

## Using it

* **Power:** plug the 12 V adapter into the jack on the controls at the front-right of the
  stand and switch the power switch on. After a second the START ring breathes slowly: ready.
  Nothing moves until you press START, also after a power cut.
* **Start / stop:** press START. The engine spins up gently. The knob sets the speed, from
  idle (knob fully left, 20 RPM) to 120 RPM (fully right). Press START again for a soft stop:
  the ring goes dimmer while it slows down (up to 8 seconds). Press once more in that time and
  it runs on.
* **Left alone:** after 5 minutes without anyone touching it, the engine settles to idle.
  After 15 minutes it stops and goes to sleep (motor off, START ring glowing very dimly).
  Press START to wake it. Holding START for 2 seconds sends it to sleep straight away.
  Two hours after the last press of START it goes to sleep in any case.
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
| Every 500 running hours, or once a year | Oil the 8 piston guide rails | Nothing has to come off. Between each valve cover and the intake there are **4 small holes**. One drop of light oil (sewing-machine or clock oil, bottle with a needle tip) into each of the 8 holes. Run 1 minute at idle, wipe off any extra. **Never grease, never WD-40.** (Engine #1 has no oil holes: turn each piston to the bottom and put the drop on its rail through the window in the side.) |
| Every 500 h / yearly | Check the belt | Power off. Pull off the pulley set at the front (magnets), then the round damper (straight off the shaft, by hand), then the front cover (magnets). The belt must sit centred on both pulleys, with no frayed edges. Push the damper back on until it stops. |
| Every 500 h / yearly | Dust | Canned air around the moving parts, power off. |
| Every 2,000 h | Inspection by the maker | Bearings, bushings and rails checked for play; belt replaced if worn. |

Parts that wear (all replaceable): the GT2 belt, the bronze bushings (3 x 5 x 4 mm), the ball
bearings (608ZZ, 686ZZ). Spares from the maker.

## What the START ring is telling you

| Ring | Means | What to do |
|---|---|---|
| breathing slowly | ready | press START |
| on, steady | running | |
| on, but dimmer | slowing down | wait, or press START to run on |
| glowing very dimly | asleep | press START |
| pulsing fast | finding its position (after a fault) | wait a few seconds |
| **1** flash or **3** flashes, pause, repeat | the crank didn't come round: something blocks it, or the belt is off | **Switch off.** Look under the front cover and around the pistons and free it. Then turn the front pulley gently clockwise by hand: it must go all the way round. Belt on? Switch on, press START. Don't keep pressing START against a jam: every try pushes on it. If it turns freely by hand and the code still comes back: contact the maker (sensor). |
| **2** flashes | the crank slipped: once a lot, or a little on every turn | Check nothing touches the moving parts, then press START. If it repeats: contact the maker (belt tension, tight spot). |
| **4** flashes | motor driver problem | Switch off for a minute, switch on, press START. If it repeats: contact the maker. |
| **5** flashes | the power dipped | Check the adapter and its plug; use the supplied adapter. Press START. |
| **6** flashes | the START button is stuck in | Switch off, press the button a few times until it springs back, switch on. If it repeats: contact the maker. |
| nothing at all | no power | Is the adapter plugged into the wall and the jack? Is the switch on? |
| on, with short blinks-off | update mode (the maker's software update; the motor is off) | Press START once. The engine restarts normally. |
| one second on, one second off | service mode (START was held while switching on) | Press START once: ready. It also ends by itself after 2 minutes. |
| ticking noise | a rail needs oil, or a cover isn't pushed home | Oil the rails (above); press the covers home. |

After any fault, pressing START clears it (not in the first 2 seconds, so the code can be seen):
the engine finds its position again and waits. Press START once more to run it.

## Moving and shipping

Use the original crate and foam. Turn the power off and unplug the adapter first. **Lift the intake off first** (nothing holds it
down) and pack it by itself. Never lay the engine on its side.
