"""Paper stress test of the V8 display engine: loads on the moving parts and margins of the
controller circuit, worked out from config.py, the routed board and the part datasheets.

    python3.13 tools/stress_test.py          -> docs/STRESS_TEST.md
    (run /usr/bin/python3 tools/pcb/board_stats.py first if the board changed)

This is calculation, not a physical test: it shows where the design is thin so the real
tests on engine #1 (section "Tests to run on engine #1" of the report) look in the right
places. Every strength figure below is a conservative textbook value for printed plastic,
not a measurement of our filament.

Verdicts: PASS (margin 2 or more) | WATCH (works, thin margin or needs a real test) |
FIXED (was a problem, changed in this revision) | OPEN (a problem, change planned).
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import config as C  # noqa: E402

PI = math.pi

# ---------------------------------------------------------------------------------------
# assumptions (all in one place)
# ---------------------------------------------------------------------------------------
MOTOR_HOLD_NM = 0.40          # 17HS4401S holding torque at its rated 1.7 A per phase
MOTOR_RATED_A = 1.7
MOTOR_R_OHM = 1.5             # per phase
RUN_MA = C.MOTOR_RUN_MA       # RMS, set over UART
MIN_MA = 280                  # below this the TMC2209 cannot regulate in its silent mode (config.h MOTOR_MIN_MA)
JAM_FIRST_NM = 0.98           # first moment of a dead stop from 120 RPM, at the crank: simulated, docs/SIMULATION.md
DRAG_NM = 0.05                # guess of the torque to turn a run-in engine at the crank; MEASURE IT
HAND_FORCE_N = 20.0           # a firm push while assembling
HAND_LEVER_MM = 40.0          # ... on a crank segment sticking out from a pin
BELT_PRETENSION_N = (10.0, 25.0)   # per span: finger-loose / properly tight
# printed plastic, MPa: (along the layers, across the layers = between layers)
STRENGTH = dict(PLA=(50.0, 25.0), PETG=(45.0, 20.0), ASA=(40.0, 18.0))
SHEAR_BETWEEN_LAYERS = dict(PLA=20.0, PETG=18.0, ASA=16.0)
COMPRESSION = dict(PLA=55.0, PETG=45.0, ASA=45.0)
FATIGUE_FRACTION = 0.35       # endurance limit / static strength, printed plastic, rotating bending
E_PLASTIC = 2000.0            # MPa
STEEL_303_YIELD = 240.0       # MPa
STEEL_E = 200000.0
HSS_ROD_YIELD = 1000.0        # 3 mm HSS / ground rod, conservative

rows = []                     # (area, id, check, numbers, verdict, action)


def add(area, cid, check, numbers, verdict, action=""):
    rows.append((area, cid, check, numbers, verdict, action))


def verdict(sf, watch=1.3, good=2.0):
    return "PASS" if sf >= good else ("WATCH" if sf >= watch else "OPEN")


def bend_stress(m_nmm, d):
    return 32.0 * m_nmm / (PI * d ** 3)


def torsion_stress(t_nmm, d):
    return 16.0 * t_nmm / (PI * d ** 3)


# ---------------------------------------------------------------------------------------
# loads
# ---------------------------------------------------------------------------------------
def motor_torque(ma):
    # Holding torque is rated with 1.7 A in BOTH phases (a current vector of 1.7 x 1.41 A).
    # Microstepping with an RMS setting of I gives a vector of I x 1.41, so the torque is
    # T_hold x I_rms / 1.7. (The first version of this file had it 1.41x too high; the
    # whole-engine simulation, tools/simulate_engine.py, caught it.)
    return MOTOR_HOLD_NM * (ma / 1000.0) / MOTOR_RATED_A


T_MOTOR = motor_torque(RUN_MA)
T_STALL = T_MOTOR * C.DRIVE_RATIO                    # N m at the crank, belt loss ignored
T_STALL_NMM = T_STALL * 1000.0
rpm_max = C.ENGINE_RPM[1]
omega = rpm_max * 2 * PI / 60.0
r, L = C.CRANK_R, C.ROD_LENGTH
piston_g = 12.0 + 1.1 + 2 * 0.4 + 3.0 / 3            # piston + pin + lug bushings + 1/3 of the rod
a_max = r / 1000.0 * omega ** 2 * (1 + r / L)
f_inertia = piston_g / 1000.0 * a_max

add("Loads", "L1", "Motor torque at the crank if the engine jams",
    f"{RUN_MA} mA RMS -> {T_MOTOR:.2f} N m at the motor x {C.DRIVE_RATIO:.0f} belt ratio = **{T_STALL:.2f} N m**",
    "INFO", "This, not speed, is the biggest load in the engine.")
add("Loads", "L1b", "... in the first moment, when the crank stops dead at speed",
    f"the driver's silent mode sets a voltage, and the current only comes down to {RUN_MA} mA after that: up to **{JAM_FIRST_NM:.2f} N m** at the crank "
    f"({JAM_FIRST_NM / T_STALL:.1f} times L1) from 120 RPM, 0.44 N m from 20 RPM (simulated, not measured)",
    "WATCH", "Firmware 1.4.0 ends this push within 0.1 s (before: about 0.4 s). C1 and C2 below are for L1. In this first moment they are over the limit: "
             "the press fit, the pin screws and the belt have to take it. The crank of the 50 must be designed for it.")
add("Loads", "L2", f"Piston inertia force at {rpm_max:.0f} RPM",
    f"{piston_g:.0f} g x {a_max:.1f} m/s2 = **{f_inertia * 1000:.0f} mN** (about {f_inertia * 102:.0f} gram-force)",
    "PASS", "Speed loads are negligible. The engine is stressed by jams, belt tension and assembly, not by running.")

# ---------------------------------------------------------------------------------------
# crank
# ---------------------------------------------------------------------------------------
d_j = C.PIN_DIA - C.PRINT_PIN_JOURNAL_SHRINK
# the segments have no bearing of their own, so each pin joint carries the whole crank torque
# as a twist about the pin's own axis
tau = torsion_stress(T_STALL_NMM, d_j) * 1.12        # x1.12: the printed pin's full-length flat
for mat in ("PLA", "PETG"):
    sf = SHEAR_BETWEEN_LAYERS[mat] / tau
    tau600 = torsion_stress(motor_torque(600) * C.DRIVE_RATIO * 1000.0, d_j) * 1.12
    add("Crank", f"C1-{mat}", f"Printed crankpin ({mat}) twisted by a jam",
        f"shear {tau:.1f} MPa vs about {SHEAR_BETWEEN_LAYERS[mat]:.0f} MPa between layers -> safety factor **{sf:.1f}** "
        f"(it was {SHEAR_BETWEEN_LAYERS[mat] / tau600:.1f} at the old 600 mA)",
        verdict(sf), "D99: default motor current lowered to 400 mA. Printed pins are for testing; steel pins for the real engines.")
sf = 0.58 * STEEL_303_YIELD / torsion_stress(T_STALL_NMM, C.PIN_DIA)
add("Crank", "C1-steel", "Machined 303 crankpin twisted by a jam",
    f"shear {torsion_stress(T_STALL_NMM, C.PIN_DIA):.1f} MPa vs {0.58 * STEEL_303_YIELD:.0f} MPa -> safety factor **{sf:.0f}**",
    verdict(sf), "")

# D-flat in the printed web: triangular bearing pressure on each half of the flat
rp = C.PIN_DIA / 2


def flat_pressure(depth, t_nmm):
    w = 2 * math.sqrt(rp ** 2 - (rp - depth) ** 2)
    return 12.0 * t_nmm / (C.PIN_END_LEN * w ** 2), w


p_now, w_now = flat_pressure(C.PIN_DFLAT, T_STALL_NMM)
p_deep, w_deep = flat_pressure(1.5, T_STALL_NMM)
sf = COMPRESSION["ASA"] / p_now
add("Crank", "C2", "D-flat of a crankpin pressing on the printed web, jam at full current "
                   "(flat alone, no help from the press fit)",
    f"flat {C.PIN_DFLAT} mm deep = {w_now:.1f} mm wide: peak pressure **{p_now:.0f} MPa** vs about "
    f"{COMPRESSION['ASA']:.0f} MPa the plastic can take -> safety factor **{sf:.1f}**. "
    f"A 1.5 mm flat ({w_deep:.1f} mm wide) would see {p_deep:.0f} MPa.",
    verdict(sf), "This is true with steel pins too (the web is printed). Rev 2: flat 1.5 mm deep, "
                 "and lower motor current (C6). Until then the press fit and the pin screw carry most of it.")

# handling: why the standing pins snapped
m_hand = HAND_FORCE_N * HAND_LEVER_MM
s_hand = bend_stress(m_hand, C.PIN_DIA)
add("Crank", "C3-old", "Old printed pin (standing, PLA): a 2 kg push on a segment 40 mm out",
    f"bending {s_hand:.0f} MPa vs {STRENGTH['PLA'][1]:.0f} MPa between layers -> safety factor "
    f"**{STRENGTH['PLA'][1] / s_hand:.1f}** (it snaps: this is what happened 3 times)",
    "FIXED", "D96: pins print lying down, layers along the pin.")
sf = STRENGTH["PETG"][0] / (s_hand * 1.1)
add("Crank", "C3-new", "New printed pin (lying, PETG): the same push",
    f"bending {s_hand * 1.1:.0f} MPa vs {STRENGTH['PETG'][0]:.0f} MPa along the layers -> safety factor **{sf:.1f}**",
    "WATCH", "Better, still not lever-proof: press straight, never bend the crank. Steel pins end this.")
sf = STEEL_303_YIELD / s_hand
add("Crank", "C3-steel", "Machined pin: the same push", f"safety factor **{sf:.0f}**", verdict(sf), "")

# front shaft under belt tension (rotating bending = fatigue)
bearing_c = C.FLANGE_OUTER_X + C.SHAFT_SHOULDER_L + C.BEARING_608["w"] / 2
arm = C.BELT_X - bearing_c
i_core = PI * C.RAIL_DIA ** 4 / 64
i_shaft = PI * C.SHAFT_D ** 4 / 64
share_core = STEEL_E * i_core / (STEEL_E * i_core + E_PLASTIC * (i_shaft - i_core))
for label, pre in zip(("loose", "tight"), BELT_PRETENSION_N):
    f_belt = 2 * pre
    m = f_belt * arm
    s_plain = bend_stress(m, C.SHAFT_D)
    limit = STRENGTH["PETG"][1] * FATIGUE_FRACTION
    sf = limit / s_plain
    add("Crank", f"C4-{label}", f"Printed front shaft (standing, PETG), belt {label} ({pre:.0f} N per side), turning for hours",
        f"belt pulls {f_belt:.0f} N at {arm:.0f} mm from the bearing: bending {s_plain:.1f} MPa every turn vs a "
        f"fatigue limit of about {limit:.0f} MPa between layers -> safety factor **{sf:.1f}**",
        "FIXED", "D98: steel rod down the middle of the printed front shaft (next row).")
    s_p = (1 - share_core) * m * (C.SHAFT_D / 2) / (i_shaft - i_core)
    s_s = share_core * m * (C.RAIL_DIA / 2) / i_core
    sf = min(limit / s_p, HSS_ROD_YIELD * 0.4 / s_s)
    add("Crank", f"C4-{label}-core", f"The same shaft with a 3 mm steel rod glued in, belt {label}",
        f"the rod takes {share_core * 100:.0f} % of the bending: plastic {s_p:.1f} MPa, steel {s_s:.0f} MPa "
        f"-> safety factor **{sf:.1f}**", verdict(sf, watch=1.0), "Keep the belt just tight enough not to skip." if sf < 2 else "")
m = 2 * BELT_PRETENSION_N[1] * arm
sf = STEEL_303_YIELD * 0.45 / bend_stress(m, C.SHAFT_D)
add("Crank", "C4-steel", "Machined 303 front shaft, belt tight", f"bending {bend_stress(m, C.SHAFT_D):.1f} MPa -> safety factor **{sf:.0f}**", verdict(sf), "")

# flange screws, pulley grub screw
f_screw = T_STALL_NMM / (3 * C.SHAFT_FLANGE_PCD / 2)
add("Crank", "C5", "3 flange screws (shaft to end web) in a jam", f"{f_screw:.0f} N shear each vs about 1500 N for an M3 A2 screw", "PASS", "")
f_grub = T_STALL_NMM / (C.SHAFT_D / 2 - C.SHAFT_FLAT_DEPTH)
add("Crank", "C5b", "Pulley grub screw on the shaft flat in a jam", f"{f_grub:.0f} N on the screw tip",
    "WATCH", "Fine on steel. On a printed shaft the tip digs in: check the pulley has not turned on the shaft after the first runs.")

# motor current recommendation
need_ma = 3 * DRAG_NM / C.DRIVE_RATIO / MOTOR_HOLD_NM * MOTOR_RATED_A * 1000.0
add("Crank", "C6", "Motor current vs what the engine needs",
    f"guessed drag {DRAG_NM} N m at the crank needs about {DRAG_NM / C.DRIVE_RATIO / MOTOR_HOLD_NM * MOTOR_RATED_A * 1000:.0f} mA; "
    f"3x that = {need_ma:.0f} mA. The default is now {RUN_MA} mA.",
    "FIXED", "D99: default lowered from 600 to 400 mA, and firmware 1.1.0 has the console command `current <mA>` (saved). "
             f"Measure the real drag (test T2), then set 3x, but never under {MIN_MA} mA: the driver cannot hold less in its silent mode (firmware 1.4.0 refuses it). "
             "Every 100 mA less takes 0.07 N m off every joint in a jam.")

# ---------------------------------------------------------------------------------------
# pistons, rods
# ---------------------------------------------------------------------------------------
walk = (C.PISTON_DIA - C.WRIST_PIN["l"]) / 2
pl = C.PISTON_PIN_LOCK
add("Pistons", "P1", "Wrist pin staying in the piston",
    f"a reamed bore is a slip fit: before, nothing but friction stopped the 20 mm pin sliding {walk:.0f} mm to the bore wall. "
    f"Now an M3 x 8 on each side crosses the pin bore {pl['float_each']} mm from the pin end.",
    "FIXED", "D97. New pistons only (print file updated). Engine #1's current pistons: glue-lock, or reprint when convenient.")
add("Pistons", "P2", "Wrist-pin fit in a printed sideways hole",
    "varied with printer and layer height (3 prints, 3 fits)", "FIXED", "D91: print slightly small, ream to 3.0 mm by hand. Standard step.")
c686 = 1080.0
add("Pistons", "P3", "Rod bearings (686ZZ)", f"load under {max(f_inertia, 5):.0f} N vs {c686:.0f} N rating", "PASS", "")
add("Pistons", "P4", "Rod bushing held by glue", "one rod lost to glue in the bore (marked T)", "WATCH",
    "Production: slip-fit seat + a measured drop, then a pin test on every rod. Add to the QC list.")

# ---------------------------------------------------------------------------------------
# drive, fasteners, heat
# ---------------------------------------------------------------------------------------
r_small = 20 * 2.0 / (2 * PI)
tight = T_MOTOR * 1000.0 / r_small
wrap = 180 - 2 * math.degrees(math.asin((60 - 20) * 2.0 / (2 * PI) / C.BELT_CENTRE))
teeth = wrap / 360 * 20
add("Drive", "D1", "Belt in a jam", f"tight side {tight:.0f} N + pretension; {teeth:.1f} teeth in mesh on the small pulley (6 or more wanted)",
    "PASS", "The belt jumping a tooth in a hard jam is acceptable: it protects the crank.")
c608 = 3450.0
add("Drive", "D2", "Main bearings (608ZZ)", f"belt load about {2 * BELT_PRETENSION_N[1]:.0f} N vs {c608:.0f} N rating", "PASS", "")
preload = 0.4 / (0.25 * 0.003)
add("Fasteners", "F1", "M3 screws into heat-set inserts",
    f"0.4 N m on the key = about {preload:.0f} N clamp, close to an insert's pull-out in printed plastic (300-600 N)",
    "WATCH", "Tighten to snug only. Electric screwdriver: stop before the head lands, finish by hand. Production: a 0.3 N m torque driver.")
add("Fasteners", "F2", "M3 screws self-tapping into printed parts (crankpin ends, piston locks)",
    "a 2.5 mm pilot printed too small and seized the screw", "FIXED", f"D93: pilot {C.M3_SELFTAP} mm in printed parts. Machined pins are tapped M3 (tap drill {C.M3_TAP} mm).")
p_cu = 2 * (RUN_MA / 1000.0) ** 2 * MOTOR_R_OHM
dt_motor = p_cu * 12.0
add("Heat", "H1", "Motor temperature in the closed pan", f"{p_cu:.1f} W of heat -> about +{dt_motor:.0f} C over room temperature",
    "PASS", "PLA softens at 55 C, ASA at 95 C. Fine either way; measure it in test T5.")
p_drv = 2 * (RUN_MA / 1000.0) ** 2 * 0.34 + 0.1
add("Heat", "H2", "Driver (TMC2209) temperature", f"{p_drv:.2f} W -> about +{p_drv * 60:.0f} C with its heatsink (limit 120 C)", "PASS", "")

# ---------------------------------------------------------------------------------------
# electronics
# ---------------------------------------------------------------------------------------
stats = {}
sp = os.path.join(ROOT, "pcb", "board_stats.json")
if os.path.exists(sp):
    stats = json.load(open(sp))
i_12 = (p_cu + 0.1 * omega + p_drv) / 12.0 + 0.5 / 0.9 / 12.0 + 0.02
add("Electronics", "E1", "Supply current vs the 2 A fuse and the 2 A adapter",
    f"about {i_12:.2f} A running -> safety factor **{2.0 / i_12:.0f}**", "PASS", "")
add("Electronics", "E2", "Plug wired backwards", "series diode D1 blocks it", "PASS", "")
add("Electronics", "E3", "Voltage spikes on the 12 V line", "D2 clamps at 25 V; driver survives 29 V, regulator 38 V, C1 50 V", "PASS",
    "A 19-24 V laptop adapter with the same plug would burn D2 out (it fails shorted and the fuse opens: the board survives, D2 gets replaced). "
    "Label the jack '12 V only'.")
v5 = 5.0 - 0.32
add("Electronics", "E4", "5 V reaching the ESP32 through diode D3", f"{v5:.2f} V at the ESP32 vs 4.4 V needed -> {v5 - 4.4:.2f} V spare", "WATCH",
    "Enough, also with WiFi on (update mode only, motor off): its short bursts of about 0.5 A cost about 0.1 V more. First power-up: measure it (test T6).")
add("Electronics", "E5", "ESP32 start-up pins (0, 2, 5, 12, 15)", "none of them is used", "PASS", "")
add("Electronics", "E6", "Motor at power-on", "the driver's enable line is pulled off by R3 until the firmware is running", "PASS", "")
rc_ms = 10e3 * 10e-9 * 1000
pulse_ms = C.HALL_PULSE_DEG[0] / 360.0 / (rpm_max / 60.0) * 1000
add("Electronics", "E7", "Hall sensor signal filter", f"filter {rc_ms:.1f} ms vs shortest magnet pulse {pulse_ms:.1f} ms -> safety factor **{pulse_ms / rc_ms:.0f}**", "PASS", "")
gap = (abs(C.CASE_FLOOR_Z) - C.HALL_POCKET["d"] + 0.5) - (C.WEB_CW_R - C.MAGNET_DEPTH_CLEAR)
h, rm = C.MAGNET["h"], C.MAGNET["d"] / 2
b_mt = 1.45 / 2 * ((gap + h) / math.hypot(gap + h, rm) - gap / math.hypot(gap, rm)) * 1000
add("Electronics", "E8", "Magnet strength at the hall sensor", f"gap {gap:.1f} mm: about {b_mt:.0f} mT vs 12 mT the sensor needs at worst -> safety factor **{b_mt / 12:.1f}**",
    verdict(b_mt / 12), "Use the N52 6 x 3 magnets. Test T3 checks it on the real engine.")
add("Electronics", "E9", "Speed knob reading", "firmware uses 0.12-3.0 V of the 3.3 V range (the ESP32 cannot read the top 0.1 V)", "PASS", "")
add("Electronics", "E10", "START button and knob wires: static shock from a finger", "the START line goes straight to an ESP32 pin, no protection parts",
    "OPEN", "Rev B board: 1 k in series + 100 nF to ground on START, and a ground wire to the metal knob and button bodies. "
            "Rev A: works, but avoid touching the wiring with the power on.")
add("Electronics", "E11", "START ring light driver (Q1)", "2.6 mA into the base switches a 20 mA ring: 4x overdrive", "PASS", "")
w12 = stats.get("nets", {}).get("V12", {}).get("min_w", 0.8)
add("Electronics", "E12", "Track width for the motor supply", f"{w12} mm carries about 2 A; we draw {i_12:.2f} A", "PASS", "")
dvm = stats.get("c1_to_vm_mm")
add("Electronics", "E13", "Big capacitor C1 to the driver's supply pin", f"{dvm} mm apart (best is under 15 mm)", "WATCH",
    "Works at our low current. Rev B: move C1 next to the driver.")
add("Electronics", "E14", "Fault codes with the cylinder lights removed", "the code was only shown on the lights; the START ring just flickered",
    "FIXED", "Firmware 1.1.0: the START ring flashes the code (1-5 flashes, pause).")
add("Electronics", "E15", "Driver UART pin on the BTT TMC2209 V1.3", "the board uses pin 4 (PDN / 'RX'); pin 5 ('TX') is left free", "WATCH",
    "If the first power-up shows fault 4 (driver not answering) with 12 V present, this is the first thing to check (test T6).")
add("Electronics", "E16", "Plugging the motor in or out with the power on", "kills stepper drivers", "WATCH", "Always switch off first. It is in the build guide; add a label by J2 on rev B.")
kt = MOTOR_HOLD_NM / (math.sqrt(2.0) * MOTOR_RATED_A)                 # N m per amp of phase-current amplitude
w_m = rpm_max * C.DRIVE_RATIO * 2 * PI / 60.0
i_pk = RUN_MA / 1000.0 * math.sqrt(2.0)
v_need = math.hypot(kt * w_m + i_pk * MOTOR_R_OHM, w_m * 50 * 2.8e-3 * i_pk)
v_have = 12.0 - 0.4 - 0.4
add("Electronics", "E18", f"Enough voltage to hold torque at top speed ({rpm_max:.0f} RPM = {rpm_max * C.DRIVE_RATIO:.0f} RPM at the motor)",
    f"the motor needs about {v_need:.1f} V, the driver has about {v_have:.1f} V -> safety factor **{v_have / v_need:.1f}**",
    verdict(v_have / v_need), "Test T10 proves it. If it loses steps at the top of the knob, lower the top speed, not raise the current.")
add("Electronics", "E17", "Firmware vs CAD timing, logic tests, compile check, whole-engine simulation",
    "tools/check_firmware.py, tools/check_firmware_syntax.sh, tools/simulate_engine.py (docs/SIMULATION.md)", "PASS", "Run after every firmware change.")

# ---------------------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------------------
TESTS = """## Tests to run on engine #1

