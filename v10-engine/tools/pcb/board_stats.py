"""Numbers from the routed board for tools/stress_test.py: per-net track width and length,
and how far the bulk capacitor sits from the driver's supply pin.

    /usr/bin/python3 tools/pcb/board_stats.py      -> pcb/board_stats.json
"""
import json
import math
import os

import pcbnew

from rev import pcb_dir

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
b = pcbnew.LoadBoard(os.path.join(pcb_dir(ROOT), "v8_controller.kicad_pcb"))
nets = {}
for t in b.GetTracks():
    if t.GetClass() != "PCB_TRACK":
        continue
    n = t.GetNetname()
    d = nets.setdefault(n, dict(min_w=99.0, length=0.0))
    d["min_w"] = min(d["min_w"], round(pcbnew.ToMM(t.GetWidth()), 3))
    d["length"] = round(d["length"] + pcbnew.ToMM(t.GetLength()), 1)
pads = {}
for f in b.GetFootprints():
    for p in f.Pads():
        pads[(f.GetReference(), p.GetNumber())] = (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), p.GetNetname())


def find(ref, net):
    return [(x, y) for (r, _), (x, y, n) in pads.items() if r == ref and n == net]


c1 = find("C1", "V12")
vm = [(x, y) for (r, _), (x, y, n) in pads.items() if r in ("U3", "U3B") and n == "V12"]
dist = round(math.dist(c1[0], vm[0]), 1) if c1 and vm else None
out = dict(nets=nets, c1_to_vm_mm=dist,
           pad_nets={f"{r}-{k}": n for (r, k), (_, _, n) in sorted(pads.items()) if n})
json.dump(out, open(os.path.join(pcb_dir(ROOT), "board_stats.json"), "w"), indent=1)
print("nets:", {k: v for k, v in nets.items()})
print("C1 -> TMC VM straight-line:", dist, "mm")
