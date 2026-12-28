"""Pictures for docs/D1_FIX.md: is D1 backwards, and how to swap it without clearing a hole
(cut the old diode off, solder the new one onto its leg stubs).

    python3.13 tools/pcb/d1_fix_pictures.py      -> docs/img/d1fix/*.png

The top views use the real rev B artwork (pcb/revB/img/board_top.png); positions in its pixels.
"""
import base64
import io
import os

import cairosvg
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "img", "d1fix")
ART = os.path.join(ROOT, "pcb", "revB", "img", "board_top.png")

# board artwork pixels: D1's two pads (left = anode, right = K), the plug and the test holes
D1_L, D1_R = (1091, 1166), (1389, 1166)
J1_PLUS, HOLE_12V, HOLE_GND = (1467, 1283), (1702, 1038), (1702, 1188)
PX = 19.576                                     # artwork pixels per mm
F = 'font-family="DejaVu Sans" font-weight="bold"'
RED, BLACK, GREEN, GREY = "#e02020", "#151515", "#1a9c3e", "#555"


def art(x0, y0, x1, y1):
    im = Image.open(ART).convert("RGB").crop((x0, y0, x1, y1))
    b = io.BytesIO()
    im.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


def save(name, w, h, body, scale=1.0):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           f'<rect width="{w}" height="{h}" fill="#f7f7f5"/>{body}</svg>')
    cairosvg.svg2png(bytestring=svg.encode(), write_to=os.path.join(OUT, name), scale=scale)
    print("  ", name)


def text(x, y, s, size=26, fill=BLACK, anchor="middle"):
    out = ""
    for i, line in enumerate(s.split("\n")):
        out += f'<text x="{x}" y="{y + i * size * 1.25:.0f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {F}>{line}</text>'
    return out


def diode_top(cx, cy, s, band_right=True):
    """The real part from above: legs, black body 9.5 x 5.3 mm, grey stripe. s = pixels per mm."""
    L, B, D = 15.24 * s, 9.5 * s, 5.3 * s
    out = f'<rect x="{cx - L / 2}" y="{cy - 0.65 * s}" width="{L}" height="{1.3 * s}" rx="{0.6 * s}" fill="#c9ccd1" stroke="#777" stroke-width="1.5"/>'
    out += f'<rect x="{cx - B / 2}" y="{cy - D / 2}" width="{B}" height="{D}" rx="{0.7 * s}" fill="#1b1b1d" stroke="#000" stroke-width="2"/>'
    bw = 1.3 * s
    bx = cx + B / 2 - 1.0 * s - bw if band_right else cx - B / 2 + 1.0 * s
    return out + f'<rect x="{bx}" y="{cy - D / 2 + 1}" width="{bw}" height="{D - 2}" fill="#d8dade"/>'


def good_or_backwards():
    x0, y0, x1, y1 = 1010, 1070, 1590, 1412
    k = 1.0
    w, h = (x1 - x0) * k, (y1 - y0) * k
    img = art(x0, y0, x1, y1)
    body = ""
    for i, ok in enumerate((True, False)):
        ox = 30 + i * (w + 40)
        oy = 96
        body += f'<image x="{ox}" y="{oy}" width="{w}" height="{h}" xlink:href="data:image/png;base64,{img}"/>'
        cx = ox + ((D1_L[0] + D1_R[0]) / 2 - x0) * k
        cy = oy + (D1_L[1] - y0) * k
        body += diode_top(cx, cy, PX * k, ok)
        col = GREEN if ok else RED
        body += f'<rect x="{ox}" y="{oy}" width="{w}" height="{h}" fill="none" stroke="{col}" stroke-width="9"/>'
        body += text(ox + w / 2, 66, "RIGHT" if ok else "BACKWARDS", 44, col)
        sx = cx + (9.5 / 2 - 1.65) * PX * k * (1 if ok else -1)
        body += f'<line x1="{sx}" y1="{cy - 2.6 * PX * k}" x2="{sx}" y2="{cy - 4.1 * PX * k}" stroke="{col}" stroke-width="7"/>'
        body += text(ox + w / 2, oy + h + 42, "stripe on the K side" if ok else "stripe on the wrong side", 30, col)
    save("01_right_or_backwards.png", int(2 * w + 100), int(h + 170), body)


