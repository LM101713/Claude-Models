"""Solid geometry (manifold3d): the foot, its socket, and the three reels.

Reel coordinates: underside on z = 0 (= print bed), +z towards the stem, spin axis = z.
Foot coordinates in use: tip at z = 0, seat plane (underside of the reel) at z = TIP_H.
"""

import math

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely import affinity

from . import shapes as S
from .params import *  # noqa: F403
from .params import CH_BED, CH_TOP, FOOT_GRIP, FOOT_R, GOLDEN, HUB_H, R, SEAT, SOCK_FLOOR, SPIN
from .params import STEM_ABOVE, STEM_FLUTE_D, STEM_FLUTES, STEM_R, T_DISC, T_RELIEF
from .params import THR_A, THR_CLR, THR_LEAD, THR_LEN, THR_R, TIP_H, TIP_R

SEG = 192


# =====================================================================================
# helpers
# =====================================================================================


def section(rings, rule="non_zero"):
    """CrossSection from point rings (manifold3d 4.x: fill rules are constructors)."""
    return getattr(CrossSection, rule)([np.asarray(r, float) for r in rings])


def union(ms):
    return Manifold.batch_boolean(list(ms), OpType.Add)


def cyl(r0, r1, z0, z1, seg=SEG):
    return Manifold.cylinder(z1 - z0, r0, r1, seg).translate((0, 0, z0))


def revolve(pts, seg=SEG):
    """pts: closed (r, z) outline, r >= 0."""
    return Manifold.revolve(section([pts]), seg)


def poly_section(g):
    """shapely (Multi)Polygon -> CrossSection."""
    polys = getattr(g, "geoms", [g])
    rings = []
    for p in polys:
        if p.is_empty:
            continue
        rings.append(np.asarray(p.exterior.coords)[:-1])
        rings += [np.asarray(h.coords)[:-1] for h in p.interiors]
    return section(rings, "even_odd")


def prism(g, z0, z1):
    return Manifold.extrude(poly_section(g), z1 - z0).translate((0, 0, z0))


def text_section(txt, size, bold=True):
    fp = FontProperties(family="Inter", weight="bold" if bold else "medium")
    tp = TextPath((0, 0), txt, size=size, prop=fp)
    polys = [np.asarray(p)[:-1] for p in tp.to_polygons() if len(p) > 3]
    return polys


def arc_text(txt, size, radius, centre_deg, z0, z1, mirror=True):
    """Text on a circle, readable from below when mirrored (engraved in the underside)."""
    fp = FontProperties(family="Inter", weight="bold")
    x, out = 0.0, []
    adv = []
    for ch in txt:
        w = TextPath((0, 0), ch + "|", size=size, prop=fp).get_extents().x1 - \
            TextPath((0, 0), "|", size=size, prop=fp).get_extents().x1
        adv.append((ch, x, w))
        x += w + 0.06 * size
    total = x
    for ch, x0, w in adv:
        if ch == " ":
            continue
        tp = TextPath((-w / 2, 0), ch, size=size, prop=fp)
        rings = [np.asarray(p)[:-1] for p in tp.to_polygons() if len(p) > 3]
        m = Manifold.extrude(section(rings, "even_odd"), z1 - z0)
        ang = -((x0 + w / 2 - total / 2) / radius)
        m = m.translate((0, radius, 0)).rotate((0, 0, math.degrees(ang) + centre_deg))
        out.append(m)
    m = union(out)
    if mirror:
        m = m.mirror((1, 0, 0))
    return m.translate((0, 0, z0))


# =====================================================================================
# the joint
# =====================================================================================


