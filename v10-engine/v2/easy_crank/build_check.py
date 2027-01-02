"""The builder's order, step by step, with the easy crank and the click pistons in engine #1 (meshes from cad/, no Blender needed).

    python3.13 v2/easy_crank/build_check.py        # about a minute

case -> crank with shafts, screws, rods, pistons, bushings straight down -> valley beam from the front -> end plates over the
shafts -> banks along their bores -> rails through the bushings -> heads -> two turns. Writes nothing.
"""
import concurrent.futures as cf
import math
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "tools")]

import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import meshlib as ML  # noqa: E402
import pose  # noqa: E402
import spec as S  # noqa: E402

C = S.C
_P = {}


def mesh(shape, tol=0.03):
    v, f = shape.tessellate(tol, 0.15)
    m = trimesh.Trimesh(np.array([p.toTuple() for p in v]), np.array(f), process=True)
    return ML.solid(m)


def parts():
    import assembly_v8 as A
    import block
    import crank as K
    import exterior_v8
    import rods_pistons as RP
    from click_piston import POCKET, Y, pockets
    from common import cyl_x, move, polar, rot_x, rot_z
    L = {"crank": [("crank", ML.solid(f"{HERE}/asm/{os.environ.get('CRANK', 'crank')}.stl"))], "static": {}}
    dx = C.CRANK_DX
    sf = move(rot_x(K.main_shaft(C.SHAFT_JOURNAL_L_FRONT), C.THROW_PIN_A[0]), C.END_WEB_OUTER_X + dx)
    sr = move(rot_x(rot_z(K.main_shaft(), 180), C.THROW_PIN_B[-1]), -C.END_WEB_OUTER_X + dx)
    L["crank"] += [("shaft_front", mesh(sf)), ("shaft_rear", mesh(sr))]
    for front in (True, False):                                   # M3 x 10 heads, standing on the flanges
        for i, a in enumerate(C.SHAFT_FLANGE_BOLT_ANGLES):
            y, z = polar(C.SHAFT_FLANGE_PCD / 2, a)
            h = cyl_x(2.75, C.SHAFT_FLANGE_T, C.SHAFT_FLANGE_T + 3.0, y, z)
            s = move(rot_x(h, C.THROW_PIN_A[0]), C.END_WEB_OUTER_X + dx) if front else move(rot_x(rot_z(h, 180), C.THROW_PIN_B[-1]), -C.END_WEB_OUTER_X + dx)
            L["crank"].append((f"screw_{'front' if front else 'rear'}_{i + 1}", mesh(s)))
    L["rod"] = ML.solid(f"{HERE}/asm/click_rod.stl")
    L["piston"] = ML.solid(f"{HERE}/asm/click_piston.stl")
    L["bush"] = [mesh(move(RP.bushing(), 0, Y, z + (POCKET - 4.0) / 2)) for z in pockets()]
    lib = block.build_all()
    st = {n: s for n, s, _ in block.placed_static(lib)}
    st.update({n: s for n, s, _ in A.main_bearings()})
    st.update({n: s for n, s, _ in exterior_v8.placed(exterior_v8.build_all()) if n.startswith("head_")})
    st.update({n: s for n, s, _ in RP.static_rails({"rail": RP.rail()})})
    L["static"] = {n: mesh(s) for n, s in st.items()}
    return L


def moving(phi, swing=None):
    """[(name, solid)] at a crank angle. swing: {cylinder: extra degrees the rod leans} while the pistons still hang free."""
    L = _P["L"]
    dx = pose.shift(C.CRANK_DX)
    out = [(n, ML.moved(s, pose.crank(phi))) for n, s in L["crank"]]
    for c in range(1, 9):
        q, r = pose.piston(c, phi), dx @ pose.rod(c, phi)
        out.append((f"rod_{c}", ML.moved(L["rod"], r)))
        out.append((f"piston_{c}", ML.moved(L["piston"], q)))
        out += [(f"bush_{c}_{i}", ML.moved(b, q)) for i, b in enumerate(L["bush"])]
    return out


def _init():
    _P["L"] = parts()


def hits(mov, sta, tol=0.05, skip=()):
    out = []
    for n1, a in mov:
        for n2, b in sta:
            if any(n1.startswith(x) and n2.startswith(y) for x, y in skip):
                continue
            if not ML.boxes_apart(a, b):
                v = ML.overlap(a, b)
                if v > tol:
                    out.append((n1, n2, round(v, 2)))
    return out


