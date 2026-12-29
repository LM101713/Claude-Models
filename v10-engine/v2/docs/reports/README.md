# Reports of the hunt round (2026-12-29)

For Claude, not for the bench. What three hunters found in the v2 design, and their second look after the fixes. Short version: D131 in `docs/DECISIONS.md`.

- `hunt_builder.json`: a builder's hands. `hunt_strength.json`: loads, heat, shipping (`recheck_after_fix` = second look).
  `hunt_printer.json`: printing and tolerances; `hunt_printer_recheck.txt` = second look.
- `scripts/`: the sums they used (Monte Carlo of the fits, hole sizes in the tool paths, clamp force after heat). Not maintained; paths that
  start with `<scratch>` were a temporary folder.