def thread(r_mean, amp, length, n=120, steps_per_mm=14):
    """Two-start rounded thread: a two-lobed section twisted along z. Right-handed, so the
    drag of the tip tightens it whenever the top spins clockwise (seen from above)."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = r_mean + amp * np.cos(2 * a)
    cs = section([np.c_[r * np.cos(a), r * np.sin(a)]])
    return Manifold.extrude(cs, length, int(length * steps_per_mm), 360.0 * length / THR_LEAD)


def foot():
    """In use orientation (tip at z = 0)."""
    zt = TIP_H + SEAT
    # tip: ball blended into a cone, then the fluted grip band, then the 45 degree seat
    zc = TIP_R
    pts = [(0, 0)]
    slope = math.atan2(TIP_H - FOOT_GRIP - 1.0 - zc, FOOT_R - 1.2 - TIP_R)
    a_end = math.pi / 2 - slope          # where the ball meets the cone
    for a in np.linspace(0, a_end, 14)[1:]:
        pts.append((TIP_R * math.sin(a), zc - TIP_R * math.cos(a)))
    pts += [(FOOT_R - 1.0, TIP_H - FOOT_GRIP - 0.8), (FOOT_R, TIP_H - FOOT_GRIP + 0.2),
            (FOOT_R, TIP_H), (THR_R + THR_A, zt), (THR_R - THR_A, zt + 2 * THR_A), (0, zt + 2 * THR_A)]
    body = revolve(pts)
    flutes = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        flutes.append(cyl(0.7, 0.7, TIP_H - FOOT_GRIP - 1.2, TIP_H - 0.55, 24)
                      .translate(((FOOT_R + 0.25) * math.cos(a), (FOOT_R + 0.25) * math.sin(a), 0)))
    body = body - union(flutes)
    # phase the thread so it is continuous with the socket when screwed home
    t = thread(THR_R, THR_A, THR_LEN).translate((0, 0, zt))
    # lead-in chamfer at the free end (this end is the first layer on the bed)
    lim = cyl(THR_R + THR_A + 1, THR_R + THR_A + 1, zt - 1, zt + THR_LEN - 0.8) + \
        cyl(THR_R + THR_A + 0.01, THR_R - THR_A + 0.25, zt + THR_LEN - 0.8, zt + THR_LEN)
    t = t ^ lim
    return body + t


SEAT_GAP = THR_LEAD * 7.5 / 360   # 0.133 mm: the socket cone is this much bigger, so the foot seats deeper


def foot_seated():
    """The foot screwed home, in assembly coordinates (tip on the table at z = 0, underside of
    the reel at z = TIP_H - SEAT_GAP). The last 0.13 mm of travel is also 7.5 degrees of turn."""
    return foot().rotate((0, 0, 360.0 * SEAT_GAP / THR_LEAD))


def foot_print():
    """Foot as printed: threaded plug on the bed, tip up."""
    return foot().rotate((180, 0, 0)).translate((0, 0, TIP_H + SEAT + THR_LEN))


def reel_z():
    """Height of a seated reel's underside above the table."""
    return TIP_H - SEAT_GAP


def socket(clr=THR_CLR):
    """Volume removed from the reel (reel coordinates)."""
    r = FOOT_R + SEAT_GAP
    seat = revolve([(0, -1), (r + 1, -1), (r + 1, 0), (r, 0), (r - SEAT - 0.35, SEAT + 0.35), (0, SEAT + 0.35)])
    seat = seat + cyl(r + 0.4, r, -0.01, 0.4)
    t = thread(THR_R + clr, THR_A, THR_LEN + SOCK_FLOOR).translate((0, 0, SEAT))
    # the mouth of the thread is opened to its major diameter so the foot starts easily
    mouth = cyl(THR_R + THR_A + clr + 0.15, THR_R - THR_A + clr, SEAT - 0.01, SEAT + 2 * THR_A + 0.15)
    return seat + t + mouth


def stem(z0, height):
    """Fluted finger stem with a fillet at its root and a domed end."""
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    r = STEM_R - STEM_FLUTE_D * (0.5 - 0.5 * np.cos(STEM_FLUTES * a)) ** 1.5
    cs = section([np.c_[r * np.cos(a), r * np.sin(a)]])
    m = Manifold.extrude(cs, height + 2.0).translate((0, 0, z0 - 2.0))
    top = z0 + height
    dome = revolve([(0, z0 - 3), (STEM_R + 1, z0 - 3), (STEM_R + 1, top - 1.6), (STEM_R, top - 1.2),
                    (STEM_R - 0.35, top - 0.55), (STEM_R - 1.0, top - 0.15), (STEM_R - 1.8, top), (0, top)])
    m = m ^ dome
    fil = [(0, z0 - 2.0), (STEM_R + 1.8, z0 - 2.0), (STEM_R + 1.8, z0)]
    for t in np.linspace(0, math.pi / 2, 10):
        fil.append((STEM_R - 0.2 + 2.0 * (1 - math.sin(t)), z0 + 2.0 * (1 - math.cos(t))))
    fil.append((0, z0 + 2.0))
    return m + revolve(fil)


