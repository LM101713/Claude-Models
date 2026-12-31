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
B = REV in ("B", "C")
CC = REV == "C"          # rev C (2026-12-30, D135/D137): the TMC2209 rows were mirrored on A and B; C1 follows VM. Holes stay 3.2 mm: 3.7 needs J3 moved first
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
# Added 2026-12-04 from hand-soldering board #2 (docs/PCB_REV_B.md, D116):
#   - F1 is drawn at the size of the real fuse (RXEF200: 9.4 x 3.0 mm, 5.1 mm pitch) and sits
#     4.3 mm clear of the J1 plug (the 7.5 mm outline put a leaning fuse over the plug)
#   - every XH plug: a thick line on the wall with the 2 slots, and the word SLOTS beside it
#   - C2: 1.0 mm holes (were 0.8), so a hole that caught solder can be cleared with the leg
#   - values with their voltage on the cans, 2N3904 + FLAT at Q1, BAND at every diode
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


def header_fp(ref, value, pins, x0, y0, dx, dy, drill=1.0, size=1.7, silk=None, square1=True):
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
        pad.SetShape(pcbnew.PAD_SHAPE_RECT if i == 0 and square1 else pcbnew.PAD_SHAPE_CIRCLE)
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
    t.SetTextThickness(MM(max(0.12, size * 0.15)) if B else MM(size * 0.15))      # rev B: never thinner than a board house prints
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


def silk_line(x0, y0, x1, y1, width=0.15, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x0, y0))
    s.SetEnd(P(x1, y1))
    s.SetLayer(layer)
    s.SetWidth(MM(width))
    board.Add(s)


XH_WALL = 2.45           # XH header: pin row to the outside of the wall with the 2 slots
XH_END = 2.45            # first / last pin to the end of the housing


def xh_slot_mark(x0, y0, n, vertical=False):
    """Rev B: show which way round an XH header goes: a thick line just outside the wall that
    has the 2 slots, and the word SLOTS beside it. Both stay visible with the header in, so
    the same mark works for placing it and for checking it afterwards."""
    if not B:
        return
    span = 2.5 * (n - 1)
    bar, txt = XH_WALL + 0.7, XH_WALL + 1.65
    if vertical:             # J2 (turned 90 deg): pins run up the board, the slots face left
        silk_line(x0 - bar, y0 + XH_END, x0 - bar, y0 - span + 0.4, 0.5)     # stops short of the TMC2209 outline
        silk_text("SLOTS", x0 - txt, y0 - span / 2 + 1.0, 0.8, rot=90)
    else:
        silk_line(x0 - XH_END, y0 - bar, x0 + span + XH_END, y0 - bar, 0.5)
        silk_text("SLOTS", x0 + span / 2, y0 - txt, 0.8)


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
if CC:
    # Seen from above, pins down, EN at the RIGHT end of the upper row: DIR STEP CLK TX RX MS2 MS1 EN over
    # GND VIO B2 B1 A1 A2 GND VM (read off the real BTT V1.2 driver, photos 2026-12-30). TX (PDN2) is tied to RX:
    # on the BTT modules both only ever go to the chip's one PDN_UART pin.
    J1 = J1[::-1]
    J2 = J2[::-1]
    J1[3] = "TMC_UART"
header_fp("U3", "BTT TMC2209 V1.3", [(i + 1, n) for i, n in enumerate(J1)], TX0, TY, 2.54, 0.0)
header_fp("U3B", "BTT TMC2209 V1.3", [(i + 9, n) for i, n in enumerate(J2)], TX0, TY + 12.7, 2.54, 0.0)
T1, T2 = ["EN", "M1", "M2", "PDN", "PD2", "CLK", "STP", "DIR"], ["VM", "GND", "2B", "2A", "1A", "1B", "VIO", "GND"]
if CC:
    T1, T2 = ["DIR", "STP", "CLK", "TX", "RX", "M2", "M1", "EN"], ["GND", "VIO", "B2", "B1", "A1", "A2", "GND", "VM"]
for i, (a, b) in enumerate(zip(T1, T2)):
    silk_text(a, TX0 + 2.54 * i, TY + 2.4, 0.8, rot=90)
    silk_text(b, TX0 + 2.54 * i, TY + 12.7 - 2.4, 0.8, rot=90)
silk_rect(TX0 - 1.8, TY - 1.8, TX0 + 2.54 * 7 + 1.8, TY + 12.7 + 1.8)
silk_text("TMC2209   EN this end >" if CC else "TMC2209  EN pin here ^", TX0 + 8.9, TY + 6.35, 0.9)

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
    silk_text("Pololu D24V25F5", 68.5, 38.6, 0.8)
    silk_text("OR U4 - never both", 68.5, 40.2, 0.8)
    # U4 (D123): a second place for the 5 V regulator, inside the Pololu's square, for a board
    # the factory assembles. A 3-pin SIP switching module, K7805-1000R3 type (the same shape and
    # pin order as RECOM's R-78E: 1 VIN, 2 GND, 3 OUT), which the assembler stocks; the Pololu is
    # not something they stock. Fit ONE of U2 / U4, never both.
    U4X, U4Y = 65.96, 48.0
    u4 = lib_fp("Converter_DCDC", "Converter_DCDC_RECOM_R-78E-0.5_THT", "U4", "K7805-1000R3", U4X, U4Y, 0,
                {"1": "V12", "2": "GND", "3": "V5"})
    u4.Reference().SetVisible(False)
    u4.Value().SetVisible(False)
    silk_text("U4 K7805", 68.5, 44.6, 0.8)
    for i, nm in enumerate(["IN", "GND", "OUT"]):
        silk_text(nm, U4X + 2.54 * i, 51.4, 0.8)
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
if B:
    silk_text("MOTOR A1 A2 B1 B2", 79.0, 33.6, 0.8, rot=90)
