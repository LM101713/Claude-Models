"""Quality checks, all measured from the final geometry (nothing is taken on trust from params).

* collisions   : every pair of placed items, every pose; a pair may overlap only if both are bought-in
                 items of the same kit (gear mesh, shaft in bearing, ball in rod end).
* hole walls   : every registered M3/M4 hole is sliced perpendicular to its axis every 0.75 mm and the
                 thinnest material between the hole and any other void or the outside is measured.
* fastener walls: independently of the hole registry, every screw is followed head to nut through every
                 printed part it passes, and the bore, head and nut zones are measured the same way.
* bed fit      : every printed part in its print orientation must fit the 256 x 256 bed and sit on a
                 flat face.
* supports     : layer-by-layer print simulation (45 deg overhang, <= 25 mm bridges) reports the support
                 volume each part would need.
"""

import math
import time
from dataclasses import dataclass

import numpy as np
from manifold3d import CrossSection
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from . import geo as G
from . import params as K

VOL_TOL = 0.02          # mm^3: below this an intersection is numerical noise from touching faces
GAP_REPORT = 0.30       # mm: moving pairs closer than this are listed as tight


# ----------------------------------------------------------------------------- collisions
def _kits(s):
    return {t for t in s.split("|") if t}


def contact_allowed(a, b):
    if a.kind == "part" or b.kind == "part":
        return False
    if a.kind == "fast" and b.kind == "fast":
        return False
    return bool(_kits(a.kit) & _kits(b.kit))


def _boxes(items):
    return np.array([it.shape.bounding_box() for it in items], float)


def collisions(items, only=None, gaps=False):
    """only(a, b) -> bool limits which pairs are tested (e.g. pairs with a moving item)."""
    bb = _boxes(items)
    n = len(items)
    hits, tight = [], []
    pad = GAP_REPORT if gaps else 0.0
    lo, hi = bb[:, :3], bb[:, 3:]
    tested = 0
    for i in range(n):
        ov = np.all((lo[i] - pad < hi[i + 1:]) & (lo[i + 1:] < hi[i] + pad), axis=1)
        for j in np.nonzero(ov)[0] + i + 1:
            a, b = items[i], items[j]
            if only is not None and not only(a, b):
                continue
            if contact_allowed(a, b):
                continue
            tested += 1
            boxes_overlap = np.all((lo[i] < hi[j]) & (lo[j] < hi[i]))
            v = (a.shape ^ b.shape).volume() if boxes_overlap else 0.0
            if v > VOL_TOL:
                x = (a.shape ^ b.shape).bounding_box()
                hits.append(dict(a=a.name, b=b.name, vol=v, box=[round(t, 2) for t in x]))
            elif gaps and (a.moving or b.moving) and a.body != b.body:
                g = a.shape.min_gap(b.shape, GAP_REPORT)
                if g < GAP_REPORT - 1e-6:
                    tight.append(dict(a=a.name, b=b.name, gap=round(float(g), 3)))
    return hits, tight, tested


# ----------------------------------------------------------------------------- hole walls
@dataclass
class WallResult:
    part: str
    label: str
    size: str
    bore_min: float      # thinnest wall around the plain bore (mm); inf if no bore station
    pocket_min: float    # thinnest wall around a counterbore / nut pocket station
    stations: int
    breach: bool
    missing: bool        # axis runs through solid material at some station (hole not cut)
    where: tuple


def _to_shapely(cs):
    polys = []
    for comp in cs.decompose():
        rings = [np.asarray(r, float) for r in comp.to_polygons()]
        if not rings:
            continue
        areas = [0.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]) for r in rings]
        outer = int(np.argmax(areas))
        holes = [rings[k] for k in range(len(rings)) if k != outer]
        polys.append(Polygon(rings[outer], holes).buffer(0))
    return polys


def _nominal(size, slot_len):
    r = K.FAST[size]["hole"] / 2
    if slot_len > 1e-6:
        return G.stadium((0, 0), (slot_len, 0), r), r
    return CrossSection.circle(r, 64), r


