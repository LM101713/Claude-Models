from chain3 import *
import numpy as np, sys
N=1000; g=np.random.default_rng(11)
def row(lab,**k):
    t,f,l=run(verbose=False,N=N,**k); print(f"{lab:66s} can touch {100*t.mean():4.1f} % of pistons, {100*t.any(1).mean():3.0f} % of engines | rod always leans {100*f.mean():4.1f} % / {100*f.any(1).mean():3.0f} % of engines | gap left median {np.median(l):.2f}, 1 in 100 {np.percentile(l,1):+.2f}",flush=True)
row('piston 44.0 (before)',seatfree=.02)
row('piston 43.0 as built now',seatfree=.02,piston_d=43.0)
u=lambda a:g.uniform(-a,a,(N,1))
row('43.0, block 216.2..216.8 and crank 218.3 +-0.3, anywhere inside',seatfree=.02,piston_d=43.0,scale=.0003,sysx=u(.00139),sysz=u(.00139))
row('43.0, both at the edge of the pass marks, opposite ways',seatfree=.02,piston_d=43.0,scale=.0003,sysx=.00139,sysz=-.00139)
row('43.0, block uncorrected 0.5 % short (gauge skipped)',seatfree=.02,piston_d=43.0,sysx=-.005)
row('43.0, crank pushed 1.2 mm to the rear (front 608 slid)',seatfree=.02,piston_d=43.0,shim=-1.2)
row('43.0, crank pushed 0.6 mm to the rear (old float)',seatfree=.02,piston_d=43.0,shim=-0.6)
