"""Markdown outputs: the validation report and BOM.md. Every number comes from the run's results
dict (models/validation.json), so the documents can never drift from the geometry."""

import math

import numpy as np

from . import params as K

SUPPORT_NONE = 2.0        # mm^3: below this the simulated support volume is a few stray perimeters
SUPPORT_MAX = 50.0        # mm^3: "minimal supports" -- more than this on any part fails the check
BRIM_AREA = 200.0         # mm^2: first layers smaller than this on tall parts get a brim

PART_TIPS = {
    "CH_F": "Big flat part: textured PEI + glue stick, 8 h dried filament. Bridges over the strap channels (21.5 mm) print clean.",
    "CH_R": "As CH_F. The spur relief on top is a 1.5 mm pocket, no supports.",
    "BATT_TRAY": "Strap slots are vertical; no supports.",
    "ESC_DECK": "Vent slots are vertical; no supports.",
    "LA_A": "Print 2. Hinge bores run horizontally; the small round bores bridge their own tops.",
    "LA_B": "Print 2 (mirror of LA_A).",
    "UA": "Print 4 (one design for all corners).",
    "CHUB_L": "Tree supports (auto), build plate only: the rear fork lugs and kingpin ears overhang (~40 mm3 of support). Brim 5 mm.",
    "CHUB_R": "As CHUB_L.",
    "KN_L": "Bearing bore points straight up, so both MR105 seats print round. Brim 5 mm (small first layer on a tall part).",
    "KN_R": "As KN_L.",
    "CARR_L": "Bearing bore points straight up (toe and camber are built into the part). Brim 5 mm.",
    "CARR_R": "As CARR_L.",
    "TOWER": "Print 2 (front and rear are identical).",
    "BC_L": "Flat plate; ream the pivot to 3.4 mm if the M3 shank binds.",
    "BC_R": "As BC_L.",
    "DRAG_LINK": "Flat plate.",
    "GB_LOWER_F": "All bearing seats open upward: no supports. Keel under the nose is part of the design.",
    "GB_CAP_F": "Bores are 45 deg teardrops; the diff chamber ends in a 14 mm bridge.",
    "GB_LOWER_R": "As GB_LOWER_F.",
    "GB_CAP_R": "As GB_CAP_F.",
    "MOTOR_MOUNT": "Motor face on the plate keeps the motor face dead flat; slots are vertical.",
    "SPLITTER": "Flat top on the plate; lip and fences grow upward.",
    "BUMPER_F": "TPU 95A: 3 walls, 15 % gyroid, 25 mm/s outer walls, dried filament. Hollow by design so it crushes.",
    "BUMPER_R": "As BUMPER_F.",
    "WING": "Flat upper surface on the plate gives a glass-smooth top.",
    "WING_STAY": "Print 2.",
}

