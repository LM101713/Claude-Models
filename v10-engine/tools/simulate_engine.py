"""Run the whole-engine simulator and write docs/SIMULATION.md.

    python3.13 tools/simulate_engine.py            (about 1 minute)
    python3.13 tools/simulate_engine.py --burnin48 (adds the 48-hour burn-in, about 10 minutes more)
    python3.13 tools/simulate_engine.py --firmware <folder>
        the same scenarios against another version of the firmware (a folder with its main.cpp);
        only prints the result, writes nothing. 1.3.0 fails about a quarter of them.

What it does:
1. Checks that the firmware's pin numbers match the routed board (pcb/board_stats.json from
   tools/pcb/board_stats.py) and that the power parts are chained as designed.
2. Compiles firmware/sim/sim.cpp: the real firmware and the real step library (the version
   that platformio.ini names) plus models of the ESP32's pulse hardware, the driver, motor,
   crank, hall sensor, knob, button and the board's power path. Time passes inside loop().
3. Runs the scenarios (normal session, auto idle / sleep, jams and slips, every fault, the knob,
   the buttons, spikes, supply dips, an old flash memory, the console, WiFi updates, burn-ins)
   and the torque-margin sweep.
4. Draws the traces and writes the report.

It is a model. It proves the firmware's behaviour and the margins; it cannot find a bad solder
joint, a damaged part or friction that differs from the guess. The tests in docs/STRESS_TEST.md
are still needed on the real engine.
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW = os.path.join(ROOT, "firmware")
IMG = os.path.join(ROOT, "docs", "img", "sim")
WORKERS = 2                                    # scenarios at the same time

def fw_version(src=os.path.join(FW, "v10_engine")):
    """The version string compiled into the firmware (config.h FW_VERSION)."""
    m = re.search(r'#define\s+FW_VERSION\s+"([^"]+)"', open(os.path.join(src, "config.h")).read())
    return m.group(1) if m else "?"


SCENARIOS = [
    # --- using it
    ("normal", [], "A normal session", "power on, START, half speed, full speed, idle, stop, then `home`"),
    ("autosleep", [], "Left alone", "started and not touched for 16 minutes"),
    ("buttons", [], "Buttons", "START while homing, while it slows down and while asleep, short and held"),
    ("knob", [], "Turning the knob", "in ready, while running, big and small turns, and 12 stops"),
    ("badknob", [], "Worn or loose knob", "5 % of its readings jump somewhere else; nobody there"),
    ("handturn", [], "Someone turns the crank by hand", "in ready, by 10 to 180 degrees both ways, then START; and a jam while it parks"),
    ("spark", [], "Sparks and a worn START button", "0.1 to 10 ms on the START wire, and a contact that chatters for 80 ms"),
    ("stuckstart", [], "START stuck in at power-on", "the contact is closed when it is switched on and does not open"),
    ("stuckstart", ["pass"], "START stuck in, update password set", "the same on an engine that could go into update mode"),
    ("service", ["short"], "Service mode, left with START", "START held for 5 s while switching on, then pressed"),
    ("service", ["long"], "Service mode, START held", "the same, then START held for 2.5 s"),
    ("service", ["leave"], "Service mode, forgotten", "the same, then nobody touches it"),
    # --- jams and slips
    ("jam", ["1.0"], "Jam at top speed", "the crank hits a hard stop at 120 RPM"),
    ("jam", ["0.5"], "Jam at mid speed", "the crank hits a hard stop at about 70 RPM"),
    ("jam", ["0.0"], "Jam at idle", "the crank hits a hard stop at 20 RPM"),
    ("jamtimes", [], "How long it pushes against a jam", "12 places round the turn at idle, already stuck at START (pressed once, and again and again), 6 places while homing"),
    ("rattle", [], "Stalled crank that rattles at the sensor", "the magnet goes in and out of the sensor's range although nothing turns"),
    ("slip", ["4"], "Small slip", "the crank is knocked back 2.4 degrees while running"),
    ("slip", ["8"], "Medium slip", "knocked back 4.8 degrees"),
    ("slip", ["16"], "Big slip", "knocked back 9.6 degrees"),
    ("slipping", ["motor"], "Slips on every turn", "a tight spot throws the motor back 2.4 degrees, turn after turn"),
    ("slipping", ["belt"], "Belt climbs on every turn", "one tooth (6 degrees), turn after turn"),
    # --- parts, wires and supply
    ("nohall", [], "Hall sensor unplugged", "START with no hall sensor"),
    ("hallnoise", [], "Noise on the hall sensor's wire", "30 spikes of 0.05 to 0.3 ms every second, at three speeds"),
    ("nodriver", [], "Driver missing or not answering", "power on without a working TMC2209 link, then START and `clear`"),
    ("no12v", [], "USB cable first, 12 V later", "the ESP32 powered from USB, no 12 V; then the adapter goes in"),
    ("afterfault", [], "START around a fault", "pressed in a homing that fails, let go in the moment of a fault, driver gone for a while"),
    ("dip", [], "Supply glitch", "the driver resets while running, in ready and asleep"),
    ("lostwrite", [], "A message to the driver gets lost", "every one of its settings in turn"),
    ("oldflash", [], "Old, full settings memory", "every save stops the whole ESP32 for 45 ms"),
    ("fiftydays", [], "50 days switched on", "auto-sleep off, the millisecond counter starts again at 0"),
    ("reversed", [], "Motor wired backwards", "one coil plugged in the other way round"),
    # --- for the maker
    ("current", [], "Console: motor current", "the `current` command and `status`"),
    ("console2", [], "Console: the rest", "typed speed vs the knob, `home` at speed, trim applied at once, console in a fault, ring while stopping"),
    ("inputs", [], "Wiring check on USB", "the `inputs` command with only the USB cable: magnet at the sensor, knob at 30 %"),
    ("inputs", ["12v"], "Wiring check, START held", "the `inputs` command with START held through it"),
    ("update", [], "Firmware update over WiFi", "password, the engine's own network, the upload page, bad files, a good file, restart"),
    ("updstall", [], "Upload goes silent half way", "the phone leaves the WiFi and never closes the connection"),
    ("updaskers", [], "Something keeps asking for the upload page", "every 4 minutes, without the password"),
    ("updtrial", [], "New firmware on trial", "first start after an upload: it keeps itself only after 15 s without a crash"),
    ("updtrial", ["usb"], "New firmware on trial, USB only", "the same with no 12 V (fault 4)"),
    ("updtrial", ["running"], "New firmware on trial, engine running", "START right after the update, knob at maximum, full settings memory"),
    ("updbutton", [], "Update mode without a PC", "START held for 10 s while switching on"),
    ("updbutton", ["nopass"], "Update gesture, no password set", "START held for 10 s on an engine with no update password"),
    ("updjoin", [], "Update over a saved network", "a network name and key are saved and the network is there"),
    ("updjoin", ["absent"], "Saved network not there", "falls back to the engine's own network, then times out"),
    ("burnhonest", [], "Burn-in with something wrong", "commands sent together, an engine that slips now and then, one that slips on every turn"),
    ("burnin", ["2"], "Burn-in, 2 hours", "the firmware's own burn-in profile"),
]

# The real step library is compiled for this computer. The ESP-IDF headers it asks for are all one
# file here (firmware/sim/hw/esp32_parts.h); build() makes the names.
IDF_HEADERS = """sdkconfig.h driver/gpio.h driver/mcpwm.h driver/pcnt.h driver/periph_ctrl.h driver/rmt.h soc/soc_caps.h
    soc/periph_defs.h soc/mcpwm_reg.h soc/mcpwm_struct.h soc/pcnt_reg.h soc/pcnt_struct.h soc/rmt_periph.h soc/rmt_reg.h
    soc/rmt_struct.h hal/gpio_ll.h""".split()
LIB_SOURCES = """FastAccelStepper.cpp FastAccelStepperEngine.cpp FastAccelStepper_idf4_esp32_pcnt.cpp fas_queue/queue_add_entry.cpp
    fas_queue/queue_init.cpp fas_queue/queue_utils.cpp fas_ramp/RampCalculator.cpp fas_ramp/RampControl.cpp
    fas_ramp/RampGenerator.cpp log2/Log2Representation.cpp pd_esp32/esp32_queue.cpp""".split()

# GPIO number of each ESP32-DevKitC-32E socket pad (pad 1 = 3V3 ... pad 38 = CLK)
DEVKIT = {1: "3V3", 2: "EN", 3: 36, 4: 39, 5: 34, 6: 35, 7: 32, 8: 33, 9: 25, 10: 26, 11: 27, 12: 14, 13: 12, 14: "GND", 15: 13,
          16: 9, 17: 10, 18: 11, 19: "5V", 20: "GND", 21: 23, 22: 22, 23: 1, 24: 3, 25: 21, 26: "GND", 27: 19, 28: 18, 29: 5,
          30: 17, 31: 16, 32: 4, 33: 0, 34: 2, 35: 15, 36: 8, 37: 7, 38: 6}
TMC = {1: "EN", 2: "MS1", 3: "MS2", 4: "PDN_UART", 5: "TX", 6: "CLK", 7: "STEP", 8: "DIR",
       9: "VM", 10: "GND", 11: "A2", 12: "A1", 13: "B1", 14: "B2", 15: "VIO", 16: "GND"}


def firmware_pins():
    src = open(os.path.join(FW, "v10_engine", "config.h")).read()
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"constexpr uint8_t (PIN_\w+) = (\d+);", src)}


def pcb_check(rev="A"):
    """Firmware pin numbers against the nets of the routed board (rev A: pcb/, rev B: pcb/revB/)."""
    rows = []
    path = os.path.join(ROOT, "pcb", "board_stats.json") if rev == "A" else os.path.join(ROOT, "pcb", "rev" + rev, "board_stats.json")
    if not os.path.exists(path):
        return [("board data", False, "pcb/board_stats.json missing: run /usr/bin/python3 tools/pcb/board_stats.py")]
    pads = json.load(open(path))["pad_nets"]
    gpio_net = {}
    for key, net in pads.items():
        ref, num = key.split("-")
        if ref in ("U1", "U1B"):
            gpio_net[DEVKIT[int(num)]] = net
    pins = firmware_pins()
    want = dict(PIN_STEP="STEP", PIN_DIR="DIR", PIN_EN="DRV_EN", PIN_TMC_TX="UART_TX", PIN_TMC_RX="TMC_UART",
                PIN_HALL="HALL", PIN_POT="KNOB", PIN_BUTTON="START", PIN_BUTTON_LED="RING_PWM")
    for pin, net in want.items():
        got = gpio_net.get(pins[pin])
        rows.append((f"firmware {pin} = GPIO {pins[pin]}", got == net, f"board net on that pad: {got} (expected {net})"))
    for pin in ("PIN_LED_A", "PIN_LED_B"):
        got = gpio_net.get(pins[pin])
        rows.append((f"old light output {pin} = GPIO {pins[pin]}", got is None, "not connected on the board (and not driven: HAS_LED_STRIPS is false in config.h)" if got is None else f"connected to {got}"))
    for strap in (0, 2, 5, 12, 15):
        rows.append((f"ESP32 start-up pin GPIO {strap}", gpio_net.get(strap) is None, "left free" if gpio_net.get(strap) is None else f"connected to {gpio_net.get(strap)}"))
    rows.append(("ESP32 power pads", gpio_net.get("5V") == "V5_MCU" and gpio_net.get("3V3") == "V3" and gpio_net.get("GND") == "GND",
                 f"5V pad on {gpio_net.get('5V')}, 3V3 pad on {gpio_net.get('3V3')}"))
    tmc = {TMC[int(k.split('-')[1])]: v for k, v in pads.items() if k.split("-")[0] in ("U3", "U3B")}
    for name, net in (("EN", "DRV_EN"), ("STEP", "STEP"), ("DIR", "DIR"), ("PDN_UART", "TMC_UART"), ("VM", "V12"), ("VIO", "V3"),
                      ("MS1", "GND"), ("MS2", "GND"), ("A1", "MOT_A1"), ("A2", "MOT_A2"), ("B1", "MOT_B1"), ("B2", "MOT_B2")):
        rows.append((f"driver socket pin {name}", tmc.get(name) == net, f"on net {tmc.get(name)} (expected {net})"))
    chain = [("J1-1", "12V_IN"), ("F1-1", "12V_IN"), ("F1-2", "12V_F"), ("D1-2", "12V_F"), ("D1-1", "V12"), ("D2-1", "V12"), ("D2-2", "GND"),
             ("C1-1", "V12"), ("U2-1", "V12"), ("U2-3", "V5"), ("C2-1", "V5"), ("D3-2", "V5"), ("D3-1", "V5_MCU"),
             ("J2-1", "MOT_A1"), ("J2-2", "MOT_A2"), ("J2-3", "MOT_B1"), ("J2-4", "MOT_B2"),
             ("J3-1", "V3"), ("J3-2", "GND"), ("J3-3", "HALL"), ("R6-1", "V3"), ("R6-2", "HALL"), ("C4-1", "HALL"),
             ("J6-1", "V3"), ("J6-2", "KNOB"), ("J6-3", "GND"), ("J7-1", "START"), ("J7-2", "GND"), ("J7-3", "V12"), ("J7-4", "RING_K"),
             ("Q1-1", "GND"), ("Q1-2", "Q1_BASE"), ("Q1-3", "RING_K"), ("R3-1", "V3"), ("R3-2", "DRV_EN"), ("R1-1", "UART_TX"), ("R1-2", "TMC_UART")]
    if rev == "B":      # plug-in regulator, protection parts at the three signal plugs, body ground, test pads
        chain = [c for c in chain if c[0] not in ("U2-1", "U2-3", "J3-3", "R6-2", "C4-1", "J6-2", "J7-1")]
        chain += [("U2-1", None), ("U2-2", "V12"), ("U2-3", "GND"), ("U2-4", "GND"), ("U2-5", "V5"),
                  ("J3-3", "HALL_IN"), ("R6-2", "HALL_IN"), ("C4-1", "HALL_IN"), ("C4-2", "GND"), ("R10-2", "HALL_IN"), ("R10-1", "HALL"),
                  ("J6-2", "KNOB_IN"), ("C5-1", "KNOB_IN"), ("C5-2", "GND"), ("R11-2", "KNOB_IN"), ("R11-1", "KNOB"),
                  ("J7-1", "START_IN"), ("C6-1", "START_IN"), ("C6-2", "GND"), ("R9-1", "START_IN"), ("R9-2", "START"),
                  ("J8-1", "GND"), ("J8-2", "GND"), ("TP-1", "V12"), ("TP-2", "V5"), ("TP-3", "V3"), ("TP-4", "GND")]
    bad = [f"{k} is on {pads.get(k)}, expected {v}" for k, v in chain if pads.get(k) != v]
    rows.append((f"power chain, connectors and support parts ({len(chain)} pads)", not bad, "all on the right nets" if not bad else "; ".join(bad)))
    return rows


def step_library():
    """Folder of the step library: must be the version the real firmware is built with."""
    m = re.search(r"FastAccelStepper@(\S+)", open(os.path.join(FW, "platformio.ini")).read())
    path = os.path.join(FW, "sim", "lib", "FastAccelStepper-" + m.group(1))
    if not os.path.isdir(path):
        sys.exit(f"platformio.ini asks for FastAccelStepper {m.group(1)}, but {path} does not exist: put the src files of that version there")
    return path


def build(tmp, src=os.path.join(FW, "v10_engine")):
    lib, idf = step_library(), os.path.join(tmp, "idf")
    for h in IDF_HEADERS:
        os.makedirs(os.path.dirname(os.path.join(idf, h)), exist_ok=True)
        with open(os.path.join(idf, h), "w") as f:
            f.write('#pragma once\n#include "esp32_parts.h"\n')
    flags = ["-std=gnu++17", "-O2", "-DARDUINO_ARCH_ESP32", "-DCONFIG_IDF_TARGET_ESP32=1", "-DESP_IDF_VERSION_MAJOR=4", "-DESP_IDF_VERSION_MINOR=4",
             "-I" + os.path.join(FW, "sim", "hw"), "-I" + idf, "-I" + lib]
    objects = [os.path.join(tmp, os.path.basename(c)[:-4] + ".o") for c in LIB_SOURCES]
    exe = os.path.join(tmp, "engine_sim")
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(lambda j: subprocess.run(["g++", *flags, "-w", "-c", os.path.join(lib, j[0]), "-o", j[1]], check=True), zip(LIB_SOURCES, objects)))
    subprocess.run(["g++", *flags, "-Wall", "-Wno-unused-function", "-Wno-misleading-indentation", "-I" + src, f'-DFW_MAIN="{src}/main.cpp"',
                    os.path.join(FW, "sim", "sim.cpp"), *objects, "-o", exe], check=True)
    return exe


def run(exe, tmp, name, args, timeout=1800):
    wd = os.path.join(tmp, name + "_" + "_".join(args))
    os.makedirs(wd, exist_ok=True)
    r = subprocess.run([exe, name] + args, cwd=wd, capture_output=True, text=True, timeout=timeout)
    out = r.stdout
    if r.returncode not in (0, 1):             # crashed: its missing checks must not look like passed ones
        out += f"\nCHECK|{name}|the scenario runs to its end|FAIL|it stopped with exit code {r.returncode} {r.stderr.strip()[:200]}\n"
    return out, wd


def parse(out):
    checks, notes, events, other = [], [], [], []
    for line in out.splitlines():
        p = line.split("|")
        if p[0] == "CHECK":
            checks.append((p[2], p[3] == "PASS", "|".join(p[4:])))
        elif p[0] == "NOTE":
            notes.append((p[2], "|".join(p[3:])))
        elif p[0] == "EVENT":
            events.append((float(p[2]), "|".join(p[3:])))
        else:
            other.append(p)
    return checks, notes, events, other


def plot_trace(path, out_png, title, t0=None, t1=None, jam=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = list(csv.DictReader(open(path)))
    t = [float(r["t"]) for r in rows]
    sel = [i for i, x in enumerate(t) if (t0 is None or x >= t0) and (t1 is None or x <= t1)]
    g = lambda k: [float(rows[i][k]) for i in sel]  # noqa: E731
    tt = [t[i] for i in sel]

    def smooth(v, n=30):                       # 0.3 s average: the model's current is spiky, a real driver's is not
        out, acc = [], 0.0
        for i, x in enumerate(v):
            acc += x - (v[i - n] if i >= n else 0.0)
            out.append(acc / min(i + 1, n))
        return out
    fig, ax = plt.subplots(4 if jam else 3, 1, figsize=(10, 8.2 if jam else 6.6), sharex=True)
    ax[0].plot(tt, g("cmd_rpm"), color="#1f77b4", lw=1.6, label="speed the firmware asks for")
    ax[0].plot(tt, g("true_rpm"), color="#d62728", lw=1.0, label="speed the crank really turns")
    ax[0].set_ylabel("crank RPM")
    ax[0].legend(loc="upper right", fontsize=8)
    ax[0].set_title(title, fontsize=11)
    ax[1].plot(tt, g("ring"), color="#ff7f0e", lw=1.2)
    ax[1].set_ylabel("START ring\nbrightness")
    ax[1].set_ylim(-0.05, 1.1)
    if jam:
        ax[2].plot(tt, g("crank_nm"), color="#2ca02c", lw=0.8)
        ax[2].set_ylabel("motor torque\nat the crank, N m")
        ax[3].plot(tt, smooth(g("v12")), color="#9467bd", lw=1.0)
        ax[3].set_ylabel("12 V rail, V")
        ax[3].set_ylim(11.0, 12.0)
    else:
        ax[2].plot(tt, [x * 1000 for x in smooth(g("i_in"))], color="#9467bd", lw=1.0)
        ax[2].set_ylabel("current from\nthe adapter, mA")
        ax[2].set_ylim(0, 400)
    ax[-1].set_xlabel("seconds since power-on")
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def other_version(src):
    """The same scenarios against another version of the firmware: prints what fails, writes nothing."""
    with tempfile.TemporaryDirectory() as tmp:
        exe = build(tmp, src)
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            outs = list(ex.map(lambda s: run(exe, tmp, s[0], s[1])[0], SCENARIOS))
    checks = [(s[2],) + c for s, out in zip(SCENARIOS, outs) for c in parse(out)[0]]
    bad = [c for c in checks if not c[2]]
    for title, name, _, detail in bad:
        print("FAIL", title, "|", name, "|", detail)
    print(f"firmware {fw_version(src)}: {len(checks) - len(bad)} of {len(checks)} checks pass (nothing written)")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--burnin48", action="store_true")
    ap.add_argument("--firmware", metavar="FOLDER", help="run the scenarios against another version of the firmware and only print the result")
    ap.add_argument("--board-check", metavar="REV", help="only check the firmware pins against this board revision (A or B) and exit")
    a = ap.parse_args()
    if a.board_check:
        rows = pcb_check(a.board_check.upper())
        for name, ok, detail in rows:
            print("PASS" if ok else "FAIL", "|", name, "|", detail)
        print(f"rev {a.board_check.upper()}: {sum(1 for r in rows if r[1])} of {len(rows)} checks pass")
        sys.exit(0 if all(r[1] for r in rows) else 1)
    if a.firmware:
        sys.exit(other_version(os.path.abspath(a.firmware)))
    os.makedirs(IMG, exist_ok=True)
    board = pcb_check()
    with tempfile.TemporaryDirectory() as tmp:
        exe = build(tmp)
        scen = list(SCENARIOS)
        if a.burnin48:
            scen.append(("burnin", ["48"], "Burn-in, 48 hours", "the full acceptance run"))
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            results = list(ex.map(lambda s: run(exe, tmp, s[0], s[1]), scen))
            margin_jobs = [(ma, rpm) for ma in (300, 400, 600) for rpm in (20, 70, 120)]
            margins = list(ex.map(lambda j: run(exe, tmp, "margin", [str(j[0]), str(j[1])])[0], margin_jobs))
        hall_out, _ = run(exe, tmp, "hall", [])
        parsed = [parse(out) for out, _ in results]
        plot_trace(os.path.join(results[0][1], "trace_normal.csv"), os.path.join(IMG, "session.png"),
                   "A normal session: power on (nothing moves), START, half speed, full speed, idle, stop; then the command home")
        jam_i = [i for i, s in enumerate(scen) if s[0] == "jam" and s[1] == ["0.5"]][0]
        jam_t = [t for t, e in parsed[jam_i][2] if "jammed" in e][0]
        plot_trace(os.path.join(results[jam_i][1], "trace_jam.csv"), os.path.join(IMG, "jam.png"),
                   "A jam at about 70 RPM: detected, motor off, ring flashes code 3, START clears it", jam_t - 3, jam_t + 16, jam=True)

    margin = {}
    for out in margins:
        for line in out.splitlines():
            p = line.split("|")
            if p[0] == "MARGIN":
                margin[(int(float(p[1])), int(float(p[2])))] = float(p[3])
    hall = {}
    for line in hall_out.splitlines():
        p = line.split("|")
        if p[0] == "HALL":
            hall.setdefault(p[1], []).append([float(x) for x in p[2:]])

    weakest = min(margin.get((400, r), 0) for r in (20, 70, 120)) / 0.05       # friction it can turn / friction guessed
    strong = weakest >= 3.0
    n_checks = sum(len(p[0]) for p in parsed) + len(board) + 1
    n_fail = sum(1 for p in parsed for c in p[0] if not c[1]) + sum(1 for b in board if not b[1]) + (not strong)
    notes = {(scen[i][0], tuple(scen[i][1]), n): txt for i, p in enumerate(parsed) for n, txt in p[1]}
    ev0 = parsed[0][2]

    def nt(s, name, args=()):
        return notes.get((s, tuple(args), name), "")

    L = ["# The engine running in simulation", "",
         "Generated by `tools/simulate_engine.py`. The **real controller firmware** (`firmware/v10_engine/main.cpp`, version " + fw_version() + ", unchanged) "
         f"and the **real step library** ({os.path.basename(step_library())}, unchanged) are compiled for this computer and run against models of everything "
         "they are wired to on the rev A board: the ESP32's pulse hardware, the TMC2209 with its registers, the stepper motor coil by coil (it can lose "
         "steps, stall and draw too much current), the 3:1 belt, the crank with its friction, the hall sensor and its magnet, the knob, the START button "
         "and ring, the settings memory and the board's power path. Time passes inside the program too, as it does on the real chip.", "",
         f"**Result: {n_checks - n_fail} of {n_checks} checks pass.**" + ("" if n_fail == 0 else f" **{n_fail} fail (listed below).**"), "",
         "**What this is not:** a test of the real hardware. A model cannot find a bad solder joint, a part that differs from its "
         "datasheet, or friction that differs from the guess (0.05 N m at the crank). The tests in `docs/STRESS_TEST.md` still have to be run on engine #1. "
         "The last section says what is a guess in the model.", "",
         "## How it feels to use", ""]
    ready = [t for t, e in ev0 if "boot done" in e]
    L += [f"- **Power on:** nothing moves. After about {ready[0]:.1f} seconds the START ring breathes slowly: ready.",
          f"- **Press START:** a soft start, no jerk: {nt('normal', 'soft start')}. It finds its timing at the first magnet pass, within one turn.",
          f"- **Turn the knob:** the speed follows at 15 RPM per second: {nt('normal', 'knob to maximum')}. Knob at the bottom = a steady 20 RPM idle.",
          "- **Press START again:** it slows down smoothly and stops in about 1.5 seconds from idle (up to 8 seconds from full speed); 2 seconds later the motor "
          "lets go. Pressed once more while it slows down, it runs on.",
          "- **Left alone:** idles after 5 minutes, goes to sleep (motor off, ring breathing dimly) after 15, and 2 hours after the last press of START at the latest. "
          "START wakes it and it finds its timing again within one turn.",
          "- **Sound:** the driver runs in its silent mode at every speed; what you hear is the belt and the pistons.",
          f"- **Power:** about 2 W running ({nt('burnin', 'energy', ['2'])}), {nt('autosleep', 'sleep current')}.", "",
          "![A normal session](img/sim/session.png)", "",
          "## If something goes wrong", "",
          "![A jam](img/sim/jam.png)", "",
          "| What happens | What the engine does | START ring |", "|---|---|---|"]

    def find(sname, args, key):
        for i, s in enumerate(scen):
            if s[0] == sname and s[1] == args:
                for c in parsed[i][0]:
                    if key in c[0]:
                        return c[2]
        return ""
    push = [nt("jam", "jam torque", [k]).split("up to ")[1].split(" N m")[0] for k in ("0.0", "0.5", "1.0")]
    L += [f"| Crank jams at 120 RPM | {find('jam', ['1.0'], 'jam detected')}; motor switched off | 3 flashes |",
          f"| Crank jams at 70 RPM | {find('jam', ['0.5'], 'jam detected')} | 3 flashes |",
          f"| Crank jams at idle, 12 places round the turn | motor off: {find('jamtimes', [], 'jam at idle')} | 3 flashes |",
          f"| Crank already stuck when START is pressed | motor off: {find('jamtimes', [], 'already stuck')} | 1 flash |",
          "| Knocked back 2.4 or 4.8 degrees now and then | corrects its timing silently and keeps running | normal |",
          "| Knocked back 9.6 degrees, or a little on turn after turn | stops: lost steps | 2 flashes |",
          f"| Hall sensor unplugged | {find('nohall', [], 'fault 1')} | 1 flash |",
          "| Driver missing, or its data pin not connected | will not start | 4 flashes |",
          f"| Driver resets while running (supply glitch) | stops. Until then it turns with the wrong settings: {find('dip', [], 'wrong settings')} | 5 flashes |",
          "| Driver resets while standing or asleep | sets it up again at the next START | normal |",
          "| START stuck in at power-on | waits 30 seconds, then reports it | 6 flashes |",
          "| Any fault | press START: it clears, finds its position and waits | back to breathing |",
          f"| Power cut | {nt('dip', 'power cut')} | |", "",
          "**How hard it pushes in a jam.** In its silent mode the driver puts out a voltage and brings the current down to the set 400 mA only afterwards, so the "
          f"first moment is the worst: **{push[0]} N m** at the crank in a dead stop from 20 RPM, **{push[1]}** from 70 and **{push[2]}** from 120, for less than 0.1 s "
          "(about 0.4 s up to firmware 1.3.0). After that it is **0.28 N m** until the motor switches off. These are the loads the crank joints must survive "
          "(`docs/STRESS_TEST.md` C1, C2). They are calculated from the motor's data, not measured.", "",
          "## Every check", ""]
    for i, s in enumerate(scen):
        L += [f"### {s[2]}", "", f"*{s[3]}*", "", "| Check | Result | Detail |", "|---|---|---|"]
        for name, ok, detail in parsed[i][0]:
            L.append(f"| {name} | {'PASS' if ok else '**FAIL**'} | {detail} |")
        for name, txt in parsed[i][1]:
            L.append(f"| {name} | note | {txt} |")
        L.append("")
    L += ["## How much friction the motor can overcome", "",
          "The simulator raises the engine's friction until the motor loses steps. Friction is uneven over a turn (30 % ripple), like 8 pistons.", "",
          "| Motor current | at 20 RPM | at 70 RPM | at 120 RPM | Margin over the guessed 0.05 N m |", "|---|---|---|---|---|"]
    for ma in (300, 400, 600):
        v = [margin.get((ma, r), 0) for r in (20, 70, 120)]
        L.append(f"| {ma} mA{' (default)' if ma == 400 else ''} | {v[0]:.2f} N m | {v[1]:.2f} N m | {v[2]:.2f} N m | {min(v) / 0.05:.1f}x |")
    L += ["", f"Check: at the default 400 mA it turns at least 3 times the guessed friction at every speed: {'PASS' if strong else '**FAIL**'} ({weakest:.1f} times).", "",
          "The same at every speed: at 120 RPM the 12 V supply still has enough voltage to hold full current (stress test E18).", "",
          "## Hall sensor and magnet", "",
          f"- Field at the sensor with the magnet straight above: **{hall['peak'][0][0]:.0f} mT**. The sensor needs 3.5 to 12 mT depending on the part.",
          "- Pulse per pass: " + ", ".join(f"{w:.0f} degrees for a {b:.1f} mT sensor" for b, w in hall["width"]) + ". The firmware accepts 2 to 90 degrees.",
          f"- Strongest field anywhere else on the turn: {hall['side'][0][0]:.1f} mT, far below the most sensitive sensor's 3.5 mT, so there are no false pulses.",
          "- Weaker magnet or a bigger gap, worst-case sensor: " + ", ".join(f"{b:.0f} mT gives {w:.0f} degrees" for b, w in hall["weak"]) + ". Below about 12 mT it would not be seen at all.",
          "- The sensor switches on at a stronger field than it switches off at, so it reads the magnet about 2 degrees late. Nothing shows it now that the cylinder lights are gone; "
          "`trim -1.8` on the console would centre it.", "",
          "## Firmware against the routed board", "",
          "| Check | Result | Detail |", "|---|---|---|"]
    for name, ok, detail in board:
        L.append(f"| {name} | {'PASS' if ok else '**FAIL**'} | {detail} |")
    L += ["", "## What the simulation found", "",
          "**Firmware 1.4.0.** Until 1.3.0 the simulator's clock stood still inside the program, it used a simple step generator of its own and it took the motor for a "
          "perfect current source. That hid most of the faults below. Every one of them is now a check that fails on 1.3.0 "
          "(`tools/simulate_engine.py --firmware <folder>` runs all of this against another version):", "",
          "- **Turning the knob sent the engine to sleep.** Two clock readings 1 ms apart, taken in the wrong order, counted as 49.7 days without anyone there. "
          "The same mistake let `burnin` say PASSED the moment it was started.",
          "- **After a fault at standstill START did nothing any more** (ring pulsing fast for ever, only the plug helped). It happened on every bench start with the USB cable in first. "
          "The step library keeps a stop order that comes while nothing turns, and throws the next start away.",
          "- **A crank that slips on every turn went unnoticed,** also through a burn-in, and so did a stalled crank that rattles right at the sensor. Both stop the engine now.",
          "- **It pushed against a jam for longer than needed:** up to 4.0 s at idle and 5.4 s when already stuck at START. Now 3.0 and 4.4 s; "
          "with one magnet that comes round once per turn it cannot be much faster. One rare place is still as slow as before: a crank that starts with the magnet right "
          "at the sensor and jams within the next 30 degrees (up to 5.5 s at idle, 7.2 s in the slow search at 15 RPM).",
          "- **The first push in a jam is 2 to 3 times what the documents said** (above). The driver's current regulator was at its slowest setting; it is 8 times faster now.",
          "- **After a short supply dip the driver ran on its power-on settings:** twice the speed and about twice the strength, for up to 0.5 s, and unnoticed while standing or asleep. "
          "It is now looked at 10 times a second and before every start. A setting that gets lost on the wire is noticed too.",
          "- **Saving the running hours could stall the motor at speed:** now and then the memory has to be cleared first, which stops the whole ESP32 for 45 ms or more. "
          "Nothing is saved any more above 40 RPM.",
          "- **START:** a spark of 0.1 ms counted as a press, a worn contact as two or three; it was ignored while slowing down; a press during a failed start was remembered and started the "
          "engine later by itself; stuck in, it left the ring steady on for ever; held for 5 s at power-on it ended in a mode that nobody got out of, and holding it there reversed the motor for good.",
          "- **Noise on the hall sensor's wire:** ten short spikes a second were enough to add up to a false magnet while the crank turned slowly. "
          "A magnet signal of under 1 ms is ignored now; it runs on with 30 spikes a second.",
          "- **A crank turned by hand in ready** gave a false code 2 at the next START. A driver fault that was still there after START left the ring dark. "
          "A worn knob kept the engine awake day and night. With auto-sleep off it sped up by itself after 49.7 days.",
          "- **The upload page** took any ESP32 program, and anything that kept asking for it, even without the password, kept WiFi on.", "",
          "**Earlier versions:**", "",
          "- **Knob top speed (fixed in 1.1.0):** the knob's top position gave 119.2 RPM and never reached 120, because of the 1 RPM deadband.",
          "- **Fault codes on the ring (1.1.0):** the first version could cut the first group short (a fault 3 looked like 1 flash, then 3); the pattern now starts with a dark pause from the moment of the fault.",
          "- **Burn-in result (fixed in 1.1.0):** pass or fail was only shown on the removed cylinder lights, and after an unattended burn-in the engine "
          "went straight to sleep. Now it stays in READY with the ring steady on = passed, or flashing the fault code = failed, until START is pressed.",
          "- **Motor torque (corrected):** the stress test had the motor 1.4x too strong. At the set 400 mA it is 0.28 N m at the crank, not 0.40 (after the first moment of a jam, see above).",
          "- **Reversed motor (to check by hand):** if a coil is plugged in backwards the engine runs and reports no fault, but `home` parks it half a turn from TDC. "
          "The firmware cannot tell. At first power-up, watch that the crank turns the right way and piston 1 is at the top after `home`; "
          "if not, type `dir` on the console.",
          "- **Power cut:** the board holds up for only a few hundredths of a second. After a longer cut the engine restarts and waits, standing still; it never starts running by itself.", "",
          "## What is a guess in the model", "",
          "- **Friction** of the engine (0.05 N m) and the weight of the crank train (from the CAD volumes as solid plastic and steel).",
          "- **The first push in a jam:** worked out from the coil's resistance, inductance and back-EMF and from how the driver's datasheet describes its regulator. Nobody has measured it.",
          "- **How long calls take on the ESP32** (reading the clock, the knob, the driver). This changes how often a fault like the knob one shows, not whether it can.",
          "- **45 ms for clearing a page of the flash memory** is the usual figure for these chips; 100, 200 and 400 ms were tried too and pass.",
          "- **How long a supply dip must be** to reset the driver but not the ESP32: from the capacitors on the board.",
          "- Noise, heat and vibration are not modelled at all.", ""]
    open(os.path.join(ROOT, "docs", "SIMULATION.md"), "w").write("\n".join(L))
    for i, s in enumerate(scen):
        for name, ok, detail in parsed[i][0]:
            if not ok:
                print("FAIL", s[2], "|", name, "|", detail)
    for name, ok, detail in board:
        if not ok:
            print("FAIL board |", name, "|", detail)
    if not strong:
        print(f"FAIL friction margin | at 400 mA the motor turns only {weakest:.1f} times the guessed friction, 3 wanted")
    print(f"{n_checks - n_fail} of {n_checks} checks pass; wrote docs/SIMULATION.md")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