These are the real stress tests. Each one has a number to write down.

| # | Test | How | Pass |
|---|---|---|---|
| T1 | Free turning | Hand knob, one full turn each way, slowly | no tight spot, no click |
| T2 | Drag torque | Wrap a string 3 turns round the hand knob (46 mm), hang coins or washers on it until the crank just keeps turning. Weigh them | under 100 g on the string (= 0.023 N m). Tell me the number: it sets the motor current |
| T3 | Hall sensor | Console `inputs` with the engine stopped, and turn the crank slowly by hand (one turn in about 10 seconds) | `hall MAGNET` shows up once per turn |
| T4 | Rail and pin check | After 10 minutes of running: look at every wrist pin and rail | no pin has moved, rails still seated |
| T5 | Heat | 2 hours at mid speed, then touch the motor and the driver heatsink (or use a thermometer) | motor under 50 C, heatsink under 70 C |
| T6 | First power-up of the board, modules out | Meter on the 12V and 5V pads, then at the ESP32's 5V pin | 11.4-12.0 V, 4.9-5.1 V, 4.6 V or more |
| T7 | Jam test, on purpose | Lowest speed, hold the hand knob firmly | the motor buzzes, the ring flashes code 2 or 3 within 5 seconds, nothing cracks |
| T8 | Endurance | `burnin 48` on the console | no fault, sync error stays small, drag (T2) no higher afterwards |
| T9 | After T8: strip and look | Take one rod and one piston out | no wear dust, bushings still glued, crank joints not turned |
| T10 | Top speed | Knob at maximum for 5 minutes | no fault, no missed steps (console `status`: sync error small) |
"""

REV2 = """## Changes waiting for revision 2 (after engine #1 has run)

