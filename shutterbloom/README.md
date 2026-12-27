# ODD LAYER SB-05 · SHUTTERBLOOM

![Three Shutterbloom tops](renders/01_hero.png)

**A spinning top that only comes alive on camera.** Flick it and your eye sees an orange blur.
Point a phone at it and the video shows petals opening for ever, bats streaming out of a cave,
or eight T. rexes running round an erupting volcano.

There are no electronics, no strobe and no app. It is two printed parts: a **reel** and a
**screw-in foot**. One foot fits every reel.

![Eye on the left, phone on the right](renders/shutterbloom.gif)

*Outside the phone: what your eye sees. Inside it: what 30 fps video sees. Simulated from the
print files.*

> **Status: designed and checked in software only. Nothing has been printed or spun yet.**
> All 20 automated checks pass. What a first print has to show is listed at the end.

## Why it works

Every bat sits **137.5°** (the golden angle) round from the one before it, slightly further out
and slightly later in its wing beat. If the reel turns 137.5° between two video frames, the next
bat lands exactly where the last one was. The camera never sees the same bat twice, but it looks
like one bat flying outwards.

At 30 frames per second that takes **688 rpm**. A top flicked by hand starts faster than that
and slows down, so it passes through the right speed by itself. On the way down it does more
than once:

| Speed at 30 fps | What the video shows |
|---:|---|
| 1112 rpm | everything in reverse: the flower closes, the T. rexes moonwalk |
| **688 rpm** | **the sweet spot: everything flows outwards** |
| 425 rpm | reverse, at double speed |
| 263 rpm | forwards, at triple speed, just before it falls over |

This was measured on the exported STL files, by turning each reel's height map and comparing it
with itself in 0.25° steps. For Bloom and Colony the best match falls on the step nearest the golden
angle, 137.50°. For Extinction it is 135.75°, because the T. rexes set the pace there.

![Match against speed](docs/match_vs_speed.png)

The T. rexes are spaced 45° apart, so they repeat every 135°, not 137.5°. The 2.5° left over is
what makes the herd **move round the volcano** while the lava bombs fly straight out.

## The reels

| | |
|---|---|
| ![Bloom](renders/02_bloom.png) | **Bloom.** 112 overlapping petals that bud at the stem, open, and wither at the rim. One colour. |
| ![Colony](renders/03_colony.png) | **Colony.** 46 bats, a nine-frame wing beat, one cave. Two colours, one filament change. |
| ![Extinction](renders/04_extinction.png) | **Extinction.** Eight T. rexes in a run cycle, and lava bombs from the volcano. Two colours, three changes. |

You can also **draw your own**: open the page in [`web/`](web/), draw a shape, choose how it moves,
and save a printable reel. It uses the same foot.

## Print

| | |
|---|---|
| Parts | 1 reel (Ø72 mm) + 1 foot |
| Material | PLA. Colony and Extinction: about 19 g with the foot. Bloom: about 34 g |
| Settings | 0.4 mm nozzle, 0.2 mm layers, **100 % infill**, no supports |
| Orientation | as exported: reel flat side down, foot thread side down |
| Brim | on the foot |
| Hardware | none |

Infill matters here. Solid plastic is evenly balanced and carries more spin.

**Colours change by height**, so any printer can do it with a pause:

| Reel | Start with | Change to |
|---|---|---|
| Bloom | orange | (none) |
| Colony | orange | charcoal above 3.0 mm |
| Extinction | charcoal | orange above 3.0 mm · charcoal above 3.8 mm · orange above 11.2 mm |

The `.3mf` files already hold each colour band as its own part. I have not opened them in Bambu
Studio, so check the colours there. If they do not come through, use the `.stl` files and add the
changes on the layer slider.

![Foot and socket](renders/05_foot_and_socket.png)

**Assembly:** screw the foot in, a little over half a turn, finger tight. The thread is right-handed, so a clockwise
flick tightens it.

## Film it

1. Set the phone's video to **30 fps**.
2. Use **direct sun**, or a very bright lamp close by. The top turns 4° in a thousandth of a second, so
   the camera needs a short shutter time:

   | Shutter | Smear at the rim | |
   |---:|---:|---|
   | 1/250 s | 9.5 mm | just a blur |
   | 1/1000 s | 2.4 mm | soft, but it moves |
   | 1/2000 s | 1.2 mm | good |
   | 1/4000 s | 0.6 mm | crisp |

   If the video looks smeared, lock 1/2000 s or faster in a camera app with manual control.
3. Snap the stem **clockwise**, seen from above. The other way, everything runs in reverse.
4. Keep filming while it slows down.

Other frame rates work too: 550 rpm at 24 fps, 1375 rpm at 60 fps.

## Files

| Path | What |
|---|---|
| `models/3mf/SB05_*_with_foot.3mf` | One plate per top: reel and foot, in colour bands |
| `models/stl/SB05_Foot.stl` | The foot |
| `models/stl/SB05_Reel_*.stl` | The reels |
| [`models/SB05_validation_report.md`](models/SB05_validation_report.md) | Every check, with its numbers |
| `web/` | The interactive page and the reel maker (serve the folder, then open it) |
| [`MAKERWORLD_LISTING.md`](MAKERWORLD_LISTING.md) | Draft listing, held until a real print works |

```
pip install -r requirements.txt
python shutterbloom.py              # build, export, re-read from disk, check
python shutterbloom.py --web        # also the meshes the page loads
python shutterbloom.py --render     # also the stills (pip install bpy)
```

## What the first print has to prove

Print **Colony** first. It is the quickest useful test, and the easiest to read on video.

| Question | Good | If not |
|---|---|---|
| Does the foot screw in by hand? | turns freely, then seats without wobble | raise `THR_CLR` from 0.22 to 0.30 |
| Does it reach 688 rpm? | the video comes alive after the flick | film at 24 fps, which needs only 550 rpm |
| How long does it spin? | 30 s or more | smooth the tip with fine sandpaper |
| Are the smallest bats clean? | separate dots with wings near the cave | use a slower first figure layer |
| Is the light enough? | crisp edges in one frozen frame | more light, or a faster shutter |

Spin times in the validation report are a hand-calculation estimate (about 40 s from 1200 rpm),
and so is the idea that a finger flick reaches 700 to 1200 rpm at this size.

## Credit

The principle of animating a golden-angle sculpture with a strobe or a camera comes from **John
Edmark's** [Blooms](https://vimeo.com/116582567). These reels, the hand-flicked version that slows
through the right speed, and the generator are original work. Say so in any listing.
