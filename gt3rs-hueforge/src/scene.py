"""Background, wet-track reflection, contact shadow and final composition (display tones)."""
import numpy as np
import cv2
from common import S, CANVAS, fbm, smoothstep, guided

X0, Y0, X1, Y1 = CANVAS
CW, CH = (X1 - X0) * S, (Y1 - Y0) * S          # 3336 x 2502 working pixels


def grids():
    ys, xs = np.mgrid[0:CH, 0:CW].astype(np.float32)
    return xs / S + X0, ys / S + Y0            # crop coords


def ground_contact(x):
    """Where the tyres / splitter meet the tarmac (crop coords), used as the mirror line."""
    xp = [-90, 40, 300, 700, 930, 1050, 1350, 1430, 1578]
    yp = [752, 752, 765, 771, 774, 762, 743, 738, 738]
    return np.interp(x, xp, yp).astype(np.float32)


def ground_line(x):
    """Far edge of the tarmac (foot of the barrier) - perspective on the left, flat on the right."""
    return np.where(x < 760, 470 + 50 * (x + 90) / 850, 520 + 5 * (x - 760) / 818).astype(np.float32)


def sky(x, y):
    v = 0.03 + 0.17 * smoothstep(-190, 470, y) ** 1.7
    # Long, low storm-cloud bands (stretched noise), kept soft: no detail below ~2 mm.
    c = fbm(CH, CW, 11, octaves=5, base=3, aspect=(2.2, 0.8))
    c2 = fbm(CH, CW, 12, octaves=4, base=2, aspect=(3.0, 0.7))
    clouds = smoothstep(0.45, 0.85, c) * (0.55 + 0.45 * c2)
    lit = 0.6 + 0.8 * np.exp(-(((x - 1300) / 700) ** 2 + ((y - 300) / 260) ** 2))
    v = v + 0.17 * clouds * lit * smoothstep(-190, 200, y)
    breaks = smoothstep(0.62, 0.80, fbm(CH, CW, 13, octaves=4, base=3, aspect=(2.6, 0.7)))
    band = np.exp(-((y - 150) / 120) ** 2) * (0.35 + 0.65 * np.exp(-((x - 1350) / 500) ** 2)
                                               + 0.6 * np.exp(-((x - 0) / 350) ** 2))
    v = v + 0.30 * breaks * band
    # Horizon light breaking through behind the wing (right) and low on the left.
    g1 = np.exp(-(((x - 1380) / 430) ** 2 + ((y - 345) / 95) ** 2))
    g2 = np.exp(-(((x - 60) / 330) ** 2 + ((y - 395) / 80) ** 2))
    g3 = np.exp(-(((x - 760) / 520) ** 2 + ((y - 440) / 60) ** 2))
    glow = np.maximum.reduce([0.93 * g1, 0.70 * g2, 0.34 * g3])
    glow *= (0.80 + 0.20 * (1 - clouds))
    return np.maximum(v, glow + v * (1 - glow))


def ridge(x, seed, base, amp, scale):
    n = fbm(1, 2048, seed, octaves=6, base=scale)[0]
    xi = np.clip((x - X0) / (X1 - X0) * 2047, 0, 2047).astype(np.int32)
    return base + amp * (n[xi] - 0.5)


def ridged(x, seed, scale):
    n = fbm(1, 2048, seed, octaves=6, base=scale, persistence=0.5)[0]
    n = 1 - np.abs(2 * n - 1)                    # ridged noise: sharp crests, soft valleys
    xi = np.clip((x - X0) / (X1 - X0) * 2047, 0, 2047).astype(np.int32)
    return n[xi]


def mountains(x, y, v):
    glowside = np.clip(0.35 + 0.65 * smoothstep(400, 1500, x), 0, 1)
    # Far range: one dominant peak on the left framing the bonnet, lower ranges to the right.
    peak = 175 * np.clip(1 - np.abs(x - 170) / 300, 0, 1) ** 1.25
    far = 345 - 55 * ridged(x, 21, 5) - 25 * ridged(x, 23, 13) - peak \
        - 40 * np.exp(-((x - 1470) / 170) ** 2)
    m_far = smoothstep(-1.0, 1.0, y - far)
    depth = np.maximum(y - far, 0)
    rim = np.exp(-depth / 6.0)
    haze = smoothstep(0, 160, depth)               # lighter towards the horizon (aerial haze)
    tex = fbm(CH, CW, 22, octaves=4, base=4, aspect=(0.9, 1.4))
    farv = 0.13 + 0.07 * tex + 0.08 * haze * glowside + rim * 0.32 * glowside
    v = v * (1 - m_far) + farv * m_far
    near = 430 - 30 * ridged(x, 31, 4) - 12 * ridged(x, 33, 11)
    m_near = smoothstep(-1.0, 1.0, y - near)
    nearv = 0.075 + 0.03 * fbm(CH, CW, 32, octaves=3, base=3) + \
        np.exp(-np.maximum(y - near, 0) / 5.0) * 0.12 * glowside
    return v * (1 - m_near) + nearv * m_near