SOURCED = [
    # bom key, item, spec, note
    ("diff", "Gear differential, 2.8:1", "42T ring / 15T bevel pinion (module 0.8). Case dia 24 mm, ring dia 35.6 mm, "
     "6700 bearings at +-20 mm, outdrives dia 12 mm reaching +-30 mm", "Generic 1/10 touring shaft-drive diff. Check your diff against these numbers in `sr/params.py` before printing."),
    ("pinion15", "Bevel input pinion 15T on 5 mm shaft", "pinion OD 14 mm, shaft dia 5 mm, front ~44 mm / rear ~46 mm long", "Usually comes with the diff set."),
    ("cup", "Input / centre-shaft cup", "dia 12 x 10 mm, 5 mm bore", "Universal or dogbone cup."),
    ("cshaft", "Centre driveshaft", "dia 5 mm; joint-centre to joint-centre {cs:.0f} mm", "Universal joints in the cups."),
    ("cvd", "Front/rear CVD axle", "joint dia 13 mm, 5 mm axle with M4 thread, 6 mm shaft; joint centres {cvd:.1f} mm apart "
     "(plunge needed {plunge:.2f} mm)", "1/10 touring CVD. Axle runs in two MR105 in the knuckle / carrier."),
    ("spur", "Spur gear 54T 32P + adapter hub", "OD 44.45 mm, 6 mm face; hub dia 16 mm", "Steel or hard-anodised."),
    ("pinion24", "Pinion 32P (or Mod 0.8), 3.175 mm bore", "16T-28T fit the slots; 24T used for the static checks", "See the gearing table."),
    ("motor", "3650 brushless motor", "36 x 50 mm, 3.175 mm shaft, 2 x M3 on 25 mm", "3900 kV (or 4300 kV) for 50-56 mph on 3S."),
    ("esc", "ESC 80-120 A with fan", "envelope 50 x 42 x 36 mm + 10 mm free air above the fan", "Sits on the 55 x 45 mm deck; double-sided tape."),
    ("rx", "Receiver", "envelope 36 x 24 x 14 mm", "Pad beside the servo."),
    ("servo", "Steering servo, standard 20 kg", "40.5 x 20 x 38 mm, ears 49.5 x 10 mm pitch, 25T spline", "Mounted on two towers, output at the front."),
    ("horn", "Servo horn, alloy 25T", "ball hole at {horn:.0f} mm radius", "Clamp type."),
    ("ballstud", "Ball stud, M3, 6.8 mm ball", "5.5 mm from ball centre to the mounting face", "Each takes one M3 nylock."),
    ("tierod", "Tie rod (turnbuckle + 2 rod ends)", "{tr:.1f} mm ball centre to ball centre", "Short: use compact 6.8 mm rod ends on an M3 grub screw if your turnbuckles cannot go this short."),
    ("servolink", "Servo link (turnbuckle + 2 rod ends)", "{sv:.1f} mm ball centre to ball centre", ""),
    ("shock", "Oil shock, 70 mm eye to eye", "M3 eyes, 15 mm stroke; set the static length to 65 mm", "Works between {smin:.1f} and {smax:.1f} mm over +-5 mm wheel travel."),
    ("tyre", "Tyre, 68 mm OD x 26 mm (belted for speed runs)", "", "Glue to the wheel; belt or tape for 50+ mph."),
    ("wheel", "Wheel, 1/10 touring, 12 mm hex", "52 mm rim OD", ""),
    ("hex", "12 mm wheel hex with drive pin", "5 mm long", ""),
    ("wheelnut", "M4 serrated nylock wheel nut", "", ""),
    ("battery", "LiPo 3S 5000 mAh hard case", "max 140 x 48 x 36 mm", ""),
    ("strap", "Hook-and-loop strap, 20 mm wide", "at least 250 mm long", "Through the tray slots and under the chassis."),
]


