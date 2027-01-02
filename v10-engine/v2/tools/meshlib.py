"""Mesh helpers shared by the v2 checks: load STLs as manifold3d solids, move them, measure them."""
import json
import os
import sys

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import spec as S  # noqa: E402


def solid(path_or_mesh):
    m = trimesh.load(path_or_mesh, force="mesh") if isinstance(path_or_mesh, str) else path_or_mesh
    m.merge_vertices()
    s = Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    if "noerror" not in str(s.status()).replace(" ", "").lower():
        raise ValueError(f"not a clean solid ({s.status()}): {path_or_mesh if isinstance(path_or_mesh, str) else 'mesh'}")
    return s


def moved(s, m4):
    """Apply a 4 x 4 matrix."""
    return s.transform(np.asarray(m4, float)[:3, :4])


def boxes_apart(a, b, gap=0.0):
    A, B = a.bounding_box(), b.bounding_box()
    return any(A[i] > B[i + 3] + gap or B[i] > A[i + 3] + gap for i in range(3))


def overlap(a, b):
    return 0.0 if boxes_apart(a, b) else (a ^ b).volume()


def gap(a, b, reach=3.0):
    """Smallest distance between two solids, capped at `reach` (0 when they overlap)."""
    if boxes_apart(a, b, reach):
        return reach
    return a.min_gap(b, reach)


def part_path(p):
    """File of a registry entry: a name in parts/local or parts/asm, or (with a slash) a path from the repo folder."""
    f = p["file"]
    if "/" in f:
        return os.path.join(S.ROOT, f)
    return os.path.join(S.LOCAL if p.get("kind") in ("rod", "piston") else S.ASM, f)


def registry():
    """Every part of every module (parts/reg/*.json), as one list of dicts."""
    out = []
    for f in sorted(os.listdir(S.REG)):
        if f.endswith(".json"):
            with open(os.path.join(S.REG, f)) as fh:
                for p in json.load(fh)["parts"]:
                    out.append(dict(p, module=f[:-5]))
    return out