def meter():
    x0, y0, x1, y1 = 1040, 960, 1790, 1420
    img = art(x0, y0, x1, y1)
    ox, oy = 30, 90
    w, h = x1 - x0, y1 - y0
    body = f'<image x="{ox}" y="{oy}" width="{w}" height="{h}" xlink:href="data:image/png;base64,{img}"/>'
    body += diode_top(ox + (D1_L[0] + D1_R[0]) / 2 - x0, oy + D1_L[1] - y0, PX, True)

    def probe(p, col, dx, dy, name, tx, ty):
        a, b = ox + p[0] - x0, oy + p[1] - y0
        s = f'<circle cx="{a}" cy="{b}" r="27" fill="none" stroke="{col}" stroke-width="8"/>'
        s += f'<line x1="{a + dx * 0.2}" y1="{b + dy * 0.2}" x2="{a + dx}" y2="{b + dy}" stroke="{col}" stroke-width="16" stroke-linecap="round"/>'
        return s + text(tx, ty, name, 27, col, "start")
    body += probe(J1_PLUS, RED, 30, 185, "RED on the + pin of 12V IN\n(the left pin)", 520, oy + h + 45)
    body += probe(HOLE_12V, BLACK, 120, -80, "", 0, 0)
    body += text(ox + w + 25, oy + 25, "BLACK in the\n12V test hole", 27, BLACK, "start")
    body += text(30, 58, "Meter on the diode setting. Nothing plugged in.", 32, BLACK, "start")
    body += text(ox + w + 25, oy + 150, "about 0.2 to 0.4", 30, GREEN, "start") + text(ox + w + 25, oy + 188, "D1 is right", 27, GREEN, "start")
    body += text(ox + w + 25, oy + 260, "OL", 40, RED, "start") + text(ox + w + 25, oy + 300, "D1 is backwards\n(or not joined)", 27, RED, "start")
    save("02_meter_test.png", w + 390, h + 210, body)


def side(name, title, parts, notes, h=580):
    """Side view of the board edge with D1's two holes. 1 mm = 34 px."""
    s = 34.0
    w = 1330
    yb = 420
    cx = 470
    xl, xr = cx - 7.62 * s, cx + 7.62 * s
    b = text(30, 58, title, 34, BLACK, "start")
    b += f'<rect x="60" y="{yb}" width="820" height="{1.6 * s}" fill="#1f6d38" stroke="#0f4522" stroke-width="3"/>'
    for x in (xl, xr):
        b += f'<rect x="{x - 26}" y="{yb - 5}" width="52" height="{1.6 * s + 10}" fill="#d9a94e"/>'
        b += f'<path d="M{x - 30},{yb + 1.6 * s + 4} q30,46 60,0 z" fill="#c9ccd1" stroke="#888" stroke-width="2"/>'
    b += text(xr + 62, yb + 42, "K", 34, "white")
    b += parts(s, yb, xl, xr, cx)
    b += notes(s, yb, xl, xr, cx)
    save(name, w, h, b)


def leg(x, y0, y1, r=22, fill="#c9ccd1"):
    return f'<rect x="{x - r}" y="{min(y0, y1)}" width="{2 * r}" height="{abs(y1 - y0)}" rx="8" fill="{fill}" stroke="#777" stroke-width="2"/>'


