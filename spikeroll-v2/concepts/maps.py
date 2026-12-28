"""Unrolled surface of each concept, tinted by zone, with the strip a palm touches marked."""
import numpy as np
from PIL import Image
import geometry as G
TINT = {0: (42, 53, 196), 1: (255, 106, 19), 2: (143, 160, 246)}
for k in ("cascade", "swirl", "triface"):
    m = G.MODELS[k](); W, H = 900, 540
    TH, Z = np.meshgrid(np.linspace(0, 2 * np.pi, W, endpoint=False), np.linspace(m.L, 0, H))
    r, lev = m.side(TH, Z)
    if k == "triface":
        s = m.section(); r = r - np.interp(np.mod(TH, 2 * np.pi), s[0], s[1])
    if k == "cascade": r = r - m.envelope(Z)
    gy, gx = np.gradient(r, m.L / H, 2 * np.pi * 17 / W)
    n = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    sh = np.clip(.50 + .62 * n * (.55 * gx * -1 + .5 * gy + .85), .25, 1.35)
    c = np.stack([np.choose(lev, [TINT[i][j] for i in range(3)]) for j in range(3)], -1) * sh[..., None]
    c = c + np.clip(sh - 1.05, 0, 1)[..., None] * 220
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(f"img/map_{k}.png")
