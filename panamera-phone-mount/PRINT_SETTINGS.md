# Print settings: white ASA, Bambu Lab H3C, 0.4 mm nozzle

Start from the stock **Bambu ASA** filament preset and the **0.20 mm Standard** process, then change only what
is listed. Nothing here has been printed yet. "Bambu" marks a value from Bambu Lab's own pages; the rest is my
starting point.

## Print now: `seam-gauge/seam_gauge_set.3mf`

| Setting | Value | Basis |
|---|---|---|
| Orientation | As supplied, flat, numbers up | Blade thickness is then set by layer count |
| Layer height | **0.20 mm, first layer 0.20 mm. Do not change** | Every blade is a whole number of 0.2 mm layers |
| Walls / infill | 4 walls, 100 % | Blades are solid anyway |
| Supports | Off | No overhangs |
| Brim | **Off** | A brim stub on a blade edge could scratch the trim |
| Ironing | Off | Would change the thickness |
| Nozzle | 260 °C | Middle of Bambu's 240-280 °C |
| Bed | 100 °C, Textured PEI | Bambu: 90-100 °C |
| Chamber | 60 °C | H3C maximum is 65 °C (Bambu) |
| Part cooling | Leave the preset alone | |
| Glue | Thin coat if a corner lifts | Bambu's store page advises glue for ASA |
| Plastic | About 14 g if fully solid | From CAD volume, not from a slicer |

Afterwards let the plate cool before removing the parts, sand any burr off the blade edges, and **measure each
blade with calipers**. Use the measured number, not the printed label.

## Drying (Bambu's drying table for ASA)

| Method | Setting |
|---|---|
| AMS HT or AMS 3H | 80 °C, 8 h |
| AMS 3P with dryer module | 75 °C, 12 h |
| Convection oven | 75-85 °C, 8 h |
| Printer heatbed | 90-100 °C, 12 h |
| AMS 2 Pro | 65 °C, 12 h. Bambu warns this may not dry ASA fully |

ASA gives off styrene while printing. Bambu advises an enclosed printer and a ventilated room.

## Provisional: the mount itself

For planning only. These get finalised with the CAD, once the car has been measured.

| Setting | Clip and arm | Phone cradle |
|---|---|---|
| Layer height | 0.20 mm | 0.16-0.20 mm |
| Walls | 6 | 4 |
| Top / bottom | 5 / 5 | 5 / 5 |
| Infill | 40 % gyroid, or solid through the flexing section | 20 % gyroid |
| Orientation | **On its side, so the clip bends within the layers** | Back down |
| Brim | 5-8 mm outer, trimmed and sanded | 5 mm outer |
| Temperatures | As above | As above |

Orientation is the setting that matters most. Bambu lists ASA impact strength at 41.0 kJ/m² within the layers and
only 4.9 kJ/m² between them, so a clip printed upright could snap at a layer line.

**About white.** White absorbs less sunlight than black, but it can reflect in the windscreen and it does not match the
"matte black or interior-matching" finish in the brief. It is fine for gauges and prototypes. Decide the final colour
against the car's interior.

Sources: [Bambu ASA store page](https://us.store.bambulab.com/products/asa-filament),
[filament guide table](https://wiki.bambulab.com/en/general/filament-guide-material-table),
[drying guide](https://wiki.bambulab.com/en/filament-acc/filament/dry-filament),
[H3C buying guide](https://bambulab.com/en/support/buying-guide/bambu-lab-h3c) (search extract).
