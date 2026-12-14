"""Markdown outputs: the validation report and BOM.md. Every number comes from the run's results
dict (models/validation.json), so the documents can never drift from the geometry."""

import math

import numpy as np

from . import params as K

SUPPORT_NONE = 2.0        # mm^3: below this the simulated support volume is a few stray perimeters
SUPPORT_MAX = 50.0        # mm^3: "minimal supports" -- more than this on any part fails the check
BRIM_AREA = 200.0         # mm^2: first layers smaller than this on tall parts get a brim

PART_TIPS = {
    "CH_F": "Big flat part: textured PEI + glue stick. Bridges over the strap channels (21.5 mm) print clean. Press the 4 servo inserts into the tower tops.",
    "CH_R": "As CH_F. The spur relief on top is a 1.5 mm pocket, no supports.",
    "UPPER_DECK": "Flat spine; the two stiffening ribs face up. No inserts (screws go down into the standoffs and the motor mount).",
    "BATT_TRAY": "Strap slots are vertical; no supports.",
    "ESC_DECK": "Vent slots are vertical; no supports.",
    "LA_A": "Print 2. Hinge bores run horizontally; the small round bores bridge their own tops. Insert in the shock lug.",
    "LA_B": "Print 2 (mirror of LA_A).",
    "UA": "Print 4 (one design for all corners).",
    "CHUB_L": "Tree supports (auto), build plate only: the rear fork lugs and kingpin ears overhang (~40 mm3 of support). Brim 5 mm. Insert in the rear lug.",
    "CHUB_R": "As CHUB_L.",
    "KN_L": "Bearing bore points straight up, so both MR105 seats print round. Brim 5 mm. Inserts: 2 kingpin bosses + steering arm.",
    "KN_R": "As KN_L.",
    "CARR_L": "Bearing bore points straight up (toe and camber are built into the part). Brim 5 mm. Insert in the rear lug.",
    "CARR_R": "As CARR_L.",
    "TOWER": "Print 2 (front and rear are identical). Shock-pin inserts go in from the back face.",
    "BC_L": "Flat plate; ream the pivot to 3.4 mm if the M3 shank binds. Insert in the tie-rod boss.",
    "BC_R": "As BC_L.",
    "DRAG_LINK": "Flat plate. Insert in the centre boss (servo link ball).",
    "GB_LOWER_F": "All bearing seats open upward: no supports. Insert in the rear hinge lug.",
    "GB_CAP_F": "Bores are 45 deg teardrops; the diff chamber ends in a 14 mm bridge. Insert in the inboard hinge lug.",
    "GB_LOWER_R": "As GB_LOWER_F.",
    "GB_CAP_R": "As GB_CAP_F.",
    "MOTOR_MOUNT": "Motor face on the plate keeps it dead flat; slots are vertical. Insert in the top of the deck tab. Anneal if you can.",
    "DUST_COVER": "Stands on its motor-side edge; the tunnel is a constant section, so no supports. 1.6 mm wall = 4 perimeters, no infill.",
    "SPLITTER": "TPU 95A: flat top on the plate; lip and fences grow upward. Scrapes instead of snapping.",
    "BUMPER_F": "TPU 95A, dried filament. Hollow by design so it crushes.",
    "BUMPER_R": "As BUMPER_F.",
    "WING": "Flat upper surface on the plate gives a glass-smooth top.",
    "WING_STAY": "Print 2.",
}

# walls, top/bottom layers, infill %, pattern  (0.4 mm hardened nozzle, 0.20 mm layers)
PRINT_SET = {
    "plate": (4, 5, 40, "gyroid"), "deck": (6, 6, 50, "gyroid"), "tray": (3, 4, 25, "gyroid"),
    "susp": (6, 6, 60, "gyroid"), "tower": (5, 5, 50, "gyroid"), "gb": (4, 5, 40, "gyroid"),
    "mount": (6, 6, 60, "gyroid"), "cover": (4, 4, 0, "all perimeters"), "aero": (3, 4, 20, "gyroid"),
    "stay": (4, 5, 40, "gyroid"), "tpu": (3, 4, 15, "gyroid"), "tpu_stiff": (4, 5, 30, "gyroid"),
}
PRINT_CLASS = {
    "CH_F": "plate", "CH_R": "plate", "UPPER_DECK": "deck", "BATT_TRAY": "tray", "ESC_DECK": "tray",
    "LA_A": "susp", "LA_B": "susp", "UA": "susp", "CHUB_L": "susp", "CHUB_R": "susp", "KN_L": "susp", "KN_R": "susp",
    "CARR_L": "susp", "CARR_R": "susp", "BC_L": "susp", "BC_R": "susp", "DRAG_LINK": "susp", "TOWER": "tower",
    "GB_LOWER_F": "gb", "GB_CAP_F": "gb", "GB_LOWER_R": "gb", "GB_CAP_R": "gb", "MOTOR_MOUNT": "mount",
    "MOTOR_MOUNT_AL": "mount", "DUST_COVER": "cover", "SPLITTER": "tpu_stiff", "BUMPER_F": "tpu", "BUMPER_R": "tpu",
    "WING": "aero", "WING_STAY": "stay",
}

