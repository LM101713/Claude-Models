"""Compose the 'how it works' sheet from three plan renders. usage: annotate.py free.png hard.png press.png out.png"""
import sys

from PIL import Image, ImageDraw, ImageFont

free, hard, press, out = sys.argv[1:5]
W, H = 1680, 740
PX = W / 84.0                                   # render scale: 84 mm across
F = lambda s, w="Regular": ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf", s)
BG, INK, INK2 = "#F2F2F0", "#191919", "#5C5F64"
PAD, HEAD = 150, 96


def panel(src, title, sub, labels):
    im = Image.open(src).convert("RGBA").resize((W, H), Image.LANCZOS)
    p = Image.new("RGB", (W + 2 * PAD, H + HEAD + 150), BG)
    p.paste(im, (PAD, HEAD + 60), im)
    d = ImageDraw.Draw(p)
    d.text((PAD, 24), title, font=F(44, "SemiBold"), fill=INK)
    d.text((PAD, 80), sub, font=F(30), fill=INK2)
    X = lambda x: PAD + W / 2 + x * PX
    Y = lambda y: HEAD + 60 + H / 2 - (y + 4.0 - B0) * PX
    for text, (x, y), (tx, ty), anchor in labels:
        a, b = (X(x), Y(y)), (X(tx), Y(ty))
        d.line([a, b], fill=INK, width=3)
        d.ellipse([a[0] - 7, a[1] - 7, a[0] + 7, a[1] + 7], fill=INK, outline="white", width=2)
        f = F(29, "Medium")
        l, t, r, bt = d.textbbox(b, text, font=f, anchor=anchor)
        d.rounded_rectangle([l - 13, t - 9, r + 13, bt + 10], 9, fill="white", outline="#C9C9C6", width=2)
        d.text(b, text, font=f, fill=INK, anchor=anchor)
    return p


B0 = 0.0
A = panel(free, "FREE: the wheel spins", "Slider at the far end. The spring (amber) hangs clear of the wheel. This is also how it prints.", [
    ("Slider", (-29.3, 8.0), (-29.3, 15.2), "mm"),
    ("Wheel: thumb rim + ratchet", (0, 9.0), (0, 15.2), "mm"),
    ("Key", (21, 7.0), (21, 15.2), "mm"),
    ("Tick spring", (-14, -14.2), (-14, -23.0), "mm"),
    ("Pawl", (11.5, -4.0), (11.5, -23.0), "mm"),
    ("Key return spring", (28.6, -15.0), (28.6, -23.0), "mm")])
C = panel(hard, "HARD: the wheel ticks", "Slider moved in. Its foot lifts the spring into the rim, and shortens it, so it is stiffer.", [
    ("Slider foot lifts the spring", (-15, -16.0), (-19, -23.0), "mm"),
    ("Spring nose sits in a notch", (0, -12.2), (13, -23.0), "mm")])
D = panel(press, "CLICK: one press, one tick", "The key swings down and its pawl pushes one ratchet tooth. The spring snaps the wheel the rest of the way.", [
    ("Pawl drives the tooth", (11.2, 0.9), (4, 15.2), "mm"),
    ("Key pivots here", (31, 3.5), (28, 15.2), "mm")])
s = Image.new("RGB", (A.width, A.height * 3), BG)
for i, p in enumerate((A, C, D)):
    s.paste(p, (0, i * A.height))
s = s.resize((s.width * 3 // 4, s.height * 3 // 4), Image.LANCZOS)
s.save(out)
