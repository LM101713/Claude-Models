"""How often does a rod arrive with its lip over the bearing? Free play: rod between the bosses +-0.37, rail foot +-0.06, bearing place error of the crank designer"""
import numpy as np
r = np.random.default_rng(1); n = 400000
rod = r.uniform(-0.37, 0.37, n) + r.uniform(-0.06, 0.06, n)            # rod towards +X, against the bore's nominal x
for bank, way, sd in (("B (front rods, number side to the front)", +1, 0.05), ("A (rear rods, number side to the rear)", -1, 0.08)):
    brg = 0.075 + r.normal(0, sd, n)                                     # bearings sit 0.05 to 0.10 forward of drawn, +-0.09 (rod 1) to +-0.19 (rod 8) at 2 sigma
    dx = way * (rod - brg)                                               # shift towards the number side, against the bearing
    print(f"bank {bank}: lip touches the ring at all (dx > 0.04): {100 * (dx > .04).mean():.0f} %;  only rounded edge of the ring in the way (0.04..0.22): {100 * ((dx > .04) & (dx < .22)).mean():.0f} %;  lip flat on top of the ring (dx > 0.22): {100 * (dx > .22).mean():.0f} %")
