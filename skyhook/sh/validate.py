"""Checks on the meshes that ship (re-read from the exported files).

Every check returns a dict: group, name, ok (True / False / None for info-only), value, detail.
Nothing here is a physical test: these are CAD measurements and hand calculations.
"""
import math

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh
from shapely.geometry import MultiPolygon, Polygon

from . import analysis as A
from . import params as P

G = 9.81


def check(group, name, ok, value, detail=""):
    if isinstance(value, (np.floating, np.integer)):
        value = value.item()
    return dict(group=group, name=name, ok=None if ok is None else bool(ok), value=value, detail=detail)


# ===================================================================== mesh helpers
def to_manifold(tm):
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))


def moved(m, dz=0.0, rot_deg=0.0):
    out = m
    if rot_deg:
        out = out.rotate((0.0, 0.0, rot_deg))
    if dz:
        out = out.translate((0.0, 0.0, dz))
    return out


# ===================================================================== 1. mesh integrity
def integrity(name, tm, expect_bodies=1):
    deg = int((tm.area_faces < 1e-10).sum())
    bodies = len(tm.split(only_watertight=False))
    man = to_manifold(tm)
    status = str(man.status()).split(".")[-1]
    genus = man.genus()
    ok = (tm.is_watertight and tm.is_winding_consistent and tm.volume > 0 and bodies == expect_bodies
          and deg == 0 and status.replace(" ", "").lower() == "noerror")
    detail = (f"watertight {tm.is_watertight}, winding consistent {tm.is_winding_consistent}, "
              f"volume {tm.volume / 1000:.2f} cm3, bodies {bodies}, degenerate faces {deg}, "
              f"manifold3d status {status}, genus {genus}, {len(tm.faces)} triangles")
    return check("Mesh integrity", name, ok, round(tm.volume / 1000, 2), detail)


# ===================================================================== 2. overhangs
def overhang_regions(tm, limit=47.0, bed_tol=0.05):
    """Connected face regions steeper than `limit` deg from vertical (bed faces excluded).
    Each region gets an equivalent ledge width = area / (half its outline length)."""
    n, a, c = tm.face_normals, tm.area_faces, tm.triangles_center
    down = np.clip(-n[:, 2], -1.0, 1.0)
    ang = np.degrees(np.arcsin(down))
    zmin = tm.bounds[0, 2]
    bed = (c[:, 2] < zmin + bed_tol) & (down > 0.99)
    mask = (ang > limit) & ~bed
    idx = np.nonzero(mask)[0]
    if len(idx) == 0:
        return []
    adj = tm.face_adjacency
    keep = mask[adj[:, 0]] & mask[adj[:, 1]]
    comps = trimesh.graph.connected_components(adj[keep], nodes=idx, min_len=1)
    out = []
    for comp in comps:
        comp = np.asarray(comp)
        area = float(a[comp].sum())
        if area < 0.05:
            continue
        sub = tm.submesh([comp], append=True, repair=False)
        e = sub.edges_sorted
        once = trimesh.grouping.group_rows(e, require_count=1)
        perim = float(np.linalg.norm(sub.vertices[e[once, 0]] - sub.vertices[e[once, 1]], axis=1).sum())
        rr = np.hypot(c[comp, 0], c[comp, 1])
        cen = (c[comp] * a[comp, None]).sum(0) / area
        out.append(dict(area=area, width=area / max(perim / 2, 1e-9), max_ang=float(ang[comp].max()),
                        z0=float(c[comp, 2].min()), z1=float(c[comp, 2].max()),
                        r=float((rr * a[comp]).sum() / area), r0=float(rr.min()), r1=float(rr.max()),
                        az=float(math.degrees(math.atan2(cen[1], cen[0])) % 360)))
    out.sort(key=lambda d: -d["area"])
    return out


def _near_az(az, targets, tol):
    return any(abs(((az - t + 180) % 360) - 180) < tol for t in targets)


