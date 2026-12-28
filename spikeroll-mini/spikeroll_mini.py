"""
Odd Layer SpikeRoll Mini: pocket-size SpikeRoll V2.

    python spikeroll_mini.py          build and export into models/   (Blender: blender -b -P spikeroll_mini.py)

Uses the V2 generator (../spikeroll-v2/spikeroll.py) with its own lattice. It is not V2 scaled down:
6 spike columns instead of 9 and 7 half-rows instead of 9, so there are fewer spikes, each as wide as
V2's or wider, with blunter tips.
"""
import json
import os
import sys
from dataclasses import asdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "spikeroll-v2"))
from spikeroll import Params, Roller, to_blender, write_3mf, write_stl  # noqa: E402

NAME = "SpikeRoll_Mini"
MINI = Params(
    # body (mm), diameters over the spike tips
    length=60.0,
    end_diameter=30.0,
    waist_diameter=25.0,
    end_band=15.0,                   # full diameter held this far in from each end, so it rolls level
    # lattice
    columns=6,                       # must divide by 3
    half_rows=7,                     # 7 against 6 columns = each band turns 210 degrees
    # spikes: deep, soft, micro
    height=(3.2, 2.0, 1.1),
    tip_radius=(0.95, 1.20, 0.50),   # V2: 0.60, 0.87, 0.35
    ridge=(10.0, 2.8, 6.0),
    # ends
    rim_height=1.6,
    rim_diameter=26.4,
    bed_chamfer=0.5,
    dish_diameter=20.0,
    dish_depth=2.4,
    socket_diameter=9.0,
    quality=30,
)


def step(path, mesh=None):
    """Faceted STEP on a coarse grid, for adding a keyring hole and the like in Fusion 360."""
    from dataclasses import replace
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.gp import gp_Pnt
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    from OCP.TopoDS import TopoDS
    V, F = mesh or Roller(replace(MINI, quality=4)).mesh()[:2]
    P = [gp_Pnt(*map(float, v)) for v in V]
    sew = BRepBuilderAPI_Sewing(1e-4)
    for a, b, c in F:
        sew.Add(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakePolygon(P[a], P[b], P[c], True).Wire()).Face())
    sew.Perform()
    solid = BRepBuilderAPI_MakeSolid(TopoDS.Shell(sew.SewedShape())).Solid()
    w = STEPControl_Writer(); w.Transfer(solid, STEPControl_AsIs); w.Write(path)
    return len(F)


def main():
    out = os.path.join(HERE, "models"); os.makedirs(out, exist_ok=True)
    R = Roller(MINI); V, F, _ = R.mesh()
    write_stl(f"{out}/{NAME}.stl", V, F); write_3mf(f"{out}/{NAME}.3mf", V, F, NAME)
    info = dict(params=asdict(MINI), triangles=len(F), spikes=R.table())
    try:
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.scale_length = 0.001; bpy.context.scene.unit_settings.length_unit = "MILLIMETERS"
        _, changed = to_blender(NAME, V, F); info["blender_had_to_repair_mesh"] = bool(changed)
        bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{NAME}.blend", compress=True)
    except ImportError:
        pass
    json.dump(info, open(f"{out}/build.json", "w"), indent=1)
    print(json.dumps(info["spikes"], indent=1), len(F), "triangles")


if __name__ == "__main__":
    main()
    if "--step" in sys.argv:
        print("STEP faces:", step(f"{HERE}/models/{NAME}.step"))
