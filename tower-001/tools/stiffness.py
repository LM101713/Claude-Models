#!/usr/bin/env python3
"""
Comparative stiffness check for TOWER 001 modules: a voxel finite-element model, run on the
exported STL with the same load cases for every version.

    python tools/stiffness.py models/stl/T001_M1_spool_module.stl [more.stl ...] [--json out.json]

What it is, and what it is not
------------------------------
* Linear elastic, small displacement, 1 mm cubic 8-node elements (voxels).
* "As printed" approximation: the outer 1 mm skin of every member (and 2 mm at top and
  bottom faces) is solid PLA; the interior is 10 % of that stiffness, standing in for 15 %
  sparse infill. Thin walls (<= 2 mm) are therefore solid, thick members (pillars, beams) are
  shell + weak core, as the slicer prints them.
* E = 2400 MPa, nu = 0.35 (PLA, assumed). Layer anisotropy is not modelled.
* Use it to compare versions under identical loads. Absolute numbers are estimates: a 1 mm
  grid is coarse for 2 mm walls, and the real part also depends on print quality.

Load cases (module on its own, the four pillar bottoms held as if seated on the module below)
------------------------------------------------------------------------------------------
* rack_x / rack_y : 10 N sideways / front-to-back, shared by the four pillar tops (keys).
                    Reported as racking stiffness, N per mm of pillar-top movement.
* floor           : a full 1.25 kg spool (12.3 N) spread over the floor top inside the
                    200 mm spool footprint, centred where it sits on the lips. Reported as the
                    mean and worst sag of the loaded floor.
* post_x          : 2.7 N pushing one detent post inward (the force a single-sided click arm
                    puts on it). Reported as post stiffness, N/mm.
* pillar_top_y    : 10 N pulling one front pillar top forward (a hand on the tower).

Stacked cases (the module above modelled as a rigid floor locked onto this one)
---------------------------------------------------------------------------------
* rack_x_stacked / rack_y_stacked : the four pillar tops are moved together, without
                    rotating, as the floor of the module above would move them, and the two posts
                    follow sideways (the fork above captures them in x). Reported as the force per
                    mm of movement. This is an UPPER bound: the real floor above is not rigid and
                    the key joint has play. The free cases above are the lower bound.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import shapely
import trimesh
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tower001 as tw  # noqa: E402

E_PLA, NU = 2400.0, 0.35
CORE = 0.10


def hex8_unit(nu):
    """Stiffness of a unit cube, E = 1, full 2x2x2 Gauss. DOF order: node-major (ux, uy, uz)."""
    C = np.zeros((6, 6))
    lam, mu = nu / ((1 + nu) * (1 - 2 * nu)), 1 / (2 * (1 + nu))
    C[:3, :3] = lam
    C[np.arange(3), np.arange(3)] += 2 * mu
    C[3:, 3:] = np.eye(3) * mu
    corners = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
                        [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
    K = np.zeros((24, 24))
    g = [0.5 - 0.5 / math.sqrt(3), 0.5 + 0.5 / math.sqrt(3)]
    for xi in g:
        for et in g:
            for ze in g:
                dN = np.zeros((8, 3))
                for a, (cx, cy, cz) in enumerate(corners):
                    fx = (xi if cx else 1 - xi)
                    fy = (et if cy else 1 - et)
                    fz = (ze if cz else 1 - ze)
                    sx, sy, sz = (1 if cx else -1), (1 if cy else -1), (1 if cz else -1)
                    dN[a] = [sx * fy * fz, fx * sy * fz, fx * fy * sz]
                B = np.zeros((6, 24))
                for a in range(8):
                    B[0, 3 * a] = dN[a, 0]
                    B[1, 3 * a + 1] = dN[a, 1]
                    B[2, 3 * a + 2] = dN[a, 2]
                    B[3, 3 * a] = dN[a, 1]
                    B[3, 3 * a + 1] = dN[a, 0]
                    B[4, 3 * a + 1] = dN[a, 2]
                    B[4, 3 * a + 2] = dN[a, 1]
                    B[5, 3 * a] = dN[a, 2]
                    B[5, 3 * a + 2] = dN[a, 0]
                K += B.T @ C @ B / 8.0
    return K, corners.astype(int)


def voxelize(mesh, h):
    # x and y are offset by h/4 so faces on whole and half millimetres never fall on a voxel
    # centre (a 2 mm wall then gets exactly two voxels); z stays aligned so the bed (z = 0),
    # the floor top and the pillar tops are node planes
    lo = np.floor(mesh.bounds[0] / h) * h - h + np.array([0.25, 0.25, 0.0]) * h
    hi = np.ceil(mesh.bounds[1] / h) * h + h
    n = np.round((hi - lo) / h).astype(int)
    xc = lo[0] + (np.arange(n[0]) + 0.5) * h
    yc = lo[1] + (np.arange(n[1]) + 0.5) * h
    X, Y = np.meshgrid(xc, yc, indexing="ij")
    vox = np.zeros(n, bool)
    for k in range(n[2]):
        z = lo[2] + (k + 0.5) * h
        sec = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
        if sec is None:
            continue
        planar, T = sec.to_2D()
        polys = planar.polygons_full
        if not polys:
            continue
        geo = shapely.unary_union(polys)
        # to_2D maps 3D -> 2D with transform T (2D->3D); bring the polygon back to world x, y
        pts = np.c_[X.ravel(), Y.ravel(), np.full(X.size, z), np.ones(X.size)]
        loc = (np.linalg.inv(T) @ pts.T).T[:, :2]
        vox[:, :, k] = shapely.contains_xy(geo, loc[:, 0], loc[:, 1]).reshape(X.shape)
    return vox, lo, h


class Model:
    def __init__(self, stl, h=1.0, log=print):
        t0 = time.time()
        mesh = trimesh.load(stl)
        self.vox, self.lo, self.h = voxelize(mesh, h)
        v = self.vox
        # skin: solid; core (>= 1 voxel from the sides and >= 2 from top/bottom): weak
        st = np.zeros((3, 3, 5), bool)
        st[1, 1, :] = True
        st[:, 1, 2] = True
        st[1, :, 2] = True
        core = ndimage.binary_erosion(v, structure=st, border_value=0)
        nx, ny, nz = v.shape
        ijk = np.argwhere(v)
        self.ne = len(ijk)
        Ke, corners = hex8_unit(NU)
        Ke = Ke * h            # scale for element size h (E applied per element below)
        Eel = np.where(core[ijk[:, 0], ijk[:, 1], ijk[:, 2]], CORE * E_PLA, E_PLA)
        gid = lambda i, j, k: i + (nx + 1) * (j + (ny + 1) * k)
        en = np.stack([gid(ijk[:, 0] + c[0], ijk[:, 1] + c[1], ijk[:, 2] + c[2]) for c in corners], axis=1)
        used, inv = np.unique(en, return_inverse=True)
        en = inv.reshape(en.shape)
        self.nn = len(used)
        gi = used
        self.node_xyz = np.stack([gi % (nx + 1), (gi // (nx + 1)) % (ny + 1), gi // ((nx + 1) * (ny + 1))], 1) * h + self.lo
        edof = (en[:, :, None] * 3 + np.arange(3)[None, None, :]).reshape(self.ne, 24).astype(np.int32)
        rows = np.repeat(edof, 24, axis=1).ravel()
        cols = np.tile(edof, (1, 24)).ravel()
        data = (Eel[:, None] * Ke.ravel()[None, :]).ravel()
        N = 3 * self.nn
        self.K = sp.csr_matrix((data, (rows, cols)), shape=(N, N))
        del rows, cols, data
        self.core_frac = float(core.sum() / v.sum())
        log(f"  {Path(stl).name}: {self.ne} voxels ({self.ne * h ** 3 / 1000:.1f} cm3), {N} dof, "
            f"core {self.core_frac * 100:.0f} %, built in {time.time() - t0:.0f} s")
        self._ml = None

    def nodes(self, pred):
        x, y, z = self.node_xyz.T
        return np.nonzero(pred(x, y, z))[0]

    def setup(self, fixed_nodes, extra_fixed_dofs=None):
        import pyamg
        N = 3 * self.nn
        fixed = np.zeros(N, bool)
        for d in range(3):
            fixed[3 * fixed_nodes + d] = True
        if extra_fixed_dofs is not None:
            fixed[extra_fixed_dofs] = True
        self.fixed = np.nonzero(fixed)[0]
        self.free = np.nonzero(~fixed)[0]
        Kf = self.K[self.free][:, self.free].tocsr()
        xyz = self.node_xyz[self.free // 3]
        d = self.free % 3
        B = np.zeros((len(self.free), 6))
        for k in range(3):
            B[d == k, k] = 1.0
        x, y, z = xyz.T
        B[d == 0, 3], B[d == 1, 3] = -y[d == 0], x[d == 1]
        B[d == 1, 4], B[d == 2, 4] = -z[d == 1], y[d == 2]
        B[d == 2, 5], B[d == 0, 5] = -x[d == 2], z[d == 0]
        B[:, 3:] /= 100.0
        self.Kf = Kf
        self._ml = pyamg.smoothed_aggregation_solver(Kf, B=B, max_coarse=2000,
                                                     strength=("symmetric", {"theta": 0.0}),
                                                     smooth="jacobi")

    def solve_prescribed(self, u_p):
        """u_p: full-length vector holding the prescribed displacements on the fixed dofs.
        Returns (displacement (nn, 3), reaction forces (3 nn,), iterations)."""
        Kfp = self.K[self.free][:, self.fixed]
        rhs = -Kfp @ u_p[self.fixed]
        res = []
        u_f = self._ml.solve(rhs, tol=1e-8, accel="cg", maxiter=400, residuals=res)
        u = u_p.copy()
        u[self.free] = u_f
        return u.reshape(-1, 3), self.K @ u, len(res)

    def solve(self, loads):
        """loads: list of (node_ids, force_vector_total). Returns displacement (nn, 3)."""
        f = np.zeros(3 * self.nn)
        for ids, F in loads:
            for d in range(3):
                f[3 * ids + d] += F[d] / len(ids)
        res = []
        u_f = self._ml.solve(f[self.free], tol=1e-8, accel="cg", maxiter=400, residuals=res)
        u = np.zeros(3 * self.nn)
        u[self.free] = u_f
        return u.reshape(-1, 3), len(res)


def run(stl, log=print):
    P = tw.Params()
    D = P.d()
    a, Dp, H, ym = D["a"], D["D"], D["H"], D["y_mid"]
    px, py, fd = P.pillar_x, P.pillar_y, P.floor_d
    m = Model(stl, log=log)
    tol = 1e-6

    def in_pillar(x, y):
        ax = np.abs(x)
        return (ax >= a - tol) & (ax <= a + px + tol) & ((y <= py + tol) | (y >= Dp - py - tol))
    base = m.nodes(lambda x, y, z: (z < tol) & in_pillar(x, y))
    tops = m.nodes(lambda x, y, z: (z > H - tol) & in_pillar(x, y))
    m.setup(base)
    out = dict(voxels=m.ne, volume_cm3=m.ne / 1000, core_fraction=m.core_frac)
    F = 10.0
    for tag, vec, comp in (("rack_x", (F, 0, 0), 0), ("rack_y", (0, F, 0), 1)):
        u, it = m.solve([(tops, vec)])
        d = float(u[tops, comp].mean())
        out[tag] = dict(force_N=F, mean_top_disp_mm=d, stiffness_N_per_mm=F / d, iters=it)
        log(f"    {tag}: {d * 1000:.1f} um at {F:.0f} N -> {F / d:.0f} N/mm ({it} it)")
    # floor: spool on the lips, 200 mm footprint
    R = 100.0
    yc = D["y_l"] + math.sqrt(R ** 2 - P.lip_x ** 2)
    surf = m.nodes(lambda x, y, z: (np.abs(z - fd) < tol) & (x ** 2 + (y - yc) ** 2 <= R ** 2))
    # keep only nodes on the top surface of the floor (a solid voxel just below, none above)
    ijk = np.round((m.node_xyz[surf] - m.lo) / m.h).astype(int)
    v = m.vox
    below = v[np.clip(ijk[:, 0], 0, v.shape[0] - 1), np.clip(ijk[:, 1], 0, v.shape[1] - 1), ijk[:, 2] - 1] | \
        v[np.clip(ijk[:, 0] - 1, 0, v.shape[0] - 1), np.clip(ijk[:, 1] - 1, 0, v.shape[1] - 1), ijk[:, 2] - 1]
    surf = surf[below]
    W = 1.25 * 9.81
    u, it = m.solve([(surf, (0, 0, -W))])
    out["floor"] = dict(load_N=W, mean_sag_mm=float(-u[surf, 2].mean()), max_sag_mm=float(-u[surf, 2].min()),
                        iters=it)
    log(f"    floor: mean sag {out['floor']['mean_sag_mm'] * 1000:.0f} um, worst {out['floor']['max_sag_mm'] * 1000:.0f} um")
    # detent post (right side), pushed inward
    xp = a + 3.0
    post = m.nodes(lambda x, y, z: (z > H + 1.0) & (np.abs(x - xp) < 1.6) & (np.abs(y - ym) < 1.6))
    if len(post):
        Fp = 2.7
        u, it = m.solve([(post, (-Fp, 0, 0))])
        d = float(-u[post, 0].mean())
        out["post_x"] = dict(force_N=Fp, disp_mm=d, stiffness_N_per_mm=Fp / d, iters=it)
        log(f"    post_x: {d * 1000:.0f} um at {Fp} N -> {Fp / d:.1f} N/mm")
    # one front pillar top pulled forward
    one = m.nodes(lambda x, y, z: (z > H - tol) & (x >= a - tol) & (x <= a + px + tol) & (y <= py + tol))
    u, it = m.solve([(one, (0, -F, 0))])
    d = float(-u[one, 1].mean())
    out["pillar_top_y"] = dict(force_N=F, disp_mm=d, stiffness_N_per_mm=F / d, iters=it)
    log(f"    pillar_top_y: {d * 1000:.0f} um at {F:.0f} N -> {F / d:.0f} N/mm")
    # stacked: pillar tops held by a rigid floor above (all three dofs), posts captured in x
    posts = m.nodes(lambda x, y, z: (z > H + 1.0) & (np.abs(np.abs(x) - xp) < 1.6) & (np.abs(y - ym) < 1.6))
    extra = 3 * posts + 0
    m.setup(base, np.r_[np.repeat(3 * tops, 3) + np.tile(np.arange(3), len(tops)), extra])
    delta = 0.1
    for tag, comp in (("rack_x_stacked", 0), ("rack_y_stacked", 1)):
        u_p = np.zeros(3 * m.nn)
        u_p[3 * tops + comp] = delta
        if comp == 0:
            u_p[3 * posts] = delta
        u, R, it = m.solve_prescribed(u_p)
        Ft = float(R[3 * tops + comp].sum() + (R[3 * posts].sum() if comp == 0 else 0.0))
        out[tag] = dict(top_disp_mm=delta, force_N=Ft, stiffness_N_per_mm=Ft / delta, iters=it)
        log(f"    {tag}: {Ft:.1f} N for {delta * 1000:.0f} um -> {Ft / delta:.0f} N/mm ({it} it)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stl", nargs="+")
    ap.add_argument("--json")
    args = ap.parse_args()
    res = {}
    for s in args.stl:
        res[Path(s).stem] = run(s)
    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