def barrier(x, y, v):
    gl = ground_line(x)
    vp = (760.0, 520.0)
    top = np.where(x < 760, 405 + (vp[1] - 405) * (x + 90) / (vp[0] + 90), 499 + 0 * x)
    m = smoothstep(-0.8, 0.8, y - top) * (1 - smoothstep(-0.8, 0.8, y - gl))
    v = v * (1 - m) + 0.06 * m
    # two guard-rail highlights, each >= 0.6 mm tall in print
    for frac, val, th in ((0.0, 0.62, 3.2), (0.42, 0.30, 2.6)):
        yl = top + (gl - top) * frac + th
        line = np.exp(-((y - yl) / th) ** 4) * m
        v = v * (1 - line) + val * line
    # armco posts, spaced in perspective (each >= 0.7 mm wide in print)
    for px, w in ((-30, 9), (120, 8), (245, 7), (345, 6.5), (425, 6), (490, 6),
                  (1460, 6), (1540, 6.5)):
        topp = np.interp(px, [-90, 760, 1578], [405, 520, 499])
        botp = float(ground_line(np.array([px], np.float32))[0])
        post = np.exp(-((x - px) / (w / 2)) ** 6) * smoothstep(topp - 1, topp + 1, y) \
            * (1 - smoothstep(botp - 1, botp + 1, y))
        lit = np.exp(-((x - (px + w * 0.25)) / (w / 4)) ** 4)       # glow-side edge
        v = v * (1 - post) + (0.16 + 0.22 * lit) * post
    return v


def tarmac(x, y, v, car_lum, car_a):
    gl = ground_line(x)
    m = smoothstep(-0.8, 0.8, y - gl)
    d = np.maximum(y - gl, 0)
    # wet tarmac picks up the horizon light near the barrier, darkens towards the viewer
    glowx = 0.25 + 0.75 * smoothstep(300, 1500, x)
    base = 0.035 + 0.20 * np.exp(-d / 45) * glowx + 0.03 * smoothstep(900, 1061, y)
    puddles = fbm(CH, CW, 41, octaves=4, base=3, aspect=(3.5, 0.9))
    sheen = smoothstep(0.55, 0.80, puddles) * np.exp(-d / 260) * (0.10 + 0.25 * glowx)
    base = base + sheen

    # Painted track edge line, lower right, receding towards the barrier (racetrack cue).
    t = (x - 1150) / (1578 - 1150)
    ly = 1075 - 150 * t                             # centre line of the paint
    lw = 13 - 5 * t                                 # half-width, crop px (>= 1 mm in print)
    paint = smoothstep(-1.5, 1.5, lw - np.abs(y - ly)) * smoothstep(1150, 1230, x)
    base = base * (1 - paint) + (0.50 + 0.12 * puddles) * paint

    # Mirror image of the car in the wet surface.
    g = ground_contact(x)
    gy = (g - Y0) * S
    ys = (y - Y0) * S
    ripple = 1.6 * np.sin(ys / 9.0 + 0.7 * np.sin((x - X0) / 37.0))
    map_y = (2 * gy - ys).astype(np.float32)
    map_x = ((x - X0) * S + ripple).astype(np.float32)
    r_l = cv2.remap(car_lum * car_a, map_x, map_y, cv2.INTER_LINEAR, borderValue=0)
    r_a = cv2.remap(car_a, map_x, map_y, cv2.INTER_LINEAR, borderValue=0)
    below = smoothstep(0, 2, y - g)
    fade = np.exp(-np.maximum(y - g, 0) / 120) * below
    r_l = cv2.GaussianBlur(r_l, (0, 0), sigmaX=1.6 * S, sigmaY=8 * S)
    r_a = cv2.GaussianBlur(r_a, (0, 0), sigmaX=1.6 * S, sigmaY=8 * S)
    k = 0.40 * fade
    ground = base * (1 - r_a * k) + r_l * k
    # Contact shadow: the car sits on the track, not above it.
    span = smoothstep(10, 60, x) * (1 - smoothstep(1400, 1450, x))
    cs = np.exp(-((y - (g + 2)) / 9) ** 2) * span
    under = smoothstep(-70, -10, y - g) * (1 - smoothstep(0, 8, y - g)) * span
    ground = ground * (1 - 0.92 * np.maximum(cs, under))
    return v * (1 - m) + ground * m


def tone_car(lum):
    """Car paint to display tones: grey body (~0.45-0.65), deep blacks, bright highlights.
    Local contrast lifts form (bonnet crease, fender bulges) without adding fine detail."""
    base = guided(lum, lum, 24, 0.01)
    detail = lum - base
    lum2 = np.clip(base + 1.35 * detail, 0, 1)
    # tone curve (body paint measured at input ~0.45-0.72 -> 0.46-0.62: the grey filament's range)
    xp = [0.00, 0.08, 0.18, 0.30, 0.45, 0.60, 0.70, 0.80, 0.90, 1.00]
    yp = [0.03, 0.05, 0.14, 0.32, 0.46, 0.53, 0.60, 0.74, 0.90, 0.97]
    return np.interp(lum2, xp, yp).astype(np.float32)


def place(layer, crop_shape):
    """Put a crop-coords layer (h*S, w*S) onto the canvas."""
    out = np.zeros((CH, CW), np.float32)
    h, w = crop_shape
    ox, oy = -X0 * S, -Y0 * S
    out[oy:oy + h, ox:ox + w] = layer
    return out


def compose(car_lum, car_a):
    x, y = grids()
    lum = place(tone_car(car_lum), car_lum.shape)
    a = place(car_a, car_a.shape)
    v = sky(x, y)
    v = mountains(x, y, v)
    v = barrier(x, y, v)
    v = tarmac(x, y, v, lum, a)
    # soften the hand-made background at print scale (nothing finer than ~0.5 mm)
    v = cv2.GaussianBlur(v, (0, 0), 1.2)
    out = v * (1 - a) + lum * a
    # gentle vignette keeps the eye on the car
    xn, yn = (x - 700) / 1000, (y - 520) / 800
    out = out * (1 - 0.35 * smoothstep(0.55, 1.35, np.sqrt(xn ** 2 + yn ** 2)))
    return np.clip(out, 0, 1).astype(np.float32), a
