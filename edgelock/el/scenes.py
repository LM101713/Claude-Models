"""Render scenes for EL-01 EdgeLock: GLB files + camera/label metadata for render/studio.html."""

import json
import math
import os

import numpy as np
import trimesh

from . import geom as G
from .params import P, X_BORE_IN, X_WALL_OUT, Z_COLLAR_BOT, Z_TOP_OUT, arm_top_z, seat_y, seat_zc

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", "out")


# ------------------------------------------------------------------ helpers
def tm(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    f = np.asarray(mesh.tri_verts)
    return trimesh.Trimesh(v, f, process=False)


def catmull(pts, n=10):
    pts = [np.array(p, float) for p in pts]
    pts = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-2])
    return np.array(out)


def tube(path, r, seg=22):
    path = np.asarray(path, float)
    n = len(path)
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.array([0, 1.0, 0]) if abs(t[0][1]) < 0.9 else np.array([1.0, 0, 0])
    nrm = np.cross(t[0], ref)
    nrm /= np.linalg.norm(nrm)
    verts, frames = [], []
    for i in range(n):
        if i:
            v = np.cross(t[i - 1], t[i])
            s = np.linalg.norm(v)
            if s > 1e-9:
                ang = math.asin(min(1.0, s))
                v /= s
                nrm = (nrm * math.cos(ang) + np.cross(v, nrm) * math.sin(ang) + v * (v @ nrm) * (1 - math.cos(ang)))
        b = np.cross(t[i], nrm)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            verts.append(path[i] + r * (math.cos(a) * nrm + math.sin(a) * b))
    faces = []
    for i in range(n - 1):
        for k in range(seg):
            a, b_ = i * seg + k, i * seg + (k + 1) % seg
            c, d = a + seg, b_ + seg
            faces += [[a, b_, d], [a, d, c]]
    verts.append(path[0])
    verts.append(path[-1])
    c0, c1 = len(verts) - 2, len(verts) - 1
    for k in range(seg):
        faces.append([c0, (k + 1) % seg, k])
        faces.append([c1, (n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg])
    return trimesh.Trimesh(np.array(verts), np.array(faces), process=False)


def plug(kind, length=17.0):
    """USB-C / Lightning-style plug lying on the desk, connector tip pointing to -x.
    Returns (housing, metal) manifolds with the boot end at x = 0."""
    w, h = {"c": (8.4, 5.8), "l": (7.8, 5.0), "big": (9.4, 6.6)}[kind]
    housing = G.ext_x(G.rrect(-w / 2, w / 2, 0, h, (1.6, 1.6, 1.6, 1.6)), -length, -3.0)
    boot = G.ext_x(G.rrect(-w / 2 + 1.4, w / 2 - 1.4, 0.9, h - 0.9, (1.2,) * 4), -3.2, 0.0)
    tip_w, tip_h = (8.3, 2.5) if kind != "l" else (6.7, 1.5)
    metal = G.ext_x(G.rrect(-tip_w / 2, tip_w / 2, h / 2 - tip_h / 2, h / 2 + tip_h / 2, (tip_h / 2 - 0.05,) * 4),
                    -length - 6.6, -length + 0.2)
    return housing + boot, metal


def desk_slab(T, x0=-260.0, y0=-160.0, y1=160.0, r=2.0):
    prof = G.cs(G.fillet([(x0, -T), (0, -T), (0, 0), (x0, 0)], [0, r, r, 0]))
    return G.ext_y(prof, y0, y1)


SEAT_CABLES = [  # (cable diameter, colour, plug kind)
    (3.3, "white", "l"),
    (4.0, "black", "c"),
    (4.8, "white", "c"),
    (5.7, "black", "big"),
]


def cable_set(T, y_off=0.0, seats=(0, 1, 2, 3), drop=170.0, tag=""):
    """Cables docked in the seats: plug resting on the desk against the head, cable running
    through the seat, over the front edge and down to the floor."""
    items = []
    for i in seats:
        dcab, col, kind = SEAT_CABLES[i]
        y = seat_y(i) + y_off
        zc = seat_zc(P.SEAT_D[i]) - (P.SEAT_D[i] - dcab) / 2   # cable lies in the bottom of its seat
        housing, metal = plug(kind)
        ph = {"c": 5.8, "l": 5.0, "big": 6.6}[kind]
        x_face = -P.D_HEAD - 0.2
        items.append((f"{col}_plug{i}{tag}", tm(housing.translate([x_face, y, 0]))))
        items.append((f"steel_tip{i}{tag}", tm(metal.translate([x_face, y, 0]))))
        inner = abs(seat_y(i)) < P.B_SP / 2 + 4
        x_hang = 25.0 if inner else 12.5
        pts = [(x_face - 1.0, ph / 2), (x_face + 2.5, zc), (P.W_SP - 1.0, zc),
               (P.W_SP + 3.0, zc - 2.0), (P.W_SP + 5.0, -6.0)]
        if inner:
            zt = -T + Z_TOP_OUT
            pts += [(P.W_SP + 7.0, -T + 1.0), (X_WALL_OUT + P.TAB_LEN + 2.5, zt - 1.0),
                    (x_hang, zt - 14.0), (x_hang + 1.0, -drop)]
        else:
            pts += [(x_hang, -T - 10.0), (x_hang + 1.5, -drop)]
        path = catmull([(px, y, pz) for px, pz in pts], 14)
        items.append((f"{col}_cable{i}{tag}", tube(path, dcab / 2)))
    return items


def arrow(p0, p1, r=2.2, head=7.0):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    d /= L
    shaft = trimesh.creation.cylinder(radius=r, segment=[p0, p1 - d * head])
    cone = trimesh.creation.cone(radius=r * 2.3, height=head)
    # cone points along +z from its base at z=0: align with d
    T_ = trimesh.geometry.align_vectors([0, 0, 1], d)
    cone.apply_transform(T_)
    cone.apply_translation(p1 - d * head)
    return trimesh.util.concatenate([shaft, cone])


def write_scene(name, items, meta):
    os.makedirs(OUT, exist_ok=True)
    sc = trimesh.Scene()
    seen = set()
    for nm, mesh in items:
        assert nm not in seen, nm
        seen.add(nm)
        sc.add_geometry(mesh, node_name=nm, geom_name=nm)
    sc.export(os.path.join(OUT, name + ".glb"))
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(meta, f, indent=1)


def dock_items(body, jaw, T, dy=0.0, tag="", jaw_drop=0.0):
    b = body.translate([0, dy, 0])
    j = G.jaw_in_use(jaw, T).translate([0, dy, -jaw_drop])
    return [(f"body{tag}", tm(b)), (f"jaw{tag}", tm(j))]


def section_slab(m, name, y0=0.0, t=0.12):
    """The cut face of a solid at y = y0, as a thin coloured slab (for section views)."""
    sec = m.rotate([90, 0, 0]).slice(y0)
    polys = [np.array([(u, -v) for u, v in p]) for p in sec.to_polygons()]
    from manifold3d import CrossSection, FillRule
    cs2 = CrossSection(polys, FillRule.EvenOdd)
    return (name, tm(G.ext_y(cs2, y0, y0 + t)))


# ------------------------------------------------------------------ scenes
def build_scenes(body, jaw):
    jobs = []
    T = 25.0
    # 01 hero
    items = [("desk", tm(desk_slab(T)))] + dock_items(body, jaw, T) + cable_set(T)
    write_scene("hero", items, dict(target=[-4, 0, -14], dir=[1.0, -0.9, 0.62], dist=330, fov=24,
                                    ground=-T - 400, shadow=180))
    jobs.append(dict(file="01_hero", scene="hero",
                     q=dict(sub="CABLE DOCK · FITS ANY 12–45 mm TOP · NO SCREWS, NO TAPE, NO MAGNETS")))

    # 02 range
    items = []
    for k, (Tk, yk) in enumerate(((12.0, -72.0), (45.0, 72.0))):
        d = desk_slab(Tk, y0=yk - 58, y1=yk + 58)
        items.append((("desk" if k == 0 else "deskdark") + str(k), tm(d)))
        items += dock_items(body, jaw, Tk, dy=yk, tag=str(k))
        items += cable_set(Tk, y_off=yk, seats=(1, 2), drop=120, tag=str(k))
    write_scene("range", items, dict(target=[0, 0, -22], dir=[1.0, -0.42, 0.25], dist=560, fov=24, ground=-500,
                                     shadow=240,
                                     labels=[dict(at=[0, -100, -6], text="12 mm shelf", dx=-120, dy=170),
                                             dict(at=[0, 104, -22.5], text="45 mm desk", dx=110, dy=190)]))
    jobs.append(dict(file="02_range", scene="range", q=dict(sub="THE SAME PRINT · ANY TOP FROM 12 TO 45 mm THICK")))

    # 03 how it works: half section at y = 0, seen from -y (desk on the left, like the drawing)
    Ts = 25.0
    j_use = G.jaw_in_use(jaw, Ts)
    keep = lambda m: m.trim_by_plane([0, 1, 0], 0.0)       # keep y >= 0
    d = desk_slab(Ts, x0=-90, y0=0, y1=70)
    items = [("desk", tm(d)), ("body", tm(keep(body))), ("jaw", tm(keep(j_use))),
             section_slab(body, "cutb", -0.12), section_slab(j_use, "cutj", -0.12), section_slab(d, "cutd", -0.12)]
    zt = -Ts
    yf = -4.0                                              # arrows stand just in front of the cut face
    x_btn = 0.5 * (P.BTN_X0 + X_BORE_IN)
    items.append(("mark_up", arrow([x_btn, yf, zt - 36], [x_btn, yf, zt + P.Z_JAW_BOT - 1.0], r=1.5, head=5)))
    items.append(("mark_dn", arrow([P.X_RIDGE, yf, zt + 15], [P.X_RIDGE, yf, zt + 1.0], r=1.4, head=4.5)))
    items.append(("mark_tab", arrow([X_WALL_OUT + 6.5, yf, zt + 16], [X_WALL_OUT + 6.5, yf, zt + Z_TOP_OUT + 2.0],
                                    r=1.1, head=3.6)))
    labels = [
        dict(at=[x_btn, 0, zt - 34], text="1  push the button up", dx=-170, dy=40, cls="o"),
        dict(at=[P.X_RIDGE, 0, zt + 13], text="2  the desk pushes back on the ridge", dx=-60, dy=-110, cls="d"),
        dict(at=[P.W_SP, 0, zt + Z_TOP_OUT], text="3  the collar tips and grips the spine here", dx=250, dy=-40, cls="d"),
        dict(at=[0.0, 0, zt + Z_COLLAR_BOT], text="… and here", dx=230, dy=150, cls="d"),
        dict(at=[X_WALL_OUT + 6.5, 0, zt + 15], text="press the tab to let go", dx=170, dy=-70),
    ]
    write_scene("section", items, dict(target=[-8, 0, -20], dir=[0.08, -1.0, 0.16], dist=330, fov=22, ground=-300,
                                       shadow=160, key=[-0.5, -1.0, 1.2], labels=labels))
    jobs.append(dict(file="03_how_it_works", scene="section",
                     q=dict(sub="SELF-LOCKING JAW · PULLING ON THE DOCK ONLY TIGHTENS IT")))

    # 04 fitting it in three steps
    items = [("desk", tm(desk_slab(T, y0=-210, y1=210)))]
    poses = [(-125, 12.0), (0, 7.0), (125, 0.0)]
    for k, (yk, drop) in enumerate(poses):
        if k == 0:
            b = body.translate([26.0, yk, 4.0])
            rest = jaw.translate([0, 0, P.BUMP_TOP_Z - P.Z_JAW_BOT + 0.2]).translate([26.0, yk, 4.0])
            items += [(f"body{k}", tm(b)), (f"jaw{k}", tm(rest))]
            items.append((f"mark{k}", arrow([74, yk - 36, 7.0], [14, yk - 36, 7.0], r=2.2, head=8)))
        else:
            items += dock_items(body, jaw, T, dy=yk, tag=str(k), jaw_drop=drop)
        if k == 1:
            xb = 0.5 * (P.BTN_X0 + X_BORE_IN)
            items.append((f"mark{k}", arrow([xb, yk - 9, -T - 52], [xb, yk - 9, -T + P.Z_JAW_BOT - drop - 1.5],
                                            r=1.8, head=6)))
        if k == 2:
            items += cable_set(T, y_off=yk, seats=(0, 1, 2, 3), drop=130, tag=str(k))
    labels = [dict(at=[40, -125 - 36, 9], text="1  slide it onto the edge", dx=-60, dy=-120, cls="d"),
              dict(at=[-3, -9, -T - 50], text="2  push the orange button up", dx=-20, dy=70, cls="o"),
              dict(at=[10, 125, P.H_HEAD + 2], text="3  done · press the tab to take it off", dx=40, dy=-100, cls="d")]
    write_scene("steps", items, dict(target=[0, 0, -24], dir=[1.0, -0.62, 0.3], dist=820, fov=24, ground=-400,
                                     shadow=320, labels=labels))
    jobs.append(dict(file="04_fitting", scene="steps", q=dict(sub="FITS IN TEN SECONDS · NO TOOLS")))

    # 05 parts
    j = G.jaw_in_use(jaw, 25.0).translate([0, 0, -45])
    items = [("body", tm(body)), ("jaw", tm(j))]
    write_scene("parts", items, dict(target=[-4, 0, -38], dir=[1.0, -1.1, 0.45], dist=430, fov=22, ground=-140,
                                     shadow=160,
                                     labels=[dict(at=[-10, 27, 5], text="body", dx=-130, dy=-40, cls="d"),
                                             dict(at=[-20, -14, -70], text="jaw", dx=-120, dy=40, cls="o")]))
    jobs.append(dict(file="05_parts", scene="parts", q=dict(sub="TWO PRINTED PARTS · NO SCREWS, MAGNETS OR GLUE")))

    # 06 print plate
    bp, jp = G.body_to_print(body), G.jaw_to_print(jaw)
    bb_b, bb_j = bp.bounding_box(), jp.bounding_box()
    wb, wj = bb_b[3] - bb_b[0], bb_j[3] - bb_j[0]
    xb = -(wb + 8 + wj) / 2 + wb / 2
    xj = xb + wb / 2 + 8 + wj / 2
    plate = G.box(-95, 95, -75, 75, -2.0, 0.0)
    items = [("plate", tm(plate)), ("body", tm(bp.translate([xb, 0, 0]))), ("jaw", tm(jp.translate([xj, 0, 0])))]
    write_scene("plate", items, dict(target=[0, 0, 8], dir=[0.25, -1.0, 0.95], dist=330, fov=24, ground=-2.1,
                                     shadow=150))
    jobs.append(dict(file="06_print_plate", scene="plate",
                     q=dict(sub="ONE PLATE · ~65 MIN · ~28 g PLA · NO SUPPORTS", dark="1")))

    # 07 detail: plugs resting against the head, seen from the desk side
    items = [("desk", tm(desk_slab(T)))] + dock_items(body, jaw, T) + cable_set(T)
    labs = [dict(at=[-P.D_HEAD - 0.5, seat_y(i), P.H_HEAD + 0.5], text=f"Ø{d:.1f}", dx=0, dy=-70 - 26 * (i % 2),
                 cls="d") for i, d in enumerate(P.SEAT_D)]
    write_scene("detail", items, dict(target=[-14, 0, 3], dir=[-0.85, -0.55, 0.75], dist=200, fov=24,
                                      ground=-T - 400, shadow=120, labels=labs))
    jobs.append(dict(file="07_seats", scene="detail", q=dict(sub="FOUR SEAT SIZES · THE PLUG CAN'T SLIP THROUGH")))

    with open(os.path.join(OUT, "jobs.json"), "w") as f:
        json.dump(jobs, f, indent=1)
    return jobs
