"""Small strength calculator for printed parts: voxel finite elements in plain scipy (no extra software).

    import voxfem as F
    m = F.Model("parts/print/09U_rod.stl", h=0.5, mat="ASA")
    m.fix(lambda p: p[:, 2] < 1)                       # hold every node where this is true
    m.push(lambda p: p[:, 2] > 60, (0, 0, -25))        # 25 N spread over these nodes
    r = m.solve(layer="x")                             # layer = print direction (the weak direction)
    print(r.text())

    python3.13 v2/tools/voxfem.py                      # self-test against the textbook beam formula

A part becomes little cubes (h mm). Good for "is this 5 times too weak or 5 times strong enough", not
for the last 20 %: cubes make stair-step edges, so the single worst cube is ignored (99.5th percentile).
Solid plastic is assumed. A print with 4 walls and 25 to 40 % infill is weaker inside; thin parts like
the rod are all wall. Strength numbers are cautious textbook values for printed plastic.
"""
import os
import sys

import numpy as np
import scipy.sparse as sp
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# material: stiffness E (MPa), nu, strength along the layers, strength across the layers (MPa), long-term share
MAT = {
    "PLA": dict(E=3000.0, nu=0.35, s_in=45.0, s_z=25.0, creep=0.35),
    "PETG": dict(E=1900.0, nu=0.38, s_in=42.0, s_z=22.0, creep=0.35),
    "ASA": dict(E=2000.0, nu=0.38, s_in=36.0, s_z=18.0, creep=0.35),
}


def _hex_K(h, E, nu):
    """Stiffness of one cube and the strain matrix at its centre."""
    lam, mu = E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu))
    D = np.zeros((6, 6))
    D[:3, :3] = lam
    D[np.arange(3), np.arange(3)] += 2 * mu
    D[np.arange(3, 6), np.arange(3, 6)] = mu
    corners = np.array([[i, j, k] for k in (0, 1) for j in (0, 1) for i in (0, 1)]) * 2.0 - 1.0

    def B(xi):
        dN = np.array([[c[a] * np.prod([1 + c[b] * xi[b] for b in range(3) if b != a]) / 8.0 for a in range(3)] for c in corners]) * (2.0 / h)
        b = np.zeros((6, 24))
        for n, (x, y, z) in enumerate(dN):
            b[0, 3 * n], b[1, 3 * n + 1], b[2, 3 * n + 2] = x, y, z
            b[3, 3 * n], b[3, 3 * n + 1] = y, x
            b[4, 3 * n + 1], b[4, 3 * n + 2] = z, y
            b[5, 3 * n], b[5, 3 * n + 2] = z, x
        return b
    g = 1 / np.sqrt(3)
    K = sum(B((a, b, c)).T @ D @ B((a, b, c)) for a in (-g, g) for b in (-g, g) for c in (-g, g)) * (h / 2) ** 3
    return K, D @ B((0, 0, 0))


class Result:
    def __init__(self, model, u, stress, layer):
        self.model, self.u, self.stress = model, u, stress
        s = stress
        self.vm = np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3 * (s[:, 3:] ** 2).sum(1))
        i = "xyz".index(layer)
        self.peel = np.maximum(s[:, i], 0.0)                                   # pulling the layers apart
        self.max_move = float(np.linalg.norm(u, axis=1).max())
        m = model.mat
        self.vm_p, self.peel_p = float(np.percentile(self.vm, 99.5)), float(np.percentile(self.peel, 99.5))
        self.sf_in, self.sf_z = m["s_in"] / max(self.vm_p, 1e-9), m["s_z"] / max(self.peel_p, 1e-9)
        self.sf = min(self.sf_in, self.sf_z)

    def worst(self):
        c = self.model.centres[int(np.argmax(np.maximum(self.vm / self.model.mat["s_in"], self.peel / self.model.mat["s_z"])))]
        return tuple(round(float(v), 1) for v in c)

    def text(self):
        return (f"{len(self.vm)} cubes of {self.model.h} mm, moves {self.max_move:.3f} mm, stress {self.vm_p:.1f} MPa (limit {self.model.mat['s_in']:.0f}), "
                f"across layers {self.peel_p:.1f} MPa (limit {self.model.mat['s_z']:.0f}), SAFETY FACTOR {self.sf:.1f}, worst near {self.worst()}")


