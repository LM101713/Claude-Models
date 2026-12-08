"""Calibration swatch (same swap heights as the artwork) and a relief-shaded preview."""
import numpy as np
import cv2
import manifold3d as mf
from layers import BASE_TOP, LAYER, N_GRAY, N_WHITE, simulate_ramp


def calibration_swatch():
    """84 x 26 mm tile. Top row: bare black, then 1..8 grey layers over black (9 x 10 mm cells).
    Bottom row: full grey + 1..16 white layers (16 x 5 mm cells). Print it with the SAME swaps as
    the artwork and compare it to the simulated ramp to judge the TD values."""
    W, H = 84.0, 26.0
    parts = [mf.Manifold.cube([W, H, BASE_TOP])]
    # top row (y 14..24): grey steps 1..8 starting at x = 2 + 10 (first cell = bare black)
    for i in range(1, N_GRAY + 1):
        x0 = 2 + 9 * i
        parts.append(mf.Manifold.cube([9, 10, BASE_TOP + i * LAYER]).translate([x0, 14, 0]))
    # bottom row (y 2..12): full grey + white steps
    for j in range(1, N_WHITE + 1):
        x0 = 2 + 5 * (j - 1)
        parts.append(mf.Manifold.cube([5, 10, BASE_TOP + (N_GRAY + j) * LAYER]).translate([x0, 2, 0]))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def relief_preview(k, px_mm, light=(-0.55, -0.6, 0.58)):
    """Simulated print tones x raking-light shading of the layer steps (listing image)."""
    z = BASE_TOP + k.astype(np.float32) * LAYER
    zy, zx = np.gradient(z, px_mm)
    n = np.dstack([-zx, -zy, np.ones_like(z)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array(light, np.float32)
    l /= np.linalg.norm(l)
    lam = np.clip(n @ l, 0, 1)
    shade = 0.80 + 0.45 * (lam - l[2])
    tone = simulate_ramp()[k]
    out = np.clip(tone * shade, 0, 1)
    return out