def body_side(cx, cy, s, band_right=True):
    B, D = 9.5 * s, 5.3 * s
    bx = cx + B / 2 - 1.0 * s - 1.3 * s if band_right else cx - B / 2 + 1.0 * s
    return (f'<rect x="{cx - B / 2}" y="{cy - D / 2}" width="{B}" height="{D}" rx="24" fill="#1b1b1d" stroke="#000" stroke-width="2"/>'
            f'<rect x="{bx}" y="{cy - D / 2 + 2}" width="{1.3 * s}" height="{D - 4}" fill="#d8dade"/>')


def cut():
    def parts(s, yb, xl, xr, cx):
        cy = yb - 2.75 * s
        p = f'<path d="M{xl},{yb} V{cy} H{cx - 4.6 * s}" fill="none" stroke="#c9ccd1" stroke-width="42" stroke-linejoin="round"/>'
        p += f'<path d="M{xr},{yb} V{cy} H{cx + 4.6 * s}" fill="none" stroke="#c9ccd1" stroke-width="42" stroke-linejoin="round"/>'
        return p + body_side(cx, cy, s, False)

    def notes(s, yb, xl, xr, cx):
        cy = yb - 2.75 * s
        n = ""
        for x in (cx - 5.1 * s, cx + 5.1 * s):
            n += f'<line x1="{x}" y1="{cy - 120}" x2="{x}" y2="{cy + 62}" stroke="{RED}" stroke-width="7" stroke-dasharray="16 9"/>'
        n += text(cx, cy - 135, "CUT here and here", 32, RED)
        n += text(910, 230, "Cut close to the\nBLACK body, not\nclose to the board.", 27, BLACK, "start")
        n += text(910, 380, "Safety glasses on:\nthe bits fly.", 27, RED, "start")
        return n
    side("03_cut_the_old_one.png", "Old D1 from the side", parts, notes)


def stubs():
    def parts(s, yb, xl, xr, cx):
        return leg(xl, yb, yb - 3.6 * s, 21) + leg(xr, yb, yb - 3.6 * s, 21)

    def notes(s, yb, xl, xr, cx):
        n = text(cx, yb - 190, "Two wire stubs stay in the board.\nBend them straight up with pliers.", 30)
        n += text(910, 300, "Don't heat the board.\nDon't pull them out.\nNo hole to clear!", 27, GREEN, "start")
        return n
    side("04_two_stubs.png", "What is left", parts, notes)


def new_one():
    def parts(s, yb, xl, xr, cx):
        cy = yb - 3.4 * s
        p = leg(xl, yb, yb - 3.6 * s, 21) + leg(xr, yb, yb - 3.6 * s, 21)
        p += f'<path d="M{cx - 4.6 * s},{cy} H{xl - 0.9 * s}" stroke="#e4e6ea" stroke-width="40" stroke-linecap="round"/>'
        p += f'<path d="M{cx + 4.6 * s},{cy} H{xr + 0.9 * s}" stroke="#e4e6ea" stroke-width="40" stroke-linecap="round"/>'
        for x in (xl, xr):
            p += f'<ellipse cx="{x}" cy="{cy}" rx="40" ry="33" fill="#aeb4bd" stroke="#6d737b" stroke-width="3"/>'
        return p + body_side(cx, cy, s, True)

    def notes(s, yb, xl, xr, cx):
        cy = yb - 3.4 * s
        bx = cx + 4.75 * s - 1.65 * s
        n = f'<line x1="{bx}" y1="{cy - 100}" x2="{bx}" y2="{cy - 158}" stroke="{GREEN}" stroke-width="7"/>'
        n += text(bx, cy - 170, "STRIPE on the K side", 30, GREEN)
        n += text(910, 190, "Each new leg lies\nacross its stub.", 27, BLACK, "start")
        n += text(910, 290, "Iron touches BOTH\nwires, 3 to 4 seconds,\nthen add solder.", 27, BLACK, "start")
        n += text(910, 440, "Shiny blob = good.", 27, GREEN, "start")
        return n
    side("05_new_one_on_top.png", "New 1N5822 soldered onto the stubs", parts, notes)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    good_or_backwards()
    meter()
    cut()
    stubs()
    new_one()
