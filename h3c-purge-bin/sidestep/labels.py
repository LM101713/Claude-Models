"""Stand-in textures for the two stickers on the rear panel. Only text legible in the reference photos is reproduced."""
from PIL import Image, ImageDraw, ImageFont
from .panel import V
from .params import mark_polys

S = 24
F = "/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf"


def font(mm, bold=False):
    return ImageFont.truetype(F % ("Bold" if bold else "Regular"), int(mm * S))


def rating(path):
    w, h = V["lab_r"] - V["lab_l"], V["lab_t"] - V["lab_b"]
    im = Image.new("RGB", (int(w * S), int(h * S)), (24, 24, 25))
    d = ImageDraw.Draw(im)
    ink, dim = (205, 205, 203), (112, 112, 111)
    for p in mark_polys(9.5, 5.2, -6.2):
        d.polygon([(x * S, -y * S) for x, y in p], fill=ink)
    d.text((11 * S, 1.3 * S), "3D Printer", font=font(3.4, True), fill=ink)
    d.text((56 * S, 1.0 * S), "H3C", font=font(5.2, True), fill=ink)
    for i, l in enumerate((38, 44, 40, 30)):
        d.rectangle([11 * S, (6.4 + i * 1.7) * S, (11 + l) * S, (7.0 + i * 1.7) * S], fill=dim)
    d.rounded_rectangle([1.5 * S, 15 * S, 25 * S, 26 * S], S, outline=ink, width=6)
    for i in range(4):
        d.rectangle([3 * S, (17 + i * 2) * S, (22 - i * 2) * S, (17.6 + i * 2) * S], fill=dim)
    d.rounded_rectangle([47 * S, 24 * S, 71 * S, 44 * S], S // 2, outline=ink, width=6)
    for i in range(5):
        d.rectangle([49 * S, (27 + i * 3) * S, (66 - (i % 2) * 6) * S, (27.8 + i * 3) * S], fill=dim)
    for i in range(3):
        d.rectangle([1.5 * S, (31 + i * 4) * S, (42 - i * 7) * S, (32 + i * 4) * S], fill=dim)
    im.save(path)


def warning(path):
    w, h = V["warn_r"] - V["warn_l"], V["warn_t"] - V["warn_b"]
    im = Image.new("RGBA", (int(w * S), int(h * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], im.height // 2, fill=(17, 17, 18, 255))
    y = (242, 190, 40, 255)
    for cx in (5.2, w - 5.2):
        d.polygon([(cx * S, 1.7 * S), ((cx - 2.9) * S, 6.4 * S), ((cx + 2.9) * S, 6.4 * S)], fill=y)
        d.rectangle([(cx - .25) * S, 3.2 * S, (cx + .25) * S, 5 * S], fill=(17, 17, 18, 255))
        d.rectangle([(cx - .25) * S, 5.4 * S, (cx + .25) * S, 5.9 * S], fill=(17, 17, 18, 255))
    t, f = "Do not block the air vent!", font(2.05, True)
    d.text(((im.width - d.textlength(t, font=f)) / 2, 2.9 * S), t, font=f, fill=y)
    im.save(path)