def blank(thick, r=R):
    return revolve([(0, 0), (r - CH_BED, 0), (r, CH_BED), (r, thick - CH_TOP), (r - CH_TOP, thick), (0, thick)])


def underside_marks():
    """Shallow engraving in the first two layers: which camera setting the reel wants."""
    z0, z1 = -1.0, 0.4
    a = arc_text("SHUTTERBLOOM", 5.0, 23.5, 0, z0, z1)
    b = arc_text("30 FPS", 5.0, 23.5, 180 + 38, z0, z1)
    c = arc_text("ODD LAYER", 5.0, 23.5, 180 - 38, z0, z1)
    return a + b + c


# =====================================================================================
# reel 1: BLOOM
# =====================================================================================

BLOOM_N = 112
BLOOM_FULL = 0.74                 # age at which a petal is fully grown
BLOOM_R0, BLOOM_R1, BLOOM_R2 = 6.0, 28.6, 32.4


def dome_z(r):
    """Height of the ground under the petals."""
    r = np.asarray(r, float)
    t = np.clip(1 - (r / 34.5) ** 2, 0, 1)
    return 2.6 + 7.4 * t ** 1.25


def bloom_radius(t):
    """Radius of a petal's centre at age t (0 = just born beside the stem, 1 = at the rim).
    Petals run outwards exponentially, then pile up along the rim, where they wither."""
    u = t / BLOOM_FULL
    k = math.log(BLOOM_R1 / BLOOM_R0)
    if u <= 1:
        return BLOOM_R0 * math.exp(k * (0.10 + 0.90 * u))
    slope = BLOOM_R1 * k * 0.90 / BLOOM_FULL
    d = BLOOM_R2 - BLOOM_R1
    return BLOOM_R1 + d * (1 - math.exp(-slope * (t - BLOOM_FULL) / d))


def petal(t, nu=18, nv=12):
    """One petal as a closed solid, pointing along +x. t = age, 0..1."""
    rc = bloom_radius(t)
    grow = 1 - (1 - min(1.0, t / 0.10)) ** 2
    q = max(0.0, (t - 0.68) / 0.32)
    fade = 1 - 0.62 * q * q * (3 - 2 * q)
    size = 0.60 * rc ** 0.93 * (0.55 + 0.45 * grow) * fade
    length, half = 1.02 * size, 0.40 * size
    open_ = 0.5 - 0.5 * math.cos(math.pi * min(1.0, t / 0.62))   # bud -> open flower
    lift = (0.44 - 0.20 * open_) * size * (0.80 + 0.20 * fade)
    x0 = rc - 0.52 * length
    top = np.zeros((nu + 1, nv + 1, 3))
    for i in range(nu + 1):
        u = i / nu
        # half width: rounded at the base, widest at 45 %, drawn to a point at the tip
        w = half * (math.sin(math.pi * min(u, 0.999) ** 0.78) ** 0.75) * (1 - 0.18 * u) + 0.02 * size
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            x = x0 + u * length
            y = v * w
            ground = float(dome_z(math.hypot(x, y)))
            cup = 0.20 * size * abs(v) ** 2.0 * (0.35 + 0.65 * u) * (1 - 0.35 * open_)   # edges curl up
            rib = 0.055 * size * math.exp(-(v / 0.16) ** 2) * math.sin(math.pi * u) ** 0.5
            z = ground + 0.25 + lift * u ** 1.45 + cup - rib
            top[i, j] = (x, y, z)
    # perimeter, and a base that is pulled in under the tip (never more than 40 deg)
    per = [(i, 0) for i in range(nu + 1)] + [(nu, j) for j in range(1, nv + 1)] + \
          [(i, nv) for i in range(nu - 1, -1, -1)] + [(0, j) for j in range(nv - 1, 0, -1)]
    verts = [tuple(p) for p in top.reshape(-1, 3)]
    idx = lambda i, j: i * (nv + 1) + j
    tris = []
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            tris += [(a, b, c), (a, c, d)]
    cx, cy = x0 + 0.30 * length, 0.0
    base = []
    zb = 1.2
    for i, j in per:
        x, y, z = top[i, j]
        d = math.hypot(x - cx, y - cy)
        g = float(dome_z(math.hypot(x, y)))
        pull = min(0.45 * d, max(0.0, z - g) * math.tan(math.radians(38)))
        k = 1 - pull / max(d, 1e-9)
        base.append((x, y, z, cx + (x - cx) * k, cy + (y - cy) * k, g - 0.4))
    n = len(per)
    m0 = len(verts)
    verts += [(b[3], b[4], b[5]) for b in base]      # tucked ring at ground level
    m1 = len(verts)
    verts += [(b[3], b[4], zb) for b in base]        # straight down into the dome
    m2 = len(verts)
    verts.append((cx, cy, zb))
    for q in range(n):
        p = (q + 1) % n
        a, b = idx(*per[q]), idx(*per[p])
        tris += [(a, m0 + q, m0 + p), (a, m0 + p, b)]
        tris += [(m0 + q, m1 + q, m1 + p), (m0 + q, m1 + p, m0 + p)]
        tris.append((m1 + p, m1 + q, m2))
    m = Manifold(Mesh(vert_properties=np.asarray(verts, np.float32), tri_verts=np.asarray(tris, np.uint32)))
    return m


