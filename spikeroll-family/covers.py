"""Crop a photo to a 4:3 MakerWorld cover and add the title. The parts themselves are only scaled, never redrawn.

    python covers.py PHOTO OUT TITLE LEFT TOP WIDTH COLOUR1 COLOUR2"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

src, out, title, x, y, w, c1, c2 = sys.argv[1:]; x, y, w = int(x), int(y), int(w); W, H = 1600, 1200
im = Image.open(src).convert("RGB").crop((x, y, x + w, y + w * 3 // 4)).resize((W, H), Image.LANCZOS)
a = np.asarray(im, float); t = np.clip((np.arange(H) - 260) / 200, 0, 1)[:, None, None]      # darken only behind the title
part = Image.fromarray(((a[..., 2] - a[..., 0] > 45) * 255).astype("uint8")).filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(2))
part = np.asarray(part, float)[..., None] / 255; d = .22 + .78 * t * t * (3 - 2 * t)      # the blue parts keep their brightness
im = Image.fromarray((a * (d + (1 - d) * part)).astype("uint8"))
s = 100; F = lambda s: ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", s)
while F(s).getlength(title) < 1300 and s < 280: s += 2
m = Image.new("L", (W, H)); ImageDraw.Draw(m).text((W / 2, 165), title, font=F(s), fill=255, anchor="mm")
h = lambda c: np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float); k = np.linspace(0, 1, W)[None, :, None]
g = Image.fromarray(np.broadcast_to(h(c1) * (1 - k) + h(c2) * k, (H, W, 3)).astype("uint8"))
im.paste(g, (0, 0), m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .45))); im.paste(g, (0, 0), m); im.save(out, quality=94)
