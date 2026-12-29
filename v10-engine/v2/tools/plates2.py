"""Print list, print times and test-kit plates of the v2 engine.

    python3.13 v2/tools/plates2.py            # slice what changed, write v2/docs/PRINT_LIST.md and the test-kit 3MF files
    python3.13 v2/tools/plates2.py --slice 3  # only slice, at most 3 parts (for a slow machine: call it again)

Settings come from the part registry (v2/parts/reg/*.json), times and weights from PrusaSlicer with the same profile
as tools/printcheck.py (Bambu Studio is within about 20 %). Slicing results are kept in v2/docs/slices.json, by the
content of the file, so only changed parts are sliced again. Outside parts (31 to 45) are engine #1's.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402  (also puts tools/, cad/ and the repo folder on the path)

import trimesh  # noqa: E402
from det3mf import write_3mf  # noqa: E402

CACHE = os.path.join(S.V2, "docs", "slices.json")
LIST = os.path.join(S.V2, "docs", "PRINT_LIST.md")
KITS = os.path.join(S.V2, "parts", "plates")
EDGE, GAP = 6.0, 5.0
BED = 300.0                                   # the smallest closed bed of the helpers' printers

# plates of one engine: (name, what, [part numbers])
ENGINE = [
    ("V1", "block with its centre cap, one bank", ["01B", "01C", "03C"]),
    ("V2", "one bank and both heads", ["03C", "30C", "30D"]),
    ("V3", "oil pan and 4 brackets", ["40B", "47C", "47C", "47D", "47D"]),
    ("V4", "stand plate", ["46B"]),
    ("V5", "floor panel, tray, plinth", ["41B", "41T", "48"]),
    ("V6", "crank, pistons, keepers", ["05F", "05R", "06", "07", "08"] + ["10"] * 8 + ["10K"] * 8),
    ("V7", "rods, caps, hall holder", ["09U"] * 8 + ["09C"] * 8 + ["41H"]),
    ("V8", "two end plates", ["04", "04"]),
]
KIT = [
    ("K1a", 1, "1 rod with cap, screw ladder", ["09U", "09C", "T16"]),
    ("K1b", 1, "1 piston with keeper, crank joint", ["10", "10K", "T15A", "T15B"]),
    ("K1c", 1, "1 printed crankpin, spacers", ["P1B", "P6B", "P6B"]),
    ("K2a", 2, "shrink gauge, print it first", ["T0"]),
    ("K2b", 2, "slices of the block, a bank and a head", ["01T", "03T", "30T"]),
    ("K2c", 2, "drawer slide, centre catch", ["T41R", "T41T", "01M", "D34", "01C"]),
    ("K2d", 2, "1 end plate", ["04"]),
    ("K2e", 2, "crank front web and first segment", ["05F", "06"]),
    ("K2f", 2, "front shaft", ["P2FB"]),
    ("K2g", 2, "2 centre strips", ["S1", "S1"]),
]
OUTSIDE = [
    ("A1", "valve covers, oil caps, header plates", [("31_valve_cover", 2), ("31B_oil_cap", 2), ("34_header_plate_A", 1), ("34B_header_plate_B", 1)]),
    ("A2", "8 header pipes", [("33_header_primary_A", 4), ("33B_header_primary_B", 4)]),
    ("A3", "2 collectors", [("35_collector_A", 1), ("35B_collector_B", 1)]),
    ("A4", "intake lid", [("36_intake_lid", 1)]),
    ("A5", "intake base, throttle body", [("36B_intake_base", 1), ("36C_throttle_body", 1)]),
    ("A6", "back cover, front cover, damper", [("42_bellhousing", 1), ("43_front_cover", 1), ("44_damper", 1)]),
    ("A7", "accessory module, alternator", [("45_accessory_module", 1), ("45B_alternator_body", 1)]),
    ("A8", "8 plug boots", [("32_plug_boot", 8)]),
]


def parts():
    """{part number: dict} of everything that is printed. The two halves of T41 share a number: T41R, T41T."""
    out = {}
    for f in sorted(os.listdir(S.REG)):
        if not f.endswith(".json"):
            continue
        for p in json.load(open(os.path.join(S.REG, f)))["parts"]:
            if not p.get("print"):
                continue
            no = p["partno"]
            if no == "T41":
                no += "T" if "tray" in p["name"] else "R"
            no = no.split("_")[0] if no.startswith("T0") else no
            pr = p["print"]
            path = os.path.join(S.PRINT, pr) if "/" not in pr else os.path.join(S.ROOT, pr)
            if no in out:
                if out[no]["path"] == path:
                    out[no]["qty"] += p.get("qty", 1) if p.get("kind") != "spare" else 0
                continue
            out[no] = dict(path=path, qty=p.get("qty", 1), title=p.get("title", p["name"]), layer=p.get("layer") or 0.2, walls=p.get("walls") or 4,
                           infill=15 if p.get("infill") is None else p["infill"], brim=p.get("brim") or 0, mat=p.get("material") or "ASA", note=p.get("note", ""), kind=p.get("kind"))
    return out


def key(p):
    return hashlib.sha1(open(p["path"], "rb").read()).hexdigest()[:12] + f"|{p['layer']}|{p['walls']}|{p['infill']}|{p['brim']}|{p['mat']}"


def slice_one(p):
    """(hours, grams) from PrusaSlicer, production settings as tools/printcheck.py."""
    import printcheck as PC
    lay = p["layer"]
    top, bot = (6, 5) if lay <= 0.16 else (4, 3) if p["walls"] == 3 and lay >= 0.2 else (5, 4)
    dens, cost, mvs = PC.MATERIALS[p["mat"]]
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "a.gcode")
        cmd = ["nice", "-n", "10", "prusa-slicer", "--export-gcode", "--load", PC.PROFILE, "--layer-height", str(lay), "--first-layer-height", "0.2", "--perimeters", str(p["walls"]),
               "--fill-density", f"{p['infill']}%", "--fill-pattern", "rectilinear" if p["infill"] >= 100 else "gyroid", "--top-solid-layers", str(top), "--bottom-solid-layers", str(bot),
               "--filament-density", str(dens), "--filament-cost", str(cost), "--max-volumetric-speed", str(mvs), "--brim-width", str(p["brim"]), "--brim-separation", "0.2",
               "--infill-every-layers", "1" if lay <= 0.16 else "2", "--center", "160,160", "--output", out, p["path"]]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1200)
        if not os.path.exists(out):
            raise RuntimeError(f"{p['path']}: {(r.stdout + r.stderr)[-400:]}")
        tail = open(out, errors="ignore").read()[-30000:]
    t = re.search(r"estimated printing time \(normal mode\) = ([^\n]+)", tail).group(1)
    return PC._hours(t), float(re.search(r"total filament used \[g\] = ([\d.]+)", tail).group(1))


def load():
    return json.load(open(CACHE)) if os.path.exists(CACHE) else {}


def slices(T, limit=None):
    res, n = load(), 0
    keep = {}
    for no, p in T.items():
        k = key(p)
        if k not in res:
            if limit is not None and n >= limit:
                continue
            res[k] = list(slice_one(p)) + [no]
            n += 1
            print(f"  {no:5s} {res[k][0]:.2f} h  {res[k][1]:.1f} g", flush=True)
            with open(CACHE, "w") as f:
                json.dump(res, f, indent=0)
        keep[k] = res[k]
        p["h"], p["g"] = res[k][0], res[k][1]
    if limit is None:
        with open(CACHE, "w") as f:
            json.dump(keep, f, indent=0)
    return all("h" in p for p in T.values())


def pack(items, bed=BED):
    """[(number, w, d)] -> [(number, x, y, turned)] on one bed, or None."""
    todo = sorted(range(len(items)), key=lambda i: -items[i][1] * items[i][2])
    put = []
    for i in todo:
        no, w, d = items[i]
        spots = {(EDGE, EDGE)} | {(x + a + GAP, y) for _, x, y, a, b, _ in put} | {(x, y + b + GAP) for _, x, y, a, b, _ in put}
        spots |= {(x + a + GAP, EDGE) for _, x, y, a, b, _ in put} | {(EDGE, y + b + GAP) for _, x, y, a, b, _ in put}
        for turned, (a, b) in enumerate(((w, d), (d, w))):
            ok = [(y, x) for x, y in spots if x + a <= bed - EDGE and y + b <= bed - EDGE and
                  all(x + a + GAP <= X + 1e-6 or X + A + GAP <= x + 1e-6 or y + b + GAP <= Y + 1e-6 or Y + B + GAP <= y + 1e-6 for _, X, Y, A, B, _ in put)]
            if ok:
                y, x = min(ok)
                put.append((no, x, y, a, b, turned))
                break
        else:
            return None
    return [(no, x, y, t) for no, x, y, a, b, t in put]


def plate(T, nos, bed=BED):
    items = []
    for no in nos:
        e = trimesh.load(T[no]["path"], force="mesh").extents
        items.append((no, float(e[0]) + 2 * T[no]["brim"], float(e[1]) + 2 * T[no]["brim"]))
    return pack(items, bed)


def write_plate(T, nos, name, bed=BED):
    lay = plate(T, nos, bed)
    assert lay, f"{name} does not fit on one bed"
    sc, seen = trimesh.Scene(), {}
    for no, x, y, turned in lay:
        m = trimesh.load(T[no]["path"], force="mesh")
        if turned:
            m.apply_transform(trimesh.transformations.rotation_matrix(1.5707963267948966, (0, 0, 1)))
        m.apply_translation(-m.bounds[0])
        b = T[no]["brim"]
        m.apply_translation((x + b, y + b, 0))
        seen[no] = seen.get(no, 0) + 1
        n = f"{os.path.basename(T[no]['path'])[:-4]}#{seen[no]}"
        sc.add_geometry(m, node_name=n, geom_name=n)
    os.makedirs(KITS, exist_ok=True)
    write_3mf(sc, os.path.join(KITS, name + ".3mf"))
    return name + ".3mf"


def brim(p):
    b = p["brim"]
    return f"Outer brim only, {b:g} mm width, 0.2 mm brim-object gap" if b else "no brim"


def hm(h):
    m = max(5, 5 * round(h * 60 / 5))
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d}" if m % 60 else f"{m // 60} h"


def group(nos):
    out = {}
    for no in nos:
        out[no] = out.get(no, 0) + 1
    return out.items()


FOOT = []                                     # notes that several parts share: printed once, under the tables


def footnotes(T):
    """Pieces of a note (split at ';' and '. ') that stand at 2 or more parts and are long."""
    seen = {}
    for no, p in T.items():
        for t in pieces(p["note"]):
            seen.setdefault(t, set()).add(no)
    FOOT[:] = [t for t, at in seen.items() if len(at) > 1 and len(t) > 45]


def pieces(note):
    return [t.strip().rstrip(".") for t in re.split(r";|\. (?=[A-Z])", note) if t.strip()]


def note(p):
    """The note of a part, without its brim words (they have their own column), shared pieces as [1]."""
    out, refs = [], []
    for t in pieces(p["note"]):
        if t in FOOT:
            refs.append(f"[{FOOT.index(t) + 1}]")
        elif t.lower() != "no brim" and not t.startswith("Outer brim only"):
            out.append(t)
    return "; ".join(out) + (" " if out and refs else "") + " ".join(refs)


def table(T, name, what, nos):
    """One plate as lines of a table: parts of a plate that share all settings share a line."""
    L = []
    for no, n in group(nos):
        p = T[no]
        L.append(f"| {name} | {n} x **{no}** {p['title']} | {p['mat']} | {p['layer']:g} | {p['walls']} / {p['infill']} % | {brim(p)} | {note(p)} |")
        name = ""
    return L


HEAD = ["| Plate | Parts | Material | Layer (mm) | Walls / infill | Brim | Good to know |", "|---|---|---|---|---|---|---|"]


def write(T):
    footnotes(T)
    e1 = json.load(open(os.path.join(S.ROOT, "docs", "print_results.json")))
    L = ["# v2: what to print", "",
         "Made by `v2/tools/plates2.py` from the part list. Don't edit it by hand. Times are slicer estimates: the real print can be 20 % shorter or longer.",
         "**Nothing here is proven yet.** Print the test kits first (`TEST_KIT.md`). The engine plates come after that.", "",
         "Every ASA roll needs its own **shrinkage number** in Bambu Studio (filament settings, Shrinkage XY): measure gauge **T0** first.",
         "Block, both banks and both heads of one engine: **same roll, same printer**.", ""]
    L += ["## Test kits", ""] + HEAD
    files, tot = [], {}
    for name, kit, what, nos in KIT:
        L += table(T, name, what, nos)
        h, g = sum(T[n]["h"] for n in nos), sum(T[n]["g"] for n in nos)
        tot.setdefault(kit, []).append((name, what, h, g))
        t = T[nos[0]]
        assert len({(T[n]["layer"], T[n]["mat"]) for n in nos}) == 1, name
        files.append(write_plate(T, nos, f"{name}_{re.sub('[^a-z0-9]+', '_', what.lower()).strip('_')}_{t['mat']}_LAYER_{t['layer']:.2f}mm"))
    for f in os.listdir(KITS):                            # plates that have a new name now
        if f.endswith(".3mf") and f not in files:
            os.remove(os.path.join(KITS, f))
    L += ["", "| Plate | File in `v2/parts/plates/` | Time | Plastic |", "|---|---|---|---|"]
    k = 0
    for kit, rows in sorted(tot.items()):
        for name, what, h, g in rows:
            L.append(f"| {name} | `{files[k]}` | {hm(h)} | {g:.0f} g |")
            k += 1
        L.append(f"| **Kit {kit}** | | **{hm(sum(r[2] for r in rows))}** | **{sum(r[3] for r in rows):.0f} g** |")
    L += ["", "## One engine: inside parts and stand", ""] + HEAD
    H = G = 0.0
    sums = []
    for name, what, nos in ENGINE:
        L += table(T, name, what, nos)
        h, g = sum(T[n]["h"] for n in nos), sum(T[n]["g"] for n in nos)
        fit = plate(T, nos)
        sums.append((name, what, h, g, "yes" if fit else "no: H2S only" if plate(T, nos, 320.0) or name == "V4" else "**no**"))
        H, G = H + h, G + g
    L += ["", "## One engine: outside parts", "", "These are engine #1's parts and settings (`docs/ENGINE1_WHATS_LEFT.md`, stage C), printed in ASA. New looks may replace them.", ""]
    for name, what, its in OUTSIDE:
        h, g = sum(e1[a]["hours"] * n for a, n in its), sum(e1[a]["grams"] * n for a, n in its)
        sums.append((name, what, h, g, "yes"))
        H, G = H + h, G + g
    L += ["| Plate | What | Time | Plastic | Fits a 300 x 300 bed |", "|---|---|---|---|---|"]
    L += [f"| {n} | {w} | {hm(h)} | {g:.0f} g | {f} |" for n, w, h, g, f in sums]
    L += [f"| **All** | {len(sums)} plates | **{H:.0f} h** | **{G / 1000:.2f} kg** | |", ""]
    n50 = 50 * H * 1.08 + 50 * len(sums) * 0.5
    L += [f"**For 50 engines:** about {round(n50, -1):,.0f} printer hours with 8 % failed prints and half an hour per plate for heating, cooling and cleaning. "
          f"If a printer really prints 15 hours a day: 2 printers {n50 / 2 / 105:.0f} weeks, 4 printers {n50 / 4 / 105:.0f} weeks, 6 printers {n50 / 6 / 105:.0f} weeks. (Guesses.)", ""]
    L += ["## Jigs (once, not per engine)", ""] + HEAD
    for no in sorted(n for n in T if n.startswith(("CJ", "S1"))):
        L += table(T, no, "", [no] * T[no]["qty"])
    if FOOT:
        L += ["", "## Notes", ""] + [f"- **[{i + 1}]** {t[0].upper() + t[1:]}." for i, t in enumerate(FOOT)]
    with open(LIST, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", os.path.relpath(LIST, S.ROOT), "and", len(files), "test-kit plates;", f"one engine {H:.1f} h, {G / 1000:.2f} kg")


if __name__ == "__main__":
    T = parts()
    lim = int(sys.argv[sys.argv.index("--slice") + 1]) if "--slice" in sys.argv else None
    if slices(T, lim) and lim is None:
        write(T)