def classify_overhang(part, reg):
    """Name a region by where it is (assembly frame: desk at z = 0)."""
    r, z0, z1 = reg["r"], reg["z0"], reg["z1"]
    if part == "nose" and abs(z0 - (P.PAD_H + P.CORE_H)) < 0.5 and P.R - 2.5 < r < P.R:
        return "nose seating ledge (short overhang, anchored on its inner edge)"
    if 12.5 < r < 16.0:
        return "thread ridge end (fade)"
    if part == "core":
        if any(abs(z0 - (P.PAD_H + g + P.GROOVE_W / 2)) < 0.5 for g in P.GROOVES) and P.R - 1.0 < r < P.R + 0.1:
            return "stage-groove roof (0.6 mm deep)"
        if r > P.R - 1.0 and abs((z0 + z1) / 2 - (P.PAD_H + P.TEXT_Z_CENTER)) < 30 and _near_az(reg["az"], P.TEXT_SIDES, 25):
            return "engraved-letter roof (0.6 mm deep)"
        if P.R < r < P.R + 12 and P.PAD_H + 25 < z0 < P.PAD_H + 45 and _near_az(reg["az"], P.FIN_AZ, 6):
            return "fin arch apex (bridged between body and fin)"
    return "UNCLASSIFIED"


def overhang_check(part, tm, limit=47.0):
    regs = overhang_regions(tm, limit)
    for reg in regs:
        reg["feature"] = classify_overhang(part, reg)
        if reg["feature"] == "UNCLASSIFIED" and reg["area"] < 0.5:
            reg["feature"] = "speck on a blend surface (< 0.5 mm2)"
    total = sum(r["area"] for r in regs)
    unknown = [r for r in regs if r["feature"] == "UNCLASSIFIED" and r["area"] > 0.5]
    arches = [r for r in regs if r["feature"].startswith("fin arch")]
    ledges = [r for r in regs if not r["feature"].startswith("fin arch")]
    worst_w = max((r["width"] for r in ledges), default=0.0)
    span = max((r["r1"] - r["r0"] for r in arches), default=0.0)
    ok = worst_w <= 2.0 and span <= 8.0 and not unknown
    kinds = {}
    for r in regs:
        k = kinds.setdefault(r["feature"], [0, 0.0, 0.0])
        k[0] += 1
        k[1] += r["area"]
        k[2] = max(k[2], r["width"])
    det = "; ".join(f"{k}: {v[0]} region(s), {v[1]:.1f} mm2, widest {v[2]:.2f} mm" for k, v in kinds.items()) or "none"
    if arches:
        det += f"; arch-top span {span:.1f} mm"
    return check("Printability", f"{part}: overhang steeper than {limit:.0f} deg from vertical", ok,
                 round(total, 1), f"{det}. 45 deg design faces measure up to ~46.5 deg once tessellated, "
                 "hence the 47 deg limit. Pass = every region is a known feature no wider than 2 mm "
                 "(arch tops: span <= 8 mm, i.e. no worse than the top of a 10 mm horizontal hole)"), regs


# ===================================================================== 3. thin walls
def thin_wall_scan(part, tm, min_wall=1.2, step=0.4, min_area=0.4):
    """Slice every `step` mm; anything an opening of radius min_wall/2 removes is thinner
    than min_wall. Report by feature."""
    z0, z1 = tm.bounds[:, 2]
    heights = np.arange(z0 + 0.1, z1 - 0.05, step)
    secs = tm.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=heights)
    hits = []
    rad = min_wall / 2
    for z, s in zip(heights, secs):
        if s is None:
            continue
        for poly in s.polygons_full:
            opened = poly.buffer(-rad, join_style=1).buffer(rad, join_style=1)
            res = poly.difference(opened)
            geoms = res.geoms if isinstance(res, MultiPolygon) else [res]
            for g in geoms:
                if isinstance(g, Polygon) and g.area > min_area:
                    cx, cy = g.centroid.x, g.centroid.y
                    hits.append(dict(z=float(z), area=float(g.area), r=math.hypot(cx, cy),
                                     az=math.degrees(math.atan2(cy, cx)) % 360))
    for h in hits:
        h["feature"] = classify_thin(part, h, z1)
    return hits


