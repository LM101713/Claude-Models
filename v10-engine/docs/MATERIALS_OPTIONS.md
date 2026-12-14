# Material options for the 50 engines (2026-12-14)

**Not decided yet.** Pick after a side-by-side test (`docs/ENGINE1_TODO.md`: print the valve-cover test
`NEXT_F2t_...` in the candidates, raw and painted).

## Costs (filament only)

Same parts, same volume: 2.75 kg of ASA per engine today (`docs/BOM.md`). Heavier materials weigh more
for the same parts. Prices are typical per-kg **estimates, not quotes**. For 50 engines: +8 % for purge,
brims and reprints.

| Material | kg / engine | $ / kg (est.) | $ / engine | kg for 50 | $ for 50 |
|---|---|---|---|---|---|
| ASA (current plan) | 2.75 | 25 | 69 | 148 | 3,712 |
| PETG | 3.26 | 20 | 65 | 176 | 3,525 |
| PCTG | 3.16 | 25 | 79 | 171 | 4,268 |
| ABS | 2.67 | 20 | 53 | 144 | 2,887 |
| High-temp PLA | 3.19 | 30 | 96 | 172 | 5,163 |
| PETG-CF | 3.34 | 35 | 117 | 180 | 6,315 |
| ASA-CF | 2.88 | 40 | 115 | 155 | 6,218 |
| **Mix: ASA-CF outside + PETG inside** | | | **109** | | **5,894** |
| **Mix: PETG-CF outside + PETG inside** | | | **111** | | **5,980** |

"Inside" = crank, rods, pistons, valley beam, end plates (about 0.33 kg ASA-equivalent per engine).

**The cheapest and the dearest differ by about $3,400 for the whole order, about 0.5 % of $625,000.**
Filament cost should not decide this. Looks, heat, and how much painting it saves should.

## The options, best first

1. **ASA-CF outside, PETG inside.** Matte carbon-fiber finish hides layer lines and reads as cast metal,
   so some parts may not need paint at all (painting is the biggest unknown cost: ~300-500 hours for 50).
   Takes heat (~95 °C+). Needs a hardened nozzle (check the H2S / H2C) and the enclosed printers.
   Materials per engine: about **$286** (was $246). Whole order: about **$14,500** (was $12,300).
2. **PETG-CF outside, PETG inside.** Same matte look, no fumes, easier to print. Softens a bit lower
   (~75 °C), still fine for a hot truck. About the same cost as option 1.
3. **ASA, painted (the current plan).** Proven, cheapest of the heat-safe ones. Every outside part
   needs sanding + primer + paint to hide the layer lines.
4. **PETG, painted.** Easiest to print, no fumes, cheapest. Harder to sand than ASA.

**Not recommended:** PLA (softens at ~55 °C: a car or delivery truck in Las Vegas gets hotter),
ABS (ASA is the same but sunlight-proof), high-temp PLA (it shrinks a little when baked, which moves the fits).

**For a few show parts:** resin (SLA, almost no layer lines) or machined aluminium valve covers. Needs a
quote from a service: cost unknown.

## One rule

The moving parts' fits (`fits.py`) were tuned with test prints in PLA / PETG. **Any material change for
the crank, rods or pistons means re-running those test prints first.** That's why "inside" stays PETG.
