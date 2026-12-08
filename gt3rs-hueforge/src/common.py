"""Shared constants and small image helpers for the OL-001 track-car HueForge build."""
import numpy as np
import cv2

# Reference image: 1536x1024 framed canvas mockup. Inner artwork after removing the frame:
FRAME_CROP = (24, 24, 1512, 1001)          # x0, y0, x1, y1 in reference pixels -> 1488 x 977

# Working scale: everything is built at 2x the cropped reference ("crop coords" * S).
S = 2

# Final canvas in crop coords (4:3, car ~87% of width). 1668 x 1251 crop px.
CANVAS = (-90, -190, 1578, 1061)           # x0, y0, x1, y1

# Print
PRINT_W_MM, PRINT_H_MM = 200.0, 150.0


def box(img, r):
    """Mean filter with a (2r+1) square window (edges reflected)."""
    k = 2 * r + 1
    return cv2.blur(img, (k, k), borderType=cv2.BORDER_REFLECT)


def guided(I, p, r, eps):
    """He et al. guided filter (grey guide). Edge-preserving smoothing."""
    mI, mp = box(I, r), box(p, r)
    cIp = box(I * p, r) - mI * mp
    vI = box(I * I, r) - mI * mI
    a = cIp / (vI + eps)
    b = mp - a * mI
    return box(a, r) * I + box(b, r)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(h, w, seed, octaves=6, base=4, persistence=0.55, aspect=(1.0, 1.0)):
    """Smooth fractal noise in [0,1] (value noise, bicubic upsampled)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh = max(2, int(base * (2 ** o) * aspect[0]))
        gw = max(2, int(base * (2 ** o) * aspect[1]))
        g = rng.random((gh, gw)).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= persistence
    out /= tot
    out -= out.min()
    out /= max(out.max(), 1e-6)
    return out


def save_gray(path, x, bits=8):
    x = np.clip(x, 0, 1)
    if bits == 16:
        cv2.imwrite(str(path), (x * 65535 + 0.5).astype(np.uint16))
    else:
        cv2.imwrite(str(path), (x * 255 + 0.5).astype(np.uint8))
