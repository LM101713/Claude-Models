# Bear Cup Car Adapter

![hero](renders/01_hero.png)

A car cup-holder adapter for the **20 oz (591 ml) glass bear cold cup with the beanie lid**. A
bear-shaped sleeve holds the bottom of the cup, and a round post drops into an ordinary car cup
holder. This is an original model. It is built from scratch to the same idea as the adapters sold
for this cup, sized from a photo of one, and carries no logos.

| | |
|---|---|
| ![top](renders/02_top.png) | ![front](renders/03_front.png) |

## Files

| File | What it is |
|---|---|
| `models/3mf/BCA_Adapter_post66mm_M.3mf` | **The adapter. Start here** (66 mm post, fits most cars) |
| `models/3mf/BCA_Adapter_post63mm_S.3mf` | Same, 63 mm post, for narrow holders |
| `models/3mf/BCA_Adapter_post70mm_L.3mf` | Same, 70 mm post, for wide holders |
| `models/3mf/BCA_FitTest_all_rings.3mf` | Fit test: a 6 mm slice of the sleeve plus a slice of each post size (~40 g, ~35 min) |
| `models/stl/` | The same parts as STL |
| `models/BCA_validation.json` | Every size and check the script measured |

## Sizes

| | mm |
|---|---|
| Sleeve outside | 114 wide × 110 front to back |
| Pocket (inside) | 108 × 104 at the widest lobes, 45 deep |
| Post | 66 mm at the top (S 63, L 70), 1° taper, 45 mm straight |
| Overall height | ~115 |
| Drain hole | 6 mm through the middle, so condensation runs out into the car's holder |

## How it was sized

Starbucks doesn't publish the cup's measurements. What's out there:

- Overall size of the beanie version: about 10 cm wide × 21 cm tall (Amazon UK listing). The widest
  point is the head and ears.
- The "Summer" version (same glass, different hat) is listed at 11.4 cm wide. The hat accounts for
  the extra width.
- Nobody lists the base shape or the front-to-back depth.

Scaling the sold adapter's photo to the 10 cm width gives a 66 mm post (a standard car-holder size,
which supports that scale), a ~113 mm wide sleeve, and a lower body about 95 mm wide. From the
591 ml capacity, the body should be about 80–88 mm front to back. The pocket clears a 98 × 88 mm
body by at least 1.7 mm everywhere, so the cup will fit even if those estimates run large. If the
real cup runs smaller, it will sit a little loose (the sold one looks loose too).

## Print it (Bambu Lab, PLA or PETG)

1. **Print the fit test first** (`BCA_FitTest_all_rings.3mf`). Slide the bear-shaped ring over the
   bottom of the cup. It should go on without force. Try the post rings in the car and keep the one
   that drops in with the least wobble.
2. Print the matching adapter **upright as exported, with no supports**. The underside of the sleeve
   is a 45° skirt instead of a flat ledge, so nothing needs support.
3. Suggested settings: 0.2 mm layers, 3 walls, 15% gyroid infill, PLA or silk PLA. It uses about
   145 g (estimate; the slicer gives the real number) and takes roughly 3–4 h.
4. Use PETG if it will sit in a hot car all summer. PLA can soften on a dashboard in direct sun.

## Change the size

Every dimension is in `PARAMS` at the top of `bear_cup_adapter.py`. Change a number and run:

```
pip install -r requirements.txt
python bear_cup_adapter.py      # rebuilds every file and re-runs every check
```

If you trace the cup's base on paper and measure it, the lobe sizes (`hip_*`, `back_*`, `foot_*`)
and `cup_base_w` / `cup_base_d` can be set to the real numbers for a snug fit.

Renders: `cd render && npm install && node render.mjs ../models/stl/BCA_Adapter_post66mm_M.stl out.png --view hero`

## Checks (all pass)

The script checks each size for: one closed solid; no overhang past 45° (so no supports); fits the
bed; and STL and 3MF files re-read from disk. For the shape, it checks clearance to a 98 × 88 mm
cup body and that the wall is at least 2.8 mm. Status: checked in CAD only, not printed yet.
