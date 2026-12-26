"""Turns the gallery renders into listing images. python -m sidestep.cards <png_dir> <out_dir>"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from .panel import KEEPOUT

W, H = 1920, 1440
F = "/usr/share/fonts/opentype/inter/Inter%s.otf"
INK, SOFT, PAPER = "#17181A", "#5B5F66", "#ECEDEE"
font = lambda size, w="-SemiBold": ImageFont.truetype(F % w, size)


def text(d, xy, s, size, fill="white", w="-SemiBold", anchor="la", gap=1.12):
    x, y = xy
    for ln in s.split("\n"):
        d.text((x, y), ln, font=font(size, w), fill=fill, anchor=anchor)
        y += size * gap
    return y


def fits(d, s, size, w, room):
    n = max(d.textlength(ln, font=font(size, w)) for ln in s.split("\n"))
    assert n <= room, (s, n, room)


def main(src, out):
    os.makedirs(out, exist_ok=True)
    op = lambda n: Image.open(f"{src}/{n}.png").convert("RGB")
    save = lambda im, n: (im.save(f"{out}/{n}.jpg", quality=92, subsampling=0), print(n, im.size))

    im = op("cover"); save(im, "01-cover")
    d = ImageDraw.Draw(im)
    fits(d, "Purge bin", 90, "Display-Bold", 400)
    y = text(d, (W - 60, 150), "H3C\nPurge bin", 90, w="Display-Bold", anchor="ra", gap=1.04)
    text(d, (W - 60, y + 34), "Two parts\nNo hardware\nVents stay clear", 46, w="-Medium", anchor="ra", gap=1.34)
    save(im, "01-cover-title")

    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    text(d, (30, 88), "Push in the hood. Slide in the bin. That's it.", 74, INK, "Display-Bold")
    pw, ph = 600, 900
    for i, (n, a, b) in enumerate((("step1", "1  Push in the hood", "Springs hold it in the outlet"), ("step2", "2  Slide in the bin", "It stands on the desk"), ("step3", "3  Print", "Pull the bin out to empty it"))):
        x = 30 + i * (pw + 30)
        im.paste(op(n).resize((pw, ph), Image.LANCZOS), (x, 236))
        fits(d, a, 54, "-SemiBold", pw)
        text(d, (x, 1180), a, 54, INK); text(d, (x, 1262), b, 38, SOFT, "-Medium")
    save(im, "02-three-steps")

    im = op("vents"); d = ImageDraw.Draw(im); k = W / 600                 # orthographic: 600 mm across, centred on (80, -125)
    px = lambda x, y: (W / 2 + (x - 80) * k, H / 2 - (y + 125) * k)
    G = "#8BE3A4"
    for n, lab, side in (("left ventilation grille", "Vent clear", "l"), ("right ventilation grille", "Vent clear", "r"), ("service panel", "Panel clear", "r"), ("power switch and inlet", "Power clear", "l")):
        l, r, b, t = KEEPOUT[n]
        (x0, y0), (x1, y1) = px(l, t), px(r, b)
        d.rounded_rectangle((x0 - 8, y0 - 8, x1 + 8, y1 + 8), 12, outline=G, width=6)
        lw, edge = d.textlength(lab, font=font(40)), 70
        ym = (y0 + y1) / 2
        if side == "l":
            tx = 24; d.line((tx + lw + 40, ym, x0 - 8, ym), fill=G, width=5)
        else:
            tx = W - 24 - lw - 32; d.line((x1 + 8, ym, tx, ym), fill=G, width=5)
        d.rounded_rectangle((tx, ym - 36, tx + lw + 32, ym + 36), 14, fill=INK)
        d.text((tx + 16, ym), lab, font=font(40), fill="white", anchor="lm")
    save(im, "03-vents-clear")

    im = op("open"); d = ImageDraw.Draw(im)
    y = text(d, (W - 60, 150), "Pull out.\nTip.\nSlide back.", 84, w="Display-Bold", anchor="ra", gap=1.1)
    text(d, (W - 60, y + 30), "The hood stays\non the printer", 46, w="-Medium", anchor="ra", gap=1.34)
    save(im, "04-empty-it")

    for n, o, a, b in (("inside", "05-inside", "The slide reaches into the bin", None),
                       ("parts", "06-two-parts", "Two parts, one plate, no supports", "About 244 g"),
                       ("fit", "07-fit-test", "Print this first: 26 g fit test", "Push it into the outlet. If it holds, print the rest"),
                       ("cover_graphite", "08-graphite", None, None)):
        im = op(n)
        if a:
            im2 = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im2)
            top = 220 if b else 160
            c = im.crop((0, top, W, H)) if n in ("parts", "fit") else im.crop((0, 0, W, H - top))
            im2.paste(c, (0, top))
            fits(d, a, 74, "Display-Bold", W - 100)
            text(d, (50, 40), a, 74, INK, "Display-Bold")
            if b:
                text(d, (50, 138), b, 44, SOFT, "-Medium")
            im = im2
        save(im, o)


if __name__ == "__main__":
    main(*sys.argv[1:3])
