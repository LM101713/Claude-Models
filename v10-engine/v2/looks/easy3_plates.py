"""Print plates of the easy version, sorted by colour: slices every part, writes easy/plates/*.3mf and easy/PLATES.md.

    python3.13 v2/looks/easy3_plates.py      # about a minute
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "tools")]
import plates2 as P2  # noqa: E402

OUT = os.path.join(HERE, "easy")
PLATES = [
    ("1_BLACK_covers", "0.20", ["E18A", "E18B", "E19", "E19"]),
    ("2_BLACK_belt_and_small_parts", "0.20", ["E15", "E16", "E13", "E5", "E3A", "E3B", "E1"] + ["E10"] * 8),
    ("3_SILVER_intake", "0.20", ["E2", "E4", "E6"]),
    ("4_SILVER_front", "0.20", ["E11", "E12", "E14"]),
    ("5_SILVER_back_and_rails", "0.20", ["E20", "E21", "E17", "E17"]),
    ("6_DARK_header_flanges", "0.16", ["E7A", "E7B", "E9A", "E9B"]),
    ("7_DARK_header_pipes", "0.16", ["E8A", "E8B"]),
]

if __name__ == "__main__":
    d = json.load(open(os.path.join(OUT, "easy.json")))
    T = {p["partno"]: dict(p, path=os.path.join(OUT, "print", p["print"]), mat="PLA") for p in d["parts"] if p.get("print")}
    need = {k: p["qty"] for k, p in T.items()}
    for _, _, nos in PLATES:
        for n in nos:
            need[n] -= 1
    assert not any(need.values()), need
    with ThreadPoolExecutor(4) as ex:
        for p, (h, g) in zip(T.values(), ex.map(P2.slice_one, T.values())):
            p["h"], p["g"] = h, g
            print(f"  {p['partno']:4s} {h:5.2f} h {g:6.1f} g", flush=True)
    P2.KITS = os.path.join(OUT, "plates")
    os.makedirs(P2.KITS, exist_ok=True)
    for f in os.listdir(P2.KITS):
        os.remove(os.path.join(P2.KITS, f))
    L = ["| Plate file | Part | Walls / infill | Brim | How it lies | Time | Weight |", "|---|---|---|---|---|---|---|"]
    H, G = 0.0, {}
    for name, lay, nos in PLATES:
        assert len({T[n]["layer"] for n in nos}) == 1, name
        f = P2.write_plate(T, nos, f"{name}_LAYER_{lay}mm")
        h, g = sum(T[n]["h"] for n in nos), sum(T[n]["g"] for n in nos)
        c = T[nos[0]]["colour"]
        H, G[c] = H + h, G.get(c, 0) + g
        L.append(f"| **`{f[:-4]}`** | | | | | **{P2.hm(h)}** | **{g:.0f} g** |")
        for no, n in P2.group(nos):
            p = T[no]
            L.append(f"| | {n} x {p['title']} ({no}) | {p['walls']} / {p['infill']} % | {P2.brim(p)} | {p['note']} | | |")
    L += ["", f"All together: **{H:.0f} hours**, " + ", ".join(f"{g:.0f} g {c}" for c, g in G.items()) + "."]
    open(os.path.join(OUT, "PLATES.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[-1:]))
