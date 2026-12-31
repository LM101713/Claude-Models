"""Picture for D136: rev B board, driver one row up, 8 jumper wires. python3.13 tools/pcb/driver_ribbon_picture.py"""
import os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
art = Image.open(os.path.join(ROOT, "pcb/revB/img/board_top.png")).convert("RGB")
K, OX, OY = 19.55, 20.0, 50.0                       # px per mm of the artwork, board corner
X0, X1, Y1, UP = 50.0, 90.0, 27.0, 20.0
S = 2
W, H = int((X1 - X0) * K * S), int((Y1 + UP) * K * S)
LEFT = 760
im = Image.new("RGB", (W + LEFT, H + 250), "white")
crop = art.crop((int(OX + X0 * K), int(OY), int(OX + X1 * K), int(OY + Y1 * K)))
im.paste(crop.resize((W, int(Y1 * K * S)), Image.LANCZOS), (LEFT, int(UP * K * S) + 250))
d = ImageDraw.Draw(im)
F = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s)
P = lambda x, y: (LEFT + (x - X0) * K * S, (y + UP) * K * S + 250)
TX, TY = 62.0, 6.0
TOP = ["EN", "MS1", "MS2", "RX", "TX", "CLK", "STEP", "DIR"]
OTH = ["VM", "GND", "A2", "A1", "B1", "B2", "VIO", "GND"]
COL = [("red", "#e02020"), ("orange", "#ff8c1a"), ("yellow", "#f2d21b"), ("green", "#22a045"), ("blue", "#2257d6"), ("purple", "#7a35b5"), ("gray", "#8d8d8d"), ("white", "#ffffff")]
# driver
a, b = P(TX - 1.5, TY - 12.7 - 1.4), P(TX + 7 * 2.54 + 1.5, TY + 1.4)
d.rounded_rectangle([*a, *b], 14, fill="#26262b", outline="black", width=5)
c0, c1 = P(TX + 3.6, TY - 9.6), P(TX + 14.6, TY - 3.2)
d.rounded_rectangle([*c0, *c1], 18, fill="#d9b48a")
d.text(((c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2), "DRIVER\nletters up", font=F(40), fill="black", anchor="mm", align="center")
t = P(TX + 1.1, TY - 8.2)
d.ellipse([t[0] - 42, t[1] - 42, t[0] + 42, t[1] + 42], fill="#cfcfcf", outline="white", width=5)
for i in range(8):
    x = TX + 2.54 * i
    for y, n, s in ((TY, TOP[i], -1), (TY - 12.7, OTH[i], 1)):
        p = P(x, y)
        d.ellipse([p[0] - 22, p[1] - 22, p[0] + 22, p[1] + 22], fill="#e9e9e9", outline="white", width=3)
        d.text((p[0], p[1] + s * 46), n, font=F(27), fill="white", anchor="mm")
# ribbon: out of the top row, over the driver's left, into the lower socket (drawn as 8 loops)
for i, (n, c) in enumerate(COL):
    p, q = P(TX + 2.54 * i, TY - 12.7), P(TX + 2.54 * i, TY + 12.7)
    off = 14 + 26 * i
    xl = P(TX - 3.2, 0)[0] - 40 - 34 * i
    yt = p[1] - 70 - 30 * i
    yb = q[1] + 60 + 30 * i
    path = [(p[0], p[1]), (p[0], yt), (xl, yt), (xl, yb), (q[0], yb), (q[0], q[1])]
    d.line(path, fill="black", width=24, joint="curve")
    d.line(path, fill=c, width=17, joint="curve")
    for z in (p, q):
        d.ellipse([z[0] - 20, z[1] - 20, z[0] + 20, z[1] + 20], fill=c, outline="black", width=4)
d.text((30, 30), "MOTOR DRIVER WITH 8 WIRES  (this board only)", font=F(62), fill="black")
d.text((30, 115), "Only the EN row goes in the socket. The other row hangs over the top edge of the board.", font=F(38, False), fill="black")
y = 520
d.text((30, y - 80), "left to right:", font=F(40, False), fill="black")
for i, (n, c) in enumerate(COL):
    d.rounded_rectangle([30, y, 110, y + 60], 10, fill=c, outline="black", width=4)
    d.text((135, y + 30), f"{n}  =  {OTH[i]}", font=F(42), fill="black", anchor="lm")
    y += 88
im = im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS)
im.save(os.path.join(ROOT, "docs/img/wiring/08_driver_ribbon.png"))
print(im.size)