They change parts you already have, so they wait until the motion test is done.

| What | Why | Parts affected |
|---|---|---|
| Crankpin flat 0.5 -> 1.5 mm deep | C2: the flat is the weakest point in a jam | crankpins (printed and the machined drawing M01), end webs, 3 segments |
| Controller board rev B | E10, E13, E15, E16 + plug-in regulator footprint (pins EN, VIN, GND, GND, OUT) | PCB only |
| Stall detection by the driver (StallGuard) | stops a jam in a fraction of a turn | firmware; needs tuning on the real engine: `status` shows the stall value (1.4.0), write it down at 20, 40, 70 and 120 RPM |
| A drop of retaining compound on the 608 and 686 seats | printed press fits relax over years | assembly step |
| Ground wire to the knob and START button bodies | static protection | harness |
"""


def main():
    order = ["Loads", "Crank", "Pistons", "Drive", "Fasteners", "Heat", "Electronics"]
    counts = {}
    for row in rows:
        counts[row[4]] = counts.get(row[4], 0) + 1
    out = ["# Stress test of the V8 display engine (paper analysis)", "",
           "Generated by `tools/stress_test.py` from the design files. **This is calculation, not a physical test.** "
           "It shows where the design is thin; the tests at the end are the real proof. Strength values for printed "
           "plastic are conservative textbook figures.", "",
           "**Result:** " + ", ".join(f"{counts.get(k, 0)} {k}" for k in ("PASS", "FIXED", "WATCH", "OPEN")) + ".", "",
           "- **PASS**: safety factor 2 or more.",
           "- **FIXED**: was a problem, changed in this revision.",
           "- **WATCH**: works, but the margin is thin or it needs a real test.",
           "- **OPEN**: a real weakness; the change is planned (revision 2).", ""]
    for area in order:
        out += [f"## {area}", "", "| # | Check | Numbers | Verdict | What to do |", "|---|---|---|---|---|"]
        for a, cid, check, numbers, v, action in rows:
            if a == area:
                out.append(f"| {cid} | {check} | {numbers} | **{v}** | {action} |")
        out.append("")
    out += [TESTS, REV2, "## Assumptions", "",
            f"- Motor 17HS4401S: {MOTOR_HOLD_NM} N m at {MOTOR_RATED_A} A; run current {RUN_MA} mA RMS.",
            f"- Drag torque of a run-in engine guessed at {DRAG_NM} N m at the crank until test T2 gives the real value.",
            "- Printed plastic strength, MPa (along / across layers): " + ", ".join(f"{k} {v[0]:.0f} / {v[1]:.0f}" for k, v in STRENGTH.items())
            + f"; fatigue limit {FATIGUE_FRACTION * 100:.0f} % of that.",
            "- The crank segments have no bearing of their own, so every crankpin joint carries the whole crank torque.", ""]
    path = os.path.join(ROOT, "docs", "STRESS_TEST.md")
    open(path, "w").write("\n".join(out))
    for a, cid, check, numbers, v, action in rows:
        print(f"{v:6s} {cid:14s} {check}")
    print("wrote", path, counts)


if __name__ == "__main__":
    main()