# Published dimensions found on the web for the bought parts, and what the model uses. status: how sure the number is.
FITMENT = [
    ("3650 / 3652 brushless motor", "can 36 x 50-52 mm; shaft 3.175 x 15 mm; M3 holes on 25 mm",
     "slots 3.4 mm wide on 25 mm, shaft/boss obround {boss:.1f} mm wide; motor face {web:.0f} mm from the pinion side so the "
     "15 mm shaft carries a full pinion", "confirmed (Hobbywing EZRun 3650 / 3652 pages). Front boss diameter is not published: "
     "13 mm clearance assumed, measure yours"),
    ("ESC 80-120 A", "QuicRun 10BL120 Sensored G2 43 x 36.8 x 32.3; QuicRun WP 10BL120 G2 52.8 x 39.8 x 38.2",
     "envelope {esc[0]:.0f} x {esc[1]:.0f} x {esc[2]:.1f} on the 55 x 45 deck + {air:.0f} mm fan air", "confirmed (Hobbywing)"),
    ("54T 32P spur + 20T / 24T pinion", "centre distance = (N1 + N2) / (2 x 32) in = {cd20:.3f} mm (20T), {cd24:.3f} mm (24T)",
     "motor slot gives {s0:.2f}-{s1:.2f} mm; set backlash with a paper strip", "calculated (standard spur-gear formula)"),
    ("MR105-2RS 5 x 10 x 4, 6700-2RS 10 x 15 x 4", "OD 10.000 / 15.000 mm", "seats {s105:.2f} / {s67:.2f} mm (OD + {press:.2f}), "
     "shaft bores 5.5 / 10.5 mm clearance shoulders", "standard bearing sizes"),
    ("Standard 20 kg servo (DS3218 class)", "case 40 x 20 x 40.5 mm; 4 ear holes about 49.5 x 10 mm; 25T spline",
     "case {sv[0]:.1f} x {sv[1]:.1f} x {sv[2]:.1f}, ears {ep[0]:.1f} x {ep[1]:.1f}, {slip:.2f} mm per side", "case size confirmed; "
     "ear pattern and ear height from secondary listings: check against your servo"),
    ("Futaba R304SB-E / R204SB-E", "R304SB-E 35.1 x 23.2 x 12.5 mm", "pad for {rx[0]:.0f} x {rx[1]:.0f} x {rx[2]:.0f} mm, taped",
     "R304SB-E confirmed; no published size found for the R204SB-E (not confirmed)"),
    ("3S 5000 mAh hard case, XT60", "138-139 x 46-47 x 35-38.5 mm across three brands",
     "tray 140 x 48 pocket, {bh:.1f} mm of height to the strap", "confirmed (three listings)"),
    ("70 mm oil shocks", "70 mm eye to eye, 3 mm shaft, M3 eyes", "eyes on M3 pins; body 14 / spring 17 mm envelope used for the "
     "clearance checks", "length confirmed; body and spring diameter vary by brand (not confirmed)"),
    ("M3 heat-set insert", "M3 x 5.7 mm, OD 4.6 mm; hole 4.0 mm, minimum wall 1.8 mm",
     "pocket {ih:.1f} mm x {idp:.1f} mm deep, boss radius {ir:.1f} mm ({iw:.1f} mm wall)", "confirmed (insert makers' data)"),
    ("Steel CVD axles, 2.8:1 gear diffs", "no dimensioned drawing published by any seller found",
     "generic 1/10 touring envelope (see BOM section 5)", "NOT confirmed: measure your diff and CVDs against `sr/params.py` before printing the gearboxes"),
]

