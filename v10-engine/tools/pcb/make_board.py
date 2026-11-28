"""V8 controller board: places every part, assigns the nets, adds the outline,
mounting holes and ground pours, and writes pcb/v8_controller_unrouted.kicad_pcb.
Routing is done by tools/pcb/route.py, then GND pours by finish_board.py (build_pcb.sh).

    /usr/bin/python3 tools/pcb/make_board.py        (system python: needs the pcbnew module)

The circuit is docs/ELECTRONICS_NETLIST.csv minus the LED outputs (decision D77):
U4 (74AHCT125), R4, R5, J4, J5 and their nets are gone. Board size and the 4
mounting holes match the pan floor panel standoffs (skin/params.json:
pan_board_holes, 85 x 65 mm pattern, 90 x 70 board).
"""
import os
import pcbnew

from rev import REV, pcb_dir

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = pcb_dir(ROOT)
B = REV == "B"
# Rev B (draft for the order after engine #1, docs/PCB_REV_B.md). Same size, mounting holes,
# connectors and pin-out as rev A, so the firmware, the leads and the pan floor panel stay as
# they are. Changes (docs/STRESS_TEST.md E10, E13, E16 and the build notes):
#   - 1 k in series with START, HALL and KNOB where they leave the board (R9, R10, R11),
#     100 nF on START (C6): static from a finger no longer goes straight into an ESP32 pin
#   - J8, two ground pins for the metal bodies of the knob and the START button
#   - C1 next to the driver's supply pin (was 39.6 mm away)
#   - the regulator plugs in: 5 pads EN / VIN / GND / GND / OUT at 2.54 mm
#   - test pads 12V / 5V / 3V3 / GND for the meter
#   - part values printed on the board, '12 V off first' at the motor plug
FP = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM
W, H = 90.0, 70.0
OX, OY = 100.0, 100.0          # board origin on the KiCad sheet


board = pcbnew.BOARD()
nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


def lib_fp(lib, name, ref, value, x, y, rot=0.0, pads=None):
    f = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref)
    f.SetValue(value)
    board.Add(f)
    f.SetPosition(P(x, y))
    if rot:
        f.SetOrientationDegrees(rot)
    for pad in f.Pads():
        n = (pads or {}).get(pad.GetNumber())
        if n:
            pad.SetNet(net(n))
    return f


def header_fp(ref, value, pins, x0, y0, dx, dy, drill=1.0, size=1.7, silk=None):
    """Custom through-hole header: pins = [(number, net or None)], placed from
    (x0, y0) stepping (dx, dy). Square pad 1."""
    f = pcbnew.FOOTPRINT(board)
    f.SetReference(ref)
    f.SetValue(value)
    f.Reference().SetVisible(False)         # these get hand-drawn silkscreen labels instead
    f.Value().SetVisible(False)
    board.Add(f)
    f.SetPosition(P(x0, y0))
    for i, (num, n) in enumerate(pins):
        pad = pcbnew.PAD(f)
        pad.SetNumber(str(num))
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pad.SetShape(pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        pad.SetDrillSize(pcbnew.VECTOR2I(MM(drill), MM(drill)))
        pad.SetLayerSet(pad.PTHMask())
        f.Add(pad)
        pad.SetPos0(pcbnew.VECTOR2I(MM(i * dx), MM(i * dy)))
        pad.SetPosition(P(x0 + i * dx, y0 + i * dy))
        if n:
            pad.SetNet(net(n))
    return f


def silk_text(text, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0.0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.15))
    if rot:
        t.SetTextAngleDegrees(rot)
    board.Add(t)


def silk_rect(x0, y0, x1, y1, layer=pcbnew.F_SilkS):
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(0.15))
        board.Add(s)


def value_text(fp, text, dy=0.0, size=0.8):
    """Rev B: the part's value printed where the part goes (under its body)."""
    if not B:
        return
    xs = [pcbnew.ToMM(q.GetPosition().x) - OX for q in fp.Pads()]
    ys = [pcbnew.ToMM(q.GetPosition().y) - OY for q in fp.Pads()]
    silk_text(text, sum(xs) / len(xs), sum(ys) / len(ys) + dy, size)


# Rev B: HALL, KNOB and START each get, at the plug, their capacitor to ground and then 1 k in
# series to the ESP32 pin. A static shock on a wire charges the capacitor (100 nF: 8 kV from a
# finger becomes about 12 V) and the 1 k lets only milliamps reach the pin. The hall pull-up
# and its 10 nF stay electrically where rev A has them, so the timing is the same.
SFX = "_IN" if B else ""

# ---------------------------------------------------------------- outline
for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a))
    s.SetEnd(P(*b))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.1))
    board.Add(s)