def reel_bloom(cut=True, nu=18, nv=12):
    rr = np.linspace(0, R - CH_TOP, 60)
    pts = [(0, 0), (R - CH_BED, 0), (R, CH_BED), (R, 2.6 - 0.2)] + [(r, float(dome_z(r))) for r in rr[::-1]]
    body = revolve(pts)
    ps = []
    for k in range(BLOOM_N):
        ps.append(petal(k / (BLOOM_N - 1), nu, nv).rotate((0, 0, k * GOLDEN)))
    keep = revolve([(0, -1), (R, -1), (R, 40), (0, 40)])
    z0 = float(dome_z(0)) + 1.0
    m = (body + (union(ps) ^ keep)) + stem(z0, STEM_ABOVE)
    return m - socket() - underside_marks() if cut else m


# =====================================================================================
# reel 2: COLONY (bats)
# =====================================================================================

BAT_N = 46
BAT_FLAP = 9        # cels per wing beat


def bat_cel(k):
    """(polygon in reel coordinates) for cel k of the flock."""
    t = k / (BAT_N - 1)
    r0, r1 = 12.4, 30.4
    r = r0 * (r1 / r0) ** t
    span = 0.46 * r
    phase = (k % BAT_FLAP) / BAT_FLAP
    g = S.printable(S.bat(phase, span))
    g = affinity.rotate(g, -90, origin=(0, 0))                        # head outwards
    g = affinity.translate(g, r, 0)
    return affinity.rotate(g, k * GOLDEN, origin=(0, 0))


def hill(z0, r_foot, r_top, z_top, seed=4, amp=0.7):
    """A rocky mound around the hub."""
    rng = np.random.default_rng(seed)
    n, m = 72, 14
    ph = rng.uniform(0, 6.28, 5)
    fr = np.array([3, 5, 8, 13, 21])
    am = np.array([0.9, 0.8, 0.7, 0.45, 0.25]) * amp
    rings = []
    for i in range(m + 1):
        t = i / m
        z = z0 + (z_top - z0) * t
        r = r_top + (r_foot - r_top) * (1 - t) ** 1.35
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            w = float(np.sum(am * np.sin(fr * a + ph + 1.4 * t))) * math.sin(math.pi * min(1, 0.12 + 0.88 * (1 - t)) ** 0.9)
            ring.append(((r + 0.6 * w) * math.cos(a), (r + 0.6 * w) * math.sin(a), z))
        rings.append(ring)
    v = [p for ring in rings for p in ring] + [(0, 0, z0), (0, 0, z_top)]
    t = []
    for i in range(m):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = a + n, b + n
            t += [(a, b, d), (a, d, c)]
    for j in range(n):
        t.append(((j + 1) % n, j, (m + 1) * n))
        t.append((m * n + j, m * n + (j + 1) % n, (m + 1) * n + 1))
    return Manifold(Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(t, np.uint32)))


