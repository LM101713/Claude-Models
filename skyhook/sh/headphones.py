"""Generic over-ear headphones (numpy/trimesh), used for the clearance check and renders.

The shapes are stylised envelopes from the sizes in params.HEADPHONES (assumptions, not a
real product). The headphones hang with the headband in the YZ plane, centred at x = xb,
the inside of the band touching the saddle at z = zs.
"""
import math

import numpy as np
import trimesh


def _rounded_rect(w, h, r, n=6):
    """Rounded rectangle outline (u, v), centred, counter-clockwise."""
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)


def sweep(profile, centers, ax_u, ax_v, cap=True):
    """Sweep a closed 2D profile (u, v) along a path; ax_u / ax_v give the profile axes at
    each path point (k, 3). Returns a watertight trimesh (end caps fan-triangulated)."""
    m = len(profile)
    k = len(centers)
    verts = (centers[:, None, :] + profile[None, :, 0, None] * ax_u[:, None, :]
             + profile[None, :, 1, None] * ax_v[:, None, :]).reshape(-1, 3)
    faces = []
    for i in range(k - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            c, d = a + m, b + m
            faces += [(a, b, d), (a, d, c)]
    if cap:
        c0 = len(verts)
        c1 = c0 + 1
        verts = np.vstack([verts, centers[0], centers[-1]])
        for j in range(m):
            faces.append((c0, (j + 1) % m, j))
            faces.append((c1, (k - 1) * m + j, (k - 1) * m + (j + 1) % m))
    mesh = trimesh.Trimesh(verts, np.array(faces), process=True)
    if mesh.volume < 0:
        mesh.invert()
    return mesh


def revolve_y(profile, n=72, sx=1.0, sz=1.0, closed=False):
    """Revolve an (rho, y) outline about the Y axis, then scale the x / z extents (oval
    earcups). Open outlines must start and end on the axis; closed ones make a ring."""
    verts, faces = [], []
    m = len(profile)
    for i in range(n):
        a = 2 * math.pi * i / n
        for rho, y in profile:
            verts.append((rho * math.cos(a) * sx, y, rho * math.sin(a) * sz))
    jr = range(m) if closed else range(m - 1)
    for i in range(n):
        for j in jr:
            j2 = (j + 1) % m
            a, b = i * m + j, i * m + j2
            c, d = ((i + 1) % n) * m + j, ((i + 1) % n) * m + j2
            faces += [(a, c, d), (a, d, b)]
    mesh = trimesh.Trimesh(np.array(verts), np.array(faces), process=True)
    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.fix_normals()
    return mesh


def _cup_profiles(cup_h, cup_t):
    """(rho, y) outlines for the hard shell (open, axis to axis) and the soft ear pad
    (closed ring) of one cup. y = 0 is the pad face; +y points away from the head."""
    R = cup_h / 2
    pad_t = cup_t * 0.40
    rs = R * 0.97
    y0, y1 = pad_t - 1.0, pad_t + 7.0
    sh = [(0.0, y0)]
    for k in range(7):
        a = math.radians(-90 + 90 * k / 6)
        sh.append((rs - 4 + 4 * math.cos(a), y0 + 4 + 4 * math.sin(a)))
    sh.append((rs, y1))
    for k in range(1, 13):
        t = k / 12
        sh.append((rs * math.cos(t * math.pi / 2) ** 0.6, y1 + (cup_t - y1) * math.sin(t * math.pi / 2) ** 0.8))
    sh[-1] = (0.0, cup_t)
    ring = _rounded_rect(R * 0.58, pad_t, pad_t * 0.45, n=8)
    pad = [(R * 0.71 + u, pad_t / 2 + v) for u, v in ring]
    return sh, pad


def build(size, xb, zs, segs=48):
    """Return dict of trimesh parts (band, sliders, yokes, shells, pads) in global coords."""
    h = size
    y_cup = h["gap"] / 2 + h["cup_t"] / 2
    phi = math.radians(62.0)
    rc = (h["gap"] / 2 + h["cup_t"] * 0.55) / math.sin(phi)
    r_in = rc - h["band_t"] / 2
    zc = zs - r_in
    parts = {}

    # headband: rounded-rectangle section swept along an arc in the YZ plane
    ang = np.linspace(-phi, phi, segs)
    centers = np.stack([np.full_like(ang, xb), rc * np.sin(ang), zc + rc * np.cos(ang)], 1)
    radial = np.stack([np.zeros_like(ang), np.sin(ang), np.cos(ang)], 1)
    ax_x = np.tile([1.0, 0, 0], (segs, 1))
    prof = _rounded_rect(h["band_w"], h["band_t"], min(h["band_t"] / 2 - 0.5, 6.0))
    parts["band"] = sweep(prof, centers, ax_x, radial)

    z_cup = zs - h["height"] + h["cup_h"] / 2
    z_yoke_top = z_cup + h["cup_h"] / 2 + 5.0
    for side in (-1, 1):
        # slider: from the band end straight down to the yoke
        y_end = side * rc * math.sin(phi)
        z_end = zc + rc * math.cos(phi)
        n = 2
        cen = np.array([[xb, y_end, z_end + 4.0], [xb, side * y_cup, z_yoke_top - 1.0]])
        d = cen[1] - cen[0]
        d /= np.linalg.norm(d)
        u = np.tile([1.0, 0, 0], (n, 1))
        v = np.tile(np.cross(d, [1.0, 0, 0]), (n, 1))
        parts[f"slider_{side}"] = sweep(_rounded_rect(14.0, 5.0, 2.4), cen, u, v)
        # yoke: half ellipse over the cup in the XZ plane
        ya = np.linspace(0.0, math.pi, 40)
        ax, az = h["cup_w"] / 2 + 4.0, h["cup_h"] / 2 + 5.0
        cen = np.stack([xb + ax * np.cos(ya), np.full_like(ya, side * y_cup), z_cup + az * np.sin(ya)], 1)
        tang = np.stack([-ax * np.sin(ya), np.zeros_like(ya), az * np.cos(ya)], 1)
        tang /= np.linalg.norm(tang, axis=1)[:, None]
        nrm = np.cross(tang, np.tile([0, 1.0, 0], (40, 1)))
        parts[f"yoke_{side}"] = sweep(_rounded_rect(7.0, 12.0, 3.0), cen, nrm, np.tile([0, 1.0, 0], (40, 1)))
        # cup: shell + pad, pad face toward the other cup
        sh, pd = _cup_profiles(h["cup_h"], h["cup_t"])
        sx = h["cup_w"] / h["cup_h"]
        for nm, pr, cl in (("shell", sh, False), ("pad", pd, True)):
            m = revolve_y(pr, sx=sx, closed=cl)
            if side < 0:
                m.apply_transform(np.diag([1.0, -1.0, 1.0, 1.0]))   # trimesh fixes the winding
            m.apply_translation([xb, side * h["gap"] / 2, z_cup])
            parts[f"{nm}_{side}"] = m
    return parts


def clearance_parts(size, xb, zs):
    """Simplified solids for the clearance check: everything except the band's top, which
    is meant to touch the saddle."""
    p = build(size, xb, zs, segs=64)
    return {k: v for k, v in p.items() if k != "band"}, p["band"]
