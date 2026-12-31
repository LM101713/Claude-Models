"""Factory-assembly order files for the rev B controller board (decision D123).

    /usr/bin/python3 tools/pcb/order_files.py      (system python: needs the pcbnew module)

Reads the routed board pcb/revB/v8_controller.kicad_pcb and writes, next to it:
    order/v8_controller_revB_BOM.csv    parts list in the assembler's format
    order/v8_controller_revB_CPL.csv    where each part goes (centre of its pads, rotation)
The Gerber zip from build_pcb.sh is the third file of the order.

Every part on the board must be in PARTS or in NOT_FITTED, and the other way round: the
script stops if the two disagree, so a part can't silently drop out of the order.

"LCSC" is the assembler's stock number. Only numbers found on the assembler's own part pages
are filled in (checked by web search 2026-12-15, stock NOT checked). An empty number means:
pick the part by its name on the assembler's parts screen.
"""
import csv
import os
import sys

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REV = os.environ.get("PCB_REV", "B").upper()
P = os.path.join(ROOT, "pcb", "rev" + REV)
OUT = os.path.join(P, "order")

RES = "Axial resistor 1/4 W 1 % metal film, body 6.3 x 2.5 mm, legs bent to 10.16 mm"
DISC = "Ceramic disc / MLCC radial capacitor 50 V, legs 5.0 mm apart"
# refs: (name for the BOM "Comment", what it is, package, LCSC number or "")
PARTS = [
    (("R1", "R7", "R9", "R10", "R11"), "1k", RES, "Axial 0207 P10.16mm", ""),
    (("R3", "R6"), "10k", RES, "Axial 0207 P10.16mm", ""),
    (("R8",), "100k", RES, "Axial 0207 P10.16mm", ""),
    (("C3", "C5", "C6"), "100nF 50V", DISC, "Radial P5.0mm", ""),
    (("C4",), "10nF 50V", DISC, "Radial P5.0mm", ""),
    (("C1",), "220uF 50V", "Aluminium electrolytic capacitor, radial, 10 mm diameter, legs 5.0 mm apart, 105 C", "Radial D10 P5.0mm", ""),
    (("C2",), "470uF 25V", "Aluminium electrolytic capacitor, radial, 8 mm diameter, legs 3.5 mm apart, 105 C", "Radial D8 P3.5mm", ""),
    (("D1",), "1N5822", "Schottky diode 3 A 40 V", "DO-201AD", "C2476"),
    (("D2",), "P6KE18A", "TVS diode 600 W, 15.3 V standoff, ONE-directional (the part number ends in A, not CA)", "DO-15", ""),
    (("D3",), "1N5817", "Schottky diode 1 A 20 V", "DO-41", ""),
    (("Q1",), "2N3904", "NPN transistor, legs E-B-C spread to 2.54 mm", "TO-92", ""),
    (("F1",), "RXEF200", "Resettable fuse (PPTC) 2 A hold, rated 30 V or more (RXEF200 is 72 V), legs 5.1 mm apart", "Radial P5.1mm", ""),
    (("J1", "J8"), "B2B-XH-A(LF)(SN)", "JST XH header 2 pins, 2.5 mm, straight", "JST XH 1x02", "C158012"),
    (("J3", "J6"), "B3B-XH-A(LF)(SN)", "JST XH header 3 pins, 2.5 mm, straight", "JST XH 1x03", "C144394"),
    (("J2", "J7"), "B4B-XH-A(LF)(SN)", "JST XH header 4 pins, 2.5 mm, straight", "JST XH 1x04", "C144395"),
    (("U1", "U1B"), "PM254-1-19-Z-8.5", "FEMALE header socket 1x19, 2.54 mm, straight, 8.5 mm high (the ESP32 plugs in)", "Socket 1x19 P2.54mm", "C2897382"),
    (("U3", "U3B"), "Female header 1x8 2.54mm H8.5", "FEMALE header socket 1x8, 2.54 mm, straight, 8.5 mm high (the motor driver plugs in)", "Socket 1x08 P2.54mm", ""),
    (("U4",), "K7805M-1000R3", "5 V 1 A switching regulator module, 3 pins in a row (SIP-3): 1 VIN, 2 GND, 3 OUT. K7805-1000R3 is the same.", "SIP-3 P2.54mm", "C5369649"),
]
# on the board but NOT fitted by the factory, and why
NOT_FITTED = {
    "U2": "Pololu regulator: the other place for the 5 V regulator. Stays empty when U4 is fitted.",
    "TP": "test pads for the meter: bare holes",
    "H1": "M3 mounting hole", "H2": "M3 mounting hole", "H3": "M3 mounting hole", "H4": "M3 mounting hole",
}


def main():
    b = pcbnew.LoadBoard(os.path.join(P, "v8_controller.kicad_pcb"))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    listed = [r for refs, *_ in PARTS for r in refs]
    dup = {r for r in listed if listed.count(r) > 1}
    missing = sorted(set(fps) - set(listed) - set(NOT_FITTED))
    extra = sorted((set(listed) | set(NOT_FITTED)) - set(fps))
    if dup or missing or extra:
        sys.exit(f"parts list and board disagree: twice {sorted(dup)}, on the board but not listed {missing}, listed but not on the board {extra}")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"v8_controller_rev{REV}_BOM.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Description"])
        for refs, name, desc, pkg, lcsc in PARTS:
            w.writerow([name, ",".join(refs), pkg, lcsc, desc])
    joints = 0
    with open(os.path.join(OUT, f"v8_controller_rev{REV}_CPL.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in sorted(listed, key=lambda s: (s.rstrip("0123456789B"), len(s), s)):
            f = fps[r]
            xs = [pcbnew.ToMM(p.GetPosition().x) for p in f.Pads()]
            ys = [pcbnew.ToMM(p.GetPosition().y) for p in f.Pads()]
            joints += len(xs)
            # same coordinates as the Gerbers: KiCad's sheet position, Y counted upwards
            w.writerow([r, f"{(min(xs) + max(xs)) / 2:.3f}mm", f"{-(min(ys) + max(ys)) / 2:.3f}mm", "Top",
                        f"{f.GetOrientationDegrees() % 360:g}"])
    print(f"order files in {os.path.relpath(OUT, ROOT)}: {len(PARTS)} different parts, {len(listed)} parts placed, {joints} solder joints")
    print("with a stock number:", sum(1 for p in PARTS if p[4]), "of", len(PARTS), "| not fitted:", ", ".join(sorted(NOT_FITTED)))


if __name__ == "__main__":
    main()