def reel_colony(cut=True):
    figs = [prism(bat_cel(k), T_DISC - 0.2, T_DISC + T_RELIEF) for k in range(BAT_N)]
    m = blank(T_DISC) + union(figs) + hill(T_DISC - 0.2, 10.2, 5.6, HUB_H + 0.4) + stem(HUB_H + 0.4, STEM_ABOVE)
    return m - socket() - underside_marks() if cut else m


# =====================================================================================
# reel 3: EXTINCTION (T. rex + volcano)
# =====================================================================================

REX_SLOTS = 8        # 3/8 of a turn = 135 deg, 2.5 deg short of golden: the herd runs on
REX_STEP = 3
REX_GROUND = 34.3    # feet run on this circle (heads towards the volcano)
REX_LEN = 17.6
ROCK_N = 36


def bend_to_ring(g, r_ground, a0):
    """Wrap a side-view drawing around the reel: x becomes arc length, y points inwards.
    +x (forwards) becomes clockwise, because that is the way the herd drifts."""
    from shapely.ops import transform

    rm = r_ground - 5.0

    def f(x, y, z=None):
        x, y = np.asarray(x, float), np.asarray(y, float)
        a = a0 - x / rm
        rr = r_ground - y
        return rr * np.cos(a), rr * np.sin(a)

    return transform(f, g.segmentize(0.5)).buffer(0)


def rex_cel(s):
    phase = ((s * pow(REX_STEP, -1, REX_SLOTS)) % REX_SLOTS) / REX_SLOTS
    g = S.printable(S.trex(phase, REX_LEN))
    x0 = (g.bounds[0] + g.bounds[2]) / 2
    g = affinity.translate(g, -x0, 0)
    return bend_to_ring(g, REX_GROUND, 2 * math.pi * s / REX_SLOTS)


def rock_cel(k):
    t = k / (ROCK_N - 1)
    r0, r1 = 12.8, 20.6
    r = r0 * (r1 / r0) ** t
    size = 0.078 * r * (0.80 + 0.45 * math.sin(math.pi * min(1, t * 1.15)))
    g = S.printable(S.rock(11, size, 17.0 * k), wall=0.8, gap=0.2)
    g = affinity.translate(g, r, 0)
    return affinity.rotate(g, k * GOLDEN, origin=(0, 0))


def reel_extinction(cut=True):
    from shapely.ops import unary_union

    rex = [rex_cel(s) for s in range(REX_SLOTS)]
    zone = unary_union(rex).buffer(0.55)
    rocks = []
    for k in range(ROCK_N):
        g = rock_cel(k)
        if g.intersects(zone):
            g = S.printable(g.difference(zone), wall=0.8, gap=0.1) if g.difference(zone).area > 0.6 * g.area else None
        if g is not None and not g.is_empty and g.area > 0.6:
            rocks.append(g)
    figs = [prism(g, T_DISC - 0.2, T_DISC + T_RELIEF) for g in rex + rocks]
    m = blank(T_DISC) + union(figs) + hill(T_DISC - 0.2, 10.6, 5.2, HUB_H + 2.4, seed=9, amp=0.9)
    m = m + stem(HUB_H + 2.4, STEM_ABOVE)
    return m - socket() - underside_marks() if cut else m


def reel_blank(cut=True):
    """The empty reel that the web page's drawing tool puts figures on."""
    m = blank(T_DISC) + hill(T_DISC - 0.2, 10.2, 5.6, HUB_H + 0.4) + stem(HUB_H + 0.4, STEM_ABOVE)
    return m - socket() - underside_marks() if cut else m


REELS = {
    "bloom": dict(fn=reel_bloom, title="Bloom", swaps=[("orange", 0.0)]),
    "colony": dict(fn=reel_colony, title="Colony", swaps=[("orange", 0.0), ("charcoal", T_DISC)]),
    "extinction": dict(fn=reel_extinction, title="Extinction",
                       swaps=[("charcoal", 0.0), ("orange", T_DISC), ("charcoal", T_DISC + T_RELIEF),
                              ("orange", HUB_H + 2.4)]),
}