for i, (x, y) in enumerate(((2.5, 2.5), (87.5, 2.5), (2.5, 67.5), (87.5, 67.5))):
    lib_fp("MountingHole", "MountingHole_3.2mm_M3", f"H{i + 1}", "M3", x, y)

# ---------------------------------------------------------------- ESP32-DevKitC-32E (U1)
# two rows of 19, 22.86 mm apart (measured); pin 1 (3V3) at the antenna end. USB end at the left edge.
LEFT = ["V3", None, None, None, None, None, "KNOB", "HALL", "DRV_EN", "STEP", "DIR", "START", None, "GND",
        "RING_PWM", None, None, None, "V5_MCU"]                  # 3V3 EN VP VN 34 35 32 33 25 26 27 14 12 GND 13 SD2 SD3 CMD 5V
RIGHT = ["GND", None, "UART_TX", None, None, "TMC_UART", "GND", None, None, None, None, None, None, None, None,
         None, None, None, None]                                  # GND 23 22 TX RX 21 GND 19 18 5 17 16 4 0 2 15 SD1 SD0 CLK
LNAME = ["3V3", "EN", "VP", "VN", "34", "35", "32", "33", "25", "26", "27", "14", "12", "GND", "13", "D2", "D3", "CMD", "5V"]
RNAME = ["GND", "23", "22", "TX", "RX", "21", "GND", "19", "18", "5", "17", "16", "4", "0", "2", "15", "D1", "D0", "CLK"]
ESP_ROW = 22.86                       # measured on the real board 2026-11-24 (0.9 in, not 25.4)
ESP_X1, ESP_Y = 52.72, 9.0            # pin 1 position; rows step -2.54 in x towards the USB end
header_fp("U1", "ESP32-DevKitC-32E", [(i + 1, n) for i, n in enumerate(LEFT)], ESP_X1, ESP_Y, -2.54, 0.0)
header_fp("U1B", "ESP32-DevKitC-32E", [(i + 20, n) for i, n in enumerate(RIGHT)], ESP_X1, ESP_Y + ESP_ROW, -2.54, 0.0)
for i in range(19):
    x = ESP_X1 - 2.54 * i
    silk_text(LNAME[i], x, ESP_Y + 2.2, 0.8, rot=90)
    silk_text(RNAME[i], x, ESP_Y + ESP_ROW - 2.2, 0.8, rot=90)
silk_rect(ESP_X1 - 2.54 * 18 - 3.5, ESP_Y - 1.25, ESP_X1 + 5.2, ESP_Y + ESP_ROW + 1.25)
silk_text("ESP32-DevKitC-32E  (USB this end <)", 30.0, ESP_Y + ESP_ROW / 2, 1.1)
silk_text("antenna", ESP_X1 + 4.5, ESP_Y + ESP_ROW / 2, 0.9, rot=90)

# ---------------------------------------------------------------- TMC2209 stepstick (U3)
TX0, TY = 62.0, 6.0
J1 = ["DRV_EN", "GND", "GND", "TMC_UART", None, "GND", "STEP", "DIR"]     # EN MS1 MS2 PDN_UART PDN2 CLK STEP DIR
J2 = ["V12", "GND", "MOT_A2", "MOT_A1", "MOT_B1", "MOT_B2", "V3", "GND"]   # VM GND A2 A1 B1 B2 VIO GND
header_fp("U3", "BTT TMC2209 V1.3", [(i + 1, n) for i, n in enumerate(J1)], TX0, TY, 2.54, 0.0)
header_fp("U3B", "BTT TMC2209 V1.3", [(i + 9, n) for i, n in enumerate(J2)], TX0, TY + 12.7, 2.54, 0.0)
for i, (a, b) in enumerate(zip(["EN", "M1", "M2", "PDN", "PD2", "CLK", "STP", "DIR"], ["VM", "GND", "2B", "2A", "1A", "1B", "VIO", "GND"])):
    silk_text(a, TX0 + 2.54 * i, TY + 2.4, 0.8, rot=90)
    silk_text(b, TX0 + 2.54 * i, TY + 12.7 - 2.4, 0.8, rot=90)
silk_rect(TX0 - 1.8, TY - 1.8, TX0 + 2.54 * 7 + 1.8, TY + 12.7 + 1.8)
silk_text("TMC2209  EN pin here ^", TX0 + 8.9, TY + 6.35, 0.9)

