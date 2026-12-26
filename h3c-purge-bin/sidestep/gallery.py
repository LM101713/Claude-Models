"""MakerWorld gallery, 4:3. python -m sidestep.gallery <work_dir, or models/easy for parts and fit> <out_dir> <shot> [scale] [samples] [bin colour] [hood colour]

The parts are the exact print files; colours are single-filament prints. Purge is modelled as loose coils."""
import random
import sys

import bpy

from . import scene as S, shots as K
from .easy import E, rim
from .params import P

DARK, LIGHT = "1D1E20", "C9CACB"
PURGE = ("E8452C", "F2B91D", "2F7DE1", "37A657", "F4F3EF", "E86AA6", "17B3B8", "7A4FD0")


def colours(b, h):
    lay = ("y", 0.2, 0.012)
    S.MAT["canister"] = S.material("canister", b, 0.5, layers=lay, bump=(0.35, 0.006), bevel=0.35)
    S.MAT["hood"] = S.material("hood", h, 0.5, bump=(0.55, 0.030), bevel=0.35, rough_var=0.05)


def purge(top, n, off=(0, 0, 0), seed=4, R=13):
    """Loose heap in the bin with its surface at height `top`."""
    rnd = random.Random(seed)
    for i in range(n):
        r = rnd.uniform(4.0, 7.5)
        x = rnd.uniform(P.can_l() + E.wall + r + 1, P.can_r() - E.wall - r - 1)
        z = rnd.uniform(E.z0 + E.wall + r + 1, E.z1 - E.wall - r - 1)
        for cx, s in ((P.can_l() + R, -1), (P.can_r() - R, 1)):     # stay inside rounded front corners
            dx, dz = x - cx, z - (E.z1 - R)
            q, m = (dx * dx + dz * dz) ** .5, max(R - E.wall - r - 1, 0)
            if dx * s > 0 and dz > 0 and q > m:
                x, z = cx + dx * m / q, E.z1 - R + dz * m / q
        y = top - 0.8 * r - (i % 4) * 7 + rnd.uniform(-2, 2) - 6 * abs(x - 40) / 40
        K.wad(1000 * seed + i, x + off[0], y + off[1], z + off[2], r, rnd.uniform(3.5, 6), PURGE[i % len(PURGE)])


def add(d, n, off=(0, 0, 0), rot=None):
    o = S.add_stl(n, f"{d}/{n}.stl", S.MAT["hood" if n != "bin" else "canister"])
    o.matrix_world = S.Matrix.Translation(S.wp(*off)) @ S.M
    return o


def main(d, out, name, scale=1.0, samples=64, b=LIGHT, h=LIGHT, tag=""):
    S.reset(); S.materials(); S.product_materials(False); colours(b, h)
    w, ht, ev = 1920, 1440, .85
    BG = "7E838A"
    if name in ("cover", "open", "vents", "inside", "step1", "step2", "step3"):
        S.build_printer(cord=True); add(d, "hood", (0, 0, 75 if name == "step1" else 0))
    if name == "cover":                                    # in place; room for a title on the right
        add(d, "bin"); K.studio(BG, fill=.25)
        S.camera((-520, 250, 1150), (92, -122, 20), lens=73, fstop=11, focus=(40, -110, 60))
    elif name == "open":                                   # slid out, purge showing through the inlet notch
        o = (0, 0, 88); add(d, "bin", o); purge(-136, 120, o); K.studio(BG, fill=.25)
        S.camera((-690, 480, 880), (56, -128, 56), lens=80, fstop=14, focus=(30, -110, 90))
    elif name == "inside":                                 # looking down into the bin under the hood
        add(d, "bin"); purge(-136, 120); K.studio(BG, fill=.4)
        S.camera((330, 760, 520), (44, -78, 34), lens=108, fstop=16, focus=(60, -80, 40))
    elif name.startswith("step"):
        if name != "step1":
            add(d, "bin", (0, 0, 95 if name == "step2" else 0))
        K.studio(BG, fill=.25); w, ht = 1000, 1500
        S.camera((-620, 230, 1080), (40, -118, 40), lens=84, fstop=14, focus=(30, -100, 70))
    elif name == "vents":
        add(d, "bin"); K.studio(front=260)
        S.camera((80, -125, 2400), (80, -125, 0), ortho=600); ev = .8
    elif name in ("parts", "fit"):                         # as they lie on the print plate; d = the release folder
        def lay(n, x, z, turn=0):
            o = S.add_stl(n, f"{d}/{n}.stl", S.MAT["hood"])
            c = [(min(v.co[i] for v in o.data.vertices) + max(v.co[i] for v in o.data.vertices)) / 2 for i in (0, 1)]
            o.matrix_world = S.Matrix.Translation(S.wp(x, 0, z)) @ S.Matrix.Rotation(turn, 4, "Z") @ S.Matrix.Scale(S.K, 4) @ S.Matrix.Translation((-c[0], -c[1], 0))
            return o
        obs = [lay("hood", -70, 20, 0.0), lay("bin", 72, -30, 0.35)] if name == "parts" else [lay("fit_test", 0, 0, 0.9)]
        K.studio(BG, fill=.25, key=700, rim=300, side=300, top=300, sheen=300, floor=0)
        c = S.camera((-330, 620, 900), (0, 90, 0), lens=80); K.frame(c, obs, w, ht, .08 if name == "parts" else .17)
        c.data.shift_y += .03; ev = 1.1
    S.render(f"{out}/{name}{tag}.png", int(w * scale), int(ht * scale), samples, exposure=ev)


if __name__ == "__main__":
    d, out, name, *a = sys.argv[1:]
    a += [None] * (5 - len(a))
    main(d, out, name, float(a[0] or 1), int(a[1] or 64), a[2] or LIGHT, a[3] or LIGHT, a[4] or "")
