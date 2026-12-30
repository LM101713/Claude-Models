"""Checks and print files of the easy crank (see easy_crank.py). Meshes only."""
import concurrent.futures as cf
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "tools")]

import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import check_motion as M  # noqa: E402
import meshlib as ML  # noqa: E402
import pose  # noqa: E402
import spec as S  # noqa: E402

_v1_parts = M._v1


def _parts():
    rods, pistons, crank, static, dx = _v1_parts()
    r = ML.solid(f"{HERE}/asm/rod.stl")
    rods = {c: [("rod", r)] for c in rods}
    crank = [("crank", ML.solid(f"{HERE}/asm/crank.stl"))] + [(n, s) for n, s in crank if n.startswith("main_shaft")]
    return rods, pistons, crank, static, dx


def _init():
    _W["m"] = M._W["m"] = _parts()


_W = {}


def _lower(args):
    """The crank with all rods and pistons comes straight down into the case, as in BUILD_ALL_8 part 3."""
    phi, dz = args
    rods, pistons, crank, static, dx = _W["m"]
    case = [s for n, s in static if n == "crankcase"][0]
    up = pose.shift(0, 0, dz)
    mov = [(n, ML.moved(s, up @ pose.crank(phi))) for n, s in crank]
    for c in range(1, 9):
        mov += [(f"{n}_{c}", ML.moved(s, up @ dx @ pose.rod(c, phi))) for n, s in rods[c]]
        mov += [(f"{n}_{c}", ML.moved(s, up @ pose.piston(c, phi))) for n, s in pistons[c]]
    return [(phi, dz, n, round(ML.overlap(s, case), 2)) for n, s in mov if not ML.boxes_apart(s, case) and ML.overlap(s, case) > 0.05]


def _air(name):
    import check_islands as I
    import part_sources
    import printcheck
    part_sources.resolve = lambda n: f"{HERE}/print/{n}.stl"
    printcheck.settings_for = lambda n: (None, 0.16)
    return I.islands(name)


def main():
    with mp.get_context("spawn").Pool(4, initializer=_init) as pool:
        turn = pool.map_async(M._at, [(float(p), 0.05, True) for p in range(0, 360, 15)], chunksize=1)
        low = pool.map_async(_lower, [(0.0, d) for d in range(0, 90, 6)], chunksize=1)
        air = pool.map_async(_air, ["easy_crank", "test_crank", "easy_rod"], chunksize=1)
        turn, low, air = turn.get(), sum(low.get(), []), air.get()
    hits, near = [h for t in turn for h in t[0]], {}
    for t in turn:
        for k, v in t[1].items():
            if k not in near or v[0] < near[k][0]:
                near[k] = v
    print("turning, 24 angles:", "NO COLLISIONS" if not hits else sorted({h[1:3] for h in hits}))
    for k, v in sorted(near.items(), key=lambda kv: kv[1][0])[:14]:
        print(f"  {k[0]} / {k[1]}: {v[0]:.2f} mm at {v[1]:.0f} deg ({v[2]} vs {v[3]})")
    print("lowering into the case:", "CLEAR" if not low else low[:6])
    for n, out, wide in air:
        print(f"{n}: starts in mid-air {out or 'none'}; wide bridges {wide or 'none'}")
    return bool(hits or low)


def slices():
    import plates2 as P2
    from det3mf import write_3mf
    from easy_crank import PRINT
    P = {n: dict(path=f"{HERE}/print/{n}.stl", layer=v[0], walls=v[1], infill=v[2], brim=0, mat=v[3]) for n, v in PRINT.items()}
    P["F8b"] = dict(path=f"{S.ROOT}/stl/41_pan_floor_panel.stl", layer=0.28, walls=3, infill=15, brim=0, mat="PLA")
    with cf.ThreadPoolExecutor(4) as ex:
        res = dict(zip(P, ex.map(P2.slice_one, P.values())))
    for n, (h, g) in res.items():
        print(f"{n:12s} {h:.2f} h {g:.1f} g")

    def plate(names, file, col=3, dx=80.0, dy=24.0):
        sc = trimesh.Scene()
        for i, n in enumerate(names):
            m = trimesh.load(f"{HERE}/print/{n}.stl")
            m.apply_translation([-m.bounds[0][0] + (i // col) * dx, -m.bounds[0][1] + (i % col) * dy, -m.bounds[0][2]])
            sc.add_geometry(m, node_name=f"{n}_{i}", geom_name=f"{n}_{i}")
        write_3mf(sc, f"{S.ROOT}/PRINT_THIS_FIRST/{file}")
    plate(["test_crank"], "EASY_1a_test_crank_PETG_LAYER_0.16mm.3mf")
    plate(["test_rod_A", "test_rod_B", "test_rod_C"], "EASY_1b_3_test_rods_PLA_LAYER_0.16mm.3mf")
    plate(["easy_crank"], "EASY_2_crank_PETG_LAYER_0.16mm.3mf")
    return 0
