import numpy as np, chain as K
def show(lab, **kw):
    print(lab)
    for n, sb in (("uncorrected 0.3-0.7 %", (.003, .007)), ("half corrected 0.15-0.35 %", (.0015, .0035)), ("corrected, 0.15 % short", (.0015, .0015)), ("corrected, +-0.15 %", (-.0015, .0015)), ("corrected, 0.15 % long", (-.0015, -.0015))):
        fl, e = K.run("", sb, (0, .003), quiet=True, **kw)
        q = np.percentile(fl, [2.5, 50, 97.5])
        print(f"   {n:28s} end play {q[1]:+.2f} ({q[0]:+.2f}..{q[2]:+.2f}), crank stuck in {100*(fl<0.03).mean():5.1f} % | rod 1 {e[:,0].mean():+.2f}, rod 8 {e[:,7].mean():+.2f} mm off its piston; a rod past the 0.37 gap in {100*(np.abs(e)>.37).any(1).mean():.0f} % of engines, past 0.60 in {100*(np.abs(e)>.6).any(1).mean():.0f} %")
show("NOW: shoulders 12.25 / 11.65 (0.6 play drawn)")
show("FIX A: rear shoulder 11.05 (0.6 shorter)", rear_short=0.6)
show("FIX B: front 12.15, rear 10.95 (both also take the 0.1 thicker bearing lip)", front_long=-0.1, rear_short=0.7)
