# EL-01 EdgeLock: first print on the H2C

**Nothing has been printed yet.** The CAD checks cover geometry, fits, overhangs and the statics.

A print has to confirm five things the CAD can't know:
- the real friction between the printed collar and spine;
- how hard people actually squeeze when fitting it;
- whether real cables snap into the seats;
- whether the jaw prints well without a brim;
- whether a PLA dock creeps under a constant clamp.

**What you need:**
- one plate of PLA, about 65 minutes;
- three tops of different thickness, for example a 15–18 mm shelf or nightstand, a 25 mm desk and something 35–45 mm thick;
- four or five of your own charging cables;
- a luggage scale or kitchen scale, if you have one.

## Print

Load `models/3mf/EL01_EdgeLock_plate.3mf` and use the settings in the README:
- 0.20 mm Standard, 3 walls, 15 % infill;
- supports off, brim Auto, seam Aligned;
- PLA.

| # | Check | Pass if |
|---|---|---|
| 1 | Jaw first layer and bridge | The jaw stays put for the whole print. The bridge over the bore is flat; a little sag on its underside is fine. *If the jaw wobbled or came loose: re-print it with a 3 mm outer brim and note that in the listing profile.* |
| 2 | Seams | No seam bump on the two **flat inside faces of the jaw's bore that face front and back** (the lock faces). If there is one, scrape it off and paint the seam onto an outside face in Bambu Studio. |
| 3 | Measured sizes | Calipers: spine thickness 8.0 (7.9–8.05 is fine), bore 8.5 × 23.0 (8.3–8.55 × 22.65–23.05), seat throats 2.7 / 3.5 / 4.3 / 5.1 (± 0.2). Write the numbers down. |

## Fit and lock

| # | Check | Pass if |
|---|---|---|
| 4 | Assembly | The jaw slides on from the bottom of the spine and clicks past the bump with a firm push. Nothing cracks. Off the desk, the jaw slides freely and drops back onto the bump by itself (expected while friction is below about 0.55). |
| 5 | Fitting, three thicknesses | On each top: let the jaw down, hook the dock on, then squeeze the jaw up from underneath near the spine. It slides up without sticking. When you let go, it stays tight, with no rattle. |
| 6 | Lift-off (the lock) | Pull straight up on the head, hard (2–3 kg if you have a scale). **It must not move.** If it creeps up, the lock is slipping: note the top and the material, and stop here. |
| 7 | Sideways | Push the dock along the edge; with a scale, note the force when it starts to slide. Calculated: about 9–14 N (1–1.4 kg). Under about 5 N would feel loose. Write down what you get. |
| 8 | Release | Press the orange tab down with a thumb. The clamp lets go (calculated 4–16 N) and the dock slides off the edge. |
| 9 | Cables | Put each cable in the seat that fits it. Thin ones lie in the seat; ones near the seat size snap through the throat. Pull each cable back towards the floor: **the plug must stop against the dock** and must not come through. Note any cable that doesn't fit any seat. |

## Overnight

| # | Check | Pass if |
|---|---|---|
| 10 | 24 h hold | Leave it clamped with cables for a day. It is still tight (repeat test 7), and the jaw hasn't moved. |
| 11 | PETG (optional) | Repeat 4–8 with a PETG print, for warm places. |

## Before publishing

- **All of tests 1–9 must pass.**
- Then take the real photos (see the shot list in `MAKERWORLD_LISTING.md`). MakerWorld gives no points to models shown only as renders.
- Save your Bambu Studio settings as the print profile: from the plate you actually printed, using the brim choice from test 1.

**If something fails**, the fixes are one-line changes in `el/params.py`; then run `python edgelock.py` again:

| Problem | Change |
|---|---|
| Jaw too tight on the spine | `C_X` +0.05 |
| Lock slips (test 6) | `X_RIDGE` −2 (longer lever) |
| Fitting sticks | `Z_JAW_BOT` −1 (longer pushing pair) |
| A cable won't snap in | Adjust `THROAT_SNAP` |
