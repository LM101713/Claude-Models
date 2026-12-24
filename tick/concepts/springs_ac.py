"""Hand-calculation level spring checks for concepts A (HALO) and C (GATE), same strain budget as B."""
from params import E_PLA, life_cycles, life_strain

I = lambda w, t: w * t ** 3 / 12


def guided(L, t, w, d, n=1):          # both ends held parallel
    return 3 * t * d / L ** 2, n * 12 * E_PLA * I(w, t) / L ** 3 * d


def cantilever(L, t, w, d, n=1):
    return 1.5 * t * d / L ** 2, n * 3 * E_PLA * I(w, t) / L ** 3 * d


def clamped(L, t, w, d, n=1):         # both ends fixed, load in the middle
    return 12 * t * d / L ** 2, n * 192 * E_PLA * I(w, t) / L ** 3 * d


rows = [
    ("A  button spiral, 2 arms x 45 mm, 1.2 thick, 2.2 stroke", *guided(45, 1.2, 3.0, 2.2, 2)),
    ("A  same spiral printed one 0.2 layer thicker (1.4)", *guided(45, 1.4, 3.0, 2.2, 2)),
    ("A  ring detent leaf, 21 mm, 1.0 thick, 0.55 lift, 2 leaves", *cantilever(21, 1.0, 6.0, 0.55, 2)),
    ("C  one-piece flexing track wall, 28 mm, 0.5 lift", *clamped(28, 1.0, 4.4, 0.5, 2)),
    ("C  track wall slit into 12 mm fingers, 0.8 thick, 0.5 lift", *cantilever(12, 0.8, 4.4, 0.5, 2)),
]
print("published PLA design curve, allowable peak strain %:",
      {f"{n:.0e}": round(100 * life_strain(n), 2) for n in (1e3, 1e4, 1e5, 1e6)})
for n, e, F in rows:
    print(f"{n:62s} strain {100 * e:5.2f} %   force {F:5.2f} N   design-curve life {life_cycles(e):10,.0f} cycles")
for e in (0.0067, 0.0080, 0.0042, 0.0035):
    print(f"strain {100 * e:.2f} % -> {life_cycles(e):,.0f} cycles")
