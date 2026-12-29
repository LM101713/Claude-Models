"""Random engines, with the warp model's opening of V, legs and seats as an uncertain factor w (0 = none, 1 = model, up to 1.6)."""
import numpy as np, math, sys
import catch as K
rng = np.random.default_rng(3); N = int(sys.argv[1]) if len(sys.argv) > 1 else 1200
KCR = 84.0
RV, RL = K.RR[K.RR[:, 2] > 37.0], K.RR[K.RR[:, 2] <= 37.0]
def cap_gap(sw, sy, zc, yc, r, up, dr, yoff):
    a = np.radians(np.linspace(-62.6, 62.6, 61)); R0 = (17.4 + dr) * (1 - sy) - sw; c = (32.0 - up) * (1 - sy)
    return np.hypot(yoff + R0 * np.sin(a) - yc, c - R0 * np.cos(a) - zc).min() - r
TURN = True
def run(label, rib_open=0.0, cap_down=0.0, cap_dr=0.0, strip=0.40, tmax=2.0, wr=(0.0, 1.6), swm=(0, .08), force=True):
    A = {k: [] for k in "need rib cap both turn thin off".split()}
    for _ in range(N):
        sz, sy = rng.uniform(.0005, .003), np.clip(rng.normal(0, .0007), -.0015, .0015)
        sw = rng.uniform(*swm); r = 17.0 * (1 - sy) + rng.uniform(0, .05); w = rng.uniform(*wr); bead = rng.uniform(-.03, .04)
        tir = 9
        while tir > 0.2 * tmax: tir = 0.22 * math.exp(rng.normal(0, .55))
        e = tir / 2; t = strip + rng.normal(0, .02)
        lo = K.seat_low(sw, sy, sz) - 0.12 * w
        yc = rng.normal(0, .04)
        ph = rng.uniform(0, 2 * math.pi)
        fv = lambda z: K.dist(RV, sw, sy, sz, yc, z) + rib_open + .11 * w + bead - r
        fl = lambda z: K.dist(RL, sw, sy, sz, yc, z) + rib_open + .30 * w - r
        a, b = lo - 1.2, lo + 0.6
        for _ in range(20):
            m = (a + b) / 2
            a, b = (m, b) if fv(m) - (e if TURN else e * math.cos(ph)) > t else (a, m)
        need = lo - a
        z = lo if need >= 0 else min(lo + rng.uniform(0, .25), a)
        # the cap hangs on the floor's middle: the model puts the floor's middle 0.04 w below the seats' line (dz -0.09 against +0.10, arcs' centre -0.05)
        A["need"].append(need); v = min(fv(z), fl(z)); c = cap_gap(sw, sy, z + .05 * w, yc, r, cap_down, cap_dr, rng.uniform(-.12, .12))
        A["rib"].append(v); A["cap"].append(c); A["both"].append(min(v, c)); A["turn"].append(min(v, c) - e); A["thin"].append(c - e * math.cos(rng.uniform(-math.pi / 4, math.pi / 4)) > 0.23); A["off"].append(cap_gap(sw, sy, z + .05 * w, yc, r, cap_down, cap_dr, rng.uniform(-.5, .5)) - e <= 0)
    A = {k: np.array(v) for k, v in A.items()}; q = lambda a: " / ".join(f"{x:+.2f}" for x in np.percentile(a, [5, 50, 95])); F = np.maximum(A["need"], 0) * KCR
    print(f"{label}\n   strip {strip}: crank's middle would have to sit {q(A['need'])} mm lower than the seated plates allow; fits {100*(A['need']<=0).mean():.0f} %, over 14 N in {100*(F>14).mean():.0f} %"
          f"\n   standing: rib {q(A['rib'])}, cap {q(A['cap'])}; both 0.25 or more in {100*(A['both']>=.25).mean():.0f} %"
          f"\n   turning: smallest {q(A['turn'])}; rubs in {100*(A['turn']<=0).mean():.0f} %, under 0.1 in {100*(A['turn']<.1).mean():.0f} %; thin end goes in on both sides at 4 places in {100*A['thin'].mean():.0f} %; cap put on without setting it in the middle: touches in {100*A['off'].mean():.0f} %", flush=True)
if __name__ == "__main__":
    run("as drawn, 1 tooth, strip stays in while the crank turns", tmax=1)
    run("the same, walls do not spread", tmax=1, wr=(0, 1e-9))
    run("the same, walls spread as the model", tmax=1, wr=(1, 1.0001))
    run("rib and cap 17.55, 1 tooth", .15, 0, .15, tmax=1)
    run("rib and cap 17.55, 1 tooth, no spreading", .15, 0, .15, tmax=1, wr=(0, 1e-9))
    run("rib and cap 17.60, 1 tooth", .20, 0, .20, tmax=1)
    run("rib and cap 17.60, 1 tooth, no spreading", .20, 0, .20, tmax=1, wr=(0, 1e-9))
