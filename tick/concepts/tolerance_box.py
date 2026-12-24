"""Concept B: does one press still give exactly one tick when the pawl prints up to 0.3 mm out of place?"""
from multiprocessing import Pool

from params import B

NOM = B.PAWL


def case(d):
    import calibre_sim as C
    B.PAWL = (NOM[0] + d[0], NOM[1] + d[1])
    out = []
    for m in ("SOFT", "HARD"):
        r, lf = C.press(m, 81)
        out.append((round(-r[-1, 2] / (360 / B.N), 2), round(float(r[:81, 1].max()), 2), round(100 * lf["eps_finger"], 2)))
    return d, out


if __name__ == "__main__":
    with Pool(4) as p:
        res = p.map(case, [(x, y) for x in (-0.3, 0, 0.3) for y in (-0.3, 0, 0.3)])
    print("pawl error x, y  | SOFT ticks, peak N, finger strain % | HARD ticks, peak N, finger strain %")
    for d, o in res:
        print(f"{d[0]:+.1f}, {d[1]:+.1f} |", *o)
    print("exactly one tick in", sum(all(v[0] == 1.0 for v in o) for _, o in res), "of", len(res), "cases")
