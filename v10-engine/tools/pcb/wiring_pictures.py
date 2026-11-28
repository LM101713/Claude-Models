"""Pictures for docs/WIRING_GUIDE.md: one per plug on the controller board.

Left: the real board artwork (pcb/img/board_top.png), darkened, with the plug lit up and its
pins numbered. Right: the lead drawn out, every wire from its pin to the part's terminal.

    python3.13 tools/pcb/wiring_pictures.py      -> docs/img/wiring/*.png
"""
import json
import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "img", "wiring")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# board mm -> board_top.png px (same calibration as soldering_pictures.py)
SX, OX = 19.576, 18.56
SY, OY = 19.577, 49.36
PARTS = {p["ref"]: p for p in json.load(open(os.path.join(ROOT, "pcb", "footprints.json")))}

W, H = 1700, 820
YEL = (255, 214, 0)
RED = (230, 40, 40)
INK = (25, 25, 25)
COL = dict(red=(220, 30, 30), black=(30, 30, 30), green=(0, 150, 60), blue=(30, 80, 220),
           white=(235, 235, 235), yellow=(240, 200, 0), grey=(130, 130, 130))


def f(size, bold=True):
    return ImageFont.truetype(FONT if bold else FONT_R, size)


def board_panel(base, ref, w=640):
    """A zoomed view of the board around `ref`, its pads numbered (pin 1 red), with a small
    picture of the whole board in the corner showing where it is."""
    pads = PARTS[ref]["pads"]
    xs = [p[0] for p in pads]
    ys = [p[1] for p in pads]
    cx_mm, cy_mm = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    hw, hh = 16.0, 11.0
    x0 = min(max(cx_mm - hw, -0.8), 90.8 - 2 * hw)
    y0 = min(max(cy_mm - hh, -0.8), 70.8 - 2 * hh)
    crop = base.crop(tuple(int(v) for v in (OX + x0 * SX, OY + y0 * SY, OX + (x0 + 2 * hw) * SX, OY + (y0 + 2 * hh) * SY)))
    k = w / crop.width
    img = ImageEnhance.Brightness(crop).enhance(0.55).resize((w, int(crop.height * k)), Image.LANCZOS)
    d = ImageDraw.Draw(img)

    def z(x, y):
        return (OX + x * SX - (OX + x0 * SX)) * k, (OY + y * SY - (OY + y0 * SY)) * k
    a = z(min(xs) - 1.6, min(ys) - 1.6)
    b = z(max(xs) + 1.6, max(ys) + 1.6)
    d.rounded_rectangle((*a, *b), 12, outline=YEL, width=7)
    for i, (x, y) in enumerate(pads):
        cx, cy = z(x, y)
        r = 23
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=RED if i == 0 else YEL, outline=(0, 0, 0), width=3)
        t = str(i + 1)
        tw = d.textlength(t, font=f(30))
        d.text((cx - tw / 2, cy - 18), t, font=f(30), fill=(255, 255, 255) if i == 0 else (0, 0, 0))
    # where on the board: a small whole-board picture
    th = ImageEnhance.Brightness(base).enhance(0.45).resize((200, int(base.height * 200 / base.width)), Image.LANCZOS)
    dt = ImageDraw.Draw(th)
    q = 200 / base.width
    dt.rectangle(((OX + (min(xs) - 2) * SX) * q, (OY + (min(ys) - 2) * SY) * q,
                  (OX + (max(xs) + 2) * SX) * q, (OY + (max(ys) + 2) * SY) * q), outline=YEL, width=4)
    corner = (8, 8) if cy_mm > 35 else (8, img.height - th.height - 8)
    if ref == "J2":
        corner = (8, img.height - th.height - 8)
    d.rectangle((corner[0] - 3, corner[1] - 3, corner[0] + th.width + 3, corner[1] + th.height + 3), fill=(255, 255, 255))
    img.paste(th, corner)
    return img