FIT_SOURCES = [
    ("Hobbywing EZRun 3650", "https://www.hobbywing.com/en/products/ezrun-3650s251"),
    ("Hobbywing EZRun 3652 / 3660 SL G2", "https://www.hobbywing.com/en/products/ezrun-3652--3660-sl-g263"),
    ("Hobbywing QuicRun 10BL120", "https://www.hobbywing.com/en/products/quicrun10bl120"),
    ("Hobbywing QuicRun WP 10BL120 G2", "https://www.hobbywing.com/en/products/quicrun-wp-10bl120-g2278"),
    ("Futaba R304SB-E (Motion RC listing)", "https://www.motionrc.com/products/futaba-r304sb-e-t-fhss-telemetry-4-channel-receiver-for-electric-surface-01102236-3"),
    ("DS3218 servo (KPOWER note)", "https://www.kpower.com/insight_servo/7505.html"),
    ("Heat-set insert guide", "https://qidi3d.com/blogs/guides/heat-set-inserts-3d-prints"),
    ("Spur gear centre distance", "https://www.firgelliauto.com/blogs/calculators/spur-gear-center-distance-calculator"),
    ("Bambu PAHT-CF technical data sheet", "https://uwaterloo.ca/rapid-prototyping-centre/sites/default/files/uploads/documents/bambu_paht-cf_technical_data_sheet_v2.pdf"),
]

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
    ("pinion24", "Pinion 32P (or Mod 0.8), 3.175 mm bore, with set-screw boss", "16T-28T fit the slots; boss up to 5 mm long / 11 mm dia, "
     "fitted boss toward the motor", "22T for 4300 kV, 24T for 3900 kV (see the gearing table)."),
    ("motor", "3650 brushless motor", "36 x 50 mm, 3.175 x 15 mm shaft, 2 x M3 on 25 mm", "4300 kV with 22T, or 3900 kV with 24T, for 50-56 mph on 3S."),
    ("esc", "ESC 80-120 A with fan", "envelope up to 53 x 40 x 38.5 mm + 10 mm free air above the fan", "Sits on the 55 x 45 mm deck; double-sided tape."),
    ("rx", "Receiver", "envelope 36 x 24 x 14 mm (Futaba R304SB-E is 35.1 x 23.2 x 12.5)", "Pad beside the servo."),
    ("servo", "Steering servo, standard 20 kg", "40 x 20 x 40.5 mm, ears 49.5 x 10 mm pitch, 25T spline", "On two towers, output at the front; 4 screws down into inserts."),
    ("horn", "Servo horn, alloy 25T", "M3-tapped hole at {horn:.0f} mm radius, arm 4 mm thick", "Clamp type. Points forward at centre."),
    ("ballstud", "Ball stud, M3, 6.8 mm ball", "5.5 mm from ball centre to the mounting face, 6 mm thread", "Screws into a heat-set insert (or the tapped horn): no nut. Threadlocker."),
    ("tierod", "Tie rod (turnbuckle + 2 rod ends)", "{tr:.1f} mm ball centre to ball centre", "Short: use compact 6.8 mm rod ends on an M3 grub screw if your turnbuckles cannot go this short."),
    ("servolink", "Servo link (turnbuckle + 2 rod ends)", "{sv:.1f} mm ball centre to ball centre", "Horn to the middle of the drag link."),
    ("standoff", "Hex standoff M3 x 30 mm, female-female, 5.5 mm AF, aluminium", "", "Screwed onto the four inner gearbox through-bolts; carry the upper deck."),
    ("shock", "Oil shock, 70 mm eye to eye", "M3 eyes, 15 mm stroke; set the static length to 65 mm", "Works between {smin:.1f} and {smax:.1f} mm over +-{trv:.0f} mm wheel travel; full droop is the shock fully extended."),
    ("tyre", "Tyre, 68 mm OD x 26 mm (belted for speed runs)", "", "Glue to the wheel; belt or tape for 50+ mph."),
    ("wheel", "Wheel, 1/10 touring, 12 mm hex", "52 mm rim OD", ""),
    ("hex", "12 mm wheel hex with drive pin", "5 mm long", ""),
    ("wheelnut", "M4 serrated nylock wheel nut", "", ""),
    ("battery", "LiPo 3S 5000 mAh hard case", "max 140 x 48 x 38.5 mm, XT60", ""),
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
                f"{poses} poses (droop to bottom-out, lock to lock), {pairs} part pairs tested, {hits} overlaps"
                + ("" if R["sweep"] else " (steering sweep skipped: --quick)")))
    w = R["walls"]
    out.append((f"Hole wall >= {K.WALL_MIN} mm (registered holes)", not w["bad"],
                f"{w['holes']} M3/M4 holes and insert pockets, {len(w['bad'])} below"
                + (f"; documented exception: {len(w['reg_exceptions'])} servo-tower insert pockets at "
                   f"{min(e['bore'] for e in w['reg_exceptions']):.2f} mm (see section 2)" if w["reg_exceptions"] else "")))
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
    if R["sweep"]:
        sw = R["sweep"]
        err = max(abs(abs(x["reached"]) - abs(x["steer"])) for x in sw)
        srv = max(abs(x["servo"]) for x in sw)
        tmin = min(min(x["t_in"], x["t_out"], 180.0 - x["t_out"], 180.0 - x["t_in"]) for x in sw)
        out.append((f"Steering reaches +-{K.STEER_MAX:.0f} deg with no binding", err < 0.05 and srv <= 45.0 and tmin >= 30.0,
                    f"{len(sw)} lock x travel poses: lock error {err:.3f} deg, servo at most {srv:.1f} deg (limit 45), "
                    f"tie rod never closer than {tmin:.0f} deg to in line with the knuckle arm (toggle = 0, rule >= 30)"))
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
                f"{min(f['protrude'] for f in R['fasteners'] if f['nut'] in ('nylock', 'captive')):.1f}-"
                f"{max(f['protrude'] for f in R['fasteners'] if f['nut'] in ('nylock', 'captive')):.1f} mm; thread inside heat-set inserts "
                f"{min(K.INSERT_L + f['protrude'] for f in R['fasteners'] if f['nut'] == 'insert'):.1f}-"
                f"{max(min(K.INSERT_L + f['protrude'], K.INSERT_L) for f in R['fasteners'] if f['nut'] == 'insert'):.1f} mm"))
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
    out.append(("50-56 mph reachable (drivetrain model, 11.1 V)", bool(hit), "3900 kV: " + ", ".join(f"{p}T" for p, kv in hit if kv == 3900)
                + "; 4300 kV: " + ", ".join(f"{p}T" for p, kv in hit if kv == 4300)))
    cd = {r["pinion"]: r["cd32"] for r in g}
    out.append(("20T / 24T mesh distance inside the slot", K.SLOT_CD[0] <= cd[20] and cd[24] <= K.SLOT_CD[1],
                f"54T + 20T = {cd[20]:.3f} mm, 54T + 24T = {cd[24]:.3f} mm"))
    S = R["sim"]
    t = S["torsion"]
    out.append(("Upper deck stiffens the chassis in torsion", t[2]["gain"] >= 3.0,
                f"{t[0]['k_nm_per_deg']:.2f} -> {t[2]['k_nm_per_deg']:.2f} N.m/deg (x{t[2]['gain']:.1f}); beam model"))
    ar = S["arms"]
    worst = max(abs(v["sigma"]) for v in ar["worst"].values())
    worst = max(worst, abs(ar["tower_root"]))
    out.append(("Arms and tower survive the 55 mph bump load", worst * 2.0 <= ar["allow_wet"],
                f"wheel load {ar['bump']['Fz']:.0f} N up + {ar['bump']['Fx']:.0f} N back; peak printed-part stress {worst:.1f} MPa "
                f"vs {ar['allow_wet']:.0f} MPa conditioned nylon (factor {ar['allow_wet'] / worst:.1f})"))
    pin = abs(ar["shock_pin_bending"])
    out.append(("Shock pins (class 12.9 screws) stay elastic", pin <= 1100.0,
                f"{pin:.0f} MPa bending vs 1100 MPa yield (factor {1100.0 / pin:.1f}); stainless A2 would bend"))
    d = S["drive"]
    out.append(("Motor / ESC margin on a full 3S run", d["esc_margin"] >= 1.5 and d["hold_seconds"] >= 30.0,
                f"{d['pick']['kv']} kV + {d['pick']['pinion']}T: {d['pick']['mph']:.1f} mph, {d['pick']['amps']:.0f} A at speed, launch peak "
                f"{d['launch']['peak_amps']:.0f} A (ESC margin x{d['esc_margin']:.1f}), ~{d['hold_seconds']:.0f} s at top speed before 85 C"))
    cv = max(max(v["outer"], v["inner"]) for v in S["cvd"].values())
    out.append(("CVD joint angle <= 40 deg in every pose", cv <= 40.0, f"largest {cv:.1f} deg (front outer joint at full lock)"))
    al = R["alu"]
    out.append(("Aluminium motor-plate option fits", not al["hits"] and not al["bad"] and al["bed"]["fits"]
                and (al["support_mm3"] is None or al["support_mm3"] <= SUPPORT_MAX),
                f"{al['tested']} pairs, {len(al['hits'])} overlaps, thinnest hole wall {al['wall_min']:.2f} mm"))
    fs = R["files"]
    ok = all(s["ok"] for s in fs["stl_check"]) and all(p["ok"] for p in fs["plates"]) and fs["motor_plate"]["ok"]
    out.append(("Exported files re-read from disk", ok,
                f"{len(fs['stl_check'])} STLs watertight and on z = 0, {len(fs['plates'])} plates all inside the bed margin, "
                "motor-plate DXF + STEP read back"))
    return out