class Model:
    def __init__(self, mesh, h=0.5, mat="ASA", keep=None):
        """mesh: STL path or trimesh. keep(points) -> bool: use only part of it (for a local, finer look)."""
        m = trimesh.load(mesh, force="mesh") if isinstance(mesh, str) else mesh
        self.h, self.mat = float(h), MAT[mat]
        lo, hi = m.bounds
        lo = lo - 0.001 * h
        n = np.maximum(1, np.ceil((hi - lo) / h).astype(int))
        self.lo, self.n = lo, n
        fill = _voxels(m, lo, n, h)
        idx = np.argwhere(fill)
        cen = lo + (idx + 0.5) * h
        if keep is not None:
            k = keep(cen)
            idx, cen = idx[k], cen[k]
        self.centres = cen
        N = n + 1
        off = np.array([[i, j, k] for k in (0, 1) for j in (0, 1) for i in (0, 1)])
        nodes = (idx[:, None, :] + off[None]).reshape(-1, 3)
        flat = nodes[:, 0] + N[0] * (nodes[:, 1] + N[1] * nodes[:, 2])
        uq, inv = np.unique(flat, return_inverse=True)
        self.conn = inv.reshape(-1, 8)
        ijk = np.c_[uq % N[0], (uq // N[0]) % N[1], uq // (N[0] * N[1])]
        self.points = lo + ijk * h
        self.fixed = np.zeros((len(uq), 3), bool)
        self.f = np.zeros((len(uq), 3))

    def _pick(self, where):
        k = where(self.points)
        if not k.any():
            raise ValueError("no nodes there")
        return k

    def fix(self, where, axes="xyz"):
        k = self._pick(where)
        for a in axes:
            self.fixed[k, "xyz".index(a)] = True
        return self

    def push(self, where, force):
        k = self._pick(where)
        self.f[k] += np.asarray(force, float) / k.sum()
        return self

    def twist_x(self, where, moment, y=0.0, z=0.0):
        """Moment (N mm) about an axis along X through (y, z), as small forces on these nodes."""
        k = self._pick(where)
        r = self.points[k][:, 1:] - (y, z)
        s = moment / (r ** 2).sum()
        self.f[k, 1] += -s * r[:, 1]
        self.f[k, 2] += s * r[:, 0]
        return self

    def solve(self, layer="z", tol=1e-6, itmax=20000):
        K, DB = _hex_K(self.h, self.mat["E"], self.mat["nu"])
        dof = (self.conn[:, :, None] * 3 + np.arange(3)[None, None]).reshape(len(self.conn), 24)
        nd = self.points.shape[0] * 3
        rows, cols = np.repeat(dof, 24, axis=1).ravel(), np.tile(dof, (1, 24)).ravel()
        A = sp.csr_matrix((np.tile(K.ravel(), len(dof)), (rows, cols)), shape=(nd, nd))
        free = ~self.fixed.ravel()
        # loose islands (cubes joined to nothing that is held) would make the system singular
        nc, lab = sp.csgraph.connected_components(A, directed=False)
        held = np.zeros(nc, bool)
        held[lab[~free]] = True
        free &= held[lab]
        A = A[free][:, free]
        b = self.f.ravel()[free]
        d = 1.0 / A.diagonal()
        x = np.zeros_like(b)
        r = b - A @ x
        z = d * r
        p = z.copy()
        rz = r @ z
        b0 = np.linalg.norm(b) or 1.0
        for it in range(itmax):
            q = A @ p
            a = rz / (p @ q)
            x += a * p
            r -= a * q
            if np.linalg.norm(r) < tol * b0:
                break
            z = d * r
            rz2 = r @ z
            p = z + (rz2 / rz) * p
            rz = rz2
        else:
            raise RuntimeError("did not converge")
        u = np.zeros(nd)
        u[free] = x
        s = u[dof] @ DB.T
        return Result(self, u.reshape(-1, 3), s, layer)


def _voxels(m, lo, n, h):
    """True for every cube whose centre is inside the mesh: slice by slice with shapely-free scan lines (rays along X)."""
    ys, zs = lo[1] + (np.arange(n[1]) + 0.5) * h, lo[2] + (np.arange(n[2]) + 0.5) * h
    tri = m.triangles
    fill = np.zeros(tuple(n), bool)
    eps = 1e-7
    ymin, ymax = tri[:, :, 1].min(1), tri[:, :, 1].max(1)
    zmin, zmax = tri[:, :, 2].min(1), tri[:, :, 2].max(1)
    cross = [[[] for _ in range(n[2])] for _ in range(n[1])]
    j0, j1 = np.searchsorted(ys, ymin - eps), np.searchsorted(ys, ymax + eps)
    k0, k1 = np.searchsorted(zs, zmin - eps), np.searchsorted(zs, zmax + eps)
    for t in range(len(tri)):
        if j0[t] >= j1[t] or k0[t] >= k1[t]:
            continue
        a, b, c = tri[t]
        det = (b[1] - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (b[2] - a[2])
        if abs(det) < 1e-12:
            continue
        Y, Z = np.meshgrid(ys[j0[t]:j1[t]] + 1.23e-6, zs[k0[t]:k1[t]] + 0.77e-6, indexing="ij")
        u = ((Y - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (Z - a[2])) / det
        v = ((b[1] - a[1]) * (Z - a[2]) - (Y - a[1]) * (b[2] - a[2])) / det
        hit = (u >= 0) & (v >= 0) & (u + v <= 1)
        if hit.any():
            X = a[0] + u * (b[0] - a[0]) + v * (c[0] - a[0])
            for jj, kk in np.argwhere(hit):
                cross[j0[t] + jj][k0[t] + kk].append((X[jj, kk], np.sign(det)))
    xs = lo[0] + (np.arange(n[0]) + 0.5) * h
    for j in range(n[1]):
        for k in range(n[2]):
            L = cross[j][k]
            if len(L) < 2:
                continue
            L.sort()
            x = np.array([q[0] for q in L])
            x = x[np.r_[True, np.diff(x) > 1e-6]] if len(x) % 2 else x
            for i in range(0, len(x) - 1, 2):
                fill[(xs > x[i]) & (xs < x[i + 1]), j, k] = True
    return fill


def selftest():
    """Cantilever 60 x 8 x 6 mm, 20 N at the end: deflection F L^3 / 3 E I, stress F L / Z."""
    L, b, t, F = 60.0, 8.0, 6.0, 20.0
    beam = trimesh.creation.box((L, b, t))
    beam.apply_translation((L / 2, 0, 0))
    ok = True
    for h in (1.0, 0.75):
        m = Model(beam, h=h, mat="ASA").fix(lambda p: p[:, 0] < 0.01).push(lambda p: p[:, 0] > L - 0.3, (0, 0, -F))
        r = m.solve(layer="z")
        I = b * t ** 3 / 12
        want = F * L ** 3 / (3 * MAT["ASA"]["E"] * I)
        smax = F * L / (I / (t / 2))
        got_s = np.percentile(np.abs(r.stress[:, 0]), 99.5)
        ok &= abs(r.max_move / want - 1) < 0.12
        print(f"h {h}: bends {r.max_move:.3f} mm (textbook {want:.3f}), stress {got_s:.1f} MPa (textbook surface {smax:.1f}, first cube centre {smax * (1 - h / t):.1f})")
    print("SELF-TEST", "ok" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