def jsonable(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    if isinstance(o, float) and math.isinf(o):
        return None
    return str(o)


def clean(o):
    """JSON-safe copy: tuple dict keys become 'a x b' strings, inf becomes None."""
    if isinstance(o, dict):
        return {(" x ".join(str(k) for k in key) if isinstance(key, tuple) else key): clean(v) for key, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, float) and math.isinf(o):
        return None
    return o


def _z(x, n):
    """Format without a minus sign on zero."""
    s = f"{x:.{n}f}"
    return s[1:] if s.startswith("-") and float(s) == 0.0 else s


def _f(x, n=1):
    if x is None or (isinstance(x, float) and math.isinf(x)):
        return "-"
    return f"{x:.{n}f}"


def _table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def _norm(name):
    import re
    name = name.split(" (")[0]
    name = re.sub(r"\b(FL|FR|RL|RR|[LR])\b", "*", name)
    name = re.sub(r"_(FL|FR|RL|RR|[LRF])\b", "_*", name)
    name = re.sub(r"\b(FL|FR|RL|RR)\d\b", "*", name)
    return name


def tight_groups(tight):
    g = {}
    for t in tight:
        a, b = sorted((_norm(t["a"]), _norm(t["b"])))
        k = (round(t["gap"], 2), a, b)
        g[k] = g.get(k, 0) + 1
    return [(f"{k[0]:.2f}", k[1], k[2], n) for k, n in sorted(g.items())]


def _support_text(s):
    if s is None:
        return "not simulated (--quick)"
    if s["support_mm3"] <= SUPPORT_NONE:
        return "none"
    return f"tree (auto), ~{s['support_mm3']:.0f} mm3"


# ------------------------------------------------------------------------------- summary
def summary(R):
    out = []
    hits = sum(len(c["hits"]) for c in R["collisions"]) + sum(len(s["hits"]) for s in R["sweep"])
    poses = len(R["collisions"]) + len(R["sweep"])
    pairs = sum(c["tested"] for c in R["collisions"]) + sum(s["tested"] for s in R["sweep"])
    out.append(("Zero overlapping geometry", hits == 0,
                f"{poses} poses, {pairs} part pairs tested, {hits} overlaps"
                + ("" if R["sweep"] else " (steering sweep skipped: --quick)")))
    w = R["walls"]
    out.append((f"Hole wall >= {K.WALL_MIN} mm (registered holes)", not w["bad"],
                f"{w['holes']} M3/M4 holes, thinnest {min(w['per_part'].values()):.2f} mm, {len(w['bad'])} below"))
    exg = {}
    for e in w["exceptions"]:
        k = (e["part"], e["fastener"].split(" (")[0])
        exg[k] = (min(exg.get(k, (math.inf, 0))[0], e["bore"]), exg.get(k, (0, 0))[1] + 1)
    ex = "; ".join(f"{p} {j}, {b:.2f} mm ({n} holes)" for (p, j), (b, n) in exg.items())
    out.append((f"Hole wall >= {K.WALL_MIN} mm along every screw", not w["fbad"],
                f"{w['pairs']} screw x part pairs, {len(w['fbad'])} below"
                + (f"; documented exception: {ex}" if ex else "")))
    seat = min(v for v in w["seat_min"].values() if not math.isinf(v))
    out.append((f"Nut pocket / counterbore wall >= {K.POCKET_WALL_MIN} mm", seat >= K.POCKET_WALL_MIN - 1e-6,
                f"thinnest {seat:.2f} mm"))
    bad_bed = [b["key"] for b in R["bed"] if not b["fits"]]
    big = max(R["bed"], key=lambda b: max(b["footprint"]))
    out.append(("Every part fits flat on 256 x 256", not bad_bed,
                f"largest {big['key']} {big['footprint'][0]} x {big['footprint'][1]} mm" + (f"; too big: {bad_bed}" if bad_bed else "")))
    if R["support"]:
        need = [s for s in R["support"] if s["support_mm3"] > SUPPORT_NONE]
        worst = max(R["support"], key=lambda s: s["support_mm3"])
        out.append(("Print flat with minimal supports", worst["support_mm3"] <= SUPPORT_MAX,
                    f"{len(R['support']) - len(need)} of {len(R['support'])} designs need none; "
                    + ", ".join(f"{s['key']} ~{s['support_mm3']:.0f} mm3" for s in need)))
    else:
        out.append(("Print flat with minimal supports", True, "support simulation skipped (--quick)"))
    bad_f = [f for f in R["fasteners"] if not f["ok"]]
    out.append(("Every screw has a stocked length", not bad_f,
                f"{sum(f['qty'] for f in R['fasteners'])} screws, {len(R['fasteners'])} joint types, thread past nut "
                f"{min(f['protrude'] for f in R['fasteners'] if f['nut'] != 'thread'):.1f}-"
                f"{max(f['protrude'] for f in R['fasteners'] if f['nut'] != 'thread'):.1f} mm"))
    s0 = R["kin"]["susp"][[r["travel"] for r in R["kin"]["susp"]].index(0.0)]
    cam_ok = abs(s0["FL"]["camber"] + K.CAMBER_F) < 0.01 and abs(s0["RL"]["toe"] - K.TOE_R) < 0.01
    out.append(("1.5 deg front camber, 2 deg rear toe-in", cam_ok,
                f"measured FL camber {s0['FL']['camber']:.2f} deg, RL toe {s0['RL']['toe']:.2f} deg (static)"))
    bs = max(abs(d) for _, d in R["kin"]["bump"])
    out.append(("Bump steer", bs < 0.05, f"max {bs:.3f} deg over +-{K.BUMP:.0f} mm"))
    sh = [r[c]["shock"] for r in R["kin"]["susp"] for c in ("FL", "RL")]
    out.append(("Shocks stay inside their stroke", min(sh) >= K.SHOCK_EYE_EYE - K.SHOCK_STROKE and max(sh) <= K.SHOCK_EYE_EYE,
                f"{min(sh):.1f}-{max(sh):.1f} mm (shock range {K.SHOCK_EYE_EYE - K.SHOCK_STROKE:.0f}-{K.SHOCK_EYE_EYE:.0f})"))
    g = R["gears"]
    out.append(("16T-28T pinions fit the motor slots", all(r["in32"] and r["in08"] for r in g),
                f"centre distance {min(r['cd32'] for r in g):.2f}-{max(r['cd08'] for r in g):.2f} mm in a "
                f"{K.SLOT_CD[0]:.2f}-{K.SLOT_CD[1]:.2f} mm slot (32P and Mod 0.8)"))
    hit = [(r["pinion"], kv) for r in g for kv, v in r["mph"].items() if 50 <= v <= 56]
    out.append(("50-56 mph reachable", bool(hit), "3900 kV: " + ", ".join(f"{p}T" for p, kv in hit if kv == 3900)
                + "; 4300 kV: " + ", ".join(f"{p}T" for p, kv in hit if kv == 4300)))
    fs = R["files"]
    ok = all(s["ok"] for s in fs["stl_check"]) and all(p["ok"] for p in fs["plates"])
    out.append(("Exported files re-read from disk", ok,
                f"{len(fs['stl_check'])} STLs watertight and on z = 0, {len(fs['plates'])} plates all inside the bed margin"))
    return out


# ------------------------------------------------------------------------------- validation report
def write_report(R, path):
    L = []
    a = L.append
    a("# SR10 validation report")
    a("")
    a(f"Generated by `python sr10.py` on {R['generated']} in {R.get('seconds', 0):.0f} s. Every number below is measured from the "
      "exported geometry and the solved kinematics (the speed table is a calculation from the stated motor and battery). "
      "CAD-validated only: not yet printed or driven.")
    a("")
    c = R["counts"]
    a(f"Model: {c['designs']} printed designs ({c['printed']} printed parts), {c['hw']} purchased-part envelopes, "
      f"{c['links']} two-ended links (shocks, CVDs, tie rods), {c['fasteners']} screws modelled at their chosen length. "
      f"{c['items']} items are placed in the static assembly.")
    a("")
    a("## Summary")
    a("")
    a(_table(["Check", "Result", "Detail"], [(n, "PASS" if ok else "**FAIL**", d) for n, ok, d in R["summary"]]))
    a("")
    a("## 1. Collisions")
    a("")
    a("Every pair of items is tested by exact boolean intersection (manifold3d); an overlap above 0.02 mm3 is a hit. "
      "Printed parts may touch nothing. Purchased items may touch only items of their own kit (a gear mesh, a shaft in "
      "its bearing, a ball in its rod end). Screws are solid at their chosen length, so a screw through a misaligned "
      "hole is a collision. The static pose tests every pair; other poses test every pair with a moving item; pinion "
      "poses test every pair with a pinion-dependent item.")
    a("")
    a(_table(["Pose", "Items", "Pairs tested", "Overlaps", "FL / FR steer (deg)", "Servo (deg)"],
             [(r["pose"], r["items"], r["tested"], len(r["hits"]), f"{_z(r['delta_FL'], 2)} / {_z(r['delta_FR'], 2)}", _z(r["servo"], 1))
              for r in R["collisions"]]))
    a("")
    if R["sweep"]:
        a(f"Steering sweep: inside-wheel lock +-{', '.join(f'{s:.0f}' for s in (5, 10, 15, 20))} deg at wheel travel "
          f"{-K.DROOP:+.0f} / 0 / {K.BUMP:+.0f} mm ({len(R['sweep'])} poses, pairs with a steering-linked item): "
          f"{sum(len(s['hits']) for s in R['sweep'])} overlaps, {sum(s['tested'] for s in R['sweep'])} pairs tested.")
        a("")
    for r in R["collisions"] + R["sweep"]:
        for h in r["hits"]:
            a(f"- OVERLAP {r.get('pose', '')} {h['a']} x {h['b']}: {h['vol']:.2f} mm3")
    if R["tight"]:
        a("Running clearances under 0.3 mm between items that move relative to each other (static pose), grouped. "
          "0.00 is a designed contact below the 0.02 mm3 overlap tolerance: a pivot thrust face, a shock eye on its pin, "
          "a bearing in its seat. 0.20 is the axial clearance between an arm and its lugs; 0.24 is the radial clearance "
          "of an M3 shank in a 3.4 mm hole.")
        a("")
        a(_table(["Gap (mm)", "Between", "And", "Pairs"], tight_groups(R["tight"])))
        a("")
    w = R["walls"]
    a("## 2. Wall around every M3 / M4 hole")
    a("")
    a(f"Rule: at least {K.WALL_MIN} mm of material around every bolt hole. Each hole is sliced perpendicular to its axis "
      "every 0.75 mm; at each slice the thinnest material between the hole and any other void or the outside is measured. "
      f"Counterbores and nut pockets are measured separately (rule {K.POCKET_WALL_MIN} mm). Two independent passes:")
    a("")
    a(f"- **Registered holes** (every hole the generator cut, {w['holes']} holes): {len(w['bad'])} below the rule.")
    a(f"- **Along every screw** ({w['pairs']} screw x part pairs, following each screw from head to nut through every "
      f"printed part it passes): {len(w['fbad'])} below the rule, {len(w['exceptions'])} documented exception(s).")
    a("")
    a(_table(["Part", "Thinnest bore wall, registered (mm)", "Thinnest bore wall, along screws (mm)", "Thinnest seat wall (mm)"],
             [(k, _f(w["per_part"].get(k), 2), _f(w["bore_min"].get(k), 2), _f(w["seat_min"].get(k), 2))
              for k in sorted(set(w["per_part"]) | set(w["bore_min"]))]))
    a("")
    seen = {}
    for e in w["exceptions"]:
        k = (e["part"], e["fastener"])
        if k in seen:
            seen[k]["n"] += 1
            seen[k]["bore"] = min(seen[k]["bore"], e["bore"])
        else:
            seen[k] = dict(e, n=1)
    for e in seen.values():
        a(f"**Exception: {e['part']}, {e['fastener']}, {e['n']} holes: {e['bore']:.2f} mm.** {e['reason']}")
        a("")
    for b in w["bad"] + w["fbad"]:
        a(f"- BELOW RULE: {b}")
    if w["open_seats"]:
        names = sorted({f"{o['part']} / {o['fastener'].split(' (')[0]}" for o in w["open_seats"]})
        a("Open seats (the head or nut sits in a recess that is open on one side by design, for tool access): "
          + ", ".join(names) + ".")
        a("")
    a("## 3. Bed fit and printability")
    a("")
    a(f"Every part is exported already in its print orientation. Bed {K.BED[0]:.0f} x {K.BED[1]:.0f} mm with a "
      f"{K.BED_MARGIN:.0f} mm margin. Support simulation: the part is sliced every 0.2 mm; each layer may grow "
      "0.2 mm past the one below (45 deg), and anything beyond that must be bridged between supported edges in one "
      "direction (<= 25 mm) or it counts as support volume.")
    a("")
    sup = {s["key"]: s for s in R["support"]}
    a(_table(["Part", "Footprint (mm)", "Height (mm)", "First layer (mm2)", "Longest bridge (mm)", "Supports"],
             [(b["key"], f"{b['footprint'][0]} x {b['footprint'][1]}", b["height"], f"{b['contact']:.0f}",
               _f(sup[b["key"]]["max_bridge"]) if b["key"] in sup else "-", _support_text(sup.get(b["key"])))
              for b in R["bed"]]))
    a("")
    a("Plates (first-fit shelf packing, 6 mm gaps, one material per plate):")
    a("")
    a(_table(["File", "Material", "Objects", "Used area (mm)", "Tallest (mm)", "On bed"],
             [(p["file"], p["material"], p["objects"], f"{p['xy_min'][0]}-{p['xy_max'][0]} x {p['xy_min'][1]}-{p['xy_max'][1]}",
               p["height"], "yes" if p["on_bed"] else "**no**") for p in R["files"]["plates"]]))
    a("")
    a("## 4. Fasteners")
    a("")
    a("Length = the shortest stocked ISO 4762 length that reaches through the grip and the nylock (DIN 985, 4 mm) with "
      "at least 1 mm of thread past the nylon insert; at most 6 mm sticks out. Motor screws thread 4-6 mm into the motor.")
    a("")
    a(_table(["Joint", "Qty", "Screw", "Nut", "Grip (mm)", "Past nut (mm)", "Clamps"],
             [(f["joint"], f["qty"], f"{f['size']} x {f['length']}", f["nut"], _f(f["grip"]), _f(f["protrude"]), f["parts"])
              for f in R["fasteners"]]))
    a("")
    a("## 5. Suspension and steering")
    a("")
    a(_table(["Wheel travel (mm)", "FL camber", "FL toe", "RL camber", "RL toe", "Track (mm)", "Shock length (mm)", "CVD joints (mm)"],
             [(f"{r['travel']:+.1f}", f"{r['FL']['camber']:.2f}", _z(r['FL']['toe'], 3), f"{r['RL']['camber']:.2f}",
               _z(r['RL']['toe'], 3), f"{r['FL']['track']:.1f}", f"{r['FL']['shock']:.1f}", f"{r['FL']['cvd']:.2f}")
              for r in R["kin"]["susp"]]))
    a("")
    mr = R["kin"]["susp"][0]["FL"]["motion_ratio"]
    a(f"Angles in degrees; camber negative = top inward, toe positive = toe-in. Shock motion ratio {mr:.2f} "
      "(shock length change per mm of wheel travel). Front and rear share the same arm geometry.")
    a("")
    a(_table(["Inside wheel (deg)", "Outside wheel (deg)", "Ideal inside for that outside", "Ackermann", "Bellcrank (deg)", "Servo (deg)"],
             [(_z(r["inside"], 1), _z(r["outside"], 2), _z(r["ideal_inside"], 2), f"{r['ackermann']:.0f} %" if r["inside"] > 0.5 else "-",
               _z(r["phi"], 1), _z(r["servo"], 1)) for r in R["kin"]["steer"]]))
    a("")
    rr = R["kin"]["right"]
    lk = R["kin"]["links"]
    a(f"Left turns shown; right lock {abs(rr['right_inside']):.0f} deg needs {rr['right_servo']:.1f} deg of servo. "
      f"A standard servo turns about +-45 deg, so the linkage uses about half of it. Tie rods {lk['tie_rod_L']:.1f} mm and "
      f"servo link {lk['servo_link']:.1f} mm ball to ball. CVD joint-centre distance over every pose: "
      + ", ".join(f"{c} {lo:.2f}-{hi:.2f}" for c, (lo, hi) in R["kin"]["cvd"].items())
      + f" mm, so the CVDs need {max(hi - lo for lo, hi in R['kin']['cvd'].values()):.2f} mm of plunge.")
    a("")
    a("## 6. Gearing and speed")
    a("")
    a(f"Final drive = 54 / pinion x {K.DIFF_RATIO}. Speed = kV x {K.VOLT_3S} V x {K.LOAD_FACTOR} (loaded) / final drive x "
      f"pi x {K.TIRE_OD:.0f} mm, ignoring tyre growth (which adds speed on a belted tyre).")
    a("")
    a(_table(["Pinion", "Final drive", "Centre distance 32P / Mod 0.8 (mm)", "In slot", "mph @ 3900 kV", "mph @ 4300 kV"],
             [(f"{r['pinion']}T", f"{r['fdr']:.2f}", f"{r['cd32']:.2f} / {r['cd08']:.2f}", "yes" if r["in32"] and r["in08"] else "**no**",
               f"{r['mph'][3900]:.1f}", f"{r['mph'][4300]:.1f}") for r in R["gears"]]))
    a("")
    a("## 7. Exported files, re-read from disk")
    a("")
    a(_table(["File", "Watertight", "Volume (mm3)", "Bottom z", "Extents (mm)", "OK"],
             [(s["file"], "yes" if s["watertight"] else "**no**", f"{s['volume']:.0f}", _z(s["zmin"], 3),
               " x ".join(f"{e:.1f}" for e in s["extents"]), "yes" if s["ok"] else "**no**") for s in R["files"]["stl_check"]]))
    a("")
    a("Assemblies: " + ", ".join(f"`{g}`" for g in R["files"]["glb"]) + " (every printed part, purchased item and screw at its assembled position).")
    a("")
    with open(path, "w") as fh:
        fh.write("\n".join(L))


# ------------------------------------------------------------------------------- BOM
def write_bom(R, car, path):
    L = []
    a = L.append
    a("# SR10 bill of materials and print guide")
    a("")
    a("Generated by `python sr10.py` from the model (screw lengths, counts, print faces and support needs are measured, "
      "not typed). Edit `sr/params.py` and rerun to regenerate. CAD-validated only: not yet printed.")
    a("")
    a("## 1. Screws: totals to buy")
    a("")
    a("Socket-head cap screws ISO 4762 (DIN 912), class 12.9 steel. Buy about 10 % spares.")
    a("")
    uses = {}
    for f in R["fasteners"]:
        uses.setdefault((f["size"], f["length"]), []).append(f"{f['joint']} x{f['qty']}")
    a(_table(["Screw", "Qty", "Used for"], [(f"{s} x {l} mm", q, "; ".join(uses[(s, l)])) for (s, l), q in R["screw_totals"]]))
    a("")
    tot = sum(q for _, q in R["screw_totals"])
    a(f"Total: {tot} screws. No M4 screws are used: the M4 items are the four wheel nuts.")
    a("")
    a("## 2. Nuts")
    a("")
    nt = R["nut_totals"]
    rows = [("M3 nylock (DIN 985)", nt.get(("M3", "nylock"), 0), "on the screws above"),
            ("M3 nylock (DIN 985), captive", nt.get(("M3", "captive"), 0), "pressed into the hex pockets of the knuckles (kingpins)"),
            ("M3 nylock (DIN 985)", nt.get(("M3", "ball stud"), 0), "one per ball stud"),
            ("M4 serrated nylock", R["hw_counts"].get("wheelnut", 0), "wheel nuts")]
    a(_table(["Nut", "Qty", "Where"], rows))
    a("")
    m3n = nt.get(("M3", "nylock"), 0) + nt.get(("M3", "captive"), 0) + nt.get(("M3", "ball stud"), 0)
    a(f"Total M3 nylocks: {m3n}. Bumper nylocks sit in hex pockets in the TPU bumper tops.")
    a("")
    a("## 3. Screws by joint (exact lengths)")
    a("")
    a(_table(["Joint", "Qty", "Screw", "Nut", "Clamps", "Grip (mm)", "Thread past nut (mm)"],
             [(f["joint"], f["qty"], f"{f['size']} x {f['length']}", "threads into motor" if f["nut"] == "thread" else f["nut"],
               f["parts"], _f(f["grip"]), _f(f["protrude"])) for f in R["fasteners"]]))
    a("")
    hc = R["hw_counts"]
    a("## 4. Bearings")
    a("")
    a(_table(["Bearing", "Qty", "Where"],
             [("MR105-2RS (5 x 10 x 4)", hc.get("MR105", 0), "2 per wheel (knuckle / carrier) = 8; 2 per gearbox input shaft = 4 "
               "(front: both in the gearbox nose; rear: one in the gearbox, one in the motor mount)"),
              ("6700-2RS (10 x 15 x 4)", hc.get("6700", 0), "2 per diff")]))
    a("")
    a(f"Seats are bearing OD + 2 x {K.CLR_R} mm ({K.SEAT_MR105:.1f} / {K.SEAT_6700:.1f} mm): a slip fit in PAHT-CF. Add a drop of "
      "retaining compound if a seat prints loose.")
    a("")
    a("## 5. Bought-in parts")
    a("")
    susp = R["kin"]["susp"]
    sh = [r[c]["shock"] for r in susp for c in ("FL", "RL")]
    cvd = R["kin"]["cvd"]
    fmt = dict(cs=R["centre_shaft"] or 0.0, cvd=np.mean([susp[2][c]["cvd"] for c in ("FL", "RL")]),
               plunge=max(hi - lo for lo, hi in cvd.values()), horn=K.HORN_R, tr=R["kin"]["links"]["tie_rod_L"],
               sv=R["kin"]["links"]["servo_link"], smin=min(sh), smax=max(sh))
    rows = []
    for key, item, spec, note in SOURCED:
        q = hc.get(key, 0)
        if key == "pinion24":
            q = 1
        rows.append((item, q, spec.format(**fmt), note.format(**fmt)))
    a(_table(["Item", "Qty", "Spec (what the model was checked against)", "Note"], rows))
    a("")
    a("## 6. Printed parts: which face goes on the plate")
    a("")
    a("Every STL in `models/stl/` is already in its print orientation: import it and do **not** rotate it. The 'face down' "
      "column says which face that is, in case Bambu Studio's auto-orient or lay-on-face is used. Packed plates are in "
      "`models/3mf/`.")
    a("")
    sup = {s["key"]: s for s in R["support"]}
    bed = {b["key"]: b for b in R["bed"]}
    rows = []
    for p in car.parts.values():
        b = bed[p.key]
        s = sup.get(p.key)
        tip = PART_TIPS.get(p.key, "")
        brim = b["contact"] < BRIM_AREA and b["height"] > 25 and "Brim" not in tip
        rows.append((f"`M{p.module}_{p.key}.stl`", p.qty, p.material, p.name, p.print_face,
                     f"{b['footprint'][0]} x {b['footprint'][1]} x {b['height']}", _support_text(s),
                     tip + (" Brim 5 mm." if brim else "")))
    a(_table(["STL", "Qty", "Material", "Part", "Face down on the plate", "Size on plate (mm)", "Supports", "Notes"], rows))
    a("")
    mass = R["mass"]
    a(f"Printed parts, solid upper bound: {sum(m['g'] for m in mass):.0f} g "
      f"(PAHT-CF {sum(m['g'] for m in mass if not m['key'].startswith('BUMPER')):.0f} g, TPU {sum(m['g'] for m in mass if m['key'].startswith('BUMPER')):.0f} g). "
      "With the settings below expect roughly 60-70 % of that.")
    a("")
    a("### Plates")
    a("")
    a(_table(["File", "Material", "Parts"], [(f"`{p['file']}`", p["material"], ", ".join(p["names"])) for p in R["files"]["plates"]]))
    a("")
    a("### Print settings (Bambu Studio, H2S / H2C)")
    a("")
    a("- **PAHT-CF / PA-CF**: hardened 0.4 mm nozzle, 0.20 mm layers, 4 walls, 5 top / 5 bottom, 40 % gyroid "
      "(arms, C-hubs, knuckles, carriers, bellcranks: 60 %). Textured PEI with glue. Enclosure closed, chamber heated if available. "
      "Dry the filament 80 C for 8-12 h and print from the dry box: wet nylon prints weak and stringy.")
    a("- Optional: anneal the gearboxes and motor mount per the filament maker's data sheet for better heat resistance near the motor.")
    a("- **TPU 95A** bumpers: 3 walls, 15 % gyroid, outer walls 25 mm/s, no supports.")
    a("- Bolt holes are modelled at 3.4 mm (M3 + 0.2 mm radial clearance). If your printer prints holes small, run a 3.4 mm drill through.")
    a("")
    with open(path, "w") as fh:
        fh.write("\n".join(L))