def job(j):
    what, arg = j
    T = _P["L"]["static"]
    up = lambda m, x=0.0, y=0.0, z=0.0: [(n, ML.moved(s, pose.shift(x, y, z))) for n, s in m]
    if what == "lower":                                           # no end plates yet
        return j, hits(up(moving(0.0), z=arg), [("crankcase", T["crankcase"])])
    if what == "beam":                                            # from the front, along the crank, pistons where they will be
        phi, d = arg
        return j, hits(up([("valley_beam", T["valley_beam"])], x=d), moving(phi) + [("crankcase", T["crankcase"])])
    if what == "plate":
        end, d = arg
        s = 1 if end == "front" else -1
        pl = [(f"end_plate_{end}", T[f"end_plate_{end}"]), (f"bearing608_{end}", T[f"bearing608_{end}"])]
        return j, hits(up(pl, x=s * d), moving(0.0) + [("crankcase", T["crankcase"]), ("valley_beam", T["valley_beam"])], skip=(("bearing608", "shaft"),))
    if what == "bank":
        b, phi, d = arg
        y, z = pose.polar(d, C.bank_angle(b))
        return j, hits(up([(f"bank_{b}", T[f"bank_{b}"])], y=y, z=z), moving(phi) + [(k, T[k]) for k in ("crankcase", "valley_beam", "end_plate_front", "end_plate_rear")])
    if what == "rail":
        c, d = arg
        b = C.cyl_bank(c)
        y, z = pose.polar(d, C.bank_angle(b))
        return j, hits(up([(f"rail_{c}", T[f"rail_{c}"])], y=y, z=z), moving(30.0) + [(k, T[k]) for k in ("crankcase", f"bank_{b}")])
    if what == "head":
        b, d = arg
        y, z = pose.polar(d, C.bank_angle(b))
        return j, hits(up([(f"head_{b}", T[f"head_{b}"])], y=y, z=z), moving(30.0) + [(f"bank_{b}", T[f"bank_{b}"])])
    if what == "turn":
        m = moving(arg)
        sta = list(T.items())
        h = hits(m, sta, skip=(("shaft", "bearing608"),))
        near = {}
        for n1, a in m:
            for n2, b in sta:
                if n1.startswith("shaft") and n2.startswith("bearing") or n1.startswith("bush") and n2.startswith("rail"):
                    continue
                if not ML.boxes_apart(a, b, 2.5):
                    g = a.min_gap(b, 2.5)
                    k = (n1.split("_")[0], n2.split("_")[0] if not n2.startswith(("end_plate", "valley")) else n2[:9])
                    if g < near.get(k, (9,))[0]:
                        near[k] = (round(float(g), 2), arg, n1, n2)
        return j, (h, near)


def main():
    jobs = [("lower", float(d)) for d in range(0, 100, 10)]
    jobs += [("beam", (phi, float(d))) for phi in (0.0, 45.0) for d in range(0, 231, 15)]
    jobs += [("plate", (e, float(d))) for e in ("front", "rear") for d in (0, 1, 2, 4, 6, 10, 20, 40, 60)]
    jobs += [("bank", (b, phi, float(d))) for b in "AB" for phi in (0.0, 30.0, 60.0) for d in range(0, 101, 10)]
    jobs += [("rail", (c, float(d))) for c in (1, 2, 7, 8) for d in (0, 10, 20, 35, 50)]
    jobs += [("head", (b, float(d))) for b in "AB" for d in (0, 1, 3, 8)]
    jobs += [("turn", float(p)) for p in range(0, 360, 20)]
    with cf.ProcessPoolExecutor(min(8, os.cpu_count()), mp_context=mp.get_context("spawn"), initializer=_init) as ex:
        res = list(ex.map(job, jobs, chunksize=2))
    bad = 0
    for w in ("lower", "beam", "plate", "bank", "rail", "head", "turn"):
        r = [(j[1], (v[0] if w == "turn" else v)) for j, v in res if j[0] == w]
        f = [(a, x) for a, x in r if x]
        bad += len(f)
        print(f"{w:6s} {len(r):3d} positions: {'CLEAR' if not f else ''}")
        for a, x in f[:12]:
            print("   ", a, x[:4])
    near = {}
    for j, v in res:
        if j[0] == "turn":
            for k, g in v[1].items():
                if k not in near or g[0] < near[k][0]:
                    near[k] = g
    for k, g in sorted(near.items(), key=lambda t: t[1][0]):
        print(f"  {k[0]} / {k[1]}: {g[0]} mm at {g[1]:.0f} deg ({g[2]}, {g[3]})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