def classify_thin(part, h, ztop):
    r, z = h["r"], h["z"]
    if 12.0 < r < 16.5:
        return "thread ridge (crest / fade)"
    if part == "nose" and z > ztop - 3.0:
        return "nose tip"
    if part == "core" and r > P.R - 1.5:
        if any(abs(((h["az"] - s + 180) % 360) - 180) < 25 for s in P.TEXT_SIDES) and abs(z - (P.PAD_H + P.TEXT_Z_CENTER)) < 32:   # global frame
            return "letter edge (0.6 mm relief)"
        if any(abs(z - (P.PAD_H + g)) < 2.0 for g in P.GROOVES):
            return "groove end"
    return "WALL"


def thin_check(part, tm):
    hits = thin_wall_scan(part, tm)
    walls = [h for h in hits if h["feature"] == "WALL"]
    kinds = {}
    for h in hits:
        kinds[h["feature"]] = kinds.get(h["feature"], 0) + 1
    det = ", ".join(f"{k}: {v} slice hits" for k, v in kinds.items()) or "nothing thinner than 1.2 mm"
    if walls:
        w = max(walls, key=lambda d: d["area"])
        det += f". Largest wall hit at z {w['z']:.1f}, r {w['r']:.1f}, az {w['az']:.0f} ({w['area']:.2f} mm2)"
    return check("Printability", f"{part}: walls thinner than 1.2 mm (sliced every 0.4 mm)", not walls,
                 len(walls), det), hits


# ===================================================================== 4. threaded joints
def joint_check(label, male_tm, female_tm, z_lo, z_hi, exit_dir, lift=0.05, step=2.5, travel=None, gap_z=None):
    """Find the zero-interference rotation window of the male part at its seated height,
    then screw it out along the helix and confirm nothing collides on the way."""
    crop = Manifold.cylinder(z_hi - z_lo, 21.0, 21.0, 128).translate((0, 0, z_lo))
    male = to_manifold(male_tm) ^ crop
    fem = to_manifold(female_tm) ^ crop
    seated = moved(male, dz=exit_dir * lift)
    angs = np.arange(0.0, 360.0, step)
    vols = np.array([(moved(seated, rot_deg=float(a)) ^ fem).volume() for a in angs])
    free = vols < 1e-3
    if not free.any():
        return dict(ok=False, label=label, theta=None, window=0.0, vols=vols.tolist()), []
    # longest circular run of free angles
    best, cur, start, bstart = 0, 0, 0, 0
    seq = np.concatenate([free, free])
    for i, f in enumerate(seq):
        if f:
            if cur == 0:
                start = i
            cur += 1
            if cur > best:
                best, bstart = cur, start
        else:
            cur = 0
    best = min(best, len(angs))
    theta = float((angs[bstart % len(angs)] + (best - 1) * step / 2) % 360)
    window = best * step
    # which way does it unscrew?
    sign = None
    for sg in (+1, -1):
        trial = moved(moved(seated, rot_deg=theta), dz=exit_dir * 1.0)
        trial = moved(trial, rot_deg=sg * 360.0 / P.THREAD_P * 1.0)
        if (trial ^ fem).volume() < 1e-3:
            sign = sg
            break
    path = []
    travel = travel or (P.MALE_THREAD_LEN + 2.0)
    if sign is not None:
        for dz in np.arange(0.5, travel + 0.01, 0.5):
            m = moved(moved(seated, rot_deg=theta + sign * 360.0 / P.THREAD_P * dz), dz=exit_dir * dz)
            path.append((float(dz), float((m ^ fem).volume())))
    gap = None
    if gap_z:                       # thread zone only (shoulders excluded), centred, not lifted
        tz = Manifold.cylinder(gap_z[1] - gap_z[0], 17.0, 17.0, 128).translate((0, 0, gap_z[0]))
        gap = float((moved(male, rot_deg=theta) ^ tz).min_gap(fem ^ tz, 2.0))
    return dict(ok=True, label=label, theta=theta, window=window, sign=sign, path=path, thread_gap=gap,
                min_vol=float(vols.min()), max_vol=float(vols.max())), vols


def min_gap(a_tm, b_tm, search=5.0):
    return to_manifold(a_tm).min_gap(to_manifold(b_tm), search)


