"""Print plates of the stock car set, sorted by colour: writes race/plates/*.3mf and race/PLATES.md.

    python3.13 v2/looks/race3_plates.py

No slicer here: weight comes from surface, walls and infill, time from the weight (28 g an hour, as the sliced easy set
came out). Both are guesses; the real numbers show in the slicer.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "tools")]
import plates2 as P2  # noqa: E402
import trimesh  # noqa: E402

OUT = os.path.join(HERE, "race")
PLATES = [
    ("1_BLACK_covers", "0.20", ["E18A", "E18B", "E19", "E19", "E1"]),
    ("2_BLACK_belts_hoses_small_parts", "0.20", ["R4", "R16", "R15", "E3A", "E3B"] + ["R13"] * 3 + ["R7"] + ["E10"] * 8),
    ("3_SILVER_intake", "0.20", ["R2", "R6", "R3"]),
    ("4_SILVER_front", "0.20", ["R11", "E17", "E17"]),
    ("5_SILVER_back", "0.20", ["E20", "E21"]),
    ("6_DARK_header_flanges_oil_pump_hub", "0.16", ["E7A", "E7B", "E9A", "E9B", "R12", "R14"]),
    ("7_DARK_header_pipes", "0.16", ["E8A", "E8B"]),
    ("8_RED_PETG_air_filter", "0.20", ["R5"]),
]


def grams(p):
    m = trimesh.load(p["path"], force="mesh")
    shell = min(m.volume, m.area * 0.42 * p["walls"] * 0.92)
    return (shell + (m.volume - shell) * p["infill"] / 100) * 1.25e-3


if __name__ == "__main__":
    d = json.load(open(os.path.join(OUT, "race.json")))
    T = {}
    for p in d["parts"]:
        if p.get("print"):
            T[p["partno"]] = dict(p, path=os.path.join(HERE, "easy" if p.get("from_easy") else "race", "print", p["print"]), mat="PETG" if p["colour"] == "red" else "PLA")
    need = {k: p["qty"] for k, p in T.items()}
    for _, _, nos in PLATES:
        for n in nos:
            need[n] -= 1
    assert not any(need.values()), need
    P2.KITS = os.path.join(OUT, "plates")
    os.makedirs(P2.KITS, exist_ok=True)
    for f in os.listdir(P2.KITS):
        os.remove(os.path.join(P2.KITS, f))
    L = ["| Plate file | Part | Walls / infill | Brim | How it lies | Time (guess) | Weight (guess) |", "|---|---|---|---|---|---|---|"]
    H, G = 0.0, {}
    for name, lay, nos in PLATES:
        assert all(abs(T[n]["layer"] - float(lay)) < 1e-6 for n in nos), name
        f = P2.write_plate(T, nos, f"{name}_LAYER_{lay}mm")
        g = sum(grams(T[n]) for n in nos)
        h, c = g / (28.0 if lay == "0.20" else 23.0), T[nos[0]]["colour"]
        H, G[c] = H + h, G.get(c, 0) + g
        L.append(f"| **`{f[:-4]}`** | | | | | **{P2.hm(round(2 * h) / 2)}** | **{round(g, -1):.0f} g** |")
        for no, n in P2.group(nos):
            p = T[no]
            L.append(f"| | {n} x {p['title']} ({no}) | {p['walls']} / {p['infill']} % | {P2.brim(p)} | {p['note']} | | |")
    L += ["", f"All together about **{H:.0f} hours**, " + ", ".join(f"{round(g, -1):.0f} g {c}" for c, g in G.items()) + "."]
    open(os.path.join(OUT, "PLATES.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(x for x in L if "**" in x))
