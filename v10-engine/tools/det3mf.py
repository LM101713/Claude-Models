"""Repeatable 3MF files (2026-12-04).

trimesh writes a fresh random UUID into every 3MF it exports, so rebuilding a plate whose
parts did not change still produced a "changed" file and every pipeline run touched every
3MF. write_3mf() makes the UUIDs from the file name instead (same name + same parts = same
bytes) and leaves the file alone when nothing changed.

    from det3mf import write_3mf
    write_3mf(scene, "stl/plates/M2_rods.3mf")
"""
import contextlib
import os
import uuid

import trimesh.exchange.threemf as _threemf


@contextlib.contextmanager
def _fixed_uuids(seed):
    n = [0]
    real = _threemf.uuid

    class _U:
        UUID = uuid.UUID

        @staticmethod
        def uuid4():
            n[0] += 1
            return uuid.uuid5(uuid.NAMESPACE_URL, f"v8-engine/{seed}/{n[0]}")

    _threemf.uuid = _U
    try:
        yield
    finally:
        _threemf.uuid = real


def export_3mf(scene, seed):
    with _fixed_uuids(seed):
        return scene.export(file_type="3mf")


def write_3mf(scene, path):
    """Write scene to path. Returns True when the file was new or changed."""
    data = export_3mf(scene, os.path.basename(path))
    if os.path.exists(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    with open(path, "wb") as f:
        f.write(data)
    return True
