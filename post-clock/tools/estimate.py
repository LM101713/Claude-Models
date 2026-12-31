"""Grams per colour, plate hours, material cost, tipping angle. Reads slice_estimate.json."""
import json
from common import *
E = json.load(open(HERE + "/models/slice_estimate.json"))
g = {}
for n in names(): g[colour(n)] = g.get(colour(n), 0) + E[n]["grams"]
print("grams by colour (all hands, fit test included):", {k: round(v, 1) for k, v in g.items()}, "total", round(sum(g.values()), 1))
asm, info = assembly(); M = []; 
for n, T_ in asm.items():
    m = load(n); m.apply_transform(T_); M.append((E[n]["grams"], *m.center_mass))
KIT = (65, 0, -10, info["dial_centre"])       # quartz movement + AA cell, assumed 65 g
def tip(extra):
    a = np.array(M + [KIT] + extra); w = a[:, 0].sum(); c = (a[:, :1] * a[:, 1:]).sum(0) / w
    return round(w), c.round(1), round(float(np.degrees(np.arctan2(P.BASE_R - 0.6 - np.hypot(c[0], c[1]), c[2]))), 1)
r0 = P.PLUG_R - 1.4; h = 33.4; V = np.pi * h / 3 * (r0**2 + r0 * (r0 - h) + (r0 - h) ** 2) / 1000
zc = P.PLUG_T + 0.2 + h * (r0**2 + 2 * r0 * (r0 - h) + 3 * (r0 - h) ** 2) / (4 * (r0**2 + r0 * (r0 - h) + (r0 - h) ** 2))
print(f"ballast pocket {V:.0f} cm3")
res = {}
for lab, w in (("empty", 0), ("dry sand 1.6 g/cm3", 1.6 * V), ("250 g of steel or coins", 250)):
    t = tip([(w, 0, 0, zc)] if w else []); res[lab] = dict(total_g=t[0], centre_height=float(t[1][2]), tip_angle_deg=t[2]); print(lab, t)
json.dump(dict(grams={k: round(v, 1) for k, v in g.items()}, ballast_cm3=round(float(V)), stability=res), open(HERE + "/models/estimate.json", "w"), indent=1)
