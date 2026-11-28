"""Pictures for docs/SOLDERING_GUIDE.md: the real board artwork (pcb/img/board_top.png),
darkened, with only the parts of one step lit up, outlined and labelled, and the pad that
sets the direction of a part (band / + / pin 1) marked.

    python3.13 tools/pcb/soldering_pictures.py      -> docs/img/solder/*.png
"""
import json
import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "img", "solder")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# board mm -> picture px, measured on the mounting holes (2.5, 2.5) and (87.5, 67.5)
SX, OX = 19.576, 18.56
SY, OY = 19.577, 49.36

PARTS = {p["ref"]: p for p in json.load(open(os.path.join(ROOT, "pcb", "footprints.json")))}
MARGIN = dict(R=1.9, D1=3.4, D2=2.6, D3=2.1, C3=1.9, C4=1.9, C5=1.9, C1=5.6, C2=4.6, Q1=2.9, F1=3.0, J=3.3, U=1.7, U2=1.8)

# (step file, title, [(ref, label, mark)])  mark: None | "band" | "plus" | "pin1"
STEPS = [
    ("01_resistors", "STEP 1: the 5 resistors (either way round)",
     [("R1", "R1  1k", None), ("R7", "R7  1k", None), ("R3", "R3  10k", None), ("R6", "R6  10k", None), ("R8", "R8  100k", None)]),
    ("02_diodes", "STEP 2: the 3 diodes - the BAND goes to the SQUARE pad",
     [("D3", "D3  1N5817 (small)", "band"), ("D2", "D2  P6KE18A", "band"), ("D1", "D1  1N5822 (big)", "band")]),
    ("03_small_caps", "STEP 3: the 3 small orange capacitors (either way round)",
     [("C3", "C3  '104'", None), ("C5", "C5  '104'", None), ("C4", "C4  '103'", None)]),
    ("04_transistor", "STEP 4: the transistor - flat face like the drawing",
     [("Q1", "Q1  2N3904", None)]),
    ("05_fuse", "STEP 5: the fuse (either way round)",
     [("F1", "F1  2 A fuse ('200')", None)]),
    ("06_headers", "STEP 6: the 4 socket strips - plug the modules in first",
     [("U1", "ESP32 socket (19)", "pin1"), ("U1B", "ESP32 socket (19)", None), ("U3", "driver socket (8)", None), ("U3B", "driver socket (8)", None)]),
    ("07_connectors", "STEP 7: the 5 white plugs - turn each to match its white outline",
     [("J1", "J1  12V IN", "pin1"), ("J2", "J2  MOTOR", "pin1"), ("J3", "J3  HALL", "pin1"), ("J6", "J6  KNOB", "pin1"), ("J7", "J7  START", "pin1")]),
    ("08_big_caps", "STEP 8: the 2 big capacitors - LONG leg in the SQUARE pad",
     [("C2", "C2  470 uF 25 V", "plus"), ("C1", "C1  220 uF 50 V (bigger)", "plus", "below")]),
    ("09_regulator", "STEP 9: the 5 V regulator - 3 short wires",
     [("U2", "12V  GND  5V pads", "pin1")]),
]


def px(x, y):
    return OX + x * SX, OY + y * SY


def part_box(ref):
    p = PARTS[ref]
    xs = [q[0] for q in p["pads"]]
    ys = [q[1] for q in p["pads"]]
    key = ref if ref in MARGIN else ("R" if ref.startswith("R") else "J" if ref.startswith("J") else "U" if ref.startswith("U") else ref)
    m = MARGIN.get(key, 2.0)
    if ref in ("C1", "C2"):                     # round can centred between its legs
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        return cx - m, cy - m, cx + m, cy + m
    return min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m


def draw_step(name, title, items, base):
    dim = ImageEnhance.Brightness(base).enhance(0.32)
    img = dim.copy()
    d = ImageDraw.Draw(img)
    f_lab = ImageFont.truetype(FONT, 30)
    f_mark = ImageFont.truetype(FONT, 26)
    used = []
    for ref, label, mark, *opt in items:
        x0, y0, x1, y1 = part_box(ref)
        a, b = px(x0, y0)
        c, e = px(x1, y1)
        box = tuple(int(v) for v in (a, b, c, e))
        img.paste(base.crop(box), box[:2])
        d.rounded_rectangle(box, 10, outline=(255, 214, 0), width=6)
        tw = d.textlength(label, font=f_lab)
        lx = min(max(box[0], 8), img.width - tw - 16)
        ly = box[1] - 44 if box[1] > 150 and "below" not in opt else box[3] + 8
        for (u0, v0, u1, v1) in used:                       # keep labels apart: go below the part instead
            if lx < u1 and lx + tw > u0 and ly < v1 and ly + 40 > v0:
                ly = box[3] + 8
        used.append((lx - 8, ly - 4, lx + tw + 8, ly + 38))
        d.rounded_rectangle((lx - 8, ly - 4, lx + tw + 8, ly + 38), 8, fill=(255, 214, 0))
        d.text((lx, ly), label, font=f_lab, fill=(0, 0, 0))
        if mark:
            p1 = PARTS[ref]["pads"][0]
            cx, cy = px(*p1)
            r = 26
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 40, 40), width=6)
            txt = {"band": "BAND here", "plus": "+ LONG leg", "pin1": "pin 1"}[mark]
            tw2 = d.textlength(txt, font=f_mark)
            tx = cx - tw2 / 2
            ty = cy + r + 6 if cy < img.height - 120 else cy - r - 40
            if ref in ("J1", "J3", "J6", "J7", "F1"):
                ty = cy - r - 40
            d.rounded_rectangle((tx - 6, ty - 2, tx + tw2 + 6, ty + 32), 6, fill=(255, 40, 40))
            d.text((tx, ty), txt, font=f_mark, fill=(255, 255, 255))
    bar = Image.new("RGB", (img.width, 90), (20, 20, 20))
    db = ImageDraw.Draw(bar)
    db.text((24, 22), title, font=ImageFont.truetype(FONT, 40), fill=(255, 255, 255))
    out = Image.new("RGB", (img.width, img.height + 90))
    out.paste(bar, (0, 0))
    out.paste(img, (0, 90))
    out = out.resize((out.width * 2 // 3, out.height * 2 // 3), Image.LANCZOS)
    out.save(os.path.join(OUT, name + ".png"), optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    base = Image.open(os.path.join(ROOT, "pcb", "img", "board_top.png")).convert("RGB")
    for name, title, items in STEPS:
        draw_step(name, title, items, base)
    all_items = [it[0] for _, _, items in STEPS for it in items if it[0] not in ("U1B", "U3B")]
    draw_step("00_map", "THE WHOLE BOARD: where everything goes", [(r, r, None) for r in all_items], base)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
