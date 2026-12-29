# v2: what to print

Made by `v2/tools/plates2.py` from the part list. Don't edit it by hand. Times are slicer estimates: the real print can be 20 % shorter or longer.
**Nothing here is proven yet.** Print the test kits first (`TEST_KIT.md`). The engine plates come after that.

Every ASA roll needs its own **shrinkage number** in Bambu Studio (filament settings, Shrinkage XY): measure gauge **T0** first.
Block, both banks and both heads of one engine: **same roll, same printer**.

## Test kits

| Plate | Parts | Material | Layer (mm) | Walls / infill | Brim | Good to know |
|---|---|---|---|---|---|---|
| K1a | 1 x **09U** rod (without its cap) | ASA | 0.12 | 4 / 40 % | no brim | flute side up; colour the 2 joint faces with a red felt pen: a red line in the engine = the cap is not home; never glue the small bushing, it has to find its own angle (too loose: the next step of ladder T16) |
|  | 1 x **09C** rod cap | ASA | 0.12 | 4 / 40 % | Outer brim only, 3 mm width, 0.2 mm brim-object gap | arrow side up |
|  | 1 x **T16** ladder: thread holes for M2.5, bushing seats, and a big end to try cap, lip and ears | ASA | 0.12 | 4 / 40 % | no brim | numbers up; test print only, print it with one cap 09C before the rods |
| K1b | 1 x **10** piston | ASA | 0.16 | 4 / 25 % | no brim | crown down; 0.16 mm layers (seat heights are on them) |
|  | 1 x **10K** keeper: holds wrist pin and lug bushings | ASA | 0.16 | 4 / 100 % | no brim | flat side down; solid (100 % infill), it is a spring |
|  | 1 x **T15A** joint test: land + front socket | ASA | 0.16 | 5 / 40 % | no brim | writing up; print this and T15B before a whole crank; slicer: scarf seam on [1] [2] [3] |
|  | 1 x **T15B** joint test: flat face + thick socket | ASA | 0.16 | 5 / 40 % | no brim | writing up |
| K1c | 1 x **P1B** printed crankpin (first trial only, steel M01B in the real engines) | PETG | 0.16 | 4 / 100 % | Outer brim only, 3 mm width, 0.2 mm brim-object gap | lies on its flat; same printer and roll as engine #1's size 5 pins |
|  | 2 x **P6B** printed pin spacer (first trial only, steel M06B in the real engines) | PETG | 0.16 | 4 / 100 % | no brim | 6 = 2 spare, they are tiny |
| K2a | 1 x **T0** shrink gauge: an L with two 216.5 mm arms | ASA | 0.2 | 4 / 15 % | Outer brim only, 5 mm width, 0.2 mm brim-object gap | one for every new roll; measure both arms the next day with a 300 mm caliper |
| K2b | 1 x **01T** front 47 mm of the block, to test every new fit first | ASA | 0.2 | 4 / 15 % | no brim | print before the first whole block; not in the engine |
|  | 1 x **03T** end of a bank with bore 1, for the one-cylinder test engine | ASA | 0.2 | 4 / 15 % | no brim | deck on the bed; sits on the side B of the block slice 01T |
|  | 1 x **30T** lowest 9 mm of head B, holds the rail of the one-cylinder test engine | ASA | 0.2 | 4 / 15 % | no brim | deck on the bed; 2 screws M3 x 8 into 03T |
| K2c | 1 x **T41R** slide test: guide walls | ASA | 0.2 | 3 / 15 % | no brim | as the panel; the tray piece must slide all the way in and out by hand |
|  | 1 x **T41T** slide test: tray | ASA | 0.2 | 3 / 15 % | no brim | as the tray |
|  | 1 x **01M** 19 mm of the block round its middle rib | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | print it with 01C, D34 and 2 x S1 before any block; drawn 74.0 mm high; not in the engine |
|  | 1 x **D34** loose piece of the crank's round middle, with a hexagon to turn it by | ASA | 0.2 | 5 / 40 % | no brim | axis up like crank part 07, so the gap in 01M is the gap in the engine; drawn 34.0 mm; not in the engine |
|  | 1 x **01C** centre cap under the middle of the crank | ASA | 0.2 | 4 / 100 % | Outer brim only, 3 mm width, 0.2 mm brim-object gap | flat side down, writing and slot up; solid (100 % infill) |
| K2d | 1 x **04** end plate | ASA | 0.28 | 4 / 15 % | no brim | outer face (3 magnet holes) on the bed, bearing seat up; both ends the same part |
| K2e | 1 x **05F** crank end web, front | ASA | 0.16 | 5 / 40 % | no brim | writing up; 3 heat inserts from below: flush or up to 0.1 under, never proud, or the shaft stands crooked; slicer: scarf seam on [1] [2] [3] |
|  | 1 x **06** crank segment, 90 deg | ASA | 0.16 | 5 / 40 % | no brim | writing up; no brim, flat front face on the bed; slicer: scarf seam on [1] [2] [3] |
| K2f | 1 x **P2FB** printed front main shaft (first trial only) | PETG | 0.16 | 4 / 100 % | no brim | flange down; plug P2P from engine #1; glue a 3 x 60 rail down the middle |
| K2g | 2 x **S1** centre strip: the crank lies on it until all rods are on | PETG | 0.1 | 2 / 100 % | no brim | first layer 0.2, then 0.1: the middle is 0.3 thick, the ends 0.2; bright colour, so nobody forgets it in the engine; 1 spare |

