"""Largest straight pin that passes a hole in the part AS PRINTED: every layer = mesh cut at mid height, straight up for one layer.
swell: plastic spreads this much sideways (0.05 per side = 'holes come out 0.1 small')."""
import sys, math, numpy as np, trimesh, shapely
sys.dont_write_bytecode = True
ROOT = "/home/user/Claude-Models/v10-engine"
sys.path[:0] = [ROOT, ROOT + "/tools", ROOT + "/cad"]
import hunt_fits as HF
from shapely.geometry import Point, box as sbox
from shapely import affinity
from scipy.optimize import minimize
class Part:
    def __init__(self, path, h, first=0.2):
        m = trimesh.load(path, force="mesh"); m.merge_vertices()
        self.off = m.bounds[0].copy()
        self.M, self.h, self.first, self.H, self.cache = HF.mani(m), h, first, m.bounds[1][2], {}
    def layer(self, k):
        a = 0.0 if k == 0 else self.first + (k - 1) * self.h
        b = self.first + k * self.h
        return a, b
    def poly(self, k, b, sw):
        key = (k, tuple(np.round(b, 2)), sw)
        if key not in self.cache:
            z0, z1 = self.layer(k)
            g = HF.cut(self.M, (z0 + z1) / 2).intersection(sbox(*b)) if (z0 + z1) / 2 < self.H else shapely.Polygon()
            self.cache[key] = g.buffer(sw, quad_segs=4) if sw else g
        return self.cache[key]
    def k_of(self, z): return 0 if z < self.first else 1 + int((z - self.first) // self.h)
    def slanted(self, p, d, t0, t1, sw=0.0, reach=9.0, x=(0, 0, 0, 0), levels=2):
        """free radius along the axis p + t d (t0..t1), axis shifted/leaned by x (two ends, two directions)"""
        d = np.asarray(d, float) / np.linalg.norm(d)
        u = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0]); u = u - d * (u @ d); u /= np.linalg.norm(u); v = np.cross(d, u)
        a = np.asarray(p) + d * t0 + u * x[0] + v * x[1]; b = np.asarray(p) + d * t1 + u * x[2] + v * x[3]
        q = (b - a) / np.linalg.norm(b - a)
        hd = np.hypot(q[0], q[1]); ang = math.degrees(math.atan2(q[1], q[0]))
        zlo, zhi = sorted((a[2], b[2]))
        r = 99.0
        c0 = (np.asarray(p) + d * (t0 + t1) / 2)
        bx = (c0[0] - reach, c0[1] - reach, c0[0] + reach, c0[1] + reach)
        L, m = np.linalg.norm(b - a), 3.5 * hd
        for k in range(self.k_of(max(0.0, zlo - m)), self.k_of(zhi + m) + 1):
            g = self.poly(k, bx, sw)
            if g.is_empty: continue
            za, zb = self.layer(k)
            for z in (za + 1e-4, zb - 1e-4):
                tc = (z - a[2]) / q[2]                       # along the pin, 0..L
                c = a + q * tc
                if hd < 1e-6:
                    if 0 <= tc <= L: r = min(r, g.distance(Point(c[0], c[1])))
                    continue
                w = affinity.rotate(g, -ang, origin=(c[0], c[1]))
                w = w.intersection(sbox(c[0] + (0 - tc) / hd, c[1] - 99, c[0] + (L - tc) / hd, c[1] + 99))
                if w.is_empty: continue
                w = affinity.scale(w, xfact=abs(q[2]), yfact=1.0, origin=(c[0], c[1]))
                r = min(r, w.distance(Point(c[0], c[1])))
        return r
    def lying(self, p, axis, t0, t1, sw=0.0, reach=6.0, dy=0.0, dz=0.0):
        """axis horizontal (unit x or y); p a point on it; shifted by dy (sideways), dz (up)"""
        i = 0 if abs(axis[0]) > 0.9 else 1
        o = 1 - i
        s0, s1 = sorted((p[i] + axis[i] * t0, p[i] + axis[i] * t1))
        c, z = p[o] + dy, p[2] + dz
        bx = [0, 0, 0, 0]; bx[i], bx[i + 2], bx[o], bx[o + 2] = s0, s1, c - reach, c + reach
        r = 99.0
        for k in range(self.k_of(max(0, z - reach)), self.k_of(z + reach) + 1):
            g = self.poly(k, bx, sw)
            if g.is_empty: continue
            za, zb = self.layer(k)
            near = 0.0 if za <= z <= zb else min(abs(za - z), abs(zb - z))
            line = shapely.LineString([(s0, c), (s1, c)]) if i == 0 else shapely.LineString([(c, s0), (c, s1)])
            r = min(r, math.hypot(g.distance(line), near))
        return r
def best(f, n, span=0.35):
    x0 = np.zeros(n)
    b = (f(x0), x0)
    for s in (0.05, 0.15):
        res = minimize(lambda x: -f(x), b[1], method="Nelder-Mead", options=dict(maxiter=60 * n, initial_simplex=np.vstack([b[1]] + [b[1] + s * e for e in np.eye(n)]), xatol=1e-3, fatol=1e-3))
        if -res.fun > b[0]: b = (-res.fun, res.x)
    return b
