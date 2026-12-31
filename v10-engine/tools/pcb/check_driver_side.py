"""Does a real TMC2209 fit the board the right way up? (decision D135: rev A and B had it mirrored)

    PCB_REV=C /usr/bin/python3 tools/pcb/check_driver_side.py

The pin table is read off photos of the real module (BTT V1.2, 2026-12-30), seen from above with its pins pointing
down, trimmer towards you: left column and right column from top to bottom. The module may be TURNED, never flipped.
"""
import os
import sys

import pcbnew

from rev import pcb_dir

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEFT = ["GND", "V3", "MOT_B2", "MOT_B1", "MOT_A1", "MOT_A2", "GND", "V12"]
RIGHT = ["DIR", "STEP", "GND", "TX", "TMC_UART", "GND", "GND", "DRV_EN"]         # CLK, MS2, MS1 are tied to GND
MODULE = [(0.0, 2.54 * i, n) for i, n in enumerate(LEFT)] + [(12.7, 2.54 * i, n) for i, n in enumerate(RIGHT)]   # y downwards
# the ESP32-DevKitC-32E from above, antenna up (Espressif's pin table)
ESP_L = ["V3", None, None, None, None, None, "KNOB", "HALL", "DRV_EN", "STEP", "DIR", "START", None, "GND", "RING_PWM", None, None, None, "V5_MCU"]
ESP_R = ["GND", None, "UART_TX", None, None, "TMC_UART", "GND"] + [None] * 12
ESP = [(0.0, 2.54 * i, n) for i, n in enumerate(ESP_L)] + [(22.86, 2.54 * i, n) for i, n in enumerate(ESP_R)]


def fits(module, pads):
    ok = []
    for turn in range(4):
        pts = module
        for _ in range(turn):
            pts = [(-y, x, n) for x, y, n in pts]                # quarter turn, never a mirror
        mx, my = min(p[0] for p in pts), min(p[1] for p in pts)
        px, py = min(p[0] for p in pads), min(p[1] for p in pads)
        bad = []
        for x, y, n in pts:
            hit = [q for q in pads if abs(q[0] - px - (x - mx)) < 0.2 and abs(q[1] - py - (y - my)) < 0.2]
            if not hit:
                bad.append((n, "no hole"))
            elif n == "TX":
                if hit[0][2] not in ("TMC_UART", "", None) and not hit[0][2].startswith("unconnected"):
                    bad.append((n, hit[0][2]))
            elif n and hit[0][2] != n:
                bad.append((n, hit[0][2]))
        ok.append((turn * 90, bad))
    return ok


b = pcbnew.LoadBoard(os.path.join(pcb_dir(ROOT), "v8_controller.kicad_pcb"))
good = True
for name, refs, module in (("TMC2209", ("U3", "U3B"), MODULE), ("ESP32", ("U1", "U1B"), ESP)):
    pads = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), p.GetNetname()) for f in b.GetFootprints() if f.GetReference() in refs for p in f.Pads()]
    res = fits(module, pads)
    fit = [t for t, bad in res if not bad]
    print(f"{name}: " + (f"fits, turned {fit[0]} degrees" if len(fit) == 1 else f"DOES NOT FIT {[(t, bad[:3]) for t, bad in res]}"))
    good &= len(fit) == 1
sys.exit(0 if good else 1)
