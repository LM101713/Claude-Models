"""Composite the film: background, the rendered 3D frames, and all the typography.

    python3 overlay.py                       # composite every frame and encode film/rocket_explainer.mp4
    python3 overlay.py --preview 12,64,130   # composite single frames to frames/preview/*.jpg

Everything 2D is drawn here at 2x and downsampled, so lines and type stay crisp:
labels and leader lines (anchored to points the renderer projected for each frame),
captions, chapter cards, dimension lines, the scale bar, the equation and mass panels,
the flow legend, the flight timeline and the closing summary.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rk import timeline as TL  # noqa: E402

W, H = 1920, 1080
S = 2                                   # supersampling for the overlay layer
RAW = os.path.join(HERE, 'frames', 'raw')
ANC = os.path.join(HERE, 'frames', 'anchors')

# --------------------------------------------------------------------- style
BG_IN = (33, 35, 38)
BG_OUT = (17, 18, 20)
INK = (236, 233, 226)
INK2 = (160, 162, 166)
INK3 = (110, 113, 118)
AMBER = (224, 164, 58)
LOX = (156, 199, 238)
RP1 = (240, 181, 82)
HOT = (229, 96, 63)
LINE = (226, 223, 216)
SHADOW = (12, 13, 15)

FONT_DIR = '/usr/share/fonts/opentype/inter'
MONO_DIR = '/usr/share/fonts/truetype/jetbrains-mono'
_fonts = {}


def font(kind, size):
    k = (kind, size)
    if k not in _fonts:
        path = {
            'reg': f'{FONT_DIR}/Inter-Regular.otf', 'med': f'{FONT_DIR}/Inter-Medium.otf',
            'semi': f'{FONT_DIR}/Inter-SemiBold.otf', 'light': f'{FONT_DIR}/Inter-Light.otf',
            'disp': f'{FONT_DIR}/InterDisplay-Light.otf', 'disp_reg': f'{FONT_DIR}/InterDisplay-Regular.otf',
            'mono': f'{MONO_DIR}/JetBrainsMono-Regular.ttf', 'mono_med': f'{MONO_DIR}/JetBrainsMono-Medium.ttf',
            'mono_light': f'{MONO_DIR}/JetBrainsMono-Light.ttf',
        }[kind]
        _fonts[k] = ImageFont.truetype(path, size * S)
    return _fonts[k]


# --------------------------------------------------------------------- easing

def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def window(t, t0, t1, fin=0.45, fout=0.35):
    """0..1 visibility of an element shown from t0 to t1."""
    if t < t0 or t > t1:
        return 0.0
    return min(smooth((t - t0) / fin), smooth((t1 - t) / fout))


def rgba(c, a):
    return (c[0], c[1], c[2], int(255 * clamp01(a)))


# --------------------------------------------------------------------- text helpers

def text_w(s, f, tracking=0.0):
    if not tracking:
        return f.getlength(s)
    return sum(f.getlength(ch) for ch in s) + tracking * f.size * (len(s) - 1)


def draw_text(d, x, y, s, f, fill, tracking=0.0, anchor='ls'):
    """x, y in 1x pixels; y is the baseline. tracking in em."""
    X, Y = x * S, y * S
    if anchor[0] in 'mr':
        wd = text_w(s, f, tracking)
        X -= wd / 2 if anchor[0] == 'm' else wd
    if not tracking:
        d.text((X, Y), s, font=f, fill=fill, anchor='ls')
        return
    for ch in s:
        d.text((X, Y), ch, font=f, fill=fill, anchor='ls')
        X += f.getlength(ch) + tracking * f.size


def wrap(s, f, maxw):
    out = []
    for para in s.split('\n'):
        words, line = para.split(' '), ''
        for w in words:
            trial = (line + ' ' + w).strip()
            if text_w(trial, f) / S <= maxw or not line:
                line = trial
            else:
                out.append(line)
                line = w
        out.append(line)
    return out


def poly(d, pts, fill, width=1.5):
    P = [(x * S, y * S) for x, y in pts]
    d.line(P, fill=fill, width=max(1, int(round(width * S))), joint='curve')


def partial(pts, frac):
    """The first `frac` of a polyline's length."""
    if frac >= 1:
        return pts
    segs = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(segs) * frac
    out = [pts[0]]
    for (a, b), L in zip(zip(pts, pts[1:]), segs):
        if total <= L:
            u = total / L if L else 0
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
            return out
        out.append(b)
        total -= L
    return out