# ---------------------------------------------------------------- Pololu regulator (U2)
# D24V25F5 pin order is not confirmed, so the board does not assume it: three labelled
# pads (12V / GND / 5V) take short wire links from the regulator's own labelled pins
# VIN / GND / VOUT. Its EN / SHDN / PG pins stay unconnected. The regulator sits on the
# outlined area, held by double-sided foam tape.
if B:
    # the regulator plugs in. Pin order read off the real part (photo 2026-11-23, D86):
    # EN, VIN, GND, GND, OUT at 2.54 mm. EN stays unconnected (it has its own pull-up).
    # Turn the module so its labels match the board's; if it then points away from the
    # outlined area, fit it the other way up. The outline assumes the pin row is centred
    # on the 17.8 mm module: check on paper before ordering (docs/PCB_REV_B.md).
    RX0, RY = 63.42, 36.5
    header_fp("U2", "Pololu D24V25F5 5V", [(1, None), (2, "V12"), (3, "GND"), (4, "GND"), (5, "V5")], RX0, RY, 2.54, 0.0, drill=1.1, size=1.9)
    for i, nm in enumerate(["EN", "VIN", "GND", "GND", "OUT"]):
        silk_text(nm, RX0 + 2.54 * i, RY - 2.7, 0.8, rot=90)
    silk_rect(59.6, 35.1, 77.4, 52.9)
    silk_text("Pololu D24V25F5", 68.5, 43.5, 1.0)
    silk_text("match the labels", 68.5, 45.5, 0.8)
else:
    RX0, RY = 63.27, 30.5
    header_fp("U2", "Pololu D24V25F5 5V", [(1, "V12"), (2, "GND"), (3, "V5")], RX0, RY, 2.54, 0.0, drill=1.1, size=2.0)
    for i, nm in enumerate(["12V", "GND", "5V"]):
        silk_text(nm, RX0 + 2.54 * i, RY - 2.6, 0.8, rot=90)
    silk_text("to VIN GND VOUT", RX0 + 2.54, RY + 2.2, 0.8)
    silk_rect(59.5, 34.0, 77.5, 52.0)                       # 17.8 mm square module, taped here
    silk_text("Pololu D24V25F5", 68.5, 41.5, 1.0)
    silk_text("(foam tape)", 68.5, 43.5, 0.8)