def hole_wall(shape, h, R_extra=8.0, step=0.75):
    d = np.asarray(h.d, float)
    d /= np.linalg.norm(d)
    p = np.asarray(h.p, float)
    slot_len, xa = 0.0, None
    if h.p2 is not None:
        v = np.asarray(h.p2, float) - p
        v -= d * np.dot(v, d)
        slot_len = float(np.linalg.norm(v))
        if slot_len > 1e-6:
            xa = v / slot_len
    if xa is None:
        xa = np.cross(d, [1.0, 0, 0] if abs(d[0]) < 0.9 else [0, 1.0, 0])
    F = G.frame(p, xa, d)
    local = G.xf(shape, np.linalg.inv(F))
    nom, r = _nominal(h.size, slot_len)
    nom_area = nom.area()
    R = r + R_extra + slot_len
    centre = Point(slot_len / 2, 0)
    disk = CrossSection.circle(R, 128).translate([slot_len / 2, 0])
    ann_out = Point(0, 0).buffer(r + 3.0, 64) if slot_len == 0 else \
        Polygon([(0, -r - 3), (slot_len, -r - 3), (slot_len, r + 3), (0, r + 3)]).union(Point(0, 0).buffer(r + 3)).union(Point(slot_len, 0).buffer(r + 3))
    ann_in = Point(0, 0).buffer(r + 0.3, 64) if slot_len == 0 else \
        Polygon([(0, -r - .3), (slot_len, -r - .3), (slot_len, r + .3), (0, r + .3)]).union(Point(0, 0).buffer(r + .3)).union(Point(slot_len, 0).buffer(r + .3))
    annulus = ann_out.difference(ann_in)
    n = max(3, int(math.ceil((h.L - 0.6) / step)) + 1)
    zs = np.linspace(0.3, h.L - 0.3, n) if h.L > 0.6 else [h.L / 2]
    bore_min, pocket_min, used, breach, missing = math.inf, math.inf, 0, False, False
    worst = None
    for z in zs:
        mat = local.slice(float(z)) ^ disk
        mat_sh = unary_union(_to_shapely(mat)) if not mat.is_empty() else Polygon()
        frac = mat_sh.intersection(annulus).area / annulus.area if not mat_sh.is_empty else 0.0
        if frac < 0.25:
            continue                     # the axis is crossing a gap between lugs here
        empty = _to_shapely(disk - mat)
        own = [e for e in empty if e.distance(centre) < 1e-3]
        if not own:
            missing = True
            used += 1
            bore_min = 0.0
            worst = worst or float(z)
            continue
        own = own[0]
        others = [e for e in empty if e is not own]
        used += 1
        open_to_edge = max(Point(c).distance(centre) for c in own.exterior.coords) > R - 0.05
        if open_to_edge:
            breach = True
            w = 0.0
        else:
            w = min((own.distance(o) for o in others), default=R - r)
        pocket = own.area > 1.5 * nom_area
        if pocket:
            if w < pocket_min:
                pocket_min = w
        else:
            if w < bore_min:
                bore_min, worst = w, float(z)
    where = tuple(np.round(p + d * (worst if worst is not None else 0.0), 2))
    return WallResult("", h.label, h.size, bore_min, pocket_min, used, breach, missing, where)


def walls(car, log=None):
    out = []
    for p in car.parts.values():
        for h in p.holes:
            w = hole_wall(p.shape, h)
            w.part = p.key
            out.append(w)
        if log:
            log(f"  walls {p.key}: {len(p.holes)} holes")
    return out


# ----------------------------------------------------------------------------- printing
def print_shape(p):
    s = G.xf(p.shape, p.print_M)
    b = s.bounding_box()
    return s.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])


