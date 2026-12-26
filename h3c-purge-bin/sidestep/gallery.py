"""MakerWorld gallery, 4:3. python -m sidestep.gallery <stl_dir> <out_dir> <shot> [scale] [samples] [bin colour] [hood colour]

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


def purge(top, n, off=(0, 0, 0), seed=4):
    """Loose heap in the bin with its surface at height `top`."""
    rnd = random.Random(seed)
    for i in range(n):
        r = rnd.uniform(4.0, 7.5)
        x = rnd.uniform(P.can_l() + E.wall + r + 1, P.can_r() - E.wall - r - 1)
        z = rnd.uniform(E.z0 + E.wall + r + 1, E.z1 - E.wall - r - 1)
        y = top - 0.8 * r - (i % 4) * 7 + rnd.uniform(-2, 2) - 6 * abs(x - 40) / 40
        K.wad(1000 * seed + i, x + off[0], y + off[1], z + off[2], r, rnd.uniform(3.5, 6), PURGE[i % len(PURGE)])


def add(d, n, off=(0, 0, 0), rot=None):
    o = S.add_stl(n, f"{d}/{n}.stl", S.MAT["hood" if n != "bin" else "canister"])
    o.matrix_world = S.Matrix.Translation(S.wp(*off)) @ S.M
    return o


def main(d, out, name, scale=1.0, samples=64, b=LIGHT, h=DARK, tag=""):
    S.reset(); S.materials(); S.product_materials(False); colours(b, h)
    w, ht, ev = 1920, 1440, .85
    if name in ("cover", "cover_open", "pull", "vents", "inside"):
        S.build_printer(cord=True); add(d, "hood")
    if name == "cover":                                    # in place, tight
        add(d, "bin"); K.studio()
        S.camera((-560, 330, 1050), (52, -112, 20), lens=78, fstop=11, focus=(50, -110, 60))
    elif name == "cover_open":                             # slid out, purge showing
        o = (6, 0, 96); add(d, "bin", o); purge(-132, 90, o); K.studio()
        S.camera((-560, 420, 900), (44, -128, 50), lens=72, fstop=13, focus=(40, -120, 110))
    elif name == "pull":
        o = (0, 0, 130); add(d, "bin", o); purge(-150, 70, o); K.studio()
        S.camera((-640, 270, 1150), (50, -160, 60), lens=66, fstop=10, focus=(50, -130, 90))
    elif name == "inside":                                 # the slide's lip over the bin
        add(d, "bin"); purge(-170, 70); K.studio(fill=.4)
        S.camera((420, 420, 700), (50, -110, 30), lens=100, fstop=11, focus=(50, -90, 40))
    elif name == "vents":
        add(d, "bin"); K.studio(front=260)
        S.camera((80, -130, 2400), (80, -130, 0), ortho=580); ev = .8
    elif name == "parts":
        obs = [add(d, "hood", (-70, -60, 0)), add(d, "bin", (50, 0, 0))]
        K.studio("D9DADB", fill=.3, key=560, rim=360, side=330, top=420, sheen=420, floor=E.desk)
        c = S.camera((560, 260, -1080), (30, -160, 25), lens=80); K.frame(c, obs, w, ht, .1); ev = 1.2
        S.area("back key", (700, 500, -900), (30, -150, 0), 600, 700)
    elif name == "fit":
        obs = [add(d, "fit_test")]
        K.studio("D9DADB", fill=.3, key=560, rim=360, side=330, top=420, sheen=420, floor=E.foot - 2)
        c = S.camera((420, 330, -900), (0, 0, 10), lens=90); K.frame(c, obs, w, ht, .16); ev = 1.2
        S.area("back key", (700, 500, -900), (0, 0, 0), 600, 700)
    S.render(f"{out}/{name}{tag}.png", int(w * scale), int(ht * scale), samples, exposure=ev)


if __name__ == "__main__":
    d, out, name, *a = sys.argv[1:]
    a += [None] * (5 - len(a))
    main(d, out, name, float(a[0] or 1), int(a[1] or 64), a[2] or LIGHT, a[3] or DARK, a[4] or "")