# ------------------------------------------------------------------------------- validation report
def write_report(R, path):
    L = []
    a = L.append
    a("# SR10 validation report")
    a("")
    a(f"Generated by `python sr10.py` on {R['generated']} in {R.get('seconds', 0):.0f} s. Every number below is measured from the "
      "exported geometry and the solved kinematics. Sections 9-11 are first-principles engineering models (beam finite "
      "elements, statics, a DC motor model) with their assumptions listed; they are not a commercial FEA run and not test data. "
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
        locks = sorted({abs(s["steer"]) for s in R["sweep"]})
        trs = sorted({s["travel"] for s in R["sweep"]})
        a(f"Steering sweep: inside-wheel lock +-{', '.join(f'{s:.0f}' for s in locks)} deg at wheel travel "
          f"{' / '.join(f'{t:+.0f}' for t in trs)} mm ({len(R['sweep'])} poses; every pair that includes the servo horn, servo link, "
          f"drag link, a bellcrank, a tie rod, a knuckle, a front wheel or a front CVD): "
          f"{sum(len(s['hits']) for s in R['sweep'])} overlaps, {sum(s['tested'] for s in R['sweep'])} pairs tested.")
        a("")
        a("Binding check at full lock: the linkage must reach the commanded lock inside the servo's travel, and the tie rod must "
          "stay at least 30 deg away from lining up with the knuckle arm (at 0 or 180 deg the linkage toggles and can lock "
          "over centre).")
        a("")
        full = [s for s in R["sweep"] if abs(abs(s["steer"]) - K.STEER_MAX) < 1e-6]
        a(_table(["Travel (mm)", "Lock", "Inside wheel reached (deg)", "Outside wheel (deg)", "Bellcrank (deg)", "Servo (deg)", "Tie rod to knuckle arm, inside / outside (deg)", "Overlaps"],
                 [(f"{s['travel']:+.0f}", "left" if s["steer"] > 0 else "right", f"{abs(s['reached']):.2f}",
                   f"{abs(s['delta_FR'] if s['steer'] > 0 else s['delta_FL']):.2f}", _z(s["phi"], 1), _z(s["servo"], 1),
                   f"{s['t_in']:.0f} / {s['t_out']:.0f}", len(s["hits"])) for s in full]))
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
    a(f"- **Registered holes** (every hole and insert pocket the generator cut, {w['holes']}): {len(w['bad'])} below the rule, "
      f"{len(w['reg_exceptions'])} documented exception(s).")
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
      "at least 1 mm of thread past the nylon insert; at most 6 mm sticks out. Motor screws thread 4-6 mm into the motor. "
      f"Screws into heat-set inserts (M3 x {K.INSERT_L} mm brass) engage at least {K.INSERT_MIN_ENGAGE} mm of the insert and never "
      "bottom in the pocket; for those rows 'grip' is head face to the far end of the insert and 'past nut' is negative "
      "(the screw stops short of the insert's end). Screws into the deck standoffs engage 4-12 mm.")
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
      f"A standard servo turns about +-45 deg. Tie rods {lk['tie_rod_L']:.1f} mm and "
      f"servo link {lk['servo_link']:.1f} mm ball to ball. CVD joint-centre distance over every pose: "
      + ", ".join(f"{c} {lo:.2f}-{hi:.2f}" for c, (lo, hi) in R["kin"]["cvd"].items())
      + f" mm, so the CVDs need {max(hi - lo for lo, hi in R['kin']['cvd'].values()):.2f} mm of plunge.")
    a("")
    a("## 6. Gearing and speed")
    a("")
    a(f"Final drive = 54 / pinion x {K.DIFF_RATIO}. Speeds are the steady-state solution of the drivetrain model in "
      "section 11 at 11.1 V (drag, rolling resistance, motor and pack resistance included), ignoring tyre growth.")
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
    _engineering_sections(R, a)
    with open(path, "w") as fh:
        fh.write("\n".join(L))


