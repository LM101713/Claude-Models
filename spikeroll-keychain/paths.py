"""Reads the sliced G-code and lists what fills the loop and the deck under it.   python paths.py"""
import collections, re, zipfile
from spikeroll_keychain import BODY, HERE, NAME
for k in ("A1", "A1_mini", "P1S", "H2C"):
    g = zipfile.ZipFile(f"{HERE}/profiles/{NAME}_{k}.3mf").read("Metadata/plate_1.gcode").decode()
    z, f, pos, e = 0., "", [0., 0.], collections.defaultdict(lambda: collections.Counter())
    for l in g.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = float(l.split(":")[1])
        elif l.startswith("; FEATURE:"): f = l.split(":")[1].strip()
        elif l.startswith("G1") and (m := re.search(r" E(-?[\d.]+)", l)) and float(m[1]) > 0 and re.search("[XY]", l):
            e["loop" if z > BODY.length + .6 else "deck" if z > BODY.length - 1.5 else "body"][f] += float(m[1]) * 2.405
    print(k, {a: {n: round(v) for n, v in b.items() if v > 1} for a, b in e.items()}, "supports" if "; FEATURE: Support" in g else "no supports")