def dot(d, x, y, a, r=4.2):
    R = (r + 1.8) * S
    d.ellipse([x * S - R, y * S - R, x * S + R, y * S + R], fill=rgba(SHADOW, 0.85 * a))
    R = r * S
    d.ellipse([x * S - R, y * S - R, x * S + R, y * S + R], fill=rgba(INK, a))


def ring(d, x, y, a, r):
    R = r * S
    d.ellipse([x * S - R, y * S - R, x * S + R, y * S + R], outline=rgba(INK, a), width=int(1.2 * S))


def rect(d, x0, y0, x1, y1, fill):
    d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill)


def arrow(d, x, y, dx, dy, a, size=7):
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    px, py = -uy, ux
    tip = (x * S, y * S)
    b1 = ((x - ux * size + px * size * 0.38) * S, (y - uy * size + py * size * 0.38) * S)
    b2 = ((x - ux * size - px * size * 0.38) * S, (y - uy * size - py * size * 0.38) * S)
    d.polygon([tip, b1, b2], fill=rgba(LINE, a))


# --------------------------------------------------------------------- background

def make_background():
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.46
    r = np.sqrt(((xx - cx) / (W * 0.62)) ** 2 + ((yy - cy) / (H * 0.78)) ** 2)
    k = np.clip(r, 0, 1) ** 1.6
    img = np.zeros((H, W, 3), np.float32)
    for i in range(3):
        img[..., i] = BG_IN[i] * (1 - k) + BG_OUT[i] * k
    # drafting grid: fine every 40 px, major every 200 px, centred
    g = np.zeros((H, W), np.float32)
    ox, oy = (W // 2) % 40, (H // 2) % 40
    g[:, ox::40] += 0.022
    g[oy::40, :] += 0.022
    mx, my = (W // 2) % 200, (H // 2) % 200
    g[:, mx::200] += 0.03
    g[my::200, :] += 0.03
    fade = 1 - np.clip(r, 0, 1) ** 0.8 * 0.85
    img += (g * fade)[..., None] * 255 * 0.55
    # very light dither against banding
    rng = np.random.default_rng(7)
    img += rng.uniform(-0.6, 0.6, img.shape)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


def make_band(height=360, strength=0.62):
    import numpy as np
    a = np.linspace(0, 1, height, dtype=np.float32) ** 1.7 * strength
    arr = np.zeros((height, W, 4), np.uint8)
    arr[..., 0:3] = BG_OUT
    arr[..., 3] = (a[:, None] * 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


def make_side_band(width=900, strength=0.55, left=True):
    import numpy as np
    a = np.linspace(1, 0, width, dtype=np.float32) ** 1.4 * strength
    if not left:
        a = a[::-1]
    arr = np.zeros((H, width, 4), np.uint8)
    arr[..., 0:3] = BG_OUT
    arr[..., 3] = (a[None, :] * 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


# --------------------------------------------------------------------- frame state

def chapter_at(t):
    for c in TL.CHAPTERS:
        if c[0] <= t < c[1]:
            return c
    return None


def fade_amount(t):
    a = 0.0
    if t < 1.1:
        a = 1 - smooth(t / 1.1)
    for tc, hw in TL.FADES:
        if abs(t - tc) < hw:
            a = max(a, 1 - smooth(abs(t - tc) / hw))
    return a


def caption_at(t):
    """(text, visibility, tag) for the caption on screen, if any."""
    for t0, t1, txt in TL.CAPTIONS + TL.FLIGHT_CAPTIONS:
        v = window(t, t0, t1, 0.5, 0.4)
        if v > 0:
            return txt, v, None
    steps = TL.BUILD_STEPS
    for i, (t0, title, body) in enumerate(steps):
        t1 = steps[i + 1][0] - 0.25 if i + 1 < len(steps) else 230.6
        v = window(t, t0, t1, 0.5, 0.3)
        if v > 0:
            return body, v, (f'STEP {i + 1:02d} / {len(steps):02d}', title)
    return None


# --------------------------------------------------------------------- elements

def draw_header(d, t):
    c = chapter_at(t)
    if not c:
        return
    t0, t1, num, title = c
    a = window(t, t0 + 2.6, t1, 0.6, 0.4)
    if a <= 0:
        return
    draw_text(d, 72, 66, num, font('mono_med', 15), rgba(AMBER, a))
    draw_text(d, 104, 66, title.upper(), font('semi', 13), rgba(INK, 0.86 * a), tracking=0.16)
    rect(d, 72, 78, 96, 79.2, rgba(AMBER, 0.8 * a))
    draw_text(d, W - 72, 66, f'{num} / {len(TL.CHAPTERS):02d}', font('mono', 13), rgba(INK3, a), anchor='rs')


def flight_active(t):
    return 238.4 <= t <= 270.0


def draw_furniture(d, t, a_scene):
    """Small, constant: the vehicle designation, bottom right (not under the flight timeline)."""
    a = a_scene * window(t, 1.0, 270.0, 1.0, 0.5) * (1 - window(t, 238.0, 270.5, 0.4, 0.4))
    if a <= 0:
        return
    draw_text(d, W - 72, H - 40, 'TWO-STAGE KEROLOX LAUNCH VEHICLE  ·  REFERENCE DESIGN', font('mono', 11),
              rgba(INK3, 0.85 * a), anchor='rs', tracking=0.04)


def draw_chapter_card(d, t):
    for t0, t1, num, title in TL.CHAPTERS:
        a = window(t, t0 + 0.25, t0 + 2.9, 0.55, 0.6)
        if a <= 0:
            continue
        rise = (1 - ease_out((t - t0 - 0.25) / 0.8)) * 10
        draw_text(d, 72, 196 + rise, num, font('mono_light', 92), rgba(AMBER, a))
        draw_text(d, 74, 262 + rise, title, font('disp', 52), rgba(INK, a))
        rect(d, 74, 290 + rise, 74 + 44 * smooth((t - t0 - 0.4) / 0.8), 291.5 + rise, rgba(AMBER, a))


def draw_caption(d, t, base, band):
    cap = caption_at(t)
    if not cap:
        return
    txt, v, step = cap
    bb = band.copy()
    bb.putalpha(bb.getchannel('A').point(lambda p: int(p * v)))
    base.alpha_composite(bb, (0, H - band.height))
    f = font('reg', 27)
    lines = wrap(txt, f, 1080)
    bottom = 168 if flight_active(t) else 98
    y0 = H - bottom - 38 * (len(lines) - 1)
    rise = (1 - ease_out(v)) * 8
    if step:
        draw_text(d, 72, y0 - 92 + rise, step[0], font('mono_med', 14), rgba(AMBER, v), tracking=0.06)
        draw_text(d, 72, y0 - 50 + rise, step[1], font('semi', 28), rgba(INK, v))
    for i, ln in enumerate(lines):
        draw_text(d, 72, y0 + i * 38 + rise, ln, f, rgba(INK, 0.94 * v))


def label_block(lb):
    ft = font('semi', 16)
    fs = font('reg', 16)
    title = lb['title'].upper()
    subs = lb['sub'].split('\n') if lb['sub'] else []
    w = max([text_w(title, ft, 0.08) / S + (22 if lb.get('idx') else 0)] + [text_w(s, fs) / S for s in subs])
    h = 20 + 22 * len(subs)
    return ft, fs, title, subs, w, h


def draw_label(d, t, lb, pts):
    a_all = window(t, lb['t0'], lb['t1'], 0.5, 0.35)
    if a_all <= 0:
        return
    p = pts.get(lb['anchor'])
    if not p or p[2] <= 0:
        return
    ax, ay = p[0], p[1]
    if not (-50 < ax < W + 50 and -50 < ay < H + 50):
        return
    ft, fs, title, subs, bw, bh = label_block(lb)
    p_line = ease_out((t - lb['t0']) / 0.55)
    a_text = smooth((t - lb['t0'] - 0.25) / 0.45) * smooth((lb['t1'] - t) / 0.35)
    mode = lb['mode']
    if mode in ('up', 'down'):
        cx = ax + lb['dx']
        ty = lb['y']
        if mode == 'up':
            attach = (cx, ty + bh + 10)
            tx0, ty0 = cx - bw / 2, ty
        else:
            attach = (cx, ty - 12)
            tx0, ty0 = cx - bw / 2, ty
        path = [(ax, ay), (ax, ay + (attach[1] - ay) * 0.55), attach] if lb['dx'] else [(ax, ay), attach]
        if lb['dx']:
            path = [(ax, ay), (cx, attach[1] + (ay - attach[1]) * 0.35), attach]
    else:
        side = lb['side']
        tx0, ty0 = lb['x'], lb['y']
        if side == 'R':
            attach = (tx0 - 14, ty0 + 7)
            elbow = (attach[0] - 34, attach[1])
        else:
            attach = (tx0 + bw + 14, ty0 + 7)
            elbow = (attach[0] + 34, attach[1])
        path = [(ax, ay), elbow, attach]
    seg = partial(path, p_line)
    poly(d, seg, rgba(LINE, 0.82 * a_all), 1.4)
    dot(d, ax, ay, a_all)
    if p_line < 1:
        ring(d, ax, ay, (1 - p_line) * 0.6 * a_all, 4 + 14 * p_line)
    if a_text <= 0:
        return
    rise = (1 - ease_out(a_text)) * 6
    x = tx0
    y = ty0 + 14 + rise
    if lb.get('idx'):
        draw_text(d, x, y, lb['idx'], font('mono_med', 15), rgba(AMBER, a_text))
        x += 22
    draw_text(d, x, y, title, ft, rgba(INK, a_text), tracking=0.08)
    for i, s in enumerate(subs):
        draw_text(d, tx0, y + 24 + i * 22, s, fs, rgba(INK2, a_text))


def px_per_m(anc):
    if anc and anc.get('ortho'):
        return W / anc['ortho_scale']
    return None


def draw_dims(d, t, pts, anc, v):
    ppm = px_per_m(anc)
    if not ppm or 'bottom' not in pts or 'top' not in pts:
        return
    (bx, by, _), (tx, ty, _) = pts['bottom'], pts['top']
    a = v
    # overall length, below the vehicle
    y = by + 2.6 * ppm + 26
    grow = ease_out((t - 15.0) / 1.2)
    mid = (bx + tx) / 2
    half = (tx - bx) / 2 * grow
    poly(d, [(bx, by + 2.4 * ppm), (bx, y + 10)], rgba(LINE, 0.45 * a), 1.0)
    poly(d, [(tx, ty + 0.4 * ppm), (tx, y + 10)], rgba(LINE, 0.45 * a), 1.0)
    lab = '55.6 m'
    fl = font('mono', 15)
    gap = text_w(lab, fl) / S / 2 + 14
    if half > gap:
        poly(d, [(mid - half, y), (mid - gap, y)], rgba(LINE, 0.8 * a), 1.2)
        poly(d, [(mid + gap, y), (mid + half, y)], rgba(LINE, 0.8 * a), 1.2)
        arrow(d, mid - half, y, -1, 0, 0.8 * a)
        arrow(d, mid + half, y, 1, 0, 0.8 * a)
    draw_text(d, mid, y + 5, lab, fl, rgba(INK, a * smooth((t - 15.6) / 0.5)), anchor='ms')
    # diameter, at stage 1
    if 'ax_dia' in pts:
        dx, dy, _ = pts['ax_dia']
        r = 1.83 * ppm
        g2 = ease_out((t - 16.0) / 0.8)
        x = dx
        y0, y1 = dy - r, dy + r
        poly(d, [(x - 30, y0), (x + 30, y0)], rgba(LINE, 0.0), 1.0)
        poly(d, [(x, y0 - 34), (x, y0 - 34 * (1 - g2))], rgba(LINE, 0.8 * a), 1.2)
        poly(d, [(x, y1 + 34), (x, y1 + 34 * (1 - g2))], rgba(LINE, 0.8 * a), 1.2)
        if g2 > 0.95:
            arrow(d, x, y0, 0, 1, 0.8 * a)
            arrow(d, x, y1, 0, -1, 0.8 * a)
        draw_text(d, x + 10, y0 - 40, 'Ø 3.66 m', fl, rgba(INK, a * smooth((t - 16.6) / 0.5)))


def draw_scalebar(d, t, anc, v):
    ppm = px_per_m(anc)
    if not ppm:
        return
    L = 10 * ppm
    x1, y = W - 72, H - 84
    x0 = x1 - L
    a = v * 0.9
    poly(d, [(x0, y), (x1, y)], rgba(LINE, a), 1.2)
    for k in range(3):
        x = x0 + L * k / 2
        poly(d, [(x, y - 5), (x, y + 5)], rgba(LINE, a), 1.2)
    rect(d, x0, y - 3, x0 + L / 2, y, rgba(LINE, a * 0.8))
    f = font('mono', 12)
    draw_text(d, x0, y - 12, '0', f, rgba(INK2, a), anchor='ms')
    draw_text(d, x0 + L / 2, y - 12, '5', f, rgba(INK2, a), anchor='ms')
    draw_text(d, x1, y - 12, '10 m', f, rgba(INK2, a), anchor='ms')


def draw_specs(d, t, v):
    rows = [('Height', '55.6 m'), ('Diameter', '3.66 m'), ('Lift-off mass', '≈ 392 t'),
            ('Propellant', 'LOX + RP-1 kerosene'), ('Lift-off thrust', '5.9 MN  (7 × 845 kN)'),
            ('Payload to low orbit', '≈ 9 t')]
    x0, y0 = 1310, 150
    draw_text(d, x0, y0, 'SPECIFICATION', font('mono_med', 13), rgba(AMBER, v), tracking=0.12)
    rect(d, x0, y0 + 12, x0 + 540, y0 + 13.2, rgba(LINE, 0.35 * v))
    for i, (k, val) in enumerate(rows):
        vi = v * smooth((t - 21.6 - i * 0.12) / 0.4)
        y = y0 + 44 + i * 31
        draw_text(d, x0, y, k, font('reg', 17), rgba(INK2, vi))
        draw_text(d, x0 + 540, y, val, font('mono', 17), rgba(INK, vi), anchor='rs')
        rect(d, x0, y + 10, x0 + 540, y + 10.8, rgba(LINE, 0.12 * vi))


def draw_equation(d, t, v):
    x0, y0 = 120, 168
    draw_text(d, x0, y0, 'THE ROCKET EQUATION', font('mono_med', 13), rgba(AMBER, v), tracking=0.12)
    f = font('disp', 50)
    eq = [('Δv', INK), (' = ', INK2), ('I', INK), ('sp', INK), (' · g₀ · ln( ', INK2), ('m₀', INK),
          (' / ', INK2), ('m', INK), ('f', INK), (' )', INK2)]
    x, y = x0, y0 + 70
    small = font('disp', 30)
    for s, c in eq:
        if s in ('sp', 'f'):
            draw_text(d, x, y + 8, s, small, rgba(c, v))
            x += text_w(s, small) / S
        else:
            draw_text(d, x, y, s, f, rgba(c, v))
            x += text_w(s, f) / S
    defs = [('Δv', 'change in speed the rocket can make'),
            ('Isp', 'specific impulse, how hard the engine uses its propellant (282–345 s)'),
            ('m₀ / mf', 'mass when full ÷ mass when empty')]
    for i, (k, s) in enumerate(defs):
        vi = v * smooth((t - 37.0 - i * 0.25) / 0.5)
        yy = y + 50 + i * 28
        draw_text(d, x0, yy, k, font('mono', 15), rgba(AMBER, vi))
        draw_text(d, x0 + 92, yy, s, font('reg', 16), rgba(INK2, vi))


def draw_massbar(d, t, v):
    segs = [('Propellant', 355.0, (120, 152, 182)), ('Stage 1 structure', 22.0, (200, 197, 190)),
            ('Stage 2', 4.5, (160, 157, 150)), ('Fairing', 1.9, (120, 118, 114)), ('Payload', 9.0, AMBER)]
    total = sum(s[1] for s in segs)
    x0, x1, y = 120, 1800, 728
    grow = ease_out((t - 39.2) / 1.6)
    draw_text(d, x0, y - 22, 'LIFT-OFF MASS ≈ 392 t', font('mono_med', 13), rgba(AMBER, v), tracking=0.1)
    x = x0
    for i, (name, m, c) in enumerate(segs):
        w = (x1 - x0) * m / total
        xe = min(x + w, x0 + (x1 - x0) * grow)
        if xe > x:
            rect(d, x, y, xe - 2, y + 16, rgba(c, 0.92 * v))
        vi = v * smooth((t - 40.2 - i * 0.2) / 0.4)
        pct = 100 * m / total
        lab = f'{name}  {pct:.1f}%'
        if i == 0:
            draw_text(d, x, y + 44, lab, font('reg', 16), rgba(INK, vi))
        else:
            # small segments: labels fanned out to the right, with ticks
            lx = x1 - (len(segs) - 1 - i) * 210 - 200
            poly(d, [(x + w / 2, y + 18), (x + w / 2, y + 26), (lx + 60, y + 26), (lx + 60, y + 30)],
                 rgba(LINE, 0.4 * vi), 1.0)
            draw_text(d, lx, y + 48, lab, font('reg', 15), rgba(INK2 if i < 4 else AMBER, vi))
        x += w


def draw_flow_legend(d, t, v):
    x0, y0 = 1395, 118
    items = [('Liquid oxygen', LOX, 125.6), ('RP-1 kerosene', RP1, 127.0), ('Turbine gas', HOT, 137.0)]
    draw_text(d, x0, y0, 'FLOW', font('mono_med', 13), rgba(AMBER, v), tracking=0.12)
    for i, (name, c, ts) in enumerate(items):
        vi = v * smooth((t - ts) / 0.5)
        x = x0 + i * 168
        rect(d, x, y0 + 22, x + 22, y0 + 30, rgba(c, vi))
        draw_text(d, x + 30, y0 + 31, name, font('reg', 15), rgba(INK, vi))


def mission_time(t):
    ev = [(238.6, 0.0), (239.0, 0.0), (243.5, 72.0), (248.6, 161.0), (249.4, 164.0), (252.2, 172.0),
          (255.2, 215.0), (262.4, 527.0), (265.2, 580.0), (269.6, 580.0)]
    if t <= ev[0][0]:
        return 0.0
    for (a, ma), (b, mb) in zip(ev, ev[1:]):
        if t <= b:
            return ma + (mb - ma) * (t - a) / (b - a)
    return 580.0


def draw_flight(d, t, v):
    x0, x1, y = 120, 1800, 1012

    def X(m):
        return x0 + (x1 - x0) * math.sqrt(m / 580.0)
    mt = mission_time(t)
    poly(d, [(x0, y), (x1, y)], rgba(LINE, 0.3 * v), 1.2)
    poly(d, [(x0, y), (X(mt), y)], rgba(AMBER, 0.95 * v), 2.4)
    ev_m = [0, 72, 161, 164, 172, 215, 527, 580]
    cur = None
    for (te, clock, title), m in zip(TL.FLIGHT_EVENTS, ev_m):
        past = t >= te
        poly(d, [(X(m), y - 6), (X(m), y + 6)], rgba(AMBER if past else LINE, (0.95 if past else 0.4) * v), 1.4)
        if past:
            cur = (te, clock, title, m)
    draw_text(d, x1, y + 34, f'T+{int(mt) // 60}:{int(mt) % 60:02d}', font('mono_med', 16), rgba(INK, v),
              anchor='rs')
    draw_text(d, x0, y + 34, 'MISSION CLOCK', font('mono', 12), rgba(INK3, v), tracking=0.1)
    if cur:
        te, clock, title, m = cur
        a = v * smooth((t - te) / 0.4)
        x = X(m)
        draw_text(d, x, y - 20, f'{clock}  {title.upper()}', font('semi', 15), rgba(INK, a), tracking=0.06,
                  anchor='ms' if 200 < x < W - 300 else ('ls' if x <= 200 else 'rs'))


def draw_title(d, t, v):
    x, y = 1190, 470
    rise = (1 - ease_out((t - 0.6) / 1.2)) * 12
    draw_text(d, x, y - 92 + rise, 'A TECHNICAL EXPLAINER', font('mono_med', 14),
              rgba(AMBER, v * smooth((t - 0.6) / 0.6)), tracking=0.18)
    f = font('disp', 76)
    draw_text(d, x - 3, y + rise, 'Anatomy of an', f, rgba(INK, v * smooth((t - 0.9) / 0.8)))
    draw_text(d, x - 3, y + 84 + rise, 'orbital rocket', f, rgba(INK, v * smooth((t - 1.1) / 0.8)))
    rect(d, x, y + 122 + rise, x + 60 * smooth((t - 1.6) / 0.9), y + 123.5 + rise, rgba(AMBER, v))
    vs = v * smooth((t - 1.9) / 0.8)
    draw_text(d, x, y + 166 + rise, 'How a two-stage liquid-fuelled launch vehicle', font('reg', 24), rgba(INK2, vs))
    draw_text(d, x, y + 198 + rise, 'is laid out, how its engines work, and how it is built.', font('reg', 24),
              rgba(INK2, vs))


def draw_summary(d, t, v):
    x, y = 300, 352
    draw_text(d, x, y, 'IN SHORT', font('mono_med', 14), rgba(AMBER, v), tracking=0.18)
    lines = [('Tanks', 'carry the propellant, and are most of the rocket.'),
             ('Turbopumps', 'push it into the engines at high pressure.'),
             ('Engines', 'burn it and turn the heat into speed through a nozzle.'),
             ('Stages', 'drop dead weight on the way, so the rest can go faster.')]
    for i, (k, s) in enumerate(lines):
        vi = v * smooth((t - 271.0 - i * 0.5) / 0.6)
        yy = y + 80 + i * 70
        draw_text(d, x, yy, f'{i + 1:02d}', font('mono_light', 30), rgba(AMBER, vi))
        draw_text(d, x + 80, yy, k, font('disp_reg', 38), rgba(INK, vi))
        draw_text(d, x + 80 + text_w(k, font('disp_reg', 38)) / S + 18, yy, s, font('disp', 38), rgba(INK2, vi))
    vf = v * smooth((t - 274.0) / 0.8)
    f = font('mono', 12)
    draw_text(d, x, 850, 'REFERENCE DESIGN FOR ILLUSTRATION. FIGURES ARE APPROXIMATE.', f, rgba(INK3, vf),
              tracking=0.08)
    draw_text(d, x, 874, 'MODELLED, ANIMATED AND RENDERED IN BLENDER 5.3 FROM PYTHON  ·  TYPE SET IN INTER AND '
              'JETBRAINS MONO', f, rgba(INK3, vf), tracking=0.08)


# --------------------------------------------------------------------- label layout

def layout_columns():
    """Within each column of labels that are on screen together, put the slots in the same
    top-to-bottom order as their anchors, so leader lines do not cross."""
    cols = [lb for lb in TL.LABELS if lb['mode'] == 'col']
    used = set()
    for lb in cols:
        if id(lb) in used:
            continue
        group = [o for o in cols if o['x'] == lb['x'] and o['side'] == lb['side']
                 and o['t0'] < lb['t1'] and lb['t0'] < o['t1']]
        for o in group:
            used.add(id(o))
        if len(group) < 2:
            continue
        f = TL.F(max(o['t0'] for o in group) + 0.6)
        anc = load_anchors(f)
        if not anc:
            continue
        pts = anc['pts']
        if not all(o['anchor'] in pts for o in group):
            continue
        slots = sorted(o['y'] for o in group)
        for o, yv in zip(sorted(group, key=lambda o: pts[o['anchor']][1]), slots):
            o['y'] = yv


# --------------------------------------------------------------------- compose

_BG = None
_BAND = None
_SIDE = None


def _init():
    global _BG, _BAND, _SIDE
    if _BG is None:
        layout_columns()
        _BG = make_background()
        _BAND = make_band()
        _SIDE = make_side_band()


def load_anchors(f):
    p = os.path.join(ANC, f'{f:05d}.json')
    if os.path.exists(p):
        with open(p) as fh:
            return json.load(fh)
    return None


def compose(f):
    _init()
    t = (f - 1) / TL.FPS
    base = _BG.copy()
    raw_p = os.path.join(RAW, f'{f:05d}.png')
    test_p = os.path.join(HERE, 'frames', 'test', f'{f:05d}.png')
    for p in (raw_p, test_p):
        if os.path.exists(p):
            im = Image.open(p).convert('RGBA')
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            base.alpha_composite(im)
            break
    anc = load_anchors(f)
    pts = anc['pts'] if anc else {}

    # darkening bands behind large type
    for c in TL.CHAPTERS:
        a = window(t, c[0] + 0.25, c[0] + 2.9, 0.55, 0.6)
        if a > 0:
            sb = _SIDE.copy()
            sb.putalpha(sb.getchannel('A').point(lambda p, a=a: int(p * a * 0.9)))
            base.alpha_composite(sb)
    pt = next((p for p in TL.PANELS if p['kind'] == 'title'), None)
    if pt and t < 8.0:
        a = window(t, 0.0, 7.6, 0.6, 0.6)
        sb = _SIDE.transpose(Image.FLIP_LEFT_RIGHT)
        sb.putalpha(sb.getchannel('A').point(lambda p, a=a: int(p * a * 0.85)))
        base.alpha_composite(sb, (W - sb.width, 0))

    ov = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    drew = False
    for lb in TL.LABELS:
        if lb['t0'] <= t <= lb['t1']:
            draw_label(d, t, lb, pts)
            drew = True
    for p in TL.PANELS:
        v = window(t, p['t0'], p['t1'], 0.6, 0.5)
        if v <= 0:
            continue
        drew = True
        k = p['kind']
        if k == 'title':
            draw_title(d, t, v)
        elif k == 'specs':
            draw_specs(d, t, v)
        elif k == 'dims':
            draw_dims(d, t, pts, anc, v)
        elif k == 'equation':
            draw_equation(d, t, v)
        elif k == 'massbar':
            draw_massbar(d, t, v)
        elif k == 'flow_legend':
            draw_flow_legend(d, t, v)
        elif k == 'flight':
            draw_flight(d, t, v)
        elif k == 'summary':
            draw_summary(d, t, v)
        elif k == 'scalebar':
            draw_scalebar(d, t, anc, v)
    draw_chapter_card(d, t)
    draw_header(d, t)
    draw_furniture(d, t, 1.0)
    draw_caption(d, t, base, _BAND)
    ov = ov.resize((W, H), Image.LANCZOS) if drew or True else None
    base.alpha_composite(ov)

    fa = fade_amount(t)
    if fa > 0:
        base = Image.blend(base, _BG, fa)
    return base.convert('RGB')


def _worker(f):
    return f, compose(f).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', default='')
    ap.add_argument('--frames', default='')
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--end', type=float, default=TL.DURATION)
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--out', default=os.path.join(HERE, 'film', 'rocket_explainer.mp4'))
    ap.add_argument('--crf', type=int, default=17)
    a = ap.parse_args()
    if a.preview or a.frames:
        out = os.path.join(HERE, 'frames', 'preview')
        os.makedirs(out, exist_ok=True)
        fs = [TL.F(float(x)) for x in a.preview.split(',')] if a.preview else [int(x) for x in a.frames.split(',')]
        for f in fs:
            compose(f).save(os.path.join(out, f'{f:05d}.jpg'), quality=90)
        return
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    f0, f1 = TL.F(a.start), TL.F(a.end) - 1
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
           '-r', str(TL.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf),
           '-tune', 'animation', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(a.jobs) as pool:
        for i, (f, buf) in enumerate(pool.imap(_worker, range(f0, f1 + 1), chunksize=4)):
            proc.stdin.write(buf)
            if i % 240 == 0:
                print(f'composited frame {f} / {f1}', flush=True)
    proc.stdin.close()
    proc.wait()
    print('wrote', a.out)


if __name__ == '__main__':
    main()