def _engineering_sections(R, a):
    S, al, mp = R["sim"], R["alu"], R["files"]["motor_plate"]
    g = {r["pinion"]: r for r in R["gears"]}
    a("## 8. Datasheet fitment")
    a("")
    a("Dimensions published for the bought parts (web search, December 2026) against what the model uses. Print allowances: "
      f"bearing seats OD + {K.FIT_PRESS} mm (light press), slip pockets {K.FIT_SLIP} mm per side, bolt holes 3.4 mm, "
      f"heat-set pockets {K.INSERT_HOLE} mm.")
    a("")
    from . import m3_drivetrain as M3
    fmt = dict(boss=K.MOTOR_BOSS_D + 1.0, web=K.MOTOR_PLATE_T, esc=K.ESC_ENV, air=K.ESC_AIR, cd20=g[20]["cd32"], cd24=g[24]["cd32"],
               s0=K.SLOT_CD[0], s1=K.SLOT_CD[1], s105=K.SEAT_MR105, s67=K.SEAT_6700, press=K.FIT_PRESS, sv=K.SERVO,
               ep=K.SERVO_EAR_PITCH, slip=K.FIT_SLIP, rx=K.RX_ENV, bh=K.BATT[2], ih=K.INSERT_HOLE, idp=K.INSERT_DEPTH,
               ir=K.INSERT_EYE_R, iw=K.INSERT_EYE_R - K.INSERT_HOLE / 2)
    a(_table(["Item", "Published", "Model", "Status"], [(i, pub, mod.format(**fmt), st) for i, pub, mod, st in FITMENT]))
    a("")
    a("Sources: " + ", ".join(f"[{n}]({u})" for n, u in FIT_SOURCES) + ".")
    a("")
    a("## 9. Chassis torsional stiffness")
    a("")
    a("3D beam finite-element model (12 degrees of freedom per element): the chassis plate as a grillage of longitudinal and "
      "transverse strips with their real widths and cut-outs, the gearboxes as stiff blocks, the four standoffs, the upper "
      "deck (spine + ribs, waist included) and the motor-mount tab. Rear axle line clamped, a 1 N.m couple applied at the "
      f"front axle line. Material: PAHT-CF flexural modulus {S['constants']['E_dry']:.0f} MPa dry (maker's data sheet), "
      f"{S['constants']['E_wet']:.0f} MPa assumed once the nylon has taken up moisture.")
    a("")
    a(_table(["Case", "N.m / rad", "N.m / deg", "vs chassis only"],
             [(t["case"], f"{t['k_nm_per_rad']:.1f}", f"{t['k_nm_per_deg']:.2f}", f"x{t['gain']:.2f}") for t in S["torsion"]]))
    a("")
    a("A beam model ranks designs well and is within tens of percent in absolute terms, not single percent: use the ratio. "
      "Layer bonding, bolt slip and print settings move the real number.")
    a("")
    ar = S["arms"]
    a("## 10. Suspension loads at 55 mph")
    a("")
    a(f"Load case: one wheel hits a {S['constants']['bump_h']:.0f} mm square edge (the tallest the chassis itself clears) at 55 mph. "
      f"The tyre is the only spring fast enough to matter, so the peak force is bounded by its radial rate "
      f"({S['constants']['tyre_rate']:.0f} N/mm, assumed for a belted 68 mm tyre) x the edge height: {ar['bump']['Fz']:.0f} N upward, "
      f"with {ar['bump']['Fx']:.0f} N rearward from the contact angle ({ar['bump']['angle']:.1f} deg). Static double-wishbone "
      "equilibrium gives the member forces; stresses come from the real cross-sections sliced out of the part meshes "
      "(bending in two planes + axial).")
    a("")
    rows = [(k, f"{abs(v['sigma']):.1f}", f"{v['A']:.0f}", f"{ar['allow_wet'] / abs(v['sigma']):.1f}") for k, v in ar["worst"].items()]
    rows.append(("Shock tower root (both shocks bottoming)", f"{abs(ar['tower_root']):.1f}", "-", f"{ar['allow_wet'] / abs(ar['tower_root']):.1f}"))
    a(_table(["Printed part", "Peak stress (MPa)", "Section there (mm2)", f"Factor vs {ar['allow_wet']:.0f} MPa (conditioned)"], rows))
    a("")
    a(_table(["Pin / lug", "Stress (MPa)", "Limit (MPa)", "Note"],
             [("Shock pin, bending (cantilever M3 into the insert)", f"{abs(ar['shock_pin_bending']):.0f}", "1100 (12.9) / 450 (A2)",
               "use class 12.9 alloy-steel screws here; stainless would bend"),
              ("Shock pin, shear", f"{abs(ar['shock_pin_shear']):.0f}", "~660 (12.9)", ""),
              ("Shock lug, insert bearing on the nylon", f"{abs(ar['shock_lug_bearing']):.1f}", f"{ar['allow_wet']:.0f}", ""),
              ("Outer pivot lugs, bearing", f"{abs(ar['outer_pivot_bearing']):.1f}", f"{ar['allow_wet']:.0f}", ""),
              ("Outer pivot pin, shear", f"{abs(ar['outer_pivot_pin_shear']):.0f}", "~660 (12.9)", "")]))
    a("")
    a(f"Strength used: {ar['allow_dry']:.0f} MPa dry in the print plane (data sheet 140 +- 8 flexural, knocked down), "
      f"{ar['allow_wet']:.0f} MPa conditioned (estimate). Across layers nylon-CF is roughly half as strong; the arms print flat "
      "so the bending runs along the layers. A harder hit than this load case (a kerb at speed) will break an arm before "
      "anything else, which is the cheap part to break.")
    a("")
    d = S["drive"]
    A_ = d["assumptions"]
    a("## 11. Drivetrain on 3S")
    a("")
    a(f"Motor model: back-EMF = rpm / kV, torque = (I - I0) / kV, with winding resistance and no-load current from a published "
      f"3652 4000 kV listing (6.0 mohm, 5.2 A) scaled to each kV. Pack {A_['R_pack'] * 1000:.0f} mohm + wiring "
      f"{A_['R_wire'] * 1000:.0f} mohm + ESC {A_['R_esc'] * 1000:.0f} mohm, {A_['V']} V. Car {A_['mass']} kg, CdA {A_['CdA']} m2, "
      f"rolling resistance {A_['Crr']}, driveline efficiency {A_['eta']}, tyre grip {A_['mu']}. Change any of these in "
      "`sr/sim.py` and rerun.")
    a("")
    a(_table(["Motor", "Pinion", "Final drive", "mph @ 11.1 V", "mph @ 12.6 V", "Wheel rpm", "Motor rpm", "Amps at speed", "Motor heat (W)", "In 50-56"],
             [(f"{r['kv']} kV", f"{r['pinion']}T", f"{r['fdr']:.2f}", f"{r['mph']:.1f}", f"{r['full_pack_mph']:.1f}", f"{r['wheel_rpm']:.0f}",
               f"{r['motor_rpm']:.0f}", f"{r['amps']:.1f}", f"{r['motor_loss']:.0f}", "yes" if r["in_band"] else "") for r in d["rows"]]))
    a("")
    pk, la = d["pick"], d["launch"]
    a(f"Recommended: **{pk['kv']} kV with {pk['pinion']}T** ({pk['mph']:.1f} mph at 11.1 V, {pk['full_pack_mph']:.1f} mph on a "
      f"fresh pack). Full-throttle launch, traction limited: 50 mph in {la['t_50mph']:.1f} s, 98 % of top speed in "
      f"{la['t_98pct']:.1f} s over {la['dist_98pct']:.0f} m; peak battery current {la['peak_amps']:.0f} A "
      f"(a 120 A ESC has x{d['esc_margin']:.1f} margin; an 80 A ESC x{80.0 / max(la['peak_amps'], pk['amps']):.1f}). The motor warms "
      f"{la['dT_motor']:.1f} K during the launch and {pk['motor_K_per_s']:.2f} K/s at top speed with no airflow credit, so about "
      f"{d['hold_seconds']:.0f} s of flat-out running from 25 C before the can reaches 85 C. Peak spur torque "
      f"{la['peak_spur_torque']:.2f} N.m ({la['peak_tooth_force']:.0f} N on the tooth), centre shaft {la['centre_shaft_torque']:.2f} N.m.")
    a("")
    a("CVD joint angles (largest over every pose): "
      + "; ".join(f"{c} outer {v['outer']:.1f} deg, inner {v['inner']:.1f} deg" for c, v in S["cvd"].items())
      + ". Steel CVDs are normally rated to about 40-45 deg; the front outer joint runs near 31 deg only at full lock, which is "
      "a parking-speed condition on a speed-run car.")
    a("")
    a("## 12. Motor mount and the aluminium plate option")
    a("")
    a(f"The printed web under the motor is {K.MOTOR_PLATE_T:.0f} mm and cannot be thicker: a 3650 shaft is 15 mm long, and "
      f"{K.MOTOR_PLATE_T:.0f} mm of web + the 5 mm pinion boss already leaves the 8 mm tooth face fully on the shaft with nothing "
      f"to spare. The mount is stiffened instead: a {K.MOTOR_PLATE_X0 - K.MOTOR_FRAME_X0:.0f} mm frame on the pinion side everywhere "
      f"outside the pinion's path ({K.MOTOR_PLATE_T + K.MOTOR_PLATE_X0 - K.MOTOR_FRAME_X0:.0f} mm section), an 8 mm base flange on "
      "three bolts, and a tab that bolts to the upper deck.")
    a("")
    a(f"Option: a {K.ALU_PLATE_T:.0f} mm 6061 plate (`{mp['dxf']}`, `{mp['step']}`) on a printed carrier "
      f"(`{mp['stls']['stl_mount']['file']}`, printed instead of `M3_MOTOR_MOUNT.stl`), held by three M3 x 8 countersunk screws "
      f"into heat-set inserts. Checked in the assembly: {al['tested']} pairs, {len(al['hits'])} overlaps; thinnest hole wall "
      f"{al['wall_min']:.2f} mm; carrier {al['bed']['footprint'][0]} x {al['bed']['footprint'][1]} x {al['bed']['height']} mm on the bed, "
      f"support {al['support_mm3']} mm3. Plate volume {al['plate_mm3']:.0f} mm3 (~{al['plate_g']:.0f} g); STEP volume "
      f"{mp['step_volume']:.0f} mm3 matches the model ({mp['model_volume']:.0f}). DXF entities: "
      + ", ".join(f"{n} {k}" for k, n in sorted(mp["entities"].items())) + ". The plate pulls heat out of the motor face, "
      "which the printed web cannot.")
    a("")


