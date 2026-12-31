#!/bin/bash
# Build the V8 controller PCB end to end: place (make_board.py) -> route (route.py, our own
# two-layer grid router) -> GND pours (finish_board.py) -> DRC -> Gerbers + drill + STEP.
#   PCB_REV=B tools/pcb/build_pcb.sh   (needs KiCad 7: apt install kicad kicad-footprints, python3-numpy)
# Rev A (pcb/) was ordered on 2026-11-24: its files are the record of what was made, so this
# script refuses to rebuild it unless REBUILD_REV_A=1. Rev B builds into pcb/revB/.
set -e
cd "$(dirname "$0")/../.."
export PCB_REV="${PCB_REV:-A}"
if [ "$PCB_REV" = "A" ]; then
  P=pcb
  if [ -z "$REBUILD_REV_A" ]; then echo "rev A is the ordered board: not rebuilding (use PCB_REV=B, or REBUILD_REV_A=1)"; exit 1; fi
else
  if [ "$PCB_REV" = "B" ] && [ -z "$REBUILD_REV_B" ]; then echo "rev B was ordered 2026-12: not rebuilding"; exit 1; fi
  P=pcb/rev$PCB_REV
fi
mkdir -p "$P"
/usr/bin/python3 tools/pcb/make_board.py
/usr/bin/python3 tools/pcb/route.py
/usr/bin/python3 tools/pcb/finish_board.py
/usr/bin/python3 tools/pcb/drc.py
/usr/bin/python3 tools/pcb/board_stats.py
[ "$PCB_REV" = "A" ] || /usr/bin/python3 tools/pcb/check_driver_side.py
rm -rf "$P/gerbers" && mkdir -p "$P/gerbers"
kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts -o "$P/gerbers/" "$P/v8_controller.kicad_pcb"
kicad-cli pcb export drill --format excellon --excellon-separate-th -o "$P/gerbers/" "$P/v8_controller.kicad_pcb"
Z="v8_controller_gerbers_JLCPCB.zip"; [ "$PCB_REV" = "A" ] || Z="v8_controller_rev${PCB_REV}_gerbers_JLCPCB.zip"
(cd "$P/gerbers" && rm -f "../$Z" && zip -q "../$Z" *)
kicad-cli pcb export step --subst-models -f -o "$P/v8_controller.step" "$P/v8_controller.kicad_pcb" > /dev/null
if [ "$PCB_REV" != "A" ]; then   # 1:1 paper test: silkscreen + pad holes + outline, print at 100 % (docs/PCB_REV_B.md)
  kicad-cli pcb export pdf -l F.SilkS,F.Mask,Edge.Cuts --black-and-white -o "$P/rev${PCB_REV}_paper_test_1to1.pdf" "$P/v8_controller.kicad_pcb" > /dev/null
fi
[ "$PCB_REV" = "A" ] || /usr/bin/python3 tools/pcb/order_files.py   # factory BOM + placement (D123)
tools/pcb/render_pcb.sh
echo "PCB build OK (rev $PCB_REV in $P)"