def plug(d, x, y0, n, pitch, names):
    """The white plug on the lead, pins top to bottom. Returns each pin's wire exit point."""
    d.rounded_rectangle((x, y0 - 50, x + 90, y0 + (n - 1) * pitch + 50), 10, fill=(245, 245, 240), outline=INK, width=4)
    pts = []
    for i in range(n):
        y = y0 + i * pitch
        r = 26
        d.ellipse((x + 45 - r, y - r, x + 45 + r, y + r), fill=RED if i == 0 else (255, 255, 255), outline=INK, width=3)
        t = str(i + 1)
        tw = d.textlength(t, font=f(32))
        d.text((x + 45 - tw / 2, y - 20), t, font=f(32), fill=(255, 255, 255) if i == 0 else INK)
        tw = d.textlength(names[i], font=f(22, False))
        d.text((x - 14 - tw, y - 13), names[i], font=f(22, False), fill=INK)
        pts.append((x + 90, y))
    return pts


def hwire(d, a, x1, colour, tag):
    """A straight wire from pin a to x1, ending in a tag that says where it goes."""
    c = COL[colour]
    if colour in ("white", "yellow"):
        d.line([a, (x1, a[1])], fill=INK, width=15)
    d.line([a, (x1, a[1])], fill=c, width=11)
    ft = f(26)
    tw = d.textlength(tag, font=ft)
    d.rounded_rectangle((x1, a[1] - 24, x1 + tw + 24, a[1] + 24), 8, fill=c, outline=INK, width=3)
    d.text((x1 + 12, a[1] - 16), tag, font=ft, fill=INK if colour in ("white", "yellow") else (255, 255, 255))
    return x1 + tw + 24


def tagdot(d, x, y, colour, text, below=True):
    """A coloured label on a part's terminal, matching a wire's tag."""
    ft = f(24)
    tw = d.textlength(text, font=ft)
    ty = y + 10 if below else y - 44
    d.rounded_rectangle((x - tw / 2 - 10, ty, x + tw / 2 + 10, ty + 34), 7, fill=COL[colour], outline=INK, width=3)
    d.text((x - tw / 2, ty + 4), text, font=ft, fill=INK if colour in ("white", "yellow") else (255, 255, 255))


def note(d, x, y, lines, size=24, width=900):
    ft = f(size, False)
    yy = y
    for t in lines:
        words, line = t.split(), ""
        for wd in words:
            if d.textlength(line + " " + wd, font=ft) > width and line:
                d.text((x, yy), line, font=ft, fill=INK)
                yy += size + 10
                line = wd
            else:
                line = (line + " " + wd).strip()
        d.text((x, yy), line, font=ft, fill=INK)
        yy += size + 14


# ---------------------------------------------------------------- the five plugs

def power(d):
    pts = plug(d, 820, 300, 2, 200, ["12 V +", "GND -"])
    # rocker switch, tabs on its left
    d.rounded_rectangle((1230, 150, 1420, 290), 12, fill=(40, 40, 40))
    d.text((1255, 200), "ON/OFF", font=f(32), fill=(255, 255, 255))
    for y in (185, 255):
        d.line([(1180, y), (1230, y)], fill=(200, 160, 60), width=10)
    # DC jack seen from the back, tabs on its left
    d.ellipse((1250, 400, 1410, 560), fill=(60, 60, 60))
    d.ellipse((1305, 455, 1355, 505), fill=(200, 200, 200))
    for y in (440, 520):
        d.line([(1180, y), (1265, y)], fill=(200, 160, 60), width=10)
    d.text((1430, 200), "switch: 2 tabs,", font=f(24), fill=INK)
    d.text((1430, 232), "either way round", font=f(24, False), fill=INK)
    d.text((1430, 420), "DC jack, back", font=f(24), fill=INK)
    d.text((1430, 452), "top tab = centre pin +", font=f(22, False), fill=INK)
    d.text((1430, 482), "low tab = sleeve -", font=f(22, False), fill=INK)
    red, blk = COL["red"], COL["black"]
    d.line([pts[0], (1040, pts[0][1]), (1040, 185), (1180, 185)], fill=red, width=11)
    d.line([(1180, 255), (1110, 255), (1110, 440), (1180, 440)], fill=red, width=11)
    d.line([pts[1], (1040, pts[1][1]), (1040, 520), (1180, 520)], fill=blk, width=11)
    note(d, 760, 640, ["The jack has 2 tabs: the one that beeps with the plug's INSIDE is the centre pin (+).",
                       "Bench test now: the lead from the soldering guide (no switch) is fine."])