# ---------------------------------------------------------------- connectors (JST XH, vertical)
JST = "Connector_JST"
lib_fp(JST, "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", "J1", "12V IN", 74.0, 63.0, 0, {"1": "12V_IN", "2": "GND"})
lib_fp(JST, "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "J2", "MOTOR", 84.5, 28.0, 90, {"1": "MOT_A1", "2": "MOT_A2", "3": "MOT_B1", "4": "MOT_B2"})
lib_fp(JST, "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", "J3", "HALL", 9.0, 63.0, 0, {"1": "V3", "2": "GND", "3": "HALL" + SFX})
lib_fp(JST, "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", "J6", "KNOB", 22.0, 63.0, 0, {"1": "V3", "2": "KNOB" + SFX, "3": "GND"})
lib_fp(JST, "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "J7", "START", 35.0, 63.0, 0, {"1": "START" + SFX, "2": "GND", "3": "V12", "4": "RING_K"})
LY = 68.4 if B else 58.5               # rev B: connector labels below the plugs (R9-R11 sit above them)
for ref, x, y, txt in (("J1", 75.25, 68.3, "12V IN + -"), ("J3", 11.5, LY, "HALL 3V G S"), ("J6", 24.5, LY, "KNOB 3V W G"),
                       ("J7", 38.75, LY, "START S G 12V LED")):
    silk_text(txt, x, y, 0.9)
silk_text("MOTOR A1 A2 B1 B2", 80.5, 28.0 + 3.75, 0.9, rot=90)
if B:
    lib_fp(JST, "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", "J8", "BODY GND", 49.0, 63.0, 0, {"1": "GND", "2": "GND"})
    silk_text("BODY GND", 50.25, LY, 0.9)
    silk_text("MOTOR PLUG", 75.2, 24.2, 0.85)
    silk_text("12V OFF FIRST", 75.2, 26.2, 0.85)
    # test pads for the meter (probe tip sits in the hole)
    header_fp("TP", "test pads", [(1, "V12"), (2, "V5"), (3, "V3"), (4, "GND")], 86.0, 50.5, 0.0, 2.54, drill=1.0, size=2.0)
    for i, nm in enumerate(["12V", "5V", "3V3", "GND"]):
        silk_text(nm, 82.6, 50.5 + 2.54 * i, 0.9)

# ---------------------------------------------------------------- power input chain
lib_fp("Capacitor_THT", "C_Disc_D7.5mm_W5.0mm_P5.00mm", "F1", "PPTC 2A", 63.0, 63.0, 0, {"1": "12V_IN", "2": "12V_F"})
lib_fp("Diode_THT", "D_DO-201AD_P15.24mm_Horizontal", "D1", "1N5822", 70.0, 57.0, 180, {"2": "12V_F", "1": "V12"})
lib_fp("Diode_THT", "D_DO-15_P10.16mm_Horizontal", "D2", "P6KE18A", 48.0, 48.0, 0, {"1": "V12", "2": "GND"})
C1X, C1Y = (62.0, 26.5) if B else (81.0, 53.5)      # rev B: 7.8 mm from the driver's VM pin (E13)
lib_fp("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm", "C1", "220uF 50V+", C1X, C1Y, 0, {"1": "V12", "2": "GND"})
lib_fp("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm", "C2", "470uF 25V+", 81.25, 43.0, 0, {"1": "V5", "2": "GND"})
lib_fp("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm", "C3", "100nF", 3.5, 41.5, 0, {"1": "V5", "2": "GND"})
lib_fp("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", "D3", "1N5817", 16.0, 41.5, 0, {"2": "V5", "1": "V5_MCU"})

# ---------------------------------------------------------------- small signal parts
RES = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal")
lib_fp(*RES, "R1", "1k", 32.0, 41.5, 0, {"1": "UART_TX", "2": "TMC_UART"})
lib_fp(*RES, "R3", "10k", 32.0, 46.0, 0, {"1": "V3", "2": "DRV_EN"})
lib_fp(*RES, "R6", "10k", 4.0, 47.0, 0, {"1": "V3", "2": "HALL" + SFX})
lib_fp(*RES, "R7", "1k", 32.0, 50.5, 0, {"1": "RING_PWM", "2": "Q1_BASE"})
lib_fp(*RES, "R8", "100k", 32.0, 55.0, 0, {"1": "Q1_BASE", "2": "GND"})
lib_fp("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm", "C4", "10nF", 4.0, 52.0, 0, {"1": "HALL" + SFX, "2": "GND"})
lib_fp("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm", "C5", "100nF", 17.0, 52.0, 0, {"1": "KNOB" + SFX, "2": "GND"})
lib_fp("Package_TO_SOT_THT", "TO-92_Inline_Wide", "Q1", "2N3904", 45.5, 56.0, 0, {"1": "GND", "2": "Q1_BASE", "3": "RING_K"})
if B:
    lib_fp(*RES, "R10", "1k", 4.0, 56.5, 0, {"1": "HALL", "2": "HALL_IN"})
    lib_fp(*RES, "R11", "1k", 17.0, 56.5, 0, {"1": "KNOB", "2": "KNOB_IN"})
    lib_fp(*RES, "R9", "1k", 46.0, 42.6, 0, {"1": "START_IN", "2": "START"})
    lib_fp("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm", "C6", "100nF", 45.0, 38.5, 0, {"1": "START_IN", "2": "GND"})
    VAL = dict(R1="1k", R3="10k", R6="10k", R7="1k", R8="100k", R9="1k", R10="1k", R11="1k", C3="104", C4="103", C5="104", C6="104",
               D1="1N5822", D2="P6KE18A", D3="1N5817", F1="2A", C1="220uF", C2="470uF")
    for f in list(board.GetFootprints()):
        v = VAL.get(f.GetReference())
        if v and f.GetReference() not in ("C1", "C2", "D1", "D2", "D3"):
            value_text(f, v)
    silk_text("220uF", 74.6, 30.3, 0.8)          # the cans and diodes have their own drawing: value beside it
    silk_text("470uF", 83.0, 47.9, 0.8)
    silk_text("1N5817", 21.1, 44.0, 0.8)
    silk_text("P6KE18A", 53.1, 51.0, 0.8)
    silk_text("1N5822", 63.4, 53.6, 0.8)
    silk_text("V8 display engine controller  rev B  DRAFT", 30.0, 3.6, 1.0)
else:
    silk_text("V8 display engine controller  rev A  2026-11", 45.0, 68.3, 1.0)
for f in board.GetFootprints():                 # the connector labels above replace their references
    if f.GetReference() in ("J1", "J3", "J6", "J7", "J8") or (B and f.GetReference() == "J2"):
        f.Reference().SetVisible(False)
    if f.GetReference() == "F1":
        f.Reference().SetPosition(P(65.5, 67.3))
    if f.GetReference() == "C1":
        f.Reference().SetPosition(P(71.0, 30.3) if B else P(83.5, 59.6))
    if f.GetReference() == "D1":
        f.Reference().SetPosition(P(62.4, 57.0))

# ---------------------------------------------------------------- design rules
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(MM(0.5))
nc.SetClearance(MM(0.25))
nc.SetViaDiameter(MM(0.9))
nc.SetViaDrill(MM(0.45))
ds.m_MinClearance = MM(0.2)
ds.m_TrackMinWidth = MM(0.25)

os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "v8_controller_unrouted.kicad_pcb")
board.Save(path)
print("wrote", path, "nets:", len(nets), "footprints:", len(board.GetFootprints()))