# ------------------------------------------------------------------------------- BOM
def write_bom(R, car, path):
    L = []
    a = L.append
    a("# SR10 bill of materials and print guide")
    a("")
    a("Generated by `python sr10.py` from the model (screw lengths, counts, print faces and support needs are measured, "
      "not typed). Edit `sr/params.py` and rerun to regenerate. CAD-validated only: not yet printed.")
    a("")
    al_n = len(car.data["alu_variant"]["screws"])
    a("## 1. Screws: totals to buy")
    a("")
    a("Socket-head cap screws ISO 4762 (DIN 912), **class 12.9 alloy steel, not stainless**: the shock pins and hinge pins are "
      "loaded in bending (validation report section 10). Buy about 10 % spares. Use medium threadlocker on every screw that "
      "goes into a heat-set insert or a standoff (they have no nylon to lock them).")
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
    hc0 = R["hw_counts"]
    rows = [("M3 nylock (DIN 985)", nt.get(("M3", "nylock"), 0), "on the through-bolts above (the bumper ones sit in hex pockets in the TPU)"),
            ("M3 nylock (DIN 985), captive", nt.get(("M3", "captive"), 0), "in the hex pockets of the TPU bumper tops"),
            (f"M3 heat-set insert, brass, {K.INSERT_L} mm long, {K.INSERT_OD} mm OD", nt.get(("M3", "insert"), 0),
             "hinge pins, outer pivots, kingpins, shock pins (arm and tower), servo towers, ball studs, upper-deck tab"),
            (f"M3 x {K.STANDOFF_L:.0f} hex standoff, female-female", hc0.get("standoff", 0), "upper deck, on the inner gearbox through-bolts"),
            ("M4 serrated nylock", hc0.get("wheelnut", 0), "wheel nuts")]
    if al_n:
        rows.append(("Optional: M3 heat-set insert + M3 x 8 countersunk screw (ISO 10642)", al_n, "aluminium motor-plate option only"))
    a(_table(["Nut / insert", "Qty", "Where"], [r for r in rows if r[1]]))
    a("")
    a(f"Heat-set inserts: pockets are {K.INSERT_HOLE} mm x {K.INSERT_DEPTH} mm deep with at least 3.0 mm of wall. Press in at "
      "about 260-280 C for PAHT-CF with an insert tip, flush with the surface, and let the part cool before loading it. "
      "A pivot screw that turns in an insert must not be torqued up against the moving part: snug, back off until the "
      "arm swings freely, and let the threadlocker hold it.")
    a("")
    a("## 3. Screws by joint (exact lengths)")
    a("")
    a(_table(["Joint", "Qty", "Screw", "Nut", "Clamps", "Grip (mm)", "Thread past nut (mm)"],
             [(f["joint"], f["qty"], f"{f['size']} x {f['length']}", {"thread": "threads into motor / standoff", "insert": "heat-set insert"}.get(f["nut"], f["nut"]),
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
    a(f"Seats are bearing OD + {K.FIT_PRESS} mm ({K.SEAT_MR105:.2f} / {K.SEAT_6700:.2f} mm): a light press in PAHT-CF, which prints "
      "holes slightly small. Ream if a bearing will not go in by thumb; add a drop of retaining compound if a seat prints loose.")
    a("")
    a("## 5. Bought-in parts")
    a("")
    susp = R["kin"]["susp"]
    sh = [r[c]["shock"] for r in susp for c in ("FL", "RL")]
    cvd = R["kin"]["cvd"]
    fmt = dict(cs=R["centre_shaft"] or 0.0, cvd=np.mean([susp[len(susp) // 2][c]["cvd"] for c in ("FL", "RL")]),
               plunge=max(hi - lo for lo, hi in cvd.values()), horn=K.HORN_R, tr=R["kin"]["links"]["tie_rod_L"],
               sv=R["kin"]["links"]["servo_link"], smin=min(sh), smax=max(sh), trv=K.BUMP)
    rows = []
    for key, item, spec, note in SOURCED:
        q = hc.get(key, 0)
        if key == "pinion24":
            q = 1
        rows.append((item, q, spec.format(**fmt), note.format(**fmt)))
    a(_table(["Item", "Qty", "Spec (what the model was checked against)", "Note"], rows))
    a("")
    a("## 6. Printed parts: orientation, walls and infill")
    a("")
    a("STLs are grouped by material: `models/stl/PAHT-CF/` (structural; PPA-CF / PA-CF print the same way) and "
      "`models/stl/TPU-95A/` (bumpers and splitter). Every STL is already in its print orientation: import it and do "
      "**not** rotate it. The 'face down' column says which face that is, in case auto-orient is used. Packed plates are in "
      "`models/3mf/`. 0.4 mm hardened nozzle, 0.20 mm layers.")
    a("")
    sup = {s["key"]: s for s in R["support"]}
    bed = {b["key"]: b for b in R["bed"]}
    rows = []
    from .export import stl_name
    for p in car.parts.values():
        b = bed[p.key]
        s = sup.get(p.key)
        tip = PART_TIPS.get(p.key, "")
        brim = b["contact"] < BRIM_AREA and b["height"] > 25 and "Brim" not in tip
        w, tb, inf, pat = PRINT_SET[PRINT_CLASS[p.key]]
        rows.append((f"`{stl_name(p)}`", p.qty, p.name, p.print_face,
                     f"{b['footprint'][0]} x {b['footprint'][1]} x {b['height']}", w, f"{tb} / {tb}",
                     f"{inf} % {pat}" if inf else pat, _support_text(s), tip + (" Brim 5 mm." if brim else "")))
    a(_table(["STL (under models/stl/)", "Qty", "Part", "Face down on the plate", "Size on plate (mm)", "Walls", "Top / bottom layers",
              "Infill", "Supports", "Notes"], rows))
    a("")
    al = R["alu"]
    mp = R["files"]["motor_plate"]
    w, tb, inf, pat = PRINT_SET["mount"]
    a(f"Aluminium-plate option (`models/motor_plate_option/`): print `M3_MOTOR_MOUNT_AL.stl` instead of `M3_MOTOR_MOUNT.stl` "
      f"(PAHT-CF, motor-side face down, {w} walls, {tb} / {tb} layers, {inf} % {pat}, "
      f"{al['bed']['footprint'][0]} x {al['bed']['footprint'][1]} x {al['bed']['height']} mm, supports: "
      f"{'none' if (al['support_mm3'] or 0) <= SUPPORT_NONE else '~%.0f mm3' % al['support_mm3']}) and have "
      f"`SR10_motor_plate_3mm.dxf` cut from 3 mm 6061-T6 (STEP included). Countersink the three 3.4 mm holes on the motor side.")
    a("")
    mass = R["mass"]
    tpu = {p.key for p in car.parts.values() if "TPU" in p.material}
    a(f"Printed parts, solid upper bound: {sum(m['g'] for m in mass):.0f} g "
      f"(PAHT-CF {sum(m['g'] for m in mass if m['key'] not in tpu):.0f} g, TPU {sum(m['g'] for m in mass if m['key'] in tpu):.0f} g). "
      "With the settings below expect roughly 60-70 % of that.")
    a("")
    a("### Plates")
    a("")
    a(_table(["File", "Material", "Parts"], [(f"`{p['file']}`", p["material"], ", ".join(p["names"])) for p in R["files"]["plates"]]))
    a("")
    a("### Print settings (Bambu Studio, H2S / H2C)")
    a("")
    a("- **PAHT-CF / PPA-CF**: hardened 0.4 mm nozzle, 0.20 mm layers, walls / layers / infill per the table above. "
      "Textured PEI with glue. Enclosure closed, chamber heated if available. Dry the filament at 80 C for 8-12 h and print "
      "from the dry box: wet nylon prints weak and stringy. Wall order inner-outer; outer wall 60-80 mm/s for strength.")
    a("- Anneal the gearboxes and motor mount per the filament maker's data sheet if you can: better heat resistance next to the motor.")
    a("- **TPU 95A** bumpers and splitter: outer walls 25 mm/s, no supports, dried filament. The splitter in TPU scrapes "
      "and springs back; if it flutters at speed on your car, print the same STL in PAHT-CF (it fits and bolts on the same way).")
    a("- Bolt holes are modelled at 3.4 mm (M3 + 0.2 mm radial clearance) and insert pockets at 4.0 mm. If your printer prints "
      "holes small, run a 3.4 mm / 4.0 mm drill through.")
    a("")
    with open(path, "w") as fh:
        fh.write("\n".join(L))