| Plate | File in `v2/parts/plates/` | Time | Plastic |
|---|---|---|---|
| K1a | `K1a_1_rod_with_cap_screw_ladder_ASA_LAYER_0.12mm.3mf` | 45 min | 9 g |
| K1b | `K1b_1_piston_with_keeper_crank_joint_ASA_LAYER_0.16mm.3mf` | 1 h 35 | 28 g |
| K1c | `K1c_1_printed_crankpin_spacers_PETG_LAYER_0.16mm.3mf` | 5 min | 1 g |
| **Kit 1** | | **2 h 25** | **37 g** |
| K2a | `K2a_shrink_gauge_print_it_first_ASA_LAYER_0.20mm.3mf` | 1 h | 35 g |
| K2b | `K2b_slices_of_the_block_a_bank_and_a_head_ASA_LAYER_0.20mm.3mf` | 4 h 40 | 147 g |
| K2c | `K2c_drawer_slide_centre_catch_ASA_LAYER_0.20mm.3mf` | 2 h 20 | 65 g |
| K2d | `K2d_1_end_plate_ASA_LAYER_0.28mm.3mf` | 1 h | 31 g |
| K2e | `K2e_crank_front_web_and_first_segment_ASA_LAYER_0.16mm.3mf` | 2 h 25 | 39 g |
| K2f | `K2f_front_shaft_PETG_LAYER_0.16mm.3mf` | 40 min | 6 g |
| K2g | `K2g_2_centre_strips_PETG_LAYER_0.10mm.3mf` | 5 min | 0 g |
| **Kit 2** | | **12 h 10** | **325 g** |

## One engine: inside parts and stand

| Plate | Parts | Material | Layer (mm) | Walls / infill | Brim | Good to know |
|---|---|---|---|---|---|---|
| V1 | 1 x **01B** one-piece block (crankcase + valley beam) | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | open floor on the bed; the word FRONT is on the bed side |
|  | 1 x **01C** centre cap under the middle of the crank | ASA | 0.2 | 4 / 100 % | Outer brim only, 3 mm width, 0.2 mm brim-object gap | flat side down, writing and slot up; solid (100 % infill) |
|  | 1 x **03C** cylinder bank, closed | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | deck (the face with the 4 big bores and no pegs) on the bed |
| V2 | 1 x **03C** cylinder bank, closed | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | deck (the face with the 4 big bores and no pegs) on the bed |
|  | 1 x **30C** cylinder head A (cylinders 2 4 6 8) | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | deck on the bed, the letter A up |
|  | 1 x **30D** cylinder head B (cylinders 1 3 5 7) | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | deck on the bed, the letter B up |
| V3 | 1 x **40B** oil pan with rear door | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | skin on the bed, open floor up; the word FRONT is on the bed side |
|  | 2 x **47C** stand bracket | ASA | 0.2 | 4 / 40 % | no brim | lying on its side |
|  | 2 x **47D** stand bracket | ASA | 0.2 | 4 / 40 % | no brim | lying on its side |
| V4 | 1 x **46B** stand plate with a panel-size opening | ASA | 0.2 | 4 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | top face (the one with the slanted edge) on the bed, screw seats and wire channel up |
| V5 | 1 x **41B** floor panel with the drawer rails | ASA | 0.2 | 3 / 15 % | Outer brim only, 8 mm width, 0.2 mm brim-object gap | flat on the bed; 4 captive M3 x 8 |
|  | 1 x **41T** board tray with rear door | ASA | 0.2 | 3 / 20 % | no brim | floor on the bed; 4 inserts, 1 screw M3 x 8 |
|  | 1 x **48** controls plinth | ASA | 0.2 | 3 / 15 % | no brim | top face down |
| V6 | 1 x **05F** crank end web, front | ASA | 0.16 | 5 / 40 % | no brim | writing up; 3 heat inserts from below: flush or up to 0.1 under, never proud, or the shaft stands crooked; slicer: scarf seam on [1] [2] [3] |
|  | 1 x **05R** crank end web, rear | ASA | 0.16 | 5 / 40 % | no brim | writing up; 3 heat inserts from the top: flush or up to 0.1 under, never proud, or the shaft stands crooked; magnet in the rim |
|  | 1 x **06** crank segment, 90 deg | ASA | 0.16 | 5 / 40 % | no brim | writing up; no brim, flat front face on the bed; slicer: scarf seam on [1] [2] [3] |
|  | 1 x **07** crank segment, 180 deg | ASA | 0.16 | 5 / 40 % | no brim | writing up; no brim, flat front face on the bed; slicer: scarf seam on [1] [2] [3] |
|  | 1 x **08** crank segment, 270 deg | ASA | 0.16 | 5 / 40 % | no brim | writing up; no brim, flat front face on the bed; slicer: scarf seam on [1] [2] [3] |
|  | 8 x **10** piston | ASA | 0.16 | 4 / 25 % | no brim | crown down; 0.16 mm layers (seat heights are on them) |
|  | 8 x **10K** keeper: holds wrist pin and lug bushings | ASA | 0.16 | 4 / 100 % | no brim | flat side down; solid (100 % infill), it is a spring |
| V7 | 8 x **09U** rod (without its cap) | ASA | 0.12 | 4 / 40 % | no brim | flute side up; colour the 2 joint faces with a red felt pen: a red line in the engine = the cap is not home; never glue the small bushing, it has to find its own angle (too loose: the next step of ladder T16) |
|  | 8 x **09C** rod cap | ASA | 0.12 | 4 / 40 % | Outer brim only, 3 mm width, 0.2 mm brim-object gap | arrow side up |
|  | 1 x **41H** hall sensor holder | ASA | 0.12 | 4 / 40 % | no brim | base on the bed; 1 screw M3 x 8 cuts its own thread |
| V8 | 2 x **04** end plate | ASA | 0.28 | 4 / 15 % | no brim | outer face (3 magnet holes) on the bed, bearing seat up; both ends the same part |