def motor(d):
    pts = plug(d, 820, 220, 4, 110, ["coil A", "coil A", "coil B", "coil B"])
    d.rounded_rectangle((1320, 190, 1590, 560), 18, fill=(70, 70, 75))
    d.ellipse((1405, 325, 1505, 425), fill=(170, 170, 175))
    d.text((1380, 580), "MOTOR", font=f(36), fill=INK)
    for i, c in enumerate(("black", "green", "red", "blue")):
        ty = 220 + i * 110
        d.line([pts[i], (1320, ty)], fill=COL[c], width=11)
        d.text((1010, ty - 42), f"motor {c}", font=f(26), fill=INK)
    note(d, 760, 660, ["Black + green = one coil (pins 1-2). Red + blue = the other coil (pins 3-4).",
                       "Join each motor wire to one wire of a 4-pin lead: solder + heat-shrink."])


def hall(d):
    pts = plug(d, 820, 230, 3, 120, ["3.3 V", "GND", "signal"])
    for i, (c, t) in enumerate((("red", "leg 1"), ("black", "leg 2"), ("white", "leg 3"))):
        hwire(d, pts[i], 1080, c, t)
    # TO-92 seen from its flat (printed) face, legs down
    d.text((1290, 112), "flat face with the", font=f(22), fill=INK)
    d.text((1290, 140), "writing toward you", font=f(22), fill=INK)
    d.rounded_rectangle((1300, 180, 1480, 360), 20, fill=(35, 35, 35))
    d.text((1340, 215), "DRV", font=f(34), fill=(220, 220, 220))
    d.text((1315, 265), "5033", font=f(34), fill=(220, 220, 220))
    for i, (x, c) in enumerate(zip((1335, 1390, 1445), ("red", "black", "white"))):
        d.rectangle((x - 6, 360, x + 6, 500), fill=(190, 190, 190), outline=INK, width=2)
        tagdot(d, x, 500 + (i % 2) * 44, c, str(i + 1))
    note(d, 760, 640, ["Straight across: pin 1 to leg 1, pin 2 to leg 2, pin 3 to leg 3.",
                       "Heat-shrink on EVERY leg, so the legs can't touch each other."])


def knob(d):
    pts = plug(d, 820, 230, 3, 120, ["3.3 V", "speed", "GND"])
    for i, (c, t) in enumerate((("red", "RIGHT leg"), ("yellow", "MIDDLE leg"), ("black", "LEFT leg"))):
        hwire(d, pts[i], 1010, c, t)
    d.text((1300, 112), "shaft toward you,", font=f(22), fill=INK)
    d.text((1300, 140), "legs down", font=f(22), fill=INK)
    d.ellipse((1290, 175, 1500, 385), fill=(150, 150, 155), outline=INK, width=3)
    d.ellipse((1360, 245, 1430, 315), fill=(210, 210, 215), outline=INK, width=3)
    for i, (x, c, t) in enumerate(((1330, "black", "LEFT"), (1395, "yellow", "MIDDLE"), (1460, "red", "RIGHT"))):
        d.rectangle((x - 8, 380, x + 8, 480), fill=(200, 160, 60), outline=INK, width=2)
        tagdot(d, x, 480 + (i % 2) * 44, c, t)
    note(d, 760, 640, ["Then turning the knob to the right = faster.",
                       "Works backwards? Swap the RIGHT and LEFT wires."])