def bed_fit(p):
    from shapely.geometry import MultiPoint
    s = print_shape(p)
    v, t = G.mesh_arrays(s)
    b = s.bounding_box()
    hull = MultiPoint(v[:, :2]).convex_hull
    rect = hull.minimum_rotated_rectangle
    xs, ys = rect.exterior.coords.xy
    e = [math.dist((xs[i], ys[i]), (xs[i + 1], ys[i + 1])) for i in range(2)]
    fp = (min(e), max(e))
    axis_fp = (b[3] - b[0], b[4] - b[1])
    lim = K.BED[0] - 2 * K.BED_MARGIN
    fits_axis = max(axis_fp) <= lim and min(axis_fp) <= lim
    fits = fp[1] <= lim
    contact = s.slice(0.05).area()
    # overhang: down-facing faces steeper than 45 deg from vertical, excluding the bed face
    tri = v[t]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area2 = np.linalg.norm(nrm, axis=1)
    ok = area2 > 1e-12
    nz = np.zeros(len(t))
    nz[ok] = nrm[ok, 2] / area2[ok]
    zc = tri[:, :, 2].mean(axis=1)
    down = (nz < -math.sqrt(0.5)) & (zc > 0.05)
    over = float(area2[down].sum() / 2)
    flat_bridge = float(area2[down & (nz < -0.999)].sum() / 2)
    return dict(key=p.key, footprint=(round(axis_fp[0], 1), round(axis_fp[1], 1)), min_rect=(round(fp[0], 1), round(fp[1], 1)),
                height=round(b[5] - b[2], 1), fits=bool(fits_axis or fits), fits_axis=bool(fits_axis),
                contact=round(contact, 0), overhang=round(over, 0), flat_down=round(flat_bridge, 0),
                volume=s.volume())


# ----------------------------------------------------------------------------- runner
def timed(log, msg, fn, *a, **kw):
    t = time.time()
    r = fn(*a, **kw)
    log(f"{msg} ({time.time() - t:.1f}s)")
    return r


def fastener_walls(car, items):
    """Independent of the hole registry: follow every screw through every printed part it passes and
    measure the wall around the bore (head face to nut face) and, separately, around the head
    counterbore / nut pocket zones (open seats are reported as open, not as a wall)."""
    from .reg import Hole
    parts = [it for it in items if it.kind == "part"]
    pb = _boxes(parts)
    out = []
    for f in car.fast:
        F = K.FAST[f.size]
        a = f.axis / np.linalg.norm(f.axis)
        tail = (f.length - f.grip) if f.nut == "thread" else F["nut_h"]
        zones = {"bore": (f.head, f.grip), "head": (f.head - a * F["head_h"], F["head_h"])}
        if f.nut == "insert":                  # plain bore up to the insert, then the 4.0 insert pocket
            zones["bore"] = (f.head, f.grip - K.INSERT_L)
            zones["insert"] = (f.head + a * (f.grip - K.INSERT_L), K.INSERT_L)
            tail = 0.0
        elif f.nut != "thread":
            zones["nut"] = (f.head + a * f.grip, tail)
        p0, p1 = f.head - a * F["head_h"], f.head + a * (f.grip + tail)
        lo, hi = np.minimum(p0, p1) - 5.0, np.maximum(p0, p1) + 5.0
        near = np.nonzero(np.all((pb[:, :3] < hi) & (pb[:, 3:] > lo), axis=1))[0]
        for k in near:
            it = parts[k]
            r = dict(part=it.name, key=it.key, fastener=f"{f.name} (M{f.size[1:]}x{f.length})", size=f.size)
            for zn, (p, L) in zones.items():
                if L < 0.2:
                    continue
                w = hole_wall(it.shape, Hole("INS" if zn == "insert" else f.size, tuple(p), tuple(a), L, zn))
                r[zn] = w if w.stations else None
            if all(r.get(z) is None for z in ("bore", "head", "nut", "insert")):
                continue
            out.append(r)
    return out


LAYER = 0.2             # mm: layer height used for the support simulation
OVERHANG_DEG = 45.0     # steepest self-supporting overhang (from vertical)
BRIDGE_MAX = 25.0       # mm: longest flat span printed as a bridge between two supported edges (PA-CF, 0.4 nozzle)
LEDGE_MAX = 0.3         # mm: a new edge may stick out this far past supported material in one layer (noise)


def _span(poly):
    """Smallest width of a region ~ diameter of its largest inscribed circle (binary search on buffer)."""
    if poly.is_empty or poly.area < 1e-6:
        return 0.0
    lo, hi = 0.0, math.sqrt(poly.area)
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        if poly.buffer(-mid).is_empty:
            hi = mid
        else:
            lo = mid
    return 2.0 * lo