## One engine: outside parts

These are engine #1's parts and settings (`docs/ENGINE1_WHATS_LEFT.md`, stage C), printed in ASA. New looks may replace them.

| Plate | What | Time | Plastic | Fits a 300 x 300 bed |
|---|---|---|---|---|
| V1 | block with its centre cap, one bank | 13 h 50 | 468 g | yes |
| V2 | one bank and both heads | 15 h | 468 g | yes |
| V3 | oil pan and 4 brackets | 11 h 10 | 365 g | yes |
| V4 | stand plate | 5 h 45 | 191 g | no: H2S only |
| V5 | floor panel, tray, plinth | 4 h 25 | 128 g | yes |
| V6 | crank, pistons, keepers | 12 h 40 | 209 g | yes |
| V7 | rods, caps, hall holder | 2 h 55 | 35 g | yes |
| V8 | two end plates | 1 h 55 | 62 g | yes |
| A1 | valve covers, oil caps, header plates | 5 h 50 | 174 g | yes |
| A2 | 8 header pipes | 9 h 40 | 148 g | yes |
| A3 | 2 collectors | 4 h 25 | 107 g | yes |
| A4 | intake lid | 5 h 45 | 185 g | yes |
| A5 | intake base, throttle body | 4 h 10 | 118 g | yes |
| A6 | back cover, front cover, damper | 4 h 45 | 151 g | yes |
| A7 | accessory module, alternator | 2 h 20 | 58 g | yes |
| A8 | 8 plug boots | 1 h 50 | 6 g | yes |
| **All** | 16 plates | **107 h** | **2.87 kg** | |

**For 50 engines:** about 6,150 printer hours with 8 % failed prints and half an hour per plate for heating, cooling and cleaning. If a printer really prints 15 hours a day: 2 printers 29 weeks, 4 printers 15 weeks, 6 printers 10 weeks. (Guesses.)

## Jigs (once, not per engine)

| Plate | Parts | Material | Layer (mm) | Walls / infill | Brim | Good to know |
|---|---|---|---|---|---|---|
| CJ1 | 1 x **CJ1** crank bed: long straight corner | PLA | 0.2 | 4 / 20 % | no brim | PLA stays straight; let it cool on the bed; lay a steel ruler on floor and wall to check |
| CJ2 | 3 x **CJ2** crank bed shoe 34 (06 / 07 / 08) | PETG | 0.2 | 4 / 30 % | no brim | print ALL 7 shoes on one plate, flat |
| CJ3 | 2 x **CJ3** crank bed shoe 10 (main shaft shoulder) | PETG | 0.2 | 4 / 30 % | no brim | same plate as CJ2 |
| CJ4 | 2 x **CJ4** crank bed shoe 608 (bearing on a shaft) | PETG | 0.2 | 4 / 30 % | no brim | same plate as CJ2; needs 2 spare 608 bearings that stay with the jig |
| CJ5 | 1 x **CJ5** wobble gauge, 1 tooth = 0.2 mm | PETG | 0.2 | 3 / 20 % | no brim | upside down, legs up; PETG because the thin strip bends |
| S1 | 2 x **S1** centre strip: the crank lies on it until all rods are on | PETG | 0.1 | 2 / 100 % | no brim | first layer 0.2, then 0.1: the middle is 0.3 thick, the ends 0.2; bright colour, so nobody forgets it in the engine; 1 spare |

## Notes

- **[1]** One layer closes the screw hole on purpose: push an M3 x 10 through it and shake the small disc out before a pin goes in.
- **[2]** Afterwards 3 light rubs of the ring on 400 paper on glass, until it shines all round (its seam lump would tilt the bearing).
- **[3]** An old bank card under the far side of the web keeps the piece level: it is as thick as the ring is high.