def start(d):
    # APIELE 16 mm ring-LED button: it plugs into a red socket that comes with 5 wires
    pts = plug(d, 820, 200, 4, 115, ["START", "GND", "+12 V", "ring -"])
    for i, c in enumerate(("blue", "green", "red", "black")):
        hwire(d, pts[i], 1010, c, {"blue": "blue (NO)", "green": "green (C)", "red": "red (+)", "black": "black (-)"}[c])
    d.text((1330, 112), "the button's red socket", font=f(22), fill=INK)
    d.rounded_rectangle((1440, 150, 1580, 290), 18, fill=(235, 80, 60), outline=INK, width=4)
    for i, c in enumerate(("blue", "green", "red", "black", "yellow")):
        y = 170 + i * 24
        if c == "yellow":
            d.line([(1440, y), (1380, y), (1380, 380)], fill=INK, width=13)
        d.line([(1440, y), (1380, y), (1380, 380)] if c == "yellow" else [(1440, y), (1400 - i * 4, y)], fill=COL[c], width=9)
    d.ellipse((1368, 372, 1392, 396), fill=(120, 120, 120), outline=INK, width=3)
    d.text((1300, 460), "yellow (NC):", font=f(24), fill=INK)
    d.text((1300, 492), "not used, cut short,", font=f(22, False), fill=INK)
    d.text((1300, 520), "heat-shrink the end", font=f(22, False), fill=INK)
    note(d, 760, 660, ["Join each socket wire to one wire of a 4-pin lead: pin 1 = blue, pin 2 = green, pin 3 = red, pin 4 = black. Solder + heat-shrink.",
                       "Nothing gets soldered on the button itself: it just plugs into its red socket."])


PLUGS = [
    ("01_power", "J1", "PLUG J1: power in (2 pins)", power),
    ("02_motor", "J2", "PLUG J2: the motor (4 pins)", motor),
    ("03_hall", "J3", "PLUG J3: the hall sensor (3 pins)", hall),
    ("04_knob", "J6", "PLUG J6: the speed knob (3 pins)", knob),
    ("05_start", "J7", "PLUG J7: the START button and its light ring (4 pins)", start),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    base = Image.open(os.path.join(ROOT, "pcb", "img", "board_top.png")).convert("RGB")
    for name, ref, title, fn in PLUGS:
        img = Image.new("RGB", (W, H), (255, 255, 255))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 86), fill=(20, 20, 20))
        d.text((24, 20), title, font=f(40), fill=(255, 255, 255))
        bp = board_panel(base, ref)
        img.paste(bp, (20, 110))
        d.text((24, 110 + bp.height + 14), "Red circle = pin 1", font=f(28), fill=RED)
        d.text((24, 110 + bp.height + 54), "Pin 1 on the board = pin 1 on the lead.", font=f(24, False), fill=INK)
        d.text((24, 110 + bp.height + 88), "The plug only goes in one way.", font=f(24, False), fill=INK)
        fn(d)
        img.save(os.path.join(OUT, name + ".png"), optimize=True)
    # overview: the board with all five plugs lit
    img = ImageEnhance.Brightness(base).enhance(0.30)
    d = ImageDraw.Draw(img)
    labels = dict(J1="J1 POWER", J2="J2 MOTOR", J3="J3 HALL", J6="J6 KNOB", J7="J7 START")
    for ref, lab in labels.items():
        pads = PARTS[ref]["pads"]
        xs = [p[0] for p in pads]
        ys = [p[1] for p in pads]
        box = tuple(int(v) for v in (OX + (min(xs) - 2.5) * SX, OY + (min(ys) - 2.5) * SY,
                                     OX + (max(xs) + 2.5) * SX, OY + (max(ys) + 2.5) * SY))
        img.paste(base.crop(box), box[:2])
        d.rounded_rectangle(box, 10, outline=YEL, width=7)
        tw = d.textlength(lab, font=f(40))
        if ref == "J2":
            lx, ly = box[0] - tw - 24, (box[1] + box[3]) / 2 - 24
        else:
            lx, ly = max(10, min((box[0] + box[2]) / 2 - tw / 2, img.width - tw - 20)), box[1] - 64
        d.rounded_rectangle((lx - 10, ly - 4, lx + tw + 10, ly + 50), 8, fill=YEL)
        d.text((lx, ly), lab, font=f(40), fill=(0, 0, 0))
    bar = Image.new("RGB", (img.width, 90), (20, 20, 20))
    ImageDraw.Draw(bar).text((24, 22), "THE 5 PLUGS: what goes where", font=f(40), fill=(255, 255, 255))
    out = Image.new("RGB", (img.width, img.height + 90))
    out.paste(bar, (0, 0))
    out.paste(img, (0, 90))
    out = out.resize((out.width * 2 // 3, out.height * 2 // 3), Image.LANCZOS)
    out.save(os.path.join(OUT, "00_overview.png"), optimize=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
