"""Cut a part into its colour bands, exactly as filament swaps at a height print it."""


def split(m, swaps):
    out = []
    zs = [z for _, z in swaps] + [1e3]
    for (c, _), z0, z1 in zip(swaps, zs, zs[1:]):
        p = m
        if z0 > 0:
            p = p.trim_by_plane((0, 0, 1), z0)
        if z1 < 900:
            p = p.trim_by_plane((0, 0, -1), -z1)
        if not p.is_empty():
            out.append((c, p))
    return out
