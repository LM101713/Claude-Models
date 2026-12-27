"""What a camera sees: the proof of the illusion, measured on the exported meshes.

A reel is turned into a height map in polar coordinates (seen from straight above). Turning the
reel by `a` degrees between two frames is a shift of that map by `a`. If the shifted map matches
the unshifted one, two consecutive video frames look almost the same, so the eye joins them up
and sees motion instead of a blur. `match` measures that for every angle, i.e. for every rpm.
"""

import numpy as np

from .params import FPS, R


def polar_height(tris, r0=9.5, r1=R - 0.8, dr=0.2, n_theta=1440):
    """Highest z over a polar grid, by rasterising upward facets."""
    nr = int(round((r1 - r0) / dr)) + 1
    H = np.full((nr, n_theta), -1.0)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    up = tris[n[:, 2] > 1e-9]
    rad = np.hypot(up[:, :, 0], up[:, :, 1])
    up = up[rad.max(1) >= r0]
    # fine cartesian raster, then resample to polar
    px = 0.1
    N = int(2 * R / px) + 1
    Z = np.full((N, N), -1.0)
    g = np.arange(N) * px - R
    for t in up:
        x0, x1 = np.searchsorted(g, [t[:, 0].min(), t[:, 0].max()])
        y0, y1 = np.searchsorted(g, [t[:, 1].min(), t[:, 1].max()])
        if x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(g[x0:x1], g[y0:y1])
        a, b, c = t
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
        v = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
        w = 1 - u - v
        ok = (u >= -1e-9) & (v >= -1e-9) & (w >= -1e-9)
        z = u * a[2] + v * b[2] + w * c[2]
        s = Z[y0:y1, x0:x1]
        s[ok] = np.maximum(s[ok], z[ok])
    rr = r0 + dr * np.arange(nr)[:, None]
    th = np.arange(n_theta) / n_theta * 2 * np.pi
    ix = np.clip(np.rint((rr * np.cos(th) + R) / px).astype(int), 0, N - 1)
    iy = np.clip(np.rint((rr * np.sin(th) + R) / px).astype(int), 0, N - 1)
    return Z[iy, ix], rr[:, 0]


def match(H, rr):
    """Correlation (0..1) between the reel and itself turned by each angle 0..360, after taking
    away what every angle shares (the mean over each circle), weighted by area."""
    X = (H - H.mean(1, keepdims=True)) * np.sqrt(rr)[:, None]
    F = np.fft.rfft(X, axis=1)
    c = np.fft.irfft((F * np.conj(F)).sum(0), n=H.shape[1])
    return np.arange(H.shape[1]) * 360.0 / H.shape[1], c / c[0]


def angle_to_rpm(a, fps=FPS):
    return np.asarray(a) / 360.0 * fps * 60.0