# ===================================================================== 5. headphones
def headphone_fit(core_g, stand_parts):
    """Rest position and clearance for the S / M / L envelopes."""
    rows = []
    sx, sz = A.saddle_profile(core_g)
    for key, size in P.HEADPHONES.items():
        xb, zs, info = A.band_rest(core_g, size)
        gaps = {}
        for pname, ptm in stand_parts.items():
            g = A.clearance(ptm, size, xb, zs)
            for k, v in g.items():
                gaps[k] = min(gaps.get(k, 1e9), v)
        cups = min(v for k, v in gaps.items() if not k.startswith("band"))
        lo, hi = xb - size["band_w"] / 2, xb + size["band_w"] / 2
        rows.append(dict(size=key, xb=xb, zs=zs, band_from=lo, band_to=hi, contact=info["contact_points"],
                         r_in=info["r_in"], gaps=gaps, min_gap=cups, mass=size["mass"],
                         cup_bottom=zs - size["height"]))
    return rows, (sx, sz)


# ===================================================================== 6. mass, stability, strength
def print_mass(tm, infill, walls_mm=1.7, density=P.PLA_DENSITY):
    """Estimate printed mass: a shell of `walls_mm` all round plus sparse infill inside.
    Returns grams and the centre of mass (shell and infill weighted separately)."""
    area, vol = tm.area, tm.volume
    shell = min(area * walls_mm, vol)
    inner = max(vol - shell, 0.0)
    m_shell = shell * density / 1000
    m_inner = inner * infill * density / 1000
    c_shell = (tm.triangles_center * tm.area_faces[:, None]).sum(0) / area
    c_vol = tm.center_mass
    com = (m_shell * c_shell + m_inner * c_vol) / (m_shell + m_inner)
    return m_shell + m_inner, com, dict(solid_g=vol * density / 1000, shell_cm3=shell / 1000, inner_cm3=inner / 1000)


def tip_force(masses_coms, r_edge, h, direction):
    """Horizontal force at height h (mm) that starts tipping the stand over the edge
    in `direction` (unit xy vector). masses_coms: list of (kg, (x, y, z))."""
    M = sum(m for m, _ in masses_coms)
    cx = sum(m * c[0] for m, c in masses_coms) / M
    cy = sum(m * c[1] for m, c in masses_coms) / M
    d = r_edge - (cx * direction[0] + cy * direction[1])
    return M * G * d / h, d


def section_props(poly):
    """Area, centroid z and second moment about the horizontal centroidal axis of a shapely
    polygon given in (y, z) coordinates."""
    def ring_terms(coords):
        x = np.asarray(coords)[:, 0]
        y = np.asarray(coords)[:, 1]
        x1, y1 = np.roll(x, -1), np.roll(y, -1)
        cr = x * y1 - x1 * y
        a = cr.sum() / 2
        cy = ((y + y1) * cr).sum() / 6
        iyy = ((y * y + y * y1 + y1 * y1) * cr).sum() / 12
        return a, cy, iyy
    polys = poly.geoms if isinstance(poly, MultiPolygon) else [poly]
    A_, Sy, Ixx = 0.0, 0.0, 0.0
    for pg in polys:
        for ring, sgn in [(pg.exterior.coords, 1)] + [(i.coords, -1) for i in pg.interiors]:
            a, cy, iyy = ring_terms(ring)
            s = 1 if a > 0 else -1
            A_ += sgn * abs(a)
            Sy += sgn * s * cy
            Ixx += sgn * s * iyy
    zc = Sy / A_
    return A_, zc, Ixx - A_ * zc * zc


def arm_section(core_g, x):
    """Cross-section of the core in the plane x = const (the arm / spine there)."""
    s = core_g.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    if s is None:
        return None
    planar, T = s.to_2D(normal=[1, 0, 0])
    polys = planar.polygons_full
    # map 2D back to (y, z)
    out = []
    for pg in polys:
        def tr(coords):
            c = np.column_stack([np.asarray(coords), np.zeros(len(coords)), np.ones(len(coords))])
            w = (T @ c.T).T[:, :3]
            return list(zip(w[:, 1], w[:, 2]))
        out.append(Polygon(tr(pg.exterior.coords), [tr(i.coords) for i in pg.interiors]))
    # keep the arm (the part with z above the body's top socket region is the whole section here)
    mp = MultiPolygon(out) if len(out) > 1 else out[0]
    return mp