def _unsupported(poly, anchors, step, ndir=12):
    """Area of a flat ceiling that the best single bridge direction leaves unsupported: a point is
    supported if it is within LEDGE_MAX of a supported edge, or if the straight line through it in the
    bridge direction meets supported edges on both sides within BRIDGE_MAX in total."""
    import shapely
    minx, miny, maxx, maxy = poly.bounds
    xs = np.arange(minx + step / 2, maxx, step)
    ys = np.arange(miny + step / 2, maxy, step)
    if len(xs) == 0 or len(ys) == 0:
        return 0.0
    gx, gy = np.meshgrid(xs, ys)
    pts = shapely.points(gx.ravel(), gy.ravel())
    pts = pts[shapely.contains(poly, pts)]
    if len(pts) == 0:
        return 0.0
    if anchors.is_empty:
        return len(pts) * step * step
    d = shapely.distance(pts, anchors)
    rest = pts[d > LEDGE_MAX]
    if len(rest) == 0:
        return 0.0
    abuf = anchors.buffer(0.3)
    xy = shapely.get_coordinates(rest)
    best = len(rest)
    for k in range(ndir):
        a = math.pi * k / ndir
        u = np.array([math.cos(a), math.sin(a)])
        ok = np.zeros(len(rest), bool)
        for sgn in (1, -1):
            # distance along +/-u to the first anchor, capped at BRIDGE_MAX
            segs = shapely.linestrings(np.stack([xy, xy + sgn * u * BRIDGE_MAX], axis=1))
            hit = shapely.intersection(segs, abuf)
            dist = np.full(len(rest), np.inf)
            has = ~shapely.is_empty(hit)
            if np.any(has):
                dist[has] = shapely.distance(shapely.points(xy[has]), hit[has])
            if sgn == 1:
                d1 = dist
            else:
                ok = (d1 + dist) <= BRIDGE_MAX
        best = min(best, int(np.count_nonzero(~ok)))
        if best == 0:
            break
    return best * step * step


def support_check(p):
    """Layer-by-layer print simulation in the print orientation. Each layer may grow past the layer
    below by LAYER*tan(OVERHANG_DEG); anything beyond that must be a bridge between supported edges
    (single best direction, span <= BRIDGE_MAX) or it is reported as needing support."""
    from manifold3d import JoinType
    s = print_shape(p)
    zmax = s.bounding_box()[5]
    grow = LAYER * math.tan(math.radians(OVERHANG_DEG)) + 0.05
    prev = None
    regions, bridges = [], []
    z = LAYER / 2
    first = s.slice(z).area()
    while z < zmax:
        cur = s.slice(z)
        if prev is not None and not cur.is_empty():
            grown = prev.offset(grow, JoinType.Round, 2.0, 16)
            new = cur - grown
            if not new.is_empty() and new.area() > 0.05:
                g_sh = unary_union(_to_shapely(grown))
                for comp in _to_shapely(new):
                    if comp.area < 0.05 or comp.buffer(-0.08).is_empty:
                        continue
                    anchors = comp.boundary.intersection(g_sh.buffer(0.05))
                    step = max(0.15, min(0.5, math.sqrt(comp.area / 400.0)))
                    un = _unsupported(comp, anchors, step)
                    if un > 0.3:
                        c = comp.centroid
                        regions.append(dict(z=round(z, 2), area=round(comp.area, 1), unsupported=round(un, 1),
                                            floating=anchors.is_empty, at=(round(c.x, 1), round(c.y, 1))))
                    elif comp.area > 1.0:
                        bridges.append(_span(comp))
        prev = cur
        z += LAYER
    # merge consecutive layers of the same feature for reporting
    feats = []
    for r in regions:
        for f in feats:
            if abs(f["z1"] - r["z"]) <= 2 * LAYER + 1e-6 and math.dist(f["at"], r["at"]) < 6.0:
                f["z1"] = r["z"]
                f["unsupported"] += r["unsupported"]
                f["at"] = r["at"]
                break
        else:
            feats.append(dict(z0=r["z"], z1=r["z"], unsupported=r["unsupported"], at=r["at"], floating=r["floating"]))
    for f in feats:
        f["unsupported"] = round(f["unsupported"] * LAYER, 1)      # mm^2 per layer -> mm^3 of support volume
    return dict(first_layer=round(first, 0), features=feats, max_bridge=round(max(bridges, default=0.0), 1))