else:
    silk_text("MOTOR A1 A2 B1 B2", 80.5, 28.0 + 3.75, 0.9, rot=90)
for x0, y0, n in ((74.0, 63.0, 2), (9.0, 63.0, 3), (22.0, 63.0, 3), (35.0, 63.0, 4)):
    xh_slot_mark(x0, y0, n)
xh_slot_mark(84.5, 28.0, 4, vertical=True)
if B:
    xh_slot_mark(49.0, 63.0, 2)
    lib_fp(JST, "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", "J8", "BODY GND", 49.0, 63.0, 0, {"1": "GND", "2": "GND"})
    silk_text("BODY GND", 50.25, LY, 0.9)
    silk_text("MOTOR PLUG", 62.6 if CC else 74.0, 24.5 if CC else 23.5, 0.8)
    silk_text("12V OFF FIRST", 62.6 if CC else 74.0, 26.3 if CC else 25.3, 0.8)
    # test pads for the meter (probe tip sits in the hole)
    header_fp("TP", "test pads", [(1, "V12"), (2, "V5"), (3, "V3"), (4, "GND")], 86.0, 50.5, 0.0, 2.54, drill=1.0, size=2.0)
    for i, nm in enumerate(["12V", "5V", "3V3", "GND"]):
        silk_text(nm, 82.6, 50.5 + 2.54 * i, 0.9)

# ---------------------------------------------------------------- power input chain
if B:
    # RXEF200 (2 A hold, 72 V): body up to 9.4 x 3.0 mm, leads 0.81 mm at 5.1 mm. Drawn at that
    # size and moved left: 4.3 mm of clear board to the J1 housing, 3.9 mm to J8.
    F1X, F1Y, F1P = 60.0, 63.0, 5.1               # pad 1 (12V_IN) is the right-hand one, next to J1
    header_fp("F1", "RXEF200 2A", [(1, "12V_IN"), (2, "12V_F")], F1X + F1P, F1Y, -F1P, 0.0, drill=1.1, size=2.1, square1=False)
    silk_rect(F1X + F1P / 2 - 4.8, F1Y - 1.7, F1X + F1P / 2 + 4.8, F1Y + 1.7)
    silk_text("2A", F1X + F1P / 2, F1Y, 0.8)
    silk_text("F1 RXEF200", F1X + F1P / 2, F1Y + 2.75, 0.8)
else:
    lib_fp("Capacitor_THT", "C_Disc_D7.5mm_W5.0mm_P5.00mm", "F1", "PPTC 2A", 63.0, 63.0, 0, {"1": "12V_IN", "2": "12V_F"})
lib_fp("Diode_THT", "D_DO-201AD_P15.24mm_Horizontal", "D1", "1N5822", 70.0, 57.0, 180, {"2": "12V_F", "1": "V12"})
lib_fp("Diode_THT", "D_DO-15_P10.16mm_Horizontal", "D2", "P6KE18A", 48.0, 48.0, 0, {"1": "V12", "2": "GND"})
C1X, C1Y = (70.2, 26.8) if CC else (62.0, 26.5) if B else (81.0, 53.5)      # rev B: 7.8 mm from the driver's VM pin (E13)
lib_fp("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm", "C1", "220uF 50V+", C1X, C1Y, 0, {"1": "V12", "2": "GND"})
c2 = lib_fp("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm", "C2", "470uF 25V+", 81.25, 43.0, 0, {"1": "V5", "2": "GND"})
if B:
    # 1.0 mm holes like C1 (0.8 in the library part): a hole that caught stray solder on board #2
    # had to be cleared by melting it and pushing the leg through. Pads 1.9: 1.6 mm between them.
    for pad in c2.Pads():
        pad.SetDrillSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
        pad.SetSize(pcbnew.VECTOR2I(MM(1.9), MM(1.9)))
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
        if v and f.GetReference() not in ("C1", "C2", "D1", "D2", "D3", "F1"):
            value_text(f, v)
    silk_text("220uF 50V", 62.6 if CC else 74.4, 30.3, 0.8)      # the cans and diodes have their own drawing: value beside it
    silk_text("470uF 25V", 83.0, 47.9, 0.8)
    # diodes: the value, and BAND at the end where the stripe on the part goes (the K pad)
    silk_text("BAND", 18.3, 44.0, 0.8)
    silk_text("1N5817", 23.4, 44.0, 0.8)
    silk_text("BAND", 50.0, 51.0, 0.8)
    silk_text("P6KE18A", 54.7, 51.0, 0.8)
    silk_text("BAND", 67.3, 53.6, 0.8)
    silk_text("1N5822", 61.5, 53.6, 0.8)
    # transistor: its value, and FLAT inside the outline on the side its flat face goes
    silk_text("2N3904", 48.04, 52.4, 0.8)
    silk_text("FLAT", 48.04, 57.27, 0.8)
    silk_text("V8 display engine controller  rev " + REV + "  2026-12", 30.0, 3.6, 1.0)
else:
    silk_text("V8 display engine controller  rev A  2026-11", 45.0, 68.3, 1.0)
for f in board.GetFootprints():                 # the connector labels above replace their references
    if f.GetReference() in ("J1", "J3", "J6", "J7", "J8") or (B and f.GetReference() == "J2"):
        f.Reference().SetVisible(False)
    if f.GetReference() == "F1" and not B:
        f.Reference().SetPosition(P(65.5, 67.3))
    if f.GetReference() == "Q1" and B:
        f.Reference().SetPosition(P(43.6, 52.4))
    if f.GetReference() == "C1":
        f.Reference().SetPosition(P(62.6, 28.6) if CC else P(69.3, 30.3) if B else P(83.5, 59.6))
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
